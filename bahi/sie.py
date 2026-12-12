"""Every SIE call and every LLM call lives here. Disk-cached so reruns are free and deterministic.

Online requires explicit BAHI_SYNTHETIC_BENCHMARK=1 plus SIE_API_KEY (Serverless) or SIE_URL (self-hosted server, e.g. http://localhost:8080). Without either, embeddings fall back to hashed char n-grams, rerank keeps order,
and the LLM returns None (callers use templates), so the pipeline still runs end to end offline.
"""
import hashlib
import json
import os
import pickle
import re
import threading
import time
from pathlib import Path

import numpy as np

for line in Path(".env").read_text().splitlines() if Path(".env").exists() else []:
    if "=" in line and not line.lstrip().startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

EMBED = "BAAI/bge-m3"
RERANK = os.getenv("RERANK_MODEL", "Qwen/Qwen3-Reranker-0.6B")
NER = "urchade/gliner_multi-v2.1"
ASR = "openai/whisper-large-v3-turbo"
OCR = "zai-org/GLM-OCR"
GUARD = "fastino/gliguard-LLMGuardrails-300M"
PII = "superlinked/pii-redact"
LLM_MODEL = os.getenv("LLM_MODEL", "zai-org/GLM-5.3-Flash:relay")
SIE_URL = os.getenv("SIE_URL")  # self-hosted: docker run --gpus all -p 8080:8080 ghcr.io/superlinked/sie-server:latest-cuda12-default
# Only the explicit synthetic evaluation process can reach hosted models.
BENCHMARK = os.getenv("BAHI_SYNTHETIC_BENCHMARK") == "1"
ONLINE = BENCHMARK and bool(os.getenv("SIE_API_KEY") or SIE_URL)
THINK = int(os.getenv("THINK_TOKENS", 1024))  # GLM thinks first and its reasoning counts toward max_tokens; billed only if used
LLM_ON = BENCHMARK and bool(os.getenv("LLM_API_KEY") or os.getenv("SIE_API_KEY") or os.getenv("LLM_BASE_URL"))

CACHE = Path(".cache")
CACHE.mkdir(exist_ok=True)
_EMB_FILE = CACHE / "emb.pkl"  # local cache this process writes itself; never load a pickle from elsewhere
_EMB_LOCK = threading.Lock()
_emb = pickle.loads(_EMB_FILE.read_bytes()) if _EMB_FILE.exists() else {}
_client = None
STATS = {"encode": 0, "score": 0, "extract": 0, "llm": 0, "llm_cached": 0, "tokens": 0, "credits": 0.0}


def client():
    global _client
    if not ONLINE:
        raise RuntimeError("Hosted inference disabled in the private runtime")
    if _client is None:
        from sie_sdk import SIEClient
        _client = SIEClient(SIE_URL, timeout_s=600) if SIE_URL else SIEClient()
    return _client


def _item(text, i=None):
    from sie_sdk.types import Item
    return Item(id=str(i), text=text) if i is not None else Item(text=text)


def _hash_vec(text, dim=512):
    v = np.zeros(dim, np.float32)
    t = f"  {text.lower()}  "
    for i in range(len(t) - 2):
        v[int(hashlib.md5(t[i:i + 3].encode()).hexdigest(), 16) % dim] += 1
    return v / (np.linalg.norm(v) or 1)


def embed(texts, query=False):
    """Returns list of (dense unit vector, sparse dict) for each text. bge-m3 dense + sparse in one call."""
    key = lambda t: (EMBED if ONLINE else "hash", query, t)
    todo = [t for t in dict.fromkeys(texts) if key(t) not in _emb]
    for i in range(0, len(todo), 64):
        batch = todo[i:i + 64]
        if ONLINE:
            res = client().encode(EMBED, [_item(t) for t in batch], output_types=["dense", "sparse"], is_query=query)
            STATS["encode"] += 1
            for t, r in zip(batch, res if isinstance(res, list) else [res]):
                d = np.asarray(r["dense"], np.float32)
                sp = r["sparse"]
                _emb[key(t)] = (d / (np.linalg.norm(d) or 1), dict(zip(map(int, sp["indices"]), map(float, sp["values"]))))
        else:
            for t in batch:
                _emb[key(t)] = (_hash_vec(t), {w: 1.0 for w in re.findall(r"\w+", t.lower())})
    if todo:
        _EMB_FILE.write_bytes(pickle.dumps(_emb))
    return [_emb[key(t)] for t in texts]


def hybrid(q, d):
    """Dense cosine + sparse lexical overlap (bge-m3 sparse replaces BM25: exact amounts, names, invoice ids)."""
    sparse = sum(w * d[1].get(i, 0.0) for i, w in q[1].items())
    return float(q[0] @ d[0]) + 0.5 * sparse


def rerank(query, docs, top=5):
    """Returns indices of the top docs, most relevant first."""
    if not docs:
        return []
    if not ONLINE:
        return list(range(min(top, len(docs))))
    k = "rr:" + hashlib.sha1(json.dumps([RERANK, query, docs]).encode()).hexdigest()
    if k not in _emb:
        res = client().score(RERANK, query=_item(query), items=[_item(d, i) for i, d in enumerate(docs)])
        STATS["score"] += 1
        _emb[k] = [int(e["item_id"]) for e in res["scores"]]
        _EMB_FILE.write_bytes(pickle.dumps(_emb))
    return _emb[k][:top]


def entities(texts, labels):
    """GLiNER multilingual NER. Returns a list of [{'text','label','score'}] per text."""
    if not ONLINE or not texts:
        return [[] for _ in texts]
    k = "ner:" + hashlib.sha1(json.dumps([texts, labels]).encode()).hexdigest()
    if k not in _emb:
        res = client().extract(NER, [_item(t) for t in texts], labels=labels)
        STATS["extract"] += 1
        res = res if isinstance(res, list) else [res]
        _emb[k] = [[{x: e[x] for x in ("text", "label", "score")} for e in r["entities"]] for r in res]
        _EMB_FILE.write_bytes(pickle.dumps(_emb))
    return _emb[k]


def _llm_client():
    from openai import OpenAI
    return OpenAI(base_url=os.getenv("LLM_BASE_URL", "https://api.superlinked.com/v1"),
                  api_key=os.getenv("LLM_API_KEY") or os.getenv("SIE_API_KEY") or "local", max_retries=4, timeout=120)


usage = threading.local()  # per-thread counters so the harness can attribute tokens to one task


def reset_usage():
    usage.calls, usage.tokens = 0, 0


def chat_messages(messages, max_tokens=600):
    """Multi-turn LLM call, temperature 0, disk-cached by prompt hash. Returns None when no LLM is configured."""
    if not LLM_ON:
        return None
    f = CACHE / "llm" / (hashlib.sha1(json.dumps([LLM_MODEL, messages, max_tokens]).encode()).hexdigest() + ".json")
    if f.exists():
        STATS["llm_cached"] += 1
        text = json.loads(f.read_text(encoding="utf-8"))["text"]
    else:
        for attempt in range(4):
            try:
                r = _llm_client().chat.completions.create(model=LLM_MODEL, temperature=0, max_tokens=max_tokens + THINK, messages=messages)
                break
            except Exception:  # noqa: BLE001 - rate limits / transient 5xx: back off, then give up loudly
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt * 3)
        text = r.choices[0].message.content or ""
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
        STATS["llm"] += 1
        STATS["tokens"] += getattr(r.usage, "total_tokens", 0) or 0
        STATS["credits"] += float((getattr(r.usage, "model_extra", None) or {}).get("credits_charged_decimal") or 0)  # what Serverless billed
        f.parent.mkdir(exist_ok=True)
        f.write_text(json.dumps({"text": text}, ensure_ascii=False), encoding="utf-8")
    # token estimate counts cached calls too, so cost columns don't depend on cache state
    usage.calls = getattr(usage, "calls", 0) + 1
    usage.tokens = getattr(usage, "tokens", 0) + (sum(len(m["content"]) for m in messages) + len(text)) // 4
    return text


def chat(system, user, max_tokens=600):
    return chat_messages([{"role": "system", "content": system}, {"role": "user", "content": user}], max_tokens)


def parse_json(text):
    if text is None:
        return None
    for cand in reversed(re.findall(r"\{.*\}", text) + re.findall(r"\{.*\}", text, re.S)):  # last JSON object wins
        try:
            return json.loads(cand)
        except json.JSONDecodeError:
            continue
    return None


def chat_json(system, user, max_tokens=600):
    return parse_json(chat(system, user, max_tokens))


ASR_STYLE = "Haan ji, namaste. Bill mil gaya hai, thoda time chahiye, kal tak dekh lete hain. Theek hai ji."  # nudges Roman Hinglish
ROMANIZE = ("Transliterate this Hindi/Hinglish phone-call transcript into Roman-script Hinglish, the way Indians type on WhatsApp. "
            "Keep every word and number exactly; write numbers as digits; do not translate, add, drop or correct anything. Reply with the text only.")


def romanize(text):
    """Bahi's parser reads Hinglish as typed (Roman script); Whisper often writes Hindi in Devanagari."""
    if not re.search(r"[ऀ-ॿ]", text or "") or not LLM_ON:
        return text
    # GLM thinks first and sometimes uses the whole budget, answering nothing: retry once with room (a separate cache entry)
    return (chat(ROMANIZE, text, max_tokens=300) or chat(ROMANIZE, text, max_tokens=2000) or text).strip()


def transcribe(audio_bytes, filename="note.wav"):
    if not ONLINE:
        raise RuntimeError("Remote speech processing disabled")
    """Whisper large-v3-turbo: self-hosted SIE via extract, else Serverless (OpenAI-compatible /v1/audio/transcriptions).
    Returns Roman-script Hinglish so the memory pipeline reads a call like a chat message."""
    if SIE_URL:
        from sie_sdk.types import Item
        r = client().extract(ASR, Item(audio=audio_bytes))
        r = r[0] if isinstance(r, list) else r
        return romanize(r.get("text") or " ".join(e["text"] for e in r.get("entities", [])))
    # language="hi": without it Whisper drifts into Urdu script or loops ("30,000,000,000..."); Bahi reads Hindi/Hinglish only.
    # ponytail: Hindi forced, pass the buyer's language here once other Indian languages are supported
    r = _llm_client().audio.transcriptions.create(model=ASR, file=(filename, audio_bytes), prompt=ASR_STYLE, language="hi")
    return romanize(r.text.strip())


def _save_cache():
    with _EMB_LOCK:
        _EMB_FILE.write_bytes(pickle.dumps(_emb))


def ocr(image_bytes):
    """GLM-OCR on SIE Serverless: reads payment screenshots (GPay/PhonePe/NEFT) and handwritten bills."""
    if not image_bytes:
        return ""
    k = "ocr:" + hashlib.sha1(image_bytes).hexdigest()
    if k not in _emb:
        if not ONLINE:
            return ""
        from sie_sdk.types import Item
        res = client().extract(OCR, [Item(images=[image_bytes])])
        STATS["extract"] += 1
        r = res[0] if isinstance(res, list) else res
        text = "\n".join(e.get("text", "") for e in r.get("entities", []) if e.get("text")).strip()
        if not text:
            text = (r.get("text") or "").strip()
        _emb[k] = text
        _save_cache()
    return _emb[k]


def guard(text):
    """GLiGuard on SIE Serverless: screens incoming messages for prompt-injection & unsafe content."""
    if not text:
        return {"unsafe": False, "label": "safe", "score": 1.0, "model": GUARD}
    k = "guard:" + hashlib.sha1(text.encode("utf-8")).hexdigest()
    if k not in _emb:
        if not ONLINE:
            return {"unsafe": False, "label": "offline", "score": 0.0, "model": "regex-fallback"}
        res = client().extract(GUARD, [_item(text)])
        STATS["extract"] += 1
        r = res[0] if isinstance(res, list) else res
        cls = (r.get("classifications") or [{}])[0]
        label = str(cls.get("label", "safe")).lower()
        score = float(cls.get("score", 0.0))
        _emb[k] = {"unsafe": label != "safe" and score >= 0.65, "label": label, "score": round(score, 3), "model": GUARD}
        _save_cache()
    return _emb[k]


_PII_FALLBACK = [
    (re.compile(r"\+?\d[\d\s-]{8,14}\d"), "phone number"),
    (re.compile(r"[\w.\-]+@[\w.\-]+"), "upi / email"),
]


def redact_pii(text):
    """superlinked/pii-redact on SIE Serverless: strips names, phone numbers, UPI IDs & emails before cross-seller sharing."""
    if not text:
        return {"redacted": "", "entities": [], "model": PII}
    k = "pii:" + hashlib.sha1(text.encode("utf-8")).hexdigest()
    if k not in _emb:
        if ONLINE:
            res = client().extract(PII, [_item(text)])
            STATS["extract"] += 1
            r = res[0] if isinstance(res, list) else res
            ents = [
                {"text": e["text"], "label": e["label"], "score": round(float(e.get("score", 0.0)), 3),
                 "start": e.get("start"), "end": e.get("end")}
                for e in r.get("entities", [])
            ]
            model = PII
        else:
            ents = []
            for pat, lbl in _PII_FALLBACK:
                for m in pat.finditer(text):
                    ents.append({"text": m.group(0), "label": lbl, "score": 1.0, "start": m.start(), "end": m.end()})
            model = "regex-fallback"
        redacted = text
        # Replace non-overlapping spans from right to left so indices stay valid
        spans = sorted(
            [e for e in ents if isinstance(e.get("start"), int) and isinstance(e.get("end"), int)],
            key=lambda e: (e["start"], -(e["end"] - e["start"])),
        )
        merged = []
        for s in spans:
            if merged and s["start"] < merged[-1]["end"]:
                continue
            merged.append(s)
        for s in reversed(merged):
            tag = "[" + re.sub(r"[^A-Z0-9]+", "_", s["label"].upper()).strip("_") + "]"
            redacted = redacted[:s["start"]] + tag + redacted[s["end"]:]
        _emb[k] = {"redacted": redacted, "entities": merged, "model": model}
        _save_cache()
    return _emb[k]
