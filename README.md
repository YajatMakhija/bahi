# Bahi

**Would you let this truck leave?** A buyer owes ₹80,000. Another ₹1,50,000 of goods is waiting at the gate. Bahi helps an Indian supplier decide whether to dispatch, acknowledge a dispute or wait for payment.

[Open the pitch deck](https://bahi-nu.vercel.app/) · [Play the buyer](https://bahi-nu.vercel.app/dashboard.html) · [Download the PDF](docs/Bahi_Pitch_Deck.pdf) · [Speaker notes](docs/BAHI_HUMAN_PITCH_SCRIPT.md)

![Bahi goods carrier at the gate](web/truck.svg)

Built for Superlinked × Geek Room Infer-a-Thon, Track 1. The demo uses fictional businesses, a simulated bank feed and a simulated warehouse. Use synthetic text only.

## Try the case

1. Open **Offer a split** on the dispatch desk. ₹4,000 now and ₹40,000 on Monday leave ₹36,000 unscheduled. Confirm the proposal. The cash balance is unchanged.
2. Submit a [screenshot](https://bahi-nu.vercel.app/dashboard.html?play=proof). Try dispatch. Post B-01 twice. Only the first credit reduces the invoice, leaving ₹40,000.
3. [Break a promise](https://bahi-nu.vercel.app/dashboard.html?play=silent). Automated collection stops. Open the case file to export the ledger, original messages, missing documents and next step.
4. [Dispute a bill](https://bahi-nu.vercel.app/dashboard.html?play=dispute). Test a reminder. Resolve the complaint through the owner workflow.
5. [Prepay separately](https://bahi-nu.vercel.app/dashboard.html?play=prepay), approve and release. Old invoice payments cannot also finance new stock.

The case starts on 20 November 2026. Verma Traders is interactive. The other six accounts are snapshots. Restart clears the public replay. No real transfers, calls, messages, filings or shipments are made by the public deployment.

## How the decision works

- [Case reducer](web/api/case.py) processes an ordered event list. Amounts are integer paise. Only named synthetic bank events can change the ledger. An owner approval becomes stale on material state changes.
- [SIE experiment](vaadabench/finals.py) runs BGE-M3 hybrid search and Qwen3 reranking over synthetic examples. The demo loads [the saved matches](web/api/_evidence.json) for 35 phrases. Unseen text follows local checks. No customer message goes to an external generation model in the dispatch desk.
- [Private server](bahi/server.py) adds version checks, SQLite transactions, per-case request deduplication and an optional [Vapi adapter](bahi/vapi.py). The public function is stateless. Its client-supplied history is a simulation, never a trusted payment feed.
- [MCP](bahi/mcp_server.py) exposes bounded synthetic tools including simulate_dispatch. It runs separately from the private store.
- [Technical notes](docs/BAHI_DEEP_TECHNICAL_BIBLE.md) explain the boundaries. [The original walkthrough](web/demo.mp4) and older Streamlit interface document earlier experiments. The current app replaces the original live race, cross-seller bureau, real QR and bulk outreach demos with a single controlled workflow.

## Run locally

Use Python 3.12+ and uv. No API keys are needed for the demo or offline tests.

```shell
uv sync --frozen
uv run uvicorn bahi.server:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [the deck](http://127.0.0.1:8000/) or [dashboard](http://127.0.0.1:8000/dashboard.html). The deck accepts arrow keys, swipe and D for the dashboard. Other commands are independent.

```shell
uv run python -m unittest tests.test_finals
uv run python -m tests.test_core
uv run python -X utf8 docs/bahi_replay.py
uv run python -m bahi.mcp_server
uv run python docs/deck/build.py
```

The deck source is [pitch.html](docs/deck/pitch.html) with [deck.css](docs/deck/deck.css). Print the generated HTML with backgrounds enabled at 1280 × 720 CSS pixels per page, no margins or headers, into both docs and web as Bahi_Pitch_Deck.pdf. Deploy the web directory with the Vercel CLI. Its allowlist excludes local configuration, Python experiments and unsanitized artifacts.

## What we measured

On 24 intentionally difficult synthetic lines, keywords flagged 3/12 complaints and 6/12 controls. The top SIE match caught 7/12 complaints with 3/12 false positives. These examples were written after examining the rules. They are a stress test, not blind evidence of general accuracy. Run `uv run python -m vaadabench.finals` with SIE_API_KEY to refresh those synthetic results. This may use credits.

[Historical VaadaBench results](results/test/leaderboard.md) cover 983 questions across 10 seeds. Bahi scored 85% overall compared with Supermemory at 86% and Mem0 at 84%. For collection action and firmness Bahi got 121/160, with one level of firmness tolerance. The original Munim missed 15 of 19 required holds. The 20 dispute messages had just two unique texts. The policy generated the answer key. See [raw results](results/test/results.json) and [evaluation code](vaadabench/run.py). Those results predate the revised policy. They do not certify this release or real-world recovery rates.

## Limits

The current workflow demonstrates a decision, not a production lending, banking or legal service. Public sample text goes to Vercel. Browser speech may use platform services. Configured test calls send audio through third-party speech providers. Review data handling, authentication, consent, reconciliation, settlement reversals and audit retention before any real deployment.
