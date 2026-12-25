// Every word on the page, in English and Tamil. What Kannakku says back comes from kannakku/replies.py.
// Tamil speakers: correct the second one of each pair.

const WORDS = {
  skip: ["Go to the Talk button", "“பேசுங்க” பட்டனுக்கு போங்க"],
  language: ["Language", "மொழி"],
  contrast: ["High contrast", "அதிக கான்ட்ராஸ்ட்"],

  // the story
  headline1: ["Say your algebra.", "கணக்கை சொல்லுங்க."],
  headline2: ["Hear it back.", "திரும்ப கேளுங்க."],
  pitch: ["A maths notebook you talk to, made for blind students. In Tamil and English.",
          "பார்வை இல்லாத மாணவர்களுக்காக, பேசி எழுதுற கணக்கு நோட்டு."],
  playExample: ["Play an example", "உதாரணம் கேளுங்க"],
  tryDark: ["Try it in the dark", "இருட்டுல கேளுங்க"],
  linesTitle: ["It remembers every line.", "ஒவ்வொரு லைனையும் ஞாபகம் வெச்சுக்கும்."],
  linesText: ["On paper, you can look back. Without paper or braille, you hold every line in your head. Kannakku holds them for you. Say “read line 2” at any time.",
              "பேப்பர்ல திரும்பி பார்க்கலாம். பேப்பரும் பிரெய்லும் இல்லனா, எல்லா லைனையும் மனசுல வெச்சுக்கணும். அதை Kannakku உங்களுக்காக வெச்சுக்கும். எப்ப வேணும்னாலும் “லைன் 2 படிங்க”ன்னு சொல்லுங்க."],
  earsLeft: ["Left side on your left.", "இடது பக்கம் உங்க இடதுல."],
  earsRight: ["Right side on your right.", "வலது பக்கம் உங்க வலதுல."],
  earsText: ["The “=” stays in the middle, so you always know where you are. Put on earphones and listen.",
             "“=” எப்பவும் நடுவுல இருக்கும். அதனால எங்க இருக்கீங்கன்னு உங்களுக்கு எப்பவும் தெரியும். இயர்ஃபோன் போட்டு கேளுங்க."],
  playLine: ["Play this line", "இந்த லைனை கேளுங்க"],
  checkTitle: ["It points to the line. You find the mistake.", "எந்த லைன்னு அது சொல்லும். தப்பை நீங்க கண்டுபிடிப்பீங்க."],
  checkText: ["If a line does not fit your earlier work, Kannakku says which line to check. Ask why, and it names the kind of mistake. It never gives the answer.",
              "ஒரு லைன் முன்னாடி சொன்னதோட பொருந்தலனா, எந்த லைனை செக் பண்ணணும்னு Kannakku சொல்லும். ஏன்னு கேட்டா, என்ன மாதிரி தப்புன்னு சொல்லும். விடையை மட்டும் சொல்லாது."],
  exampleDone: ["Now you try. Press the button, and ask why.",
                "இப்போ நீங்க முயற்சி பண்ணுங்க. பட்டனை அழுத்தி, ஏன்னு கேளுங்க."],

  // lights off
  darkName: ["Lights off", "லைட் ஆஃப்"],
  darkHint: ["Close your eyes. Tap anywhere, or press Space, to talk and to stop.",
             "கண்ணை மூடுங்க. பேசவும் நிறுத்தவும், எங்க வேணும்னாலும் தொடுங்க, இல்லனா Space அழுத்துங்க."],
  lightsOn: ["Lights on", "லைட் போடுங்க"],

  // the lines
  reply: ["Last reply", "கடைசி பதில்"],
  lines: ["Your lines", "உங்க லைன்கள்"],
  line: ["Line", "லைன்"],
  // how a line did. Never say "correct".
  start: ["Question", "கேள்வி"],
  ok: ["Matches", "பொருந்துது"],
  check: ["Check", "செக் பண்ணுங்க"],
  unverified: ["Can't verify", "செக் பண்ண முடியல"],

  // the big button
  talk: ["Talk", "பேசுங்க"],
  stop: ["Stop", "நிறுத்துங்க"],
  wait: ["Wait", "இருங்க"],
  talkName: ["Talk. Press again to stop.", "பேசுங்க. முடிஞ்சதும் திரும்ப அழுத்தி நிறுத்துங்க."],
  space: ["or press Space", "இல்லனா Space"],

  // the other controls
  readAll: ["Read all", "எல்லாம் படிங்க"],
  again: ["Repeat", "திரும்ப"],
  againName: ["Repeat the last line", "கடைசி லைனை திரும்ப சொல்லுங்க"],
  // \u200b: on a small button, the word may go on in a new line here
  undo: ["Undo", "பழைய\u200bபடி"],
  undoName: ["Undo the last change", "கடைசியா மாத்தினதை பழையபடி மாத்துங்க"],
  why: ["Why?", "ஏன்?"],
  share: ["Send to teacher", "டீச்சருக்கு அனுப்புங்க"],
  copied: ["Your lines are copied. Paste them in a message to your teacher.",
           "உங்க லைன்கள் காப்பி ஆயிடுச்சு. உங்க டீச்சருக்கு அனுப்புற மெசேஜ்ல பேஸ்ட் பண்ணுங்க."],
  teach: ["Teach me", "சொல்லிக் குடுங்க"],
  practise: ["Give me a question", "ஒரு கணக்கு குடுங்க"],
  photo: ["Photo of a textbook", "புத்தகத்தை போட்டோ எடுங்க"],
  photoQuestion: ["Question", "கணக்கு"],
  badPhoto: ["I couldn't read that photo. Please try again.", "அந்த போட்டோவை என்னால படிக்க முடியல. திரும்ப முயற்சி பண்ணுங்க."],
  newQuestion: ["New question", "புது கேள்வி"],
  sureNew: ["Remove all your lines and start a new question? You can't undo this.",
            "எல்லா லைனையும் நீக்கிட்டு, புது கேள்வி ஆரம்பிக்கவா? இதை பழையபடி மாத்த முடியாது."],
  first: ["First", "முதல்"],
  second: ["Second", "ரெண்டாவது"],
  no: ["No", "வேண்டாம்"],
  yourTurn: ["Your turn.", "இப்போ நீங்க."],
  type: ["Press Talk and say a line. You can also type it here.", "“பேசுங்க” பட்டனை அழுத்தி லைனை சொல்லுங்க. இங்க டைப்பும் பண்ணலாம்."],
  send: ["Send", "அனுப்புங்க"],
  settings: ["Help and settings", "உதவி, செட்டிங்ஸ்"],
  canSay: ["Things you can say", "நீங்க இதெல்லாம் சொல்லலாம்"],
  keys: ["On a keyboard, press Space to talk and Space again to stop. Escape stops the voice. Ctrl and Z takes back the last line.",
         "கீபோர்டுல, பேச Space அழுத்துங்க, நிறுத்த திரும்ப Space அழுத்துங்க. Escape குரலை நிறுத்தும். Ctrl, Z ரெண்டும் சேர்த்து அழுத்தினா, கடைசி லைன் போயிடும்."],
  whoReads: ["Who reads the replies?", "பதிலை யார் படிக்கணும்?"],
  ourVoice: ["Kannakku's voice", "Kannakku குரல்"],
  theirVoice: ["My screen reader", "என் ஸ்கிரீன் ரீடர்"],
  privacy: ["Your lines are saved only in this browser. Your voice and photos go to Sarvam AI to be turned into text. Kannakku does not keep them.",
            "உங்க லைன்கள் இந்த பிரவுசர்ல மட்டும்தான் சேமிக்கப்படும். உங்க குரலையும் போட்டோவையும் எழுத்தா மாத்த Sarvam AI க்கு அனுப்புறோம். Kannakku அதை சேமிக்காது."],
  credits: ["Made by a team of two for the Sarvam Year-End Hackathon. Voices by Sarvam AI.",
            "Sarvam Year-End Hackathon க்காக ரெண்டு பேர் சேர்ந்து செஞ்சது. குரல்: Sarvam AI."],
  code: ["See the code", "கோட் பாருங்க"],

  // problems
  noMic: ["Kannakku can't use the microphone. Allow it in your browser settings, or type your line.",
          "மைக்கை பயன்படுத்த முடியல. பிரவுசர் செட்டிங்ஸ்ல அனுமதி குடுங்க, இல்லனா லைனை டைப் பண்ணுங்க."],
  noInternet: ["Kannakku can't connect. Your lines are safe. Check your internet, then try again.",
               "கனெக்ட் ஆகல. உங்க லைன்கள் பத்திரமா இருக்கு. இன்டர்நெட்டை பாருங்க, அப்புறம் திரும்ப முயற்சி பண்ணுங்க."],
  service: ["The service is unavailable. Please try again later.",
            "இப்போ சர்வீஸ் வேலை செய்யல. கொஞ்ச நேரம் கழிச்சு திரும்ப முயற்சி பண்ணுங்க."],
  noVoice: ["I can't read that out now. It is on the screen, and your lines are safe.",
            "இப்போ அதை என்னால படிக்க முடியல. அது ஸ்கிரீன்ல இருக்கு. உங்க லைன்கள் பத்திரமா இருக்கு."],
  heardNothing: ["I didn't hear anything. Please say it again.", "எதுவும் கேக்கல. திரும்ப சொல்லுங்க."],
};

// Commands to show in the help. tests/test_page.py checks that the app understands each one.
const HELP = [
  ["Read line 2", "லைன் 2 படிங்க"],
  ["Read all", "எல்லாம் படிங்க"],
  ["Repeat", "திரும்ப சொல்லுங்க"],
  ["Check", "செக் பண்ணுங்க"],
  ["Why?", "ஏன்?"],
  ["Edit line 2", "லைன் 2 மாத்துங்க"],
  ["Undo", "பழையபடி மாத்துங்க"],
  ["Teach me", "சொல்லிக் குடுங்க"],
  ["Give me a question", "ஒரு கணக்கு குடுங்க"],
];
