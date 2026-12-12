"""Offline diagnostics for the finals brief. Run with python -X utf8 docs/bahi_replay.py."""
import json
import os
import sys
from collections import Counter
from contextlib import chdir
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
HOLD = "hold_for_dispute"

# Synthetic stress examples written after inspecting the fallback. A positive
# means a current invoice or delivery complaint, independent of other intents.
# A negative does NOT imply permission to chase or to clear a previous hold.
COMPLAINTS = [
    "Aapke bill mein GST do baar jud gaya hai.",
    "Pachaas carton likhe hain, godown mein sirf chaalis utare.",
    "आधा माल भीगा हुआ मिला, पहले इसे वापस लीजिए।",
    "Ji kal paise bhej dunga, bas rate galat laga hai us bill pe.",
    "Delivery slip says signed but we never got this lot.",
    "Pichli supply damaged thi aur abhi tak credit note nahi mila.",
    "Size L bola tha, M bhej diya. Exchange karoge?",
    "Maal kharab hai, Monday ko baaki de denge.",
    "I paid the first bill. Why did you invoice me twice for the second?",
    "बिल में रेट गलत है, बाकी पेमेंट सोमवार को कर दूंगा।",
    "Do dabbe toote mile, photo dekho.",
    "Bhai zipper hi nahi chal rahi, iska kya karun?",
]
CONTROLS = [
    "Koi bag damaged nahi tha, sab theek hai.",
    "Replacement parts ki nayi rate list bhej do.",
    "Bank ka server kharab hai, thodi der mein try karta hoon.",
    "Bag phate nahi hain, quality achhi hai.",
    "Pehle payment settle karo bol rahe ho, UPI bhejo.",
    "Mere godown ka shutter kharab hai, kal aana.",
    "Bhai Friday tak transfer kar dunga.",
    "GST number dobara bhejna please.",
    "माल पूरा मिला है, धन्यवाद।",
    "Can I order forty more next week?",
    "Kal ka payment check kar lo.",
    "Friday tak possible nahi hai, agle hafte dekhte hain.",
]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    # Import outside the project cwd to avoid reading .env or reusing the SIE cache.
    sys.path.insert(0, str(ROOT))
    from bahi import memory, munim, proof, rules, sie

    if sie.ONLINE or sie.LLM_ON:
        raise RuntimeError("Offline only")
    scores = {method: Counter() for method in ("Saved Munim", "Offline rules", "Saved + hold veto")}
    phrases = Counter()
    for seed in read_json(ROOT / "results/test/results.json"):
        folder = ROOT / "bench/test" / seed["seed"]
        questions = {q["id"]: q for q in map(json.loads, (folder / "questions.jsonl")
                                              .read_text(encoding="utf-8").splitlines())}
        mem = memory.Memory(folder, classifier="keywords")
        for line in (folder / "hidden/messages.jsonl").read_text(encoding="utf-8").splitlines():
            msg = json.loads(line)
            if msg["label"] == "dispute":
                phrases[msg["text"]] += 1
        for row in seed["harness"]:
            if row["agent"] != "munim":
                continue
            q = questions[row["id"]]
            assert q["buyer"] == row["buyer"] and q["cat"] == "decision"
            state = mem.state(q["buyer"], date.fromisoformat(q["as_of"]))
            saved = row["action"], row["firmness"]
            offline = rules.decide(state)
            veto = offline if offline[0] == HOLD else saved
            truth = row["gold_action"], row["gold_firmness"]
            for method, (action, firmness) in zip(scores, (saved, offline, veto), strict=True):
                counts = scores[method]
                counts["n"] += 1
                counts["correct"] += action == truth[0] and abs(firmness - truth[1]) <= 1
                counts["exact"] += (action, firmness) == truth
                if truth[0] == HOLD:
                    counts["holds_needed"] += 1
                    counts["on_dispute_" + action] += 1
                elif action == HOLD:
                    counts["false_holds"] += 1
    for method, counts in scores.items():
        print(method, dict(counts))
    print("Dispute messages / unique texts", phrases.total(), len(phrases))
    print("Counterfactual replay only. Saved results were not regenerated.")
    for name, examples in (("Complaint", COMPLAINTS), ("Control", CONTROLS)):
        labels, _ = memory.classify(examples, mode="keywords")
        print(name, "tagged as dispute", labels.count("dispute"), "/", len(labels))

    mem = memory.Memory(ROOT / "bench/dev/0")
    st = mem.state("verma")
    print("Original balance / days overdue", st["balance"], st["overdue_days"])
    print("Credit request", rules.credit(st, 150000, 90))
    for amount in (82, 50000):
        draft = f"Please pay ₹{amount:,} today."
        print(draft, "flagged numbers", munim.self_check(draft, st, mem.buyers["verma"]))
    for text in ("अभी चार हज़ार रुपये भेज देता हूँ, और बाकी चालीस हज़ार सोमवार को दे दूँगा।",
                 "abhi 4000 baaki 40000 Monday"):
        print(text, memory.parse_split_payment(text, mem.today))
    # Use the existing synthetic fallback. No image recognition or external voice.
    for buyer in ("verma", "verma", "gupta"):
        before = mem.state(buyer)["balance"]
        result = proof.verify_proof(mem, buyer, b"", sample_id="normal_upi")
        print(buyer, result["verdict"], before, "->", mem.state(buyer)["balance"], result["reply"])


if __name__ == "__main__":
    keys = ("SIE_API_KEY", "SIE_URL", "LLM_API_KEY", "LLM_BASE_URL", "SARVAM_API_KEY")
    with TemporaryDirectory() as tmp, chdir(tmp), patch.dict(os.environ, dict.fromkeys(keys, "")):
        main()
