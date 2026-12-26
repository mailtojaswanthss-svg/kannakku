"""Turns spoken words into equations. Rules only, no AI.

parse()      reads new speech. It returns no, one or two meanings. If any word is unknown, or there
             are more than two meanings, it returns none, because a wrong guess would hurt the student.
numbers_in() reads the numbers in any sentence, such as "I took away 5".
read_side()  reads one side of a stored meaning. It follows normal maths order and has one answer.
"""

import re
import unicodedata
from fractions import Fraction

from kannakku.languages import MORE

MAX_LENGTH = 200  # characters; a spoken line is far shorter
MAX_MEANINGS = 2

# ---------------------------------------------------------------- word lists
# Tamil speakers: correct or add spellings here. Nothing else needs to change.
# The other languages have their own files in kannakku/languages.

UNKNOWN = "x ex eggs எக்ஸ்"

SIGNS = {
    "+": "plus பிளஸ் ப்ளஸ் கூட்டல் koottal",
    "-": "minus negative மைனஸ் கழித்தல் kazhithal",
    "*": "into times multiply multiple cross க்ராஸ் கிராஸ் இன்டு இன்ட்டு பெருக்கல் perukkal",
    "/": "by over upon பை வகுத்தல் vaguthal",
    "=": "equals equal is ஈக்வல்ஸ் ஈக்வல் ஈக்குவல்ஸ் ஈக்குவல் சமம் samam",
    "whole": "whole ஹோல்",
    # "A kooda B koottina C" is A + B = C.   "A la irundhu B kazhicha C" is A - B = C.
    "with": "kooda kuda கூட ஓட உடன்",
    "added": "koottina kootina koottinaa கூட்டினா கூட்டுனா கூட்டினால் sertha serthaa சேர்த்தா சேத்தா சேர்த்தால்",
    "from": "irundhu irunthu irundu இருந்து லிருந்து இலிருந்து",
    "taken": "kazhicha kalicha kazhichaa கழிச்சா கழித்தா கழித்தால் edutha eduthaa எடுத்தா எடுத்தால்",
    "at": "la ல ல் இல்",
    # "A-ஐ B-ஆல் வகுத்தா C" is A / B = C.   "A-ஐ B-ஆல் பெருக்கினா C" is A * B = C.
    "object": "ஐ",
    "using": "ஆல் ஆல",
    "divided": "வகுத்தா வகுத்தால்",
    "multiplied": "பெருக்கினா பெருக்குனா பெருக்கினால்",
    ".": "point பாயிண்ட் பாயின்ட் புள்ளி",
    "%": "percent percentage சதவீதம் சதவிகிதம் பர்சென்ட் பர்சன்ட் sadhaveedham",
    "of": "of",  # only after a percent: 15 percent of 200
}

# Words people say before a line, which carry no maths.
STARTERS = set("so now okay ok and then therefore we get let i have got it that becomes gives means next finally hence well the my linear equation சமன்பாடு ஆ இப்போ இப்ப அப்போ அப்ப அடுத்து அப்புறம் அப்பறம் பிறகு appuram apuram aprom ippo ippa appo appa".split())

# Sounds people make while they think. They can be anywhere. Not "oh", because "two point oh five" is 2.05
FILLERS = set("um umm uh uhh uhm ah ahh er err erm hm hmm mm mmm ம்ம் ம்ம்ம் அம்ம் உம்ம் ஆஹ் अं उम्म अम्म हम्म".split())

# "one third", "two thirds", "half"
PARTS = {word: bottom for bottom, words in {
    2: "half halves", 3: "third thirds", 4: "quarter quarters fourth fourths", 5: "fifth fifths", 6: "sixth sixths", 7: "seventh sevenths",
    8: "eighth eighths", 9: "ninth ninths", 10: "tenth tenths", 12: "twelfth twelfths", 100: "hundredth hundredths"}.items() for word in words.split()}

PHRASES = {  # longer phrases first
    "equation is": "equation", "twice of x": "2 x", "twice x": "2 x", "thrice of x": "3 x", "thrice x": "3 x", "double of x": "2 x", "double x": "2 x",
    "is equal to": "=", "is equals to": "=", "equals to": "=", "equal to": "=", "ஈக்வல் டு": "=", "ஈக்குவல் டு": "=",
    "ஈக்வல் டூ": "unclear", "ஈக்குவல் டூ": "unclear",  # "equal to" or "equals two"?
    "multiplied by": "*", "multiply by": "*", "divided by": "/", "divide by": "/",
    "open bracket": "(", "close bracket": ")", "per cent": "%",
    "எக்ஸ்லிருந்து": "x from", "எக்ஸிலிருந்து": "x from", "எக்ஸ்ல": "x at", "எக்ஸில்": "x at",
}

NUMBERS = {
    0: "zero பூஜ்ஜியம் poojyam",
    1: "one ஒன் ஒன்னு ஒண்ணு ஒன்று onnu ondru",
    2: "two டூ ரெண்டு இரண்டு rendu irandu",
    3: "three த்ரீ மூணு மூன்று moonu moondru",
    4: "four ஃபோர் நாலு நான்கு naalu nalu naangu",
    5: "five ஃபைவ் அஞ்சு ஐந்து anju aindhu",
    6: "six சிக்ஸ் ஆறு aaru aru",
    7: "seven செவன் ஏழு ezhu elu",
    8: "eight எய்ட் எட்டு ettu",
    9: "nine நைன் ஒம்பது ஒன்பது ombadhu ombathu onbadhu",
    10: "ten டென் பத்து pathu paththu",
    11: "eleven எலவன் இலவன் இலேவன் பதினொன்னு பதினொண்ணு பதினொன்று pathinonnu pathinondru",
    12: "twelve ட்வெல்வ் பன்னெண்டு பன்னிரண்டு pannendu pannirandu",
    13: "thirteen பதிமூணு பதிமூன்று pathimoonu",
    14: "fourteen பதினாலு பதினான்கு pathinaalu",
    15: "fifteen ஃபிஃப்டீன் பதினஞ்சு பதினைந்து pathinanju pathinaindhu",
    16: "sixteen பதினாறு pathinaaru",
    17: "seventeen பதினேழு pathinezhu",
    18: "eighteen பதினெட்டு pathinettu",
    19: "nineteen பத்தொம்பது பத்தொன்பது pathombadhu",
    20: "twenty ட்வென்டி இருபது iruvadhu irubadhu iruvathu",
    30: "thirty தர்ட்டி முப்பது muppadhu muppathu",
    40: "forty ஃபார்ட்டி நாப்பது நாற்பது naapadhu naarpadhu",
    50: "fifty ஃபிஃப்டி அம்பது ஐம்பது ambadhu aimbadhu",
    60: "sixty அறுவது அறுபது aruvadhu arubadhu",
    70: "seventy எழுவது எழுபது ezhuvadhu ezhubadhu",
    80: "eighty எம்பது எண்பது embadhu enbadhu",
    90: "ninety தொண்ணூறு thonnooru",
    100: "hundred நூறு nooru",
}

# The form of a ten used before a unit, as in "irubathi naalu", 24.
TENS_BEFORE_A_UNIT = {
    20: "இருபத்தி irubathi iruvathi",
    30: "முப்பத்தி muppathi",
    40: "நாப்பத்தி நாற்பத்தி naapathi naarpathi",
    50: "அம்பத்தி ஐம்பத்தி ambathi aimbathi",
    60: "அறுவத்தி அறுபத்தி aruvathi arubathi",
    70: "எழுவத்தி எழுபத்தி ezhuvathi ezhubathi",
    80: "எம்பத்தி எண்பத்தி embathi enbathi",
    90: "தொண்ணூத்தி thonnoothi",
}

# Maths that we can't do yet, so that we can say so. ; is between two phrases
OUTSIDE = {
    "letters": "ஒய்; இசட்; ஸெட்",  # and every English letter except x
    "powers": "squared; square; whole square; cubed; cube; to the power of; to the power; power; square root of; square root; root of; root; "
              "ஸ்கொயர்; ஸ்கொயர்டு; ஸ்கொயர்ட்; வர்க்கம்; க்யூப்; கியூப்; பவர்; ரூட்",
    "compares": "greater than or equal to; less than or equal to; greater than; less than; more than; bigger than; smaller than; not equal to; "
                "ஐ விட பெருசு; ஐ விட பெரியது; ஐ விட சிறுசு; ஐ விட சின்னது; ஐ விட சிறியது; விட பெருசு; விட பெரியது; விட சிறுசு; விட சின்னது; "
                "விட சிறியது; கிரேட்டர் தான்; லெஸ் தான்; vida perusu; vida periyadhu; vida sirusu; vida chinnadhu",
}

# How a unit's first vowel is written when Tamil joins it to the ten: அஞ்சு in இருபத்தஞ்சு, 25.
JOINED_VOWELS = {"அ": "", "ஆ": "ா", "இ": "ி", "எ": "ெ", "ஏ": "ே", "ஐ": "ை", "ஒ": "ொ"}


LETTERS = ("\u0900-\u0963\u0971-\u097F"  # Hindi and Marathi. Their digits are left out, here and below
           "\u0980-\u09E3\u09F0-\u09FF\u0A00-\u0A65\u0A70-\u0A7F"  # Bengali, Punjabi
           "\u0A80-\u0AE3\u0AF9-\u0AFF\u0B00-\u0B63\u0B70-\u0B77"  # Gujarati, Odia
           "\u0B80-\u0BFF\u0C00-\u0C7F\u0C80-\u0CFF\u0D00-\u0D7F")  # Tamil, Telugu, Kannada, Malayalam
# Two ways to type the same thing. The first Malayalam ones use a mark that joins letters
_SAME_LETTERS = {"ണ്\u200D": "ൺ", "ന്\u200D": "ൻ", "ര്\u200D": "ർ", "ല്\u200D": "ൽ", "ള്\u200D": "ൾ", "ൻ്റ": "ന്റ",
                 "'ਤੇ": "ਤੇ", "’ਤੇ": "ਤੇ", "‘ਤੇ": "ਤੇ", "ଵ": "ୱ", "ତା'ପରେ": "ତାପରେ", "ତା’ପରେ": "ତାପରେ"}


def tidy(text: str) -> str:
    """Small letters, and one spelling for letters and numbers that can be typed in two ways."""
    text = unicodedata.normalize("NFC", text).lower()
    for typed, usual in _SAME_LETTERS.items():
        text = text.replace(typed, usual)
    text = re.sub(r"(?<![\w.])\.(?=\d)", "0.", text)  # .5 is 0.5
    text = re.sub(r"(?<=[\u0D00-\u0D7F])\u200C", "", text)
    return text.replace("\u200C", " ").replace("\u200D", "")  # ఎక్స్<mark>కి is "x" and "to it"


def _build_words() -> dict[str, str | int]:
    words: dict[str, str | int] = {word: "x" for word in UNKNOWN.split()}
    for sign, spellings in SIGNS.items():
        words.update(dict.fromkeys(spellings.split(), sign))
    for value, spellings in NUMBERS.items():
        words.update(dict.fromkeys(spellings.split(), value))
    for ten in range(20, 100, 10):  # twentyseven. The English name is the first one
        for unit in range(1, 10):
            words[NUMBERS[ten].split()[0] + NUMBERS[unit].split()[0]] = ten + unit
    for ten, spellings in TENS_BEFORE_A_UNIT.items():
        for spelling in spellings.split():
            words[spelling] = ten
            if not spelling.endswith("ி"):
                continue
            for unit in range(1, 10):
                for name in NUMBERS[unit].split():
                    if name[0] in JOINED_VOWELS:
                        words[spelling[:-1] + JOINED_VOWELS[name[0]] + name[1:]] = ten + unit
                    elif not name.isascii():
                        words[spelling + name] = ten + unit
    for language in MORE.values():
        for meaning, spellings in ({"x": language.UNKNOWN} | language.SIGNS | language.NUMBERS).items():
            words.update(dict.fromkeys(tidy(spellings).split(), meaning))
    return words


WORDS = _build_words()
VERBS = ("added", "taken", "divided", "multiplied")
for _language in MORE.values():
    # "@" can't come from a student's words, so only our phrases give these signs
    PHRASES |= {tidy(phrase): " ".join(part if part == "x" else f"@{part}" for part in signs.split())
                for phrase, signs in _language.PHRASES.items()}
    STARTERS |= set(tidy(_language.STARTERS).split())
ENDINGS = {word for language in MORE.values() for word in tidy(language.ENDINGS).split()}  # "x बराबर 5 है": x equals 5 is
_CASES = "|".join(sorted((word for word, sign in WORDS.items() if sign in ("with", "at", "from", "object", "using", "its")
                          and re.match(f"[{LETTERS}]", word)), key=len, reverse=True))

# ---------------------------------------------------------------- new speech

_PIECES = re.compile(rf"\d+\.\d+|\d+|[a-z]+|[{LETTERS}]+|\S")
_IGNORED = set(".,?!;:।") | {tidy(word) for word in FILLERS}
_SAME_SIGN = str.maketrans({"−": "-", "–": "-", "×": "*", "÷": "/"})

_POWER_SIGN = re.compile(r"\^\s*\d*|[²³√]")
_COMPARE_SIGN = re.compile(r"[<>]\s*=?|[≤≥≠]")


WHOLE_OF = "whole of"
_WHOLE = {"the whole": "whole", "whole thing": "whole", "whole of": "@whole_of"}


def _any_of(name: str) -> str:
    phrases = [phrase for source in (OUTSIDE, *(language.OUTSIDE for language in MORE.values())) for phrase in source[name].split(";")]
    phrases = {" ".join(_PIECES.findall(tidy(phrase))) for phrase in phrases}
    return "|".join(sorted(map(re.escape, phrases), key=len, reverse=True))


_COMPARES = re.compile(f"(?: is| are)? (?:{_any_of('compares')})(?= )")
_POWERS = re.compile(f" (?:{_any_of('powers')})(?= )")
_OTHER_LETTERS = re.compile(f"(?<= )(?:x?[a-wyz]|{_any_of('letters')})(?= )")

_NUMBER = re.compile(r"\d+(\.\d+)?")
_FRACTION = re.compile(r"\d+/\d+")  # said as "one third"
_PERCENT = re.compile(r"\d+(\.\d+)?%")
_COMMAS = re.compile(r"(?<![\d.,])(?:\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?![\d,])")  # 1,000 and 1,00,000


class _Unclear(Exception):
    """We cannot be sure what this means."""


def parse(text: str) -> list[dict[str, str]]:
    """Read a spoken line. Returns [] (not a clear equation), one meaning, or two meanings."""
    if not isinstance(text, str) or len(text) > MAX_LENGTH:
        return []
    try:
        items = _whole_of(_spoken_order(_percents(_join_numbers(_to_items(text)))))
        if items.count("=") != 1:
            return []
        middle = items.index("=")
        lefts, rights = _readings(items[:middle]), _readings(items[middle + 1:])
        if len(lefts) == len(rights) == MAX_MEANINGS:
            pairs = list(zip(lefts, rights))  # ask about both sides together: all grouped, or not grouped
        else:
            pairs = [(left, right) for left in lefts for right in rights]
        meanings = [{"left": left, "right": right} for left, right in pairs]
        if len(meanings) > MAX_MEANINGS:
            return []
        for meaning in meanings:  # our own strict reader must accept everything we return
            read_side(meaning["left"])
            read_side(meaning["right"])
        return meanings
    except (_Unclear, ValueError):
        return []


def beyond(text: str) -> bool:
    """Is it maths we can't do yet: a square, a letter that is not x, or greater than? The rest of it must be maths that we know."""
    if not isinstance(text, str) or len(text) > MAX_LENGTH or parse(text):
        return False
    text = _COMPARE_SIGN.sub(" greater than ", _POWER_SIGN.sub(" squared ", tidy(text)))
    text = re.sub(rf"(?<=[\dx])-(?=[{LETTERS}])", " ", text)  # 5-এর
    said = f" {' '.join(piece for piece in _PIECES.findall(text) if piece not in _IGNORED)} "
    rest = _COMPARES.sub(" ", said)
    compares = rest != said
    said, rest = rest, _POWERS.sub(" ", rest)
    powers = rest != said
    rest = _OTHER_LETTERS.sub(" x ", rest)
    if not compares and not powers:
        return bool(parse(rest))  # a letter alone is only maths in a whole equation
    try:
        items = _to_items(rest)
    except _Unclear:
        return False
    return bool(items) and not (compares and "=" in items)  # "5 less than x is 12" is not an inequality


def maths_in(text: str) -> list[str]:
    """The numbers, signs and x in any sentence, without the other words. It says nothing about the meaning."""
    text = re.sub(r"[,.;।](?=\s|$)", " then ", text)  # "twelve, three x" is two numbers
    try:
        return [item for item in _join_numbers(_to_items(text, every_word=False)) if item != ","]
    except _Unclear:
        return []


def _spaced(text: str) -> str:
    text = re.sub(r"(?<=[a-zX])(?=[A-Z])", " ", text)  # Saaras sometimes writes "XEquals" or "oneClose bracket"
    text = tidy(text).translate(_SAME_SIGN)
    text = re.sub(rf"(?<=[a-z{LETTERS}])-(?=[a-z{LETTERS}]{{2}}|[{LETTERS}])", " ", text)  # twenty-four, x-la
    text = re.sub(rf"(?<=\d)-(?=(?:{_CASES})(?![{LETTERS}]))", " ", text)  # 5-ஐ is not a minus
    return _COMMAS.sub(lambda number: number[0].replace(",", ""), text)


def _to_items(text: str, every_word: bool = True) -> list[str | int]:
    """Turn text into signs, "x" and numbers. An unknown word means we are not sure, unless every_word is False."""
    text = _spaced(text)
    if re.search(r"\d,\d|(?<!\d)\.\d|\.\d+\.\d", text):
        raise _Unclear  # 2,5 or 1.2.3
    pieces = [p for p in _PIECES.findall(text) if p not in _IGNORED]
    line = f" {' '.join(pieces)} "
    for phrase, sign in _WHOLE.items():
        line = line.replace(f" {phrase} ", f" {sign} ")
    for phrase, sign in PHRASES.items():
        line = line.replace(f" {phrase} ", f" {sign} ")

    pieces = line.split()
    while pieces and pieces[0] in STARTERS:
        pieces.pop(0)
    while pieces and pieces[-1] in ENDINGS:
        pieces.pop()

    items: list[str | int] = []
    for piece in _with_fractions(pieces):
        if piece.replace(".", "", 1).isdecimal():  # digits are already a finished number
            whole, point, after = piece.partition(".")
            after_point = items[-1:] == ["."]  # "2 point 05": the 0 counts
            items.append(f"#{_digits(whole) if after_point else int(whole)}{point}{_digits(after)}")
        elif WORDS.get(piece) == "after" and items and items[-1] in VERBS:
            continue  # जोड़ने पर, जोड़ें तो
        elif piece in WORDS:
            items.append(WORDS[piece])
        elif piece in "+-*/=()%" or piece in ("from", "at"):
            items.append(piece)
        elif piece[0] == "@" and len(piece) > 1:
            items.append(WHOLE_OF if piece == "@whole_of" else piece[1:])
        elif piece == "and" and items and items[-1] == 100:
            continue  # one hundred and five
        elif every_word:
            raise _Unclear
        else:
            items.append(",")  # numbers on both sides of this word are never joined
    return items


def _whole_of(items: list[str]) -> list[str]:
    """"The whole of x plus 1, by 2", as we say it ourselves: put brackets around one plus or minus, up to "by", "into" or the end."""
    if WHOLE_OF not in items:
        return items
    start = items.index(WHOLE_OF)
    end = next((i for i in range(start + 1, len(items)) if items[i] in ("*", "/", "=", WHOLE_OF)), len(items))
    inside = items[start + 1:end]
    if sum(item in ("+", "-") for item in inside[1:]) != 1 or {"(", ")", "whole", "of"} & {*inside} or items[end:end + 1] == [WHOLE_OF]:
        raise _Unclear  # "the whole of x plus 1 plus 2": where does it end?
    return [*items[:start], "(", *inside, ")", *_whole_of(items[end:])]


def _with_fractions(pieces: list[str]) -> list[str]:
    """one, third becomes 1/3 in one piece, so "x plus one third" has one meaning. "Third" alone is not a number, but "half" is."""
    joined: list[str] = []
    for piece in pieces:
        before, bottom = joined[-1] if joined else "", PARTS.get(piece)
        top = _whole_number(before)
        if piece == "of" and before.startswith("@#"):
            joined.append("@*")  # half of x
        elif bottom is None:
            joined.append(piece)
        elif piece == "half" and (joined[-1:] == ["and"] or joined[-2:] == ["and", "a"]):
            joined[-1 if before == "and" else -2:] = ["point", "5"]  # two and a half
        elif top is not None:
            joined[-1] = f"@#{top}/{bottom}"
        elif before == "a":
            joined[-1] = f"@#1/{bottom}"
        else:
            joined.append("@#1/2" if piece == "half" else piece)
    return joined


def _whole_number(piece: str) -> int | None:
    value = int(piece) if piece.isdecimal() else WORDS.get(piece)
    return value if isinstance(value, int) else None


def _digits(text: str) -> str:
    return "".join(str(int(digit)) for digit in text)  # also from ५ to 5


def _join_numbers(items: list[str | int]) -> list[str]:
    """Join number words: twenty, four becomes 24, and two, point, five becomes 2.5. Two separate numbers side by side are not joined."""
    joined: list[str] = []
    i = 0
    while i < len(items):
        if items[i] == ".":
            digits, i = _after_point(items, i + 1)
            joined.append(f"{joined.pop() if joined and joined[-1].isdecimal() else 0}.{digits}")
            continue
        if not isinstance(items[i], int):
            joined.append(str(items[i]).removeprefix("#"))
            i += 1
            continue
        words = []
        while i < len(items) and isinstance(items[i], int):
            words.append(items[i])
            i += 1
        joined.append(str(_number_value(words)))
    return joined


def _after_point(items: list[str | int], i: int) -> tuple[str, int]:
    """The digits after "point": "two five", "twenty five" or "05"."""
    start = i
    while i < len(items) and (isinstance(items[i], int) or items[i][0] == "#"):
        i += 1
    said = items[start:i]
    if said and all(isinstance(item, int) for item in said):
        if all(item < 10 for item in said):
            return "".join(map(str, said)), i
        if 100 not in said:
            return str(_number_value(said)), i
    digits = [str(item).removeprefix("#") for item in said]
    if len(digits) == 1 and digits[0].isdecimal() and not isinstance(said[0], int):
        return digits[0], i
    if digits and all(len(digit) == 1 for digit in digits):
        return "".join(digits), i
    raise _Unclear


def _percents(items: list[str]) -> list[str]:
    """15, % becomes 15%. "200's 15%", the order in most Indian languages, becomes 15% of 200."""
    joined: list[str] = []
    for item in items:
        if item != "%":
            joined.append(item)
        elif joined and _NUMBER.fullmatch(joined[-1]):
            joined[-1] += "%"
        else:
            raise _Unclear
    cases = ("its", "at") if any(verb in items for verb in VERBS) else ("its", "at", "with")
    for i in range(1, len(joined) - 1):
        if joined[i] in cases and _PERCENT.fullmatch(joined[i + 1]):
            if not _NUMBER.fullmatch(joined[i - 1]) or joined[i - 2:i - 1] not in ([], ["+"], ["-"], ["="]):
                raise _Unclear
            joined[i - 1:i + 2] = [joined[i + 1], "of", joined[i - 1]]
    return joined


def _number_value(words: list[int]) -> int:
    hundreds = 0
    if 100 in words:
        place = words.index(100)
        before, words = words[:place], words[place + 1:]
        if len(before) > 1 or (before and not 1 <= before[0] <= 9):
            raise _Unclear
        hundreds = 100 * (before[0] if before else 1)
        if not words:
            return hundreds
    if len(words) == 1 and words[0] < 100:
        return hundreds + words[0]
    if len(words) == 2 and words[0] in range(20, 100, 10) and 1 <= words[1] <= 9:
        return hundreds + words[0] + words[1]
    raise _Unclear  # "two five" could be 25 or a mistake


def _spoken_order(items: list[str]) -> list[str]:
    """Rewrite Indian word order as maths: "A kooda B koottina C" becomes A + B = C, and so on for - * and /."""
    result: list[str] = []
    waiting = None  # the word that must finish the pair
    amount: list[str] = []  # what is being added or taken away
    implied_equals = "=" not in items
    for i, item in enumerate(items):
        if item in ("from", "with") and waiting in ("divided", "multiplied"):
            item = "using"  # "by 2" is the same word as "from 2" in Hindi and Kannada, and as "with 2" in Odia
        if item == "at":
            if items[i + 1:i + 2] != ["from"]:
                raise _Unclear
        elif item == "object":
            if waiting in ("added", "taken"):
                continue  # "x-ஓட 5-ஐ கூட்டினா": the 5 is what we add
            if waiting:
                raise _Unclear
            waiting, amount = next((word for word in items[i:] if word in ("divided", "multiplied")), None), []
            if not waiting:
                raise _Unclear
            result.append("/" if waiting == "divided" else "*")
        elif item == "using":
            if items[i + 1:i + 2] != [waiting] or waiting not in ("divided", "multiplied"):
                raise _Unclear
        elif item in ("with", "from"):
            if waiting or not result or result[-1] == "=":  # "from 5 taken, 10": the first part was not heard
                raise _Unclear
            waiting, amount = ("added" if item == "with" else "taken"), []
            result.append("+" if item == "with" else "-")
        elif item in VERBS:
            if item in ("divided", "multiplied") and items[i - 1] not in ("using", "from", "with"):
                raise _Unclear
            if item != waiting or any(sign in amount for sign in ("+", "-", "=")):
                raise _Unclear
            waiting = None
            following = items[i + 1:i + 2]
            if implied_equals:
                result.append("=")
            elif following != ["="] and following:
                raise _Unclear
        else:
            amount.append(item)
            result.append(item)
    if waiting:
        raise _Unclear
    return result


def _readings(items: list[str]) -> list[str]:
    """Every way to read one side, as maths text. Stops once there are too many to ask about."""
    return _group(_simplify(items))


def _simplify(items: list[str]) -> list[str]:
    """Check the order of the pieces, read brackets, and wrap a minus that follows another sign."""
    simple: list[str] = []
    i = 0
    while i < len(items):
        item = items[i]
        before = simple[-1] if simple else None
        needs_value = before is None or before in ("+", "-", "*", "/", "of")
        if item == "(":
            end = _closing_bracket(items, i)
            inside = _readings(items[i + 1:end])
            if len(inside) != 1:
                raise _Unclear  # unclear inside a bracket: ask for the line again
            if not needs_value and before == "x":
                raise _Unclear
            simple.append(f"({inside[0]})")
            i = end
        elif item == "-" and needs_value and before is not None:
            following = items[i + 1:i + 2]
            if not following or not (_NUMBER.fullmatch(following[0]) or _PERCENT.fullmatch(following[0]) or following[0] == "x"):
                raise _Unclear
            simple.append(f"(-{following[0]})")
            i += 1
        elif item == "whole":
            if needs_value or items[i + 1:i + 2] not in (["/"], ["*"]):
                raise _Unclear
            simple.append("whole")
            simple.append(items[i + 1])
            i += 1
        elif item == "of":
            if before is None or not _PERCENT.fullmatch(before):
                raise _Unclear
            simple.append(item)
        elif item in ("+", "-", "*", "/"):
            if needs_value and not (item == "-" and before is None):
                raise _Unclear
            simple.append(item)
        elif needs_value or (item == "x" and before != "x"):
            simple.append(item)
        else:
            raise _Unclear  # two values side by side
        i += 1
    if not simple or simple[-1] in ("+", "-", "*", "/", "of"):
        raise _Unclear
    _check_percents(simple)
    return simple


def _check_percents(items: list[str]) -> None:
    """"200 plus 10%" can mean 10% of the 200, or 10/100. We can't tell, so we never take it. "10% + 5%" is clear."""
    parts: list[list[str]] = [[]]
    for item in items:
        if item in ("+", "-"):
            parts.append([])
        else:
            parts[-1].append(item)
    alone = [any(item.strip("(-)").endswith("%") and not {*part[max(i - 1, 0):i], *part[i + 1:i + 2]} & {"of", "*"}
                 for i, item in enumerate(part)) for part in parts if part]
    if any(alone) and not all(alone):
        raise _Unclear


def _closing_bracket(items: list[str], start: int) -> int:
    depth = 0
    for i in range(start, len(items)):
        depth += {"(": 1, ")": -1}.get(items[i], 0)
        if depth == 0:
            return i
    raise _Unclear


def _group(items: list[str]) -> list[str]:
    """Find the readings. "by" and "into" next to a plus or minus can cover one part or the whole."""
    if "whole" in items:  # "whole by" always covers everything before it
        i = items.index("whole")
        return _all(_group([f"({left})", *items[i + 1:]]) for left in _group(items[:i]))

    def sources():
        for i, item in enumerate(items):
            if item not in ("*", "/", "of"):
                continue
            if item != "of" and _has_plus_or_minus(items[:i]) and not (item == "/" and _follows_a_fraction(items[:i])):
                for left in _group(items[:i]):
                    yield _group([f"({left})", *items[i:]])
            if item != "/" and _has_plus_or_minus(items[i + 1:]):
                for right in _group(items[i + 1:]):
                    yield _group([*items[:i + 1], f"({right})"])
        yield [_write(items)]

    return _all(sources())


def _has_plus_or_minus(items: list[str]) -> bool:
    return any(item in ("+", "-") for item in items[1:])  # a minus at the start is just a sign


def _follows_a_fraction(before: list[str]) -> bool:
    """In "x by 2 minus 1 by 5", the 1 comes after a finished fraction, so it starts a new one."""
    signs = [i for i, item in enumerate(before) if i and item in ("+", "-")]
    start = signs[-2] + 1 if len(signs) > 1 else 0
    return "/" in before[start:signs[-1]]


def _all(groups) -> list[str]:
    """Collect different readings, and stop as soon as there are more than we can ask about."""
    found: list[str] = []
    for group in groups:
        for reading in group:
            if reading not in found:
                found.append(reading)
        if len(found) > MAX_MEANINGS:
            break
    return found


def _write(items: list[str]) -> str:
    """Join the pieces as maths text, writing 2*x as 2x and 2*(x+3) as 2(x+3)."""
    text = ""
    for i, item in enumerate(items):
        if item == "*" and _NUMBER.fullmatch(items[i - 1]) and items[i - 2:i - 1] != ["/"] \
                and items[i + 1][0] in "x(" and not items[i + 1].startswith("(-"):
            continue
        if _FRACTION.fullmatch(item) and (items[i - 1:i] not in ([], ["+"], ["-"]) or items[i + 1:i + 2] not in ([], ["+"], ["-"])):
            item = f"({item})"  # one third times x, or 6 divided by one third
        text += "*" if item == "of" else item
    return text


# ---------------------------------------------------------------- numbers in any sentence

# A number next to these is not what they added, took away, multiplied or divided by
_BEFORE_ANOTHER = set("from to got get gets getting gives gave leaves becomes became line லைன் வரி vari".split()) | {
    tidy(word) for language in MORE.values() for word in language.COMMANDS["line"].split()}  # "got 10", "from 15", "line 2"
_AFTER_ANOTHER = tuple(tidy(start) for start in "வந் வரு கிடை vand varu kedai".split())  # 10 வந்துச்சு
_SIDES = tuple(tidy(start) for start in " ".join(["side பக்க சைடு pakka", *(language.COMMANDS["side"] for language in MORE.values())]).split())
_NTH = {"st", "nd", "rd", "th", "வது", "ஆவது"} | {tidy(end) for language in MORE.values() for end in language.ORDINAL_ENDINGS.split()}
_NOT_A_ONE = set("this that the last each other which another no".split())  # "this one"
# அஞ்சு with an ending: அஞ்சை is "the 5", and அஞ்சால is "by 5"
_TAMIL_CASES = {word[:-1] + end: value for value, words in NUMBERS.items() for word in words.split() if word.endswith("ு") for end in ("ை", "ால", "ால்")}


def numbers_in(text: str, fractions: bool) -> set[tuple[Fraction, Fraction]]:
    """The numbers a student says while explaining a step, as (how many x, plain number). Other words can be anything.

    With fractions, "1 by 2" is one number. Without, it is 1 and 2, because "10 divided by 2" sounds the same.
    """
    pieces = [piece for piece in _PIECES.findall(_spaced(text)) if piece not in _IGNORED]
    items = [f"#{piece}" if _NUMBER.fullmatch(piece) else _TAMIL_CASES.get(piece, WORDS.get(piece, _SIGN_OF.get(piece))) for piece in pieces]
    found, i = set(), 0
    while i < len(items):
        start, (value, i) = i, _number_at(items, i)
        if value is None:
            i += 1
            continue
        if fractions and items[i:i + 1] == ["/"]:
            below, end = _number_at(items, i + 1)
            if below:
                value, i = value / below, end
        if i < len(pieces) and pieces[i] in PARTS:  # one third
            value, i = value / PARTS[pieces[i]], i + 1
        elif pieces[i:i + 2] == ["and", "half"] or pieces[i:i + 3] == ["and", "a", "half"]:
            value, i = value + Fraction(1, 2), pieces.index("half", i) + 1
        if items[i:i + 1] == ["%"]:
            value, i = value / 100, i + 1
        before, after = pieces[start - 1] if start else "", pieces[i] if i < len(pieces) else ""
        if (before in _BEFORE_ANOTHER or (start and items[start - 1] == "=" and before != "is") or after.startswith(_AFTER_ANOTHER) or after in _NTH
                or (value in (1, 2) and after.startswith(_SIDES)) or (pieces[start] == "one" and before in _NOT_A_ONE)):
            continue
        times_x = i + (items[i:i + 1] in (["*"], ["of"]))  # 15 percent of x
        if items[times_x:times_x + 1] == ["x"]:
            found.add((value, Fraction(0)))
            i = times_x + 1
        else:
            found.add((Fraction(0), value))
    return found


_SIGN_OF = {sign: sign for sign in "+-*/=%"}


def _number_at(items: list, i: int) -> tuple[Fraction | None, int]:
    """The number that starts here, and where it ends: 5, "twenty four" or "two point five"."""
    end, point = i, False
    while end < len(items) and items[end] is not None:
        if items[end] == "." and not point:
            point = True
        elif not (isinstance(items[end], int) and (point or isinstance(items[i], int))) and not (str(items[end])[0] == "#" and (point or end == i)):
            break  # digits are already a finished number
        end += 1
    try:
        return Fraction(_join_numbers(items[i:end])[0]), end
    except (_Unclear, IndexError):  # not a number, or "five two", which may be two numbers
        return (Fraction(str(items[i]).removeprefix("#")), i + 1) if end > i and items[i] != "." else (None, i)


# ---------------------------------------------------------------- stored meanings

Tree = Fraction | str | tuple


class Percent(Fraction):
    """15% counts as 15/100, and is said as "15 percent"."""


def read_side(text: str) -> Tree:
    """Read one side of a stored meaning in normal maths order, or raise ValueError.

    Returns a number, "x", or a sign with its parts: "2x+5" gives ("+", ("*", 2, "x"), 5).
    A minus at the start gives ("-", part).
    """
    if not isinstance(text, str) or not 0 < len(text) <= MAX_LENGTH:
        raise ValueError("not a stored equation side")
    if not re.fullmatch(r"[0-9.x+\-*/()%]+", text):
        raise ValueError("unexpected character")
    pieces = re.findall(r"\d+(?:\.\d+)?|\D", text)
    tree, end = _read_sum(pieces, 0)
    if end != len(pieces):
        raise ValueError("unexpected piece")
    return tree


def _read_sum(pieces: list[str], i: int) -> tuple[Tree, int]:
    negative = pieces[i:i + 1] == ["-"]
    tree, i = _read_product(pieces, i + negative)
    if negative:
        tree = ("-", tree)
    while i < len(pieces) and pieces[i] in "+-":
        sign = pieces[i]
        right, i = _read_product(pieces, i + 1)
        tree = (sign, tree, right)
    return tree, i


def _read_product(pieces: list[str], i: int) -> tuple[Tree, int]:
    tree, i = _read_value(pieces, i)
    while i < len(pieces):
        if pieces[i] in "*/":
            sign, i = pieces[i], i + 1
        elif pieces[i] in "x(" and pieces[i - 1] not in ("x", "%"):
            sign = "*"  # 2x means 2 times x
        else:
            break
        right, i = _read_value(pieces, i)
        tree = (sign, tree, right)
    return tree, i


def _read_value(pieces: list[str], i: int) -> tuple[Tree, int]:
    piece = pieces[i] if i < len(pieces) else ""
    if _NUMBER.fullmatch(piece):
        if pieces[i + 1:i + 2] == ["%"]:
            return Percent(Fraction(piece) / 100), i + 2
        return Fraction(piece), i + 1
    if piece == "x":
        return "x", i + 1
    if piece == "(":
        tree, i = _read_sum(pieces, i + 1)
        if pieces[i:i + 1] != [")"]:
            raise ValueError("bracket not closed")
        return tree, i + 1
    raise ValueError("a number or x is missing")
