<div align="center">

# Kannakku · கணக்கு

**Maths was made to be seen. Now hear it.**

[**Open the app**](https://kannakku-preview.onrender.com/) · [Try it](#try-it-in-three-steps) · [How it works](docs/HOW_IT_WORKS.md) · [Results](docs/RESULTS.md) · [What it can't do](docs/RESULTS.md#what-it-cant-do) · [Run it](#run-it)

[![Tests](https://github.com/mailtojaswanthss-svg/kannakku/actions/workflows/tests.yml/badge.svg)](https://github.com/mailtojaswanthss-svg/kannakku/actions/workflows/tests.yml)

</div>

## The problem

Read this for three seconds: 5x + 3 = 2x + 24. Now look away. What was the last number?

On paper you look back all the time. A blind student without paper or braille has to hold every line in their head, or ask someone to read it.

**Kannakku is a maths notebook you talk to, in English and ten Indian languages.** It remembers every line, reads it back, and says which one to check. It never gives the answer.

[![The cover of our film, with a play button. Two lines from the notebook: 2x + 5 = 15 marked "Question", and 2x = 20 marked "Check". Under them is one big word: "Caught."](docs/film.jpg)](https://cdn.jsdelivr.net/gh/mailtojaswanthss-svg/kannakku@14909ae/docs/demo.mp4)

**[Watch the film](https://cdn.jsdelivr.net/gh/mailtojaswanthss-svg/kannakku@14909ae/docs/demo.mp4)**, 2 minutes, with sound · [72 seconds](https://cdn.jsdelivr.net/gh/mailtojaswanthss-svg/kannakku@14909ae/docs/demo-short.mp4) · [Read it instead](docs/FILM.md), with every picture described

## Try it in three steps

1. [Open the app](https://kannakku-preview.onrender.com/), put on earphones and press **Play an example**. In about 45 seconds you hear a wrong step, why it is wrong, and the mended line. It needs no microphone and no account.
2. Press **Open notebook**. Type or say `2x + 5 = 15`, then a wrong step, `2x = 20`. It says "Check line 2." Ask `why?`
3. Mend it with `edit line 2. 2x = 10`, then say `x = 5`. It puts your answer back in the question: "When x is 5, both sides are 15. Well done!"

[More to try](docs/TRY_IT.md): lines with two meanings, quadratics, word problems, and a graph you can hear.

![The first screen of Kannakku. The headline says "Maths was made to be seen. Now hear it." Beside it is a paper page with two lines: 2x + 5 = 15 marked "Question", and 2x = 20 marked "Check". Under them the student asks "Why?", and Kannakku says "Look at the 5. When something moves across equals, its sign changes." Below are "Play an example", "Open notebook", "Hear it in Tamil" and a big red Talk button.](docs/page.jpg)

## What makes it different

- **It asks.** "x plus one by two" can mean (x + 1)/2 or x + 1/2. Kannakku never guesses silently.
- **You hear where you are.** The left side is in your left ear, the right side in your right ear.
- **It names the kind of mistake**, and leaves the fix to you.
- **Code checks the maths, not AI.** Sarvam's models listen, read and speak. None of them decides if a step is right. [Each model, its job and its code](docs/HOW_IT_WORKS.md#sarvam-models).

Built by a team of two for the Sarvam Year-End Hackathon 2026, track **Learn a New Skill**.
The resolution: **"This year I will solve my equations on my own."** The skill is solving by ear.

## Results, in short

| What we measured | Result |
|---|---|
| Wrong steps called "matches" | **0 of 50**, made up and typed |
| 45 clips of 14 strangers from a public voice set, run once | **0 wrong lines** added. 24 right at once, 15 asked which meaning, 6 asked to hear it again |
| Time from sending a clip to the first sound, on our laptop | middle **1.7 s**, slowest **2.9 s** |

**What is still missing:** no blind student has tried it yet. One person from outside our team has. No speaker has checked nine of the languages. It needs the internet, and the free site has a daily limit.
[Every result, and every limit](docs/RESULTS.md).

## Privacy

Our server saves no audio, photos, text or notebooks. Your lines, the questions you finished today and your progress stay in your own browser. Your voice, your photos and
the replies go to Sarvam, because its models hear, read and speak them. A help desk call goes straight from the browser to Sarvam. Nobody needs an account. More in [PRIVACY.md](docs/PRIVACY.md).

## Run it

You need [Git](https://git-scm.com), [Python 3.12](https://www.python.org/downloads/) and your own
[Sarvam API key](https://indus.sarvam.ai/key-management). On Windows, in PowerShell:

```powershell
git clone https://github.com/mailtojaswanthss-svg/kannakku.git
cd kannakku
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
notepad .env
```

Paste your key straight after `SARVAM_API_KEY=` and save. Never share or commit this file. Then start the app:

```powershell
.\.venv\Scripts\python.exe -m flask --app app run
```

Open http://127.0.0.1:5000 in Chrome and put on earphones. Without a key you can still type lines, but it can't hear you or read your equations aloud.

<details>
<summary>Installing the tools, running the tests, Mac and Linux</summary>

**Install the tools on Windows**, then open a new PowerShell window:

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
```

Two scripts also need ffmpeg: `page_voice.py`, which records our fixed sentences, and `browser_upgrades.py`, which tests the page.
Install it with `winget install --id Gyan.FFmpeg -e`.

**Run the tests.** They use no credits, and GitHub runs them on every push:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

**Mac or Linux:** use `python3.12 -m venv .venv`, `cp .env.example .env`, and `.venv/bin/python` in place of
`.\.venv\Scripts\python.exe`. We have only tried Windows.

</details>

## Where things are

| Page | What it is for |
|---|---|
| [TRY_IT.md](docs/TRY_IT.md) | More lines to type, with the real replies |
| [HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) | Why we made it, what it does, and each Sarvam model with its code |
| [RESULTS.md](docs/RESULTS.md) | Every result, who tried it, and what it can't do |
| [STATUS.md](docs/STATUS.md) | Every part, its code, and what is still waiting |
| [FEATURES.md](docs/FEATURES.md) | Everything it can do, with real sessions |
| [MEASURED.md](docs/MEASURED.md) | Every number, with the ones that are less good |
| [CONVERSATION.md](docs/CONVERSATION.md) | How it answers questions about the maths |
| [VOICE_NAVIGATION.md](docs/VOICE_NAVIGATION.md) | Using the whole page by ear |
| [TEACHER_GUIDE.md](docs/TEACHER_GUIDE.md) | A first lesson, for teachers |
| [PRIVACY.md](docs/PRIVACY.md) | What is sent where, and what is never saved |
| [DEVELOPING.md](docs/DEVELOPING.md), [DEPLOY.md](DEPLOY.md) | Changing the code, and putting it online |

The tests: 3,762 pass, and so do four scripts that test the page in real Chrome. GitHub runs them all.

## Team

| | Work |
|---|---|
| [Jaswanth](https://github.com/mailtojaswanthss-svg) | Parser, checker, notebook, class 8 to 11 maths, word problems, graphs, app, submission |
| [Monith](https://github.com/monithcodes-creator) | Sarvam calls, everyday talk and questions about the maths, voice navigation, TalkBack test, hosting setup, voice clips |
| Both | Page, testing, README, video |

We used Claude Code, an AI coding tool, to help write this project. Licence: [MIT](LICENSE).
