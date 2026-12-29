"""Word problems: "five more than twice a number is 15". The student turns the story into an equation, and we check that it fits.

Our own rules read the story, never an AI. When they can't read all of it, we say so. We never say the equation.
One story is a set of readings. Each reading has the values that make the story true: (5,), or (15, 10) for two people.
Stories in Tamil are read in tamil_stories.py.
"""

import re
from fractions import Fraction
from functools import cache

from kannakku import tamil_stories
from kannakku.parser import WORDS, _number_value, _Unclear

MAX_STORY = 200  # characters, like every spoken line
QUESTIONS = (  # from easy to harder. tests/test_stories.py reads every one of them
    "Five more than a number is 12. What is the number?",
    "Three times a number is 27. What is the number?",
    "Five more than twice a number is 15. What is the number?",
    "4 less than 3 times a number is 11. What is the number?",
    "I think of a number. I double it and add 7. I get 19. What is my number?",
    "The sum of two numbers is 20, and their difference is 4. What are the numbers?",
    "Ravi is 5 years older than Meena. Together they are 25. How old is each of them?",
    "The sum of two consecutive numbers is 31. What are the numbers?",
    "Asha has twice as many pens as Kumar. Together they have 18 pens. How many pens does each of them have?",
    "Half of a number, plus 3, is 8. What is the number?",
)

_N = r"\d+(?:\.\d+)?"
_UNKNOWN = r"(?:a|the|my|some|that|this|same|certain|unknown|which|what|one|the same|the unknown|an unknown|a certain) number"
_MANY = {"half": Fraction(1, 2), "one half": Fraction(1, 2), "a third": Fraction(1, 3), "one third": Fraction(1, 3), "a quarter": Fraction(1, 4), "one quarter": Fraction(1, 4),
         "one fourth": Fraction(1, 4), "a fourth": Fraction(1, 4), "twice": 2, "double": 2, "thrice": 3, "triple": 3}
_JOINS = {  # A word B. True: the second one comes first, so "5 less than x" is x - 5
    "more than": ("+", True), "greater than": ("+", True), "less than": ("-", True), "fewer than": ("-", True), "added to": ("+", True), "subtracted from": ("-", True), "taken from": ("-", True),
    "taken away from": ("-", True), "plus": ("+", False), "minus": ("-", False), "increased by": ("+", False), "decreased by": ("-", False), "reduced by": ("-", False), "times": ("*", False),
    "multiplied by": ("*", False), "divided by": ("/", False)}
_PAIRS = (("the sum of", "+"), ("sum of", "+"), ("the difference between", "-"), ("the difference of", "-"), ("difference between", "-"), ("the product of", "*"), ("product of", "*"))
_IS = "is equal to|is the same as|equals|gives|makes|becomes|leaves|will be|was|is"
_RESULT = re.compile(r"[ ,.]+(?:then )?(?:(?:the|my) (?:result|answer|total)|it|this|that|you|we|i)? ?(?:is now|is|becomes|gives|get|got|have|equals)(?: to)? (?=(?:%s)$)" % _N)
_ASKS = re.compile(r"[ ,.]*(?:(?:and|then|so|can you|please) )*(?:find|what|which|how (?:old|many|much)|who|write|form|solve|work out|calculate)\b[^.]*$")
_OPENS = re.compile(r"^(?:(?:ok|okay|so|now|hi|please|here is|here s|this is|my|the|a|an|new|next) )*(?:word problem|story|question|problem|sum(?! of))(?: is)?[ ,.:]+")
_REFUSED = re.compile(r"\b(?:ago|after|before|hence|later|next year|last year|not|percent|area|speed|hours?|each other|average|remaining|left over|gave|gives away)\b|%")
_MORE = "more|older|taller|longer|heavier|greater|bigger|larger|higher|costlier"
_LESS = "less|fewer|younger|shorter|lighter|smaller|lower|cheaper"
_TWO = r"(?:the |these |those )?(?:2|two) (?:[a-z]+ )?numbers"
_COMPARES = re.compile(rf"\b(?P<one>[a-z]+(?: [a-z]+)?) (?:is|has|costs?|weighs?|got|scored|have) (?P<by>{_N}) (?:[a-z]+ )?(?P<how>{_MORE}|{_LESS})(?: [a-z]+){{0,2}} than (?P<other>(?:the |a |an |his |her |their )?[a-z]+)\b")
_TIMES_AS = re.compile(rf"\b(?P<one>[a-z]+(?: [a-z]+)?) (?:is|has|costs?|weighs?|got|scored|have) (?P<by>twice|thrice|double|triple|half|{_N} times)(?: as [a-z]+(?: [a-z]+)? as)? (?P<other>(?:the |a |an |his |her |their )?[a-z]+)\b(?: s age)?")
_TOTAL = re.compile(rf"\b(?:the )?(?:sum|total|total age|total cost) of (?:{_TWO}|their ages|both(?: numbers| ages)?|the ages|them) (?:is|are|was) (?P<a>{_N})|"
                    rf"\b(?:together|altogether|in total|in all) ?,? ?(?:they|both)? ?(?:are|have|has|is|cost|weigh|make|scored|got) (?P<b>{_N})(?: years?(?: old)?| [a-z]+)?|"
                    rf"\b(?:they|both|both of them) (?:are|have|cost|weigh|make|scored|got) (?P<c>{_N})(?: [a-z]+){{0,2}} (?:together|altogether|in total|in all)|"
                    rf"\b(?:their ages|{_TWO}|they|their numbers) add(?:s)? up to (?P<d>{_N})|\b(?:their|the) (?:sum|total|total age|total cost) is (?P<e>{_N})")
_APART = re.compile(rf"\b(?:their|the) difference(?: (?:of|between) (?:{_TWO}|them|their ages))? is (?P<a>{_N})|\b(?:they|{_TWO}) differ by (?P<b>{_N})")
_IN_A_ROW = re.compile(rf"\b(?:the )?sum of (?P<n>2|3|two|three) consecutive (?P<kind>even |odd )?(?:natural |whole )?(?:numbers|integers) is (?P<total>{_N})$")
_COST = re.compile(rf"^(?P<n>{_N}) (?P<what>[a-z]+?)s cost (?:rs |rupees )?(?P<total>{_N})(?: rupees| rs)?$")
_SQUARE = re.compile(rf"^(?:the )?perimeter of (?:a|the) square is (?P<total>{_N})(?: [a-z]+)?$")
_STEP = re.compile(rf"(?P<double>double it|multiply it by 2)|(?P<triple>triple it)|(?P<halve>halve it|half it)|(?:multiply(?: it)? by|times) (?P<times>{_N})|divide(?: it)? by (?P<by>{_N})|(?:add|plus) (?P<plus>{_N})(?: to it)?|"
                   rf"(?:subtract|take away|minus|take) (?P<minus>{_N})(?: from it| away)?")
_THINK = re.compile(r"^(?:i|you|we) (?:am thinking|m thinking|think|thought|take|took) of a number |^(?:think of|take|choose|pick) a number ")
_LOOKS_LIKE_ONE = re.compile(r"\b(?:a|the|two|2|certain|consecutive) (?:[a-z]+ )?numbers?\b|\bthink of\b|\b(?:together|altogether|older|younger|cost|costs|how (?:many|much|old)|their|perimeter|twice|thrice|times as)\b")


def _digits(text: str) -> str:
    """Lower case, with 21 for "twenty one". A dot stays, because it can end a sentence. "one" stays a word unless it is a number for sure."""
    pieces = re.findall(r"\d+\.\d+|\d+|[a-z]+|[.,%]", text.lower().replace("'s", " s").replace("’s", " s"))
    made, at = [], 0
    while at < len(pieces):
        end = at
        while end < len(pieces) and pieces[end].isalpha() and isinstance(WORDS.get(pieces[end]), int):
            end += 1
        alone = end == at + 1 and pieces[at] == "one" and pieces[end:end + 1] not in (["more"], ["less"])
        if end == at or alone:
            made.append(pieces[at])
            at += 1
            continue
        made.append(str(_number_value([WORDS[piece] for piece in pieces[at:end]])))
        at = end
    return re.sub(r"\b([a-z]+) s age\b", r"\1", re.sub(r" (?=[.,%])", "", " ".join(made)))  # "Arun's age is twice Bala's age"


@cache
def _amounts(text: str) -> frozenset[tuple[Fraction, Fraction]]:
    """Every way to read these words as "a x + b". More than one when the words are not clear, such as "twice a number plus 3"."""
    text = text.strip(" ,.")
    if re.fullmatch(_UNKNOWN, text):
        return frozenset({(Fraction(1), Fraction(0))})
    if re.fullmatch(_N, text):
        return frozenset({(Fraction(0), Fraction(text))})
    found = set()
    for words, by in _MANY.items():
        if text.startswith(words + " ") and ", " not in text:  # "half of a number, plus 3" is not half of all of it
            found |= {(a * by, b * by) for a, b in _amounts(re.sub("^of ", "", text[len(words) + 1:]))}
    for words, sign in _PAIRS:
        if text.startswith(words + " "):
            rest = text[len(words) + 1:]
            for cut in re.finditer(" and ", rest):
                found |= _join(sign, _amounts(rest[:cut.start()]), _amounts(rest[cut.end():]))
    if order := re.fullmatch(r"(?:you |i |we )?(add|subtract|multiply|divide) (.+) (to|from|by) (.+)", text):
        word, one, link, other = order.groups()
        if link == {"add": "to", "subtract": "from"}.get(word, "by"):
            one, other = (one, other) if word in ("multiply", "divide") else (other, one)
            found |= _join({"add": "+", "subtract": "-", "multiply": "*", "divide": "/"}[word], _amounts(one), _amounts(other))
    for words, (sign, turned) in _JOINS.items():
        for cut in re.finditer(rf",? {words} ", text):
            one, other = text[:cut.start()], text[cut.end():]
            if words == "times" and not (re.fullmatch(_N, one) or re.fullmatch(_N, other)):  # "4 less than 3 times a number" is not 4 less than 3, times a number
                continue
            found |= _join(sign, *map(_amounts, (other, one) if turned else (one, other)))
    return frozenset(found)


def _join(sign: str, ones: frozenset, others: frozenset) -> set:
    made = set()
    for a, b in ones:
        for c, d in others:
            if sign in "+-":
                by = 1 if sign == "+" else -1
                made.add((a + by * c, b + by * d))
            elif sign == "*" and not (a and c):
                made.add((a * d + b * c, b * d))
            elif sign == "/" and not c and d:
                made.add((a / d, b / d))
    return made


def _one_number(text: str) -> set[tuple[Fraction, ...]]:
    """"Five more than twice a number is 15", "when 4 is taken from a number, the result is 9"."""
    text = re.sub(r"\bis (?=(?:added|subtracted|taken|increased|decreased|reduced|multiplied|divided)\b)", "", text)
    text = re.sub(r"^(?:if|when|suppose) (?:you |i |we )?", "", text)
    text = _RESULT.sub(" is ", text)
    found = set()
    for cut in re.finditer(rf",? (?:{_IS}) ", text):
        for a, b in _amounts(text[:cut.start()]):
            for c, d in _amounts(text[cut.end():]):
                if a != c:
                    found.add(((d - b) / (a - c),))
    return found


def _thought_of(text: str) -> set[tuple[Fraction, ...]]:
    """"I think of a number. I double it and add 5. I get 15."."""
    start = _THINK.match(re.sub(r"[,.]", " ", text).replace("  ", " "))
    if not start:
        return set()
    text = re.sub(r"[,.]", " ", text).replace("  ", " ")[start.end():]
    pieces = re.split(r"\b(?:(?:the|my) (?:result|answer)|it|now it|i|you) (?:is|becomes|get|got) (?:now )?(?=\d)", text)
    if len(pieces) != 2 or not re.fullmatch(_N, pieces[1].strip()):
        return set()
    a, b, end = Fraction(1), Fraction(0), 0
    steps = re.sub(r"\b(?:i|you|and|then|if|when)\b", " ", pieces[0])
    for step in _STEP.finditer(steps):
        if steps[end:step.start()].strip():
            return set()
        end = step.end()
        kind = step.lastgroup
        value = Fraction(step[kind]) if step[kind][0].isdigit() else {"double": Fraction(2), "triple": Fraction(3), "halve": Fraction(1, 2)}[kind]
        if kind in ("plus", "minus"):
            b += value if kind == "plus" else -value
        else:
            value = 1 / value if kind == "by" and value else value
            a, b = a * value, b * value
    return {((Fraction(pieces[1].strip()) - b) / a,)} if a and end and not steps[end:].strip() else set()


def _two_numbers(text: str) -> set[tuple[Fraction, ...]]:
    """Two people, things or numbers: a sum, and how they compare."""
    parts = {"total": _TOTAL.search(text), "apart": _APART.search(text), "more": _COMPARES.search(text), "times": _TIMES_AS.search(text)}
    parts = {name: part for name, part in parts.items() if part}
    if len(parts) != 2:
        return set()
    rest = text
    for part in parts.values():
        rest = rest.replace(part[0], " ")
    if re.search(r"\d|\b(?:twice|thrice|half|double|triple|third)\b", rest.replace("2 numbers", "")):  # we did not use all of it
        return set()
    amount = {name: next(Fraction(value) for value in part.groupdict().values() if value and re.fullmatch(_N, value)) for name, part in parts.items() if name != "times"}
    if "times" in parts:
        by = parts["times"]["by"]
        times = {"twice": Fraction(2), "double": Fraction(2), "thrice": Fraction(3), "triple": Fraction(3), "half": Fraction(1, 2)}.get(by) or Fraction(by.split()[0])
        if times == 1:
            return set()
        if "total" in amount and times != -1:
            small = amount["total"] / (times + 1)
        elif "apart" in amount or "more" in amount:
            small = abs(amount.get("apart", amount.get("more")) / (times - 1))
        return {(small * times, small)}
    apart = amount.get("apart", amount.get("more"))
    if "total" not in amount:
        return set()
    big, small = (amount["total"] + apart) / 2, (amount["total"] - apart) / 2
    turned = "more" in parts and re.fullmatch(_LESS, parts["more"]["how"])
    return {(small, big) if turned else (big, small)}


def _in_a_row(text: str) -> set[tuple[Fraction, ...]]:
    found = _IN_A_ROW.search(text)
    if not found or text[:found.start()].strip():
        return set()
    many, gap = {"2": 2, "two": 2, "3": 3, "three": 3}[found["n"]], 2 if found["kind"] else 1
    first = (Fraction(found["total"]) - gap * many * (many - 1) // 2) / many
    return {tuple(first + gap * at for at in range(many))} if first.denominator == 1 else set()


@cache
def read(story: str) -> frozenset[tuple[Fraction, ...]]:
    """The values that make the story true, for each way to read it. Empty if we can't read all of it."""
    if not isinstance(story, str) or len(story) > MAX_STORY:
        return frozenset()
    if tamil_stories.IS_TAMIL.search(story):
        return tamil_stories.read(story)
    text = say_digits(story)
    text = _OPENS.sub("", text).strip(" ,.")
    text = _ASKS.sub("", text).strip(" ,.") or text
    text = re.sub(r"^(?:if|suppose|let) (?=.*\b(?:sum|total|together|difference) )", "", text)
    if _REFUSED.search(text):
        return frozenset()
    text = re.sub(r"\b(bigger|larger|greater|smaller|one|first|second) of (?:the )?2 numbers", r"\1", text)
    flat = re.sub(r" +", " ", re.sub(r"[,.](?!\d)", " ", text))
    if cost := _COST.match(flat):
        return frozenset({(Fraction(cost["total"]) / Fraction(cost["n"]),)}) if Fraction(cost["n"]) else frozenset()
    if square := _SQUARE.match(flat):
        return frozenset({(Fraction(square["total"]) / 4,)})
    found = _in_a_row(flat) or _two_numbers(flat) or _thought_of(text) or _one_number(text)
    return frozenset(found) if len(found) < 4 else frozenset()


def say_digits(text: str) -> str:
    """The words with numbers as digits, or "" when a number is not clear, such as "two five"."""
    try:
        return _digits(text)
    except _Unclear:
        return ""


def names_in(story: str) -> tuple[str, ...]:
    """The two people or things, in the order of the values. Empty when the story has only numbers."""
    text = re.sub(r"[,.]", "", say_digits(story))
    pair = _COMPARES.search(text) or _TIMES_AS.search(text)
    names = [pair[side].split()[-1] for side in ("one", "other")] if pair else []
    return tuple(names) if names and not {*names} & {"one", "number", "other", "numbers", "it", "bigger", "smaller", "larger", "first", "second"} else ()


def looks_like_one(text: str) -> bool:
    """A story that we may not be able to read. It has numbers and the words of a story, and no equation."""
    text = say_digits(text)
    return len(text.split()) > 6 and bool(re.search(r"\d", text) and _LOOKS_LIKE_ONE.search(text)) and "=" not in text
