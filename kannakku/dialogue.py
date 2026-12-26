"""Questions about the maths in the student's own words, and another explanation when the first one did not help.

Every sentence is fixed, and our own checker decides what is true. Nothing here changes a line. What was explained last
is only a topic and a line number. The browser keeps it until the next line, and load_topic() trusts none of it.
"""
import re

from kannakku import conversation, notebook
from kannakku.notebook import ORDINALS, WHAT_IS_X
from kannakku.replies import ENGLISH, TAMIL
from kannakku.sarvam import TOPICS

EXPLAINED = set(TOPICS) - {"follow", "unknown"}

# Cues for "why?" and "say that again". Questions without a cue go to Prism and 105B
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
# Other talk must not get a maths reply
OUTSIDE = re.compile(
    r"\b(weather|forecast|football|cricket|sports?|basketball|politics|travel|train|movie|film|hotel|"
    r"song|lyrics|recipe|poem|capital|president|news|joke|story|translate|grammar|music|password|"
    r"election|score|cinema|email|write code|javascript|python)\b|"
    r"கதை|விளையாட்|பந்து|பாஸ்கட்|பயண|செய்தி|நியூஸ்|கிராமர்|மொழி|சினிமா|பாட்டு|மழை|ஸ்கோர்", re.I)
# Understanding it, thinking aloud, removing lines, and asking to hear a line again or for the next step
NOT_A_QUESTION = re.compile(
    r"^(i|now i|yes i|ok i) (can |do )?(understand|get it|got it)|புரியுது|puriyudhu|puriyuthu|அழி|நீக்கு|next step|what are my|lost track|^(அது|adhu|that s|that.s|it s|it.s) (தப்பு|thappu|wrong)$|"
    r"\b(say|tell me)( it| that)? again|once more|thirumba|திரும்ப|மறுபடி|படிச்சு|படிங்க|let me think|yosikk?[ai]?r|யோசிக்க?ி?ற")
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
WHAT_IT_MEANS = re.compile(r"\b(what (is|are) an?|what.s an?|what does|define|meaning|means?)\b|என்ன|என்றால்|ன்னா")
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


def meaning_of_word(turn) -> bool:
    """Answer "what is a variable?". False if it is anything else."""
    text = turn.text.lower()
    if UNSAFE.search(text) or OUTSIDE.search(text) or NOT_A_QUESTION.search(text) or not WHAT_IT_MEANS.search(text):
        return False
    return any(re.search(CONCEPT[topic], text) and conversation.explain(turn, topic) for topic in conversation.CONCEPTS)


def follow_up(turn) -> bool:
    """Answer a question about the maths without asking an AI. False if no cue fits."""
    text = turn.text.lower().strip(" .?!।")
    lines = turn.book["lines"]
    if UNSAFE.search(text) or OUTSIDE.search(text) or NOT_A_QUESTION.search(text):
        return False
    # A negated request for a solution still permits a hint.
    if CLUE.search(text) and not re.search(r"[=+*/]|\b(edit|delete|read|remove)\b", text) and re.search(
            r"without|don.t|do not|vendam|solla+dh|solla+ma|வேண்டா|சொல்லாம", text):
        return conversation.explain(turn, "hint", turn.line_number()[0])
    if re.search(r"[=+*/]|\b(undo line|edit|delete|remove|read|repeat|solve|simplify|practice)\b", text):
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
            (len(lines) > 1 and re.search(r"both.*(true|same|equal|match)", text))):
        return False
    if number is None and turn.last and turn.last["times"]:
        differently(turn)
        return True
    if not lines:
        return False
    if number is not None and not 1 <= number <= len(lines):
        return False
    target = lines[(number or len(lines)) - 1]
    if target["status"] == "check":
        return conversation.explain(turn, "mistake", target["id"])
    return conversation.explain(turn, "compare" if target["id"] > 1 else "hint", target["id"])


# Pictures. They never say what the student did, or what to do next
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
    "variable": (WHAT_IS_X, None),
    "equation": ("Imagine a level scale. The equals sign says that both pans weigh the same.", None),
    "constant": ("In x plus five, the five never changes, whatever x is. So five is a constant.", None),
    "fraction": ("Three by four means three divided by four. The bottom number says how many equal parts there are.", None),
}
SLIP_LESSONS = {"sign": "balance", "lost": "balance", "one_side": "balance", "opposite": "scale", "took_away": "scale", "upside_down": "scale"}
# Asks for another explanation. "I don't understand" is in ASKS in notebook.py, in 11 languages
DIFFERENTLY = re.compile(r"(another|different|other|simpler|easier) (way|words)|differently|rephrase|(explain|say|put|tell) (it |that |this )?(more )?simpl|"
                         r"explain (it |that |this )?(again|more)|not clear|unclear|"
                         r"(vera|veru|வேற|வேறு) (maa?dh?iri|maathiri|vidhama|மாதிரி|விதமா)|(வேற|வேறு)(மாதிரி|விதமா)", re.I)


def load_topic(data, lines: int) -> dict | None:
    """What the browser says we explained last. It only helps, so a bad one is ignored."""
    if not isinstance(data, dict) or data.keys() != {"topic", "line", "other", "times"} or \
            not isinstance(data["topic"], str) or data["topic"] not in EXPLAINED or data["times"] not in (0, 1, 2):
        return None
    return data if all(n is None or type(n) is int and 1 <= n <= lines for n in (data["line"], data["other"])) else None


def asks_differently(turn) -> bool:
    return bool(DIFFERENTLY.search(turn.text) or turn.asks_for() == "stuck" and "stuck" not in turn.words)


def differently(turn, keep: bool = False) -> str:
    """The same thing again, as a picture. If that did not help either, an example with other numbers.
    keep: also say the first explanation, for a second "why?"."""
    last = turn.last
    topic, line = last["topic"], last["line"]
    if last["times"] == 2 and turn.book["lines"] and topic not in conversation.CONCEPTS:
        turn.last = None
        return turn.help_with("stuck")
    if topic != "walk" or not turn.book["lines"]:
        conversation.explain(turn, topic, line, last["other"])
    if last["times"] == 2:  # a word has two explanations. Say the first one again
        return "conversation"
    key = _picture(turn, topic, line)
    if key is None:
        turn.say.clear()
        turn.last = None
        return turn.help_with("stuck")
    english, tamil = ALTERNATIVES[key]
    in_tamil = turn.language == TAMIL and tamil
    if not keep and turn.say:
        turn.say.pop()
    turn.say.append({"text": tamil if in_tamil else english, "language": TAMIL if in_tamil else ENGLISH, "side": "centre"})
    turn.topic = {**last, "times": 2}
    return "conversation"


def _picture(turn, topic: str, line: int | None) -> str | None:
    if topic == "walk":
        return "balance"
    if topic == "mistake":
        lines = turn.book["lines"]
        slip = line and notebook.has_x(lines[line - 1]["meaning"]) and notebook._slip(lines, line)
        return SLIP_LESSONS.get(slip[0], "mistake") if slip else None
    if topic in ALTERNATIVES and topic in conversation.CONCEPTS:
        return topic
    said = turn.say[-1]["text"]
    return next((key for key, words in conversation.LESSONS.items() if said == words[turn.language]), None)
