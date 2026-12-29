# Operating Kannakku by ear

## Starting

Open the page over HTTPS or localhost. The first keyboard stop is the existing skip link to Talk. Press Alt+V from anywhere, or Tab to **Settings**, press Enter, then Tab to **Voice navigation** and press Enter. The **Start** button at the top opens the same guide, and asks for your language first. Alt+V also toggles navigation when the browser and assistive technology pass that shortcut through.

Allow microphone access in the browser prompt. With English selected you will hear “Welcome to Kannakku. Say Start to begin.” Wait for the rising tone. Say **Start**, **Begin**, **Let's begin** or **Open Kannakku**. These use the same Start button as a direct press. Pressing Start directly skips the greeting and asks for a language. Say English, Tamil or the name of another supported language. You can also say **read options**, **more options** and **option 2**. Tamil and English can be mixed.

No microphone is requested on load or after a reload. The first permission dialog belongs to the browser. Use the device's accessibility controls to allow access. If denied, enable the microphone in site permissions, return to the page and activate Voice navigation again. A browser may ask again after a track is released.

## Moving around

Kannakku is one page. Home goes to the header without erasing the notebook. To return to work, say **notebook**. Say **voice help** for a spoken reference.

| Task | English | Tamil or Tanglish |
|---|---|---|
| Begin | Start | தொடங்கு, start pannunga |
| Move | Next option, previous option | அடுத்த விருப்பம், முந்தைய விருப்பம் |
| Choose | Select this | இதை தேர்வு செய், select pannunga |
| Orient | Where am I, read available options | நான் எங்க இருக்கேன், விருப்பங்கள் |
| Return | Go back, home | பின்னால் போ, முகப்பு |
| Study | Notebook, practice, my progress | கணக்கு நோட்டு, பயிற்சி, முன்னேற்றம் |
| Camera | Scan textbook | கேமரா, scan pannunga |
| Change settings | Settings, language, high contrast | அமைப்புகள், மொழி, அதிக கான்ட்ராஸ்ட் |
| Hear our demo | Tamil demo | Tamil demo |
| Playback | Repeat, slower, faster | மீண்டும் சொல், மெதுவாக, வேகமாக |
| End | Cancel, stop listening | ரத்து, நிறுத்து |

The voice cursor uses enabled, rendered controls. Listen to up to six choices at a time. Say **more options** to advance. Say an option number or move and select. Settings and teacher controls are scoped to the open section. The lights-off dialog uses the browser's modal focus boundary. **Lights on** leaves it. **Go back** follows recent sections. **Undo** changes notebook history.

Try saying 2x plus 5 equals 15, then 2x equals 20. Listen for the check prompt. Say edit line two, 2x equals 10, then x equals 5. Say read line one, then home. Use the original undo or edit commands to recover from misrecognition. Existing main-branch math behavior applies, including saving an ordinary dictated line without an extra confirmation.

For a textbook, allow camera access and follow the spoken positioning instructions. Say the question number when choices arrive. For a teacher link, say **teacher**, move to the question field and select it. Dictate a line at a time. Say **clear field** to start over or **make the link** to prepare it. Sharing, external links and the native file picker pause at the focused control. Press Enter or double tap to proceed and follow the operating system prompts. Activate voice navigation again afterwards.

## Lessons and interrupted turns

Say "Show me an example" for a separate worked lesson. The notebook keeps your lines. "Play an example" on the empty home screen still runs the home page example.

Changing the language using the selector cancels the pending turn and stops listening. Activate Voice navigation again in the chosen language. Escape cancels a pending turn. Talk interrupts it and opens a fresh recording. Discarded replies cannot overwrite the next session. Cancellation cannot undo provider processing already in progress.

After three consecutive recognition failures or unavailable choices, listening stops. A successful navigation command clears the count.

## Speech, privacy and recovery

- Speech and recording alternate. The first stream is disabled throughout the greeting. Later recordings close before playback. The listening tone finishes before recording starts. Speak after the tone, then pause for about three seconds. After prolonged silence or repeated failed recognition, restart with Voice navigation.
- To interrupt playback use Talk. Escape stops listening and playback. Voice commands cannot interrupt sound already playing. No background listening or wake word is used. Use headphones to reduce echoes and other voices.
- **My screen reader** disables automatic listening. The app cannot know when another reader finishes speaking. Use Talk manually in this mode. Select Kannakku's voice in settings to restore voice navigation. The application uses the live region for reader mode and playback failure. Browser focus announcements may still be audible.
- If the network fails, check connectivity and reactivate. Stored lines remain in the browser. If playback is blocked, use a direct gesture or the screen reader. The normal audio and request budgets apply. A long session may reach the existing limits.
- Saaras processes microphone clips. The browser sends the screen name and public labels with opted-in audio turns. Sensitive field contents are excluded from control labels. Spoken dictation may be read back through Bulbul. The existing Sarvam classifier can suggest a limited movement for unfamiliar navigation requests. It receives the screen and utterance, cannot click or edit, and uses the existing budget hook. Exact commands and localized labels take precedence. Ambiguous utterances on notebook screens can still be misrecognized.
- The normal Talk, typing and hands-free paths remain available. The new mode is opt-in. Its state is in memory. Start and language prompts cover all eleven languages. Extended guidance is in English and Tamil, with English fallback for other locales. Native speaker review is pending.

## On the live site

The live server speaks only its own last reply and the fixed words of our page (`page_words()` in `production.py`). So the voice cursor names a line or a
photo question by its number, and **select this** reads the maths. After a maths reply, **repeat** asks the notebook to read the line again. A dictated line is
read back once. A new sentence in `navigation.js` needs nothing else, but it must be one whole string between double quotes.

## Review and reproduction

Run from the repository root with the existing browser requirements, Chrome and FFmpeg on PATH.

- `python -m pytest -q` passed 2,600 tests with 14 skips, including 85 navigation cases.
- `python -m experiments.browser_navigation` passed. Real Chrome used a fake microphone and camera, scripted transcription and simulated playback. A one-gesture sequence used actual silence detection through Start, language and stop. Longer workflows simulated phrase boundaries. English, Tamil and Tanglish scripts used the same math expressions and English edit wording with different startup and review requests. They exercised correction, reading and returning home. Additional checks included practice, progress, guided OCR, teacher links, settings, reader handoff, permission denial, offline behavior, cancellation and lights off.
- `python -m experiments.browser_smoke` with AXE_JS set to axe.min.js passed. `python -m experiments.browser_upgrades` passed all 12 checks. Additional Chrome axe checks on home, language and settings with forced colors and reduced motion reported no violations after a contrast fix. All language choices fit at 360 CSS pixels in that check.
- `python -m experiments.navigation_speech --live` requires Sarvam credentials and spends credits. The same 15 synthetic Bulbul to Saaras cases scored 12/15 initially, then 13/15, then 15/15 after alias fixes. This is a regression check with chosen language codes and no model fallback. Six additional typed navigation paraphrases routed correctly on retest, including three using the live model path. These results do not estimate accuracy for new speakers.

Before release, repeat the example without looking at the screen on Android Chrome with TalkBack, iOS Safari with VoiceOver and Windows Chrome or Firefox with NVDA. Check the permission prompt, announced names, keyboard order, interruption, changes of language, camera positioning, OS sharing, network loss and return from background. Check for duplicate speech and audio leakage with speakers and headphones. No physical-device or blind participant validation has been performed for this branch.
