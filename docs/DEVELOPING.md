# Developer guide

For the two of us, and for anyone who wants to run or change Kannakku. Start with the [README](../README.md).
The rules, the shared data shapes and who owns what are in [CLAUDE.md](../CLAUDE.md).

- [Work on your part](#work-on-your-part)
- [The Sarvam client](#the-sarvam-client)
- [Voice test](#voice-test)
- [Measure the app](#measure-the-app)
- [Put it online](../DEPLOY.md)
- [Phone and tester sheet](phone-test.md)

## Work on your part

Read `CLAUDE.md` first. It has the rules, who owns what, and the build order. Use your own branch and open a pull request:

```powershell
git switch main
git pull
git switch -c your-branch-name
```

## The Sarvam client

The client reads `SARVAM_API_KEY` on the server. Keep it in the ignored
`.env` file or the process environment. Leave `.env.example` free of secrets.

- `transcribe(audio, filename, language, mode)` sends a clip of up to 30 seconds to Saaras.
- `speak(text, language)` returns Bulbul WAV bytes for app-written replies.
- `read_page(photo, language)` sends a JPG or PNG to Document AI and returns the text of the page.
  `kannakku/photo.py` picks the equations. A printed fraction can lose its shape, so treat that text like speech.
- `translate(text, source, target)` sends the printed words above the first question to Translate, never an equation.
  `photo.py` finds the words and their language. `app.py` skips the call when the page is already in the student's language,
  counts the cost, and reads the printed words when the call fails or a number changed. We chose `sarvam-translate:v1`
  because `mayura:v1` turned "Solve any 3 of these" into "solve any one of these" in Tamil.
- `dictate_steps(audio, language)` sends the same clip to Dictate, only when `working.has_steps()` finds more than one equation in what
  Saaras heard. `working.split()` cuts the Saaras words where Dictate starts a new line, and needs the same single meaning from both for
  every step. If not, no line is added. One line at a time never goes to Dictate, and neither do typed steps (`working.typed_lines()`). It is one more call, counted as 0.25 rupees.
  Dictate names Odia `or-IN`, and the other models name it `od-IN`.
- `_classify()` asks 105B once. If that call fails, it asks `gemma4` with the same prompt, schema and checks. An answer that we refuse
  is not asked again.
- `choose_meaning(heard, options)` returns a Prism candidate and its probability.
  Ask the student when the grouping is unclear. Never use correctness to choose.
- `question_topic(question, language, context, last)` asks 105B to select a teaching topic and optional line numbers.
  `dialogue.follow_up()` answers clear words first, without an AI. See [CONVERSATION.md](CONVERSATION.md).
  `asks_about_maths(heard)` runs first: Prism lets only maths questions and hints through, because 105B finds a topic even for "okay okay".
  The app charges the command budget before each call. It sends the first and up to five recent checked lines,
  excluding earlier transcripts, photos, audio, undo snapshots and progress. There is no stored chat transcript. `last` is only the name of the topic we explained just before.
  `conversation.py` checks the requested pair again and supplies localized text. The new `conversation` action
  uses the existing turn response. Unknown topics and service errors fall through to the usual command path,
  which can incur additional calls. The router is disabled during pending choices, examples and teach-back.
  105B also picks "coefficient" for words such as "x" or "constant", so `conversation.py` gives that lesson only when the
  student said the word itself.
  Run `python -m pytest tests/test_conversation.py` offline. The opt-in live tests use synthetic text
  and incur API charges. With the environment configured as in `tests/test_sarvam_live.py`, run
  `python -m pytest tests/test_sarvam_live.py -k question_routing`.
- `read_command(heard, line_count)` is only a fallback after the parser and local command rules fail.
  Prism picks the action. Below 0.6 it returns None. Then 105B finds the line number.
  Validate the returned line against the notebook. `experiments/measure_commands.py` scores it.
- `choose_move(heard)` returns which step the student describes, such as "subtract", or None. `kannakku/moves.py` finds the step
  they really did. `experiments/measure_moves.py` scores Prism.

`/api/turn` calls the client for audio and command fallback. `/api/speak` returns
Bulbul WAV bytes, or a short JSON error with status 400, 429 or 502. 429 means the
use limit was reached. Typed lines still work then.

When putting the app online:

- In the host's settings (not `.env`), set `TRUSTED_PROXIES` to the number of proxies the host puts in front of the app, often 1.
  If it is too low, all visitors share one limit. If it is too high, a visitor can fake a new address.
- Run one server process (threads are fine), because the limit is counted in memory.

A reply has about 5 short parts. The page requests them at the same time and plays
them in order. In one try that took 0.7 seconds, against 3.8 one by one. If
`/api/speak` fails, the page shows the text and lets the screen reader read it.

Keep the browser's own `noiseSuppression` on when recording, and ask students to hold the
phone close. We added noise to our 20 clips. With a loud fan, 46 of 60 were right, and 52 of
60 after cleaning the sound, but one cleaned clip gave a wrong equation. With people talking,
11 of 20 were right, and cleaning made it worse (8 of 20). The noise was added by computer, so
real rooms may differ.

The meaning module still asks for clarification until selection is wired in.

### Verification

To correct a word in any language other than Tamil and English, edit its file in `kannakku/languages`
(what we understand and say) or `static/more-words.js` (the page). Then run
`python -m experiments.page_voice` to record what changed, and the tests.

Run `python -m pytest tests/test_voice_flow.py` for typed English, Tamil and
Tanglish turns, wrong steps, editing, undo, reading and clarification. The
three additional opt-in voice cases use Bulbul prompts, Saaras, the Flask
notebook and WAV replies. All three passed against the live service. These
checks verify returned audio data, not human pronunciation or accuracy.
Use the same opt-in command below with both live test file paths.

Run the normal pytest command for offline checks. To repeat the live
checks in PowerShell, run the following from the repository root. This uses
API credits and loads the key from the environment or local `.env` for that process.

```powershell
.\.venv\Scripts\python.exe -c "import os, pytest, dotenv; dotenv.load_dotenv('.env', interpolate=False); os.environ['KANNAKKU_LIVE_SARVAM']='1'; raise SystemExit(pytest.main(['tests/test_sarvam_live.py', '-q', '--tb=no']))"
```

### Test the page in Chrome

Two scripts open real Chrome with a made-up microphone, a made-up camera and a made-up Sarvam, so they use no credits.
Each takes about a minute. The second one needs ffmpeg.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-browser.txt
.\.venv\Scripts\python.exe -m experiments.browser_smoke
.\.venv\Scripts\python.exe -m experiments.browser_upgrades
```

They can't tell you how it works on a real phone or with a real voice. Use the [phone and tester sheet](phone-test.md) for that.

### Sentences the page says by itself

Online, `/api/speak` says only the last reply of the server. So a sentence that the page says by itself, such as "Hands-free is on",
must have a recording. Add its name to `FROM_THE_PAGE` in `experiments/page_voice.py` and run that script. It uses a few credits.
If you change the words of a recorded sentence, run it again.

### How hands-free hears the end of a line

The numbers are at the top of `static/app.js`. The page measures how loud the microphone is, 20 times a second.

- A voice must be 3 times louder than the room. In our test, a made-up fan alone never counted as a voice.
- 3 seconds of quiet end a line. The longest pause inside a line in our first 20 clips was 2.5 seconds.
- If nobody talks, nothing is sent, so silence costs nothing. After 28 seconds it says that it has stopped.
- After 3 turns in a row that it can't understand, it stops. It may be hearing a TV.

### What `app.py` expects from `sarvam.py`

- `transcribe(audio: bytes, filename: str, language: str, mode: str) -> str` returns the text Saaras heard.
- `read_command(heard: str, line_count: int) -> dict | None` returns `{"action": ..., "line": ...}` from the chat model. The action is `read_all`, `read_line`, `repeat`, `check` or `edit`. The line is a number or `None`. Return `None` if it is not sure.
- `SarvamError` is raised when a call fails. Its message is shown and spoken to the student, so keep it short and simple.

## Voice test

Say the 10 test lines in `experiments/saaras_test.py`, one clip per line. Name the clips `01` to `10` and put them in `recordings/your-name/`. Then run:

```powershell
.\.venv\Scripts\python.exe experiments\saaras_test.py
```

It sends each clip to Sarvam, shows what Saaras heard, and asks you to mark it `y` or `n`. Clips and results stay out of GitHub.

## Measure the app

This gives the numbers we can show the judges. For each person, make the folder `voices/measure/their-name/`,
put one clip per equation in it, and add `said.txt` with the equations they really said:

```text
01: 4x + 1 = 9
02: (x + 5)/2 = 7
```

Use brackets when they meant the whole of something. If they read the [recording card](recording-card.pdf), name their
clips `01` to `20`, copy `experiments/card.txt` into their folder as `said.txt`, and add their own equations as rows 21 to 25.
Use a code such as `p01` as the folder name, not their real name. Then run:

```powershell
.\.venv\Scripts\python.exe experiments\measure.py
```

It takes about 2 seconds per clip and writes `experiments/RESULTS.md`, without names or equations. The clips that
failed are listed in `voices/measure/details.csv`, which stays out of GitHub. Do not remove a clip because it failed.
