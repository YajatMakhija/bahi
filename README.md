# Bahi + VaadaBench

**Bahi** is a memory engine and agent for Indian trade credit. It turns Hinglish WhatsApp chats and voice notes into tracked promises with full history. Its agent, **Munim**, decides who to chase, how firmly, and whether to give credit. **VaadaBench** (*vaada* = promise) is a benchmark for commitment memory in code-mixed business chats.

> Code decides the facts; the LLM decides what to say.

Infer-a-Thon Track 1 (Agentic Businesses in India), Geek Room × Superlinked.

**Live demo:** [bahi-nu.vercel.app](https://bahi-nu.vercel.app): a shop owner's morning queue, buyer chats and a voice call, replayed from real Bahi outputs on sample data ([web/](web/), rebuilt with `uv run python web/export.py`).

**Pitch deck:** [PDF](docs/Bahi_Pitch_Deck.pdf) · [HTML](docs/Bahi_Pitch_Deck.html) · [slide sources](docs/deck/)

## Run

```bash
cp .env.example .env              # set SIE_API_KEY
uv sync
uv run python -m vaadabench.gen --split dev            # demo company: Ratan Bags, 7 buyers, 3 months
uv run python -m vaadabench.gen --split test --seeds 5  # randomized names, amounts and dates
uv run python -m tests.test_core                       # dates, lifecycle, traps
uv run python -m vaadabench.run --split test           # leaderboard -> results/test/
uv run streamlit run app.py                            # UI
uv run python -m bahi.mcp_server                       # MCP tools over stdio
```

Without `SIE_API_KEY`, everything still runs with offline fallbacks (keyword classifier, hashed embeddings, template drafts). The leaderboard needs an LLM.

## Results (VaadaBench test, 3 seeds, ~300 questions, GLM-5.3-Flash + SIE Serverless)

| Memory system | Overall (95% CI) | Commitment state | Decisions | Tokens/question |
|---|---|---|---|---|
| **Bahi** | **84%** (80-88%) | **73%** | 71% | **848** |
| [Mem0](https://github.com/mem0ai/mem0) (open source) | 83% (78-87%) | 61% | **75%** | 1,023 |
| [Supermemory](https://supermemory.ai) (hosted) | 83% (79-88%) | **77%** | 58% | 1,141 |
| RAG per buyer | 82% (77-86%) | 73% | 60% | 1,021 |
| Full-context LLM | 79% (75-83%) | 71% | 48% | 3,873 |
| Plain RAG | 62% (57-68%) | 20% | 56% | 1,729 |

Bahi, Mem0 and Supermemory are tied overall (the intervals overlap), and each wins somewhere. Supermemory tracks promise state best (77% vs Bahi 73%, Mem0 61%) but is the weakest of the three on decisions (58%) and on abstention (62%: it answers when the chats don't say). Mem0 decides best (75% vs Bahi 71%). Bahi is the only one that is strong on both state and decisions, and it uses the fewest tokens (848 per question vs 1,023 and 1,141). Mem0 and Supermemory each need an LLM pass over every buyer's chat to build memory (Supermemory runs it on its own servers); Bahi builds its memory with small SIE models and sends 18% of messages to the LLM. Run it yourself: `uv run --extra baselines python -m vaadabench.run --split test --seeds 3 --oss mem0,supermemory` (Supermemory needs `SUPERMEMORY_API_KEY`).

- Drafts with wrong numbers: Munim 0/20, ReAct 16/22, Munim without self-check 9/21.
- Credit negotiation: correct outcome 94% (Munim) vs 61% (LLM-only negotiator), 13x fewer tokens; 2 of 15 false claims got through.
- Full tables and charts: [results/test/leaderboard.md](results/test/leaderboard.md). Whole run cost about $1 of SIE credits.

## How SIE is used

All of it runs on SIE Serverless under one API key.

| Step | SIE model | Call |
|---|---|---|
| Classify each message (10 labels) | `BAAI/bge-m3` nearest-neighbour over seed examples | `encode` |
| Amount and date spans in promises | `urchade/gliner_multi-v2.1` | `extract` |
| Hybrid retrieval (meaning + exact amounts and names) | `BAAI/bge-m3` dense + sparse | `encode` |
| Evidence reranking (top 30 → 5) | `Qwen/Qwen3-Reranker-0.6B` | `score` |
| Hinglish drafts and benchmark answers | `zai-org/GLM-5.3-Flash` | OpenAI-compatible chat |
| Voice: buyer's spoken reply → text | `openai/whisper-large-v3-turbo` | `/v1/audio/transcriptions` |

Date resolution ("15 tarikh", "Monday pakka", "Diwali ke baad"), promise status, reliability and policy are plain code in [bahi/rules.py](bahi/rules.py) and [bahi/memory.py](bahi/memory.py).

## Layout

- `bahi/rules.py`: the promise lifecycle (open, kept, partially_kept, broken, superseded, vague), FIFO ledger, reliability, collection and credit policy
- `bahi/memory.py`: parse WhatsApp exports, classify (SIE), extract, store facts with sources, hybrid retrieval and rerank
- `bahi/munim.py`: decision loop with trace, self-check on every number in a draft, credit negotiation with claim checking
- `bahi/mcp_server.py`: `get_party_context`, `check_credit_risk`, `log_commitment`
- `vaadabench/gen.py`: seeded persona scripts → Hinglish chats, ledger, questions, exact answers (8 categories, no LLM judge)
- `vaadabench/run.py`: full-context LLM vs plain RAG vs Bahi, all on the same LLM and the same questions
- `app.py`: queue, timeline with time slider, negotiation, voice call, leaderboard

## Honest limits (MVP)

- Chats are rendered from Hinglish templates, not by an LLM, so the phrasing is less varied than real chats.
- The ground truth uses the same policy rules that Bahi applies. The benchmark tests whether a system reads the chats correctly; the policy is given to every system in its prompt.
- The plain RAG baseline retrieves across all buyers (no buyer filter). A filtered RAG baseline and Graphiti are next.
- Negotiation uses A2A-style task states (`input-required` / `completed`) in-process; the a2a-sdk wire server is next.
- Buyer-agent claims are extracted with regex. A SIE zero-shot classifier is next.
