"""Memory-library baselines for the memory track (Mem0 open source, Supermemory hosted). Same answering LLM (GLM via SIE) and same buyer-scoped ledger as rag_buyer; only the memory differs.

Mem0 (github.com/mem0ai/mem0): for each (buyer, as_of) the buyer's chat up to as_of is added to a fresh Mem0 user, the buyer as "user"
and the seller as "assistant", so Mem0 extracts, updates and deletes facts with its own prompts. Questions then use mem0.search top 10.
pip install "bahi[baselines]"
"""
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bahi import sie

os.environ.setdefault("MEM0_TELEMETRY", "False")


def _mem0():
    from mem0 import Memory
    from mem0.embeddings.base import EmbeddingBase

    class BgeM3(EmbeddingBase):  # the same SIE bge-m3 dense vectors every other system uses
        def embed(self, text, memory_action=None):
            return sie.embed([text], query=memory_action == "search")[0][0].tolist()

    d = tempfile.mkdtemp(prefix="mem0_")
    m = Memory.from_config({
        "llm": {"provider": "openai", "config": {"model": sie.LLM_MODEL, "temperature": 0, "max_tokens": 12000,  # Mem0 prompts are ~35k chars and GLM reasons first
                                                  "openai_base_url": os.getenv("LLM_BASE_URL", "https://api.superlinked.com/v1"),
                                                  "api_key": os.getenv("LLM_API_KEY") or os.getenv("SIE_API_KEY")}},
        "embedder": {"provider": "openai", "config": {"api_key": "unused", "embedding_dims": 1024}},
        "vector_store": {"provider": "qdrant", "config": {"collection_name": "vb", "embedding_model_dims": 1024, "path": d}},
        "history_db_path": str(Path(d) / "history.db"),
    })
    m.embedding_model = BgeM3()
    return m


def mem0_hits(seed_dir, mem, qs, workers=4):
    """{question id: [memory strings]}, cached per seed so reruns cost nothing."""
    f = sie.CACHE / f"mem0_{seed_dir.parent.name}_{seed_dir.name}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    m = _mem0()
    snaps = sorted({(q["buyer"], q["as_of"]) for q in qs})

    def ingest(snap):
        b, as_of = snap
        msgs = [{"role": "user" if m_["speaker"] == mem.buyers[b]["name"] else "assistant",
                 "content": f"[{m_['ts']:%d %b %Y}] {m_['speaker']}: {m_['text']}"}
                for m_ in mem.messages if m_["buyer"] == b and str(m_["date"]) <= as_of]
        return len(m.add(msgs, user_id=f"{b}@{as_of}")["results"]) if msgs else 0

    with ThreadPoolExecutor(workers) as ex:
        n = list(ex.map(ingest, snaps))
    print(f"mem0 {seed_dir.name}: {len(snaps)} snapshots, {sum(n)} memories, {n.count(0)} empty", flush=True)
    out = {}
    for q in qs:
        r = m.search(q["text"], filters={"user_id": f"{q['buyer']}@{q['as_of']}"}, limit=10)
        out[q["id"]] = [h["memory"] for h in (r.get("results", r) if isinstance(r, dict) else r)]
    f.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def supermemory_hits(seed_dir, mem, qs, workers=4):
    """Supermemory (supermemory.ai, hosted): one namespace per (buyer, as_of) holding that buyer's chat up to as_of.
    Supermemory extracts memories on its own servers; questions use its default hybrid search, top 10."""
    f = sie.CACHE / f"supermemory_{seed_dir.parent.name}_{seed_dir.name}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    import time
    from supermemory import NotFoundError, Supermemory
    c = Supermemory(api_key=os.environ["SUPERMEMORY_API_KEY"])
    snaps = sorted({(q["buyer"], q["as_of"]) for q in qs})
    ns = lambda b, as_of: f"vaadabench-{seed_dir.parent.name}-{seed_dir.name}-{b}-{as_of}"

    def ingest(snap):
        b, as_of = snap
        lines = [f"[{m_['ts']:%d %b %Y}] {m_['speaker']}: {m_['text']}" for m_ in mem.messages if m_["buyer"] == b and str(m_["date"]) <= as_of]
        if not lines:
            return "empty"
        head = f"WhatsApp chat between a wholesaler and their buyer {mem.buyers[b]['name']}.\n"
        doc = c.add(ns(b, as_of), content=head + "\n".join(lines), date=f"{as_of}T23:59:00Z", dreaming="instant")
        for _ in range(120):  # memories are built asynchronously; wait up to ~10 min
            sy = c.documents.get(ns(b, as_of), doc.id).system  # "done" means indexed; memories come when dreaming ends
            if sy.status == "failed" or (sy.status == "done" and sy.dreaming_status != "dreaming"):
                return sy.status
            time.sleep(5)
        return "timeout"

    with ThreadPoolExecutor(workers) as ex:
        st = list(ex.map(ingest, snaps))
    print(f"supermemory {seed_dir.name}: {len(snaps)} snapshots, {st.count('done')} done, {len(st) - st.count('done')} not done: {[s for s in st if s != 'done']}", flush=True)
    out = {}
    for q in qs:
        r = c.search(ns(q["buyer"], q["as_of"]), query=q["text"], limit=10)
        out[q["id"]] = [h.memory or h.chunk for h in r.results if h.memory or h.chunk]
    f.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for b, as_of in snaps:  # tidy the user's account; results are cached above
        try:
            c.namespaces.delete(ns(b, as_of))
        except NotFoundError:  # empty snapshots never got a namespace
            pass
    return out
