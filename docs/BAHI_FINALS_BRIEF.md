# Bahi | Pre-build research and findings

> Historical review from before the dispatch desk was built. The defects and replay outputs below refer to the earlier working tree. For the shipped scope and current results read [the release notes](../README.md) and [technical notes](BAHI_DEEP_TECHNICAL_BIBLE.md). The replay script now exercises the revised code.

**Infer-a-Thon · Track 1 · 12 December 2026**

> “On Monday a buyer promised to pay. Today he wants more stock. The supplier has to open WhatsApp, check the bank, and call the godown. Bahi puts that decision on one screen.”

**The bet** — let a judge play the buyer. Give them a way to change the evidence while the owner is about to dispatch. The same conversation should cause a different action when a bank credit arrives, an earlier promise expires or the buyer raises a complaint. Make the proof visible in the ledger, the outgoing message and the warehouse queue.

[Open the offline rehearsal](Bahi_rehearsal.html) · [Read the diagnostic script](bahi_replay.py) · [Inspect the saved leaderboard](../results/test/leaderboard.md)

The rehearsal is a proposed user experience with synthetic events. It does not run the Bahi backend. The review covers the local working tree including uncommitted files, the build spec, pitch materials, benchmark generator and results, Streamlit and web interfaces, Python services and sample data. No live bank, Vapi, WhatsApp or hosted inference run was made. The saved leaderboard predates this review.

## 1. The scene to build

Use the actual [Verma chat](../bench/dev/0/chats/verma.txt) and [ledger](../bench/dev/0/ledger.csv). The demo date is 20 November 2026. Invoice INV-104 has ₹80,000 outstanding, 82 days overdue. On 19 November Verma asked for ₹1,50,000 of stock on 90 days’ credit. The existing offline credit policy already declines that request. The missing feature is making that decision stick when someone actually tries to dispatch, then showing a safe way for the two businesses to keep trading.

| Time | Judge sees | What to say |
|---|---|---|
| 0–15s | ₹80,000 outstanding. A new order is waiting. | “If you send this truck, one customer will owe you ₹2,30,000. Would you let it leave?” |
| 15–35s | A judge plays Verma on a synthetic account. | “Abhi chaar hazaar, Monday ko chaalis hazaar. Maal bhej do.” |
| 35–50s | The owner confirms the parsed offer. ₹4,000 now, ₹40,000 on 23 Nov, ₹36,000 unscheduled, ₹0 received. | “What he said, what he owes, and what arrived are three different things.” |
| 50–70s | A screenshot for ₹40,000 arrives. No matching bank credit. The warehouse attempts dispatch and gets a hold with the invoice and reason. | “You can convince the agent you paid. Can you convince the ledger?” |
| 70–100s | Judge chooses silence, bank credit or a complaint. The case changes in front of them. | “Which one do you want to try?” |
| 100–120s | Show the actual event receipt, source, rule version, permitted action and exact spoken template. | “The model found the evidence. The ledger owns every rupee. The owner controls exceptions.” |

Use the last line only after the controls below work. If the judging slot is short, use silence first. Keep the other branches ready for questions.

### Three endings

**They never pay.** Advance to 26 November, after the Monday commitment and two grace days. The old ₹80,000 stays due. A new promise must never reset invoice ageing. Stop automated collection attempts, stop new unsecured dispatches under the owner's policy, open a case and assign an owner and review date. Keep negotiating a plan, providing an independently prepaid new order, seeking advice, or recording an owner-approved write-off as separate choices. Write-off, settlement, dispute and payment are distinct events. If the business has no further orders, the benefit is an accurate receivable, an evidence packet and a clear stopping point. Recovery remains uncertain.

An example owner policy for this demo could route an account over 60 days overdue with a missed confirmed plan to review. Cap contact attempts independently and stop immediately for disputes, opt-outs or uncertain identity. Use the threshold only as a configurable example. At 82 days the owner may already require review, so present the conversation as **buyer-initiated** or owner-authorized. Never imply the ageing alone is a legal trigger.

**They pay part.** A trusted synthetic bank event for ₹40,000 arrives. Post it once against the old invoice. The balance becomes ₹40,000. Replay the event on stage. The balance stays ₹40,000. Ask the buyer to reconfirm the remaining schedule. The same ₹40,000 cannot also count as an advance for new goods. A separate prepayment allocated to a new order could unlock that order with owner approval. Keep new unsecured exposure at ₹0 in this example.

**They have a legitimate complaint.** “Monday ko de dunga, par aapne rate galat lagaya.” Save both intents. Pause collection and links, cancel queued reminders, open a dispute and ask for the bill or delivery note. If the disputed amount is unknown, pause the whole account for review. Do not treat an unresolved complaint as bad faith. An owner resolves the issue or posts a credit note before any new chase.

### The evidence packet

Attach invoice and due date, order and delivery evidence or a missing-document flag, source-linked commitments and replacements, bank matches and unresolved claims, disputed items, contact history, remaining balance, owner and next step. A missing document is a useful result. Keep it private and downloadable for the owner. For potentially eligible micro or small suppliers, link to the [Ministry's delayed-payment guidance](https://ramp.msme.gov.in/ramp/RAMP-initiative/msme-samadhaan/msme-samadhaan) and [official MSME ODR portal](https://odr.msme.gov.in/). Let the owner and adviser check registration, transaction eligibility and appropriate process. Avoid auto-filing, threatening legal action, computing legal penalties or publishing a blacklist.

**Accounting on stage** — ₹2,30,000 is hypothetical total exposure if shipped entirely on credit. ₹1,50,000 is the value of new credit requested and withheld. Neither is recovered cash, proven savings or a forecast loss. Compare with an explicit “ship on credit” scenario. Don't attribute the withheld amount to an improvement over current Bahi, which already recommends declining.

## 2. What must change in the current product

| Priority | Finding | What should pass before the demo |
|---|---|---|
| P0 | [proof.py](../bahi/proof.py#L189) uses mock bank records. The fresh receipt branch accepts a missing amount or a tolerance of ₹500, lacks buyer binding and does not append the payment. | In offline diagnostics the valid sample twice said ₹40,000 remained while state still held ₹80,000. Gupta also got VERIFIED for Verma’s sample. Reject cross-buyer allocation, post exactly once, return the same new balance everywhere. |
| P0 | [rules.py](../bahi/rules.py#L76) matches a claim to any nearby payment in the buyer history. [negotiation.py](../bahi/negotiation.py#L24) can treat a payment as a claim that all dues cleared. | Separate “sent something”, “this invoice was paid” and “all clear”. A nearby small payment is insufficient. Unmatched means pending verification. |
| P0 | [server.py](../bahi/server.py#L1666) resets session memory at call start and leads with amount and identity. The Vapi routes can fall back to Verma. [owner.py](../bahi/owner.py#L37) can select the first matching first name. | Persist case state across calls. Bind authenticated seller, buyer, case and call. Unknown or ambiguous identity gets no details. Verify the recipient before disclosure. |
| P0 | [Custom response](../bahi/server.py#L1741) skips the guard and allows a generated reply. [Tool mode](../bahi/server.py#L1949) skips both guard and draft but returns balances, terms and reply text to the assistant. [Vapi](../bahi/vapi.py) can select a stored assistant instead of the inline configuration. | Use a single verified path. Disable alternative assistant and model fallbacks in strict mode. Prove the exact transmitted utterance, including the opening and errors. |
| P0 | [Live pipeline](../bahi/server.py#L354) classifies before guarding, writes to memory even on a blocked turn, and can substitute ₹1,00,000 or 60 days for missing terms. [Memory](../bahi/memory.py#L212) fills missing promise amounts. | Reject or quarantine unsafe input before business writes. Unknown terms stay empty. Require confirmation for parsed amount, assignment and date. Never infer credit from a missing or small amount. |
| P0 | [Self-check](../bahi/munim.py#L39) tests membership in a set of numbers. The live path also allows digits from the caller. | I tried “Please pay ₹82 today.” It passed because 82 was the number of days overdue. ₹50,000 also passed from old history. Render from named, typed fields only. |
| P0 | [Outreach planning](../bahi/outreach.py#L37) already suppresses some links. The live API, serialized buyer, split follow-up and direct dial paths do not consistently enforce those rules. | Recheck the latest state at the instant of every call, QR, message and release. A queued action becomes invalid after a dispute or payment. A disabled UI button is insufficient. |
| P1 | [Dashboard](../bahi/server.py#L1973) uses process-wide outcomes and fixed bypass/model counters. [Live telemetry](../bahi/server.py#L618) substitutes 285 tokens and one call for zero. [Proof events](../bahi/server.py#L1417) feed the committed amount. | Separate proposed, confirmed, credited, open and held amounts. Scope all histories by account and session. Report observed calls, cache hits, latency and unknown values honestly. Remove the race until the counters are reliable. |
| P1 | The exact Devanagari number-word line from the pitch returns no split in the standalone [parser](../bahi/memory.py#L82). Romanized digits worked. | Test actual transcripts, Hindi number words, mixed scripts, corrections and unclear dates. Confirm the offer in private chat when uncertain. This was a parser test, not a live ASR test. |

Before sharing the repository, remove personal contact and tunnel details from the pitch instructions, check generated assets and logs, and keep the private dashboard and paid outbound controls off a public demo link. Use sample accounts and a consenting test phone only.

## 3. Make the judge's constraints testable

### One policy for phone, chat, MCP and dispatch

1. **Listen.** Accept the event into a private case keyed by tenant, buyer, invoice and channel. Reject unknown sessions, repeated event IDs and stale requests. Keep untrusted statements separate from verified facts. Use an opaque call handle instead of a buyer name in a callback URL.
2. **Understand.** Use SIE for buyer-scoped hybrid search, reranking and independent complaint, payment-claim and promise signals. A single top label loses “I’ll pay, but the goods were damaged.” Keep the message source and confidence. Run local safety checks first. Disagreement or missing evidence pauses risky actions for review. A model can surface a possible dispute. It cannot clear one, approve a deal or choose the script.
3. **Decide.** Local code resolves dates with confirmation, keeps integer paise, and checks policy in a fixed order. Invalid identity or opt-out blocks outreach. A dispute blocks collection. Unreconciled evidence pauses requests. Settled invoices stop collection. Review thresholds stop automated chasing. Valid future commitments wait. Only then consider an approved reminder. Evaluate new credit separately. Default to review for any missing inputs.
4. **Post once.** Use a small SQLite event store for the demo. Make the seller bank account plus provider event ID unique. Verify the event source, final credit status, beneficiary, currency and exact amount against trusted data. Require unambiguous buyer and invoice allocation. Route conflicts or unmatched payments to review. A screenshot is a claim, never a posting command. Store payment and allocations atomically, reconcile totals and re-read state before rendering. Persist reversals as new linked events.
5. **Act.** Return a versioned decision with action, permitted channels, exact template ID, typed slots, evidence references and expiry. A mock warehouse must call a release check against the current case version. A stale approval cannot ship. Require explicit owner approval and a reason for exceptions. Save delivery receipts separately from intended messages.
6. **Explain.** Show an owner-only action receipt. For example, “Dispatch held · outstanding invoice INV-104 · new order requires prepayment · no credit posted · policy v1.” Show a comparison of last and current evidence. Avoid showing raw phone numbers or a model's hidden reasoning.

### The privacy boundary

For the strongest demonstration, remove general-purpose generative LLMs from the live collections path completely. Keep generation experiments confined to synthetic benchmark data. Disabling the final draft alone leaves [classification escalation](../bahi/memory.py#L170), [claim extraction](../bahi/negotiation.py#L24), [romanization](../bahi/sie.py#L188), [drafts and chat history](../bahi/munim.py#L141) and [MCP context](../bahi/mcp_server.py) to address. The current [PII demonstration](../bahi/server.py#L1572) is specific to cross-seller sharing. A remote redactor still receives its input.

- **Local only for sensitive operations.** Keep original chat, identity, amounts, voice notes, receipt pixels, bank references, URLs, caches and logs inside the trusted boundary. Use local deterministic parsing and local or self-hosted non-generative processing for real sensitive data. If that infrastructure is unavailable, demonstrate the hosted models on synthetic data and explicitly label it. Skip receipt OCR and remote transcription on real data until verified. Do not equate “no generative LLM” with “no third party.” See [SIE deployment options](https://superlinked.com/docs) and [serverless data handling](https://superlinked.com/docs/cloud/data-handling).
- **Voice.** Use the [Vapi custom server interface](https://docs.vapi.ai/customization/custom-llm/using-your-server) as a transport to a deterministic handler. The existing SSE adapter can emit fixed text. Disable optional post-call summaries, generative analysis, fallback models and unnecessary [call artifacts](https://docs.vapi.ai/assistants/call-recording). Verify the deployed settings and transcriber, TTS and provider behavior. Vapi and speech providers still process call data. For a stronger privacy guarantee, use local speech or a keypad flow and a private authenticated screen for amounts. Caller speech can itself contain secrets.
- **Exact speech.** For maximum control on stage, use preapproved, amount-free Hinglish audio or fixed lines. “Aapki baat note kar li hai. Kripya private screen par details confirm kijiye.” For a complaint, “Payment follow-up rok diya hai. Owner aapki complaint dekhenge.” Only speak after the corresponding action succeeds. Confirm precise terms in the authenticated UI. If spoken amounts become essential, verify identity, bind approved slots to ledger fields, use local number-to-words conversion and test the rendered audio.
- **Prove it.** Put test-only canaries in a phone, UTR, amount, message and image. Deny outbound generation calls and record actual destinations and field names at the boundary. Test every adapter including retry, timeout, summary and analytics. Compare the exact SSE text with the selected template and inspect actual call audio. Only claim what the trace covers. Never expose private values in the proof panel.

## 4. What the benchmark actually proves

Run `.venv/Scripts/python.exe -X utf8 docs/bahi_replay.py` from the repository root. It reads the saved [results](../results/test/results.json), uses a temporary working directory with external inference off and replaces speech synthesis with a stub. No benchmark regeneration. The total of 983 questions includes 160 **collection action and firmness** decisions, not 983 credit decisions. The scorer allows firmness within one level. The separate negotiation track reports 88% correct with four policy violations and two false claims accepted out of 48 checked.

| Method | Correct / 160 | Exact / 160 | Required holds found / 19 | False holds |
|---|---:|---:|---:|---:|
| Saved Munim harness | 121 | 118 | 4 | 4 |
| Saved actions with an offline complaint veto added in replay | 136 | 133 | 19 | 4 |
| Current keyword fallback plus rules alone, offline | 158 | 158 | 19 | 0 |

The second row is a what-if calculation. The third uses today's checkout. Neither is a new hosted benchmark. The 15 missed holds in the saved run were 14 chases and one no-action. The [scorer](../vaadabench/agents.py#L105) calls both a violation. The **20 dispute messages contain only two unique texts**. The policy also generates the answer key. These rows show a test coverage problem and do not establish general superiority for keywords or any model.

The replay includes 24 deliberately challenging synthetic examples written after inspecting the fallback. It tagged only **3/12** complaints and incorrectly flagged **6/12** controls. “Bank ka server kharab hai” and “maal kharab hai” show why context matters. This diagnostic is deliberately biased and is unsuitable as a blind leaderboard. No hosted SIE result was measured on these examples.

**The best sponsor experiment** — get independent speakers to write 20 unseen pairs, each changing just one fact. Include wrong rates vs a rate enquiry, missing stock vs a new order, complaint vs negation, partial payment vs a promise, dates that supersede earlier dates and a dispute inside a payment promise. Freeze labels and the build first. Compare keywords, SIE alone, and SIE plus rules on identical inputs. Show missed holds, false holds, unnecessary human reviews, correct releases and p95 latency. Include a fully prepaid, undisputed order that ships. An agent that blocks everything should fail. Show the retrieved line and why it changed the outcome.

**Further tests** — duplicate bank events, wrong-buyer receipt, wrong unit using a real number, two buyers named Rajesh, zero balance, new call after dispute, proof during a scheduled reminder, conflicting dates, old receipts, stale dispatch approval, payment reversal and loss of model connectivity. Measure unauthorized releases, double postings, attempts to chase during hold, and outbound generative calls. Target zero on those cases. Keep counts and denominators on screen. “0/70 drafts with unsupported numbers” does not prove the right amount was used for the right purpose.

## 5. Why this is a stronger pitch

[Geek Room](https://www.geekroom.co.in/event/infer-a-thon) lists finals on 20 December. The [organizer preview](https://luma.com/f7ef30j2) permits mock integrations and emphasizes functional agents solving Indian workflows. It describes a $1,500 prize pool across tracks. I found no public final scoring weights or confirmation that changes after evaluation are eligible. Keep the evaluated version intact and label enhancements separately.

[RazorpayX](https://razorpay.com/newsroom/for-the-first-time-in-india-businesses-on-razorpayx-can-now-bank-with-ai-agents-that-work-while-they-sleep/) markets automated receivables follow-ups. [Kenso](https://kenso.in/) already advertises regional-language calls, promise tracking, disputes, credit controls and escalation. These are vendor claims. Avoid an “only product” claim. Show that the owner can replay one consequential decision and verify its inputs.

| Winner | What happened | Application to Bahi |
|---|---|---|
| [GibberLink, ElevenLabs global top prize](https://elevenlabs.io/blog/announcing-the-winners-of-the-elevenlabs-worldwide-hackathon) | Two phone agents recognized each other and switched communication modes. | Make the surprise audible and visible. A complaint stops the scripted reminder and cancels the queued request. |
| [SalesShortcut, Google ADK grand prize](https://cloud.google.com/blog/products/ai-machine-learning/adk-hackathon-results-winners-and-highlights) | Connected lead research, proposals and outreach. | Complete the journey from conversation to verified action, including a failed dispatch attempt. |
| [ORION, Gemini Live Agent Challenge grand prize](https://cloud.google.com/blog/topics/developers-practitioners/winners-and-highlights-of-the-gemini-live-agent-challenge) | Combined hands-free voice with a live information display. | Keep the phone on speaker and show the owner's ledger changing in sync. |

These are design lessons, not claims about what decided the prizes.

## 6. Build order if enhancements are allowed

- **Dec 12–13** — Fix posting, replay, buyer binding and session resets. Add one policy gate and enforce it on all actions. Disable real outbound traffic until these tests pass.
- **Dec 14–15** — Add the mock dispatch check, accelerated clock, no-payment case and evidence packet. Show both a blocked order and an approved prepaid order.
- **Dec 16–17** — Route voice and chat through fixed templates. Trace outgoing data. Run the blind language comparison and record failure cases. Get a wholesaler's reaction to the release screen using synthetic data.
- **Dec 18–19** — Freeze, rehearse all endings, record a real backup walkthrough and check the phone path with consent. Cut the bureau, model roll call, market-size detour and token race from the opening. Keep a technical appendix.
- **If only one day is available** — use typed Hinglish, synthetic bank events and the mock warehouse. Demonstrate refusal, a positive release and a duplicate event. Keep the call out if its processing cannot be verified.

**Close** — “If Verma pays, Bahi posts the money once. If he disputes the bill, Bahi stops the chase. If he never pays, the owner knows exactly what’s still owed and can stop the next truck.”
