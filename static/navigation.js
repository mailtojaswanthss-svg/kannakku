// A page-local voice cursor. No permission request until a gesture. Never persist listening.
window.pilot = (() => {
  const names = {
    "en-IN": ["Voice navigation", "Start", "Welcome to Kannakku. Say Start to begin.", "After the tone, say the name of your language, such as English or Tamil. Say options to hear the list."],
    "ta-IN": ["குரல் வழிசெலுத்தல்", "தொடங்கு", "கணக்குக்கு வரவேற்கிறோம். தொடங்கு என்று சொல்லுங்கள்.", "தமிழ் அல்லது ஆங்கிலம் போல உங்கள் மொழியைச் சொல்லுங்கள். பட்டியலுக்கு விருப்பங்கள் என்று சொல்லுங்கள்."],
    "hi-IN": ["आवाज़ से चलाएँ", "शुरू करें", "कणक्कु में आपका स्वागत है। शुरू करें बोलें।", "अपनी भाषा का नाम बोलें।"],
    "te-IN": ["స్వర నియంత్రణ", "ప్రారంభించండి", "కణక్కుకు స్వాగతం. ప్రారంభించండి అని చెప్పండి.", "మీ భాష పేరు చెప్పండి."],
    "kn-IN": ["ಧ್ವನಿ ನಿಯಂತ್ರಣ", "ಪ್ರಾರಂಭಿಸಿ", "ಕಣಕ್ಕುಗೆ ಸ್ವಾಗತ. ಪ್ರಾರಂಭಿಸಿ ಎಂದು ಹೇಳಿ.", "ನಿಮ್ಮ ಭಾಷೆಯ ಹೆಸರು ಹೇಳಿ."],
    "ml-IN": ["ശബ്ദ നിയന്ത്രണം", "തുടങ്ങുക", "കണക്കിലേക്ക് സ്വാഗതം. തുടങ്ങുക എന്ന് പറയുക.", "നിങ്ങളുടെ ഭാഷ പറയുക."],
    "bn-IN": ["কণ্ঠে নিয়ন্ত্রণ", "শুরু করুন", "কানাক্কুতে স্বাগত। শুরু করুন বলুন।", "আপনার ভাষার নাম বলুন।"],
    "mr-IN": ["आवाजाने चालवा", "सुरू करा", "कणक्कुमध्ये स्वागत आहे. सुरू करा म्हणा.", "तुमची भाषा सांगा."],
    "gu-IN": ["અવાજથી ચલાવો", "શરૂ કરો", "કણક્કુમાં સ્વાગત છે. શરૂ કરો કહો.", "તમારી ભાષા કહો."],
    "pa-IN": ["ਆਵਾਜ਼ ਨਾਲ ਚਲਾਓ", "ਸ਼ੁਰੂ ਕਰੋ", "ਕਣੱਕੁ ਵਿੱਚ ਜੀ ਆਇਆਂ ਨੂੰ। ਸ਼ੁਰੂ ਕਰੋ ਕਹੋ।", "ਆਪਣੀ ਭਾਸ਼ਾ ਦੱਸੋ।"],
    "od-IN": ["ସ୍ୱର ନିୟନ୍ତ୍ରଣ", "ଆରମ୍ଭ କରନ୍ତୁ", "କଣକ୍କୁକୁ ସ୍ୱାଗତ। ଆରମ୍ଭ କରନ୍ତୁ କୁହନ୍ତୁ।", "ଆପଣଙ୍କ ଭାଷା କୁହନ୍ତୁ।"],
  };
  const menu = $("voice-nav");
  const begin = $("begin");
  const settings = $("voice").closest("details");
  const teacher = $("make-link").closest("details");
  const languages = () => Array.from($("language").options);
  const part = (text, lang = language) => ({ text, language: lang, side: "centre" });
  const guide = (en, ta) => language === TAMIL ? part(ta) : part(en, ENGLISH);
  let session, focus, last = [], isMaths = false, screen = "home", history = [];
  const instructions = () => guide(
    "Say Start, then your language. After each tone, say next option, previous option, select this, read options, more options, where am I, go back, home, repeat, slower, faster or stop. To interrupt, use Talk. Escape stops listening.",
    "தொடங்கு என்று சொல்லி உங்கள் மொழியைச் சொல்லுங்கள். ஒலிக்குப் பின் அடுத்த விருப்பம், முந்தைய விருப்பம், இதை தேர்வு செய், விருப்பங்கள், மேலும், நான் எங்க இருக்கேன், பின்னால் போ, முகப்பு, மீண்டும் சொல், மெதுவாக, வேகமாக அல்லது நிறுத்து என்று சொல்லலாம்.");
  let pageStart = 0, field;
  const title = () => ({
    typing: words("type"),
    home: "Kannakku", language: words("language"), settings: words("settings"),
    teacher: words("forTeachers"), notebook: words("lines"), practice: words("practise"),
    progress: words("myProgress"), scan: words("guide"), dark: words("darkName"),
  })[screen];

  // The native picker and voice mode have different ways to select a language.
  const picker = {
    "en-IN": ["Choose your notebook language. With a screen reader, double-tap to open the list, swipe to a language, then double-tap to select it.", "English selected."],
    "ta-IN": ["உங்கள் மொழியைத் தேர்ந்தெடுக்கவும். பட்டியலைத் திறக்க இருமுறை தட்டவும். விரலை நகர்த்தி மொழியைக் கண்டதும் இருமுறை தட்டவும்.", "தமிழ் தேர்ந்தெடுக்கப்பட்டது."],
    "hi-IN": ["सूची खोलने के लिए दो बार टैप करें। भाषा पर स्वाइप करें और चुनने के लिए दो बार टैप करें।", "हिन्दी चुनी गई।"],
    "te-IN": ["జాబితా తెరవడానికి రెండుసార్లు తట్టండి. భాషకు స్వైప్ చేసి రెండుసార్లు తట్టండి.", "తెలుగు ఎంచుకున్నారు."],
    "ml-IN": ["പട്ടിക തുറക്കാൻ രണ്ടുതവണ ടാപ്പ് ചെയ്യുക. ഭാഷയിലേക്ക് സ്വൈപ്പ് ചെയ്ത് രണ്ടുതവണ ടാപ്പ് ചെയ്യുക.", "മലയാളം തിരഞ്ഞെടുത്തു."],
    "kn-IN": ["ಪಟ್ಟಿ ತೆರೆಯಲು ಎರಡು ಬಾರಿ ಟ್ಯಾಪ್ ಮಾಡಿ. ಭಾಷೆಗೆ ಸ್ವೈಪ್ ಮಾಡಿ ಎರಡು ಬಾರಿ ಟ್ಯಾಪ್ ಮಾಡಿ.", "ಕನ್ನಡ ಆಯ್ಕೆಯಾಗಿದೆ."],
    "bn-IN": ["তালিকা খুলতে দুবার ট্যাপ করুন। ভাষায় সোয়াইপ করে দুবার ট্যাপ করুন।", "বাংলা নির্বাচন করা হয়েছে।"],
    "mr-IN": ["यादी उघडण्यासाठी दोनदा टॅप करा. भाषेवर स्वाइप करून दोनदा टॅप करा.", "मराठी निवडली आहे."],
    "gu-IN": ["યાદી ખોલવા બે વાર ટૅપ કરો. ભાષા પર સ્વાઇપ કરીને બે વાર ટૅપ કરો.", "ગુજરાતી પસંદ કરી છે."],
    "pa-IN": ["ਸੂਚੀ ਖੋਲ੍ਹਣ ਲਈ ਦੋ ਵਾਰ ਟੈਪ ਕਰੋ। ਭਾਸ਼ਾ ਉੱਤੇ ਸਵਾਈਪ ਕਰਕੇ ਦੋ ਵਾਰ ਟੈਪ ਕਰੋ।", "ਪੰਜਾਬੀ ਚੁਣੀ ਗਈ ਹੈ।"],
    "od-IN": ["ତାଲିକା ଖୋଲିବାକୁ ଦୁଇଥର ଟ୍ୟାପ୍ କରନ୍ତୁ। ଭାଷାକୁ ସ୍ୱାଇପ୍ କରି ଦୁଇଥର ଟ୍ୟାପ୍ କରନ୍ତୁ।", "ଓଡ଼ିଆ ଚୟନ ହୋଇଛି।"],
  };

  function translate() {
    $("language-help").textContent = picker[language][0];
    for (const [index, button] of [menu, begin].entries()) {
      const name = names[language][index];
      if (button.textContent !== name) button.textContent = name;
      if (button.getAttribute("aria-label") !== name) button.setAttribute("aria-label", name);
    }
    $("start-help").textContent = names[language][3];
    const help = guide("Allow the microphone. Speak after each tone. Alt V toggles voice navigation. Escape stops it. Audio goes to Sarvam.",
      "மைக்ரோஃபோனுக்கு அனுமதி கொடுங்கள். ஒலிக்குப் பின் பேசுங்கள். நிறுத்த எஸ்கேப் அழுத்துங்கள். குரல் சர்வமுக்கு அனுப்பப்படும்.");
    $("nav-help").lang = help.language;
    $("nav-help").textContent = help.text;
    $("nav-instructions").lang = instructions().language;
    $("nav-instructions").textContent = instructions().text;
    menu.hidden = voice !== "kannakku";
    begin.hidden = menu.hidden;
  }

  function point(node) {
    focus?.removeAttribute("data-voice-focus");
    focus = node;
    if (!node) return;
    const target = node.tagName === "OPTION" ? $("language") : node;
    openFolds(target);
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: "center", behavior: "instant" });
    node.setAttribute("data-voice-focus", "");
  }

  function end() {
    if (!session) return;
    session = undefined;
    // Teacher link creation also owns a thinking state outside the turn endpoint.
    if (state === "thinking") setState("ready");
    $("link-status").removeAttribute("aria-live");
    pilot.demo = false;
    menu.setAttribute("aria-pressed", "false");
    point(null);
    last = [];
  }

  function controls() {
    if ($("dark").open) return [$("dark-talk"), $("lights-on")];
    if (screen === "language") return languages();
    if (screen === "typing") return [field, field.form.querySelector("button")];
    const root = screen === "settings" ? settings : screen === "teacher" ? teacher : $("native");
    const nodes = Array.from(root.querySelectorAll("button, input, textarea, select, summary, audio, a[href]"))
      .filter(node => node !== menu && !node.matches(":disabled,.skip,[data-tongue]") && // "language" has its own list
        node.getClientRects().length &&
        getComputedStyle(node).visibility !== "hidden" && // the closed settings panel keeps its place
        !node.closest("[hidden]") && (!node.closest("details:not([open])") || node.matches("summary")));
    // Put unresolved choices first so they can be reviewed before moving elsewhere.
    return nodes.filter(node => node.closest("#options")).concat(nodes.filter(node => !node.closest("#options")));
  }

  function label(node) {
    const text = node.getAttribute("aria-label") || node.closest("figure")?.textContent || node.labels?.[0]?.textContent ||
      node.querySelector(".hidden")?.textContent || node.textContent;
    return text.trim().replace(/\s+/g, " ");
  }

  // Only fixed words, each on its own, because the live server speaks nothing else (page_words in production.py).
  // So an equation on a button is not read here. "Select this" reads it.
  function describe(node) {
    const line = node.closest("#lines li");
    if (line) return [part(words("line")), part(line.dataset.id + ".")];
    if (node.closest("#options")) {
      const [name, number] = node.firstChild.textContent.split(/ (?=\d+:$)/);
      return number ? [part(name), part(parseInt(number, 10) + ".")] : [part(name)];
    }
    const name = node.dataset.name ? words(node.dataset.name) : label(node);
    if (node.tagName === "OPTION") return [part(name, node.value)];
    if (node.tagName === "AUDIO") return [part(name, ENGLISH)];
    const pressed = node.getAttribute("aria-pressed");
    const checked = node.matches("input[type=radio],input[type=checkbox]") ? node.checked :
      pressed === null ? null : pressed === "true";
    if (checked === null) return [part(name)];
    return [part(name), checked ? guide("On", "இயக்கத்தில்") : guide("Off", "முடக்கத்தில்")];
  }

  function speak(...parts) {
    misses = 0;
    last = parts;
    isMaths = false;
    return tell(parts);
  }

  function place(next, push = true) {
    if (push && screen !== "typing" && screen !== next) history = [...history, screen].slice(-12);
    screen = next;
    pageStart = 0;
    showPlace({ home: "home", teacher: "teachers" }[next] ?? "notebook");
    if (next !== "dark" && $("dark").open) $("dark").close();
    window.showSettings?.(next === "settings");
    settings.open = next === "settings";
    teacher.open = next === "teacher";
    point(({ home: begin, language: $("language").selectedOptions[0], settings: settings.querySelector("summary"),
      teacher: teacher.querySelector("summary"), notebook: $("talk"), dark: $("dark-talk"),
      practice: document.querySelector('[data-words="practise"]'), progress: document.querySelector('[data-words="myProgress"]'),
      scan: $("guide") })[next]);
    if (next === "home") scrollTo({ top: 0, behavior: "instant" });
  }

  function announce(selected = false) {
    if (screen === "home") return speak(part(names[language][2]));
    if (screen === "language") return speak(part(names[language][3]));
    if (screen === "notebook") return speak(...(selected === true ? [part(picker[language][1])] : []), part(title()), part(words("handsFreeOn")),
      guide("Say an equation, practice, scan, progress, settings or home. Say next option, select this or read options.",
        "கணக்கு, பயிற்சி, கேமரா, முன்னேற்றம், அமைப்புகள் அல்லது முகப்பு என்று சொல்லுங்கள். அடுத்த விருப்பம் அல்லது இதை தேர்வு செய் என்று சொல்லலாம்."));
    return speak(part(title()), guide("Say next option, select this, read options or go back.",
      "அடுத்த விருப்பம், இதை தேர்வு செய், விருப்பங்கள் அல்லது பின்னால் போ என்று சொல்லுங்கள்."));
  }

  function halt() {
    const pending = session && (state === "thinking" || state === "starting");
    cancelRecording();
    stopVoice();
    stopGuide();
    if (pending) setState("ready");
  }

  function activate(start) {
    if (voice !== "kannakku" || (isBusy() && !session)) return;
    halt();
    session = {};
    menu.setAttribute("aria-pressed", "true");
    history = [];
    screen = "home";
    place(start ? "language" : "home");
    startHandsFree();
    openMicrophone(announce);
  }

  menu.addEventListener("click", () => {
    if (!session) return activate(false);
    halt();
    tellWords("stopped");
  });
  begin.addEventListener("click", async () => {
    if (!session) return activate(true);
    if (state === "listening" || state === "starting" || state === "thinking") return activate(true);
    stopVoice();
    place("language");
    if (await announce()) listenAgain();
  });
  document.addEventListener("keydown", event => {
    if (event.repeat || event.isComposing) return;
    if (event.altKey && event.key.toLowerCase() === "v" && !menu.hidden) {
      event.preventDefault();
      menu.click();
    }
    if (event.key === "Escape" && session) halt();
  }, true);

  function attach(form) {
    const items = controls();
    form.append("screen", screen);
    // Only public interface names. Never send form values or dynamic equations as labels.
    form.append("controls", JSON.stringify(items.map(node =>
      node.closest("#lines,#options") || node.matches("option") ? "" : label(node))));
    return items;
  }

  function mathReply(answer) {
    const next = $("dark").open ? "dark" : answer.action === "practice" ? "practice" :
      answer.action === "progress" ? "progress" : "notebook";
    const change = next !== screen;
    if (change) place(next);
    isMaths = true;
    return change ? [part(title()), ...answer.say] : answer.say;
  }

  function choose(code) {
    language = $("language").value = code;
    save();
    showPage();
    place("notebook");
    return announce(true);
  }

  function press(node) {
    if (!node || !controls().includes(node)) return retry();
    if (node.tagName === "BUTTON" && node.form && !node.form.querySelector("input, textarea").value.trim()) return retry();
    misses = 0;
    if (node.tagName === "OPTION") return choose(node.value);
    if (node === $("language")) return go("language");
    if (node.matches("summary") && ![settings, teacher].includes(node.parentNode)) { // a folded part of the page
      const folded = node.parentNode, text = folded.querySelector(":scope > p");
      folded.open = !folded.open;
      return speak(...describe(node), ...(folded.open && text ? [part(text.textContent, ENGLISH)] : []));
    }
    if (node.matches("summary")) return go(node.parentNode.open ? "back" : node.parentNode === settings ? "settings" : "teacher");
    if (node.matches("#open-settings-drawer,[data-open-settings]")) return go("settings");
    if (node === $("close-settings-drawer")) return go("back");
    if (node.matches("#talk,#dark-talk")) return $("dark").open ? speak(part(title())) : go("notebook");
    if (node === $("lights-on")) return go("back");
    if (node === $("hands-free")) {
      endHandsFree();
      node.click();
      return false;
    }
    if (node.matches("textarea,#typed,#wanted")) {
      if (screen !== "typing") history.push(screen);
      field = node;
      screen = "typing";
      point(node);
      return speak(guide("Dictate a line. Say clear field, select this, or go back.",
        "ஒரு வரி சொல்லுங்கள். உரையை அழி, அனுப்பு அல்லது பின்னால் போ என்று சொல்லுங்கள்."));
    }
    if (node.form?.id === "typing" && node.tagName === "BUTTON") {
      place("notebook");
      node.click();
      return false;
    }
    if (node.matches("#make-link button, #ask-questions button")) {
      place("teacher");
      node.click();
      return false;
    }
    if (node.matches("a,select,#share,#send-link,#take-photo,#make-note,#reset-settings")) {
      // Leave OS pickers, other lists, external links, sharing and paid voice notes to a trusted gesture.
      point(node);
      endHandsFree();
      return tell([part(label(node)), guide("Listening paused. Activate this control with Enter or double tap. Use voice navigation to resume.",
        "கேட்பது நிறுத்தப்பட்டது. என்டர் அழுத்துங்கள் அல்லது இருமுறை தட்டுங்கள். மீண்டும் குரல் வழிசெலுத்தலை இயக்குங்கள்.")]);
    }
    if (node.matches("audio")) {
      endHandsFree();
      node.play().catch(error => error.name !== "AbortError" && tellWords("service"));
      return false;
    }
    if (node.matches("input")) {
      if (node.value === "reader") {
        node.click();
        $("announcer").textContent = words("noHandsFree");
        return false;
      }
      if (node.name === "slow") return act(slow ? "fast" : "slow");
      node.click();
      return speak(...describe(node));
    }
    if (node.dataset.ear) return speak({ ...part(label(node), ENGLISH), side: node.dataset.ear });
    if (node.matches(".look-choice,[data-text-size]")) {
      node.click();
      return speak(...describe(node));
    }
    if (node === $("lights-off")) {
      place("dark");
      node.click();
      return false;
    }
    if (node === $("hear-tamil")) endHandsFree(); // or the microphone would hear the demo
    if (node === $("guide")) place("scan");
    if (node === $("example")) place("notebook"); // it ends with a question for them
    if (node.dataset.say) {
      if (screen === "home") place("notebook");
      sendText(node.dataset.say, true);
      return false;
    }
    node.click();
    return false; // existing controls own their playback and restart
  }

  function go(next) {
    if (next === "back") place(history.pop() || "home", false);
    else place(next);
    if (screen === "dark" && !$("dark").open) place("notebook", false);
    return announce();
  }

  function retry() {
    if (++misses >= MISSES) {
      endHandsFree();
      return tellWords("stopped");
    }
    return tell([guide("Please try again. Say Start, read options, go back or stop.",
      "திரும்ப சொல்லுங்கள். தொடங்கு, விருப்பங்கள், பின்னால் போ அல்லது நிறுத்து என்று சொல்லலாம்.")]);
  }

  function act(intent, items = controls()) {
    if (!session) return false;
    // A recognized intent can still name a hidden or nonexistent control.
    // Only successful speech and available controls clear consecutive failures.
    if (intent === "unknown") return retry();
    if (LANGUAGES.includes(intent)) return choose(intent);
    if (intent === "help") return speak(instructions());
    if (intent === "type") {
      place("notebook");
      return press($("typed"));
    }
    if (intent === "teach" || (intent === "example" && (screen !== "home" || $("example").hidden))) {
      sendText("teach me", true);
      return false;
    }
    if (intent === "example") return press($("example"));
    if (intent === "demo") {
      place("settings");
      return press($("lights-off"));
    }
    if (intent === "dub") {
      place("notebook"); // settings and the teacher's part show only their own controls
      openFolds($("demo-tamil"));
      return press($("demo-tamil"));
    }
    if (intent === "line") return press($("play-line"));
    if (intent === "reader") {
      place("settings");
      return press(document.querySelector("[value=reader]"));
    }
    if (screen === "typing" && (intent === "clear" || intent.startsWith("dictate:"))) {
      const line = intent.slice("dictate:".length);
      field.value = intent === "clear" ? "" : (field.id === "questions" && field.value ?
        field.value + "\n" + line : line).slice(0, field.maxLength);
      point(field);
      const button = describe(field.form.querySelector("button"));
      const said = speak(part(field.value ? line : label(field)), ...button);
      last = button; // the live server speaks a dictated line once
      return said;
    }
    const [action, index] = intent.split(":");
    if (action === "control") return press(items[Number(index)]);
    if (action === "option") return press(items[Number(index) - 1]);
    if (intent === "start") {
      if ($("dark").open) $("dark").close();
      begin.click();
      return false;
    }
    if (intent === "stop") {
      endHandsFree();
      return tellWords("stopped");
    }
    if (intent === "cancel" && ["notebook", "practice", "dark"].includes(screen) && (notebook.pending || notebook.example || notebook.explain)) {
      sendText("no", true);
      return false;
    }
    if (intent === "cancel" || intent === "light") return go("back");
    if (["home", "back", "language", "settings", "teacher", "notebook"].includes(intent)) return go(intent);
    if (intent === "where") return speak(part(title()), ...(items.includes(focus) ? describe(focus) : []));
    if (intent === "repeat" && isMaths) {
      sendText("repeat", true); // a reply with maths in it has to come from the notebook again
      return false;
    }
    if (intent === "repeat") return last.length ? speak(...last) : announce();
    if (intent === "options" || intent === "more") {
      // Keep each utterance small, and allow moving through long notebooks one line at a time.
      if (intent === "options" || pageStart + 6 >= items.length) pageStart = 0;
      else pageStart += 6;
      const start = pageStart;
      const page = items.slice(start, start + 6);
      point(page[0]);
      return speak(part(title()), ...page.flatMap((node, i) => [part((start + i + 1) + "."), ...describe(node)]), guide("Say select this, option and its number, or more options.",
        "அடுத்த விருப்பம் அல்லது இதை தேர்வு செய் என்று சொல்லுங்கள்."));
    }
    if (intent === "next" || intent === "previous") {
      const i = items.indexOf(focus);
      const offset = intent === "next" ? 1 : -1;
      point(items[((i < 0 ? (offset === 1 ? -1 : 0) : i) + offset + items.length) % items.length]);
      return speak(...describe(focus));
    }
    if (intent === "select") return press(focus);
    if (intent === "slow" || intent === "fast") {
      slow = intent === "slow";
      document.querySelector("[name=slow]").checked = slow;
      save();
      return speak(...describe(document.querySelector("[name=slow]")));
    }
    if (intent === "contrast") {
      $("contrast").click();
      return speak(...describe($("contrast")));
    }
    if (intent === "scan") {
      $("guide").hidden = false;
      place("scan");
      $("guide").click();
      return false;
    }
    if (intent === "practice" || intent === "progress") {
      place(intent);
      document.querySelector(intent === "practice" ? '[data-words="practise"]' : '[data-words="myProgress"]').click();
      return false;
    }
    return retry();
  }

  translate();
  return { get active() { return !!session; }, get session() { return session; },
    get screen() { return screen; }, attach, act, mathReply, translate, selection: () => picker[language][1], end, demo: false };
})();
