"""Bahi private demo server. Run uvicorn bahi.server:app on loopback.
The Vercel deployment only contains the stateless synthetic case reducer and UI.
"""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from bahi import vapi
from web.api.case import replay, SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DB = ROOT / ".cache" / "cases.sqlite"
vapi._refresh_env()
app = FastAPI(title="Bahi", docs_url=None, redoc_url=None, openapi_url=None)


def connect():
    DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB, timeout=10)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, state TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS receipts (case_id TEXT, event TEXT, PRIMARY KEY(case_id,event));
        CREATE TABLE IF NOT EXISTS voices (hash TEXT PRIMARY KEY, case_id TEXT, expires INTEGER);
    """)
    return db


def transact(key, event=None, version=None, receipt=None):
    """Owner-only case store. Persist projections, not transcripts or credentials."""
    from web.api.case import step, contact_allowed
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT state FROM cases WHERE id=?", (key,)).fetchone()
        s = json.loads(row[0]) if row else replay([])
        if event is None:
            return s
        if receipt and not db.execute("INSERT OR IGNORE INTO receipts VALUES(?,?)", (key,receipt)).rowcount:
            return s
        if version is not None and version != s["version"]:
            raise HTTPException(409, "Case changed. Refresh and check this action again.")
        if s["version"] >= 300:
            raise HTTPException(409, "Start a fresh demo case")
        try:
            step(s, event)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        s["reply"], s["contact"] = SCRIPTS[s["script"]], contact_allowed(s)
        from datetime import date
        s["days"] = (date.fromisoformat(s["today"]) - date(2026, 8, 30)).days
        db.execute("INSERT OR REPLACE INTO cases VALUES(?,?)", (key,json.dumps(s)))
        return s


def owner(request):
    secret = os.getenv("BAHI_OWNER_TOKEN", "")
    if len(secret) < 24 or not secrets.compare_digest(request.headers.get("authorization", ""), "Bearer " + secret):
        raise HTTPException(403, "Private owner access required")


@app.get("/api/health")
def health():
    return {"status":"ok", "mode":"synthetic", "generation":False}


@app.post("/api/case")
def simulate(data: dict):
    try:
        return replay(data.get("events"))
    except (ValueError, TypeError) as exc:
        raise HTTPException(400, "Invalid demo event") from exc


class Change(BaseModel):
    version: int = Field(ge=0)
    event: dict
    receipt: uuid.UUID


@app.get("/api/private/{key}")
def read_case(key: uuid.UUID, request: Request):
    owner(request)
    return transact(str(key))


@app.post("/api/private/{key}")
def update_case(key: uuid.UUID, change: Change, request: Request):
    owner(request)
    return transact(str(key), change.event, change.version, str(change.receipt))


@app.post("/api/private/{key}/call")
def call(key: uuid.UUID, request: Request):
    owner(request)
    cfg = vapi.config()
    if not cfg["demo_phone"] or not cfg["configured"] or not cfg["public_url"]:
        raise HTTPException(409, "Configure an authorized test phone and callback URL locally.")
    # A random, short-lived capability binds only to this synthetic account.
    handle = secrets.token_urlsafe(32)
    digest = hashlib.sha256(handle.encode()).hexdigest()
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT state FROM cases WHERE id=?", (str(key),)).fetchone()
        s = json.loads(row[0]) if row else replay([])
        if not s["contact"]:
            raise HTTPException(409, "Contact is paused")
        db.execute("DELETE FROM voices WHERE expires<=?", (time.time(),))
        if db.execute("SELECT 1 FROM voices LIMIT 1").fetchone():
            raise HTTPException(409, "A test call is already active")
        db.execute("INSERT INTO voices VALUES(?,?,?)", (digest,str(key),time.time()+360))
        s["attempts"] += 1
        s["version"] += 1
        s["contact"] = s["attempts"] < 2
        db.execute("INSERT OR REPLACE INTO cases VALUES(?,?)", (str(key),json.dumps(s)))
    try:
        return vapi.place_call(cfg["demo_phone"], cfg["public_url"], handle, "voice", SCRIPTS["welcome"])
    except Exception as exc:
        with closing(connect()) as db, db:
            db.execute("DELETE FROM voices WHERE hash=?", (digest,))
        raise HTTPException(502, "Test call failed. Check the private Vapi configuration.") from exc


@app.post("/api/vapi/s/{handle}/voice/chat/completions")
async def voice(handle: str, request: Request):
    digest = hashlib.sha256(handle.encode()).hexdigest()
    with closing(connect()) as db:
        row = db.execute("SELECT case_id FROM voices WHERE hash=? AND expires>?", (digest,time.time())).fetchone()
    if not row:
        raise HTTPException(403, "Unknown or expired call")
    body = await request.json()
    messages = body.get("messages", [])
    text = vapi.extract_last_user_text(messages)
    if text:
        rid = hashlib.sha256((digest + json.dumps(messages, sort_keys=True)).encode()).hexdigest()
        state = transact(row[0], {"kind":"chat","text":text}, receipt=rid)
        reply = state["reply"]
    else:
        state = transact(row[0])
        reply = state["reply"] if state["stopped"] or state["review"] or state["dispute"] else SCRIPTS["welcome"]
    if body.get("stream", True):
        return StreamingResponse(vapi.sse_stream(reply), media_type="text/event-stream")
    return vapi.json_completion(reply)


@app.get("/")
@app.get("/deck")
def index():
    return FileResponse(WEB / "index.html")


@app.get("/{asset}")
def assets(asset: str):
    if asset not in {"index.html", "dashboard.html", "styles.css", "app.js", "truck.svg",
                     "tech.html", "buyer.html", "Bahi_Pitch_Deck.pdf", "demo.mp4", "demo.jpg",
                     "portfolio.json", "deck.js", "demo.html"}:
        raise HTTPException(404)
    return FileResponse(WEB / asset)
