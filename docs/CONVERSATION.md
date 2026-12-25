# Spoken maths dialogue

## Contract for backend review

The browser posts the existing notebook plus a `dialogue` form field on `/api/turn`. Send an empty string to start. Return the most recent response's signed `dialogue` string on each subsequent turn. The browser keeps this string only in the page, separate from the saved notebook. Audio always uses this flow. Legacy text clients without this field continue to submit already confirmed lines, including the fixed, user-initiated homepage demo.

The server signs the last three short exchanges and a pending proposal with a per-process key, a fingerprint of the normalized notebook, and a 30-minute idle timeout. The token is readable. Do not log it. The existing single worker is required. A restart or invalid state cancels the next turn safely. The app does not keep a server-side transcript. Reloading loses the conversational context. Existing saved lines and the last ordinary displayed reply can still be present in browser storage.

- `confirm` reads back the parsed line and offers yes/no. Unrecognized replies repeat the proposal. The original lines and undo history remain untouched until approval. Say no and dictate the correction. The normal ambiguity question still comes first.
- Yes replays the proposed action locally and checks its fingerprint before returning it. Signing protects continuity in the normal UI. It does not authenticate users or stop a caller from changing their own client-side notebook.
- `conversation` can include `topic` and `generated`. The latter indicates that a reviewed model-generated explanation was included. All output uses the existing spoken-part and screen-reader interfaces.
- A separate worked example or a switch to easier practice requires consent. Explicit commands for the demo, teaching and new practice remain available.

## Trust boundaries

The deterministic notebook owns storage, arithmetic and line checks. Read-only tools in `math_tools.py` compare referenced equations, identify possible transformations, inspect common slips, verify sums and assemble a sequence of checks. Walkthroughs read the student's own lines, including any solution the student has already written. A matching solution set does not prove which operation a student intended.

Short contextual cues are handled locally. Unresolved questions can reach Prism and the 105B topic router. The router receives selected equations and recent exchanges as data. It cannot invoke an edit or supply a verdict. A separate 105B writing call receives an app-selected principle, qualitative tool evidence, language and teaching style. It does not receive raw student instructions, equation sides or computed answers. Local checks filter its output. A separate model call can veto the prose. If either call fails or its budget is exhausted, the deterministic response remains available. The same provider reviews its own output, so this is not an independent proof of prose correctness. No arbitrary code, external browsing or general-purpose tools are exposed.

Every new remote call uses the existing budget hook. Cost estimates are approximate. Several calls per question and many spoken parts per walkthrough can consume the per-visitor allowance. The frontend and server retain the existing origin, cookie, replay and rate protections. Long notebooks may be slow to hear.

## Reproduction

Run from the repository root with the pinned Python dependencies. The default suite is offline. Live commands require the configured Sarvam account and consume credits.

```sh
python -m pytest -q
python -m experiments.browser_smoke
python -m experiments.browser_upgrades
python -m experiments.dialogue_eval
python -m experiments.agent_eval --live
python -m experiments.agent_eval --live --blind
python -m experiments.dialogue_speech --live
```

Use `--details` on the two agent evaluations to inspect the synthetic questions' responses and times. Sessions are sequential internally, with three independent scripts in parallel. The inputs are typed locally, so the timings include routing and any live generation/review calls but exclude microphone recording, network transit to Render and playback. The speech script measures from uploading a synthesized clip to local Flask until the response and then until the first WAV is returned. It simulates decisions about proposed changes using typed yes/no. It does not simulate a student's comprehension.

## Prototype evaluation

Tests use synthetic notebooks and synthetic questions. An exact topic or action match is required, with no stored line changes. Whole-book requests must also read all the rows. Refusal and clarification both count as rejection. Topic matching cannot establish teaching quality or whether an explanation addresses the right detail.

- Offline suite passed 2,365 tests with 14 skips. The Chrome smoke test passed with fallback audio. In a separate mathematical check within the suite, 100/100 generated linear pairs agreed with an integer cross-product oracle, including 50 non-equivalent pairs. This covers a narrow class of equations.
- The original 110 development questions went from 80 to 108 correct during development. The second set, written by Sarvam 105B, initially scored 104/150, with 19 false rejections and 11 irrelevant maths responses to 30 off-topic prompts. Following changes to routing, the same set scored 135/150 with 11 false rejections, 30/30 negatives declined and no changed lines. Median 0.87 s and p95 5.92 s. This is a regression result.
- Live synthetic speech routed 17/17 turns as expected. Median time to the response was 1.43 s and to the first WAV was 2.15 s. The short script includes English and Tamil with code switching. It uses Bulbul voices, Saaras transcription and typed confirmation decisions. It contains no human validation. Some alternative explanations repeated the same terminology.
- For a separate check after freezing the application, run `python -m experiments.agent_eval --live --final --details`. These 105B-authored prompts use the same notebook scenarios with different phrasing and new unrelated topics. Exact repeats were removed against both earlier sets and within the new set. This can leave some follow-ups without their intended antecedent. The authoring model is also the tutor, labels are intended topics rather than independent teacher annotations, and questions can mix languages. The benchmark cannot establish accuracy for real students.

The fresh set scored 107/142 (75.4%) on first exposure, with 10 false rejections and 5/30 negative controls getting maths replies. Median 0.895 s, p95 5.545 s. The English, Tamil and Tanglish prompt groups scored 34/45, 38/47 and 35/50 respectively. After additional routing fixes, the regression run scored 113/142 (79.6%), including 12/21 comparisons, 12/17 walkthroughs, 12/13 mistake questions and 10/11 hints. Ten valid prompts were declined and four negative controls got maths replies. One negative control itself asks about the usefulness of equations. Labels were kept unchanged. Neither run changed any stored lines. The final run used generated prose on 70 turns and took 0.883 s median and 5.623 s p95 overall.

The 90% goal remains unmet on unseen questions. Review ambiguous labels, implicit line references, domain filtering, pedagogical accuracy and human speech before rollout. These are routing figures. They do not measure how many generated explanations are mathematically sound.
