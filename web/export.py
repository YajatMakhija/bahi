"""Snapshot Bahi's real outputs on the demo dataset into web/data.json for the static demo site.
uv run python web/export.py   (uses SIE + the LLM once; the site itself calls nothing)"""
import json
from datetime import timedelta
from pathlib import Path

from bahi import munim, rules
from bahi.memory import Memory

ROOT = Path("bench/dev/0")
OUT = Path(__file__).with_name("data.json")
CALLER = "verma"
REPLIES = ["Monday ko pakka 80 hazar bhej dunga", "Aaj 30 hazar bhej diya hai, baaki 50 hazar 30 Nov tak",
           "Maal mein defect tha, 20 piece kharab nikle, pehle credit note do tab payment karunga"]


def promises(st):
    return [{k: str(p[k]) if p[k] is not None else None for k in ("stated", "due", "amount", "status", "src", "replaced_by")} | {"amount": p["amount"]}
            for p in st["promises"]]


def snapshot(mem, as_of):
    out = {}
    for b in mem.buyers:
        st, d = mem.state(b, as_of), munim.decide(mem, b, as_of)
        out[b] = {"balance": st["balance"], "overdue_days": st["overdue_days"], "reliability": st["reliability"], "years": st["years"],
                  "promises": promises(st), "action": d["action"], "firmness": d["firmness"], "draft": d["draft_message"],
                  "reasons": [{"text": r["text"], "src": r.get("source_message_id") or r.get("source")} for r in d["reasons"]]}
    return out


def main():
    mem = Memory(ROOT)
    dates = [mem.today - timedelta(days=n) for n in (63, 42, 28, 14, 7, 0)]
    snaps = {str(d): snapshot(mem, d) for d in dates}
    today = snaps[str(mem.today)]
    caller = CALLER
    voice = {"buyer": caller, "before": today[caller], "replies": []}
    for text in REPLIES:  # fresh memory each time: add_message changes it
        m2 = Memory(ROOT)
        msg = m2.add_message(caller, f"(voice call) {text}")
        st, d = m2.state(caller), munim.decide(m2, caller)
        voice["replies"].append({"text": text, "label": msg["label"], "promises": promises(st), "action": d["action"],
                                 "firmness": d["firmness"], "draft": d["draft_message"]})
    # the credit request in verma:10 ("150 hazar ka maal chahiye, payment 90 din mein"), judged by the same rule Munim uses
    req = next(m for m in mem.messages if m["buyer"] == caller and m["label"] == "credit_request")
    st = mem.state(caller, req["date"])
    story = {"credit": {"msg": req["id"], "amount": 150000, "asked_days": 90, **rules.credit(st, 150000, 90),
                        "reliability": st["reliability"], "balance": st["balance"], "overdue_days": st["overdue_days"]},
             "invoices": [{"id": i["id"], "date": str(i["date"]), "amount": i["amount"]} for i in mem.invoices[caller]]}
    data = {"seller": mem.seller, "today": str(mem.today), "dates": [str(d) for d in dates],
            "buyers": {b: {"name": p["name"], "city": p["city"]} for b, p in mem.buyers.items()},
            "messages": [{"id": m["id"], "buyer": m["buyer"], "ts": m["ts"].strftime("%d %b %Y %H:%M"), "date": str(m["date"]),
                          "speaker": m["speaker"], "text": m["text"], "label": m["label"]} for m in mem.messages],
            "payments": {b: [{"date": str(p["date"]), "amount": p["amount"]} for p in mem.payments[b]] for b in mem.buyers},
            "snapshots": snaps, "voice": voice, "story": story}
    OUT.write_text(json.dumps(data, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB), {len(dates)} dates, {len(mem.buyers)} buyers, caller={caller}")


if __name__ == "__main__":
    main()
