"""Bahi memory as MCP tools, so any agent (a voice caller, Claude, a buyer's ordering agent) can use it.

uv run python -m bahi.mcp_server        (stdio)
Same functions as the UI; no logic lives only here. Ambiguous names are refused, never guessed.
"""

from mcp.server.mcpserver import MCPServer

from bahi import rules, sie
from web.api.case import interpret, replay

if sie.BENCHMARK:
    raise RuntimeError("Start MCP without synthetic benchmark mode")
from bahi.memory import Memory

mem = Memory("bench/dev/0")
server = MCPServer("bahi")


def _one(ref):
    ids = mem.find_buyer(ref)
    if len(ids) != 1:
        raise ValueError("Unknown or ambiguous account. Supply name and city.")
    return ids[0]


@server.tool()
def get_party_context(buyer: str) -> dict:
    """Get a minimal synthetic case decision without raw messages or account figures."""
    bid = _one(buyer)
    st = mem.state(bid)
    action, _ = rules.decide(st)
    return {"account": "synthetic", "action": action, "disputed": bool(st["open_disputes"]),
            "verification_pending": bool(st["unverified_recent"])}


@server.tool()
def check_credit_risk(buyer: str, amount: int, days: int) -> dict:
    """approve / decline / counter for a new credit request, with reasons and source ids."""
    bid = _one(buyer)
    st = mem.state(bid)
    return {"recommendation": rules.credit(st, amount, days)["decision"], "dispatch_authorized": False}


@server.tool()
def log_commitment(buyer: str, text: str) -> dict:
    """Classify a synthetic buyer reply. Only complaints can set a precautionary hold."""
    bid = _one(buyer)
    signal, offer, _ = interpret(text, mem.today)
    if signal in ("dispute", "review"):
        mem.facts[bid]["disputes"].append(dict(date=mem.today, src="mcp-review"))
    return {"signal": signal, "confirmation_required": bool(offer), "posted": False}


@server.tool()
def simulate_dispatch(events: list[str]) -> dict:
    """Replay synthetic event names. No real fulfillment or customer records."""
    state = replay([{"kind": k} for k in events])
    return {"gate": state["gate"], "reason": state["reason"], "simulated": True}


if __name__ == "__main__":
    server.run()
