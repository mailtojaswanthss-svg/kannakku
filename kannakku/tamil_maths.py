"""The harder maths, word problems and graphs in Tamil.

Saaras writes the maths words in English, and the grammar around them in Tamil: "x square-ஓட graph", "7-ஐ விட பெரியது".
in_english() puts that in the order and the words that higher_maths.py reads. in_tamil() says the reply in Tamil. The maths between them is the same code.
A Tamil word that we don't know stays as it is, so the reader refuses the line. We never guess.
"""

import re
from collections.abc import Callable

from kannakku import conversation, dialogue, graphs, higher, letters, story_talk, tamil_stories
from kannakku.parser import WORDS, _number_value, _Unclear, parse
from kannakku.replies import ENGLISH, MISTAKES, REPLIES, TAMIL
from kannakku.stories import QUESTIONS
from kannakku.tamil_stories import IS_TAMIL, TAMIL_LETTERS
from kannakku.tamil_words import INSIDE, PATTERNS, SENTENCES

# ---------------------------------------------------------------- Tamil in
# Tamil speakers: add spellings here. A longer word stands before a shorter one.

_WORDS = [(re.compile(rf"(?<![{TAMIL_LETTERS}])(?:{tamil})(?![{TAMIL_LETTERS}])"), f" {english} ") for tamil, english in (
    ("எக்ஸ்", "x"), ("ஒய்", "y"), ("இசட்|ஸெட்", "z"), ("தீட்டா", "theta"),
    ("ஹோல் ஸ்கொயர்(?:டு|ட்)?|முழு வர்க்கம்", "whole squared"), ("ஹோல் (?:க்யூப்|கியூப்)", "whole cubed"), ("ஹோல்", "whole"),
    ("ஸ்கொயர் ரூட்(?: ஆஃப்)?|வர்க்க ?மூலம்|ரூட்", "square root"), ("ஸ்கொயர்(?:டு|ட்)?|வர்க்கம்", "squared"), ("க்யூப்(?:டு|ட்)?|கியூப்|கனம்", "cubed"),
    ("டு தி பவர்(?: ஆஃப்)?|பவர்", "to the power"),
    ("பிளஸ்|ப்ளஸ்", "plus"), ("மைனஸ்", "minus"), ("இன்டு|இன்ட்டு", "into"), ("பை", "by"), ("(?:இஸ் )?(?:ஈக்குவல்ஸ்|ஈக்குவல்|ஈக்வல்ஸ்|ஈக்வல்|சமம்)(?: டு)?", "equals"), ("ஆஃப்", "of"),
    ("கிரேட்டர் தான்", "greater than"), ("லெஸ் தான்", "less than"), ("ஆர்|அல்லது|இல்லன்னா|இல்லனா", "or"), ("மற்றும்|அண்ட்", "and"), ("கமா", ","),
    ("ஓபன் பிராக்கெட்", "open bracket"), ("க்ளோஸ் பிராக்கெட்", "close bracket"),
    ("காஸ்|கோஸ்", "cos"), ("டேன்", "tan"), ("லிமிட்|எல்லை", "limit"), ("டென்ட்ஸ் டு", "tends to"), ("இன்ஃபினிட்டி", "infinity"),
    ("ஃபேக்டரைஸ்|காரணிப்படுத்து(?:ங்க)?", "factorise"), ("எக்ஸ்பேண்ட்|விரிவாக்கு(?:ங்க)?|விரிச்சு எழுது(?:ங்க)?", "expand"), ("சிம்ப்ளிஃபை|சுருக்கு(?:ங்க)?", "simplify"),
    ("டிஃபரன்ஷியேட்|டிஃபரென்ஷியேட்", "differentiate"), ("டெரிவேட்டிவ்", "derivative"), ("இன்டக்ரேட்|இன்டெக்ரேட்", "integrate"), ("இன்டக்ரல்|இன்டெக்ரல்", "integral"),
    ("ஸ்லோப்|சாய்வு", "slope"), ("மிட் ?பாயிண்ட்|நடுப்புள்ளி|மையப்புள்ளி", "midpoint"), ("டிஸ்டன்ஸ்|தூரம்|தொலைவு", "distance"),
    ("குவாட்ராடிக்|குவாட்ரேடிக்|இருபடி(?: ?ச் ?சமன்பாடு| சமன்பாடு)?", "quadratic"), ("(?:2|ரெண்டு|இரண்டு) (?:ஈக்குவேஷன்|சமன்பாடு)(?:கள்)?", "two equations"),
    ("ஈக்குவேஷன்|சமன்பாடு", "equation"), ("ஃபேக்டர்|காரணி(?:கள்)?|காரணிப்படுத்தல்", "factors"), ("ஐடென்டிட்டி|முற்றொருமை(?:கள்)?", "identity"),
    ("இன்ஈக்வாலிட்டி|இன்ஈக்குவாலிட்டி|சமனிலி|அசமன்பாடு", "inequality"), ("ட்ரிக்னாமெட்ரி|டிரிக்னாமெட்ரி|முக்கோணவியல்", "trigonometry"),
    ("கால்குலஸ்|நுண்கணிதம்", "calculus"), ("டிஃபரன்ஷியேஷன்|வகையிடல்", "differentiation"), ("இன்டக்ரேஷன்|இன்டெக்ரேஷன்|தொகையிடல்", "integration"), ("இன்டர்செப்ட்", "intercept"),
    ("கோஆர்டினேட்ஸ்", "coordinates"), ("கிராஃபை|கிராப்பை|கிராஃப்|கிராப்|வரைபடம்|வரைபடத்தை", "graph"), ("ப்ளே|பிளே", "play"), ("சைன்", "sin"),
    ("வேர்ட் ப்ராப்ளம்|வார்த்தை கணக்கு|கதை கணக்கு|கதைக்கணக்கு|வாக்கியக் ?கணக்கு", "word problem"), ("கதையை|கதை", "story"), ("மேக்ஸ்|மேத்ஸ்|கணிதம்", "maths"), ("ஹோம் ?வொர்க்|ஹோம் ?வர்க்|வீட்டுப் ?பாடம்", "homework"),
)]
_OF = r" ?-? ?(?:ஓட|உடைய|இன்)"
_AS_OBJECT = r"(?: ?-? ?(?:ஐ|யை))?"
_TASK = r"factori[sz]e|expand|simplify|differentiate|integrate"
_NOUN = r"derivative|integral|slope|distance|mid ?point|limit"
_VALUE = r"-?(?:minus )?-?\d+(?:\.\d+)?|[a-z]"
_BETWEEN = r"(?:இதுக்கு|இதுங்களுக்கு|இந்த|ரெண்டு|2|புள்ளிகளுக்கு|புள்ளிக்கு|புள்ளிகள்|நடுவுல|இடையில|இடையே|இருக்குற|உள்ள|[ ,.])*"
_ORDER = [(re.compile(pattern, re.IGNORECASE), english) for pattern, english in (
    # The verb is at the end in Tamil: "x cube differentiate பண்ணுங்க"
    (rf"^(.+?){_AS_OBJECT} ({_TASK})\W*$", r"\2 \1"),
    (rf"^(.+?){_OF} ({_NOUN})\W*$", r"\2 of \1"),
    (rf"^([-\d(][^a-z]*?)[,. ]*{_BETWEEN}({_NOUN})\W*$", r"\2 \1"),
    (rf"^(\d+){_OF} square root\W*$", r"what is square root of \1"),
    (rf"(\d+){_OF} square root\b", r"square root of \1"),
    (rf"^(.+?),? ({_VALUE}){_AS_OBJECT} ?விட[ச்ப்]* (?:பெரியது|பெருசு|பெரிசு|அதிகம்) or equals\W*$", r"\1 >= \2"), (rf"^(.+?),? ({_VALUE}){_AS_OBJECT} ?விட[ச்ப்]* (?:பெரியது|பெருசு|பெரிசு|அதிகம்)\W*$", r"\1 > \2"),
    (rf"^(.+?),? ({_VALUE}){_AS_OBJECT} ?விட[ச்ப்]* (?:சின்னது|சிறியது|சிறுசு|கம்மி|குறைவு) or equals\W*$", r"\1 <= \2"), (rf"^(.+?),? ({_VALUE}){_AS_OBJECT} ?விட[ச்ப்]* (?:சின்னது|சிறியது|சிறுசு|கம்மி|குறைவு)\W*$", r"\1 < \2"),
    (r"\bwhole by square\b", "whole squared"),  # a pause is sometimes heard as "by"
)]
# Words that carry no maths. They go only when everything else in the sentence is maths
_CARRIES_NOTHING = re.compile(rf" ?-? ?(?<![{TAMIL_LETTERS}])(?:பண்ணுங்க|பண்ணு|பண்ணணும்|பண்ணனும்|பண்ணி|போடுங்க|போடு|காட்டுங்க|காட்டு|கேக்கணும்|கேக்க|கேக்குறேன்|எப்படி|இருக்கும்|கண்டுபிடிங்க|கண்டுபிடி|எழுதுங்க|எழுது|சொல்லுங்க|வேணும்|எனக்கு|"
                              rf"ஓட|உடைய|இன்|ஐ|யை|ஆகும்|ஆகுது|வருது|வரும்|தான்|என்|என்னோட|இந்த|அந்த|ஒரு|ஆ|ம்|ஆனது|மதிப்பு)(?![{TAMIL_LETTERS}])")
_ASKS_VALUE = re.compile(r"^(.*?)[ ,]*(?:எவ்வளவு|எவ்ளோ|என்ன|எவ்வளவு வரும்|என்ன வரும்)\W*$")
_ASKS_MEANING = re.compile(r"^(.+?) ?-? ?(?:னா|ன்னா|என்றால்|அப்படின்னா|ங்கிறது|என்பது) ?(?:என்ன(?: அர்த்தம்)?)\W*$")
_WHY = re.compile(r"(?:ஏன்|எதுக்கு|எதனால)")
_IN_WHY = [(re.compile(tamil), english) for tamil, english in (
    ("விடைகள்|விடை|பதில்கள்|பதில்|ஆன்சர்", " answers "), ("ரெண்டு|இரண்டு", " two "), ("குறி|சைன்|sign", " sign "), ("மாறுது|மாறும்|மாறணும்|மாத்தணும்", " change "), ("திரும்புது|திரும்பும்", " turns "),
    ("வகுக்க|வகுத்தா", " divide "), ("(?:ஜீரோ|பூஜ்ஜியத்|zero ?-? ?|0 ?-? ?)(?:வால|வால்|தால|தால்|ஆல|ஆல்)", " zero "))]
_NEW = re.compile(r"^\W*(?:(?:என்|ஒரு|இப்போ) )*(?:(?P<new>புது|புதிய|வேற)|(?P<next>அடுத்த|இன்னொரு|இன்னும் ஒரு)) (?:கேள்வி|கணக்கு|கொஸ்டின்)(?: (?:குடுங்க|கொடுங்க|தாங்க|சொல்லுங்க|வேணும்))?(?![" + TAMIL_LETTERS + r"])[\s,.:]*")
_CHANGE_TO = re.compile(r"^(?:லைன்|line) (\d+)(?: ?-? ?[ஐஏ])?[ ,]+(.+?)(?: ?-? ?(?:ன்னு|னு|என்று|ஆ))? (?:மாத்துங்க|மாத்து|மாற்றுங்க|மாற்று)\W*$")
_GIVE = {"குடுங்க", "குடு", "கொடுங்க", "கொடு", "கொடுங்கள்", "தாங்க", "தா", "வேணும்", "வேண்டும்", "கேளுங்க", "போடணும்"}
_TEACH = {"சொல்லிக்", "சொல்லி", "சொல்லிக்குடுங்க", "சொல்லிக்கொடுங்க", "சொல்லித்தாங்க", "கத்துக்குடுங்க", "கத்துக்", "கத்துக்கணும்", "கற்றுக்", "உதாரணம்", "உதாரணத்தை", "விளக்குங்க", "எப்படி"}
_AROUND_TOPIC = _GIVE | _TEACH | {"எனக்கு", "ஒரு", "இன்னொரு", "அடுத்த", "புது", "கணக்கு", "கணக்கை", "கேள்வி", "பத்தி", "சொல்லுங்க", "பண்றது", "போடுறது", "ஈஸியான", "ஈஸியா", "ல", "ஐ", "காட்டுங்க", "படிக்கணும்", "ஆ"}
_READ_AGAIN = {"திரும்ப", "மறுபடி", "மறுபடியும்", "சொல்லுங்க", "படிங்க", "வாசிங்க", "ஐ", "அந்த", "என்ன", "கேக்கணும்"}


def in_english(heard: str, story: str | None = None) -> str:
    """What the student said, in the words and the order that the maths reader knows. Commands stay in Tamil, because notebook.py knows them."""
    if not IS_TAMIL.search(heard):
        return heard
    text = _named(heard, story)
    new = _NEW.match(text)
    front, text = ("new question, " if new["new"] else "next question, ", text[new.end():]) if new else ("", text)
    text = _with_digits(text)
    if asked := _asks_why(text):
        return front + asked
    if re.search(rf"(?:என்ன|எந்த|எந்தெந்த|என்னென்ன)[{TAMIL_LETTERS} ]*(?:கணக்கு|மேக்ஸ்|மேத்ஸ்|maths|கணிதம்)", text) and re.search("தெரியும்|முடியும்", text):
        return front + "what maths can you do"
    said = text
    for tamil, english in _WORDS:
        text = tamil.sub(english, text)
    text = " ".join(text.split())
    if meaning := _ASKS_MEANING.match(text):
        return f"{front}what is {'pi' if meaning[1] == 'by' else meaning[1]}"  # Tamil writes both the same way
    if asked := _request(text):
        return front + asked
    if change := _CHANGE_TO.match(text):
        return f"edit line {change[1]}, {in_english(change[2])}"
    text = re.sub(rf"(?<= )(?:பண்ணுங்க|பண்ணு|பண்ணணும்|போடுங்க|கண்டுபிடிங்க|கண்டுபிடி|என்ன)(?=\W*$)", "", text).strip() if re.search(rf"\b(?:{_TASK}|{_NOUN})\b", text) else text
    for pattern, english in _ORDER:
        text = pattern.sub(english, text)
    asks = _ASKS_VALUE.match(text)
    bare = " ".join(_CARRIES_NOTHING.sub(" ", f" {asks[1] if asks else text} ").split())
    if IS_TAMIL.search(bare):
        return front + (text if IS_TAMIL.sub("", text) != IS_TAMIL.sub("", said) else said)
    return front + (f"what is {bare}" if asks and bare else bare or said)


def _named(heard: str, story: str | None) -> str:
    """ "ரவிக்கு 15" with the name that story_talk.py looks for."""
    for name, code in zip(tamil_stories.names_in(story) if story else (), story_talk.NAMES):
        heard = re.sub(rf"(?<![{TAMIL_LETTERS}]){name}[{TAMIL_LETTERS}]*", f" {code} ", heard)
    return heard


def _with_digits(text: str) -> str:
    """5 for "அஞ்சு". "அஞ்சு, ஆறு" stay two numbers."""
    try:
        return re.sub(rf"[{TAMIL_LETTERS}]+(?: [{TAMIL_LETTERS}]+)*", lambda run: _digits(run[0]), text)
    except _Unclear:
        return text


def _digits(run: str) -> str:
    made, waiting = [], []
    for word in [*run.split(), ""]:
        if isinstance(WORDS.get(word), int):
            waiting.append(WORDS[word])
            continue
        if waiting:
            made.append(str(_number_value(waiting)))
            waiting = []
        made.append(word)
    return " ".join(made).strip()


def _asks_why(text: str) -> str | None:
    """ "ஏன் ரெண்டு விடை வருது?". None for a plain "ஏன்", which is a command."""
    if not _WHY.search(text):
        return None
    for tamil, english in _IN_WHY:
        text = tamil.sub(english, text)
    words = "why " + " ".join(re.findall(r"[a-z]+|\d+", text.lower()))
    return words if higher.meaning_in(words) or words == "why sign change" else None


def _request(text: str) -> str | None:
    """ "ஒரு quadratic கணக்கு குடுங்க", "calculus சொல்லிக் குடுங்க", "story-ஐ திரும்ப சொல்லுங்க"."""
    tamil = set(re.findall(f"[{TAMIL_LETTERS}]+", text))
    rest = " ".join(re.sub(f"[{TAMIL_LETTERS}]+", " ", text).split()).strip(" -.?!,")
    if rest == "story" and tamil and tamil <= _READ_AGAIN:
        return "repeat the story"
    if rest == "homework" and tamil:
        return "read my homework"
    if not rest and tamil & _TEACH and tamil <= _AROUND_TOPIC:
        return "teach me"
    if tamil and tamil <= _AROUND_TOPIC and higher.topic_in(rest) and rest != "graph":
        return f"teach me {rest}" if tamil & _TEACH else f"give me a {rest} question" if rest != "word problem" else "give me a word problem"
    return None


# ---------------------------------------------------------------- Tamil out

def _escaped(template: str) -> re.Pattern:
    seen: set[str] = set()

    def group(found: re.Match) -> str:
        again, _ = found[1] in seen, seen.add(found[1])
        return f"(?P={found[1]})" if again else f"(?P<{found[1]}>.+?)"
    return re.compile(re.sub(r"\\\{(\w+)\\\}", group, re.escape(template)))


# Every reply in replies.py has its Tamil beside it. "which" ends with a question about two equations, so it is not cut into sentences
_PAIRS = [*REPLIES.values(), *MISTAKES.values(), *conversation.CONCEPTS.values(), *dialogue.ALTERNATIVES.values(), *((words[ENGLISH], words[TAMIL]) for words in conversation.LESSONS.values())]
_FIXED = {**{english: tamil for english, tamil in _PAIRS if "{" not in english}, **SENTENCES}
_WITH_VALUES = [*PATTERNS, *((_escaped(english), tamil) for english, tamil in _PAIRS if "{" in english)]


def in_tamil(say: list[dict]) -> list[dict]:
    """The same reply in Tamil. The equations stay in English maths words, like all equations here."""
    made = []
    for part in say:
        tamil = _translated(part["text"]) if part["language"] == ENGLISH and part["side"] == "centre" and "graph" not in part else None
        made.append({**part, "text": tamil, "language": TAMIL} if tamil else part)
    return made


def _translated(text: str) -> str | None:
    """One sentence of ours after the other. One of them can be two sentences long."""
    if whole := _one(text):
        return whole
    for end in re.finditer(r"(?<=[.?!]) (?=[A-Z])", text):
        if (first := _one(text[:end.start()])) and (rest := _translated(text[end.end():])):
            return f"{first} {rest}"
    return None


def _one(text: str) -> str | None:
    if IS_TAMIL.search(text):  # the story in their own words
        return text
    if text in _FIXED:
        return _FIXED[text]
    for pattern, tamil in _WITH_VALUES:
        if found := pattern.fullmatch(text):
            return tamil.format(**{name: _inside(value) for name, value in found.groupdict().items()})
    return None


def _inside(value: str) -> str:
    """The numbers and names inside a sentence. {rest} is the next sentence, so it is translated too."""
    if value.startswith(" ") and (rest := _translated(value.strip())):
        return " " + rest
    if value in _FIXED:
        return _FIXED[value]
    return " ".join(word for piece in re.findall(r"[a-z]+|[^a-z\s]+", value) if (word := INSIDE.get(piece, piece))).replace(" ,", ",")


# ---------------------------------------------------------------- one turn

def take_turn(heard: str, notebook: dict, english_turn: Callable[[str], dict]) -> dict | None:
    """The turn in Tamil, or None when notebook.py knows what to do: a command, or an equation with one letter."""
    story = notebook.get("story")
    ours = story or higher.is_ours(notebook["lines"]) or higher.lesson_in(notebook)
    if not ours and parse(letters.change(heard, letters.letter_in(heard) or "x", "x")):
        return None
    new = _NEW.match(heard)
    own = heard[new.end():] if new else heard
    is_story = bool(tamil_stories.read(own)) or tamil_stories.looks_like_one(own)
    text = ("new question, " if new and new["new"] else "") + own if is_story else in_english(heard, story)
    if not (ours or graphs.starts(text, notebook, ENGLISH) or story_talk.starts(text, notebook, ENGLISH) or higher.starts(text, notebook, ENGLISH)):
        return None
    turn = english_turn(text)
    say, now = turn["say"], turn["notebook"].get("story")
    if now in QUESTIONS and now != story:  # the next story of our own, in Tamil
        tamil = tamil_stories.QUESTIONS[QUESTIONS.index(now)]
        turn["notebook"]["story"] = tamil
        say = [{**part, "text": tamil} if part["text"] == now else part for part in say]
    return {**turn, "heard": heard.strip(), "say": in_tamil(say)}
