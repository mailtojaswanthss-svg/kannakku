# Kannakku

A voice maths notebook for blind students. The student says each line of their own algebra in Tamil, Hindi, Telugu, Malayalam, Kannada, Bengali, Marathi, Gujarati, Punjabi, Odia, English or a mix. Kannakku reads it back, remembers it, and says which line to check. It never gives the next step or the answer.

Built for the Sarvam Year-End Hackathon, track "Learn a New Skill". Everything closes at 12 am IST as 29 December 2026 ends. A small app that works beats a big one that does not.

## Rules that must never break
1. Read back every line. The student carries on if it is right, or says "no" to remove it. Read back the meaning, never the heard words, and say the grouping, such as "the whole of x plus one, by two".
2. If a line has two meanings, ask. Never guess silently.
3. Code checks the maths. An AI model never decides whether a step is right.
4. If the checker is not sure, it says "I can't verify that step". It never says "correct" when unsure.
5. Never say the next step, the answer, or the corrected line, even if the student asks. If they ask why, slips.py may name the kind of slip and where to look. If two slips fit, say you can't tell.
6. Never choose a meaning because it makes the student's step correct. That would hide their mistake.
7. Everything works without seeing the screen, by TalkBack and by keyboard.

## Scope
In: linear equations with one unknown, and sums without x, in 11 languages. In English and Tamil also the topics in higher_maths.py, simple word problems, and graphs by ear. Whole numbers, fractions, decimals, percent, brackets, x on both sides. Add, read, repeat, edit, undo and check lines.
Out: geometry proofs, statistics, matrices, logins, databases, more languages than the 11 we have. Do not add these.

## Stack
Python 3.12 for everyone, so a trained model loads the same on both laptops. Flask, SymPy, pytest, requests, python-dotenv. NumPy and scikit-learn for the pause model, in requirements-ml.txt. Plain HTML, CSS and JavaScript in static/. No frontend framework and no build step. Pin versions in the requirements files.

## Team and build order
Two people. Finish each stage before starting the next.
1. Backend: sarvam.py, parser.py, checker.py, notebook.py, app.py. Test with text and saved clips.
2. ML: collect voice clips, train and score the pause model.
3. Frontend: static/, sound, TalkBack and keyboard.
Jaswanth owns parser.py, checker.py, meaning.py, notebook.py, app.py, merging and submission.
The teammate owns sarvam.py, voice clips, the pause model and putting the app online. sarvam.py comes first, because voice needs it.
Both share the frontend, testers, results, README, posts and video.
Each person works on their own branch. main always works.

## Folders
app.py                 Flask routes only
kannakku/sarvam.py     all Sarvam calls, nowhere else (docs/DEVELOPING.md lists the functions app.py expects)
kannakku/parser.py     words to equation meanings
kannakku/checker.py    checks a step
kannakku/notebook.py   lines, edits, undo, commands
kannakku/speech.py     equation to spoken words
kannakku/slips.py      names the kind of slip between two lines, only when the student asks why
kannakku/moves.py      finds what the student really did between two matching lines, for "let me explain"
kannakku/practice.py   makes practice questions, and solves an example with other numbers for "teach me"
kannakku/progress.py   counts the kinds of slip in the last questions, for "my progress"
kannakku/photo.py      finds the questions in the text of a textbook photo, or in the lines a teacher typed
kannakku/replies.py    every sentence we say, in English and Tamil
kannakku/languages/    one file for each language after Tamil and English, for the words we understand and say. Page words: static/more-words.js
kannakku/limits.py     use limit, so nobody can finish our credits
kannakku/meaning.py    chooses between two meanings, or asks
static/                index.html, style.css, landing.css (the home page, and showing one place at a time), app.js (each turn, and hands-free), sound.js (tones and voice), words.js (every word on the page), maths.js (draws equations)
                       camera.js (takes the photo of a page by itself), teacher.js (questions in a link)
                       presentation.js (lights up what is being said), shell.js (day and night, the settings panel, the menu), story.js (the example), recorded.js and voice/ (made by page_voice.py, never edit them)
tests/                 pytest files
experiments/           saaras_test.py, meaning_model.py, measure.py (writes RESULTS.md, never edit its numbers by hand)
                       page_voice.py (records our fixed sentences), browser_smoke.py and browser_upgrades.py (test the page in Chrome), count_slips.py (counts how often the kind of slip is named right)
                       card.txt (the right equation for each line of the recording card)
docs/                  recording-card.pdf (made from the .html beside it), phone-test.md, DEVELOPING.md (how to work on it), pictures for the README
voices/, recordings/   private, never committed

## Shared shapes (do not change without telling the team)
Meaning: {"left": "(x+1)/2", "right": "3"}   plain maths text made by our parser only
Line: {"id": 2, "heard": "x plus one whole by two equals three", "meaning": Meaning, "status": "start|ok|check|unverified"}
Notebook: {"lines": [Line], "pending": null or {"heard": "...", "options": [Meaning, Meaning], "replace_id": null or 2}, "history": [older copies of lines, at most 20],
           "example": null or {"question": Meaning, "step": 0}, "explain": false or true}
  explain is true when we asked "What did you do to get your last line?" and wait for the student's own words.
  example is open when the student is stuck: a question we made, with other numbers, and the step we said last. It waits for "next".
  pending.options is [] when waiting for the new text of line replace_id. If replace_id is null too, we asked "start a new question?", and heard is its equation or "".
  Then pending may also have "line": Meaning, an equation from nowhere in the middle of a question. "Yes" starts a new question with it, "no" adds it as a line, "cancel" drops it.

POST /api/turn   form fields: audio (file) or text, notebook (JSON), language ("ta-IN", "en-IN", "hi-IN", "te-IN", "ml-IN", "kn-IN", "bn-IN", "mr-IN", "gu-IN", "pa-IN" or "od-IN"), choices (JSON list of questions from a photo or a teacher, may be left out)
             progress (JSON list, one item for each question, oldest first: the kinds of slip in it, such as [["sign"], []], may be left out)
  returns {"heard", "action", "notebook", "say": [{"text", "language", "side": "left|right|centre"}], "slip", "error": null or a short message}
  a left or right part also has "maths", such as "2x+5". The page draws it and lights it up while we read it.
  slip is null, or the kind of slip in the line just added or changed. It is only for the browser's progress list. Never show it or say it (rule 5).
POST /api/speak  JSON {"text", "language", "slow"}   returns audio/wav
POST /api/photo  form fields: photo (JPG or PNG), language   returns {"questions": ["2x + 5 = 15"], "say", "error"}
POST /api/questions  JSON {"text"}, the lines a teacher typed   returns {"questions", "say": [], "error"}. It needs no Sarvam call
  The first three return status 429 when the use limit is reached. Count the cost before every new kind of Sarvam call in app.py.
GET /health      returns {"ok": true}

The notebook and the progress list live in the browser and are sent with each turn. The server saves no audio, no photos, no transcripts and no notebooks. Treat everything from the browser as untrusted. For the notebook: check its shape and size, and read each stored meaning again with our own strict function. It follows normal maths order and gives exactly one meaning, so a stored x+1/2 is never unclear. parse() is only for new speech.

## Parser
- Rules only. No AI model here.
- parse(text) returns a list of Meanings: none (not an equation), one, or two.
- Handles digits, English number words, Tamil number words in Tamil script and in English letters, and mixed sentences.
- Treat x, X, ex, eggs, எக்ஸ் as the unknown only where a variable makes sense.
- Operators: plus, minus, equals, into, by, whole by, and Tamil words such as kooda, koottina, irundhu, kazhicha. Keep every word list in one place so a speaker can correct it: Tamil in parser.py, the others in kannakku/languages. Never add a word that has two meanings.
- "whole by" always groups. "x plus one by two" has two meanings. "two into x plus three" has two meanings.
- Accept maths symbols too, because speech to text may return "2x + 5 = 15".
- Build numbers with Fraction. Never pass raw text to eval, sympify or parse_expr.
- "15 percent of 200" is stored as 15%*200. "200 plus 10 percent" is never taken, because it could be 10% of the 200. "of" works only after a percent.
- "x by two minus one by five" is two fractions, so it has one meaning. Teachers say it this way. The app still reads it back.
- If both sides are unclear, ask about the whole equation: both sides grouped, or neither.

## Checker
- check(previous, current) returns "ok", "check" or "unverified".
- "ok" only if both are linear in x, each has exactly one solution, and the solutions are equal.
- "check" only if both have exactly one solution and they differ.
- Everything else is "unverified", including 3 = 3, x = x, no solution, powers and two unknowns.
- is_equal(line) is for a line without x, such as 1/2 + 1/3 = 5/6. Both sides are worked out with exact fractions. Equal is "ok" and we say "Both sides are equal". Not equal is "check", also on line 1. Such a line is never compared with another line, and the next line with x is never compared with it.
- The first line with x is the question. Its status is "start" and it is not checked.
- Compare each new line with the last line whose status is "start" or "ok".
- After an edit or undo, check every later line again.
- A student may jump several steps. If the solution matches, that is "ok".

## Turn order
1. Saaras turns speech into text.
2. "Stop" only ends hands-free. A question stays open. "I'm stuck", "help", "too hard" and "slower" come next. An example then waits for "next": its numbers are never the student's, so this keeps rule 5. After that, if something is pending, use this turn as the reply to it. "No" or "undo" cancels the question and adds nothing. "New question" also works then. It asks "yes or no?" if a question is not finished, and undo brings the old lines back. An equation after a finished question starts the next one. In the middle of a question, an equation that follows from no line, fits no slip and shares no part with a longer line may be a new question, so it reads it back and asks.
   "Let me explain" opens a question about the last matching line. Prism (sarvam.choose_move) only picks which move the student described. moves.py knows which one they made, and with which number (parser.numbers_in reads the number they said, not the AI). Never say the real move, only whether the two fit.
   "Is my answer right?" is a check. "Solve 2x + 5 = 15" starts a question, but only when none is open. Asking for the answer is always refused.
3. If the turn contains an edit word and a line number, in any order, treat it as an edit before trying an equation. "Edit line 2. Three x equals twenty-one" and "Line 2 edit pannu, three x equals twenty-one" both replace line 2. It must never add a new line.
4. The parser tries it as an equation. This is the fast path. It must not call Sarvam 105B.
5. One meaning: add the line, read it back, say its status.
6. Two meanings: kannakku/meaning.py chooses, or the app asks "Did you mean the whole of x plus one, by two? Or x, plus one by two?"
7. No equation: match simple commands with rules (read, repeat, undo, no, edit line 2, check).
8. Only if the rules fail, Prism picks the action, and below 0.6 the app says it didn't get it. Then sarvam-105b-conversations finds the line number, as JSON. The app writes the spoken reply. Never speak text written by the model.
9. If it is still unclear, say "I didn't get that. Please say it again."

## Sarvam API
Base URL https://api.sarvam.ai. Docs: https://docs.sarvam.ai. Read the relevant docs page before writing each call. If the docs differ from this file, follow the docs and tell me.

Speech to text: POST /speech-to-text, header api-subscription-key, multipart form
  file, model=saaras:v4, mode=verbatim or codemix, language_code=ta-IN, en-IN, hi-IN, te-IN, ml-IN, kn-IN, bn-IN, mr-IN, gu-IN, pa-IN, od-IN (Odia, not or-IN) or unknown, keyterms=JSON list in one field (50 at most)
  Send the file with a type, such as application/octet-stream. Without one, Saaras answers 400.
  On our computer-voice clips, ta-IN with codemix gave the cleanest text (2x plus 5 equals 15). unknown once returned Telugu script.
  Clips up to 30 seconds. Returns transcript, language_code, language_probability.
Text to speech: POST /text-to-speech, header api-subscription-key, JSON
  text (2,500 characters at most), language_code, model=bulbul:v4-flash, speaker, pace
  Returns audios, a list of base64 strings, WAV by default. Write Tamil words in Tamil script.
Meaning choice: POST /v2/systemone, header api-subscription-key, JSON
  {"model": "sarvam-prism", "state": "...", "questions": {"meaning": {"type": "choice", "instructions": "...", "criteria": {"a": "...", "b": "..."}}}}
  Returns answers.meaning.choice, confidence and probabilities. For "how sure is it", use probabilities[choice]. confidence is a rescaled number, not the probability.
Commands: POST /v2/chat/completions, header Authorization: Bearer KEY, JSON
  model=sarvam-105b-conversations, messages, temperature, max_tokens, response_format (JSON schema)

Every call: 20 second timeout, at most 2 retries on 429, 500 and 503 only, and a clear spoken error. Never log audio, transcripts or keys. Reuse saved speech only for a fixed list of our own phrases, such as "Matches line 1", because we have limited credits. Never save speech that contains a student's equation.

## Secrets and privacy
- The key is SARVAM_API_KEY in .env. It is used on the server only. Never send it to the browser, print it or commit it.
- .gitignore must include .env* (but not .env.example), voices/, recordings/, *.joblib, results.csv, __pycache__/ and .venv/.
- Do not open, print or edit .env.

## Accessibility
- One large button to start and stop talking. Space does the same when no control has focus.
- Real buttons and labels, visible focus, strong contrast, large text, layout works at 200% zoom.
- Show every spoken reply as text too. Do not put it in a live region while our own voice plays, or TalkBack will talk over it. Give a setting: "Kannakku speaks" or "my screen reader speaks".
- Play a short sound when listening starts and stops. Never start audio before the first tap.
- Hands-free starts only after a press. The microphone is never open while Kannakku talks. If hands-free ends by itself, say so.
- Give messages for no microphone permission, no internet and no speech heard.

## Working style
- Work on one prompt at a time. Show a short plan first, then build.
- Write the tests first for the parser and checker.
- Run pytest before saying something works. Show me the real output.
- Do not invent test results, users or numbers.
- When a piece of work is finished and pytest passes, commit and push it so the other person can see it. Use a short, honest message.
- Before each push, check the changes for keys, voice clips and private names, and update "Where things are" in README.md.
- Explain new code to me in simple words. I am a second-year student and must be able to explain it to a judge.
