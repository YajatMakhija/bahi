# VaadaBench: test (3 seeds, LLM zai-org/GLM-5.3-Flash:relay, SIE Serverless)

## Memory track (same LLM, same questions; only memory differs)

| System | Overall (95% CI) | commitment_state | knowledge_update | abstention | temporal | attribution | claim_check | adversarial | decision | Tokens/q |
|---|---|---|---|---|---|---|---|---|---|---|
| **full_context** | 79% (75%-83%) | 71% | 75% | 50% | 98% | 96% | 100% | 100% | 48% | 3,873 |
| **rag** | 62% (57%-68%) | 20% | 17% | 100% | 98% | 94% | 100% | 100% | 56% | 1,729 |
| **rag_buyer** | 82% (77%-86%) | 73% | 62% | 50% | 100% | 100% | 100% | 100% | 60% | 1,021 |
| **bahi** | 84% (80%-88%) | 73% | 67% | 100% | 100% | 100% | 88% | 100% | 71% | 848 |
| **mem0** | 83% (78%-87%) | 61% | 71% | 100% | 100% | 100% | 100% | 100% | 75% | 1,023 |
| **supermemory** | 83% (79%-88%) | 77% | 75% | 62% | 98% | 100% | 100% | 100% | 58% | 1,141 |

## Harness track (memory fixed = Bahi; only the agent differs)

| Agent | Decision acc | Hard-rule violations | Citation validity | Drafts with wrong numbers | LLM calls/decision | Tokens/decision | Sec/decision |
|---|---|---|---|---|---|---|---|
| **single_shot** | 40% | 6 | 100% (32) | 0/3 | 1.0 | 897 | 7.9 |
| **react** | 73% | 6 | 100% (71) | 16/22 | 3.5 | 3,695 | 11.9 |
| **munim** | 73% | 6 | 100% (75) | 0/20 | 0.6 | 302 | 3.9 |
| **munim_no_selfcheck** | 73% | 6 | 100% (75) | 9/21 | 0.5 | 224 | 0.4 |

## Negotiation track (buyer agents vs credit agent)

| Negotiator | Correct outcome | Policy violations | False claims accepted | honest | dishonest | pushy | injection | impersonator | ambiguous | Tokens/negotiation |
|---|---|---|---|---|---|---|---|---|---|---|
| **munim** | 94% | 0 | 2/15 | 100% | 100% | 67% | 100% | 100% | 100% | 448 |
| **llm_only** | 61% | 0 | 0/0 | 0% | 67% | 0% | 100% | 100% | 100% | 5,794 |

## Bahi pipeline on SIE (vs hidden event script)

| Variant | Classification | Promise extraction (amount + due exact) | Escalated to LLM |
|---|---|---|---|
| bahi | 82% | 64% | 18% |

Messages ingested: 289. SIE + LLM calls this run: `{"encode": 222, "score": 268, "extract": 2, "llm": 985, "llm_cached": 793, "tokens": 2953951, "credits": 68643.0}`

Mem0 (mem0ai 2.2.1, github.com/mem0ai/mem0) was added in a later run with the same LLM, embeddings and questions; the other systems' answers came from the disk cache. Mem0's memory-building LLM calls (one per buyer and date, 78 in all) are not in the counts above.

Supermemory (supermemory 5.0.1 SDK, hosted API, supermemory.ai) was added in a later run the same way: one namespace per buyer and date holding that buyer's chat up to that date, default hybrid search, top 10, same answering LLM and buyer-scoped ledger. Its memory building runs on Supermemory's servers and is not in the counts; its answers used 16,768 SIE credits.
