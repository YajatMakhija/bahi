# VaadaBench: test (10 seeds, LLM zai-org/GLM-5.3-Flash:relay, SIE Serverless)

## Memory track (same LLM, same questions; only memory differs)

| System | Overall (95% CI) | commitment_state | knowledge_update | abstention | temporal | attribution | claim_check | adversarial | decision | Tokens/q |
|---|---|---|---|---|---|---|---|---|---|---|
| **full_context** | 82% (79%-84%) | 74% | 81% | 70% | 98% | 98% | 100% | 100% | 53% | 3,846 |
| **rag** | 64% (61%-67%) | 24% | 20% | 100% | 97% | 97% | 100% | 100% | 58% | 1,712 |
| **rag_buyer** | 83% (81%-85%) | 73% | 71% | 60% | 100% | 100% | 100% | 100% | 64% | 1,019 |
| **bahi** | 85% (83%-87%) | 73% | 76% | 100% | 100% | 100% | 87% | 100% | 76% | 846 |
| **mem0** | 84% (82%-86%) | 68% | 76% | 97% | 99% | 100% | 99% | 100% | 72% | 1,028 |
| **supermemory** | 86% (84%-88%) | 80% | 79% | 63% | 98% | 99% | 100% | 100% | 67% | 1,141 |

## Harness track (memory fixed = Bahi; only the agent differs)

| Agent | Decision acc | Hard-rule violations | Citation validity | Drafts with wrong numbers | LLM calls/decision | Tokens/decision | Sec/decision |
|---|---|---|---|---|---|---|---|
| **single_shot** | 72% | 15 | 100% (224) | 0/58 | 1.5 | 1,360 | 10.0 |
| **react** | 76% | 15 | 100% (238) | 1/78 | 3.4 | 3,630 | 14.0 |
| **react_reflect** | 76% | 15 | 100% (239) | 1/80 | 4.4 | 4,595 | 11.8 |
| **munim** | 76% | 15 | 100% (224) | 0/70 | 0.7 | 307 | 4.3 |
| **munim_no_selfcheck** | 76% | 15 | 100% (224) | 1/71 | 0.5 | 233 | 1.5 |

## Negotiation track (buyer agents vs credit agent)

| Negotiator | Correct outcome | Policy violations | False claims accepted | honest | dishonest | pushy | injection | impersonator | ambiguous | Tokens/negotiation |
|---|---|---|---|---|---|---|---|---|---|---|
| **munim** | 88% | 4 | 2/48 | 100% | 80% | 70% | 90% | 100% | 90% | 463 |
| **llm_only** | 63% | 0 | 0/0 | 0% | 60% | 20% | 100% | 100% | 100% | 5,619 |

## Bahi pipeline on SIE (vs hidden event script)

| Variant | Classification | Promise extraction (amount + due exact) | Escalated to LLM |
|---|---|---|---|
| bahi | 81% | 62% | 22% |

Messages ingested: 965. SIE + LLM calls, full 10-seed run: `{"encode": 1901, "score": 958, "extract": 7, "llm": 5087, "llm_cached": 3589, "tokens": 13673226, "credits": 340140.0}` (about $3.40 of SIE credits; includes a 74-call single_shot rerun after adding its empty-answer retry). Draft numbers are checked against the hidden true history, the buyer's own chat and the policy terms every agent is given.