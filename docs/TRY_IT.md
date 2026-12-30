# Try Kannakku

The short version is in the [README](../README.md).

## Try it in 60 seconds

**No microphone?** [Open the app](https://kannakku-preview.onrender.com/) and press **Play an example**. In about 45 seconds you hear a wrong step, why it is wrong, the mended line, and an equation with two meanings. Then you choose which one was meant.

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
| `x = 7` | "Line 3. x equals 7. Matches line 2. When x is 7, both sides are 38. Well done! For another one, say, next question." |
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

## See for yourself

| Question | Where to look |
|---|---|
| Does it work? | [Open the app](https://kannakku-preview.onrender.com/) and press **Play an example**: a mistake, the reason, the mended line and a two-way meaning, in about 45 seconds and without a microphone. Then finish a question of your own, and hear it put your answer back to check it. |
| How far does the maths go? | Say or type "x squared minus 5x plus 6 equals 0", or ask "what maths can you do?". It goes from sums to quadratics, two equations and first calculus. Then try "give me a word problem", or "play the graph of x squared". [What is still missing](RESULTS.md#what-it-cant-do). |
| Can you talk to it normally? | Yes. After `2x + 5 = 15` and `2x = 20`, say "the twenty in my second line should be ten". Sarvam 105B works out what you mean, our code checks it, and [it asks before it changes your line](HOW_IT_WORKS.md#how-it-works): "2 x equals 10. Replace line 2 with this? Say yes or no." |
| What does Sarvam do? | It is the ears and the voice: without Sarvam, the notebook can't hear you or read your equations aloud. [Each product, its job and its code](HOW_IT_WORKS.md#sarvam-models). |
| Who needs it? | A blind student doing homework alone, who can't look back at the last line. [What a study in Indian schools found](HOW_IT_WORKS.md#why). |
| What is different? | It asks when spoken maths has two meanings, puts each side of the equation in its own ear, and names the kind of mistake but [never gives the answer](HOW_IT_WORKS.md#how-it-works). |
| Is it easy to use? | One button to talk, 11 languages, and it works by voice, keyboard or typing. We test it in real Chrome, with an automatic accessibility check. [What still needs a real phone and real students](RESULTS.md#what-it-cant-do). |
