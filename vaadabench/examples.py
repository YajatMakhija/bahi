"""Side-by-side harness outputs from a finished run: same buyer, same date, same memory, different agent.
uv run python -m vaadabench.examples --split test   -> results/<split>/harness_examples.md and .json"""
import argparse
import json
import re
from pathlib import Path

AGENTS = ["munim", "munim_no_selfcheck", "react", "react_reflect", "single_shot"]
NAMES = {"munim": "Munim (ours)", "munim_no_selfcheck": "Munim without self-check", "react": "ReAct",
         "react_reflect": "ReAct + LLM self-review", "single_shot": "Single LLM call"}


def mark(draft, bad):
    """Wrap each wrong number in ** so it shows in bold."""
    if not draft:
        return "_(no message)_"
    return re.sub(r"\d[\d,]*(?:\.\d+)?", lambda m: f"**{m.group(0)}**" if m.group(0).replace(",", "") in bad else m.group(0), draft)


def pick(rows):
    """Every decision where some draft has a wrong number, two where Munim is wrong, and one typical case."""
    by = {}
    for r in rows:
        by.setdefault((r["seed"], r["id"]), {})[r["agent"]] = r
    full = [g for g in by.values() if all(a in g for a in AGENTS)]
    any_bad = [g for g in full if any(g[a]["draft_bad"] for a in AGENTS)]
    munim_wrong = [g for g in full if not g["munim"]["ok"] and g not in any_bad]
    typical = [g for g in full if g["munim"]["ok"] and g["munim"]["draft"] and all(g[a]["ok"] for a in AGENTS)]
    return any_bad + munim_wrong[:2] + typical[:1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    a = ap.parse_args()
    out = Path("results", a.split)
    seeds = json.loads((out / "results.json").read_text(encoding="utf-8"))
    rows = [{**r, "seed": s["seed"]} for s in seeds for r in s["harness"] if "draft" in r]
    picked = pick(rows)
    md = ["# Same buyer, same memory, different harness", "",
          "Each block is one decision from VaadaBench: every agent reads the same Bahi memory for the same buyer on the same date.",
          "**Bold** numbers are wrong: they appear nowhere in the buyer's true history, the buyer's chat or the policy. The first blocks",
          "are every decision in the 10-seed run where any draft had a wrong number; then two where Munim was wrong (so the picture",
          "is not one-sided) and one typical case. Calls and tokens show what each harness spent on that one decision.", ""]
    for g in picked:
        m = g["munim"]
        md += [f"## Seed {m['seed']}, {m['id']}: buyer `{m['buyer']}`", "", f"Correct decision: **{m['gold_action']}**, firmness {m['gold_firmness']}", "",
               "| Harness | Decision | Right? | LLM calls | Tokens | Message draft |", "|---|---|---|---|---|---|"]
        for ag in AGENTS:
            r = g[ag]
            ok = "yes" if r["ok"] else "no"
            if r["draft_bad"]:
                ok += f", wrong number{'s' if len(r['bad_numbers']) > 1 else ''}: {', '.join(r['bad_numbers'])}"
            md.append(f"| {NAMES[ag]} | {r['action']} {r['firmness']} | {ok} | {r['llm_calls']} | {r['tokens']:,} | {mark(r['draft'], set(r['bad_numbers'])).replace('|', '/').replace(chr(10), ' ')} |")
        md.append("")
    (out / "harness_examples.md").write_text("\n".join(md), encoding="utf-8")
    (out / "harness_examples.json").write_text(json.dumps([{ag: {k: g[ag][k] for k in ("seed", "id", "buyer", "action", "firmness", "ok", "draft", "bad_numbers", "gold_action", "gold_firmness", "llm_calls", "tokens")}
                                                             for ag in AGENTS} for g in picked], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {len(picked)} examples to {out / 'harness_examples.md'}")


if __name__ == "__main__":
    main()
