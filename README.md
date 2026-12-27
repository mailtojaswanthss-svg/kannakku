<div align="center">

# Kannakku · கணக்கு

**Say your algebra. Hear it back.**

A maths notebook that blind students can talk to, in English and ten Indian languages.<br>
It remembers every line and says which one to check. It never gives the answer.

[**Open the app**](https://kannakku-preview.onrender.com/) · [Watch the demo](https://youtube.com/shorts/K0lu7-3Mm_E) · [Try it in 60 seconds](#try-it-in-60-seconds) · [How it works](#how-it-works) · [Results](#results) · [Run it](#run-it) · [Status](#where-things-are) · [Developer guide](docs/DEVELOPING.md)

[![Tests](https://github.com/mailtojaswanthss-svg/kannakku/actions/workflows/tests.yml/badge.svg)](https://github.com/mailtojaswanthss-svg/kannakku/actions/workflows/tests.yml)

</div>

![The first screen of Kannakku. It says "Say your algebra. Hear it back." Below, 2x + 5 = 15 stands up in gold light from a dark floor made of thousands of small round pins. At the bottom are a big yellow Talk button, "Play an example" and "Try it in the dark".](docs/page.jpg)

Built by a team of two for the Sarvam Year-End Hackathon 2026, track **Learn a New Skill**.

**Try it now: [kannakku-preview.onrender.com](https://kannakku-preview.onrender.com/)**. Nothing to install and no account. The newest changes here can reach it a little later.

- **Demo video:** [1 minute 39 seconds on YouTube](https://youtube.com/shorts/K0lu7-3Mm_E). It is the real app, shortened. The student and story voices are AI.
- **The demo in Tamil:** [listen to it](static/demo-tamil.mp3), sound only. Dubbed by Sarvam.
- **Languages that work today:** Tamil, Hindi, Telugu, Malayalam, Kannada, Bengali, Marathi, Gujarati, Punjabi, Odia and English, spoken alone or mixed with English maths words. All except Tamil and English are new. We tested the new ones with computer voices, and no speaker has checked them yet.
- **Set it up:** the steps are in [Run it](#run-it).

## Try it in 60 seconds

[Open the app](https://kannakku-preview.onrender.com/), then type these lines, or press Talk and say them. You can also [run it yourself](#run-it). These are its real replies.

| You | Kannakku |
|---|---|
| `x plus one by two equals three` | "Did you mean the whole of x plus 1, by 2? Or x, plus 1 by 2? Say first, second, or no." |
| `first` | "Line 1. the whole of x plus 1, by 2 equals 3." |
| `new question` | "Say your new question." |
| `5x + 3 = 2x + 24` | "Line 1. 5 x plus 3 equals 2 x plus 24." |
| `3x = 27` | "Line 2. 3 x equals 27. Check line 2." |
| `why?` | "Line 2. Look at the 3. When something moves across equals, its sign changes." |
| `what changed?` | "From line 1 to line 2. Left side: 5 x plus 3, then 3 x. Right side: 2 x plus 24, then 27." |
| `3x = 21` | "Line 2. 3 x equals 21. Matches line 1. Say undo to get your old lines back." |
| `x = 7` | "Line 3. x equals 7. Matches line 2." |

## Why

Read this for three seconds: 5x + 3 = 2x + 24. Now look away. What was the last number?

On paper you look back at your earlier lines all the time. Without paper or braille, you have to hold every line in your head,
or ask someone to read it to you.

A [2019 study from IIIT Bangalore](https://cags.iiitb.ac.in/wp/wp-content/uploads/publications/CreatinganAccessibilityTechnologyEcosystemforLearningScienceandMath_ACaseofVisuallyImpairedChildreninIndianSchools_MCHV-INAISWorkshop2019.pdf)
looked at schools for the blind. Children had no textbook of their own, a maths teacher said they do not practise, and some teachers
of maths and science had not studied them past class 7. In one school, a teacher copied a student's typed exam answers onto the answer sheet. So Kannakku
takes a question from a photo, gives practice, explains the kind of mistake, and sends the lines to a teacher.

Speaking maths is also unclear. "x plus one by two" can mean (x + 1)/2 or x + 1/2. If an app guesses, a blind student gets a
wrong line and may never know.

## What it does

![The notebook after two lines. Line 1 is 5x + 3 = 2x + 24, marked "Question". Line 2 is 3x = 27, marked "Check" in red. The reply says "Line 2. 3 x equals 27. Check line 2." Under the lines are buttons, such as "Why?", "Hands-free", "Teach me" and "My progress".](docs/notebook.jpg)

- **Listens** to natural maths, such as "Rendu x kooda anju koottina pathinanju" for 2x + 5 = 15.
- **Understands how people really talk:** "um" and "uh" anywhere, "3 cross 4", "one third", "two and a half", "half of x" and "line two, 2x = 10".
- **Answers a beginner's questions:** "what is my question?", "what is x?", "what do I do now?", "did I finish?" and "why did the sign change?".
- **Reads every line back**, so you can catch a mistake. Say "no" and the line is gone.
- **Lets you mend a line by just saying it again.** After "Check line 2", say the right line, and it takes the place of the wrong one. "Undo" brings the
  old one back.
- **Reads one side at a time.** Say "read the left side" or "what is on the right of line 1?", and you hear only that side, in that ear. In English for now.
- **Tells you what changed.** Say "what changed?", and it reads each side of your last two lines, before and after. It never says why, or what to do next. In English for now.
- **Asks when a line has two meanings.** It never guesses silently.
- **Takes all your steps in one go.** Say "2x plus 5 equals 15, then 2x equals 10, then x equals 5", and each step becomes its own line, read back and
  checked. You can begin with "My question is", "Solve" or "First". If any step is unclear, it adds nothing and asks again. A clip can be 30 seconds long.
  You can type them too, with a comma or "then" between the steps.
- **Checks each step** with exact maths, and says which line to look at.
- **Checks sums without x too:** adding, taking away, multiplying, division, fractions, decimals and percent. It says "Both sides are equal" or
  "Check line 1". So you can do a long division by voice, one line at a time: "7 into 40 equals 280", then "346 minus 280 equals 66".
- **Names the kind of mistake** when you ask "why?" or "ஏன்?". For example: "Look at the 5. When something moves across equals, its
  sign changes." If two common mistakes could explain a line, it says it can't tell.
- **Teaches with an example.** Say "teach me" or "சொல்லிக் குடுங்க", and it solves a question of the same kind, step by step. It is
  never your question, and the example never has the same answer as yours.
- **Helps when you are stuck.** Say "I'm stuck", "puriyala" or "samajh nahi aaya". It solves an example with other numbers, one step at a time, and
  waits for you to say "next". It never says your own next step. "Help" tells you what you can say now, and "slower" slows the voice.
- **Lets you explain your step.** Say "let me explain", and it asks what you did to get your last line. Answer in your own words, such as "I took 5 from
  both sides". Sarvam Prism hears which move you described, and our own maths knows which move you made. It checks the number you say too. If they differ, it reads both lines to you again, and never says the right move or number.
- **Understands everyday sentences**, such as "solve 2x + 5 = 15", "my answer is x = 5" or "is my answer right?". It checks your lines, and still never solves it for you.
- **Takes a line the way you say it:** "add 3x = 21", "I think it's 3x = 21", "3x = 21, right?" or "subtracting 3 from both sides, we get 3x = 21". "No, I meant 3x = 21"
  changes your last line, and "that's wrong" takes it back. If you say only a step, such as "subtract 3 from both sides", or only "7", it asks for the whole line. The same in Tamil and Tanglish, such as "3x = 21 add pannunga".
- **Gives practice questions.** If you made a slip, the next question practises that slip. "Too hard" gives you an easier one.
  "Give me a fraction question" and "give me a division question" work too.
- **Brings a mistake back.** Say "practise my mistakes", and you get a question of the kind where you slipped, also from an earlier day in the same browser.
  After two questions in a row without a slip, it stops. "Another one like this" gives you the same kind again. You say these two in English for now.
- **Tells you how you are doing.** Say "my progress" or "என் முன்னேற்றம்", and it compares your last 5 questions with the ones before.
  For example: "Sign mistakes: 0 in your last 5 questions, and 3 in the 2 before that."
- **Takes questions from a photo** of a printed page. It leaves out a line it could read wrong. On a phone, "Photo with voice help"
  tells you how to hold the phone, and takes the photo by itself when your hand is still.
  It also reads the printed words above the first question, such as "Solve for x and check your answers", in your language.
- **Takes questions from a teacher.** The teacher types them and sends you a link. Nobody needs an account. There is a [first 10-minute lesson](docs/TEACHER_GUIDE.md) for teachers.
  On the English page, an AI agent can write a first draft, such as "5 easy questions with x on both sides". Our own checker drops every
  question that it can't solve, and the teacher reads the rest before the link is made.
- **Sends your lines to a teacher** as plain text, through WhatsApp, mail or any other app on your phone.
- **Works hands-free.** After each reply there is a tone, and the microphone opens by itself. Say "stop" to finish.
- **Puts the left side in your left ear** and the right side in your right ear. "Equals" is in the middle.
- **Lights up what it is reading:** the left side, then "=", then the right side. For low vision, or when the sound is off.
- **Lets you** read, repeat, edit and undo lines by voice, and start a new question ("new question" or "start again"). If you have not finished, it asks first, and "undo" brings your
  old lines back.

A real session, typed into the app:

| Student | Kannakku |
|---|---|
| "Five x plus three equals two x plus twenty-four" | "Line 1. 5 x plus 3 equals 2 x plus 24." |
| "Three x equals twenty-seven" | "Line 2. 3 x equals 27. **Check line 2.**" |
| "First line enna?" | "Line 1. 5 x plus 3 equals 2 x plus 24." |
| "What is the answer?" | "I can't give the answer or the next step. I can read your lines or check them. To hear where to look, say, why. To hear your lines, say, read all. To hear an example, say, I'm stuck." |
| "Edit line 2. Three x equals twenty-one" | "Line 2. 3 x equals 21. **Matches line 1.**" |
| "x plus one by two equals three" | "Did you mean the whole of x plus 1, by 2? Or x, plus 1 by 2?" |

A few sums, typed into the app:

| Student | Kannakku |
|---|---|
| "1 by 2 plus 1 by 3 equals 2 by 5" | "Line 1. 1 by 2, plus 1 by 3 equals 2 by 5. **Check line 1.**" |
| "Why?" | "Line 1. The two sides are not equal. Work out each side again." |
| "Edit line 1. 1 by 2 plus 1 by 3 equals 5 by 6" | "Line 1. 1 by 2, plus 1 by 3 equals 5 by 6. **Both sides are equal.**" |
| "15 percent of 200 equals 30" | "Line 2. 15 percent of 200 equals 30. **Both sides are equal.**" |

## How it works

```mermaid
flowchart TD
    A([Student speaks]) --> B[Saaras turns speech into text]
    B --> C{Is it an equation?}
    C -->|one meaning| D[Code checks the step]
    C -->|two meanings| E[Ask which one]
    C -->|no| F[Command: read, edit, undo]
    E --> D
    D --> H([Bulbul reads it back])
    F --> H
```

After local commands and equation parsing, you can ask “Why does line two match line one?” or “What should I consider next?”
You can also ask “Walk me through all my work” or “What is a variable?”. If an explanation did not help, say “another way” or “I don't understand”: you hear a picture from daily life, and after that an example with other numbers.
Clear words are answered by our own rules. For the rest, outside guided modes, Prism first checks that it is a question about the maths. Then Sarvam 105B receives the question, language, first equation and up to five recent equations with their checked statuses, and the topic we explained last. It selects a topic and line references. SymPy checks comparisons and the app supplies the words. The model cannot write a line or supply an answer.
Supported topics are comparisons, mistakes, hints, a walk through the lines, what a maths word means, inverse operations and balance. More in [CONVERSATION.md](docs/CONVERSATION.md). This is not general chat. A shared IP budget limits calls.
Other unrecognized requests still go to Prism for command selection and Sarvam 105B for line numbers.
If Prism isn't sure, the app says "I didn't get that". After "let me explain", Prism also picks which move you described. It never says if the move is right.

**AI listens and speaks. Plain code does the maths.** Our own rules turn the words into an equation. The checker solves the last
good line and the new line, and compares them. In a sum without x, it works out both sides with exact fractions. No AI model decides whether a step is right.

Five rules we never break:

1. Read back every line.
2. If a line has two meanings, ask.
3. Code checks the maths, not AI.
4. If it isn't sure, it says "I can't verify that step". It never says "correct".
5. Never give the answer, the next step or the corrected line.

### Sarvam models

The calls are in [`kannakku/sarvam.py`](kannakku/sarvam.py), except the agent's in [`drafts.py`](kannakku/drafts.py) and the dubbing in [`dubbing.py`](kannakku/dubbing.py).

| Model | Job |
|---|---|
| **Saaras** `saaras:v4` | Turns speech in 11 languages, alone or mixed with English, into text |
| **Bulbul** `bulbul:v4-flash` | Speaks the replies, with a native voice for each Indian language |
| **Sarvam 105B** `sarvam-105b-conversations` | Routes follow-up questions and identifies line references |
| **Gemma 4** `gemma4`, an open-weight model in Sarvam's Token Factory | The backup when a call to Sarvam 105B fails. Same instructions, same closed list of choices, same checks |
| **Dictate** `/v2/dictate` | When you say several steps in one go, it shows where each one ends. The words we store are the ones Saaras heard, and only if both give the same equation, so Dictate can't change a line or mend a mistake |
| **Managed Agents**, with Sarvam 105B | Drafts questions when a teacher asks for them. It sees only that request, never a student or a notebook. Our own code keeps only equations with one whole-number answer. If the agent can't answer, the same model writes them without it |
| **Cowork** | Wrote our [guide for a first lesson](docs/TEACHER_GUIDE.md), once, from facts we gave it. We checked every step and changed one word. Students' lines and voices never go there |
| **Dubbing API** (Content Studio) | A teacher records a voice note in English, and the app gives it back in the student's language: [`dubbing.py`](kannakku/dubbing.py). It also made the Tamil sound of our demo, once. We compared its numbers with the English ones, and a Tamil speaker in our team said it is good enough. It uses a ready-made voice. Nobody's voice is cloned |
| **Document AI** (Sarvam Vision) | Reads a photo of a textbook page. Our own code then picks the equations |
| **Translate** `sarvam-translate:v1` | Puts the printed words above the questions into the student's language. It never gets an equation. If a number changes on the way, we read the printed words instead |
| **Prism** `sarvam-prism` | Picks what an unusual command means, such as "I'm stuck", and how sure it is. Also hears which step you describe after "let me explain". It can't add a line, remove a line or give an answer |

## Results

| What we measured | Result |
|---|---|
| Wrong steps called "matches" | **0 of 50** |
| Right steps called wrong | **0 of 50** |
| Wrong sums without x called "equal" | **0 of 1,600**, made up by [a test](tests/test_sums.py) |
| Right sums without x called wrong | **0 of 800**, from the same test |
| Our 10 test lines, said by the two of us | **19 of 20** right |
| 50 clips of 11 strangers from a [public voice set](https://huggingface.co/datasets/marsianin500/Speech2Latex) (CC BY 4.0) | **31 right** at first. Then we added the words we had missed, such as "um" and "one third", and **44** were right. We fixed it with these same clips, so 44 is not our score for new people. English only, and 12 clips have an x |
| Time from sending a clip to the first sound, on our laptop | middle **1.7 s**, slowest **2.9 s** |
| Made-up mistakes given another name | **171 of 23,607** (0.7%). All were adding mistakes that gave the same line as a more common one |
| Unusual commands we made up and typed | Three runs, before Prism could also choose "stuck", "help" and "slower". With Prism: **18 or 19 of 26** right, and 3 or 4 did the wrong thing. With Sarvam 105B alone: 14 to 16 right, and 6 to 8 did the wrong thing. One run after that: 20 and 2 with Prism, 15 and 7 without |
| What a stuck student might say, made up and typed | Our own word lists: **39 of 40**, in 6 languages. We wrote the sentences before the lists. It was 36 at first, and then we added the missing words. Prism, on 13 other sentences in 4 languages: 11 right, and "I didn't get that" for 2 |
| What a student might say they did in a step, made up | Prism, typed: **53 of 53** in 11 languages. We wrote the sentences before the prompt. In the whole app, said by a computer voice: 18 of 18. Then 44 more typed, half of them with a wrong number: all 44 got the right reply. Not tried with people |
| Several steps said in one go | Computer voices, 23 workings in 11 languages, some with a wrong step: **21 right**, and no mistake was mended. In the other 2, "fifteen" was heard as "fifty" and read back that way. We mended the code with these same workings. Our own two voices, 20 clips made by joining single recorded lines: 9 added right, 11 asked again (8 of them hold a line with two meanings), **0 wrong lines**. A computer voice waited about 1.7 seconds, and our joined clips up to 6. Nobody has said a whole working in one breath yet |
| When Sarvam 105B is switched off | The backup gave the right reply to **5 of 5** typed sentences, in 0.6 to 1.5 seconds. On 28 made-up commands and questions, one run each: 28 right, and 105B 26 |
| Questions about the maths, typed in English, Tamil and a mix | Sarvam 105B wrote 142 of them for us, 30 about other things. **107** got the right topic the first time. We then added missing words with these same questions, so **110** now is not a score for new people. Of the 30, 27 were turned away. **0 lines** were changed |
| Photos of printed pages | 6 readings of **2 pages we made ourselves**: all 24 questions found. When a fraction lost its shape, the app asks which one it is. About 2 seconds each |
| 45 other clips from the same voice set: 14 people, 3 of them new to us, and 29 different sums | We chose them by their text, before listening, and ran them once, on 26 December. **0 wrong lines** were added. **24** were right at once. **15** had two meanings, so the app asked, and the right one was always a choice. For **6** it said "please say it again". English sums without x, so this is not a score for algebra |
| Equations with x from new people, in our own app | Not measured yet |

We built the parser with those 10 lines, so 19 of 20 is **not** our accuracy. The 100 steps are made up and typed in.
Details are in [RESULTS.md](experiments/RESULTS.md), written by [a script](experiments/measure.py) and not by hand.
The made-up mistakes are counted by [another script](experiments/count_slips.py), and the unusual commands by [a third](experiments/measure_commands.py). The photo test was done by hand, and its script and pages are not in this repo.

### What it can't do

- Only sums, and equations with one unknown, x. No powers, second unknown, greater than or less than, geometry or graphs.
  Say "x squared equals nine" and it tells you that it can't do squares yet.
- "200 plus 10 percent" can mean two things, so it asks you to say it again. Say "200 plus 10 percent of 200".
- Say "into", "times" or "cross" to multiply. If you type "7 x 40", it can't tell that x from the unknown, so it asks again.
- Sums must be exact. "1 by 3 equals 0.33" gets "check", because 0.33 is a little less.
- Sums without x are new. We tested them with typed lines, not with voices or students.
- "One third" and "half" work only in English words. In the other languages, say "1 by 3".
- It can mishear. "Fifteen" was once heard as "fifty". That is why every line is read back.
- It can't name every mistake, and it tells you when it can't.
- A photo of a real textbook, or of handwriting, is not tested yet. A flat "x + 1/2" in a photo may be (x + 1)/2, so it asks.
- Photo questions are numbered 1, 2, 3 in the order it found them, not with the numbers in the book.
- From a photo, it reads only the words above the first question. It can't tell printed Hindi from printed Marathi, so a student who chose one of them hears the other as it is.
  We tried the translations on 5 pages we made. No speaker has checked them yet.
- It can explain "coefficient" and "what is x", but not other maths words yet. Then it says that it didn't get that, or shows an example.
- Noise hurts. When we added the sound of people talking to our 20 test clips, only 11 were right.
- Hands-free needs earphones and a room where nobody else is talking. It waits for 3 seconds of quiet, so a reply comes later than
  with the button.
- Hands-free and "Photo with voice help" are tested only in Chrome on a laptop, with a made-up microphone and camera.
- "My progress" can count a line that we misheard. If you say "no" right after the line, it does not count.
- It needs the internet, because the speech models run at Sarvam.
- **No blind student has tried it yet**, and nobody has tried it with TalkBack on a real phone.

## Made to work without a screen

- **One big Talk button.** On a keyboard, Space starts and stops, Escape stops playback and discards any active or opening recording, and Ctrl+Z takes back the last change.
- **You can hear when it is listening.** One tone when the microphone opens, and another when it closes. Hands-free closes it by itself when
  nobody has talked for about half a minute, after a problem, and when you leave the page.
- **Two voices, never at once.** Choose Kannakku's voice or your own screen reader.
- **Try it in the dark.** The screen goes black, and you use the notebook only by ear.
- **Fixed sentences are recorded.** 1,518 of them, in 11 languages, such as "Check line 2". They play from our own site and use no Sarvam credits. Your equations, and sentences with your own numbers in them, are always spoken live.
- **Clear when something fails.** The "no internet" message is recorded, so you hear it even without internet.
- **The 3D floor is only for the eyes.** It is drawn with WebGL 2 and no library. It stays still with "reduce motion" on, and it is gone in high contrast.

## Privacy

- **Sent to Sarvam:** the clip you record, a photo you take or choose, the printed words above its questions, the replies it speaks (they include your equations), and requests our rules cannot interpret. For follow-ups this includes your selected language, first equation up to five recent equations with their check results, and the topic we explained last.
- **On our server:** no audio, no photos, no text and no notebooks are saved. In memory only, it counts use for each internet address. Online, it also
  remembers a random visitor code and a scrambled form of the last reply for 5 minutes, so nobody can use our voice for other text.
- **In your browser:** your lines and your progress are saved only here. They go to our server with each turn, and it forgets them.
- **From a teacher who asks for questions:** only that one request goes to Sarvam.
- **From a teacher who makes a voice note:** the recording goes to Sarvam, which keeps it for as long as our account there says. Our server keeps neither the recording nor the result.
- **From a teacher or parent who calls the help desk:** their voice goes from the browser straight to Sarvam, and an AI answers. It never gets a notebook.
- **In a teacher's link:** only the questions. There are no names and no accounts.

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

**To train the pause model** you also need `requirements-ml.txt`.

</details>

## Where things are

| Part | Where | Status |
|---|---|---|
| Voice navigation | [Operating by ear](docs/VOICE_NAVIGATION.md) | Opt-in from the landing page. Automated Chrome checks passed, also with the live site's rules. Real-user and physical screen-reader testing pending |
| Questions about the maths, and "say it another way" | [`kannakku/conversation.py`](kannakku/conversation.py), [`dialogue.py`](kannakku/dialogue.py) | ✅ It never changes a line, and never makes up a sentence. Tried only with typed sentences. The sentences need a check by native speakers. The pictures are in English and Tamil only |
| App | [`app.py`](app.py) | ✅ Works with voice and typed lines |
| Parser | [`kannakku/parser.py`](kannakku/parser.py) | ✅ 11 languages. No score yet on new people |
| Checker | [`kannakku/checker.py`](kannakku/checker.py) | ✅ 100 of 100 made-up steps and 2,400 of 2,400 made-up sums judged right |
| Notebook and commands | [`kannakku/notebook.py`](kannakku/notebook.py), [`speech.py`](kannakku/speech.py) | ✅ Works with voice, in all 11 languages |
| Several steps in one go | [`kannakku/working.py`](kannakku/working.py) | ⏳ Works with computer voices and our own joined clips. Needs people saying a whole working |
| Kind of mistake | [`kannakku/slips.py`](kannakku/slips.py) | ✅ Tested with thousands of made-up mistakes, not with real students |
| "Let me explain" | [`kannakku/moves.py`](kannakku/moves.py) | ✅ Finds the right move in 2,000 made-up steps. Tried with typed words and a computer voice, not with a student |
| Practice questions and "teach me" | [`kannakku/practice.py`](kannakku/practice.py) | ✅ Five kinds with x, from easy to hard, and two without: division and fractions. Every example step passes our own checker |
| My progress | [`kannakku/progress.py`](kannakku/progress.py) | ✅ Tested with made-up lines, not with a real student |
| Textbook photos, with the printed words translated | [`kannakku/photo.py`](kannakku/photo.py) | ⏳ Works on pages we made. Needs real books |
| Photo with voice help | [`static/camera.js`](static/camera.js) | ⏳ Works with a made-up camera. Needs a real phone and real books |
| Hands-free | [`static/app.js`](static/app.js) | ⏳ Works in Chrome on a laptop, also with made-up fan noise. Needs a real phone |
| The demo in Tamil, sound only | [`demo-tamil.mp3`](static/demo-tamil.mp3), [`dub_demo.py`](experiments/dub_demo.py) | ✅ At the bottom of the page. Dubbed once by Sarvam. Nobody outside our team has checked the Tamil |
| Questions written for a teacher | [`kannakku/drafts.py`](kannakku/drafts.py), [`question_agent.py`](experiments/question_agent.py) | ✅ Works on the live site: it wrote five equations there on 26 December. On our laptop it took about 5 to 10 seconds each time. It makes its own agent in the account of the key. No teacher has used it yet |
| A teacher's voice note in the student's language | [`kannakku/dubbing.py`](kannakku/dubbing.py), [`static/voicenote.js`](static/voicenote.js) | ✅ On the live site. Three real notes so far, 7 to 11 seconds long, in a computer voice. Each was in Tamil after about 1 minute. The two with numbers had every number right. In the third, two sentences were joined and the meaning changed, so the page asks the teacher to listen before sending. No teacher has used it yet. Two notes a day for everybody together, because one minute costs 40 rupees |
| A voice help desk for teachers and parents | [`kannakku/helpdesk.py`](kannakku/helpdesk.py), [`static/helpdesk.js`](static/helpdesk.js) | ⏳ Our side is built, and tested in Chrome with a made-up agent. It has not had a real call yet, so the page hides it until the agent is set up. It is for questions about using Kannakku, never for maths |
| A teacher's link | [`static/teacher.js`](static/teacher.js) | ✅ Works on the live site, tried in Chrome on a laptop. No teacher has used it yet |
| Replies | [`kannakku/replies.py`](kannakku/replies.py) | ✅ One last look at the Tamil before we submit |
| The nine newer languages | [`kannakku/languages`](kannakku/languages), [`static/more-words.js`](static/more-words.js) | ✅ 214 of 216 equations and 285 of 288 commands read right, with 2 computer voices for each language, whose clips also helped us fix the words. One equation was heard with a wrong number and read back that way. The other 4 times, the app asked again. Next: a speaker of each one checks the words |
| Sarvam calls | [`kannakku/sarvam.py`](kannakku/sarvam.py) | ✅ All of them tried live |
| Use limit | [`kannakku/limits.py`](kannakku/limits.py) | ✅ About 20 rupees an hour for a visitor, 200 a day for everyone |
| Page and sound | [`static/`](static) | ✅ Works in Chrome on a laptop. A real phone with TalkBack is next |
| Recorded sentences | [`static/voice/`](static/voice), [`page_voice.py`](experiments/page_voice.py) | ✅ 1,518 fixed sentences in 11 languages. Never a student's equation |
| Tests | [`tests/`](tests), [`browser_smoke.py`](experiments/browser_smoke.py), [`browser_upgrades.py`](experiments/browser_upgrades.py), [`browser_navigation.py`](experiments/browser_navigation.py) | ✅ 3,034 pass, and so do the three scripts that test the page in Chrome. GitHub runs them all. 14 more use credits and run only when asked |
| Recording card | [`docs/recording-card.pdf`](docs/recording-card.pdf), [`card.txt`](experiments/card.txt) | ✅ Ready. Waiting for voices |
| Tester sheet | [`docs/phone-test.md`](docs/phone-test.md) | ⏳ Ready, but nobody has done it yet |
| Score on new people | [`experiments/measure.py`](experiments/measure.py) | ⏳ Waiting for voices |
| Hosting | [`DEPLOY.md`](DEPLOY.md), [`production.py`](production.py) | ✅ [Online](https://kannakku-preview.onrender.com/) on Render with Docker, and a bot to keep it awake. Typed lines and a teacher's link work there. Not tried there on a phone yet |
| Pause model | [`kannakku/meaning.py`](kannakku/meaning.py) | ⏳ Not started. Until then, the app asks |

**The pause model** is our next experiment. People may pause in different places for (x + 1)/2 and x + 1/2. We want to train a small
model on those pauses, score it only on people it has never heard, and publish the number even if it is low.

## Similar projects

We are not the first to work on this.

- [TalkMaths](https://researchinnovation.kingston.ac.uk/en/publications/talkmaths-developing-a-speech-user-interface-for-spoken-mathemati-2/) lets people dictate and edit maths by voice.
- [Phoenix](https://arxiv.org/abs/2508.07576) is a research editor for spoken equations that uses language models.
- [Ezhuthu](https://github.com/devasahithiyan/ezhuthu) and [Apni Kalam](https://github.com/Astro907/apni-kalam) let blind students write exams by voice, in Tamil and other languages.

Kannakku is for a smaller moment: a student doing their own algebra homework. It asks when a line has two meanings, and it checks
each step and names the kind of mistake, without giving the answer.

## Team

| | Work |
|---|---|
| [Jaswanth](https://github.com/mailtojaswanthss-svg) | Parser, checker, notebook, app, submission |
| [Monith](https://github.com/monithcodes-creator) | Sarvam calls, hosting setup, voice clips, pause model |
| Both | Page, testing, README, video |

We used Claude Code, an AI coding tool, to help write this project. Licence: [MIT](LICENSE).
