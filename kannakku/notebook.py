"""The student's notebook: lines, edits, undo and spoken commands.

take_turn() handles one spoken line and follows "Turn order" in CLAUDE.md. Nothing is stored here:
the browser keeps the notebook and sends it with every turn.
"""

import re

from kannakku import meaning
from kannakku.checker import check
from kannakku.parser import WORDS, parse, read_side
from kannakku.speech import ask_which, say_side

MAX_LINES = 50
MAX_HISTORY = 20
MAX_TEXT = 200  # characters in one spoken line

REPLY_LANGUAGE = "en-IN"  # shortcut: replies are English only, add Tamil wording if testers ask
UNCLEAR = "I didn't get that. Please say it again."
NO_ANSWERS = "I can't give the answer or the next step. I can read your lines or check them."

# ---------------------------------------------------------------- word lists
# Tamil speakers: correct or add spellings here.

EDIT = set("edit change replace maathu maaththu maatru மாத்து மாற்று எடிட்".split())
CANCEL = set("no nope undo illa illai vendam cancel இல்ல இல்லை வேண்டாம் நோ அன்டூ".split())
ASKS_FOR_ANSWER = set("answer answers solve solution hint next vidai badhil adutha விடை பதில் அடுத்த".split())

COMMANDS = {
    "read": "read say tell padi sollu vaasi படி சொல்லு வாசி ரீட்",
    "all": "all everything ellam ellaam எல்லாம்",
    "what": "what whats enna என்ன",
    "repeat": "repeat again marupadi thirumba மறுபடி திரும்ப ரிப்பீட்",
    "check": "check right sariya sari correct சரியா செக்",
    "undo": "undo அன்டூ",
    "no": "no nope illa illai vendam remove delete இல்ல இல்லை வேண்டாம் நோ",
}
KIND = {word: kind for kind, words in COMMANDS.items() for word in words.split()}

SMALL_WORDS = set("the a please me my to as of that it this is line lines லைன் number pannu pannunga la ah "
                  "பண்ணு பண்ணுங்க".split())
LINE = set("line லைன் vari வரி".split())
LINE_NUMBER = set("no number".split())
LAST = set("last kadaisi கடைசி".split())
ORDINALS = {word: number for number, words in enumerate((
    "first 1st mudhal muthal முதல் முதலாவது", "second 2nd rendavadhu rendaavadhu ரெண்டாவது இரண்டாவது",
    "third 3rd moonavadhu moonaavadhu மூணாவது மூன்றாவது", "fourth 4th naalavadhu naalaavadhu நாலாவது நான்காவது",
    "fifth 5th anjavadhu anjaavadhu அஞ்சாவது ஐந்தாவது", "sixth 6th aaravadhu ஆறாவது", "seventh 7th ezhavadhu ஏழாவது",
    "eighth 8th ettavadhu எட்டாவது", "ninth 9th", "tenth 10th pathavadhu பத்தாவது"), start=1) for word in words.split()}

ANSWERS = {**{word: n - 1 for word, n in ORDINALS.items() if n <= 2}, "1": 0, "2": 1, "whole": 0}
ANSWER_SMALL_WORDS = set("the one i mean meant option meaning is it yes of".split())

# What the AI may ask for when our rules fail. Nothing here can remove or change a line by itself.
AI_ACTIONS = {"read_all", "read_line", "repeat", "check", "edit"}

_TOKEN = re.compile(r"\d+(?:st|nd|rd|th)?|[a-z]+|[\u0B80-\u0BFF]+")


# ---------------------------------------------------------------- the notebook itself

def empty() -> dict:
    return {"lines": [], "pending": None, "history": []}


def load(data) -> dict:
    """Check a notebook from the browser, and work out every status again. Raises ValueError."""
    try:
        history = data["history"]
        if not isinstance(history, list) or len(history) > MAX_HISTORY:
            raise ValueError("bad history")
        lines = _load_lines(data["lines"])
        return {"lines": _with_statuses(lines), "pending": _load_pending(data["pending"], len(lines)),
                "history": [_load_lines(old) for old in history]}
    except (KeyError, TypeError) as error:
        raise ValueError("bad notebook") from error


def _load_lines(lines) -> list[dict]:
    if not isinstance(lines, list) or len(lines) > MAX_LINES:
        raise ValueError("bad lines")
    return [_line(i, _load_text(line["heard"]), _load_meaning(line["meaning"])) for i, line in enumerate(lines, 1)]


def _load_pending(pending, line_count: int) -> dict | None:
    if pending is None:
        return None
    options, replace_id = pending["options"], pending["replace_id"]
    if replace_id is not None and not (type(replace_id) is int and 1 <= replace_id <= line_count):
        raise ValueError("bad line number")
    if not isinstance(options, list) or len(options) not in (0, 2) or (not options and replace_id is None):
        raise ValueError("bad options")
    return {"heard": _load_text(pending["heard"]), "options": [_load_meaning(o) for o in options],
            "replace_id": replace_id}


def _load_text(text) -> str:
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        raise ValueError("bad text")
    return text


def _load_meaning(data) -> dict:
    read_side(data["left"])
    read_side(data["right"])
    return {"left": data["left"], "right": data["right"]}


def _line(line_id: int, heard: str, line_meaning: dict) -> dict:
    return {"id": line_id, "heard": heard, "meaning": line_meaning, "status": "unverified"}


def _with_statuses(lines: list[dict]) -> list[dict]:
    """Check every line against the last line that was right. Line 1 is the question."""
    checked: list[dict] = []
    last_right = None
    for line in lines:
        status = check(last_right, line["meaning"]) if last_right else "start"
        if status in ("start", "ok"):
            last_right = line["meaning"]
        checked.append({**line, "status": status})
    return checked


# ---------------------------------------------------------------- one turn

def take_turn(heard: str, notebook: dict, audio: bytes | None = None, read_command=None) -> dict:
    """Handle one spoken line. notebook must come from load() or empty()."""
    text = heard.strip()
    turn = _Turn(text, notebook, audio)
    if not text:
        action = turn.unclear("I didn't hear anything. Please say it again.")
    elif len(text) > MAX_TEXT:
        action = turn.unclear()
    elif notebook["pending"]:
        action = turn.answer_question()
    elif turn.words & EDIT:
        action = turn.edit()
    elif meanings := parse(text):
        action = turn.accept(meanings, text, replace_id=None)
    else:
        action = turn.command(read_command)
    return {"heard": text, "action": action, "notebook": turn.book, "say": turn.say}


class _Turn:
    """One turn. Each method changes the notebook, adds to what we say, and returns the action's name."""

    def __init__(self, text: str, notebook: dict, audio: bytes | None):
        self.text, self.book, self.audio = text, notebook, audio
        self.say: list[dict] = []
        self.tokens = list(_TOKEN.finditer(text.lower())) if len(text) <= MAX_TEXT else []
        self.words = {token[0] for token in self.tokens}

    # ---- speaking

    def speak(self, text: str, side: str = "centre") -> None:
        self.say.append({"text": text, "language": REPLY_LANGUAGE, "side": side})

    def unclear(self, message: str = UNCLEAR) -> str:
        """Nothing changes. If we were waiting for a reply, ask again."""
        self.speak(message)
        self.ask()
        return "unclear"

    def ask(self) -> None:
        pending = self.book["pending"]
        if pending and pending["options"]:
            self.speak(ask_which(pending["options"]))
        elif pending:
            self.speak(f"Say the new line {pending['replace_id']}.")

    def read(self, line: dict) -> None:
        """Read the stored meaning, never the heard words, then its status."""
        self.speak(f"Line {line['id']}.")
        self.speak(say_side(read_side(line["meaning"]["left"])), "left")
        self.speak("equals")
        self.speak(say_side(read_side(line["meaning"]["right"])) + ".", "right")
        if line["status"] == "ok":
            self.speak(f"Matches line {self.compared_with(line)}.")
        elif line["status"] == "check":
            self.speak(f"Check line {line['id']}.")
        elif line["status"] == "unverified":
            self.speak("I can't verify that step.")
        elif check(line["meaning"], line["meaning"]) == "unverified":
            self.speak("I can't check steps for this kind of question.")

    def compared_with(self, line: dict) -> int:
        return max(ln["id"] for ln in self.book["lines"] if ln["id"] < line["id"] and ln["status"] in ("start", "ok"))

    # ---- changing lines

    def change(self, lines: list[dict], remember: bool = True) -> None:
        """Save new lines, check them all again, and say what is different."""
        old = self.book["lines"]
        if remember:
            self.book["history"] = [*self.book["history"], old][-MAX_HISTORY:]
        self.book["pending"] = None
        new = self.book["lines"] = _with_statuses(lines)
        if len(new) < len(old):
            self.speak(f"Removed line {len(old)}.")
            return
        different = [i for i in range(len(new)) if i >= len(old) or new[i]["meaning"] != old[i]["meaning"]]
        for i in different:
            self.read(new[i])
        for i in range(different[-1] + 1 if different else 0, len(new)):
            status = new[i]["status"]
            if status != old[i]["status"]:
                self.speak({"ok": f"Line {i + 1} matches now.", "check": f"Check line {i + 1}."}
                           .get(status, f"I can't verify line {i + 1}."))

    def accept(self, meanings: list[dict], heard: str, replace_id: int | None) -> str:
        """Add or replace a line. With two meanings, let meaning.py choose or ask the student."""
        if len(meanings) == 2:
            choice = meaning.choose(heard, meanings, self.audio)
            if choice is None:
                self.book["pending"] = {"heard": heard, "options": meanings, "replace_id": replace_id}
                self.ask()
                return "ask"
            meanings = [meanings[choice]]
        lines = self.book["lines"]
        if replace_id is None:
            if len(lines) >= MAX_LINES:
                self.book["pending"] = None
                self.speak(f"Your notebook is full. It holds {MAX_LINES} lines.")
                return "full"
            self.change([*lines, _line(len(lines) + 1, heard, meanings[0])])
            return "add"
        same = lines[replace_id - 1]["meaning"] == meanings[0]
        self.change([_line(replace_id, heard, meanings[0]) if ln["id"] == replace_id else ln for ln in lines])
        if same:
            self.read(self.book["lines"][replace_id - 1])
        return "edit"

    def undo(self) -> str:
        if not self.book["history"]:
            self.speak("There is nothing to undo.")
            return "undo"
        self.speak("Undone.")
        self.change(self.book["history"].pop(), remember=False)
        return "undo"

    def no(self) -> str:
        """Take back what was just read out: an edit goes back, otherwise the last line is removed."""
        lines, history = self.book["lines"], self.book["history"]
        if not lines:
            self.speak("Your notebook is empty.")
        elif history and len(history[-1]) == len(lines):
            self.undo()
        else:
            self.change(lines[:-1])
        return "no"

    # ---- replies to a question

    def answer_question(self) -> str:
        pending = self.book["pending"]
        if self.words and self.words <= CANCEL:
            self.book["pending"] = None
            self.speak("Cancelled. Nothing was added." if pending["replace_id"] is None else "Cancelled. Nothing changed.")
            return "cancel"
        if not pending["options"] and self.words & EDIT:
            return self.edit()
        if pending["options"]:
            picked = {ANSWERS[word] for word in self.words if word in ANSWERS}
            if len(picked) == 1 and self.words <= ANSWERS.keys() | ANSWER_SMALL_WORDS:
                return self.accept([pending["options"][picked.pop()]], pending["heard"], pending["replace_id"])
        if meanings := parse(self.text):
            return self.accept(meanings, self.text, pending["replace_id"])
        return self.unclear("I didn't get that.")

    # ---- commands

    def line_number(self) -> tuple[int | None, set[int]]:
        """Find "line 2" or "second line". Returns the number and the places of the words used."""
        words = [token[0] for token in self.tokens]
        for i, word in enumerate(words):
            if word not in LINE:
                continue
            if i and words[i - 1] in LAST:
                return len(self.book["lines"]), {i - 1, i}
            if i and words[i - 1] in ORDINALS:
                return ORDINALS[words[i - 1]], {i - 1, i}
            at = i + 2 if words[i + 1:i + 2] and words[i + 1] in LINE_NUMBER else i + 1
            if at < len(words) and (number := self._number_at(at)) is not None:
                return number, set(range(i, at + 1))
        return None, set()

    def _number_at(self, at: int) -> int | None:
        token = self.tokens[at]
        if token[0].isdecimal():
            following = self.tokens[at + 1] if at + 1 < len(self.tokens) else None
            if following and following.start() == token.end() and WORDS.get(following[0]) == "x":
                return None  # "line 2x": is it line 2, or 2x?
            return int(token[0])
        value = WORDS.get(token[0])  # shortcut: one word only, so say "line 21" and not "line twenty one"
        return value if isinstance(value, int) else None

    def line_exists(self, number: int) -> bool:
        if 1 <= number <= len(self.book["lines"]):
            return True
        self.speak(f"There is no line {number}." if self.book["lines"] else "Your notebook is empty.")
        return False

    def edit(self) -> str:
        """"Edit line 2" asks for the new line. "Edit line 2. Three x equals 21" replaces it at once."""
        number, used = self.line_number()
        if number is None:
            return self.unclear("Say edit line, then the line number.")
        if not self.line_exists(number):
            return "unclear"
        used |= {i for i, token in enumerate(self.tokens) if token[0] in EDIT}
        kept = [i for i in range(len(self.tokens)) if i not in used]
        while kept and self.tokens[kept[0]][0] in SMALL_WORDS:
            kept.pop(0)
        while kept and self.tokens[kept[-1]][0] in SMALL_WORDS:
            kept.pop()
        rest = self.text.lower()
        for i, token in enumerate(self.tokens):
            if i not in kept:
                rest = rest[:token.start()] + " " * len(token[0]) + rest[token.end():]
        rest = " ".join(rest.split()).strip(" ,.:")
        if meanings := parse(rest):
            return self.accept(meanings, rest, number)
        self.book["pending"] = {"heard": self.text, "options": [], "replace_id": number}
        if kept:
            return self.unclear("I didn't get that.")
        self.ask()
        return "ask"

    def command(self, read_command) -> str:
        if self.words & ASKS_FOR_ANSWER:
            self.speak(NO_ANSWERS)
            return "refuse"
        action, number = self.match_command()
        if action is None and read_command:
            action, number = self.ask_ai(read_command)
        if action is None or (number is not None and not self.line_exists(number)):
            return self.unclear() if action is None else "unclear"
        return self.run(action, number)

    def match_command(self) -> tuple[str | None, int | None]:
        """Match a command by rules. Every word must be known, so a longer request is never half obeyed."""
        number, used = self.line_number()
        others = [token[0] for i, token in enumerate(self.tokens) if i not in used and token[0] not in SMALL_WORDS]
        if any(word not in KIND for word in others):
            return None, None
        kinds = {KIND[word] for word in others}
        if number is not None:
            kinds -= {"read", "what", "repeat"}
            if not kinds:
                return "read_line", number
            if kinds == {"check"}:
                return "check", number
            if kinds == {"no"} and number == len(self.book["lines"]):
                return "no", None
            return None, None
        if kinds - {"repeat"} in ({"undo"}, {"no"}):
            return (kinds - {"repeat"}).pop(), None
        if "check" in kinds and kinds <= {"check", "repeat", "all", "what"}:
            return "check", None
        if kinds & {"repeat", "what"} and kinds <= {"repeat", "what", "read"}:
            return "repeat", None
        if kinds and kinds <= {"read", "all"}:
            return "read_all", None
        return None, None

    def ask_ai(self, read_command) -> tuple[str | None, int | None]:
        """Use the AI's action only if it is on our list. Its words are never spoken."""
        reply = read_command(self.text, len(self.book["lines"]))
        if not isinstance(reply, dict):
            return None, None
        action, number = reply.get("action"), reply.get("line")
        if not isinstance(action, str) or action not in AI_ACTIONS:
            return None, None
        if type(number) is not int or not 1 <= number <= len(self.book["lines"]):
            number = None
        if action in ("read_line", "edit") and number is None:
            return None, None
        return action, number if action in ("read_line", "edit", "check") else None

    def run(self, action: str, number: int | None) -> str:
        lines = self.book["lines"]
        if action == "undo":
            return self.undo()
        if action == "no":
            return self.no()
        if not lines:
            self.speak("Your notebook is empty.")
        elif action == "edit":
            self.book["pending"] = {"heard": self.text, "options": [], "replace_id": number}
            self.ask()
            return "ask"
        elif action == "check":
            self.say_check(lines if number is None else [lines[number - 1]], one=number is not None)
        elif action == "read_all":
            for line in lines:
                self.read(line)
        else:
            self.read(lines[-1] if action == "repeat" else lines[number - 1])
        return action

    def say_check(self, lines: list[dict], one: bool) -> None:
        if not one:
            if len(lines) == 1:
                return self.speak("There is no step to check yet.")
            if all(line["status"] in ("start", "ok") for line in lines):
                return self.speak("Every line matches.")
        for line in lines:
            if line["status"] == "check":
                self.speak(f"Check line {line['id']}.")
            elif line["status"] == "unverified":
                self.speak(f"I can't verify line {line['id']}.")
            elif one:
                self.speak("Line 1 is the question." if line["status"] == "start"
                           else f"Line {line['id']} matches line {self.compared_with(line)}.")
