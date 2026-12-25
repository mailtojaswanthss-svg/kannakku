# Kannakku

A voice maths notebook for blind students, in Tamil, English and Tanglish. The student says each line of their own algebra. Kannakku reads it back, remembers it, and says which line to check.

It never gives the answer or the next step. We are building it for the Sarvam Year-End Hackathon. The app and its page work on a laptop. It is not online yet.

![The first screen says "Say your algebra. Hear it back." Below it, 2x + 5 = 15 stands up in gold light from a dark floor made of thousands of small round pins. At the bottom are a big yellow Talk button, "Play an example" and "Try it in the dark".](docs/page.jpg)

## The problem

In algebra you look back at your earlier lines all the time. A sighted student just looks up the page. A blind student has to remember every line, or ask someone to read it.

Speaking maths is also unclear. "x plus one by two" can mean (x + 1)/2 or x + 1/2. If an app guesses, the student gets a wrong line without knowing it.

## How it works

```mermaid
flowchart LR
    A[Student speaks] --> B[Saaras turns speech into text]
    B --> C{Is it an equation?}
    C -->|One meaning| D[Save the line and check it]
    C -->|Two meanings| E["Ask: did you mean...?"]
    E --> D
    C -->|No| F[Command: read, repeat, edit, undo, check]
    D --> G[Bulbul reads the line back]
    F --> G
```

- **No guessing:** if a line has two meanings, it asks. If a word is unknown, it asks the student to say it again.
- **Read back:** it speaks the equation it saved, not the words it heard, so the student can catch a mistake.
- **Honest checking:** a step is checked with exact maths, not AI. It says "matches", "check line 3" or "I can't verify that step".
- **Private:** the notebook stays in the browser. The server saves no audio, no text and no notebooks. Sarvam's service processes the speech.

Example, in English:

| Student says | Kannakku says |
|---|---|
| "Two x plus five equals fifteen" | "Line 1. 2 x plus 5 equals 15." |
| "Two x equals twenty" | "Line 2. 2 x equals 20. Check line 2." |
| "Edit line 2. Two x equals ten" | "Line 2. 2 x equals 10. Matches line 1." |

## The page

Everything on it works by ear. The 3D floor is only for the eyes.

- **Talk:** one big button. On a keyboard, Space starts and stops, Escape stops the voice, and Ctrl+Z takes back the last change.
- **Left is left:** with earphones, the left side of an equation comes from the left and the right side from the right. "Equals" is in the middle.
- **Try it in the dark:** the screen goes black, and you use the notebook only by ear.
- **Two voices, never at once:** Kannakku speaks, or the student's own screen reader does.
- **When something fails:** the words are always shown. The "no internet" message is recorded, so you hear it even without internet.
- **The floor:** thousands of pins, like the raised dots on a station platform. Equations rise out of them, and voices send waves through them. The graphics card draws it (WebGL 2), without a library. With "reduce motion" on, nothing moves. In high contrast the floor is gone.

## Sarvam models we use

Every call is in `kannakku/sarvam.py`.

| Model | What it does here |
|---|---|
| Saaras (`saaras:v4`) | Turns the student's speech into text, in Tamil, English or both mixed |
| Bulbul (`bulbul:v4-flash`) | Speaks every reply, with a Tamil voice |
| Sarvam 105B (`sarvam-105b-conversations`) | Understands an unusual command when our own rules can't. It can never remove a line or give an answer |
| Prism (`sarvam-prism`) | Ready in the code, not used in the app yet |

## Results so far

| What we measured | Result |
|---|---|
| Our 10 test lines, said by the 2 of us | 19 of 20 right |
| Wrong steps called "matches" | 0 of 50 |
| Right steps called wrong | 0 of 50 |
| Time from sending a clip to the first sound, on our laptop | middle 1.7 s, slowest 2.9 s |
| New equations from new people | Not measured yet |

We built the parser with those 10 lines, so 19 of 20 is not our accuracy. The 100 steps are made up and typed in.
All details are in [experiments/RESULTS.md](experiments/RESULTS.md).

## What it can't do

- Only equations with one unknown, x. No powers, no second unknown, no geometry and no graphs.
- It can mishear. "Fifteen" was once heard as "fifty". That is why every line is read back, and "no" removes it.
- It says which line to check, not what is wrong in it.
- Noise hurts. With people talking nearby, only 11 of our 20 test clips were right.
- It needs the internet, because the speech models run at Sarvam.
- No blind student has tried it yet, and it has not been tried with TalkBack on a real phone.

## Privacy

- **Sent to Sarvam:** the clip you record, the replies it speaks (they include your equations), and the text of a command our own rules don't know.
- **Kept on our server:** no audio, no text and no notebooks. In memory only, it counts use for each internet address. Online, it also
  remembers a random visitor code and a scrambled form of the last reply for 5 minutes, so nobody can use our voice for other text.
- **Kept in your browser:** your lines.

## Similar projects

We are not the first to work on spoken maths. [TalkMaths](https://researchinnovation.kingston.ac.uk/en/publications/talkmaths-developing-a-speech-user-interface-for-spoken-mathemati-2/)
lets people dictate and edit maths by voice, and [Phoenix](https://arxiv.org/abs/2508.07576) is a research editor that uses
language models for it. Kannakku is for something smaller: a student's own algebra homework, in Tamil, English or both mixed.
It asks when a line has two meanings, and it checks each step without giving the answer.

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

**Mac or Linux:** install Git, Python 3.12 and ffmpeg, then use the same steps with `python3.12 -m venv .venv`,
`cp .env.example .env`, and `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`. We have only tried Windows.

## Where things are

Update this table whenever you push.

Deployment status is in the [Render runbook](DEPLOY.md). Docker and a local TLS proxy passed smoke checks. Public release awaits team review. Production restricts speech to the current reply and rate-limits requests.

| Part | Where | Status |
|---|---|---|
| App | `app.py` | Works: `/api/turn` takes voice or typed text, `/api/speak` returns sound. Tried with clips from two real people |
| Use limit | `kannakku/limits.py`, set in `app.py` | Works in tests and on the running app. One visitor can use about 20 rupees an hour, everyone together 200 a day. After that the app asks them to wait |
| Voice test | `experiments/saaras_test.py` | Done with 2 real people (the team): 19 of 20 lines right in codemix mode. The other one had the last number twice, so the app would ask again. These are the same 10 lines we built the parser with, so new equations may score lower |
| Results | `experiments/measure.py`, `experiments/RESULTS.md` | The script works. Steps and speed are measured. The main score, new equations from new people, is not measured yet |
| Sarvam calls | `kannakku/sarvam.py` | All four APIs and three synthetic voice round trips verified live. See verification below. |
| Parser | `kannakku/parser.py` | Works in tests. Knows everyday Tamil such as "x-ஐ 2-ஆல் வகுத்தா 5". No score yet on new equations from new people |
| Checker | `kannakku/checker.py` | Works in tests. 50 right steps all "ok", 50 wrong steps all "check" |
| Notebook and commands | `kannakku/notebook.py`, `kannakku/speech.py` | Works in tests, and with real voices. We also tried 47 new Tamil phrases in 3 computer voices: 119 of 141 were understood the first time, none wrongly. We added missing words after that |
| Replies in English and Tamil | `kannakku/replies.py` | Works. Everything we say is in this one file. A Tamil speaker on the team says the Tamil is fine, with one last look planned before we submit. Equations are read with English maths words |
| Recording card | `docs/recording-card.pdf`, `experiments/card.txt` | Ready to send. 20 lines for the pause model and 5 of the speaker's own. Tests check every label. The `.html` file beside it is the source |
| Phone and tester sheet | `docs/phone-test.md` | Ready. Nobody has done it yet |
| Pause model | `kannakku/meaning.py`, `experiments/meaning_model.py` | Not started. For now `meaning.py` always asks the student |
| App screen and sound | `static/` | Works in Chrome on a laptop, in both languages: with a voice, with only the keyboard, on phone-size screens, at 200% zoom and in high contrast. Not tried yet with TalkBack on a real phone |
| Recorded sentences | `experiments/page_voice.py`, `static/voice/` | 148 fixed sentences in Kannakku's voice. They start at once and cost nothing to play. Never a student's equation. Run the script again after you change a sentence |
| Browser test | `experiments/browser_smoke.py` | The teammate's test, made to fit this page. Real Chrome with a made-up microphone and a made-up Sarvam, so it is free. How to run it is at the top of the file |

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

Run `python -m pytest tests/test_voice_flow.py` for typed English, Tamil and
Tanglish turns, wrong steps, editing, undo, reading and clarification. The
three additional opt-in voice cases use Bulbul prompts, Saaras, the Flask
notebook and WAV replies. All three passed against the live service. These
checks verify returned audio data, not human pronunciation or accuracy.
Use the same opt-in command below with both live test file paths.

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

Use brackets when they meant the whole of something. If they read the [recording card](docs/recording-card.pdf), name their
clips `01` to `20`, copy `experiments/card.txt` into their folder as `said.txt`, and add their own equations as rows 21 to 25.
Use a code such as `p01` as the folder name, not their real name. Then run:

```powershell
.\.venv\Scripts\python.exe experiments\measure.py
```

It takes about 2 seconds per clip and writes `experiments/RESULTS.md`, without names or equations. The clips that
failed are listed in `voices/measure/details.csv`, which stays out of GitHub. Do not remove a clip because it failed.

## Team

- [Jaswanth](https://github.com/mailtojaswanthss-svg): parser, checker, notebook, app and submission.
- [Monith](https://github.com/monithcodes-creator): Sarvam calls, hosting setup, voice clips and the pause model.
- Both of us: the page, testing, the README and the video.

We used Claude Code, an AI coding tool, to help write this project. The licence is [MIT](LICENSE).

## Work on your part

Read `CLAUDE.md` first. It has the rules, who owns what, and the build order. Use your own branch and open a pull request:

```powershell
git switch main
git pull
git switch -c your-branch-name
```
