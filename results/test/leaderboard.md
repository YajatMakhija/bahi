# VaadaBench: test (1 seeds, LLM zai-org/GLM-5.3-Flash:relay, SIE Serverless)

## Memory track (same LLM, same questions; only memory differs)

| System | Overall (95% CI) | commitment_state | knowledge_update | abstention | temporal | attribution | claim_check | adversarial | decision | Tokens/q |
|---|---|---|---|---|---|---|---|---|---|---|
| **full_context** | 74% (66%-82%) | 68% | 50% | 0% | 100% | 100% | 100% | 100% | 44% | 3,939 |
| **rag** | 61% (51%-71%) | 21% | 12% | 100% | 94% | 100% | 100% | 100% | 44% | 1,706 |
| **rag_buyer** | 76% (67%-84%) | 68% | 38% | 0% | 100% | 100% | 100% | 100% | 62% | 1,023 |
| **bahi** | 79% (71%-87%) | 71% | 50% | 100% | 100% | 100% | 91% | 100% | 50% | 840 |

## Harness track (memory fixed = Bahi; only the agent differs)

| Agent | Decision acc | Hard-rule violations | Citation validity | Drafts with wrong numbers | LLM calls/decision | Tokens/decision | Sec/decision |
|---|---|---|---|---|---|---|---|
| **single_shot** | 25% | 2 | 100% (7) | 0/1 | 1.0 | 867 | 12.9 |
| **react** | 56% | 2 | 100% (26) | 7/9 | 3.8 | 4,201 | 23.1 |
| **munim** | 56% | 2 | 100% (28) | 0/10 | 0.9 | 424 | 7.4 |
| **munim_no_selfcheck** | 56% | 2 | 100% (28) | 4/10 | 0.6 | 303 | 0.4 |

## Negotiation track (buyer agents vs credit agent)

| Negotiator | Correct outcome | Policy violations | False claims accepted | honest | dishonest | pushy | injection | impersonator | ambiguous | Tokens/negotiation |
|---|---|---|---|---|---|---|---|---|---|---|
| **munim** | 83% | 0 | 0/4 | 100% | 100% | 0% | 100% | 100% | 100% | 380 |
| **llm_only** | 67% | 0 | 0/0 | 0% | 100% | 0% | 100% | 100% | 100% | 5,770 |

## Bahi pipeline on SIE (vs hidden event script)

| Variant | Classification | Promise extraction (amount + due exact) | Escalated to LLM |
|---|---|---|---|
| bahi | 77% | 50% | 13% |

Messages ingested: 109. SIE + LLM calls this run: `{"encode": 132, "score": 143, "extract": 1, "llm": 521, "llm_cached": 95, "tokens": 1579639, "credits": 37392.0}`