"""Several steps said in one go: "2x plus 5 equals 15, then 2x equals 10, then x equals 5".

Sarvam Dictate only tells us where one step ends. We store the words that Saaras heard, read by our own parser,
and only if both mean the same equation. So Dictate can't change a line, add one or mend a mistake.
"""

import re
from copy import deepcopy

from kannakku import letters
from kannakku.everyday import SOLVING
from kannakku.notebook import take_turn
from kannakku.parser import ENDINGS, VERBS, maths_in, parse
from kannakku.replies import reply

MAX_STEPS = 10  # more would not fit in a clip of 30 seconds
# How a working may begin. The parser reads only the equation after it
_OPENING = re.compile(r"\s*(?:(?:(?:hi|hello|hey|ok|okay|so|now)[\s,:]+)*(?P<question>(?:my|the) question is|" + SOLVING + r"|solve)|first(?:ly)?|(?:(?:ok|okay|so|now|please)[\s,:]+)*(?:add|write)|(?:ok|okay)[\s,:]+so)\b[\s,:]*", re.IGNORECASE)
# Typed steps need no Dictate: they have a comma, a full stop or a "then" between them. 2.5 and 1,000 are numbers
_BETWEEN = re.compile(r"[,;](?!\d)|[.।](?=\s|$)|\b(?:then|so|next|therefore)\b", re.IGNORECASE)
_CLOSES = {")", "close", "bracket", *ENDINGS}  # these belong to the step before them


def has_steps(heard: str, notebook: dict) -> bool:
    """Did they say more than one equation? Not while we wait for an answer."""
    said = heard
    heard = letters.change(heard, letters.letter_in(heard) or "x", "x")
    maths = maths_in(heard)
    if sum(item == "=" or item in VERBS for item in maths) < 2 or "x" not in maths or len(_values(heard)) < 4 or \
            notebook["pending"] or notebook.get("example") or notebook.get("explain"):
        return False
    return take_turn(said, deepcopy(notebook))["action"] not in ("add", "edit", "ask")  # "my question is 2x = 10" is one


def typed_lines(text: str) -> str:
    """One step on each line, as Dictate gives them for a clip. split() checks them in the same way."""
    return _BETWEEN.sub("\n", _after_opening(text))


def _after_opening(text: str) -> str:
    opening = _OPENING.match(text)
    return text[opening.end():] if opening else text


def split(heard: str, dictated: str) -> list[str]:
    """Cut the heard words where Dictate starts a new line. Returns [] unless every step has one meaning, the same in both."""
    heard, dictated = _after_opening(heard), _after_opening(dictated)
    words, steps, start, so_far = heard.split(), [], 0, []
    lines = [line for line in dictated.splitlines() if line.strip()]
    for line in lines:
        so_far += _values(line)
        end = next((i for i in range(start + 1, len(words) + 1) if _values(" ".join(words[:i])) == so_far), start)
        while end < len(words) and words[end].lower().strip(".,।") in _CLOSES:
            end += 1
        step = " ".join(words[start:end])
        meanings = parse(step)
        if len(meanings) != 1 or meanings != parse(line):
            return []
        steps.append(step)
        start = end
    return steps if start == len(words) and 1 < len(steps) <= MAX_STEPS else []


def take_steps(heard: str, dictated: str, notebook: dict, language: str) -> dict:
    """Add every step as its own line, or none of them. The answer looks like the one from take_turn()."""
    book, say, tips, slip = deepcopy(notebook), [], [], None  # take_turn() changes it, and a later step may fail
    letter = letters.letter_in(heard) or "x"
    steps, opening = split(letters.change(heard, letter, "x"), letters.change(dictated, letter, "x")), _OPENING.match(heard)
    steps = [letters.change(step, "x", letter) for step in steps]
    if steps and opening and opening["question"]:
        steps[0] = f"my question is {steps[0]}"  # it starts a new question. If lines would be lost, we have to ask, so nothing is added
    for step in steps:
        turn = take_turn(step, book, language=language, mends=not say, asks_new=False)  # a wrong step in what they just said must stay
        if turn["action"] not in ("add", "edit"):
            say = []
            break
        book, slip = turn["notebook"], slip or turn["slip"]  # shortcut: "my progress" counts the first slip only
        parts = [part for part in turn["say"] if not part.get("hint")]
        if parts and parts[0]["side"] == "left":  # of a few lines, every one needs its number
            parts.insert(0, {"text": reply("line", language, n=len(turn["notebook"]["lines"])), "language": language, "side": "centre"})
        say += parts
        tips = [part for part in turn["say"] if part.get("hint")]  # only after the last line
    if say:
        return {"heard": heard, "action": "add", "notebook": book, "say": say + tips, "slip": slip}
    say = [{"text": reply("unclear", language), "language": language, "side": "centre"}]
    return {"heard": heard, "action": "unclear", "notebook": notebook, "say": say, "slip": None}


def _values(text: str) -> list[str]:
    """Only the numbers and x. Languages say the signs in another order: "3x-ல இருந்து 4 கழிச்சா 11" is 3x - 4 = 11."""
    return [part for item in maths_in(text) for part in item.split("/") if part == "x" or part[:1].isdigit()]
