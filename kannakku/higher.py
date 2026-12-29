"""A turn with maths past one-letter equations, such as x squared, two letters, sin 30 or a derivative.

notebook.py asks starts() first. If it is true, take_turn() here does the whole turn. The notebook looks the same, so the page needs no new parts.
In English only for now, because nobody has checked the words in another language.
"""

import re
from functools import cache

from sympy import PolynomialError

from kannakku import conversation, letters
from kannakku.dialogue import meaning_of_word
from kannakku.higher_bank import BANK, STORIES, WORDS
from kannakku.higher_maths import (SIGNS, TASKS, UNKNOWN, Ask, _boundary, bare, has_more_signs, hint_for, is_higher, judge, is_plain, letters_in, names_in, read, say, say_value,
                                    solutions, tree_of, valid, value_of)
from kannakku.notebook import (ANSWER, ASKS_FOR_ANSWER, CANCEL, EDIT, FINISHED, KEEPS_EXAMPLE, MADE_BY_US, MAX_LINES, MAX_TEXT, NEXT, ON, PROGRESS, PUT_BACK, QUESTION, SMALL_WORDS, STOP, YES,
                               ENOUGH_FOR_NEXT, ENOUGH_FOR_PROGRESS, ENOUGH_TO_GO_ON, ENOUGH_TO_STOP, NEXT_ONE, WELL_DONE, WHAT_IS_X, _line, _load_pending, _load_text, _Turn, empty, load)
from kannakku.parser import parse
from kannakku.progress import OTHER, summary
from kannakku.replies import ENGLISH, reply

TOPICS = [(name, re.compile(rf"\b(?:{words})\b")) for name, words in (
    ("story", "word (?:problems?|questions?|sums?)|story (?:problems?|questions?|sums?)|stories|story|age problems?"),
    ("quadratic", "quadratics?|quadratic equations?"), ("two_equations", "two equations?|2 equations?|simultaneous(?: equations?)?|two letters?|linear pairs?|pairs? of equations?"),
    ("powers", "powers?|squares?|cubes?|square roots?|roots?|exponents?"), ("factorising", "factori[sz]ing|factori[sz]ation|factori[sz]e|factors?"),
    ("identities", "identit(?:y|ies)|expanding|expansions?|expand"),
    ("inequality", "inequalit(?:y|ies)|inequations?|greater than|less than"), ("trigonometry", "trigonometry|trigonometric|trig|sin|cos|tan"),
    ("distance", "distances?"), ("midpoint", "mid ?points?"), ("slope", "slopes?|coordinates?|coordinate geometry|straight lines?|geometry"),
    ("differentiation", "differentiation|derivatives?|differentiate|calculus"), ("limits", "limits?"), ("integration", "integration|integrals?|integrate"))]
_AROUND_TOPIC = set("a an the me my i give want need show teach learn help with on about for some another more one next new question questions problem problems sum sums practice practise know try "
                    "example examples please can you let s do maths math equation equations of to how in standard class simple easy basic and".split())
_TEACHES = re.compile(r"\b(?:teach|learn|example|examples|how|help)\b")
_NEW = re.compile(r"^\W*(?:(?:ok|okay|so|now|please|start|begin|a|the)\W+)*(?:new|next|another|my) (?:question|problem|sum|one)(?: is)?\b[\s,.:]*", re.IGNORECASE)
SAY_ANSWER = "Now say your first step, or the answer."
SECOND = "I took this as your second equation."
ONE_MORE = "That is one answer. There is another one."
NEVER_MEET = "These two lines never meet, so no numbers fit both. If you misspoke, say no."
OTHER_KIND = "That looks like a different question. To start it, say, new question, and then say it."
NO_NUMBER = "No real number fits this question, so it ends here. For another one, say, next question."
OVER = "This question is finished. For another one, say, next question."
NOT_OVER = "Not finished yet. Say your next line. To hear your lines, say, read all. To hear an example, say, I'm stuck."
MENU = ("I can do sums, and equations with one letter. I can also do squares, two equations, quadratics, factors, greater than and less than, slopes, sin and cos, "
        "and first calculus. To try one, say, give me a quadratic question. Or say, give me a word problem. Or, play the graph of x squared.")
MORE_MATHS = "To hear which maths I know, say, what maths can you do?"
CANT = "I can't check that kind of maths yet."
LESSONS = {**BANK, **STORIES}
LESSON_OVER = "That is the end of the example. To try one yourself, say, next. To leave, say, no."
_ASKS_MEANING = re.compile(r"\b(?:what|whats|define|meaning|means?|explain|why)\b")
_AROUND_WORD = set("what whats is are s a an the does do did mean means meaning of define explain tell me please in maths math by word you can to ok so and i know want equation equations number "
                   "exactly actually again really".split())


def starts(heard: str, notebook: dict, language: str = ENGLISH) -> bool:
    """Is this turn for us? Everything that notebook.py can read stays there."""
    if is_ours(notebook["lines"]):
        return True
    if not notebook["lines"] and notebook["history"] and is_ours(notebook["history"][-1]) and {*re.findall("[a-z]+", heard.lower())} & {"undo", "cancel"}:
        return True
    lesson = lesson_in(notebook)
    if lesson and len(heard) <= MAX_TEXT:
        turn = _Higher(heard.strip(), {**notebook}, None, ENGLISH, [])
        if _NEW.match(heard) or turn.wants_practice() or turn.in_lesson():
            return True
    if language != ENGLISH or notebook["pending"] or notebook.get("example") and not lesson or notebook.get("explain") or len(heard) > MAX_TEXT:
        return False
    if topic_in(heard) or asks_menu(heard) or meaning_in(heard):
        return True
    if parse(letters.change(heard, letters.letter_in(heard) or "x", "x")):
        return False
    new = _NEW.match(heard)
    try:
        return any(map(is_higher, read(heard[new.end():] if new else heard)))
    except Ask:
        return not notebook["lines"]


def is_ours(lines: list[dict]) -> bool:
    try:
        return bool(lines) and (is_higher(lines[0]["meaning"]) or any(has_more_signs(line["meaning"]) or line["meaning"]["right"] == UNKNOWN for line in lines))  # "edit line 1" can make the first one simple
    except (ValueError, KeyError, TypeError, PolynomialError):
        return False


def asks_menu(text: str) -> bool:
    """"What maths can you do?", "which topics do you know?"."""
    words = {*re.findall("[a-z]+", text.lower())}
    return bool(words & {"what", "which"} and words & {"math", "maths", "mathematics", "topic", "topics"} and "you" in words and words & {"can", "do", "know", "have", "teach"})


def meaning_in(text: str) -> str | None:
    """What a maths word means: "what is a quadratic?", "why are there two answers?". Not "what is sin 30", which asks for an answer."""
    text = " ".join(re.findall(r"[a-z]+|\d+", text.lower()))
    if not _ASKS_MEANING.search(text):
        return None
    for words, meaning in WORDS:
        rest, found = re.subn(words, " ", text)
        if found and (words.startswith("why") or {*rest.split()} <= _AROUND_WORD):
            return meaning
    return None


def lesson_in(book: dict) -> dict | None:
    """An example of ours that waits for "next". The ones of notebook.py have a question instead of a topic."""
    example = book.get("example")
    return example if isinstance(example, dict) and "topic" in example else None


@cache
def steps_of(topic: str) -> list[tuple[str, list[dict]]]:
    """The steps of our example: the reason, and what to write."""
    steps = []
    for why, text in LESSONS[topic]["example"]:
        steps.append((why, read(text, steps[0][1][0] if steps and steps[0][1] else None) if text else []))
    return steps


def topic_in(text: str) -> str | None:
    """"Give me a quadratic question", "teach me calculus". Not a word in the middle of something else."""
    text = " ".join(re.findall(r"[a-z]+|\d+", text.lower()))
    for name, words in TOPICS:
        rest, found = words.subn(" ", text)
        if found and {word for word in rest.split()} <= _AROUND_TOPIC | {"8th", "9th", "10th", "11th"}:
            return name
    return None


def load_higher(data) -> dict:
    """The same checks as load(), for lines that only we can read. Raises ValueError."""
    history = data["history"]
    if not isinstance(history, list) or len(history) > 20:
        raise ValueError("bad history")
    lines = _load_lines(data["lines"])
    lesson = lesson_in(data)
    if not lines and not lesson and not any(map(is_ours, history)):
        raise ValueError("not ours")
    if lesson and (lines and not is_ours(lines) or lesson["topic"] not in LESSONS or type(lesson["step"]) is not int or not 0 <= lesson["step"] < len(steps_of(lesson["topic"]))):
        raise ValueError("bad example")
    book = {**empty(), "lines": _with_statuses(lines), "history": [_load_lines(old) for old in history],
            "example": lesson and {"topic": lesson["topic"], "step": lesson["step"]}}
    if isinstance(data.get("pending"), dict):
        pending = data["pending"]
        book["pending"] = _load_pending({"heard": pending.get("heard"), "options": [], "replace_id": pending.get("replace_id")}, len(lines))
    return book


def _load_lines(lines) -> list[dict]:
    if not isinstance(lines, list) or len(lines) > MAX_LINES:
        raise ValueError("bad lines")
    return [_line(number, _load_text(line["heard"]), _load_meaning(line["meaning"])) for number, line in enumerate(lines, 1)]


def _load_meaning(meaning) -> dict:
    made = {side: meaning[side] for side in ("left", "right")} | ({"sign": meaning["sign"]} if meaning.get("sign") else {})
    valid(made)
    return made


def _with_statuses(lines: list[dict]) -> list[dict]:
    return [{**line, "status": status} for line, status in zip(lines, judge([line["meaning"] for line in lines])["statuses"])]


def topic_of(meaning: dict) -> str:
    left, right = tree_of(meaning["left"]), tree_of(meaning["right"])
    names, kind = names_in(left) | names_in(right), valid(meaning)
    for words, topic in (({"diff"}, "differentiation"), ({"int"}, "integration"), ({"lim"}, "limits"), ({"sin", "cos", "tan"}, "trigonometry"),
                         ({"dist"}, "distance"), ({"mid"}, "midpoint"), ({"slope", "xint", "yint"}, "slope"), ({"factor"}, "factorising"), ({*TASKS}, "identities")):
        if names & words:
            return topic
    return {"inequality": "inequality", "two_letters": "two_equations", "equation": "quadratic"}.get(kind, "identities" if letters_in(meaning) else "powers")


def finished(lines: list[dict]) -> bool:
    return judge([line["meaning"] for line in lines])["finished"]


def words_of(meaning: dict) -> list[dict]:
    """A line as the page wants it: left, the sign in the middle, right."""
    sides = [("left", say(meaning["left"])), ("centre", SIGNS[meaning.get("sign", "=")]), ("right", say(meaning["right"]) + ("?" if meaning["right"] == "?" else "."))]
    return [{"text": text, "language": ENGLISH, "side": side} | ({"maths": meaning[side]} if side != "centre" else {}) for side, text in sides]


def take_turn(heard: str, notebook: dict, progress: list[list[str]] = ()) -> dict:
    turn = _Higher(heard.strip(), {**notebook}, None, ENGLISH, progress)
    if asks_menu(heard):
        turn.maths(MENU, "centre")
        action = "help"
    elif len(heard) <= MAX_TEXT and not notebook["pending"] and (meaning := meaning_in(heard)):
        turn.maths(meaning, "centre")
        action = "help"
    else:
        action = turn.act() if is_ours(notebook["lines"]) or not notebook["lines"] else turn.after_simple()
    if action not in KEEPS_EXAMPLE:
        turn.book["example"] = None
    return {"heard": heard.strip(), "action": action, "notebook": turn.book, "say": turn.say, "slip": turn.slip, "topic": None}


class _Higher(_Turn):
    """The same commands as _Turn, with lines that higher_maths.py reads and checks."""

    def act(self) -> str:
        if not self.text or not self.tokens:
            self.tell("heard_nothing")
            return "unclear"
        if len(self.text) > MAX_TEXT:
            return self.lost()
        if self.words & STOP and self.words <= ENOUGH_TO_STOP | SMALL_WORDS:
            self.tell("stopped")
            return "stop"
        if self.book["pending"]:
            return self.answer()
        if lesson_in(self.book) and (went_on := self.in_lesson()):
            return went_on
        if topic := topic_in(self.text):
            return self.teach_topic(topic) if _TEACHES.search(self.text.lower()) else self.give(topic)
        if self.book["lines"] and self.words & {"teach", "learn", "example", "examples"} and self.words <= _AROUND_TOPIC:
            return self.teach_topic(topic_of(self.book["lines"][0]["meaning"]))
        if new := _NEW.match(self.text):
            return self.new(self.text[new.end():], new[0].lower())
        if self.book["lines"] and self.words & NEXT and self.words <= ENOUGH_FOR_NEXT and self.is_finished():
            return self.give(topic_of(self.book["lines"][0]["meaning"]))
        if self.wants_practice() and (self.book["lines"] or lesson_in(self.book)):
            return self.new("", "another question")
        if self.words & PUT_BACK and self.words <= PUT_BACK | EDIT | SMALL_WORDS:
            return self.undo()
        if {"why", "sign"} <= self.words and self.book["lines"]:  # "why did the sign change?"
            if valid(self.book["lines"][0]["meaning"]) != "inequality":
                return self.why_the_sign()
            self.maths(meaning_in("why does the sign turn around"), "centre")
            return "help"
        if self.book["lines"] and self.words & EDIT:
            return self.edit()
        if self.asks_for_question():
            return self.run("read_line", 1)
        if self.is_line():  # before the commands, because of "solve x squared = 9"
            return self.write(self.text)
        if self.words & PROGRESS and self.words <= ENOUGH_FOR_PROGRESS | SMALL_WORDS:
            self.say += [{"text": text, "language": ENGLISH, "side": "centre"} for text in summary(self.progress, ENGLISH)]
            return "progress"
        if kind := self.asks_for():
            return self.help_with(kind)
        action, number = self.match_command()
        if action:
            return self.run(action, number) if number is None or self.line_exists(number) else "unclear"
        if self.asks_what_x_is():
            self.maths(WHAT_IS_X, "centre")
            return "help"
        if meaning_of_word(self) or conversation.COEFFICIENT.search(self.text) and conversation.explain(self, "coefficient"):  # variable, constant
            return "conversation"
        return self.write(self.text)

    def after_simple(self) -> str:
        """Their notebook has a question such as 2x + 5 = 15. This one takes its place only if that one is finished, or if they say that it is new."""
        new = _NEW.match(self.text)
        topic = topic_in(self.text)
        simple = _Turn(self.text, letters.inward({**self.book, "history": []}), None, ENGLISH, [])  # the history may have lines that only we can read
        if not (new or topic or simple.is_finished()):
            self.maths(OTHER_KIND, "centre")
            return "unclear"
        keep = simple.has_open_lines()
        lines = self.book["lines"]
        self.book["history"] = [*self.book["history"], lines][-20:]
        self.book["lines"] = []
        action = self.act()
        if keep:
            self.tell("old_lines_kept")
        return action

    # ---- lines

    def is_line(self) -> bool:
        try:
            return bool(read(self.text))
        except Ask:
            return True

    def write(self, text: str, replace_id: int | None = None) -> str:
        lines = self.book["lines"]
        try:
            open_question = lines and lines[0]["meaning"]["right"] == "?" and replace_id != 1 and not (self.is_finished() and not replace_id)
            said = (read(text, lines[0]["meaning"]) if open_question else []) or read(text)
        except Ask as question:
            self.maths(str(question), "centre")
            return "unclear"
        if not said and lines and not replace_id and judge([line["meaning"] for line in lines])["notes"][-1] == "part":
            also = self._read(f"{next(iter(letters_in(lines[0]['meaning'])))} = {text}")  # "there is another one." "3."
            said = also if also and is_plain(also[0]["right"]) else []
        if not said:
            if self.words & (ASKS_FOR_ANSWER | ANSWER):
                self.tell("no_answers")
                self.hint("To hear an example, say, I'm stuck.")
                return "refuse"
            return self.lost()
        if replace_id:
            if len(said) > 1 or replace_id > 1 and self.is_other_kind(said[0]):
                return self.lost()
            new = [_line(replace_id, text, said[0]) if line["id"] == replace_id else line for line in lines]
            self.save(new, [replace_id])
            return "edit"
        if self.starts_again(said):
            return self.start_with(text, said)
        first = lines[0]["meaning"]
        if first["right"] == UNKNOWN and said[0] in (first, {"left": bare(first["left"]), "right": first["left"]}):  # they said the question again
            return self.run("read_line", 1)
        if any(map(self.is_other_kind, said)):
            self.maths(OTHER_KIND, "centre")
            return "unclear"
        if len(lines) + len(said) > MAX_LINES:
            self.tell("full", n=MAX_LINES)
            return "full"
        lines = self.without_wrong(said) if len(said) == 1 else lines
        new = [*lines, *(_line(len(lines) + n, text, one) for n, one in enumerate(said, 1))]
        self.save(new, [line["id"] for line in new[len(lines):]])
        return "add"

    def is_other_kind(self, one: dict) -> bool:
        """An inequality in the middle of an equation, or a derivative in the middle of a limit. A sum without letters fits anywhere."""
        first = self.book["lines"][0]["meaning"]
        if one["right"] == UNKNOWN:
            return True
        kind, own = valid(first), valid(one)
        if kind == "task" and one["left"] == bare(first["left"]):  # "derivative of 5 x" after "derivative of x squared"
            return tree_of(one["right"])[0] in ("diff", "int", "lim", "dist", "slope", "mid") and judge([first, one])["statuses"][1] == "check"
        if own == "same" and not letters_in(one):
            return False
        fits = {"equation": {"equation"}, "inequality": {"inequality"}, "two_letters": {"two_letters", "equation", "about_line"}, "same": {"same"}}
        return own not in fits.get(kind, set()) or kind == "equation" and letters_in(one) != letters_in(first)

    def starts_again(self, said: list[dict]) -> bool:
        """The first line, or an equation that does not fit a finished question."""
        lines = self.book["lines"]
        if not lines:
            return True
        if not self.is_finished():
            return False
        kind = valid(lines[0]["meaning"])
        if said[0]["right"] == UNKNOWN:  # judge() can't check a question
            return True
        together = judge([*(line["meaning"] for line in lines), *said])
        return kind == "same" or together["statuses"][len(lines)] != "ok"

    def start_with(self, text: str, said: list[dict]) -> str:
        if self.book["lines"]:
            self.tell("new_question")
        if not any(map(is_higher, said)):  # 2x + 5 = 15 goes back to notebook.py, which knows more about it
            from kannakku.notebook import take_turn as simple
            turn = simple(text, empty())
            self.book, self.say, self.slip = turn["notebook"], self.say + turn["say"], turn["slip"]
            return turn["action"]
        self.put_away()
        self.save([_line(number, text, one) for number, one in enumerate(said, 1)], [*range(1, len(said) + 1)], remember=False)
        return "add"

    def without_wrong(self, said: list[dict]) -> list[dict]:
        """They mended the wrong line at the end by saying it again."""
        lines = self.book["lines"]
        if lines[-1]["status"] != "check" or len(lines) < 2:
            return lines
        kept = lines[:-1]
        while len(kept) > 1 and kept[-1]["status"] == "check":
            kept = kept[:-1]
        return kept if judge([*(line["meaning"] for line in kept), *said])["statuses"][-1] == "ok" else lines

    def save(self, lines: list[dict], changed: list[int], remember: bool = True) -> None:
        old = self.book["lines"]
        if remember and old:
            self.book["history"] = [*self.book["history"], old][-20:]
        self.book["pending"] = None
        self.book["lines"] = _with_statuses(lines)
        now = judge([line["meaning"] for line in lines])
        for number in changed:
            line = self.book["lines"][number - 1]
            if line["status"] == "check":
                self.slip = OTHER
            self.read(line, numbered=len(changed) > 1 or line["status"] != "check")
            if note := {"part": ONE_MORE, "second": SECOND, "never": NEVER_MEET}.get(now["notes"][number - 1]):
                if note != ONE_MORE or not now["finished"]:
                    self.maths(note, "centre")
        last = self.book["lines"][-1]
        if now["finished"]:
            self.finish(now)
        elif last["status"] == "check":
            self.hint("To hear where to look, say, why.")
        elif len(lines) == 1 and last["status"] == "start":
            self.hint("Now say the second equation." if valid(last["meaning"]) == "two_letters" else SAY_ANSWER)

    def finish(self, now: dict) -> None:
        """Put the answers back in the question, and say that it is over."""
        question = self.book["lines"][0]["meaning"]
        kind = valid(question)
        if kind == "equation":
            letter, left = next(iter(letters_in(question))), value_of(tree_of(question["left"]))
            checks = [f"When {letter} is {say_value(value)}, both sides are {say_value(left.subs(dict.fromkeys(left.free_symbols, value)).expand())}."
                      for value in solutions(question)]
            self.maths(" ".join([f"Put {'it' if len(checks) == 1 else 'each answer'} back in line 1.", *checks]), "centre")
        elif kind == "two_letters":
            point = {letter: values[0] for letter, values in now["answers"].items()}
            sides = []
            for number, line in enumerate(now["given"], 1):
                left = value_of(tree_of(line["left"]))
                sides.append(f"both sides of equation {number} are {say_value(left.subs({one: point[str(one)] for one in left.free_symbols}))}")
            self.maths(f"Put them back. When {' and '.join(f'{letter} is {say_value(value)}' for letter, value in sorted(point.items()))}, {', and '.join(sides)}.", "centre")
        elif kind == "inequality":
            letter, sign, end = _boundary(question)
            self.maths(f"So every number that {SIGNS[sign]} {say_value(end)} fits.", "centre")
        self.maths(WELL_DONE, "centre")
        self.hint(NEXT_ONE)

    def read(self, line: dict, numbered: bool = True) -> None:
        if numbered:
            self.tell("line", n=line["id"])
        self.equation(line["meaning"])
        first = self.book["lines"][0]["meaning"]
        if line["status"] == "check":
            self.tell("check", n=line["id"])
        elif line["status"] == "unverified":
            self.tell("cannot_verify_step")
        elif line["status"] == "ok":
            alone = valid(line["meaning"]) == "same" and not (first["right"] == "?" and line["meaning"]["left"] == bare(first["left"]))
            self.tell("equal") if alone else self.tell("matches", other=1)

    def equation(self, sides: dict) -> None:
        self.say += words_of(sides)

    def is_finished(self) -> bool:
        return finished(self.book["lines"])

    def has_open_lines(self) -> bool:
        return len(self.book["lines"]) > 1 and not self.is_finished()

    # ---- commands

    def new(self, rest: str, words: str) -> str:
        """"New question, x squared = 9", "new question", or "next question", which asks us for one."""
        if re.search(r"\w", rest) and (said := self._read(rest)):
            return self.start_with(rest, said)
        if re.search(r"\w", rest):
            return self.lost()
        if "new" not in words and "my" not in words:
            lesson = lesson_in(self.book)
            return self.give(topic_of(self.book["lines"][0]["meaning"]) if self.book["lines"] else lesson["topic"] if lesson else "quadratic")
        if self.has_open_lines():
            self.book["pending"] = {"heard": self.text, "options": [], "replace_id": None}
            self.tell("sure_new")
            return "ask"
        self.put_away()
        self.tell("say_question")
        return "new"

    def _read(self, text: str, first: dict | None = None) -> list[dict]:
        try:
            return read(text, first)
        except Ask:
            return []

    def answer(self) -> str:
        """After "edit line 2", or "start a new question?"."""
        pending = self.book["pending"]
        number = pending["replace_id"]
        if self.words & CANCEL and self.words <= CANCEL | SMALL_WORDS:
            self.book["pending"] = None
            self.tell("not_changed")
            return "cancel"
        if number is None:
            if self.words & YES and self.words <= YES | SMALL_WORDS or _NEW.match(self.text):
                self.put_away()
                self.tell("say_question")
                return "new"
            self.tell("sure_new")
            return "ask"
        action = self.write(self.text, number)
        if action != "edit":
            self.tell("say_new_line", n=number)
        return action

    def edit(self) -> str:
        number, used = self.line_number()
        if number is None:
            return self.unclear("say_line_number")
        if not self.line_exists(number):
            return "unclear"
        at = max(used)
        rest = self.text[self.tokens[at].end():] if len(self.tokens) > at + 1 else ""
        rest = re.sub(r"^[\s,.:]*(?:(?:to|as|is|with)\b)?", "", rest)
        if rest.strip():
            return self.write(rest, number)
        self.book["pending"] = {"heard": self.text, "options": [], "replace_id": number}
        self.tell("say_new_line", n=number)
        return "ask"

    def undo(self) -> str:
        if not self.book["history"]:
            self.tell("nothing_to_undo")
            return "undo"
        old = self.book["history"].pop()
        self.book["lines"], self.book["pending"] = old, None
        self.tell("undone")
        if old and not is_ours(old):  # the question before this one was a simple one
            self.book = load({**empty(), "lines": old, "history": [one for one in self.book["history"] if not is_ours(one)]})
            _Turn.read(self, self.book["lines"][-1])
            return "undo"
        self.book["lines"] = _with_statuses(old)
        self.read(self.book["lines"][-1]) if old else self.tell("empty")
        return "undo"

    def no(self) -> str:
        """Take back what was just read out. An edited line goes back, otherwise the last line is removed."""
        lines, history = self.book["lines"], self.book["history"]
        if history and len(history[-1]) >= len(lines) and is_ours(history[-1]) and history[-1][0]["meaning"] == lines[0]["meaning"]:
            return self.undo()
        self.book["history"] = [*history, lines][-20:]
        self.book["lines"] = _with_statuses(lines[:-1])
        self.tell("removed", n=len(lines))
        return "no"

    def run(self, action: str, number: int | None) -> str:
        lines = self.book["lines"]
        if action == "undo":
            return self.undo()
        if not lines:
            self.tell("empty")
            return action
        if action == "no":
            return self.no()
        if action == "why":
            return self.why(number)
        if action == "check":
            wrong = [line["id"] for line in lines if line["status"] == "check" and number in (None, line["id"])]
            for one in wrong:
                self.tell("check", n=one)
            if not wrong:
                self.tell("no_steps" if len(lines) == 1 else "all_match")
        elif action == "read_all":
            for line in lines:
                self.read(line)
        else:
            self.read(lines[(number or len(lines)) - 1])
        return action

    def why(self, number: int | None) -> str:
        lines = self.book["lines"]
        wrong = [line["id"] for line in lines if line["status"] == "check" and number in (None, line["id"])]
        if not wrong:
            self.tell("no_steps" if len(lines) == 1 else "all_match")
            return "why"
        self.tell("line", n=wrong[0])
        self.maths(hint_for([line["meaning"] for line in lines], wrong[0] - 1), "centre")
        return "why"

    # ---- help and practice

    def help_with(self, kind: str) -> str:
        lines = self.book["lines"]
        if kind in ("slower", "faster"):
            self.tell(kind)
            return kind
        if kind in ("hard", "easier", "harder", "like_this", "mistakes") and lines:
            return self.give(topic_of(lines[0]["meaning"]))
        if self.words & FINISHED or kind == "help":
            wrong = [line["id"] for line in lines if line["status"] == "check"]
            if wrong:
                self.tell("check", n=wrong[0])
            nothing_fits = len(lines) > 1 and not wrong and valid(lines[0]["meaning"]) == "equation" and not solutions(lines[0]["meaning"])
            self.maths(OVER if self.is_finished() else NO_NUMBER if nothing_fits else NOT_OVER, "centre")
            return "help"
        return self.teach_topic(topic_of(lines[0]["meaning"]))

    def teach_topic(self, topic: str) -> str:
        """How to do it, and then an example with other numbers, one step at a time. Never an example with an answer of theirs."""
        self.maths(LESSONS[topic]["how"], "centre")
        steps, lines = [line for _, step in steps_of(topic) for line in step], self.book["lines"]
        mine = lines[0]["meaning"] if lines else None
        if mine and (mine == steps[0] or valid(mine) in ("equation", "two_letters") and "ok" in judge([mine, *steps])["statuses"][1:]):
            return "teach"
        self.tell("teach_start")
        self.book["example"] = {"topic": topic, "step": 0}
        return self.show_lesson()

    def show_lesson(self) -> str:
        """The reason and then the step. The numbers are never the student's, so this is not their next step."""
        lesson = lesson_in(self.book)
        topic, step = lesson["topic"], lesson["step"]
        steps = steps_of(topic)
        why, lines = steps[step]
        if why:
            self.maths(why, "centre")
        for line in lines:
            self.equation(line)
        if step < len(steps) - 1:
            self.hint(reply("say_next", ENGLISH))
        elif self.book["lines"] or self.book.get("story"):
            self.tell("example_over")
            self.book["example"] = None
        else:
            self.maths(LESSON_OVER, "centre")  # it stays open, so "next" gives them one of the same kind
        return "example"

    def in_lesson(self) -> str | None:
        """The student heard one step of our example. None if they said something that is not about it."""
        lesson = lesson_in(self.book)
        steps = steps_of(lesson["topic"])
        if self.words & (CANCEL | PUT_BACK) and self.words <= CANCEL | PUT_BACK | SMALL_WORDS:  # never remove a line of their own
            self.tell("not_changed")
            return "cancel"
        said = self._read(self.text, next(iter(steps[0][1]), None))
        ahead = next((at for at, (_, lines) in enumerate(steps) if at > lesson["step"] and said and said == lines), None)  # they did the step themselves
        if ahead is None and self.words & ON and self.words <= ENOUGH_TO_GO_ON - QUESTION:
            if lesson["step"] == len(steps) - 1:
                return self.give(lesson["topic"])
            ahead = lesson["step"] + 1
        if ahead is not None:
            self.book["example"] = {**lesson, "step": ahead}
            return self.show_lesson()
        asked, command = self.asks_for(), self.match_command()
        if asked == "help":
            self.tell("help_example")
            return "help"
        if asked == "stuck" or command == ("why", None):
            self.maths(LESSONS[lesson["topic"]]["how"], "centre")
        elif command != ("repeat", None):
            return None
        return self.show_lesson()

    def give(self, topic: str) -> str:
        """The next question of this kind from our own list."""
        if topic in STORIES:
            from kannakku import story_talk
            return story_talk.give(self)
        questions = [read(text) for text in BANK[topic]["questions"]]
        now = self.book["lines"][0]["meaning"] if self.book["lines"] else None
        at = next((number for number, one in enumerate(questions) if one[0] == now), -1)
        keep = self.has_open_lines()
        self.tell("practice")
        self.put_away()
        said = questions[(at + 1) % len(questions)]
        self.save([_line(number, MADE_BY_US, one) for number, one in enumerate(said, 1)], [*range(1, len(said) + 1)], remember=False)
        if keep:
            self.tell("old_lines_kept")
        return "practice"

    def lost(self) -> str:
        """Nothing changes."""
        self.maths(CANT if re.search(r"\b(?:log|matrix|vector|proof|prove|probability|mean|median|mode|graph|sin|cos|tan|squared?|cubed?)\b", self.text.lower())
                   else "I didn't get that. Please say it again, or say, help.", "centre")
        return "unclear"

