# Everything Kannakku does

The short version is in the [README](../README.md).

## What it does

![The notebook after two lines. Line 1 is 5x + 3 = 2x + 24, marked "Question". Line 2 is 3x = 27, marked "Check" in red. The reply says "Line 2. 3 x equals 27. Check line 2." Under the lines are buttons, such as "Why?", "Hands-free", "Teach me" and "My progress".](notebook.jpg)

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
- **Checks maths of class 8 to 10, and the first steps of class 11.** New, in English and Tamil. You can say "x squared minus 5x plus 6 equals 0", "x plus y equals 5",
  "expand x plus 2 whole squared", "factorise x squared plus 7x plus 12", "10 minus 3x is greater than or equal to 1", "the slope from 1 comma 2 to 3 comma 8",
  "sin 30 equals 1 by 2", "the derivative of x cubed" or "the integral of 2x". It checks each step, tells you when there is another answer, and "why?" says where to look and never what to write.
  "Teach me calculus" and "give me a quadratic question" work too, and "what maths can you do?" reads the list. If "whole" or "square" can mean two things, it asks.
  In Tamil, say the maths words in English, as in class: "x square plus 7x plus 12 factorize பண்ணுங்க", "2x plus 3, 7-ஐ விட பெரியது" or "x cube-ஓட derivative" ([`tamil_maths.py`](../kannakku/tamil_maths.py)).
- **Teaches the harder maths one step at a time.** New. "Teach me quadratics" or "I'm stuck" gives an example with other numbers. It says the reason and then the line, and "next" goes on. "Why?", "repeat" and "slower" work inside it.
  If you say the next step of the example yourself, it notices. "What is a derivative?", "what does sin mean?" and "why are there two answers?" get a short answer. "My progress" counts these questions too.
- **Takes word problems.** New, in English and Tamil. Say "five more than twice a number is 15", or "give me a word problem". It reads the story back and asks for your equation. A wrong one is not written down, and "why?" says how to listen again,
  such as "less than turns the order around". It never says the equation. You can also just say the answer, such as "Ravi is 15 and Meena is 10", and it puts it back in the story. At the end it reads the story once more, so you can hear if your answer makes sense.
  Our own rules read the story ([`stories.py`](../kannakku/stories.py)). A story that they can't read gets a clear "I can't read all of that story yet".
  In Tamil: "ஒரு எண்ணோட 2 மடங்குல 5 கூட்டினா 15 வருது" ([`tamil_stories.py`](../kannakku/tamil_stories.py)). Stories about prices and shapes work in English only.
- **Lets you hear a graph.** New, in English and Tamil. "Play the graph of x squared" plays it from left to right. The tone is higher where the graph is higher, it shakes below the x line, and a tick is the y line.
  Then it says the shape, the slope or the lowest point, and where it crosses. "Play the graph" plays your own question, and keeps the crossing point to itself until you have found it. With two equations, you hear both lines, and then the two together. There is a small drawing too, for a student who sees a little, and a line moves over it together with the tone.
- **Ends a question properly.** "Put it back in the question. When x is 7, both sides are 38. Well done! This question is finished." Then "next question" gives you another one of the same kind. "Am I done?" works at any time.
- **Keeps today's homework page.** Every question that you finish stays in your browser until the end of the day. "Read my homework" reads the page, and "Send to teacher" sends all of it, with your steps.
- **Gives practice questions.** If you made a slip, the next question practises that slip. "Too hard" gives you an easier one.
  "Give me a fraction question" and "give me a division question" work too.
- **Brings a mistake back.** Say "practise my mistakes", and you get a question of the kind where you slipped, also from an earlier day in the same browser.
  After two questions in a row without a slip, it stops. "Another one like this" gives you the same kind again. You say these two in English for now.
- **Takes any letter.** Textbooks also use y, p, m and t. 3y + 2 = 11 is read, checked and explained with y. A photo or a teacher's link can have them too. If you say 3y = 9 in the middle of a question with x, it asks if that is a new question. In a check with computer voices, in English, Hindi and Tamil, 12 of 12 such lines were heard right. No person has said them yet.
- **Tells you how you are doing.** Say "my progress" or "என் முன்னேற்றம்", and it compares your last 5 questions with the ones before.
  For example: "Sign mistakes: 0 in your last 5 questions, and 3 in the 2 before that."
- **Takes questions from a photo** of a printed page. It leaves out a line it could read wrong. On a phone, "Photo with voice help"
  tells you how to hold the phone, and takes the photo by itself when your hand is still.
  It also reads the printed words above the first question, such as "Solve for x and check your answers", in your language.
- **Takes questions from a teacher.** The teacher types them and sends you a link. Nobody needs an account. There is a [first 10-minute lesson](TEACHER_GUIDE.md) for teachers.
  On the English page, an AI agent can write a first draft, such as "5 easy questions with x on both sides". Our own checker drops every
  question that it can't solve, and the teacher reads the rest before the link is made.
- **Sends your lines to a teacher** as plain text, through WhatsApp, mail or any other app on your phone.
- **Works hands-free.** After each reply there is a tone, and the microphone opens by itself. Say "stop" to finish.
- **Puts the left side in your left ear** and the right side in your right ear. "Equals" is in the middle.
- **Lights up what it is reading:** the left side, then "=", then the right side. For low vision, or when the sound is off.
- **Lets you** read, repeat, edit and undo lines by voice, and start a new question ("new question" or "start again"). If you have not finished, it asks first, unless
  you say the new equation too ("new question, 3x = 12"). "Undo" brings your old lines back. If you say a new question without telling it, it reads the equation back and asks if it is a new question. If you ask "what is 5 plus 7?", it tells you to say the sum with your answer, and then it checks it.

A real session, typed into the app:

| Student | Kannakku |
|---|---|
| "Five x plus three equals two x plus twenty-four" | "Line 1. 5 x plus 3 equals 2 x plus 24. Now say your first step." |
| "Three x equals twenty-seven" | "3 x equals 27. **Check line 2.** To hear where to look, say, why." |
| "First line enna?" | "Line 1. 5 x plus 3 equals 2 x plus 24." |
| "What is the answer?" | "I can't give the answer or the next step. I can check yours." |
| "Edit line 2. Three x equals twenty-one" | "Line 2. 3 x equals 21. **Matches line 1.**" |
| "x plus one by two equals three" | "Did you mean the whole of x plus 1, by 2? Or x, plus 1 by 2?" |

A few sums, typed into the app:

| Student | Kannakku |
|---|---|
| "1 by 2 plus 1 by 3 equals 2 by 5" | "1 by 2, plus 1 by 3 equals 2 by 5. **Check line 1.** To hear where to look, say, why." |
| "Why?" | "Line 1. The two sides are not equal. Work out each side again." |
| "Edit line 1. 1 by 2 plus 1 by 3 equals 5 by 6" | "Line 1. 1 by 2, plus 1 by 3 equals 5 by 6. **Both sides are equal.**" |
| "15 percent of 200 equals 30" | "Line 2. 15 percent of 200 equals 30. **Both sides are equal.**" |


## Made to work without a screen

- **One big Talk button.** On a keyboard, Space starts and stops, Escape stops playback and discards any active or opening recording, and Ctrl+Z takes back the last change.
- **You can hear when it is listening.** One tone when the microphone opens, and another when it closes. Hands-free closes it by itself when
  nobody has talked for about half a minute, after a problem, and when you leave the page.
- **Two voices, never at once.** Choose Kannakku's voice or your own screen reader.
- **Try it in the dark.** The screen goes black, and you use the notebook only by ear.
- **Fixed sentences are recorded.** 1,833 of them, in 11 languages, such as "Check line 2". They play from our own site and use no Sarvam credits. Your equations, and sentences with your own numbers in them, are always spoken live.
- **Clear when something fails.** The "no internet" message is recorded, so you hear it even without internet.
- **One page, no 3D.** The notebook, the tools, the teacher's part and the settings are on one page, and it needs no graphics card. The part being said lights up, and fractions are drawn as fractions. Day colours come first. In the settings you choose night colours or black on white, bigger text, a slower voice, less motion, and you can check that each earphone is in the right ear. The ten languages after English get a shorter page, without the English story.


## How it chooses a reply

After local commands and equation parsing, you can ask “Why does line two match line one?” or “What should I consider next?”
You can also ask “Walk me through all my work” or “What is a variable?”. If an explanation did not help, say “another way” or “I don't understand”: you hear a picture from daily life, and after that an example with other numbers.
Clear words are answered by our own rules. For the rest, outside guided modes, Prism first checks that it is a question about the maths. Then Sarvam 105B receives the question, language, first equation and up to five recent equations with their checked statuses, and the topic we explained last. It selects a topic and line references. SymPy checks comparisons and the app supplies the words. The model cannot write a line or supply an answer.
Supported topics are comparisons, mistakes, hints, a walk through the lines, what a maths word means, inverse operations and balance. More in [CONVERSATION.md](CONVERSATION.md). This is not general chat. A shared IP budget limits calls.
Other unrecognized requests still go to Prism for command selection and Sarvam 105B for line numbers.
If Prism isn't sure, the app says "I didn't get that". After "let me explain", Prism also picks which move you described. It never says if the move is right.
