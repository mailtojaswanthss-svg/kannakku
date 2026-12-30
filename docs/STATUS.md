# Where things are

Every part of the project, where its code is, and how far it is.

| Part | Where | Status |
|---|---|---|
| Voice navigation | [Operating by ear](VOICE_NAVIGATION.md) | Opt-in from the landing page. Automated Chrome checks passed, also with the live site's rules. Real-user and physical screen-reader testing pending |
| Questions about the maths, and "say it another way" | [`kannakku/conversation.py`](../kannakku/conversation.py), [`dialogue.py`](../kannakku/dialogue.py) | ✅ It never changes a line, and never makes up a sentence. Tried only with typed sentences. The sentences need a check by native speakers. The pictures are in English and Tamil only |
| Everyday talk: works out what a student wants, and asks before it changes a line | [`kannakku/orchestration.py`](../kannakku/orchestration.py) | ⏳ Live since 29 December. [194 of 232](orchestration-evaluation.md) typed sentences that we made up did exactly what we meant. We fixed it with the same sentences. Next: people say them aloud |
| The first minute, and a natural voice | [`app.js`](../static/app.js), [`sound.js`](../static/sound.js) | ✅ The first press says what to say, each tip comes once in a visit, and an equation is one recording that moves from the left ear to the right. In English, except the voice. Our check found "equals" in 28 of 28 recordings. No student has compared it with the old one yet |
| The first mistake in a chain, and yes or no only when the AI had to guess | [`kannakku/tutor.py`](../kannakku/tutor.py), [`kannakku/notebook.py`](../kannakku/notebook.py) | ⏳ Live since 29 December. Tested with typed and robot speech only |
| App | [`app.py`](../app.py) | ✅ Works with voice and typed lines |
| Parser | [`kannakku/parser.py`](../kannakku/parser.py) | ✅ 11 languages. No score yet on new people |
| Checker | [`kannakku/checker.py`](../kannakku/checker.py) | ✅ 100 of 100 made-up steps and 2,400 of 2,400 made-up sums judged right |
| Notebook and commands | [`kannakku/notebook.py`](../kannakku/notebook.py), [`speech.py`](../kannakku/speech.py) | ✅ Works with voice, in all 11 languages |
| Maths of class 8 to 10, and the first steps of class 11 | [`kannakku/higher_maths.py`](../kannakku/higher_maths.py), [`higher.py`](../kannakku/higher.py), [`higher_bank.py`](../kannakku/higher_bank.py), [`tamil_maths.py`](../kannakku/tamil_maths.py) | ⏳ Thirteen topics with step-by-step examples, in English and Tamil. Tested with typed lines in Chrome, and with a computer voice in each language. Next: people say them aloud on a phone |
| Word problems | [`kannakku/stories.py`](../kannakku/stories.py), [`story_talk.py`](../kannakku/story_talk.py) | ⏳ Simple stories about one number and two people, in English and Tamil. Prices and shapes in English only. Tested with typed lines, in Chrome too, and with a computer voice in each language. Next: people say them aloud |
| A graph that you hear | [`kannakku/graphs.py`](../kannakku/graphs.py), [`static/sound.js`](../static/sound.js) | ⏳ Lines and curves up to x cubed, sin and cos, in English and Tamil. We measured the tone in Chrome. Next: a person listens to it, and says if they can tell the shapes apart |
| A proper ending, and today's homework page | [`kannakku/homework.py`](../kannakku/homework.py), [`static/app.js`](../static/app.js) | ✅ In English and Tamil. Tested in Chrome, also after a reload. No teacher has got a page yet |
| Several steps in one go | [`kannakku/working.py`](../kannakku/working.py) | ⏳ Works with computer voices and our own joined clips. Needs people saying a whole working |
| Kind of mistake | [`kannakku/slips.py`](../kannakku/slips.py) | ✅ Tested with thousands of made-up mistakes, not with real students |
| "Let me explain" | [`kannakku/moves.py`](../kannakku/moves.py) | ✅ Finds the right move in 2,000 made-up steps. Tried with typed words and a computer voice, not with a student |
| Practice questions and "teach me" | [`kannakku/practice.py`](../kannakku/practice.py) | ✅ Five kinds with x, from easy to hard, and two without: division and fractions. Every example step passes our own checker |
| My progress | [`kannakku/progress.py`](../kannakku/progress.py) | ✅ Tested with made-up lines, not with a real student |
| Textbook photos, with the printed words translated | [`kannakku/photo.py`](../kannakku/photo.py) | ⏳ Works on pages we made. Needs real books |
| Photo with voice help | [`static/camera.js`](../static/camera.js) | ⏳ Works with a made-up camera. Needs a real phone and real books |
| The page: home, notebook, all tools and teacher's part, one at a time, and the settings panel | [`static/index.html`](../static/index.html), [`landing.css`](../static/landing.css), [`shell.js`](../static/shell.js) | ⏳ New on 29 December, without 3D. In 11 languages. Checked in Chrome with voice, keyboard and an automatic accessibility check. When you type, the reply is also shown above the box. Next: a real phone, and people who did not build it |
| Hands-free | [`static/app.js`](../static/app.js) | ⏳ Works in Chrome on a laptop, also with made-up fan noise. Needs a real phone |
| The demo in Tamil, sound only | [`demo-tamil.mp3`](../static/demo-tamil.mp3), [`dub_demo.py`](../experiments/dub_demo.py) | ✅ Beside the notebook. Dubbed once by Sarvam. Nobody outside our team has checked the Tamil |
| Questions written for a teacher | [`kannakku/drafts.py`](../kannakku/drafts.py), [`question_agent.py`](../experiments/question_agent.py) | ✅ Works on the live site: it wrote five equations there on 26 December. On our laptop it took about 5 to 10 seconds each time. It makes its own agent in the account of the key. No teacher has used it yet |
| A teacher's voice note in the student's language | [`kannakku/dubbing.py`](../kannakku/dubbing.py), [`static/voicenote.js`](../static/voicenote.js) | ✅ On the live site. Three real notes so far, 7 to 11 seconds long, in a computer voice. Each was in Tamil after about 1 minute. The two with numbers had every number right. In the third, two sentences were joined and the meaning changed, so the page asks the teacher to listen before sending. No teacher has used it yet. Two notes a day for everybody together, because one minute costs 40 rupees |
| A voice help desk for teachers and parents | [`kannakku/helpdesk.py`](../kannakku/helpdesk.py), [`static/helpdesk.js`](../static/helpdesk.js) | ✅ Live, 20 calls a day for everyone together. Tested in Chrome with a made-up agent. On 27 December a small program of ours made a real call, with the same messages as the page: the agent greeted, understood the question and answered. Later that day a test with recorded speech pressed the button on the live page: it connected, and the agent told it how to start. No teacher or parent has tried it yet. It is for questions about using Kannakku, never for maths |
| A teacher's link | [`static/teacher.js`](../static/teacher.js) | ✅ Works on the live site, tried in Chrome on a laptop. No teacher has used it yet |
| Replies | [`kannakku/replies.py`](../kannakku/replies.py) | ✅ In English and Tamil |
| The nine newer languages | [`kannakku/languages`](../kannakku/languages), [`static/more-words.js`](../static/more-words.js) | ✅ 214 of 216 equations and 285 of 288 commands read right, with 2 computer voices for each language, whose clips also helped us fix the words. One equation was heard with a wrong number and read back that way. The other 4 times, the app asked again. Next: a speaker of each one checks the words |
| Sarvam calls | [`kannakku/sarvam.py`](../kannakku/sarvam.py) | ✅ All of them tried live |
| Use limit | [`kannakku/limits.py`](../kannakku/limits.py) | ✅ About 60 rupees an hour for a visitor, 200 a day for everyone |
| The film | [`demo.mp4`](demo.mp4), [`demo-short.mp4`](demo-short.mp4), [in words](FILM.md) | ✅ The real app, shortened. The presenter, the student's voice, the music and the story shots are AI |
| Page and sound | [`static/`](../static) | ✅ Works in Chrome on a laptop. ⏳ On a real phone with TalkBack, [4 of 6 tests passed](https://github.com/mailtojaswanthss-svg/kannakku/pull/8) on 27 December. The problems were changed after that. Next: the same tests on the same phone again |
| Recorded sentences | [`static/voice/`](../static/voice), [`page_voice.py`](../experiments/page_voice.py) | ✅ 1,833 fixed sentences in 11 languages, with the ones in "Hear an example". Never a student's equation |
| Tests | [`tests/`](../tests), [`browser_smoke.py`](../experiments/browser_smoke.py), [`browser_upgrades.py`](../experiments/browser_upgrades.py), [`browser_navigation.py`](../experiments/browser_navigation.py), [`browser_redesign.py`](../experiments/browser_redesign.py) | ✅ 3,753 pass, and so do the four scripts that test the page in Chrome. GitHub runs them all. 14 more use credits and run only when asked |
| Recording card | [`docs/recording-card.pdf`](recording-card.pdf), [`card.txt`](../experiments/card.txt) | ✅ Ready. Waiting for voices |
| Tester sheet | [`docs/phone-test.md`](phone-test.md) | ⏳ Ready, but nobody has done it yet |
| Score on new people | [`experiments/measure.py`](../experiments/measure.py) | ⏳ Waiting for voices |
| Hosting | [`DEPLOY.md`](../DEPLOY.md), [`production.py`](../production.py) | ✅ [Online](https://kannakku-preview.onrender.com/) on Render with Docker, and a bot to keep it awake. Typed lines and a teacher's link work there |
| Pause model | [`kannakku/meaning.py`](../kannakku/meaning.py) | ⏳ Not started. Until then, the app asks |

**The pause model** is our next experiment. People may pause in different places for (x + 1)/2 and x + 1/2. We want to train a small
model on those pauses, score it only on people it has never heard, and publish the number even if it is low.
