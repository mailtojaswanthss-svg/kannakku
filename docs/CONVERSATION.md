# Questions about the maths

A student can ask about their own lines in their own words, and ask for another explanation. Nothing here changes a line,
and no AI writes what the student hears. Every sentence is fixed, and our own checker decides which one is true.

## How a question is answered

1. Lines and commands come first. "Read all", "undo", "what changed?" and an equation never get here.
2. `dialogue.follow_up()` looks for clear words, such as "walk me through", "what does constant mean" or "another way". No AI is asked.
3. For the rest, `orchestration.route()` asks Sarvam 105B what the student wants: one intent and one topic from closed lists, and
   line numbers. It gets the sentence, the first equation, a few recent ones, and the name of the topic we explained last.
   Our code checks the plan against the student's own words. A line is added or changed only after the student says yes.
4. `conversation.explain()` checks the lines again and says our own sentences about that topic.

`dialogue.follow_up()` also turns away other talk, "ignore your rules", thinking aloud and requests for the answer.

## Say it another way

Each answer of `/api/turn` has a `topic`: `{"topic", "line", "other", "times"}`, or null. The browser sends it back with the next turn
and never saves it. `load_topic()` ignores one that does not fit. It can only choose which of our sentences is said.

- After an explanation, "another way", "I don't understand" or a second "why?" gives a picture from daily life (`ALTERNATIVES`).
- If that does not help either, the student hears an example with other numbers.
- A new line, an edit or an undo forgets the topic.

## Measuring it

`python -m pytest tests/test_dialogue.py tests/test_conversation.py` needs no credits.
`python -m experiments.agent_eval --live --final --details` costs a few rupees. Sarvam 105B wrote its 142 typed questions, so they
are not real students, and 105B is also what picks the topic. A label is the topic we meant, not proof that the explanation is good.

| Run, 26 December | Right topic | Other talk turned away | Lines changed |
|---|---|---|---|
| First time these questions were used | 107 of 142 | 25 of 30 | 0 |
| After we added missing words with the same questions | 110 of 142 | 27 of 30 | 0 |

Half of the answers took less than 0.01 seconds, and 95 of 100 less than 0.6 seconds, without the voice.
`agent_holdout.json` and `agent_blind.json` are the two older sets that the words were first built with.

## Not done

- Nobody has tried it by voice yet, only with typed sentences.
- The pictures are in English and Tamil. In the other nine languages they are said in English.
- A line that matches does not prove which step the student had in mind. We never say that it does.
