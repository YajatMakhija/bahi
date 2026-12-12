"""Transport adapter for synthetic, owner-approved Vapi test calls.
An opaque, expiring handle binds the custom endpoint to a specific case.
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any, Iterator

import httpx

ROOT = Path(__file__).resolve().parent.parent
VAPI_API_BASE = "https://api.vapi.ai"
PHONE_RE = re.compile(r"^\+[1-9]\d{9,14}$")


def _refresh_env() -> None:
    """Reload .env so adding VAPI_* keys takes effect without restarting uvicorn."""
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v and (k.startswith("VAPI_") or k in {"DEMO_PHONE", "BAHI_OWNER_TOKEN"}):
            os.environ.setdefault(k, v)


def config() -> dict[str, Any]:
    _refresh_env()
    has_key = bool(os.getenv("VAPI_API_KEY", "").strip())
    has_phone_id = bool(os.getenv("VAPI_PHONE_NUMBER_ID", "").strip())
    return {
        "configured": has_key and has_phone_id,
        "has_key": has_key,
        "has_phone_id": has_phone_id,
        "public_url": os.getenv("VAPI_PUBLIC_URL", "").strip().rstrip("/"),
        "demo_phone": os.getenv("DEMO_PHONE", "").strip(),
        "assistant_id": os.getenv("VAPI_ASSISTANT_ID", "").strip(),
        "voice_provider": os.getenv("VAPI_VOICE_PROVIDER", "11labs").strip(),
        "voice_id": os.getenv("VAPI_VOICE_ID", "1qEiC6qsybMkmnNdVMbK").strip(),
        "transcriber_provider": os.getenv("VAPI_TRANSCRIBER_PROVIDER", "deepgram").strip(),
        "transcriber_model": os.getenv("VAPI_TRANSCRIBER_MODEL", "nova-3").strip(),
        "transcriber_lang": os.getenv("VAPI_TRANSCRIBER_LANG", "multi").strip(),
    }


def speech_clean(text: str) -> str:
    """Format Munim's Hinglish reply so TTS pronounces rupees and numbers naturally."""
    out = re.sub(r"[*_`]+", "", text or "").strip()
    out = re.sub(r"₹\s*([0-9,]+)(?!\s*rupaye\b)", r"\1 rupaye", out, flags=re.I)
    out = out.replace("₹", "rupaye ")
    out = re.sub(r"\s+", " ", out).strip()
    return out


def extract_last_user_text(messages: list[dict[str, Any]] | None) -> str:
    """Extract the most recent user utterance from an OpenAI-style messages array."""
    for m in reversed(messages or []):
        if m.get("role") != "user":
            continue
        content = m.get("content")
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, list):
            parts = [
                p.get("text", "")
                for p in content
                if isinstance(p, dict) and p.get("type") in ("text", "input_text")
            ]
            joined = " ".join(p.strip() for p in parts if p and p.strip()).strip()
            if joined:
                return joined
    return ""


def sse_stream(text: str, model: str = "bahi-munim-sie") -> Iterator[str]:
    """Stream an OpenAI-compatible chat.completion.chunk SSE response for Vapi."""
    cid = f"chatcmpl-{uuid.uuid4().hex[:16]}"
    created = int(time.time())

    def _chunk(delta: dict[str, Any], finish: str | None = None) -> str:
        payload = {
            "id": cid,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }
        return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

    yield _chunk({"role": "assistant", "content": ""})
    # Stream in short natural word groups so Vapi TTS begins speaking immediately.
    words = text.split(" ")
    buf: list[str] = []
    for i, w in enumerate(words):
        buf.append(w)
        if len(buf) >= 4 or i == len(words) - 1:
            piece = " ".join(buf) + ("" if i == len(words) - 1 else " ")
            yield _chunk({"content": piece})
            buf = []
    yield _chunk({}, finish="stop")
    yield "data: [DONE]\n\n"


def json_completion(text: str, model: str = "bahi-munim-sie") -> dict[str, Any]:
    """Standard non-streaming OpenAI chat.completion JSON response."""
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:16]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 0, "completion_tokens": len(text.split()), "total_tokens": len(text.split())},
    }


def build_assistant(
    public_url: str,
    session_id: str,
    buyer_id: str,
    first_message: str,
    cfg: dict[str, Any],
) -> dict[str, Any]:
    base = public_url.rstrip("/")
    llm_base = f"{base}/api/vapi/s/{session_id}/{buyer_id}"
    return {
        "name": "Bahi Munim",
        "firstMessage": speech_clean(first_message),
        "firstMessageMode": "assistant-speaks-first",
        "transcriber": {
            "provider": cfg["transcriber_provider"],
            "model": cfg["transcriber_model"],
            "language": cfg["transcriber_lang"],
        },
        "voice": {
            "provider": cfg["voice_provider"],
            "voiceId": cfg["voice_id"],
        },
        "model": {
            "provider": "custom-llm",
            "url": llm_base,
            "model": "bahi-munim-sie",
            "metadataSendMode": "off",
            "messages": [
                {
                    "role": "system",
                    "content": "Bahi Munim trade-credit collections agent powered by Superlinked SIE.",
                }
            ],
        },
        "artifactPlan": {"recordingEnabled": False, "loggingEnabled": False,
                         "transcriptPlan": {"enabled": False}},
        "analysisPlan": {"summaryPlan": {"enabled": False},
                         "successEvaluationPlan": {"enabled": False},
                         "structuredDataPlan": {"enabled": False}},
        "silenceTimeoutSeconds": 30,
        "maxDurationSeconds": 300,
    }


def place_call(
    to: str,
    public_url: str,
    session_id: str,
    buyer_id: str,
    first_message: str,
    assistant_id: str | None = None,
) -> dict[str, Any]:
    cfg = config()
    api_key = os.getenv("VAPI_API_KEY", "").strip()
    phone_id = os.getenv("VAPI_PHONE_NUMBER_ID", "").strip()
    if not api_key:
        raise ValueError("VAPI_API_KEY is missing in .env (use your Vapi Private API Key).")
    if not phone_id:
        raise ValueError("VAPI_PHONE_NUMBER_ID is missing in .env (copy the Phone Number ID from Vapi Dashboard -> Phone Numbers).")

    clean_to = re.sub(r"[\s\-()]", "", to or "")
    if not PHONE_RE.match(clean_to):
        raise ValueError("Phone number must be in E.164 format with country code, e.g. +919812345678")

    base = (public_url or cfg["public_url"]).strip().rstrip("/")
    if not base.startswith("https://"):
        raise ValueError("Public HTTPS tunnel URL is required (e.g. https://xxxx.trycloudflare.com or https://xxxx.ngrok-free.app).")
    if "localhost" in base or "127.0.0.1" in base:
        raise ValueError("Vapi cannot reach localhost. Start a tunnel (cloudflared tunnel --url http://localhost:8000) and paste the https:// URL.")

    llm_base = f"{base}/api/vapi/s/{session_id}/{buyer_id}"
    payload: dict[str, Any] = {
        "phoneNumberId": phone_id,
        "customer": {"number": clean_to},
    }

    # Stored assistants can change the script or model, so always use our adapter.
    payload["assistant"] = build_assistant(base, session_id, buyer_id, first_message, cfg)

    r = httpx.post(
        f"{VAPI_API_BASE}/call",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
        timeout=20.0,
    )
    if r.status_code >= 400:
        try:
            err = r.json()
            msg = err.get("message") or err.get("error") or str(err)
            if isinstance(msg, list):
                msg = "; ".join(str(x) for x in msg)
        except Exception:
            msg = r.text[:300]
        raise RuntimeError(f"Vapi API ({r.status_code}): {msg}")

    data = r.json()
    return {"ok": True, "call_id": data.get("id"), "status": data.get("status", "queued")}
