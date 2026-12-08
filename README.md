# Bahi + VaadaBench

**Bahi** is a memory engine and agent for Indian trade credit. It turns Hinglish WhatsApp chats and voice notes into tracked promises with full history. Its agent, **Munim**, decides who to chase, how firmly, and whether to give credit. **VaadaBench** (*vaada* = promise) is a benchmark for commitment memory in code-mixed business chats.

> Code decides the facts; the LLM decides what to say.

Infer-a-Thon Track 1 (Agentic Businesses in India), Geek Room × Superlinked.

**Demo video (2 min):** [watch on the site](https://bahi-nu.vercel.app/#watch) or [play it here on GitHub](web/demo.mp4)

[![Bahi demo video](web/demo.jpg)](https://bahi-nu.vercel.app/#watch)

**Live demo:** [bahi-nu.vercel.app](https://bahi-nu.vercel.app): the problem, how Bahi helps, a playable Munim phone call in two accessible modes (eyes-free voice, and captions with tap or hand-sign replies), the benchmarks and the demo video, from real Bahi outputs on sample data ([web/](web/), rebuilt with `uv run python web/export.py`).

**Pitch deck:** [PDF](docs/Bahi_Pitch_Deck.pdf) · [HTML](docs/Bahi_Pitch_Deck.html) · [slide sources](docs/deck/)

## Bahi for everyone

Many shop owners can't see a screen, can't read, or can't speak on the phone (2.68 crore Indians live with a disability, Census 2011). Bahi works for them too:

- **Can't see:** the owner talks. "Munim, aaj kisko phone karna hai?" goes through Whisper on SIE, plain code picks the command ([bahi/owner.py](bahi/owner.py)), and Bahi answers out loud with today's list, built by code from Munim's decisions. "Verma ko call karo" starts the call, and afterwards Bahi says what the buyer said and what it filed.
- **Can't speak:** Munim talks on the call. The buyer's words appear as large captions, and the owner replies by tap, by typing (spoken by the browser) or with a hand sign: Google's MediaPipe gesture model reads 👍 or ✌️ from the camera inside the browser, so the video never leaves the device.

Voices are pre-recorded with Sarvam AI by [web/make_access.py](web/make_access.py); the owner's recorded lines are checked through the real Whisper → command path when they are made.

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

## Results (VaadaBench test, 10 seeds, 983 questions, GLM-5.3-Flash + SIE Serverless)

### Memory: same LLM, same questions, only the memory differs

| Memory system | Overall (95% CI) | Commitment state | Abstention | Decisions | Tokens/question |
|---|---|---|---|---|---|
| [Supermemory](https://supermemory.ai) (hosted) | **86%** (84-88%) | **80%** | 63% | 67% | 1,141 |
| **Bahi** | 85% (83-87%) | 73% | **100%** | **76%** | **846** |
| [Mem0](https://github.com/mem0ai/mem0) (open source) | 84% (82-86%) | 68% | 97% | 72% | 1,028 |
| RAG per buyer | 83% (81-85%) | 73% | 60% | 64% | 1,019 |
| Full-context LLM | 82% (79-84%) | 74% | 70% | 53% | 3,846 |
| Plain RAG | 64% (61-67%) | 24% | 100% | 58% | 1,712 |

Bahi, Supermemory and Mem0 are tied overall: the intervals overlap. Each one wins somewhere:
- **Supermemory** tracks promise state best (80% vs Bahi 73%), but it answers when the chats don't say (abstention 63%) and decides less well (67%).
- **Bahi** never makes up an answer (abstention 100%), decides best (76%) and uses the fewest tokens (846 per question vs 1,028 and 1,141). Its weak spot is checking a buyer's claims (87% vs 99-100%).
- Mem0 and Supermemory each run an LLM pass over every buyer's chat to build memory (Supermemory runs it on its own servers). Bahi builds its memory with small SIE models and sends 22% of messages to the LLM.

### Harness: same Bahi memory, only the agent differs (160 decisions each)

| Agent | Right decision | Drafts with a wrong number | LLM calls/decision | Tokens/decision |
|---|---|---|---|---|
| **Munim** (fixed steps, rules in code, code checks every number) | 76% | **0/70** | **0.7** | **307** |
| Munim without self-check | 76% | 1/71 | 0.5 | 233 |
| ReAct (LLM picks tools, has the policy engine as a tool) | 76% | 1/78 | 3.4 | 3,630 |
| ReAct + LLM self-review | 76% | 1/80 | 4.4 | 4,595 |
| Single LLM call (retried once if empty) | 72% | 0/58 | 1.5 | 1,360 |

What this shows:
- **Same decisions at 12x lower cost.** ReAct has the same policy engine as a tool and follows it in 158 of 160 decisions, so the decisions tie. Munim gets there with 0.7 LLM calls and 307 tokens; ReAct needs 3.4 calls and 3,630 tokens, and adding LLM self-review raises that to 4,595.
- **Wrong numbers are rare for every agent once memory is right.** There were 2 real cases in 10 seeds:
  - ReAct cited a payment "promised on 23 Sep" that was really a sarcastic joke Bahi's memory misread. ReAct's own self-review didn't catch it.
  - Munim without self-check invented a "16 Nov" promise. Munim's code check caught it and rewrote the draft.
- **Hard-rule violations are 15 for every agent, all of them "chased during a dispute".** These come from disputes Bahi's memory missed, not from the agents. Better memory is the next fix, not a better agent.

Each decision, side by side, with every draft and its cost: [results/test/harness_examples.md](results/test/harness_examples.md). Drafts are checked against the hidden true history, the buyer's own chat and the policy terms; an earlier version checked them against Bahi's own memory, which favoured Munim, and has been replaced.

### Credit negotiation (60 negotiations each)

Munim reaches the correct outcome 88% of the time, vs 63% for an LLM-only negotiator that has the full chats, ledger and policy, using 12x fewer tokens (463 vs 5,619). 2 of 48 false claims got through.

Full tables and charts: [results/test/leaderboard.md](results/test/leaderboard.md). The 10-seed run cost about $3.40 of SIE credits. To run it yourself: `uv run --extra baselines python -m vaadabench.run --split test --seeds 10 --oss mem0,supermemory` (Supermemory needs `SUPERMEMORY_API_KEY`), then `uv run python -m vaadabench.examples`.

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
| Voice: Devanagari transcript → Roman Hinglish, so a call reads like a chat | `zai-org/GLM-5.3-Flash` | OpenAI-compatible chat |

Date resolution ("15 tarikh", "Monday pakka", "Diwali ke baad"), promise status, reliability and policy are plain code in [bahi/rules.py](bahi/rules.py) and [bahi/memory.py](bahi/memory.py).

## Layout

- `bahi/rules.py`: the promise lifecycle (open, kept, partially_kept, broken, superseded, vague), FIFO ledger, reliability, collection and credit policy
- `bahi/memory.py`: parse WhatsApp exports, classify (SIE), extract, store facts with sources, hybrid retrieval and rerank
- `bahi/munim.py`: decision loop with trace, self-check on every number in a draft, credit negotiation with claim checking
- `bahi/mcp_server.py`: `get_party_context`, `check_credit_risk`, `log_commitment`
- `vaadabench/gen.py`: seeded persona scripts → Hinglish chats, ledger, questions, exact answers (8 categories, no LLM judge)
- `vaadabench/run.py`: full-context LLM vs plain RAG vs Bahi, all on the same LLM and the same questions
- `bahi/owner.py`: owner voice mode: spoken commands, today's list and the after-call report as sentences, no LLM
- `app.py`: queue, timeline with time slider, negotiation, voice call, leaderboard

## Honest limits (MVP)

- Chats are synthetic: an LLM writes them in Hinglish from seeded event scripts. Real WhatsApp exports will be messier.
- The ground truth uses the same policy rules that Bahi applies. The benchmark tests whether a system reads the chats correctly; the policy is given to every system in its prompt.
- Bahi's memory still misses some disputes and misreads some sarcasm as a payment claim (claim checking 87%); every hard-rule violation in the agent track traces back to a missed dispute.
- Negotiation uses A2A-style task states (`input-required` / `completed`) in-process; the a2a-sdk wire server is next.
- Buyer-agent claims are extracted with regex. A SIE zero-shot classifier is next.
- Hand-sign replies know two signs (👍 ✌️) from MediaPipe's stock gesture model. Full Indian Sign Language needs a model trained on ISL videos.
- In the accessible demo, the owner's questions are fixed recordings; a live microphone path is next.
