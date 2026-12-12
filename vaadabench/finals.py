"""Build a frozen SIE retrieval index from public synthetic phrases only."""
import json
from pathlib import Path

if __name__ == "__main__":
    import os
    os.environ["BAHI_SYNTHETIC_BENCHMARK"] = "1"

from bahi import memory, sie
from docs.bahi_replay import COMPLAINTS, CONTROLS

SAMPLES = [
    "Abhi chaar hazaar, Monday ko chaalis hazaar. Maal bhej do.",
    "Payment bhej diya, screenshot dekh lo.",
    "Monday ko de dunga, par aapne rate galat lagaya.",
    "Bank ka server kharab hai.",
    "Maal kharab hai.",
    "अभी चार हज़ार रुपये भेज देता हूँ, और बाकी चालीस हज़ार सोमवार को दे दूँगा।",
    "Maine payment kar diya, naya maal bhej do.",
    "Please stop calling me.",
    "Kal pakka payment kar dunga.",
    "Aadha maal damaged aa gaya hai, photos bhej raha hoon. Replacement aane tak payment hold pe rahega.",
    "yaar 40 bag phate hue the is consignment mein, pehle ye settle karo baaki baad mein",
]


def build():
    if not sie.ONLINE:
        raise SystemExit("SIE credentials required to refresh synthetic index")
    phrases = COMPLAINTS + CONTROLS + SAMPLES
    labels = [(label, text) for label, texts in memory.SEEDS.items() for text in texts]
    # Contrast delivery complaints with routine banking issues and negations.
    labels.extend([("dispute", "Invoice amount is wrong, please correct the rate"),
                   ("dispute", "The dispatch was short. Some items were never delivered."),
                   ("acknowledgement", "Nothing was broken, we received the full shipment."),
                   ("excuse", "Online banking is down, payment delayed.")])
    vectors = sie.embed([text for _, text in labels])
    queries = sie.embed(phrases, query=True)
    rows = {}
    for phrase, query in zip(phrases, queries):
        top = sorted(range(len(labels)), key=lambda i: -sie.hybrid(query, vectors[i]))[:6]
        hits = [labels[i] for i in top]
        best = sie.rerank(phrase, [t for _, t in hits], 2)
        rows[phrase] = [hits[i] for i in best]
    for group in (COMPLAINTS, CONTROLS):
        print("Top reranked dispute", sum(rows[q][0][0] == "dispute" for q in group), "/", len(group))
    result = {"encoder": sie.EMBED, "reranker": sie.RERANK, "hits": rows}
    Path("web/api/_evidence.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    build()
