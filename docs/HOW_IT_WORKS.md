# How Kannakku works

The short version is in the [README](../README.md).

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

### A year with it

- **Learn it:** hear an example, then try one.
- **Practise it:** ask why a line needs checking, and "practise my mistakes" brings your slips back.
- **Finish it:** when you find the answer, it puts it back in the question to check that it fits. Then it keeps the question on your homework page and gives you the next one.
- **See it change:** "my progress" compares your last 5 questions with the ones before.
- **Keep going:** in English and Tamil, it goes from sums to class 10 topics and the first steps of calculus. It also takes word problems, and you can hear a graph.

## What it does

![The notebook after two lines. Line 1 is 5x + 3 = 2x + 24, marked "Question". Line 2 is 3x = 27, marked "Check" in gold. The reply says "3 x equals 27. Check line 2. To hear where to look, say, why." Under the lines are buttons, such as "Why?" and "I'm stuck". Beside the page are "Hands-free", "Teach me", "Give me a question" and "More".](notebook.jpg)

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
- **Ends properly.** When you find the answer, it puts it back in the question, says "Well done!", and gives you the next one when you ask.
  Finished questions stay on today's homework page. Say "read my homework", or send the whole page to your teacher.
- **Teaches without giving your answer.** "Teach me" and "I'm stuck" solve another question of the same kind, one step at a time, with the reason for each step. Ask "what is a quadratic?" or "why are there two answers?" and it explains the word. "Practise my mistakes" brings your slips back.
- **Lets you explain your step** in your own words, and tells you if that is not what your line does.
- **Works by ear.** The left side is in your left ear, the right side in your right ear. It can run hands-free, and you can move around the page by voice.
- **Reads questions from a photo** of a printed page, or from a teacher's link. A teacher can add a voice note, and hear it in the student's language before sending.

![Part of the home page, on a dark band. "Left side, left ear" is in blue on the left, and "Right side, right ear" in gold on the right. Between them is a very big equation, 3x + 1 = 2x + 6, in the same two colours. Under it are "Play this line" and "Try it in the dark".](ears.jpg)

![A finished quadratic equation. Line 1 is x² − 5x + 6 = 0, marked "Question". Line 2 is (x − 2)(x − 3) = 0 and line 3 is x = 2 or 3, both marked "Matches". The reply says "When x is 2, both sides are 0. When x is 3, both sides are 0. Well done!"](quadratic.jpg)

![Two graphs that meet. The reply shows one line that goes down, one that goes up, and then both together, where they cross. It says "Now both together. The answer is where the two tones become one." Under it is the notebook with x + y = 5 and x − y = 1.](graph.jpg)

The whole list, with real sessions, is in [FEATURES.md](FEATURES.md).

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

How it handles questions about the maths is in [CONVERSATION.md](CONVERSATION.md).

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
| **Saaras** `saaras:v4` | Turns speech in 11 languages, alone or mixed with English, into text | [`sarvam.py`](../kannakku/sarvam.py) `transcribe` |
| **Bulbul** `bulbul:v4-flash` | Speaks the replies, with a native voice for each Indian language | [`sarvam.py`](../kannakku/sarvam.py) `speak` |
| **Prism** `sarvam-prism` | Picks what an unusual command means, and which step you describe after "let me explain". It can't change a line | [`sarvam.py`](../kannakku/sarvam.py) `choose_command`, `choose_move` |
| **Sarvam 105B** `sarvam-105b-conversations` | Works out what you want when you talk in your own words, and which line you mean. It only suggests: our code checks it, and it never writes the reply | [`orchestration.py`](../kannakku/orchestration.py) `route`, [`sarvam.py`](../kannakku/sarvam.py) `student_intent` |
| **Gemma 4** `gemma4`, an open-weight model in Sarvam's Token Factory | The backup when a call to Sarvam 105B fails, with the same limits | [`sarvam.py`](../kannakku/sarvam.py) `_classify` |
| **Dictate** `/v2/dictate` | Shows where each step ends when you say several in one go. It can't change a line | [`sarvam.py`](../kannakku/sarvam.py) `dictate_steps` |
| **Document AI** (Sarvam Vision) | Reads a photo of a textbook page. Our own code picks the equations | [`sarvam.py`](../kannakku/sarvam.py) `read_page` |
| **Translate** `sarvam-translate:v1` | Puts the printed words above the questions into the student's language. It never gets an equation | [`sarvam.py`](../kannakku/sarvam.py) `translate` |
| **Managed Agents**, with Sarvam 105B | Drafts questions for a teacher. Our own code keeps only the ones it can solve | [`drafts.py`](../kannakku/drafts.py) `draft` |
| **Dubbing API** (Content Studio) | Gives a teacher's English voice note back in the student's language. It also made the Tamil sound of our demo | [`dubbing.py`](../kannakku/dubbing.py) `prepare` |
| **Voice Agents** | Answers when a teacher or parent calls the help desk from the page, in English. It is for questions about using Kannakku and never sees the notebook. In our test it refused to solve an equation, twice. No teacher or parent has tried it yet | [`helpdesk.py`](../kannakku/helpdesk.py) `call_address` |
| **Cowork** | Wrote our [guide for a first lesson](TEACHER_GUIDE.md), once, from facts we gave it. We checked every step | Used once, outside the app |

## Similar projects

We are not the first to work on this.

- [TalkMaths](https://researchinnovation.kingston.ac.uk/en/publications/talkmaths-developing-a-speech-user-interface-for-spoken-mathemati-2/) lets people dictate and edit maths by voice.
- [Phoenix](https://arxiv.org/abs/2508.07576) is a research editor for spoken equations that uses language models.
- [Ezhuthu](https://github.com/devasahithiyan/ezhuthu) and [Apni Kalam](https://github.com/Astro907/apni-kalam) let blind students write exams by voice, in Tamil and other languages.

Kannakku is for a smaller moment: a student doing their own maths homework. It asks when a line has two meanings, and it checks
each step and names the kind of mistake, without giving the answer.
