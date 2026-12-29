"""Equations with a letter other than x, such as 3y + 2 = 11.

Everything inside works with x. We change the letter on the way in, and back on the way out, so the checker never knows.
shortcut: only Latin letters. "2 வை = 10" is still refused, add the words of each language when speech needs them.
"""

import re

from kannakku.parser import VERBS, maths_in

X = "x"
USABLE = "bcdfghjkmnpqrstuvwyz"  # e, i, l and o look or sound like something else
_ONE = r"(?<![A-Za-z'’]){}(?![A-Za-z'’])"
_ANY = re.compile(_ONE.format("([A-Za-z])"))
_A = r"(?<=\d)a(?![A-Za-z'’])|(?<=\d )a(?![A-Za-z'’])|(?<=what is )a(?=\W*$)|(?<![A-Za-z'’])a(?=\s*(?:[-+*/=)]|(?:plus|minus|by|into|times|equals)\b))"  # "a" is also a word: "give me a question"


def change(text: str, old: str, new: str) -> str:
    """The same words with another letter for the unknown."""
    return text if old == new else re.sub(_A if old == "a" else _ONE.format(old), new, text, flags=re.IGNORECASE)


def letter_in(text: str) -> str | None:
    """The one letter in an equation, x too. None if there is no equation, or two letters."""
    found = {letter.lower() for letter in _ANY.findall(re.sub(r"\b[aA]\b", " ", text))} | ({"a"} if re.search(_A, text, re.IGNORECASE) else set())
    if len(found) != 1 or not found <= {X, "a", *USABLE}:
        return None
    letter = found.pop()
    maths = maths_in(change(text, letter, X))
    return letter if X in maths and any(item == "=" or item in VERBS for item in maths) else None


def of_meaning(meaning) -> str | None:
    """The letter in a stored equation. Raises ValueError for two letters or one we don't use."""
    found = set(re.findall(r"[^\W\d_]", str(meaning["left"]) + str(meaning["right"])))
    if len(found) > 1 or not found <= {X, "a", *USABLE}:
        raise ValueError("bad letter")
    return found.pop() if found else None


def _meaning(meaning: dict, old: str, new: str) -> dict:
    return {side: text.replace(old, new) for side, text in meaning.items()}


def _line(line: dict, old: str, new: str) -> dict:
    return {**line, "heard": change(line["heard"], old, new), "meaning": _meaning(line["meaning"], old, new)}


def _pending(pending: dict, old: str, new: str) -> dict:
    changed = {**pending, "heard": change(pending["heard"], old, new), "options": [_meaning(option, old, new) for option in pending["options"]]}
    if pending.get("proposal"):
        changed["proposal"] = _meaning(pending["proposal"], old, new)
    if pending.get("line"):
        changed["line"] = _meaning(pending["line"], old, new)
    return changed


def inward(book: dict) -> dict:
    """The same notebook with x everywhere. Each line, and an open question, remembers its own letter."""
    def lines_in(lines):
        return [{**_line(line, letter, X), "letter": letter} if (letter := line.get("letter") or of_meaning(line["meaning"])) else line for line in lines]

    book = {**book, "lines": lines_in(book["lines"]), "history": [lines_in(old) for old in book["history"]]}
    if pending := book["pending"]:
        stored = [*pending["options"], *([pending["line"]] if pending.get("line") else [])]
        if pending.get("proposal"):
            stored.append(pending["proposal"])
        if letter := of_meaning(stored[0]) if stored else letter_in(pending["heard"]):
            book["pending"] = {**_pending(pending, letter, X), "letter": letter}
    if example := book.get("example"):
        book["example"] = {**example, "question": _meaning(example["question"], of_meaning(example["question"]) or X, X)}
    return book


def outward(book: dict, letter: str) -> dict:
    """The notebook as the student wrote it. A line without its own letter is new, and gets this one."""
    def lines_out(lines):
        return [_line({key: value for key, value in line.items() if key != "letter"}, X, line.get("letter", letter)) for line in lines]

    book = {**book, "lines": lines_out(book["lines"]), "history": [lines_out(old) for old in book["history"]]}
    if pending := book["pending"]:
        book["pending"] = _pending({key: value for key, value in pending.items() if key != "letter"}, X, pending.get("letter", letter))
    if example := book.get("example"):
        book["example"] = {**example, "question": _meaning(example["question"], X, letter)}
    return book


def of_lines(lines: list[dict]) -> str | None:
    return next((line["letter"] for line in lines if line.get("letter")), None)
