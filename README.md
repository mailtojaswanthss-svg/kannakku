# Kannakku

A voice maths notebook for blind students, in Tamil, English and Tanglish. It is being built now for the Sarvam Year-End Hackathon. The features are not ready yet.

## Set up on Windows

You need Git, Python 3.12 and ffmpeg. If you don't have them:

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id Gyan.FFmpeg -e
```

Open a new PowerShell window, then run these one at a time:

```powershell
git clone https://github.com/mailtojaswanthss-svg/kannakku.git
cd kannakku
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
copy .env.example .env
notepad .env
```

In Notepad, paste your own Sarvam API key straight after `SARVAM_API_KEY=` and save. Never share this file or commit it.

## Run

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m flask --app app run
```

Then open http://127.0.0.1:5000.

## Where things are

Update this table whenever you push.

| Part | Where | Status |
|---|---|---|
| App skeleton | `app.py`, `static/index.html` | Backend works: `/api/turn` takes voice or typed text, `/api/speak` returns sound. Tried with clips from two real people. The page itself is not built yet |
| Use limit | `kannakku/limits.py`, set in `app.py` | Works in tests and on the running app. One visitor can use about 20 rupees an hour, everyone together 200 a day. After that the app asks them to wait |
| Voice test | `experiments/saaras_test.py` | Done with 2 real people (the team): 19 of 20 lines right in codemix mode. The other one had the last number twice, so the app would ask again. These are the same 10 lines we built the parser with, so new equations may score lower |
| Results | `experiments/measure.py`, `experiments/RESULTS.md` | The script works. Steps and speed are measured. The main score, new equations from new people, is not measured yet |
| Sarvam calls | `kannakku/sarvam.py` | All four APIs and three synthetic voice round trips verified live. See verification below. |
| Parser | `kannakku/parser.py` | Works in tests. We added wording from Saaras text of real maths lessons. We have no accuracy score on real people yet. A Tamil speaker still needs to check the word lists |
| Checker | `kannakku/checker.py` | Works in tests. 50 right steps all "ok", 50 wrong steps all "check" |
| Notebook and commands | `kannakku/notebook.py`, `kannakku/speech.py` | Works in tests, and with real voices. A Tamil speaker still needs to check the command words |
| Replies in English and Tamil | `kannakku/replies.py` | Works. Everything we say is in this one file. The Tamil was reviewed by AI and every sentence was heard back correctly by Saaras. A Tamil speaker still needs to approve it. Equations are read with English maths words |
| Pause model | `kannakku/meaning.py`, `experiments/meaning_model.py` | Not started. For now `meaning.py` always asks the student |
| App screen and sound | `static/` | Not started. Comes last |

## Sarvam integration

The client reads `SARVAM_API_KEY` on the server. Keep it in the ignored
`.env` file or the process environment. Leave `.env.example` free of secrets.

- `transcribe(audio, filename, language, mode)` sends a clip of up to 30 seconds to Saaras.
- `speak(text, language)` returns Bulbul WAV bytes for app-written replies.
- `choose_meaning(heard, options)` returns a Prism candidate and its probability.
  Ask the student when the grouping is unclear. Never use correctness to choose.
- `read_command(heard, line_count)` uses 105B only as a fallback after the parser and
  local command rules fail. Validate the returned line against the notebook.

`/api/turn` calls the client for audio and command fallback. `/api/speak` returns
Bulbul WAV bytes, or a short JSON error with status 400, 429 or 502. 429 means the
use limit was reached. Typed lines still work then.

When putting the app online:

- In the host's settings (not `.env`), set `TRUSTED_PROXIES` to the number of proxies the host puts in front of the app, often 1.
  If it is too low, all visitors share one limit. If it is too high, a visitor can fake a new address.
- Run one server process (threads are fine), because the limit is counted in memory.

For the frontend: a reply has about 5 short parts. Request them all at the same
time and play them in order. In one try that took 0.7 seconds, against 3.8 one by
one. If `/api/speak` fails, show the text and do not try to speak the error.

Keep the browser's own `noiseSuppression` on when recording, and ask students to hold the
phone close. We added noise to our 20 clips. With a loud fan, 46 of 60 were right, and 52 of
60 after cleaning the sound, but one cleaned clip gave a wrong equation. With people talking,
11 of 20 were right, and cleaning made it worse (8 of 20). The noise was added by computer, so
real rooms may differ.

The meaning module still asks for clarification until selection is wired in.

### Verification

Run `python -m pytest tests/test_voice_flow.py` for typed English, Tamil and
Tanglish turns, wrong steps, editing, undo, reading and clarification. The
three additional opt-in voice cases use Bulbul prompts, Saaras, the Flask
notebook and WAV replies. All three passed against the live service. These
checks verify returned audio data, not human pronunciation or accuracy.
Use the same opt-in command below with both live test file paths.

An earlier revision passed 498 tests across two runs. The offline suite passed
495 tests, including a Flask audio turn with mocked HTTP and checks for the
notebook command interface. All three live tests passed separately.

Before the notebook update, 344 tests passed across two runs. The offline run passed 293 existing tests
and 48 mocked client tests, skipping the three live tests. The separate live
run passed all three. Bulbul audio went directly to Saaras in memory, and
Prism and 105B each handled a fixed example. All four endpoints returned HTTP 200.
Real student recordings and Tamil recognition accuracy still need evaluation.

Run the normal pytest command above for offline checks. To repeat the live
checks in PowerShell, run the following from the repository root. This uses
API credits and loads the key from the environment or local `.env` for that process.

```powershell
.\.venv\Scripts\python.exe -c "import os, pytest, dotenv; dotenv.load_dotenv('.env', interpolate=False); os.environ['KANNAKKU_LIVE_SARVAM']='1'; raise SystemExit(pytest.main(['tests/test_sarvam_live.py', '-q', '--tb=no']))"
```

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

Use brackets when they meant the whole of something. Then run:

```powershell
.\.venv\Scripts\python.exe experiments\measure.py
```

It takes about 2 seconds per clip and writes `experiments/RESULTS.md`, without names or equations. The clips that
failed are listed in `voices/measure/details.csv`, which stays out of GitHub. Do not remove a clip because it failed.

## Work on your part

Read `CLAUDE.md` first. It has the rules, who owns what, and the build order. Use your own branch and open a pull request:

```powershell
git switch main
git pull
git switch -c your-branch-name
```
