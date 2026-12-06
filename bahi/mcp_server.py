"""Bahi memory as MCP tools, so any agent (a voice caller, Claude, a buyer's ordering agent) can use it.

uv run python -m bahi.mcp_server        (stdio)
Same functions as the UI; no logic lives only here. Ambiguous names are refused, never guessed.
"""
from datetime import datetime

from mcp.server.mcpserver import MCPServer

from bahi import munim, rules
from bahi.memory import Memory, fmt

mem = Memory("bench/dev/0")
server = MCPServer("bahi")


def _one(ref):
    ids = mem.find_buyer(ref)
    if len(ids) != 1:
        raise ValueError(f"'{ref}' matches {[f'{mem.buyers[b]['name']} ({mem.buyers[b]['city']})' for b in ids] or 'nobody'}; give name and city")
    return ids[0]


@server.tool()
def get_party_context(buyer: str) -> dict:
    """Scores, open commitments, flags and the 5 most relevant messages (with source ids) for one buyer."""
    bid = _one(buyer)
    st = mem.state(bid)
    d = munim.decide(mem, bid)
    return {"buyer_id": bid, "balance": st["balance"], "overdue_days": st["overdue_days"], "reliability": st["reliability"],
            "promises": [{"stated": str(p["stated"]), "amount": p["amount"], "due": str(p["due"]), "status": p["status"], "source": p["src"]} for p in st["promises"]],
            "unverified_claims": [c["src"] for c in st["unverified_recent"]], "open_disputes": [x["src"] for x in st["open_disputes"]],
            "recommended": {"action": d["action"], "firmness": d["firmness"], "draft": d["draft_message"]}, "evidence": d["evidence"]}


@server.tool()
def check_credit_risk(buyer: str, amount: int, days: int) -> dict:
    """approve / decline / counter for a new credit request, with reasons and source ids."""
    bid = _one(buyer)
    st = mem.state(bid)
    return {"buyer_id": bid, **rules.credit(st, amount, days), "reasons": munim.reasons_for(st, None)}


@server.tool()
def log_commitment(buyer: str, text: str) -> dict:
    """Log what the buyer said (e.g. from a call). Returns the stored commitment and any promise it replaced."""
    bid = _one(buyer)
    m = mem.add_message(bid, f"(voice call) {text}", ts=datetime.combine(mem.today, datetime.now().time()).replace(microsecond=0))
    st = mem.state(bid)
    return {"message": fmt(m), "label": m["label"],
            "promises": [{"stated": str(p["stated"]), "amount": p["amount"], "due": str(p["due"]), "status": p["status"],
                          "replaced_by": p["replaced_by"], "source": p["src"]} for p in st["promises"]]}


if __name__ == "__main__":
    server.run()
