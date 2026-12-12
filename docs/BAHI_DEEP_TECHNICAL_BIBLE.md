# Bahi · System boundaries

## From speech to dispatch

The [case reducer](../web/api/case.py) owns the dispatch demo. The Vercel route accepts a bounded sequence of simulated events. The browser retains that sequence in memory. Each response is a fresh projection. Anyone can simulate the owner in this public sandbox. It is unsuitable as an authorization system.

A chat can raise a complaint, record a claim, stop contact or propose a schedule. A chat cannot trigger a bank credit, approve an order or authorize a call. The money unit is paise. For a dated split, check both amounts and the gap, then confirm. Missing or ambiguous details require clarification. The demo handles selected scripts and number words. Always review the parsed amounts. Treat relative festival dates as estimates.

The fixture ledger starts on 20 Nov 2026. B-01 and B-02 each post ₹40,000 to INV-104 once. P-01 funds only the new order. A payment invalidates the old proposal so an owner must reconfirm remaining terms. A dispute or material change invalidates a pending release. Release requires full separate funding, no active hold and a current approval. The owner case file includes dates, balances, evidence, actions and a missing delivery proof flag.

The separate [receipt test harness](../bahi/proof.py) works with sample transcripts and a mock feed. Other uploads go to manual review. The older [memory simulator](../bahi/memory.py) and [rules](../bahi/rules.py) use integer rupees, not paise. Do not mix the two units. The current browser buttons simulate bank events directly.

## Superlinked and privacy

[Build script](../vaadabench/finals.py) embeds a public, synthetic library and the demo queries with BGE-M3. It ranks by dense cosine plus half the sparse dot product, reranks six candidates with Qwen3-Reranker-0.6B and saves two hits. The demo uses a case-insensitive exact lookup of that result. It does not rerun remote inference for private utterances. Missing hits fall back to local parsing. The trace names the path used. A top dispute match can trigger review. It cannot release a hold.

The SIE benchmark code is opt-in via BAHI_SYNTHETIC_BENCHMARK=1 for the synthetic evaluation process only. Do not enable it globally. The dashboard has no generative chat client or generation fallback. Browser speech uses the platform voice service. The visible zero count is a property of this fixed architecture, not an independent network audit. Real provider processing and retention need their own review.

## Local phone setup

1. Start from [.env.example](../.env.example) and store the private values only in the root .env. Choose a random BAHI_OWNER_TOKEN of at least 24 characters. Configure a consenting DEMO_PHONE, Vapi private key and phone number ID.
2. Run `uv run uvicorn bahi.server:app --host 127.0.0.1 --port 8000 --no-access-log`. Expose only the Vapi callback route through an HTTPS proxy. Set VAPI_PUBLIC_URL to its origin. Avoid logging callback paths because the expiring path contains a bearer capability.
3. Open the loopback dashboard and expand Private test phone. Enter the owner token, then use the configured test phone button. The phone action is private and can incur charges. Do not use a real customer.
4. The inline assistant uses the custom response adapter. A stored assistant cannot replace it. The server uses approved amount-free responses for the greeting, split, verification, complaint, stop and fallback. A random 360-second capability binds the callback to a case. The console polls a local SQLite projection. Token and raw utterance are not persisted in that projection. The call provider, ASR and TTS still process data. Confirm recording, logging, analysis and downstream settings before use.
5. The local store checks owner credentials, expected case version and request ID. Repeated bank events cannot double post. A failed call attempt can count against the contact cap. An opt-out stops future contact for that case. This is a single-operator test rig, not a multi-tenant service.

## Deployment and tests

The [deployment allowlist](../web/.vercelignore) excludes private services. Production deploys use the web directory. The private SQLite database stays in .cache. Use [test_finals.py](../tests/test_finals.py) for the revised controls and [test_core.py](../tests/test_core.py) for the original fixture lifecycle. Archive metrics with their original code version. The baseline 983 questions and current 24 challenge items have different denominators.

Before production banking use, add authenticated provider events, exact beneficiary/currency verification, reversal handling, durable allocation and role-based authorization, a persistent do-not-contact registry, verified delivery receipts, consent records and independent evaluation on unseen conversations. No cross-seller reputation report is published.
