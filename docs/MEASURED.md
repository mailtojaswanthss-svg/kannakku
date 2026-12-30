# What we measured, and what it can't do

The short version is in the [README](../README.md).

## Results

| What we measured | Result |
|---|---|
| Wrong steps called "matches" | **0 of 50** |
| Right steps called wrong | **0 of 50** |
| Wrong sums without x called "equal" | **0 of 1,600**, made up by [a test](../tests/test_sums.py) |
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
| Everyday talk (29 December): 232 sentences we made up and typed, with the real Sarvam 105B | **177** did exactly what we meant the first time. After fixes made with these same sentences, **194**, so that is not a score for new people. Changing a line (11 of 20) and checking the work (7 of 12) are the weakest. Half of the answers came within 0.48 seconds, without the voice. [Every miss](orchestration-evaluation.md) |
| Photos of printed pages | 6 readings of **2 pages we made ourselves**: all 24 questions found. When a fraction lost its shape, the app asks which one it is. About 2 seconds each |
| Numbers in our replies, spoken in 11 languages and heard back by Saaras | In Kannada, Bulbul said 150 as 100, and dropped the tens in other numbers such as 120, 250 and 750. We send all 81 such numbers as words now, and **81 of 81** were heard right. In the other ten languages, with about 15 numbers in each, we found no number said as a different number. Saaras could not make out one of them, 15 in Bengali. No person has listened to these. [Survive India](https://github.com/wicolian/survive-india) found this fault, and we checked ours because of them |
| The new English voice (28 December), with numbers that are easy to mix up, such as 13 and 30, 3 tries each, heard back by Saaras | **48 of 48** right. The old voice had 45 of 48. With 16 equations, 2 tries each, both had 31 of 32: the new voice's 118 was once heard as 180. On a Tamil page, the old voice still reads the equations. No person checked these clips |
| 45 other clips from the same voice set: 14 people, 3 of them new to us, and 29 different sums | We chose them by their text, before listening, and ran them once, on 26 December. **0 wrong lines** were added. **24** were right at once. **15** had two meanings, so the app asked, and the right one was always a choice. For **6** it said "please say it again". English sums without x, so this is not a score for algebra |
| The new maths (29 December): 51 sentences, such as "x squared minus 5x plus 6 equals 0", said three times by one computer voice | **148 of 153** heard and read right, and the other five added no wrong line. [The script](../experiments/hear_higher.py). We mended our reader with these same sentences, so this is not our accuracy |
| Word problems and graphs (29 December): 20 sentences, such as "Ravi is 5 years older than Meena, and together they are 25", said three times by one computer voice | **59 of 60** heard and read right. In three of them a name was spelled another way, Geeta for Gita. Once "pens" was heard as "pence", and the app said that it could not read the story. The same script, with "stories" after its name. We built our reader with sentences like these, so this is not our accuracy |
| Equations with x from new people, in our own app | Not measured yet |

We built the parser with those 10 lines, so 19 of 20 is **not** our accuracy. The 100 steps are made up and typed in.
Details are in [RESULTS.md](../experiments/RESULTS.md), written by [a script](../experiments/measure.py) and not by hand.
The made-up mistakes are counted by [another script](../experiments/count_slips.py), and the unusual commands by [a third](../experiments/measure_commands.py). The photo test was done by hand, and its script and pages are not in this repo.

### What it can't do

- Not a whole school syllabus: no geometry proofs, constructions, statistics, matrices or logarithms. No letters e, i, l and o. Powers stop at 12, and equations at the fourth degree.
- Powers, two unknowns, greater than and less than, coordinates, sin, cos and tan, limits, derivatives and integrals are new, and work in English and Tamil only. We tested them with typed lines,
  and with about 100,000 random turns to find crashes. No student has tried them.
- By voice, only one computer voice in each language has tried the new maths, and it speaks more clearly than people do. In Tamil, 68 of 70 sentences were heard well enough to read.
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
- **No blind student has tried it yet.**
- **TalkBack on a real phone:** one try, on 27 December, by Monith from our team, on a Samsung Galaxy S23 FE with Chrome and Bluetooth stereo earphones. 4 of 6 tests passed. Some controls were read only as "button", and the beep when recording stops was not heard. Voices also talked over each other at times. [All three were changed](https://github.com/mailtojaswanthss-svg/kannakku/pull/8) after that, and are not tried on that phone again yet.
