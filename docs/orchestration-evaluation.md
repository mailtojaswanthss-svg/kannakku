# Conversation routing review

The 232 manually composed synthetic cases in experiments/orchestration_holdout.txt were kept separate from the earlier checkpoint development set. They are developer-authored, not independent human validation. No participant data was used. Run python -m experiments.evaluate_orchestration with KANNAKKU_LIVE_SARVAM=1 and a locally configured SARVAM_API_KEY. This spends provider credit. Case IDs count non-heading prompts from 1.

The local Flask test client exercises text turns against fixed notebook histories, including a linked incorrect step and a prior explanation. The 12 navigation requests exercise the navigation function directly. Tamil script selects ta-IN, English and romanized Tanglish use en-IN. Timings include local routing and any provider requests, excluding fixture setup, microphone, ASR, TTS, browser and production network latency. Provider counts include attempts, not necessarily successful responses. The evaluator checks expected canonical proposals, actions, references and lesson metadata. It does not assess teaching quality or confirm that users can finish an entire session unaided. Eight ambiguous cases check that two options are offered, not the quality of either reading.

## First exposure on e6029cf plus the initial conversation patch

184/232 initial automated passes included seven incorrect passes. The checker accepted a single check message even when it merely identified the original question. Requiring the actual full-book verdict leaves **177/232**. The revised evaluator compares against the deterministic check tool. This is a strict routing test. An informative walkthrough instead of the requested check still misses the contract.

- 144/196 supported automatic interpretations (73.5%), including 11/12 navigation. 67 of those 144 were proposals needing confirmation, not completed operations.
- 19/20 required clarifications (11/12 incomplete, 8/8 ambiguous). 14/16 unrelated requests refused.
- Median 428 ms and nearest-rank p95 1,133 ms. 146 turns made provider requests, with 173 sarvam-105b-conversations and 17 gemma4 attempts.

### Failure review by primary observable stage

The IDs below refer to inputs, not lines in the file. These are observed divergences, not claims about hidden model reasoning.

- Equation extraction or parsing (13, 49, 64). No validated complete candidate for a Tamil dictation, an empty new-page request incorrectly treated as containing mathematics, and a repeated term substitution that could not be grounded.
- Intent recognition (58, 66, 68, 69, 74, 76, 80–82). A lesson displaced a new question. Edits became new/add proposals or were intercepted by the direct edit handler before conversational interpretation.
- Context management (84, 85, 88, 90, 93, 94, 96, 97). Wrong readback index for ordinal or relative references. Intent recognition (98–100) selected all lines or attempted writing instead of recall.
- Context management (109, 110, 114, 115, 117, 118, 120). The model narrowed a notebook check to line one. Response generation (111–113, 116, 119) gave a walkthrough or equivalent verdict through the lesson path.
- Context management (121, 125, 131). Check or explanation targeted the wrong step. Intent recognition (122, 142, 147) lost the warning or previous explanation, including a false refusal.
- Intent recognition (158, 159, 165, 172, 175, 177, 178, 183). Concept or hint requests went to refusal, editing, generic help, a new problem or checking. Response generation (161, 166) spoke general equivalence instead of the requested scaling principle.
- Intent recognition (193, 213, 216, 222). A partial expression became a lesson, two unrelated Tamil requests got notebook answers, and options became location.

No speech recognition was tested. A missing validated candidate alone cannot distinguish model transcription of a span from parser rejection. No speech accuracy is inferred.

## Changes after first exposure

Rebased on 2b9c66c retaining the upstream homework field and frontend. Reused the existing reference resolver, required evidence before narrowing a check, allowed conversational edits without an explicit line number to reach the planner, and prevented an incomplete add from becoming a term edit. Strengthened the planner's distinction between changing exercises and correcting work. The same set is now a regression set. Future claims about generalization need fresh independently sourced prompts.

## Repeat run on the updated branch

194/232 strict passes overall. Supported interpretation 161/196 (82.1%), including 67 confirmation proposals and 94 other successful routes. Clarification 19/20, unrelated refusals 14/16. Median 482 ms and nearest-rank p95 1,214 ms. 174 live 105B attempts and no model fallback observed. The comparison is descriptive because both the upstream app and model responses can change. No 95% claim.

| Supported task | Passed |
| --- | --- |
| Record | 29/30 |
| New with equation | 16/16 |
| New without equation | 14/16 |
| Edit | 11/20 |
| Read a line or all | 23/26 |
| Check | 7/12 |
| Explain mistake | 12/16 |
| Re-explain | 12/16 |
| Concept | 16/20 |
| Hint | 10/12 |
| Navigation | 11/12 |

### Repeat-run failure review

- Equation extraction and mathematical parsing (13, 49, 64, 66, 71, 77, 80). No complete grounded proposal or incorrect term boundaries. Case 80 offered the old equation unchanged. A subsequent guard rejects that proposal and requests a corrected line. This guard has separate offline coverage and is not credited in either benchmark.
- Intent recognition (58, 63, 68, 76, 81). Misrouted start, unresolved correction, direct edit interception or new problem instead of correction.
- Context management (84, 88, 100, 125, 147, 148). Incorrect relative readback or failure to keep the explanation anchored to the original mistake.
- Response generation (111–113, 116, 119, 128, 131, 166). Walkthrough or alternative action instead of the expected global check, a bare warning instead of explaining why, or the generic equivalence lesson. Case 113 actually gave the correct verdict through a different action.
- Intent recognition (122, 139, 142, 161, 165, 172, 177, 183, 193, 213, 216, 222). Recall instead of mistake analysis, new/blocked instead of a follow-up, wrong concept or hint tool, unrelated lesson for incomplete maths, two Tamil off-topic misses and location instead of available options.

The two runs do not isolate provider variability from fast path changes. No failure was attributed to speech recognition. For a new evaluation, collect independent multi-turn sessions with consent, verify the exact confirmed notebook state and score spoken guidance separately from routing.
