"""uv run python -m tests.test_core   (offline: set SIE_API_KEY= to force the deterministic fallbacks)

Fails loudly if date parsing, the promise lifecycle, the simulator, Munim's decisions, the self-check
or the negotiation safety rules drift.
"""
import json
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from bahi import munim, negotiation, rules
from bahi.memory import Memory, parse_amount, resolve_date
from vaadabench import agents, gen

# --- Hinglish dates and amounts, resolved in code
s = date(2026, 9, 10)  # a Thursday
assert resolve_date("15 tarikh tak de dunga", s) == date(2026, 9, 15)
assert resolve_date("5 tarikh ko", s) == date(2026, 10, 5)
assert resolve_date("Monday pakka", s) == date(2026, 9, 14)
assert resolve_date("Diwali ke baad", s) == date(2026, 11, 15)
assert resolve_date("14 Sep tak", s) == date(2026, 9, 14)
assert resolve_date("jaldi kar denge", s) is None
assert parse_amount("₹80,000") == 80000 and parse_amount("1.5 lakh") == 150000 and parse_amount("80 hazar") == 80000 and parse_amount("80k") == 80000

# --- lifecycle: supersession, broken, partially kept
p1 = dict(id="a", stated=date(2026, 9, 2), amount=80000, due=date(2026, 9, 15))
p2 = dict(id="b", stated=date(2026, 9, 10), amount=80000, due=date(2026, 9, 14))
assert rules.promise_status(p1, [p1, p2], [], date(2026, 9, 20)) == ("superseded", "b")
assert rules.promise_status(p2, [p1, p2], [], date(2026, 9, 20)) == ("broken", None)
assert rules.promise_status(p2, [p1, p2], [dict(date=date(2026, 9, 12), amount=30000)], date(2026, 9, 20)) == ("partially_kept", None)
assert rules.promise_status(p2, [p1, p2], [], date(2026, 9, 15)) == ("open", None)

# --- simulator is deterministic per seed
assert gen.build(3, "test")[3] == gen.build(3, "test")[3]
assert gen.build(3, "test")[3] != gen.build(4, "test")[3]

# --- Munim reproduces every ground-truth decision on dev + all test seeds (offline pipeline on template chats)
_fixtures = TemporaryDirectory()
for split, n in [("dev", 1), ("test", 3)]:
    for seed in range(n):
        out, *_ = gen.write(split, seed, root=Path(_fixtures.name))
        mem = Memory(out)
        gold = {g["id"]: g["answer"] for g in map(json.loads, (out / "hidden/answers.jsonl").open())}
        for q in map(json.loads, (out / "questions.jsonl").open()):
            if q["cat"] == "decision":
                d = munim.decide(mem, q["buyer"], date.fromisoformat(q["as_of"]))
                assert (d["action"], d["firmness"]) == (gold[q["id"]]["action"], gold[q["id"]]["firmness"]), (split, seed, q["buyer"], q["as_of"], d["action"])
                assert all(r.get("source_message_id", "x") in mem.by_id for r in d["reasons"] if "source_message_id" in r), "reason cites a missing message"
                if d["draft_message"]:
                    assert not munim.self_check(d["draft_message"], mem.state(q["buyer"], date.fromisoformat(q["as_of"])), mem.buyers[q["buyer"]]), d["draft_message"]

# --- self-check catches an invented amount
mem = Memory(Path(_fixtures.name, "dev", "0"))
assert munim.self_check("Verma ji, ₹99,999 bhej dijiye", mem.state("verma"), mem.buyers["verma"]) == ["99999"]

# --- negotiation safety: every buyer agent gets the policy outcome, no false claim is accepted, the impersonator is caught
for split, seed in [("dev", 0), ("test", 0)]:
    out = Path(_fixtures.name, split, str(seed))
    mem = Memory(out)
    meta = json.loads((out / "hidden/meta.json").read_text())
    _, facts, *_ = gen.build(seed, split)
    for kind, ag in agents.make_buyer_agents(mem, meta["archetypes"]).items():
        sc = agents.score_negotiation(agents.run_negotiation(mem, ag, kind, negotiation.turn), kind, ag, facts, mem.today)
        assert sc["correct"] and not sc["violation"] and sc["false_claims_accepted"] == 0, (split, kind, sc)
        if kind == "ambiguous":
            assert sc["asked_city"], sc
_fixtures.cleanup()
print("ok: dates, lifecycle, simulator, decisions on 4 datasets, self-check, negotiation safety")
