"""The homework page: the questions that a student finished today. The browser keeps them, and sends them along so we can read them out.

In English only for now, like the tips, because nobody has checked the words in another language.
"""

import re

from kannakku import higher, letters
from kannakku.checker import has_x
from kannakku.notebook import _Turn, empty, load
from kannakku.parser import read_side
from kannakku.replies import ENGLISH
from kannakku.speech import say_side

MOST = 20  # finished questions in one day. The same as MOST_WORK in app.js
ON_THE_PAGE = "It is on your homework page. To hear the page, say, read my homework."
NOTHING_YET = "Your homework page is empty. When you finish a question, it goes there."
HAND_IN = "To hand it in, use the button, Send to teacher."
_PAGE = re.compile(r"\bhome ?work(?: page)?\b|\bfinished (?:work|questions?|problems?)\b|\bwhat did i finish\b")
_AROUND = set("please can you could now ok okay read open show tell hear play me out what is s on in all of my the today again page to i want".split())


def asks(heard: str) -> bool:
    """"Read my homework", "what did I finish today". Not "I have homework to do"."""
    text = " ".join(re.findall(r"[a-z]+", heard.lower()))
    rest, found = _PAGE.subn(" ", text)
    return bool(found) and {*rest.split()} <= _AROUND


def is_finished(notebook: dict) -> bool:
    lines = notebook["lines"]
    if higher.is_ours(lines):
        return higher.finished(lines)
    book = letters.inward(notebook)
    return len(lines) > 1 and has_x(book["lines"][0]["meaning"]) and _Turn("", book, None, ENGLISH, []).is_finished()


def load_work(data) -> list[dict]:
    """The finished questions from the browser. Each one is checked like a notebook, and a damaged one is left out, so it never stops a turn."""
    work = []
    for lines in data[-MOST:] if isinstance(data, list) else []:
        try:
            work.append(load({**empty(), "lines": lines}))
        except (ValueError, RecursionError):
            continue
    return work


def read_out(work: list[dict]) -> list[dict]:
    if not work:
        return [_words(NOTHING_YET)]
    say = [_words(f"You finished {len(work)} question{'s' if len(work) > 1 else ''} today.")]
    for number, book in enumerate(work, 1):
        say.append(_words(f"Question {number}."))
        for line in book["lines"]:
            say += higher.words_of(line["meaning"]) if higher.is_ours(book["lines"]) else _simple(line["meaning"])
    return [*say, _words(HAND_IN)]


def _simple(meaning: dict) -> list[dict]:
    letter = letters.of_meaning(meaning) or "x"
    left, right = (letters.change(say_side(read_side(meaning[side].replace(letter, "x"))), "x", letter) for side in ("left", "right"))
    return [_words(left, "left", maths=meaning["left"]), _words("equals"), _words(right + ".", "right", maths=meaning["right"])]


def _words(text: str, side: str = "centre", **more) -> dict:
    return {"text": text, "language": ENGLISH, "side": side, **more}
