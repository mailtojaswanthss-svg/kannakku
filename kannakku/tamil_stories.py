"""Word problems in Tamil: "ஒரு எண்ணோட 2 மடங்குல 5 கூட்டினா 15 வருது". The same promises as stories.py: our own rules, and nothing half read.

read() gives the values that make the story true, like stories.read(). In Tamil the steps come in the order they are done, so one pass is enough.
shortcut: everyday spoken Tamil in Tamil letters, as Saaras writes it. Add the words of formal Tamil when students use them.
"""

import re
from fractions import Fraction

from kannakku.parser import WORDS, _number_value, _Unclear, tidy

TAMIL_LETTERS = "\u0B80-\u0BFF"
IS_TAMIL = re.compile(f"[{TAMIL_LETTERS}]")
# In the same order as QUESTIONS in stories.py
QUESTIONS = (
    "ஒரு எண்ணோட 5 கூட்டினா 12 வருது. அந்த எண் என்ன?",
    "ஒரு எண்ணோட 3 மடங்கு 27. அந்த எண் என்ன?",
    "ஒரு எண்ணோட 2 மடங்குல 5 கூட்டினா 15 வருது. அந்த எண் என்ன?",
    "ஒரு எண்ணோட 3 மடங்குல இருந்து 4 கழிச்சா 11 வருது. அந்த எண் என்ன?",
    "நான் ஒரு எண் நினைச்சேன். அதை 2-ஆல பெருக்கி, 7 கூட்டினேன். 19 வந்துச்சு. அந்த எண் என்ன?",
    "ரெண்டு எண்களோட கூட்டுத்தொகை 20. வித்தியாசம் 4. அந்த எண்கள் என்ன?",
    "ரவி மீனாவை விட 5 வயசு பெரியவர். ரெண்டு பேர் வயசையும் சேர்த்தா 25. அவங்க வயசு என்ன?",
    "அடுத்தடுத்து வர ரெண்டு எண்களோட கூட்டுத்தொகை 31. அந்த எண்கள் என்ன?",
    "குமாரை விட ஆஷா கிட்ட 2 மடங்கு பேனா இருக்கு. மொத்தம் 18 பேனா. ஒவ்வொருத்தர் கிட்டயும் எத்தனை பேனா?",
    "ஒரு எண்ணோட பாதியில 3 கூட்டினா 8 வருது. அந்த எண் என்ன?",
)

_N = r"\d+(?:\.\d+)?"
_NUMBER = r"எண்|எண்ண|நம்பர|நம்பர்"
_OF = r"(?:-?(?:ஓட|உடைய|இன்)|ணோட|ோட|ோட|ணின்|ின்|னோட)"
_ADDS = r"கூட்டினா(?:ல்)?|கூட்டுனா|கூட்டினேன்|கூட்டி|கூட்டுறேன்|கூட்டறேன்|சேர்த்தா(?:ல்)?|சேத்தா|சேர்த்தேன்|சேர்த்து|சேர்க்கிறேன்|பிளஸ்|ப்ளஸ்"
_TAKES = r"கழிச்சா|கழித்தா(?:ல்)?|கழிச்சேன்|கழிச்சு|கழித்தேன்|கழித்து|கழிக்கிறேன்|எடுத்தா(?:ல்)?|எடுத்தேன்|எடுத்து|குறைச்சா|குறைத்தால்|மைனஸ்"
_MULTIPLIES = r"பெருக்கினா(?:ல்)?|பெருக்குனா|பெருக்கினேன்|பெருக்கி|பெருக்குறேன்|பெருக்கறேன்"
_DIVIDES = r"வகுத்தா(?:ல்)?|வகுத்தேன்|வகுத்து|வகுக்கிறேன்"
_BY = r"(?:-?ஆ?ல்?|-?ஆல)"
_FROM = r"(?:-?(?:ல|ல்|இல்)(?: ?இருந்து)?|லிருந்து|ிலிருந்து|ுல(?: ?இருந்து)?|ில்?(?: ?இருந்து)?)"
_STEP = re.compile(rf"(?P<times>{_N}) ?மடங்கு?(?:{_FROM}|ை|ோட|ோட)?|(?P<double>இரு ?மடங்கு?(?:{_FROM}|ை)?)|(?P<half>பாதி(?:யில(?: ?இருந்து)?|யில்|யை|யோட)?)|"
                   rf"(?P<part>{_N})-?ல் ?(?:ஒரு|1|ஒண்ணு|ஒரு) ?(?:பங்கு?|பகுதி)(?:{_FROM}|ோட|யில|யை)?|"
                   rf"(?P<plus>{_N})(?:-?ஐ)? (?:{_ADDS})|(?P<minus>{_N})(?:-?ஐ)? (?:{_TAKES})|(?P<by>{_N}){_BY} (?:{_MULTIPLIES})|(?P<over>{_N}){_BY} (?:{_DIVIDES})")
_NOTHING = re.compile(rf"(?:^|(?<= ))(?:கூட|அதுகூட|அதை|அதுல|அதோட|அதிலிருந்து|அதிலயிருந்து|அது|அப்புறம்|பிறகு|பின்னர்|அதுக்கு|நான்|இருந்து|மேல|விடை|பதில்|எனக்கு|இப்போ|ஒரு)(?= |$)")
_RESULT = re.compile(rf"^(?P<total>{_N}) ?(?:வருது|வரும்|வந்துச்சு|வந்தது|வருகிறது|ஆகும்|ஆகுது|கிடைக்குது|கிடைக்கும்|கிடைச்சது|கிடைச்சுது|இருக்கு|தான்)?$")
_ASKS = re.compile(r"[ ,.]*(?:அந்த|அவங்க|அவர்கள்|ஒவ்வொருத்தர்|ஒவ்வொருவர்|ரெண்டு பேர்|2 பேர்|அப்போ|அப்ப|என்னோட|என்)?(?: [^ .]+){0,5} (?:என்ன|எது|எவ்வளவு|எவ்ளோ|எத்தனை(?: [^ .]+){0,3}|கண்டுபிடிங்க|கண்டுபிடி|கண்டுபிடிக்கவும்)$")
_OPENS = re.compile(r"^(?:(?:என்|ஒரு|புது|புதிய|இது|இதோ) )*(?:கதை|கதை கணக்கு|கணக்கு|கேள்வி)[ ,.:]+")
_START = re.compile(rf"^(?:(?:நான்|நாம) )?(?:ஒரு|ஏதோ ஒரு|1) (?:{_NUMBER})(?:ை|ணை)?(?:{_OF}|ு|ுல|ல|ில|ணுல|ணில்)? ?(?:(?:நினைச்சேன்|நினைக்கிறேன்|நினைத்தேன்|எடுத்தேன்|எடுத்துக்கிட்டேன்|நினைச்சுக்கிட்டேன்)[ ,.]*)?")
_TWO = r"(?:2|ரெண்டு|இரண்டு) (?:எண்கள்?|எண்|நம்பர்)(?:ோட|ோட|ளோட|ின்|ளின்|களோட)?"
_SUM = r"(?:கூட்டுத்தொகை|கூட்டுதொகை|கூடுதல்|கூட்டல்|கூட்டினா(?:ல்)?|கூட்டுனா|மொத்தம்|சேர்த்தா(?:ல்)?|சேர்த்து|தொகை)"
_TOTAL = re.compile(rf"(?:{_TWO} |(?:2 பேர்|2 பேரோட|2 பேருக்கும்|2ம்|2-ம்|2 பேர் ?கிட்டயும்|2 பேர்கிட்டயும்) ?(?:வயசையும்|வயதையும்|வயசும்|வயதும்)? ?)?{_SUM} (?P<total>{_N})")
_APART = re.compile(rf"(?:அவற்றின் |அதோட |அதுங்களோட |அவங்க )?வித்தியாசம் (?P<apart>{_N})")
_THAN = rf"(?P<other>[{TAMIL_LETTERS}]+?)(?:ை|வை|யை|னை|ரை) ?விட[ச்ப்]* "
_WHO = rf"(?P<one>[{TAMIL_LETTERS}]+?)(?: ?கிட்ட|கிட்டே|ிடம்|ுக்கு|க்கு|வுக்கு|யோட|வோட|ோட)? "
_MORE = r"பெரியவ(?:ர்|ன்|ள்|ங்க)|பெரியது|பெருசு|மூத்தவ(?:ர்|ன்|ள்)|அதிகம்|அதிகமா|ஜாஸ்தி|கூடுதல்|கூடுதலா|உயரம்"
_LESS = r"சின்னவ(?:ர்|ன்|ள்|ங்க)|சிறியவ(?:ர்|ன்|ள்)|சிறியது|சின்னது|சிறுசு|இளையவ(?:ர்|ன்|ள்)|கம்மி|கம்மியா|குறைவு|குறைவா"
_BY_HOW = rf"(?:(?P<by>{_N}) ?(?:[{TAMIL_LETTERS}]+ ){{0,2}}?(?P<how>{_MORE}|{_LESS})|(?P<times>{_N}|இரு) ?மடங்கு)(?: [{TAMIL_LETTERS}]+){{0,3}}"
_COMPARES = [re.compile(rf"^{_WHO}{_THAN}{_BY_HOW}$"), re.compile(rf"^{_THAN}{_WHO}{_BY_HOW}$")]
_COMPARES_AT = [re.compile(rf"^(?P<other>[{TAMIL_LETTERS}]+?) ?கிட்ட இருக்கு?[{TAMIL_LETTERS}]*தை? ?விட[ச்ப்]* {_WHO}{_BY_HOW}$")]
_OTHER_MEANING = re.compile("இல்ல|அல்ல|முன்ன|முன்பு|கழிச்சு|கழித்து|அப்புறம்|பிறகு|இருந்தா|ஆனா")  # not, years ago, after 5 years, if
_IN_A_ROW = re.compile(rf"^அடுத்தடுத்(?:து|த)(?: ?(?:வர|வரும்|இருக்குற))? (?P<n>2|3)(?: (?P<kind>இரட்டை|ஒற்றை)(?:ப்படை)?)? (?:எண்கள்?|எண்|நம்பர்)(?:ோட|ோட|ளோட|ின்|களோட)? {_SUM} (?P<total>{_N})$")
_LOOKS_LIKE_ONE = re.compile(r"எண்ண?ோட|எண்ண?ோட|எண்ணின்|எண்களோட|எண்களோட|மடங்கு|வயசு|வயது|வித்தியாசம்|கூட்டுத்தொகை|நினைச்சேன்|மொத்தம்|விலை|ரூபா")


def digits(text: str) -> str:
    """The words with 15 for "பதினஞ்சு". Raises _Unclear for two numbers side by side."""
    pieces, made, at = re.findall(rf"[{TAMIL_LETTERS}]+|[^{TAMIL_LETTERS}]+", tidy(text)), "", 0
    while at < len(pieces):
        end = at
        while end < len(pieces) and isinstance(WORDS.get(pieces[end]), int) and (end == at or pieces[end - 1].isspace()):
            end += 2
        if end == at:
            made, at = made + pieces[at], at + 1
        else:
            made += str(_number_value([WORDS[piece] for piece in pieces[at:end:2]]))
            at = end - 1
    return made


def _sentences(story: str) -> list[str]:
    """Without the question at the end: "அந்த எண் என்ன?"."""
    text = " ".join(digits(story).strip(" .?!").split())
    text = re.sub(rf",(?= [{TAMIL_LETTERS}]+ ?விட)", "", _OPENS.sub("", text))  # Saaras writes "ரவி, மீனாவை விட"
    parts = [part.strip(" ,.?") for part in re.split(r"[?]|[.](?!\d)|,(?!\d)", text)]
    return [part for part in parts if part and not (_ASKS.fullmatch(" " + part) or part in ("அந்த எண்", "என்ன"))]


def _one_number(parts: list[str]) -> tuple[Fraction, ...] | None:
    text = " ".join(parts)
    start = _START.match(text)
    if not start:
        return None
    a, b, at, steps = Fraction(1), Fraction(0), start.end(), 0
    text = text[at:].strip()
    while text:
        text = _NOTHING.sub("", text).strip() if _NOTHING.match(text) else text
        if steps and (end := _RESULT.match(text)):
            return ((Fraction(end["total"]) - b) / a,) if a else None
        step = _STEP.match(text)
        if not step:
            return None
        kind = step.lastgroup
        value = {"double": Fraction(2), "half": Fraction(1, 2)}.get(kind) or Fraction(step[kind])
        if kind in ("plus", "minus"):
            b += value if kind == "plus" else -value
        elif not value:
            return None
        else:
            value = 1 / value if kind in ("over", "part") else value
            a, b = a * value, b * value
        text, steps = text[step.end():].strip(), steps + 1
    return None


def _pair(parts: list[str]) -> tuple[tuple[Fraction, ...], tuple[str, ...]] | None:
    """Two numbers or two people: how they compare, and a sum. The values and the names, in the same order."""
    if any(map(_OTHER_MEANING.search, parts)):
        return None
    total = apart = compares = None
    for part in parts:
        if found := next((found for pattern in (*_COMPARES_AT, *_COMPARES) if (found := pattern.match(part))), None):
            if compares:
                return None
            compares = found
        elif found := _TOTAL.match(part):
            rest = part[found.end():].strip()
            if total or re.search(r"\d", rest) or len(rest.split()) > 2:
                return None
            total = Fraction(found["total"])
        elif found := _APART.match(part):
            if apart or part[found.end():].strip():
                return None
            apart = Fraction(found["apart"])
        else:
            return None
    if total is None or (apart is None) == (compares is None):
        return None
    if not compares:
        return ((total + apart) / 2, (total - apart) / 2), ()
    names = compares["one"], compares["other"]
    if compares["times"]:
        times = Fraction(2) if compares["times"] == "இரு" else Fraction(compares["times"])
        return ((total * times / (times + 1), total / (times + 1)), names) if times != 1 else None
    by = Fraction(compares["by"]) * (1 if re.fullmatch(_MORE, compares["how"]) else -1)
    return ((total + by) / 2, (total - by) / 2), names


def _in_a_row(parts: list[str]) -> tuple[Fraction, ...] | None:
    found = _IN_A_ROW.match(" ".join(parts))
    if not found:
        return None
    many, gap = int(found["n"]), 2 if found["kind"] else 1
    first = (Fraction(found["total"]) - gap * many * (many - 1) // 2) / many
    return tuple(first + gap * at for at in range(many)) if first.denominator == 1 else None


def read(story: str) -> frozenset[tuple[Fraction, ...]]:
    """The values that make the story true, or nothing when we can't read all of it."""
    try:
        parts = _sentences(story)
        pair = _pair(parts)
        values = pair[0] if pair else _in_a_row(parts) or _one_number(parts)
    except (_Unclear, ZeroDivisionError):
        return frozenset()
    return frozenset({values}) if values else frozenset()


def names_in(story: str) -> tuple[str, ...]:
    """The two people as they are in the story, in the order of the values: ("ரவி", "மீனா")."""
    try:
        pair = _pair(_sentences(story))
    except _Unclear:
        return ()
    return pair[1] if pair else ()


def looks_like_one(text: str) -> bool:
    return len(text.split()) > 4 and bool(IS_TAMIL.search(text) and _LOOKS_LIKE_ONE.search(text)) and "=" not in text
