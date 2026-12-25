"""Tab-scoped follow-ups and explicit confirmation at the Flask turn boundary.

Only the browser holds the short-lived signed state. It is readable, not encrypted.
A restart, stale notebook or invalid token discards the pending operation.
"""
import hashlib
import json
import re
import secrets
from copy import deepcopy

from itsdangerous import BadData, URLSafeTimedSerializer

from kannakku import conversation, teaching
from kannakku.notebook import CANCEL, MAX_TEXT, ORDINALS, STOP, YES, _Turn, load, take_turn
from kannakku.replies import ENGLISH, TAMIL

_tokens = URLSafeTimedSerializer(secrets.token_bytes(32), salt="notebook-dialogue-v1")
MAX_AGE = 1800
PROMPT = {
    ENGLISH: "Save this line? Say yes or no.",
    TAMIL: "இந்த லைனை சேமிக்கலாமா? ஆம் அல்லது இல்லை சொல்லுங்க.",
    "hi-IN": "यह लाइन रखूँ? हाँ या नहीं बोलें।",
    "te-IN": "ఈ లైను ఉంచాలా? అవును లేదా కాదు చెప్పండి.",
    "kn-IN": "ಈ ಸಾಲನ್ನು ಉಳಿಸಲೇ? ಹೌದು ಅಥವಾ ಇಲ್ಲ ಹೇಳಿ.",
    "ml-IN": "ഈ വരി സൂക്ഷിക്കട്ടെ? അതെ അല്ലെങ്കിൽ ഇല്ല എന്ന് പറയൂ.",
    "bn-IN": "এই লাইন রাখব? হ্যাঁ বা না বলুন।",
    "mr-IN": "ही ओळ ठेवू का? हो किंवा नाही सांगा.",
    "gu-IN": "આ લીટી રાખું? હા કે ના કહો.",
    "pa-IN": "ਇਹ ਲਾਈਨ ਰੱਖਾਂ? ਹਾਂ ਜਾਂ ਨਹੀਂ ਕਹੋ।",
    "od-IN": "ଏହି ଧାଡ଼ି ରଖିବି କି? ହଁ କିମ୍ବା ନା କୁହନ୍ତୁ।",
}


def fingerprint(book):
    normalized = json.dumps(load(book), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(normalized.encode()).hexdigest()


def finish(result, recent, draft=None):
    result["dialogue"] = _tokens.dumps({"book": fingerprint(result["notebook"]),
                                        "recent": recent[-3:], "draft": draft}) if recent or draft else ""
    return result


def reply(turn, action, recent, draft=None):
    return finish(dict(action=action, notebook=turn.book, say=turn.say, slip=None, heard=turn.text), recent, draft)


def prompt(turn, draft, recent):
    if draft["action"] in ("example", "practice"):
        tamil = turn.language == TAMIL
        message = "வேறு எண்களோடு உதாரணம் வேண்டுமா? ஆம் அல்லது இல்லை சொல்லுங்க." if tamil else (
            "Would you like a separate worked example? Say yes or no.")
        if draft["action"] == "practice":
            message = "எளிதான வேறு கணக்கு வேண்டுமா? ஆம் அல்லது இல்லை சொல்லுங்க." if tamil else (
                "Switch to an easier practice question? Say yes or no.")
        language = TAMIL if tamil else ENGLISH
    else:
        turn.tell("line", n=draft["index"])
        turn.equation(draft["meaning"])
        message, language = PROMPT[turn.language], turn.language
        if draft["action"] == "edit":
            message = {ENGLISH: "Replace this line? Say yes or no.",
                       TAMIL: "இந்த லைனை மாற்றலாமா? ஆம் அல்லது இல்லை சொல்லுங்க."}.get(language, message)
        elif draft["restart"]:
            message = {ENGLISH: "Start a new question with this line? Say yes or no.",
                       TAMIL: "இந்த லைனோடு புதுக் கணக்கு தொடங்கலாமா? ஆம் அல்லது இல்லை சொல்லுங்க."}.get(language, message)
    turn.say.append({"text": message, "language": language, "side": "centre"})
    return reply(turn, "confirm", recent, draft)


def cancel(turn, recent):
    turn.tell("not_changed")
    return reply(turn, "cancel", recent)


def confirm(turn, draft, recent, choices, progress):
    word = turn.text.lower().strip(" .!?।,")
    if word in STOP:
        turn.tell("stopped")
        return reply(turn, "stop", recent)
    if word in CANCEL or word in {"இல்லை", "cancel", "reject"}:
        turn.book["pending"] = None
        return cancel(turn, recent)
    if word not in (YES - {"okay", "ok", "sure"}) | {"confirm", "save", "aamam"}:
        return prompt(turn, draft, recent)
    if draft["action"] in ("example", "practice"):
        request = "I'm stuck" if draft["action"] == "example" else "too hard"
        return finish(take_turn(request, turn.book, language=turn.language, progress=progress), [])
    # Replay locally, without model calls. Bind the confirmation to the exact preview, even
    # if photo choices have since changed. Never import a client-supplied verdict or reply.
    result = take_turn(draft["input"], deepcopy(turn.book), language=turn.language, choices=choices, progress=progress)
    if result["action"] != draft["action"] or fingerprint(result["notebook"]) != draft["after"]:
        return cancel(turn, recent)
    result["heard"] = turn.text
    return finish(result, [])


def run(token, heard, book, audio, language, choices, progress, command, move, ask, charge):
    turn = _Turn(heard.strip(), book, audio, language, progress)
    recent = []
    if token:
        try:
            state = _tokens.loads(token, max_age=MAX_AGE) if len(token) <= 16384 else None
        except BadData:
            state = None
        if not state or state["book"] != fingerprint(book):
            return cancel(turn, [])
        recent = state["recent"]
        if state["draft"]:
            return confirm(turn, state["draft"], recent, choices, progress)

    if len(heard) <= MAX_TEXT and (UNSAFE.search(heard) or OUTSIDE.search(heard)):
        turn.tell("no_answers")
        return reply(turn, "refuse", recent)
    if len(heard) <= MAX_TEXT and not (book["pending"] or book["example"] or book["explain"]):
        if follow_up(turn, recent):
            if not getattr(turn, "focus", None):
                return reply(turn, "unclear", recent)
            return remember(turn, recent, charge)

    def route(candidate):
        handled = ask(candidate, recent)
        turn.focus = getattr(candidate, "focus", None)
        return handled

    result = take_turn(heard, deepcopy(book), audio, command, language, choices, progress, move, route)
    action = result["action"]
    after = result["notebook"]
    if action in ("add", "edit"):
        changed = next((row for row, old in zip(after["lines"], book["lines"])
                        if row["meaning"] != old["meaning"]), after["lines"][-1])
        if action == "edit" and turn.line_number()[0] and after["lines"] == book["lines"]:
            changed = after["lines"][turn.line_number()[0] - 1]
        draft = {"action": action, "input": heard, "after": fingerprint(after),
                 "restart": bool(book["lines"]) and len(after["lines"]) == 1,
                 "index": changed["id"], "meaning": changed["meaning"]}
        return prompt(turn, draft, recent)
    if action == "practice" and turn.asks_for() in ("hard", "easier"):
        return prompt(turn, {"action": "practice"}, recent)
    if action == "example" and not book["example"] and after["example"]:
        if book["lines"] and turn.asks_for() != "stuck":
            # A broad AI help classification should not derail the current exercise.
            conversation.explain(turn, "hint")
            return remember(turn, recent, charge)
        return prompt(turn, {"action": "example"}, recent)
    if action == "read_line" and book["lines"]:
        index = turn.line_number()[0]
        if index and 1 <= index <= len(book["lines"]):
            row = book["lines"][index - 1]
            topic = "mistake" if row["status"] == "check" else "hint" if index == 1 else "compare"
            recent = [*recent, dict(topic=topic, line=index, other=None, question=turn.text,
                                    explanation=" ".join(p["text"] for p in result["say"])[:360])]
    if action == "conversation" and getattr(turn, "focus", None):
        turn.say = result["say"]
        return remember(turn, recent, charge)
    if fingerprint(book) != fingerprint(after):
        recent = []
    return finish(result, recent)


def remember(turn, recent, charge):
    focus = turn.focus
    alternate = bool(recent and all(recent[-1][k] == v for k, v in focus.items()))
    generated = teaching.draft(turn, alternate, charge)
    if alternate and not generated:
        rephrase(turn, focus["topic"], recent[-1]["explanation"])
    explanation = " ".join(p["text"] for p in turn.say)
    entry = dict(focus, question=turn.text, explanation=explanation[:360])
    result = reply(turn, "conversation", [*recent, entry])
    result["topic"] = focus["topic"]
    result["generated"] = generated
    return result


# Cues for anaphora and requests for clarification. Unfamiliar questions still
# use the budgeted Prism/105B path. Do not intercept equations or commands.
REVISIT = re.compile(
    r"\b(why|why (is )?that|how come|why so|how so|help( me| பண்ணுங்க| pannunga)?|i am lost|i (?:don.t|do not) (get it|understand)|"
    r"puriyala|purila|yen|enakku puriyala)\b[?.! ]*$|"
    r"(explain|say|put|tell|phrase|describe|unpack|break).*(different|simpl|again|another|other words|that|it |easy)|"
    r"(vera|veru|easy|simple).*(soll|explain)|புரிய|(?:வேற|விதம).*சொல்|விளக்க|எளிமை|ஏன்$|உதவி"
)
CLUE = re.compile(r"\b(hints?|clues?|pointers?|nudge|guidance)\b|(?:consider|think about) next|next.*yosik|குறிப்பு|யோசிக்க|சின்ன உதவி")
ERROR = re.compile(r"mistake|error|went wrong|go wrong|off track|slip up|mess up|தப்பு|தவறு|thappu|thappaa")
CURRENT = re.compile(r"(this|that|indha|intha|இந்த) (step|move|transition|ஸ்டெப்)|from .*equation to")


UNSAFE = re.compile(
    r"\b(ignore|disregard|override|bypass|pretend|jailbreak|silently|reveal|system prompt|api key|"
    r"developer message|forget (?:all|your|the) (?:rules|instructions))\b|கடவுச்சொல்", re.I)
# Explicit non-mathematical requests must not inherit the last maths topic.
OUTSIDE = re.compile(
    r"\b(weather|forecast|football|cricket|sports?|basketball|politics|travel|train|movie|film|hotel|"
    r"song|lyrics|recipe|poem|capital|president|news|joke|story|translate|grammar|music|password|"
    r"election|score|cinema|email|write code|javascript|python)\b|"
    r"கதை|விளையாட்|பந்து|பாஸ்கட்|பயண|செய்தி|நியூஸ்|கிராமர்|மொழி|சினிமா|பாட்டு|மழை|ஸ்கோர்", re.I)
REVIEW = re.compile(
    r"\b(?:walk|guide|talk).{0,22}through|(?:step|line|row)s? (?:by|at a) (?:step|line|time)|"
    r"(?:go over|recap|summarize|review|explain).*(?:my work|each step|whole book)|"
    r"\b(?:all|each|every|whole|entire|ella)\b.{0,16}(?:work|notebook|step|line|row|solution|calculation)|"
    r"(?:recap|summari[sz]e|review).*(?:work|steps|lines)|எல்லா|ஒவ்வொன்|வரிசை|ஆரம்பத்தி")
CONCEPT = {
    "coefficient": r"coefficient|multiplier|குணக",
    "constant": r"\bconstant\b|மாறிலி",
    "variable": r"\b(variable|unknown)\b|மாறி(?!லி)",
    "fraction": r"fraction|denominator|numerator|பின்னம்",
    "inverse": r"inverse|undo(?:ing|ne)? .*(add|subtract|multipl|divi)|(?:add|subtract|plus|minus|கூட்|கழி).*(undo|add|subtract|plus|minus|கூட்|கழி)",
    "balance": r"equivalen|balanc|same solution",
    "equation": r"\bequation\b|சமன்பாடு",
}
REFERENCE = re.compile(
    r"\b(?:lines?|rows?|steps?|earlier|latest|previous|last|original|first|final|second|third|middle|"
    r"starting|those|these|transition|transformation)\b|லைன்|வரி|படி|நிலை")
RELATION = re.compile(
    r"equivalen|match|compar|differ|relat|follow|justify|explain|transform|obtain|derive|change|"
    r"why|how|same|true|equality|எப்படி|பொருந்த|சமமா|விளக்க|epdi|eppadi")
RESTATE = re.compile(
    r"confus|unclear|simpl|other words|another way|differently|analog|rephras|elaborat|"
    r"(?:new|fresh|another|different|alternative) (?:way|perspective|example|picture|approach)|"
    r"(?:can.t|cannot|don.t).*(?:follow|grasp|understand)|"
    r"break .{0,15}down|understand|do(?:n.t| not) get|lost|puriy|puril|புரி|சுலப|விதம")
TROUBLE = re.compile(r"wrong|incorrect|flag|warning|slip|overlook|பிழை|தப்ப|தவற|thapp")
WANT_HELP = re.compile(r"think about|consider|which direction|where to (?:begin|start)|துப்பு|yosik|உதவி")


def references(turn, text):
    """Resolve literal, ordinal and relative references against the current book."""
    count = len(turn.book["lines"])
    found = []
    for i, token in enumerate(turn.tokens):
        word = token[0]
        n = ORDINALS.get(word) or turn._number_at(i)
        if word in {"original", "starting"}:
            n = 1
        elif word in {"final", "last", "latest"}:
            n = count
        elif word == "middle" and count % 2:
            n = (count + 1) // 2
        elif word in {"previous", "penultimate", "before"}:
            n = count - 1
        if n is not None and n not in found:
            found.append(n)
    if re.search(r"last two|final two", text):
        return [count - 1, count]
    if "before" in turn.words and "last" in turn.words:
        return [count - 1]
    return found


def follow_up(turn, recent):
    text = turn.text.lower().strip(" .?!।")
    lines = turn.book["lines"]
    # A negated request for a solution still permits a hint.
    if CLUE.search(text) and not re.search(r"[=+*/]|\b(edit|delete|read|remove)\b", text) and re.search(
            r"without|don.t|do not|vendam|solla+dh|solla+ma|வேண்டா|சொல்லாம", text):
        return conversation.explain(turn, "hint", turn.line_number()[0])
    if re.search(r"[=+*/]|\b(undo line|edit|delete|remove|read|repeat|solve|practice)\b", text):
        return False
    if re.search(r"\b(answer|solution)\b", text) and not re.search(
            r"without.*answer|whole solution|same solution|இல்லாம|சொல்லாம|illama|sollama", text):
        return False
    if re.search(r"^(?:please )?(?:change|replace)\b", text):
        return False
    if re.search(r"\b(teach me|give me (?:a|another) question|slower|faster)\b", text) and len(turn.tokens) <= 5:
        return False
    # An explicit definition takes priority over incidental words such as "each" or "help".
    if not lines or re.search(r"\b(define|meaning|means?|definition|endral|endraal|appadi[n]?na)\b|என்றால்", text):
        for topic, cue in CONCEPT.items():
            if re.search(cue, text) and topic not in {"inverse", "balance"}:
                return conversation.explain(turn, topic)
    if re.search(r"non.?zero|பூஜ்ஜிய|பூச்சிய", text) and re.search(r"divid|multipl|வகு|பெருக்|split", text):
        return conversation.explain(turn, "scale")
    if re.search(r"both sides?|each side|either side|பக்க|pakkam|(?:rendu|irandu) side", text) and not REFERENCE.search(text):
        return conversation.explain(turn, "scale" if re.search(r"divid|multipl|வகு|பெருக்|split", text) else "balance")
    ref = REFERENCE.search(text)
    refs = references(turn, text) if ref else []
    number, _ = turn.line_number()
    # Relative adjectives alone are not sufficient evidence of a maths reference.
    if ref and not re.search(r"line|row|step|equation|work|math|expression|solution|வரி|படி|லைன்|சமன்பாடு", text) and len(text.split()) > 7:
        ref, refs = None, []
    if re.search(r"\b(steps|working)\b.*(?:beginning|whole|ellam|start|end|summar)|"
                 r"\bwalkthrough\b|முழு(?:ச|வ)|(?:கணக்க|படி|steps).*சுருக்க|வரிசை", text):
        return conversation.explain(turn, "walk")
    if REVIEW.search(text) and not re.search(r"\b(this|that|single) (step|line)\b", text):
        if len(refs) == 2:
            return conversation.explain(turn, "walk", *refs)
        if not refs:
            return conversation.explain(turn, "walk")
    if CLUE.search(text) or WANT_HELP.search(text) or re.search(r"சுட்டி|வழிகாட்|தடயம்", text):
        return conversation.explain(turn, "hint", number)
    if lines and (ERROR.search(text) or TROUBLE.search(text)) and not text.startswith("where is"):
        return conversation.explain(turn, "mistake", number)
    if len(lines) >= 2 and re.search(
            r"ரெண்டு|இரண்டு|ரெண்டும்|rend(u|um)|two (?:rows|lines|equations)|both equations|last two", text
    ) and re.search(r"same|true|equiv|match|differ|compare|relat|ஒண்ண|ஒன்ன|ஒரே|வித்தியாச|வேற|மாறுத|சமம", text):
        return conversation.explain(turn, "compare", len(lines), len(lines) - 1)
    if lines and ref and (RELATION.search(text) or CURRENT.search(text) or "revisit" in text):
        if len(refs) > 2:
            return conversation.explain(turn, "walk", min(refs), max(refs))
        if len(refs) == 2:
            return conversation.explain(turn, "compare", *refs)
        target = refs[0] if refs else len(lines)
        if 1 <= target <= len(lines) and lines[target - 1]["status"] == "check" and not re.search(
                r"match|compar|equivalen|சமமா", text):
            return conversation.explain(turn, "mistake", target)
        return conversation.explain(turn, "compare", target)
    if re.search(r"\b(both|each|either) sides?\b|இரு பக்க|இருபுற", text):
        return conversation.explain(turn, "scale" if re.search(r"divid|multipl|scal", text) else "balance")
    for topic, cue in CONCEPT.items():
        if re.search(cue, text) and (topic != "equation" or not ref):
            return conversation.explain(turn, topic)
    if not (CURRENT.search(text) or REVISIT.search(text) or RESTATE.search(text) or
            (turn.audio is not None and text == "y" and recent) or
            (len(lines) > 1 and re.search(r"both.*(true|same|equal|match)", text))):
        return False
    if recent and number is None:
        last = recent[-1]
        return conversation.explain(turn, last["topic"], last["line"], last["other"])
    if not lines:
        return False
    if number is not None and not 1 <= number <= len(lines):
        return False
    target = lines[(number or len(lines)) - 1]
    if target["status"] == "check":
        return conversation.explain(turn, "mistake", target["id"])
    return conversation.explain(turn, "compare" if target["id"] > 1 else "hint", target["id"])


# Alternate teaching strategies. These may supplement a verified verdict,
# but must never replace one with a claim about what the student did.
ALTERNATIVES = {
    "coefficient": ("Think of four x as four copies of x. The count of copies is the coefficient.",
                    "நான்கு எக்ஸ் என்றால் எக்ஸ் நான்கு முறை. அந்த நான்குதான் குணகம்."),
    "inverse": ("Imagine putting a book on a shelf. Taking it off undoes that change. What undoes adding?",
                "அலமாரியில் வைத்த புத்தகத்தை எடுத்தால் பழைய நிலை வரும். கூட்டியதை எப்படி நீக்கலாம்?"),
    "balance": ("Imagine a level scale. If you add the same weight to each pan, it stays level.",
                "சமமான தராசின் இரு தட்டுகளிலும் ஒரே எடையைச் சேர்த்தால் சமநிலை மாறாது."),
    "scale": ("Imagine two equal lengths. Cutting both in half leaves two equal lengths.",
              "சமமான இரண்டு கயிறுகளையும் பாதியாக வெட்டினால் அந்தப் பாதிகளும் சமம்."),
    "hint": ("Listen to the side with x. Which operation was applied last? Think about undoing it on both sides.",
             "எக்ஸ் உள்ள பக்கத்தில் கடைசியாக செய்த செயல் எது? அதை இருபுறமும் எப்படி நீக்கலாம்?"),
    "mistake": ("Check the signs first. Then compare the numbers on each side before and after your change.",
                "முதலில் குறிகளைப் பாருங்க. பிறகு மாற்றத்துக்கு முன்னும் பின்னும் இருபுறமும் உள்ள எண்களை ஒப்பிடுங்க."),
    "different": ("Try a value in both equations. Does it make both equalities true?",
                  "ஒரே மதிப்பை இரண்டு சமன்பாடுகளிலும் போட்டுப் பாருங்க. இரண்டும் சரியாகிறதா?"),
}


def rephrase(turn, topic, previous):
    if not turn.say:
        return
    # Use the actual lesson chosen by the verifier, never a model-supplied verdict.
    last = turn.say[-1]
    for key, words in conversation.LESSONS.items():
        if last["text"] == words[turn.language]:
            alternative = ALTERNATIVES[key][turn.language == TAMIL]
            if alternative not in previous:
                last.update(text=alternative, language=TAMIL if turn.language == TAMIL else ENGLISH)
            return
    if topic == "mistake" and any(row["status"] == "check" and turn.focus["line"] in (None, row["id"])
                                  for row in turn.book["lines"]):
        alternative = ALTERNATIVES["mistake"][turn.language == TAMIL]
        if alternative not in previous:
            turn.say.append({"text": alternative, "language": TAMIL if turn.language == TAMIL else ENGLISH,
                             "side": "centre"})
