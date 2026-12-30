# Results, testers and limits

The short version is in the [README](../README.md).

## Results

| What we measured | Result |
|---|---|
| Wrong steps called "matches" | **0 of 50**, made up and typed |
| Right steps called wrong | **0 of 50**, made up and typed |
| Wrong sums without x called "equal" | **0 of 1,600**, made up by [a test](../tests/test_sums.py) |
| 45 clips of 14 strangers from a [public voice set](https://huggingface.co/datasets/marsianin500/Speech2Latex), run once | **0 wrong lines** added. **24** right at once. For **15** it asked which meaning, and the right one was always a choice. For **6** it asked to hear it again. English sums without x |
| Our 10 test lines, said by the two of us | **19 of 20** right. We built the parser with these lines, so this is not our accuracy |
| The new maths: 51 sentences, said three times by one computer voice | **148 of 153** heard and read right. The other five added no wrong line. We mended our reader with these same sentences, so this is not our accuracy |
| 232 everyday sentences, made up by us and typed, with the real Sarvam 105B | **194** did exactly what we meant. It was 177 the first time. We then fixed things with these same sentences, so 194 is not a score for new people. [Every miss is listed](orchestration-evaluation.md) |
| Time from sending a clip to the first sound, on our laptop | middle **1.7 s**, slowest **2.9 s** |
| Equations with x from new people, in our own app | **Not measured yet.** [One person](RESULTS.md#people-who-tried-it) is too few |

Every number, with the ones that are less good, is in [MEASURED.md](MEASURED.md).

### People who tried it

One person from outside our team so far, on 27 December. They agreed to be filmed. We will add more people as they try it, also when it goes badly.

| Tester | What happened | What we changed |
|---|---|---|
| T1 | It heard their first equation right. Then they said "Another question" and a new equation. It didn't understand, put the new equation under the old one, and marked their next right step "Check". | "Another question" with an equation now starts it. A new equation that doesn't belong to the open question is now asked about. Their words are [a test](../tests/test_new_question.py). They have not tried it again yet. |

On 28 December we also typed what a new person might say, such as "I want to solve 5x + 3 = 2x + 24" and "is 3x = 21 correct?". Eight failed the
first time, and 15 of 21 others that night. We fixed them, and they are [tests](../tests/test_first_sentences.py) [now](../tests/test_reviewer_sentences.py). This was us, not new testers.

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

## About the film and the languages

- **In the film:** the app is real, shortened. The app's voice is Sarvam Bulbul. The presenter, the student's voice, the music and the story shots are AI. Our [first demo](https://youtube.com/shorts/K0lu7-3Mm_E), 1 minute 39 seconds, is on YouTube.
- **The demo in Tamil:** [listen to it](../static/demo-tamil.mp3), sound only. Dubbed by Sarvam.
- **Languages that work today:** Tamil, Hindi, Telugu, Malayalam, Kannada, Bengali, Marathi, Gujarati, Punjabi, Odia and English, spoken alone or mixed with English maths words. All except Tamil and English are new. We tested the new ones with computer voices, and no speaker has checked them yet.
