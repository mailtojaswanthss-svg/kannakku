"""Finds the questions in a photo of a textbook page, and the words above them, from the text that Sarvam Vision read.

A printed fraction can lose its shape on the way: (x+1)/2 may arrive as "x + 1/2". So we keep the words as
they came, and parse() treats them like speech: it asks the student when there are two meanings.
"""

import re

from kannakku.letters import change, letter_in
from kannakku.parser import parse
from kannakku.speech import SIGN_WORDS

MAX_QUESTIONS = 8
MAX_INSTRUCTION = 300  # characters. A blind student has to listen to all of it before the questions

# The number of a question: (1) or 1. or 1) or (ii) or (a) or Q1, and "4 ·" or "2.x", which Sarvam Vision sometimes writes
_NUMBER = r"(?:(?i:q(?:uestion)?)\.?\s*\d{1,2}(?:[.):]\s*|\s+)|(?:\((?:\d{1,2}|[ivx]+|[a-h])\)|(?:\d{1,2}|[iv]+)[.)])\s+|\d{1,2}\.(?=[x(])|\d{1,2} ·(?=\S))"
# The marks for a question, at the end of its line: (2 marks) or [2]
_MARKS = re.compile(r"[\[(]\s*\d{1,2}\s*(?:marks?|m)\s*[\])]\s*$|\s\[\d{1,2}\]\s*$", re.IGNORECASE)
# What a flat line can't tell us: 1/2x may be 1/(2x), 12/x+2 may be 12/(x+2), 2 1/2 is not 2 times 1/2,
# and the (2) at the end of "= 15 (2)" may be the marks
_UNSURE = re.compile(r"/\s*\d*\s*x|\d\s+\d|\s\(\d{1,2}\)$", re.IGNORECASE)
_NOT_ALONE = re.compile(r"(?:sin|cos|tan|sec|cot|csc|cosec|log|ln|sqrt|root|mod)$", re.IGNORECASE)
_MATHS = r"[\dxX+\-*/()\s]"
_EQUATION = re.compile(rf"{_MATHS}+={_MATHS}+")
_ANY_MATHS = re.compile(r"[=^√<>\\\\$]|\d\s*x|[\dx)]\s*[-+*/−–×÷]\s*[\dx(]", re.IGNORECASE)
# Each script has its own block of 128 letters. shortcut: Hindi and Marathi share one, so we can't tell them apart
_SCRIPTS = ("hi-IN", "bn-IN", "pa-IN", "gu-IN", "od-IN", "ta-IN", "te-IN", "kn-IN", "ml-IN")
_SPOKEN = {**SIGN_WORDS, "*": "into", "(": "open bracket", ")": "close bracket", "=": "equals"}


def questions_in(page: str) -> list[str]:
    """The equations our parser can read, as they were printed."""
    page = re.sub(r"\d\s*\\d?frac", "?", page)  # a mixed number, such as 2 1/2: we leave that line out
    page = re.sub(r"\\d?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", _fraction, page)  # LaTeX keeps the shape of a fraction
    page = re.sub(r"\\(?:times|cdot)", "*", re.sub(r"\\(?:left|right|quad|,|;)|\$|\*\*", " ", page))
    page = page.translate(str.maketrans("−–—×÷", "---*/"))
    found: list[str] = []
    for line in re.sub(r"\s\((?:\d{1,2}|i{1,3}|iv|vi{0,3}|ix)\)\s", "\n", page).splitlines():
        if re.match(r"\s*-\s+[^(]", line):
            continue  # a list mark or a minus? We can't tell, so we leave it out
        line = re.sub(rf"^[\s#>•\-]*{_NUMBER}+", "", _MARKS.sub("", line))
        letter = letter_in(line) or "x"
        if letter != "x" and re.search(r"[^\W\d_]", line[line.rindex("=") + 1:].replace(letter, "")):
            continue  # 5 m = 500 cm is not an equation with m
        line = change(line, letter, "x")
        for match in _EQUATION.finditer(line):
            text = " ".join(match[0].split())
            if "x" in text.lower() and _stands_alone(line, match) and not _UNSURE.search(text) and parse(text) and \
                    (shown := change(text, "x", letter)) not in found:
                found.append(shown)
    return found[:MAX_QUESTIONS]


def instruction_in(page: str) -> str:
    """The printed words above the first question, such as "Solve for x and check your answer". Never any maths.

    shortcut: a second instruction lower on the page is left out, say each one before its own questions if pages need it.
    """
    lines: list[str] = []
    after_maths = False
    for line in page.replace("**", "").splitlines():
        line = re.sub(rf"^[\s#>•\-]*{_NUMBER}*", "", line).strip()
        found = questions_in(line)
        if found:  # "Solve for x: 2x + 5 = 15"
            before = line[:_EQUATION.search(line).start()].strip() if _EQUATION.search(line) else ""
            line = before if before.endswith(":") else ""
        if _words(line) and not _ANY_MATHS.search(line):
            lines = [line] if after_maths else [*lines, line]
            after_maths = False
        elif line:
            after_maths = True
        if found:
            break
    while len(" ".join(lines)) > MAX_INSTRUCTION:
        lines.pop(0)
    return " ".join(lines) if _words(" ".join(lines)) > 1 else ""


def _words(line: str) -> int:
    return sum(sum(letter.isalpha() for letter in word) > 1 for word in line.split())


def language_of(text: str) -> str:
    """The language of printed words, from the script that most of the letters are in."""
    blocks = [(ord(letter) - 0x900) // 128 for letter in text if letter.isalpha()]
    return max(["en-IN", *_SCRIPTS], key=lambda language: sum(
        block < 0 if language == "en-IN" else _SCRIPTS[block:block + 1] == (language,) for block in blocks))


def say_question(text: str) -> str:
    """Just the printed signs in words. It does not decide how a fraction is grouped."""
    pieces = re.findall(r"\d+|\S", text.lower())
    return " ".join(_SPOKEN.get(piece, piece) for piece in pieces)


def _fraction(match: re.Match) -> str:
    top, bottom = (part if re.fullmatch(r"\s*(?:\d+|x)\s*", part) else f"({part})" for part in match.groups())
    return f"{top}/{bottom}"


def _stands_alone(line: str, match: re.Match) -> bool:
    """False if we cut it out of something longer, such as "+ 5x = 15" out of "2y + 5x = 15"."""
    text, before, after = match[0], line[:match.start()], line[match.end():]
    if before and not (text[0].isspace() and re.search(r"[^\W\d_x][\W\d_]*$|:$", before) and len(before.split()[-1]) > 1):
        return False
    if before and not before.endswith(":") and not re.match(r"[\dxX(]", text.strip()):
        return False
    if _NOT_ALONE.search(before.strip()):
        return False
    if re.search(r"[\d^√=<>+*/]\W*$", before):
        return False
    return not after or bool(re.match(r"[.,;:]?(?:\s|$)|\w{2,}", after)) and (after[0] in ".,;:" or text[-1].isspace())
