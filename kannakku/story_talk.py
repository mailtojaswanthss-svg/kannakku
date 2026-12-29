"""The talk about a word problem: hear it, say it as an equation, solve it, and put the answer back in the story.

notebook.py asks starts() first. normal() is the rest of notebook.py, so solving the equation works as it always does.
The notebook keeps the story's own words. stories.py reads them again in every turn, so the page can't tell us a wrong answer.
"""

import re
from collections.abc import Callable
from itertools import permutations

from sympy import PolynomialError

from kannakku import higher, letters, tamil_stories
from kannakku.higher_bank import STORIES
from kannakku.higher_maths import is_plain, solutions, tree_of, value_of
from kannakku.notebook import ANSWER, ASKS_FOR_ANSWER, CANCEL, KEEPS_EXAMPLE, NEXT, PUT_BACK, SMALL_WORDS, ENOUGH_FOR_NEXT, NEXT_ONE, WELL_DONE
from kannakku.parser import parse
from kannakku.replies import ENGLISH, TAMIL
from kannakku.stories import MAX_STORY, QUESTIONS, looks_like_one, names_in, read, say_digits

NAMES = ("nameone", "nametwo")  # the two people of a Tamil story. tamil_maths.py writes them in what the student said
ASK_ONE = "Call the number x. Now say the story as an equation."
ASK_TWO = "Call one of them x. Now say the story as an equation. Or use x and y, and say two equations."
FITS = "That fits the story."
NOT_THIS = "That does not fit the story, as I understand it, so I did not write it down."
ASK_WHY = "To hear the story again, say, repeat. To hear where to look, say, why."
BITS = "Say the story in small bits. If the number is x, half of it is x by 2, and 9 more than that is x by 2, plus 9. The word, is, means equals."
LESS = "Listen for, less than. It turns the order around. 2 less than 10 means, start at 10, and take away 2."
JOIN = "If one of them is x, and the other is 100 more, then the other is x plus 100. Together, or sum, means, add them."
AGAIN = "Now listen to the story again, and see if your answer fits."
OTHER_ONE = "Your x is one of them. Find the other one too. Then say both, like this. 3 and 4."
ONE_OF_THEM = "That fits one of them. Say both together, like this. 3 and 4."
ANSWER_FITS = "Yes, that fits the story."
NOT_THE_ANSWER = "That does not fit the story, as I understand it. Put it back in the story, and listen."
CANT = "I can't read all of that story yet. If you know the equation, say it, and I will check your steps."
HELP = "Say the story as an equation. To hear the story again, say, repeat. To hear an example, say, I'm stuck. To leave the story, say, no."
ASK_EXAMPLE = "To hear an example, say, I'm stuck."
SENTENCES = (ASK_ONE, ASK_TWO, FITS, NOT_THIS, ASK_WHY, BITS, LESS, JOIN, AGAIN, OTHER_ONE, ONE_OF_THEM, ANSWER_FITS, NOT_THE_ANSWER, CANT, HELP, ASK_EXAMPLE)

_WORDS_OF_MATHS = re.compile(r"[-+*/^()<>−×÷]|\b(?:plus|minus|times|into|by|more|less|than|squared?|twice|half|line|edit|sum|difference)\b|\d ?[a-z]\b", re.IGNORECASE)

_AROUND_ANSWER = "விடை பதில் அந்த எண் எண்கள் நம்பர் அது தான் வயசு வயது மற்றும் எனக்கு வருது வந்துச்சு ஒண்ணு இன்னொண்ணு இன்னொரு க்கு ரெண்டும் கிட்ட இருக்கு ரூபா என்".split()


def load_story(story) -> str:
    """Raises ValueError. The words come from the browser, so only a story that we can read is one."""
    if not isinstance(story, str) or len(story) > MAX_STORY or not read(story):
        raise ValueError("bad story")
    return story


def own_story(heard: str) -> str | None:
    """The story in what they said, or None. An equation is never one, and "new question" in front of it goes."""
    new = higher._NEW.match(heard)
    text = heard[new.end():].strip() if new else heard.strip()
    if len(text) > MAX_STORY or parse(letters.change(text, letters.letter_in(text) or "x", "x")):
        return None
    return text[:1].upper() + text[1:].rstrip(" .") + ("" if text.rstrip().endswith("?") else ".") if read(text) or looks_like_one(text) else None


def starts(heard: str, notebook: dict, language: str) -> bool:
    if notebook.get("story"):
        return True
    return language == ENGLISH and not notebook["pending"] and not notebook.get("explain") and own_story(heard) is not None


def take_turn(heard: str, notebook: dict, normal: Callable[[dict], dict]) -> dict:
    story, lines = notebook.get("story"), notebook["lines"]
    if notebook["pending"]:
        return _after(normal(notebook), notebook, story)
    turn = higher._Higher(heard.strip(), {**notebook}, None, ENGLISH, [])
    over = not lines or higher.finished([{"meaning": _plain(line["meaning"])} for line in lines])
    if own := own_story(heard):
        if over or higher._NEW.match(heard):
            return _answer(turn, _start(turn, own) if read(own) else _say(turn, "unclear", CANT))
        if read(own):
            return _answer(turn, _say(turn, "unclear", higher.OTHER_KIND))
    if not story:
        return normal(notebook)
    if turn.words & {"story"} and turn.words <= SMALL_WORDS | {"story", "read", "repeat", "again", "say", "tell", "hear", "what", "is", "was", "the", "whole", "question"}:
        return _answer(turn, _say(turn, "read_line", story))
    if over and (turn.wants_practice() or turn.words & NEXT and turn.words <= ENOUGH_FOR_NEXT and (lines or not turn.words <= NEXT) and not higher.lesson_in(notebook) or _asks_another(heard)):
        return _answer(turn, give(turn))
    if over and not higher.lesson_in(notebook) and (said := _answers_in(heard, story)) is not None:
        return _answer(turn, _judge(turn, story, said))
    if not lines and (action := _without_lines(turn, story)):
        return _answer(turn, action)
    if turn.asks_for_question() and lines:
        turn.maths(story, "centre")
        first = normal(notebook)
        return _after({**first, "say": turn.say + first["say"]}, notebook, story)
    return _after(normal({**notebook, "example": None} if not lines and _is_equation(heard) else notebook), notebook, story)


def give(turn) -> str:
    """The next story of our own."""
    now = turn.book.get("story")
    now = QUESTIONS[tamil_stories.QUESTIONS.index(now)] if now in tamil_stories.QUESTIONS else now
    keep = turn.has_open_lines()
    turn.tell("practice")
    turn.put_away()
    _start(turn, QUESTIONS[(QUESTIONS.index(now) + 1) % len(QUESTIONS) if now in QUESTIONS else 0])
    if keep:
        turn.tell("old_lines_kept")
    return "practice"


def fits(story: str, meanings: list[dict]) -> bool:
    """Is every one of these equations true in the story? One letter can be any of the numbers. With two letters, they are both numbers, in any order."""
    try:
        sides = [value_of(tree_of(one["left"])) - value_of(tree_of(one["right"])) for one in map(_plain, meanings) if not one.get("sign")]
        names = sorted({letter for side in sides for letter in side.free_symbols}, key=str)
        if len(sides) < len(meanings) or any(side.expand() == 0 for side in sides):
            return False
        if len(names) == 1:
            found = {tuple(solutions(_plain(one)) or ()) for one in meanings}
            return len(found) == 1 and any(found == {(value,)} for values in read(story) for value in values)
        return any(len(names) == len(values) and any(all(side.subs(dict(zip(names, order))) == 0 for side in sides) for order in permutations(values)) for values in read(story))
    except (ValueError, TypeError, PolynomialError):
        return False


# ---- inside

def _plain(meaning: dict) -> dict:
    """higher_maths.py does not know every letter, such as i. With x it does. Two letters stay."""
    try:
        letter = letters.of_meaning(meaning)
    except ValueError:
        letter = None
    made = letters._meaning(meaning, letter, "x") if letter else meaning
    return {side: made[side] for side in ("left", "right", "sign") if made.get(side)}


def _answer(turn, action: str) -> dict:
    if action not in KEEPS_EXAMPLE:
        turn.book["example"] = None
    return {"heard": turn.text, "action": action, "notebook": turn.book, "say": turn.say, "slip": None, "topic": None}


def _say(turn, action: str, *sentences: str) -> str:
    turn.say += map(_part, sentences)
    return action


def _start(turn, story: str) -> str:
    """Read it back, because one word heard wrong makes another story."""
    turn.put_away()
    turn.book["story"] = story
    return _say(turn, "story", story, ASK_TWO if _has_two(story) else ASK_ONE)


def _names(story: str) -> tuple[str, ...]:
    return names_in(story) or NAMES[:len(tamil_stories.names_in(story))]


def _has_two(story: str) -> bool:
    return any(len(values) > 1 for values in read(story))


def _is_equation(heard: str) -> bool:
    return bool(parse(letters.change(heard, letters.letter_in(heard) or "x", "x")) or higher._Higher(heard, {"lines": []}, None, ENGLISH, [])._read(heard))


def _asks_another(heard: str) -> bool:
    new = higher._NEW.match(heard)
    return bool(new and not re.search(r"\w", heard[new.end():]) and not re.search(r"\b(?:new|my)\b", new[0].lower()))


def _without_lines(turn, story: str) -> str | None:
    """The student has heard the story, and has not said the equation yet. None if they said something that is not about it."""
    if higher.lesson_in(turn.book) and not _is_equation(turn.text) and (went_on := turn.in_lesson()):
        return went_on
    if turn.words & (CANCEL | PUT_BACK) and turn.words <= CANCEL | PUT_BACK | SMALL_WORDS:
        turn.book["story"] = None
        turn.tell("say_question")
        return "cancel"
    asked, (command, number) = turn.asks_for(), turn.match_command()
    if command in ("repeat", "read_line", "read_all") or turn.asks_for_question() or turn.words and turn.words <= NEXT:  # only "next" does not take their story away
        return _say(turn, "repeat", story, ASK_TWO if _has_two(story) else ASK_ONE)
    if command == "why":
        return _say(turn, "why", LESS if re.search(r"\b(?:less|fewer) than\b|\bfrom\b", story) else JOIN if _has_two(story) else BITS)
    if asked == "help" or command == "check":
        return _say(turn, "help", HELP)
    if asked == "stuck" or turn.words & {"teach", "example", "examples"} and turn.words <= higher._AROUND_TOPIC:
        return turn.teach_topic("story_of_two" if _has_two(story) else "story")
    if turn.words & (ASKS_FOR_ANSWER | ANSWER | {"equation"}) and turn.words & {"what", "whats", "tell", "give", "solve", "say", "find", "show"} and not _is_equation(turn.text):
        turn.tell("no_answers")
        turn.hint(ASK_EXAMPLE)
        return "refuse"
    return None


def _answers_in(heard: str, story: str) -> list[tuple[str, object]] | None:
    """The numbers in "it is 5", "10 and 15" or "Ravi is 15 and Meena is 10", each with the name before it. None if it is anything else."""
    text = say_digits(heard)
    if not text or _WORDS_OF_MATHS.search(heard) or _WORDS_OF_MATHS.search(text):
        return None
    if {*re.findall(f"[{tamil_stories.TAMIL_LETTERS}]+", heard)} - {*_AROUND_ANSWER, *re.findall(f"[{tamil_stories.TAMIL_LETTERS}]+", story)}:
        return None  # "எனக்கு 5 நிமிஷம் குடுங்க" is no answer
    pieces, names = re.findall(r"\d+(?:\.\d+)?|[a-z]+", text), _names(story)
    found = [piece for piece in pieces if piece[0].isdigit() or piece in names]
    numbers, named = [piece for piece in found if piece[0].isdigit()], [piece for piece in found if piece in names]
    if not numbers or len(pieces) > 4 + 6 * len(numbers):
        return None
    if len(named) != len(numbers):  # a name was heard with another spelling, so take only a name right beside its number
        beside = -1 if found[0] in names else 1
        named = [near if (near := dict(enumerate(found)).get(at + beside, "")) in names else "" for at, piece in enumerate(found) if piece[0].isdigit()]
    return [(name, value_of(tree_of(number))) for name, number in zip(named, numbers)]


def _judge(turn, story: str, said: list[tuple[str, object]]) -> str:
    """The student says the answer. We put it back in the story."""
    names = _names(story)
    for values in read(story):
        left = list(values)
        if all((value == values[names.index(name)] if name in names else value in left) and (value in left and not left.remove(value)) for name, value in said):
            if left and len(values) == 2:
                return _say(turn, "story", ONE_OF_THEM)
            _say(turn, "story", ANSWER_FITS, WELL_DONE)
            turn.hint(NEXT_ONE)
            return "story"
    return _say(turn, "story", NOT_THE_ANSWER)


def _after(turn: dict, before: dict, story: str) -> dict:
    """The normal turn is done. Does a new first line, or a second equation, fit the story? And at the end, back to the story."""
    book, lines, old = turn["notebook"], turn["notebook"]["lines"], before["lines"]
    if book.get("story") not in (None, story):  # they asked for another one
        return turn
    changed = [line for line in lines if line["status"] == "start" and line["meaning"] not in [one["meaning"] for one in old]]
    if turn["action"] in ("new", "practice") or lines and changed and higher._NEW.match(turn["heard"]):
        return {**turn, "notebook": {**book, "story": None}}
    if not changed:
        kept = {**turn, "notebook": {**book, "story": story}}
        if turn["action"] in ("add", "edit") and [part["text"] for part in turn["say"][-2:]] == [WELL_DONE, NEXT_ONE]:
            two = _has_two(story) and len({letter for line in lines for letter in higher.letters_in(_plain(line["meaning"]))}) == 1
            again = [_part(AGAIN), _part(story)]
            kept["say"][-2:] = [*again, _part(OTHER_ONE)] if two else [*({**part, "hint": AGAIN} for part in again), *turn["say"][-2:]]  # one hint for every story, so only the first one is read again
        return kept
    meanings = [line["meaning"] for line in lines if line["status"] == "start"]
    if not old and all(re.fullmatch(r"[a-z]", one["left"]) and is_plain(one["right"]) for one in map(_plain, meanings)):  # "x = 5" is the answer, not the equation
        talk = higher._Higher(turn["heard"], {**before}, None, ENGLISH, [])
        return _answer(talk, _judge(talk, story, [("", value) for one in meanings for value in solutions(_plain(one))]))
    if not fits(story, meanings):
        talk = higher._Higher(turn["heard"], {**before}, None, ENGLISH, [])
        for line in changed:
            talk.equation(line["meaning"])
        talk.maths(NOT_THIS, "centre")
        talk.hint(ASK_WHY)
        return _answer(talk, "story")
    at = max(number for number, part in enumerate(turn["say"]) if part["side"] == "right") + 1
    return {**turn, "notebook": {**book, "story": story}, "say": [*turn["say"][:at], _part(FITS), *turn["say"][at:]]}


def _part(text: str) -> dict:
    return {"text": text, "language": TAMIL if tamil_stories.IS_TAMIL.search(text) else ENGLISH, "side": "centre"}
