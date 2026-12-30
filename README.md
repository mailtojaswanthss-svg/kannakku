<div align="center">

# Kannakku · கணக்கு

**Maths was made to be seen. Now hear it.**

A maths notebook that blind students can talk to, in English and ten Indian languages.<br>
It remembers every line and says which one to check. It never gives the answer.

[**Open the app**](https://kannakku-preview.onrender.com/) · [**Watch the film**](https://cdn.jsdelivr.net/gh/mailtojaswanthss-svg/kannakku@14909ae/docs/demo.mp4) · [Try it in 60 seconds](#try-it-in-60-seconds) · [How it works](#how-it-works) · [Results](#results) · [What it can't do](#what-it-cant-do) · [Run it](#run-it) · [Status](docs/STATUS.md)

[![Tests](https://github.com/mailtojaswanthss-svg/kannakku/actions/workflows/tests.yml/badge.svg)](https://github.com/mailtojaswanthss-svg/kannakku/actions/workflows/tests.yml)

</div>

[![The cover of our film, with a play button. Two lines from the notebook: 2x + 5 = 15 marked "Question", and 2x = 20 marked "Check". Under them is one big word: "Caught."](docs/film.jpg)](https://cdn.jsdelivr.net/gh/mailtojaswanthss-svg/kannakku@14909ae/docs/demo.mp4)

<div align="center">

**[Watch the film](https://cdn.jsdelivr.net/gh/mailtojaswanthss-svg/kannakku@14909ae/docs/demo.mp4)**, 2 minutes, with sound · [A shorter one](https://cdn.jsdelivr.net/gh/mailtojaswanthss-svg/kannakku@14909ae/docs/demo-short.mp4), 72 seconds · [Read it instead](docs/FILM.md), with every picture described

</div>

Many maths apps give you the answer. A blind student doing homework alone needs something else: a page that remembers, reads back, and notices a slip. That is Kannakku.

| You say it | It reads it back | It checks | You fix it |
|---|---|---|---|
| "2x equals 20" | in your ears, left side left, right side right | "Check line 2." | Ask "why?" for where to look. The fix is yours |

Built by a team of two for the Sarvam Year-End Hackathon 2026, track **Learn a New Skill**.
The resolution: **"This year I will solve my equations on my own."** The skill is solving by ear.

- **Learn it:** hear an example, then try one.
- **Practise it:** ask why a line needs checking, and "practise my mistakes" brings your slips back.
- **Finish it:** when you find the answer, it puts it back in the question to check that it fits. Then it keeps the question on your homework page and gives you the next one.
- **See it change:** "my progress" compares your last 5 questions with the ones before.
- **Keep going:** in English and Tamil, it goes from sums to class 10 topics and the first steps of calculus. It also takes word problems, and you can hear a graph.

**Try it now: [kannakku-preview.onrender.com](https://kannakku-preview.onrender.com/)**. Nothing to install and no account.

![The first screen of Kannakku. The headline says "Maths was made to be seen. Now hear it." Beside it is a paper page with two lines: 2x + 5 = 15 marked "Question", and 2x = 20 marked "Check". Under them the student asks "Why?", and Kannakku says "Look at the 5. When something moves across equals, its sign changes." Below are "Open notebook", "Play an example" and a big red Talk button.](docs/page.jpg)

- **In the film:** the app is real, shortened. The app's voice is Sarvam Bulbul. The presenter, the student's voice, the music and the story shots are AI. Our [first demo](https://youtube.com/shorts/K0lu7-3Mm_E), 1 minute 39 seconds, is on YouTube.
- **The demo in Tamil:** [listen to it](static/demo-tamil.mp3), sound only. Dubbed by Sarvam.
- **Languages that work today:** Tamil, Hindi, Telugu, Malayalam, Kannada, Bengali, Marathi, Gujarati, Punjabi, Odia and English, spoken alone or mixed with English maths words. All except Tamil and English are new. We tested the new ones with computer voices, and no speaker has checked them yet.

## See for yourself

| Question | Where to look |
|---|---|
| Does it work? | [Open the app](https://kannakku-preview.onrender.com/) and press **Play an example**: a mistake, the reason, the mended line and a two-way meaning, in about 40 seconds and without a microphone. Then finish a question of your own, and hear it put your answer back to check it. |
| How far does the maths go? | Say or type "x squared minus 5x plus 6 equals 0", or ask "what maths can you do?". It goes from sums to quadratics, two equations and first calculus. Then try "give me a word problem", or "play the graph of x squared". [What is still missing](#what-it-cant-do). |
| Can you talk to it normally? | Yes. After `2x + 5 = 15` and `2x = 20`, say "the twenty in my second line should be ten". Sarvam 105B works out what you mean, our code checks it, and [it asks before it changes your line](#how-it-works): "2 x equals 10. Replace line 2 with this? Say yes or no." |
| What does Sarvam do? | It is the ears and the voice: without Sarvam, the notebook can't hear you or read your equations aloud. [Each product, its job and its code](#sarvam-models). |
| Who needs it? | A blind student doing homework alone, who can't look back at the last line. [What a study in Indian schools found](#why). |
| What is different? | It asks when spoken maths has two meanings, puts each side of the equation in its own ear, and names the kind of mistake but [never gives the answer](#how-it-works). |
| Is it easy to use? | One button to talk, 11 languages, and it works by voice, keyboard or typing. We test it in real Chrome, with an automatic accessibility check. [What still needs a real phone and real students](#what-it-cant-do). |

## Try it in 60 seconds

**No microphone?** [Open the app](https://kannakku-preview.onrender.com/) and press **Play an example**. In about 40 seconds you hear a wrong step, why it is wrong, the mended line, and an equation with two meanings. Then you choose which one was meant.

Or press **Open notebook** and type these lines, or press **Talk** and say them. These are its real replies. A tip, such as "say, why", comes only once in a visit.

| You | Kannakku |
|---|---|
| `x plus one by two equals three` | "Did you mean the whole of x plus 1, by 2? Or x, plus 1 by 2? Say first, second, or no." |
| `first` | "Line 1. the whole of x plus 1, by 2 equals 3. Now say your first step." |
| `new question` | "Say your new question." |
| `5x + 3 = 2x + 24` | "Line 1. 5 x plus 3 equals 2 x plus 24." |
| `3x = 27` | "3 x equals 27. Check line 2. To hear where to look, say, why." |
| `why?` | "Line 2. Look at the 3. When something moves across equals, its sign changes." |
| `what changed?` | "From line 1 to line 2. Left side: 5 x plus 3, then 3 x. Right side: 2 x plus 24, then 27." |
| `3x = 21` | "Line 2. 3 x equals 21. Matches line 1. Say undo to get your old lines back." |
| `x = 7` | "Line 3. x equals 7. Matches line 2. Put it back in the question. When x is 7, both sides are 38. Well done! This question is finished. For another one, say, next question. It is on your homework page. To hear the page, say, read my homework." |
<details>
<summary>More to try: quadratics, a word problem, and a graph you can hear</summary>

| You | Kannakku |
|---|---|
| `x squared minus 5x plus 6 equals 0` | "Line 1. x squared, minus 5 x, plus 6 equals 0. Now say your first step, or the answer." |
| `x = 2` | "Line 2. x equals 2. Matches line 1. That is one answer. There is another one." |
| `what maths can you do?` | "I can do sums, and equations with one letter. I can also do squares, two equations, quadratics, factors, greater than and less than, slopes, sin and cos, and first calculus. To try one, say, give me a quadratic question. Or say, give me a word problem. Or, play the graph of x squared." |
| `new question, five more than twice a number is 15` | "Five more than twice a number is 15. Call the number x. Now say the story as an equation." |
| `2x + 5 = 15` | "Line 1. 2 x plus 5 equals 15. That fits the story." |
| `play the graph of x squared` | "Listen from left to right. The tone is higher where the graph is higher. It shakes below the x line, and you hear a tick at the y line. The graph of y equals x squared. *(four seconds of sound)* It is a curve like the letter U. It meets the x line once. Its lowest point is where x is 0, and y is 0. It goes through the middle, where x and y are both zero. To hear it again, say, repeat." |

</details>

## Why

Read this for three seconds: 5x + 3 = 2x + 24. Now look away. What was the last number?

On paper you look back at your earlier lines all the time. Without paper or braille, you have to hold every line in your head,
or ask someone to read it to you.

A [2019 study from IIIT Bangalore](https://cags.iiitb.ac.in/wp/wp-content/uploads/publications/CreatinganAccessibilityTechnologyEcosystemforLearningScienceandMath_ACaseofVisuallyImpairedChildreninIndianSchools_MCHV-INAISWorkshop2019.pdf)
looked at schools for the blind. Children had no textbook of their own, a maths teacher said they do not practise, and some teachers
of maths and science had not studied them past class 7. In one school, a teacher copied a student's typed exam answers onto the answer sheet. So Kannakku
takes a question from a photo, gives practice, explains the kind of mistake, and sends the lines to a teacher. And it does not stop at class 7 maths.

Speaking maths is also unclear. "x plus one by two" can mean (x + 1)/2 or x + 1/2. If an app guesses, a blind student gets a
wrong line and may never know.

## What it does

![The notebook after two lines. Line 1 is 5x + 3 = 2x + 24, marked "Question". Line 2 is 3x = 27, marked "Check" in gold. The reply says "3 x equals 27. Check line 2. To hear where to look, say, why." Under the lines are buttons, such as "Why?" and "I'm stuck". Beside the page are "Hands-free", "Teach me" and "My progress".](docs/notebook.jpg)

- **Listens to maths the way people say it**, such as "Okay, so the question is 2x + 5 = 15" or "Rendu x kooda anju koottina pathinanju", and reads every line back.
- **Asks when a line has two meanings.** It never guesses silently.
- **Takes the letter in your textbook**: 3y + 2 = 11 works like 3x + 2 = 11.
- **Understands everyday talk.** If our own rules don't know a sentence, Sarvam 105B works out what you want. It can only suggest: before a line is added or changed this way, you hear it and say yes or no.
- **Checks each step**, says which line to look at, and names the kind of mistake when you ask "why?". Sums without x too.
- **Goes past one equation (in English and Tamil):** squares and roots, expanding and factorising, two equations with x and y, quadratics, greater than and less than,
  slopes and distances, sin, cos and tan, and the first steps of class 11: limits, derivatives and simple integrals.
- **Helps you turn a story into an equation (in English and Tamil):** say "Ravi is 5 years older than Meena, and together they are 25". It reads the story back, and checks your equation
  and your answer against it. It never says the equation. Our own rules read the story, not AI, and it says so when it can't read one.
- **Plays a graph (in English and Tamil):** the tone goes up where the graph goes up, and it moves from your left ear to your right. For two equations it plays both lines together, and they become one tone where they meet.
  Then it says the shape in words. While your question is open, it does not say where the graph crosses, because that is the answer.
- **Ends properly.** When you find the answer, it puts it back in the question, says that you are finished, and gives you the next one when you ask.
  Finished questions stay on today's homework page. Say "read my homework", or send the whole page to your teacher.
- **Teaches without giving your answer.** "Teach me" and "I'm stuck" solve another question of the same kind, one step at a time, with the reason for each step. Ask "what is a quadratic?" or "why are there two answers?" and it explains the word. "Practise my mistakes" brings your slips back.
- **Lets you explain your step** in your own words, and tells you if that is not what your line does.
- **Works by ear.** The left side is in your left ear, the right side in your right ear. It can run hands-free, and you can move around the page by voice.
- **Reads questions from a photo** of a printed page, or from a teacher's link. A teacher can add a voice note, and hear it in the student's language before sending.

![Part of the home page, on a dark band. "Left side, left ear" is in blue on the left, and "Right side, right ear" in gold on the right. Between them is a very big equation, 3x + 1 = 2x + 6, in the same two colours. Under it are "Play this line" and "Try it in the dark".](docs/ears.jpg)

![A finished quadratic equation. Line 1 is x² − 5x + 6 = 0, marked "Question". Line 2 is (x − 2)(x − 3) = 0 and line 3 is x = 2 or 3, both marked "Matches". The reply says "Put each answer back in line 1. When x is 2, both sides are 0. When x is 3, both sides are 0. Well done! This question is finished."](docs/quadratic.jpg)

![Two graphs that meet. The reply shows one line that goes down, one that goes up, and then both together, where they cross. It says "Now both together. The answer is where the two tones become one." Under it is the notebook with x + y = 5 and x − y = 1.](docs/graph.jpg)

The whole list, with real sessions, is in [FEATURES.md](docs/FEATURES.md).

## How it works

```mermaid
flowchart TD
    A([Student speaks]) --> B[Saaras turns speech into text]
    B --> C{Is it an equation?}
    C -->|one meaning| D[Code checks the step]
    C -->|two meanings| E[Ask which one]
    C -->|a command| F[Command: read, edit, undo]
    C -->|everyday talk| G[Sarvam 105B suggests what you mean]
    G --> I[Code checks it, and you say yes to a change]
    I --> H
    E --> D
    D --> H([Bulbul reads it back])
    F --> H
```

**AI listens and speaks. Plain code does the maths.** Our own rules turn the words into an equation. The checker solves the last
good line and the new line, and compares them. In a sum without x, it works out both sides with exact fractions. No AI model decides whether a step is right.

**Common replies start fast and cost nothing.** 1,833 fixed sentences in 11 languages, such as "Check line 2", are recorded once with Bulbul
and play from our own site. Only your own equations and numbers are spoken live.

How it handles questions about the maths is in [CONVERSATION.md](docs/CONVERSATION.md).

Five rules we never break:

1. Read back every line.
2. If a line has two meanings, ask.
3. Code checks the maths, not AI.
4. If it isn't sure, it says "I can't verify that step". It never says "correct".
5. Never give the answer, the next step or the corrected line.

### Sarvam models

Each one has one clear job, and none of them decides if a step is right.

| Model | Job | Code |
|---|---|---|
| **Saaras** `saaras:v4` | Turns speech in 11 languages, alone or mixed with English, into text | [`sarvam.py`](kannakku/sarvam.py) `transcribe` |
| **Bulbul** `bulbul:v4-flash` | Speaks the replies, with a native voice for each Indian language | [`sarvam.py`](kannakku/sarvam.py) `speak` |
| **Prism** `sarvam-prism` | Picks what an unusual command means, and which step you describe after "let me explain". It can't change a line | [`sarvam.py`](kannakku/sarvam.py) `choose_command`, `choose_move` |
| **Sarvam 105B** `sarvam-105b-conversations` | Works out what you want when you talk in your own words, and which line you mean. It only suggests: our code checks it, and it never writes the reply | [`orchestration.py`](kannakku/orchestration.py) `route`, [`sarvam.py`](kannakku/sarvam.py) `student_intent` |
| **Gemma 4** `gemma4`, an open-weight model in Sarvam's Token Factory | The backup when a call to Sarvam 105B fails, with the same limits | [`sarvam.py`](kannakku/sarvam.py) `_classify` |
| **Dictate** `/v2/dictate` | Shows where each step ends when you say several in one go. It can't change a line | [`sarvam.py`](kannakku/sarvam.py) `dictate_steps` |
| **Document AI** (Sarvam Vision) | Reads a photo of a textbook page. Our own code picks the equations | [`sarvam.py`](kannakku/sarvam.py) `read_page` |
| **Translate** `sarvam-translate:v1` | Puts the printed words above the questions into the student's language. It never gets an equation | [`sarvam.py`](kannakku/sarvam.py) `translate` |
| **Managed Agents**, with Sarvam 105B | Drafts questions for a teacher. Our own code keeps only the ones it can solve | [`drafts.py`](kannakku/drafts.py) `draft` |
| **Dubbing API** (Content Studio) | Gives a teacher's English voice note back in the student's language. It also made the Tamil sound of our demo | [`dubbing.py`](kannakku/dubbing.py) `prepare` |
| **Voice Agents** | Answers when a teacher or parent calls the help desk from the page, in English. It is for questions about using Kannakku and never sees the notebook. In our test it refused to solve an equation, twice. No teacher or parent has tried it yet | [`helpdesk.py`](kannakku/helpdesk.py) `call_address` |
| **Cowork** | Wrote our [guide for a first lesson](docs/TEACHER_GUIDE.md), once, from facts we gave it. We checked every step | Used once, outside the app |

## Results

| What we measured | Result |
|---|---|
| Wrong steps called "matches" | **0 of 50**, made up and typed |
| Right steps called wrong | **0 of 50**, made up and typed |
| Wrong sums without x called "equal" | **0 of 1,600**, made up by [a test](tests/test_sums.py) |
| 45 clips of 14 strangers from a [public voice set](https://huggingface.co/datasets/marsianin500/Speech2Latex), run once | **0 wrong lines** added. **24** right at once. For **15** it asked which meaning, and the right one was always a choice. For **6** it asked to hear it again. English sums without x |
| Our 10 test lines, said by the two of us | **19 of 20** right. We built the parser with these lines, so this is not our accuracy |
| The new maths: 51 sentences, said three times by one computer voice | **148 of 153** heard and read right. The other five added no wrong line. We mended our reader with these same sentences, so this is not our accuracy |
| 232 everyday sentences, made up by us and typed, with the real Sarvam 105B | **194** did exactly what we meant. It was 177 the first time. We then fixed things with these same sentences, so 194 is not a score for new people. [Every miss is listed](docs/orchestration-evaluation.md) |
| Time from sending a clip to the first sound, on our laptop | middle **1.7 s**, slowest **2.9 s** |
| Equations with x from new people, in our own app | **Not measured yet.** [One person](#people-who-tried-it) is too few |

Every number, with the ones that are less good, is in [MEASURED.md](docs/MEASURED.md).

### People who tried it

One person from outside our team so far, on 27 December. They agreed to be filmed. We will add more people as they try it, also when it goes badly.

| Tester | What happened | What we changed |
|---|---|---|
| T1 | It heard their first equation right. Then they said "Another question" and a new equation. It didn't understand, put the new equation under the old one, and marked their next right step "Check". | "Another question" with an equation now starts it. A new equation that doesn't belong to the open question is now asked about. Their words are [a test](tests/test_new_question.py). They have not tried it again yet. |

On 28 December we also typed what a new person might say, such as "I want to solve 5x + 3 = 2x + 24" and "is 3x = 21 correct?". Eight failed the
first time, and 15 of 21 others that night. We fixed them, and they are [tests](tests/test_first_sentences.py) [now](tests/test_reviewer_sentences.py). This was us, not new testers.

### What it can't do

- **No blind student has tried it yet.** Monith, from our team, tried it with TalkBack on one Android phone. [Two of the six tests found problems](https://github.com/mailtojaswanthss-svg/kannakku/pull/8). They are changed now, but not tried on that phone again yet.
- It does not cover a whole school syllabus. No geometry proofs, constructions, statistics, matrices or logarithms. It can't use the letters e, i, l and o.
- It reads only simple word problems: one number, two numbers or people, numbers in a row, equal prices and a few shapes. It can't read one about speed, or about "after 3 years".
  It plays graphs up to x cubed, and sin and cos. No student has tried the word problems or the graph sounds yet.
- The maths past one-letter equations is new, in English and Tamil only. We tested it with typed lines and computer voices, not with students. Photos and teacher links still take only one-letter equations and sums.
- It can mishear. "Fifteen" was once heard as "fifty". That is why every line is read back. Noise makes this worse: with people talking behind our 20 test clips, only 11 were right.
- No speaker has checked the nine newer languages yet.
- A photo of a real textbook, or of handwriting, is not tested yet.
- It needs the internet, because the speech models run at Sarvam.
- Our free site has a limit: about 150 spoken lines an hour for everyone on one Wi-Fi together, and about 500 a day for all visitors. Typing and **Play an example** use much less of it.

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
| [STATUS.md](docs/STATUS.md) | Every part, its code, and what is still waiting |
| [FEATURES.md](docs/FEATURES.md) | Everything it can do, with real sessions |
| [MEASURED.md](docs/MEASURED.md) | Every number, with the ones that are less good |
| [CONVERSATION.md](docs/CONVERSATION.md) | How it answers questions about the maths |
| [VOICE_NAVIGATION.md](docs/VOICE_NAVIGATION.md) | Using the whole page by ear |
| [TEACHER_GUIDE.md](docs/TEACHER_GUIDE.md) | A first lesson, for teachers |
| [PRIVACY.md](docs/PRIVACY.md) | What is sent where, and what is never saved |
| [DEVELOPING.md](docs/DEVELOPING.md), [DEPLOY.md](DEPLOY.md) | Changing the code, and putting it online |

The tests: 3,753 pass, and so do four scripts that test the page in real Chrome. GitHub runs them all.

## Similar projects

We are not the first to work on this.

- [TalkMaths](https://researchinnovation.kingston.ac.uk/en/publications/talkmaths-developing-a-speech-user-interface-for-spoken-mathemati-2/) lets people dictate and edit maths by voice.
- [Phoenix](https://arxiv.org/abs/2508.07576) is a research editor for spoken equations that uses language models.
- [Ezhuthu](https://github.com/devasahithiyan/ezhuthu) and [Apni Kalam](https://github.com/Astro907/apni-kalam) let blind students write exams by voice, in Tamil and other languages.

Kannakku is for a smaller moment: a student doing their own maths homework. It asks when a line has two meanings, and it checks
each step and names the kind of mistake, without giving the answer.

## Team

| | Work |
|---|---|
| [Jaswanth](https://github.com/mailtojaswanthss-svg) | Parser, checker, notebook, class 8 to 11 maths, word problems, graphs, app, submission |
| [Monith](https://github.com/monithcodes-creator) | Sarvam calls, everyday talk and questions about the maths, voice navigation, TalkBack test, hosting setup, voice clips |
| Both | Page, testing, README, video |

We used Claude Code, an AI coding tool, to help write this project. Licence: [MIT](LICENSE).
