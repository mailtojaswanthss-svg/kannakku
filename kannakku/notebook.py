"""The student's notebook: lines, edits, undo and spoken commands.

take_turn() handles one spoken line and follows "Turn order" in CLAUDE.md. Nothing is stored here:
the browser keeps the notebook and sends it with every turn.
"""

import re

from fractions import Fraction
from math import gcd

from kannakku import everyday, letters, meaning, practice
from kannakku.checker import check, has_x, is_equal, side_at_answer
from kannakku.languages import MORE, ask_phrases, command_words
from kannakku.moves import find_moves, fits
from kannakku.parser import FILLERS, LETTERS, WORDS, beyond, parse, read_side, tidy
from kannakku.progress import KINDS, OTHER, slip_to_practise, summary
from kannakku.replies import ENGLISH, TAMIL, mistake, reply
from kannakku.slips import find_slip, is_unrelated
from kannakku.speech import ask_which, say_side, say_value

MAX_LINES = 50
MAX_HISTORY = 20
MAX_TEXT = 200  # characters in one spoken line
# English only, because nobody has checked these in another language yet. They are recorded (page_voice.py).
FIRST_STEP = "Now say your first step."
ASK_WHY = "To hear where to look, say, why."
ASK_EXAMPLE = "To hear an example, say, I'm stuck."
NOT_AN_EQUATION = "I didn't get that. Say an equation, like, 2 x plus 5 equals 15. Or say, help."
WHAT_IS_X = "x is a number we don't know yet. Your steps help you find it."  # English in every language, until a speaker writes the others
WELL_DONE = "Well done! This question is finished."
NEXT_ONE = "For another one, say, next question."  # always a hint, so the page says it once in a visit
MADE_BY_US = ""  # what we "heard" for a practice question
PLAYED = ["2x+5=15", "2x=20"]  # the two lines of "Play an example". They are also in static/story.js

# ---------------------------------------------------------------- word lists
# Tamil speakers: correct or add spellings here. The other languages have their own files in kannakku/languages.


def _more(*names: str) -> set[str]:
    return {tidy(word) for name in names for word in command_words(name)}


EDIT = set("edit change replace maathu maaththu maatru maathunga maathanum மாத்து மாற்று மாத்துங்க மாற்றுங்க "
           "மாத்தணும் மாற்றணும் எடிட்".split()) | _more("edit")
PUT_BACK = set("pazhayapadi பழையபடி".split()) | _more("put_back")  # "pazhayapadi maathu" is undo, not edit
DROP = set("undo cancel அன்டூ".split()) | _more("undo")  # not a plain "no"
CANCEL = set("no nope undo illa illai vendam venam cancel இல்ல இல்லை வேண்டாம் வேணாம் நோ அன்டூ".split()) | _more("cancel", "undo")
ASKS_FOR_ANSWER = set("answer answers solve solution next vidai badhil adutha aduthu evlo evvalavu "
                      "விடை பதில் அடுத்த அடுத்து எவ்வளவு எவ்ளோ".split()) | _more("refuse")

# "Is my answer right?" asks for a check, not for the answer. "Sariya" asks it without "my"
ANSWER = set("answer answers solution vidai badhil விடை பதில்".split()) | _more("answer")
MINE = set("my i is are am en ennoda sariya என் என்னோட சரியா".split()) | _more("mine")
AROUND_EQUATION = MINE - {"is"} | _more("is_there")  # "my answer is x = 5", "मेरा जवाब है x = 5"
# "Solve 2x + 5 = 15", "find the value of x if 2x + 5 = 15". The last part keeps the x of "find x + 3 = 9"
SOLVE = re.compile(r"\b(?:" + everyday.SOLVING + "|"
                   r"(?:(?:can|could|will) you )?(?:please )?(?:help me )?(?:solve|find|what is|what s))\b(?: this)?(?: equation| question| problem)?(?: out)?(?: for)?(?: the value of)?"
                   r"(?: x\b(?! *[-+*/=]| (?:plus|minus|equals?|into|by|is)\b))?(?:,| if\b| when\b| in\b| where\b)?")

COMMANDS = {
    "read": "read say tell padi padinga sollu sollunga vaasi படி படிங்க படிச்சு சொல்லு சொல்லுங்க வாசி வாசிங்க "
            "காட்டு காட்டுங்க ரீட்",
    "all": "all everything full ellam ellaam ella எல்லாம் எல்லா எல்லாத்தையும் முதல்ல ஃபுல்லா முழுசா",
    "what": "what whats enna என்ன",
    "repeat": "repeat again marupadi thirumba thiruppi innoru மறுபடி மறுபடியும் திரும்ப திரும்பவும் திருப்பி இன்னொரு சொன்ன சொன்னீங்க ரிப்பீட்",
    "check": "check right sariya sari correct சரியா சரியான சரியான்னு செக்",
    "mistake": "mistake wrong thappu தப்பு",
    "why": "why y hint en yen ean ethukku kaaranam ஏன் ஏன்னு எதுக்கு காரணம் ஹிண்ட்",
    "where": "where enga எங்க எங்கே",
    "give": "give kudu kudunga குடு குடுங்க கொடு கொடுங்க",
    "is_there": "இருக்கு இருக்கா இருக்கான்னு",
    "undo": "undo அன்டூ",
    "no": "no nope illa illai vendam venam remove delete இல்ல இல்லை வேண்டாம் வேணாம் நீக்கு நீக்குங்க அழி அழிச்சிடு அழிச்சிடுங்க நோ",
}
# Asking for a practice question: "give me a question", "innoru kanakku", "practice"
PRACTICE = set("quiz skip practice practise payirchi பயிற்சி ப்ராக்டிஸ்".split()) | _more("practice")
QUESTION = set("question questions sum problem kanakku kelvi கணக்கு கணக்கை கேள்வி கொஸ்டின்".split()) | _more("question")
GIVE = set("give want need another more next oru kudu kudunga kodu venum innoru adutha aduthu ஒரு குடு குடுங்க கொடு கொடுங்க "
           "தா தாங்க வேணும் இன்னொரு இன்னும் அடுத்த அடுத்து கேளு கேளுங்க".split()) | _more("give", "more")
# The kinds of sum without x that they can ask for: "a fraction question", "division practice"
SUM_KINDS = {"add_fractions": set("fraction fractions pinnam pinna பின்னம் பின்ன பின்னத்துல ஃப்ராக்ஷன்".split()) | _more("fractions"),
             "long_division": set("division divisions dividing vaguthal வகுத்தல் டிவிஷன்".split()) | _more("division")}
SUM_WORDS = set().union(*SUM_KINDS.values())
AROUND = _more("around")  # me, a, my, show
# Starting their own question: "new question", "start over". Not "clear everything", because teachers ask "everything clear?"
NEW = set("new different pudhu puthu vera நியூ புது புதிய வேற வேறு".split()) | _more("new")
START = set("start begin aarambi aarambikalam ஆரம்பி ஆரம்பிங்க ஆரம்பிக்கலாம் ஸ்டார்ட்".split()) | _more("start")
AFRESH = set("over fresh pudhusa puthusa புதுசா".split())  # with START
AGAIN = set("again marupadi thirumba மறுபடி மறுபடியும் திரும்ப திரும்பவும் திருப்பி".split()) | _more("repeat")  # with START
A = {"oru", "ஒரு"}  # "a new question" is theirs. "A question", without "new", asks us for one
NEXT = {tidy(word) for word in f"next adutha aduthu அடுத்த அடுத்து {' '.join(ask_phrases('next'))}".split()}
ENOUGH_FOR_PRACTICE = PRACTICE | QUESTION | GIVE | AROUND | NEW | START | set("one i sollu sollunga enakku எனக்கு சொல்லு சொல்லுங்க".split())
ENOUGH_FOR_NEW = ENOUGH_FOR_PRACTICE | AFRESH | set("we can let lets s now podalam போடலாம்".split())
YES = set("yes yeah yep sure ok okay aama aamaam sari ஆமா ஆமாம் ஆம் சரி எஸ் யெஸ் ஓகே".split()) | _more("yes")
# Asking for a worked example: "teach me", "show me an example", "udharanam sollunga"
TEACH = set("teach example examples solli kathu udharanam utharanam சொல்லி சொல்லிக் சொல்லிக்குடு சொல்லிக்குடுங்க சொல்லித்தாங்க "
            "கத்துக்குடு கத்துக்குடுங்க உதாரணம் உதாரணத்தை எக்ஸாம்பிள் எக்சாம்பிள்".split()) | _more("teach")
ENOUGH_TO_TEACH = TEACH | QUESTION | (GIVE - ASKS_FOR_ANSWER) | AROUND | set(
    "show an one i can you how do sollu sollunga kaattu kaattunga enakku எனக்கு சொல்லு சொல்லுங்க காட்டு காட்டுங்க".split())
PROGRESS = set("progress doing improving munnetram முன்னேற்றம் முன்னேற்றத்தை ப்ராக்ரஸ் ப்ரோக்ரஸ் பண்றேன்".split()) | _more("progress")
ENOUGH_FOR_PROGRESS = PROGRESS | AROUND | set("how am i show what whats read tell en naan eppadi sollu sollunga enna என் என்னோட நான் "
                                     "எப்படி சொல்லு சொல்லுங்க காட்டு காட்டுங்க என்ன".split())
# Closes the microphone in hands-free
STOP = set("stop exit quit enough bye goodbye niruthu niruthunga nippaatu nippaatunga podhum ஸ்டாப் நிறுத்து நிறுத்துங்க நிறுத்திடு நிறுத்திடுங்க "
           "நிப்பாட்டு நிப்பாட்டுங்க போதும்".split()) | _more("stop")
ENOUGH_TO_STOP = STOP | set("listening now ok okay s சரி".split())  # s: "that's enough"
KIND = {word: kind for kind, words in COMMANDS.items() for word in {*words.split(), *_more(kind)}}

ENOUGH_TO_ASK_IF_RIGHT = MINE | ANSWER | _more("what") | set("do did get got it work working step steps so far".split()) | {
    word for word, kind in KIND.items() if kind in ("check", "is_there")}

SMALL_WORDS = set("the a please me my to as of in that it this is line lines லைன் வரி வரியும் number pannu pannunga la ah "
                  "பண்ணு பண்ணுங்க பாரு பாருங்க இருந்து தடவை முறை ஐ உம் ஆ ல".split()) | _more("small", "line")
# When a student is stuck. Each phrase is the words that must all be there, in any order
ASKS = {
    "help": "how fix; how correct; how change; made mistake; now what; what do; enna pannanum; enna panradhu; என்ன பண்றது; என்ன பண்ணனும்; don t have question; dont have question; have no question; "
            "teach algebra; teach maths; learn algebra; learn maths; did finish; is over; mudinjidha; mudinjudha; mudinjiducha; "
            "முடிஞ்சுதா; முடிஞ்சதா; முடிஞ்சிடுச்சா; help; hello; hi; hey; thank you; thanks; m done; am done; all done; finished; vanakkam; nandri; mudinjudhu; mudichitten; "
            "வணக்கம்; ஹலோ; நன்றி; முடிஞ்சது; முடிஞ்சிடுச்சு; முடிச்சிட்டேன்; commands; what can say; what should say; what do say; what to say; what can do; what should do; how use; udhavi; "
            "enna sollanum; enna pesanum; உதவி; உதவுங்க; ஹெல்ப்; என்ன சொல்லணும்; என்ன சொல்லலாம்; என்ன பேசணும்; என்ன செய்யணும்; என்ன பண்ணணும்",
    "stuck": "stuck; give up; confused; confusing; lost; don understand; dont understand; didn understand; didnt understand; not understand; "
             "not understanding; can t understand; cant understand; cannot understand; don know; dont know; no idea; explain; how do; "
             "puriyala; puriyalai; puriyavillai; theriyala; kuzhappama; புரியல; புரியலை; புரியவில்லை; புரியவே இல்ல; புரில; தெரியல; தெரியலை; "
             "தெரியவில்லை; குழப்பமா; குழப்பம்; மாட்டிக்கிட்டேன்; விளக்குங்க; ஸ்டக்",
    "explain": "let explain; will explain; ll explain; want explain; explain my; explain step; explain what did; ask me why; "
               "vilakkuren; vilakkaren; விளக்குறேன்; விளக்கறேன்; விளக்குகிறேன்",
    "hard": "too hard; so hard; very hard; really hard; is hard; s hard; too difficult; so difficult; very difficult; is difficult; s difficult; "
            "too tough; is tough; s tough; kashtama; கஷ்டமா; கஷ்டம்; கடினமா; கடினம்",
    "mistakes": "my mistakes; practise mistakes; practice mistakes; practise mistake; practice mistake; keep mistakes; keep mistake; always mistakes",
    "like_this": "another like this; more like this; one like this; question like this; another similar; similar question; similar one; same kind",
    "harder": "harder; tougher; hard one; hard question; difficult one; difficult question",
    "easier": "easier; simpler; easy please; easy one; easy question; easy sum; easy problem; ஈஸியான; சுலபமான; எளிதான; ஈஸியா குடுங்க",
    "slower": "slower; slowly; slow; too fast; so fast; medhuva; medhuvaa; மெதுவா; மெதுவாக; நிதானமா; ஸ்லோ; ஸ்லோவா; ரொம்ப வேகமா",
    "faster": "faster; too slow; normal speed; speak fast; talk fast; வேகமா பேசுங்க; வேகமா சொல்லுங்க; பழைய வேகத்துல",
}
AROUND_ASKS = SMALL_WORDS | AROUND | QUESTION | _more("read") | {tidy(word) for word in " ".join(ask_phrases("fill")).split()} | set(
    "ipo ippo i am m im is s it an one some have can could you u now here too so very really at all with for and maths math say tell speak talk go be bit little "
    "what to do don t how did step steps let last app kannakku voice again romba konjam enna idhu enakku naan iruku irukku sollunga pesunga எனக்கு ரொம்ப கொஞ்சம் என்ன இது "
    "இந்த நான் இருக்கு இதுல ஒண்ணும் எதுவும் இப்போ எப்படி போடறதுன்னு சொல்லு சொல்லுங்க பேசு பேசுங்க".split())
_PHRASES = [(frozenset(tidy(phrase).split()), kind) for kind, words in ASKS.items() for phrase in [*words.split(";"), *ask_phrases(kind)]]
_PHRASES.sort(key=lambda pair: -len(pair[0]))  # the longest first: "too slow" is not "slow"
AROUND_MISTAKES = set("practise practice my i m keep always make making doing sign signs bracket brackets same the a me let s want to again now some on with "
                      "question questions for from please ok okay can we".split())  # not "tell" or "what", which ask to hear them
FINISHED = set("finish finished done over mudinjidha mudinjudha mudinjiducha mudinjudhu mudichitten முடிஞ்சுதா முடிஞ்சதா முடிஞ்சிடுச்சா முடிஞ்சது முடிஞ்சிடுச்சு முடிச்சிட்டேன்".split())
GREETING = set("hello hi hey vanakkam வணக்கம் ஹலோ".split())
# English only: "read the left side", "what is on the right of line 1"
SIDES = {"left": "left", "lhs": "left", "right": "right", "rhs": "right"}
ASKS_TO_HEAR = set("read say tell repeat what whats hear".split())
ONLY_A_SIDE = SIDES.keys() | {"side", "the", "and", "now", "what", "about"}  # "right side", after they heard the left one
ENOUGH_FOR_SIDE = SIDES.keys() | ASKS_TO_HEAR | SMALL_WORDS | set("side hand on is s i want again now only just there".split())
# "What changed?", "what is different from line 1", "what did I do"
CHANGED = set("changed different difference".split())
ENOUGH_FOR_CHANGED = CHANGED | SMALL_WORDS | set("what whats is s has have did do i change from between and last two lines tell now just".split())
ON = NEXT | YES | set("continue ready then done ரெடி அப்புறம்".split())  # hear the next step of an example
ENOUGH_TO_GO_ON = ON | SMALL_WORDS | AROUND | set("step on go s what i am and ஸ்டெப் படி என்ன சொல்லு சொல்லுங்க நான்".split())
# An example stays open after these. After anything else the student is back at their own work
KEEPS_EXAMPLE = {"example", "help", "repeat", "read_line", "read_all", "check", "why", "slower", "faster", "progress", "refuse", "unclear", "stop"}
# "What did you do to get your last line?" stays open after these
KEEPS_EXPLAIN = KEEPS_EXAMPLE - {"example", "help"} | {"explain"}

KEEPS_TOPIC = {"unclear", "slower", "faster"}  # after these, "say it another way" still has something to explain

LINE = set("line லைன் லைனை vari வரி வரியை வரியும்".split()) | _more("line")
LINE_NUMBER = set("no number".split())
BEFORE_A_LINE = MINE | set("the and so ok okay then now".split())
# Not "start this line again", which is about one line
ENOUGH_TO_START_AGAIN = START | AGAIN | (SMALL_WORDS - LINE) | set("we can let lets s i want now".split())
ENOUGH_TO_START = START | (SMALL_WORDS - LINE) | set("we can let lets s i want now ok okay".split())
ENOUGH_FOR_NEXT = NEXT | (SMALL_WORDS - LINE) | set("ok okay and then now".split())
SIGN = set("sign signs சைன் சைனு குறி".split())
CHANGES = EDIT | set("changes changed changing maaruthu maarudhu maarum மாறுது மாறும் மாறுச்சு".split())
ENOUGH_ABOUT_SIGN = SIGN | CHANGES | (SMALL_WORDS - LINE) | set("did do does we you i is it when".split()) | {w for w, kind in KIND.items() if kind == "why"}
HINT = {tidy(word) for word in "hint ஹிண்ட் हिंट হিন্ট હિન્ટ ಹಿಂಟ್ ഹിന്റ് ହିଣ୍ଟ ਹਿੰਟ హింట్".split()}  # all are also in "why"
X = {word for word, value in WORDS.items() if value == "x"}
MEANS = set("mean means meaning na endral endraal enral னா ன்னா என்றால் அப்படின்னா".split())
X_MEANS = {word + "னா" for word in X}
ENOUGH_ABOUT_X = X | X_MEANS | MEANS | QUESTION | (SMALL_WORDS - LINE) | set("is s does what whats enna என்ன".split())
LAST = set("last kadaisi கடைசி".split()) | _more("last")
ORDINALS = {word: number for number, words in enumerate((
    "first 1st mudhal muthal முதல் முதலாவது", "second 2nd rendavadhu rendaavadhu ரெண்டாவது இரண்டாவது",
    "third 3rd moonavadhu moonaavadhu மூணாவது மூன்றாவது", "fourth 4th naalavadhu naalaavadhu நாலாவது நான்காவது",
    "fifth 5th anjavadhu anjaavadhu அஞ்சாவது ஐந்தாவது", "sixth 6th aaravadhu ஆறாவது", "seventh 7th ezhavadhu ஏழாவது",
    "eighth 8th ettavadhu எட்டாவது", "ninth 9th", "tenth 10th pathavadhu பத்தாவது"), start=1) for word in words.split()}
for _language in MORE.values():
    ORDINALS |= {tidy(word): number for number, words in enumerate(_language.ORDINALS, start=1) for word in words.split()}
# 2वीं, 2వ, 2ನೇ. The longest first, or 2వది would be read as 2వ and a part of a word
_ENDINGS = sorted((tidy(ending) for language in MORE.values() for ending in language.ORDINAL_ENDINGS.split()), key=len, reverse=True)
ORDINALS |= {f"{n}{dash}{ending}": n for n in range(1, MAX_LINES + 1) for dash in ("", "-") for ending in ("வது", "ஆவது", *_ENDINGS)}

WHOLE = set("whole entire muzhusa முழுசா पूरा".split())  # the first of the two meanings is always "the whole of ..."
ANSWERS = {**{word: n - 1 for word, n in ORDINALS.items() if n <= 2}, "1": 0, "2": 1, **dict.fromkeys(WHOLE, 0)}
ANSWER_SMALL_WORDS = set("the thing one i mean meant option meaning is it yes of தான் அது".split()) | _more("answer_small")

# What the AI may ask for when our rules fail. Nothing here can remove or change a line by itself.
AI_ACTIONS = {"read_all", "read_line", "repeat", "check", "edit", "help", "stuck", "slower", "step"}

_TOKEN = re.compile(rf"\d+(?:st|nd|rd|th|-?ஆ?வது|-?(?:{'|'.join(_ENDINGS)})(?![{LETTERS}]))?|[a-z]+|[{LETTERS}]+")


# ---------------------------------------------------------------- the notebook itself

def empty() -> dict:
    return {"lines": [], "pending": None, "history": [], "example": None, "explain": False}


def load(data) -> dict:
    """Check a notebook from the browser, and work out every status again. Raises ValueError."""
    from kannakku import graphs, story_talk
    book = _load(data)
    if data.get("story") is not None:
        book["story"] = story_talk.load_story(data["story"])
    if data.get("graph") is not None:
        book["graph"] = graphs.load_graph(data["graph"], book)
    return book


def _load(data) -> dict:
    from kannakku import higher  # here, because it imports from this file
    try:
        if any(higher.is_ours(lines) for lines in [data["lines"], *data["history"]]) or higher.lesson_in(data):
            return higher.load_higher(data)
        history = data["history"]
        if not isinstance(history, list) or len(history) > MAX_HISTORY:
            raise ValueError("bad history")
        lines = _load_lines(data["lines"])
        book = letters.inward({"lines": lines, "pending": _load_pending(data["pending"], len(lines)),
                               "history": [_load_lines(old) for old in history], "example": _load_example(data.get("example")),
                               "explain": data.get("explain") is True})
        return letters.outward({**book, "lines": _with_statuses(book["lines"])}, letters.of_lines(book["lines"]) or "x")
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
    if not isinstance(options, list) or len(options) not in (0, 2):
        raise ValueError("bad options")
    checked = {"heard": _load_text(pending["heard"]), "options": [_load_meaning(o) for o in options], "replace_id": replace_id}
    if "purpose" in pending:
        if not options or pending["purpose"] not in ("edit", "new", "add") or (pending["purpose"] == "edit") != (replace_id is not None):
            raise ValueError("bad clarification")
        checked["purpose"] = pending["purpose"]
    if "confirm" in pending:
        if options or pending.get("line") is not None or pending["confirm"] not in ("add", "edit", "new"):
            raise ValueError("bad confirmation")
        if (pending["confirm"] == "edit") != (replace_id is not None):
            raise ValueError("bad target")
        checked["confirm"] = pending["confirm"]
        if "proposal" in pending:
            checked["proposal"] = _load_meaning(pending["proposal"])
        elif pending["confirm"] != "new":
            raise ValueError("missing proposal")
    if pending.get("line") is not None:
        if options or replace_id is not None:
            raise ValueError("bad line")
        checked["line"] = _load_meaning(pending["line"])
    return checked


def _load_example(example) -> dict | None:
    """An example that waits for "next"."""
    if example is None:
        return None
    question, step = _load_meaning(example["question"]), example["step"]
    if type(step) is not int or not 0 <= step < len(practice.steps_of(_with_x(question))):
        raise ValueError("bad example")
    return {"question": question, "step": step}


def _load_text(text) -> str:
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        raise ValueError("bad text")
    return text


def _load_meaning(data) -> dict:
    meaning_with_x = _with_x(data)
    read_side(meaning_with_x["left"])
    read_side(meaning_with_x["right"])
    return {"left": data["left"], "right": data["right"]}


def _with_x(data) -> dict:
    letter = letters.of_meaning(data) or "x"
    return {side: data[side].replace(letter, "x") if isinstance(data[side], str) else data[side] for side in ("left", "right")}


def _line(line_id: int, heard: str, line_meaning: dict) -> dict:
    return {"id": line_id, "heard": heard, "meaning": line_meaning, "status": "unverified"}


def _with_statuses(lines: list[dict]) -> list[dict]:
    """Check every line against the last line that was right. Line 1 is the question."""
    checked: list[dict] = []
    last_right = None
    for line in lines:
        status = _status(line["meaning"], last_right)
        if status in ("start", "ok") and has_x(line["meaning"]):
            last_right = line["meaning"]
        row = {**line, "status": status}
        row.pop("depends_on", None)  # never trust a previous evaluation after an edit
        if status == "check" and has_x(line["meaning"]):
            above = _above(checked, len(checked) + 1)
            if above and above["status"] == "check" and check(above["meaning"], line["meaning"]) == "ok":
                # Keep the global verdict for progress and completion, but distinguish a valid local step.
                row["depends_on"] = above.get("depends_on", above["id"])
        checked.append(row)
    return checked


def _status(line_meaning: dict, last_right: dict | None) -> str:
    if has_x(line_meaning):
        return check(last_right, line_meaning) if last_right else "start"
    equal = is_equal(line_meaning)  # a sum such as 2 + 3 = 5 is right or wrong by itself
    if equal is False and last_right and check(last_right, last_right) == "unverified":
        return "unverified"  # x = x + 1 does lead to 0 = 1
    return {True: "ok", False: "check", None: "unverified"}[equal]


def _above(lines: list[dict], number: int) -> dict | None:
    """The nearest line with x above this one. A sum on the side does not count."""
    return next((line for line in reversed(lines[:number - 1]) if has_x(line["meaning"])), None)


def _slip(lines: list[dict], number: int) -> tuple[str, str] | None:
    """What went wrong between this line and the last right one, or the one above it?"""
    line = lines[number - 1]["meaning"]
    right = [row for row in lines[:number - 1] if row["status"] in ("start", "ok")]
    for above in (_above(right, len(right) + 1), _above(lines, number)):
        if above and check(above["meaning"], line) == "check" and (slip := find_slip(above["meaning"], line)):
            return slip
    return None


def _is_plain(side) -> bool:
    """A finished number: 5, -5 or 1/2. Not 10/2, which can still be worked out."""
    if isinstance(side, tuple) and len(side) == 2:
        side = side[1]
    if isinstance(side, tuple) and side[0] == "/" and all(isinstance(part, Fraction) for part in side[1:]):
        return side[2] > 1 and gcd(int(side[1]), int(side[2])) == 1
    return isinstance(side, Fraction)


def _is_answer(line_meaning: dict) -> bool:
    """x alone with a plain number, such as x = 5."""
    sides = [read_side(line_meaning[side]) for side in ("left", "right")]
    return "x" in sides and any(_is_plain(side) for side in sides)


# ---------------------------------------------------------------- one turn

def take_turn(heard: str, notebook: dict, audio: bytes | None = None, read_command=None,
              language: str = ENGLISH, choices: list[str] = (), *args, **more) -> dict:
    """One spoken line. A graph, a word problem, harder maths, or an equation with one letter."""
    from kannakku import graphs, story_talk, tamil_maths
    if language == TAMIL and len(heard) <= MAX_TEXT:
        turn = tamil_maths.take_turn(heard, notebook, lambda text: take_turn(text, notebook, audio, read_command, ENGLISH, choices, *args, **more))
        if turn:
            return turn
    if graphs.starts(heard, notebook, language):
        return graphs.take_turn(heard, notebook)
    if notebook.get("graph"):
        notebook = {**notebook, "graph": None}

    def normal(book: dict) -> dict:
        return _any_letter(heard, book, audio, read_command, language, choices, *args, **more)

    return story_talk.take_turn(heard, notebook, normal) if story_talk.starts(heard, notebook, language) else normal(notebook)


def _any_letter(heard: str, notebook: dict, audio: bytes | None = None, read_command=None,
                language: str = ENGLISH, choices: list[str] = (), *args, **more) -> dict:
    """One spoken line, with any letter for the unknown. _take_turn() only knows x."""
    from kannakku import higher
    if higher.starts(heard, notebook, language):
        return higher.take_turn(heard, notebook, args[0] if args else more.get("progress", ()))
    lesson = higher.lesson_in(notebook)
    # shortcut: undo can't go from here back to a question of higher.py. Keep both kinds in the history when students ask for it
    notebook = {**notebook, "history": [lines for lines in notebook["history"] if not higher.is_ours(lines)],
                "example": None if lesson else notebook.get("example")}
    book = letters.inward(notebook)
    now, pending = letters.of_lines(book["lines"]), book["pending"]
    said = letters.letter_in(heard) if len(heard) <= MAX_TEXT else None
    asked = pending.get("letter") if pending else None
    text = letters.change(heard, said or asked or now or "x", "x") if len(heard) <= MAX_TEXT else heard
    in_choices = [letters.letter_in(choice) or "x" for choice in choices]
    with_x = [letters.change(choice, letter, "x") for choice, letter in zip(choices, in_choices)]
    is_other = bool(now and (said or asked) and (said or asked) != now)
    turn = _take_turn(text, book, audio, read_command, language, with_x, *args, is_other=is_other, **more)

    if turn["action"] == "navigate":
        return {"action": "navigate", "intent": turn["intent"], "say": []}
    lines, after = turn["notebook"]["lines"], turn["notebook"]["pending"]
    letter = letters.of_lines(lines) or (now if turn["action"] == "edit" else None)
    if not letter and lines and lines[0]["heard"] != MADE_BY_US:
        chosen = lines[0]["heard"] in with_x and in_choices[with_x.index(lines[0]["heard"])]
        letter = chosen or said or asked
    letter = letter or "x"
    if after and "letter" not in after:
        after["letter"] = said or (asked if turn["action"] == "ask" else None) or letter
    spoken = after["letter"] if after and turn["action"] == "ask" else letter
    cannot = reply("only_x", language)
    for part in turn["say"]:
        if part["text"] != cannot:
            part["text"] = letters.change(part["text"], "x", spoken)
        if "maths" in part:
            part["maths"] = part["maths"].replace("x", spoken)
    after = letters.outward(turn["notebook"], letter)
    if lesson and turn["action"] in KEEPS_EXAMPLE:  # "slower", in the middle of an example of higher.py
        after["example"] = lesson
    return {**turn, "heard": heard.strip(), "notebook": after}


def _take_turn(heard: str, notebook: dict, audio: bytes | None = None, read_command=None,
               language: str = ENGLISH, choices: list[str] = (), progress: list[list[str]] = (), read_move=None,
               ask_question=None, mends: bool = True, last: dict | None = None, asks_new: bool = True, is_other: bool = False) -> dict:
    """Handle one spoken line. notebook must come from load() or empty(). choices are questions from a photo or a teacher.
    mends: a right line may take the place of the wrong one above it. Not in the middle of a working said in one go.
    is_other: their equation has another letter than this question, so it can't be a step of it.
    asks_new: an equation that has nothing to do with this question may be a new one, so ask. Not for steps said in one go.
    last: what we explained just before, from load_topic(). topic in the answer is the same for the next turn.
    slip in the answer is for the browser's progress list. We only say it when the student asks why."""
    text, corrects = heard.strip(), False
    if len(text) <= MAX_TEXT:
        text, corrects = everyday.equation_in(text)
    turn = _Turn(text, notebook, audio, language, progress)
    turn.mends, turn.last, turn.asks_new, turn.is_other = mends, last, asks_new, is_other
    if not text or (not turn.tokens and FILLERS & set(_TOKEN.findall(tidy(text[:MAX_TEXT])))):  # only "um"
        action = turn.unclear("heard_nothing")
    elif len(text) > MAX_TEXT:
        action = turn.unclear()
    elif turn.words & STOP and turn.words <= ENOUGH_TO_STOP | SMALL_WORDS:
        turn.tell("stopped")  # a question stays open. The page closes the microphone
        action = "stop"
    elif notebook["pending"] and notebook["pending"].get("confirm"):
        action = turn.answer_question()
    elif notebook.get("example") and (went_on := turn.in_example()):
        action = went_on
    elif notebook.get("explain") and turn.words & CANCEL and turn.words <= CANCEL | SMALL_WORDS:  # never remove a line of their own
        turn.tell("not_changed")
        action = "cancel"
    elif turn.asks_differently():
        action = turn.differently()
    elif turn.asks_for_question():
        action = turn.read_question()
    elif side := turn.asks_for_side():
        action = turn.read_one_side(side)
    elif turn.asks_what_changed():
        action = turn.what_changed()
    elif turn.words & SIGN and turn.words & CHANGES and turn.words <= ENOUGH_ABOUT_SIGN and "why" in map(KIND.get, turn.words):
        action = turn.why_the_sign()
    elif turn.asks_what_x_is():
        turn.maths(WHAT_IS_X, "centre")
        turn.topic = {"topic": "variable", "line": None, "other": None, "times": 2}  # this is the second way to say it
        action = "help"
    elif turn.words & NEXT and turn.words <= ENOUGH_FOR_NEXT and turn.is_finished() and not notebook["pending"]:
        action = turn.practice()  # "next", after a finished question
    elif kind := turn.asks_for():
        action = turn.help_with(kind)
    elif choices and not notebook["pending"] and (number := turn.question_number(choices)):
        action = turn.choose(number, choices)
    elif (equation := turn.own_question()) is not None:  # also while something is pending
        action = turn.new_question(equation)
    elif equation := turn.to_solve():
        action = turn.new_question(equation)
        if action == "add":
            turn.tell("help_open")  # we don't solve it, so say what they can do
    elif notebook["pending"]:
        action = turn.answer_question()
    elif turn.words & PUT_BACK and turn.words <= PUT_BACK | EDIT | SMALL_WORDS:
        action = turn.undo()
    elif ask_question and turn.words & EDIT and turn.line_number()[0] is None and len(turn.tokens) > 3 and not notebook.get("explain"):
        action = ask_question(turn) or turn.edit()
        if action is True:
            action = "conversation"
    elif turn.words & EDIT and not (notebook.get("explain") and turn.line_number()[0] is None):  # "I changed its sign"
        action = turn.edit()
    elif meanings := parse(text) or turn.answer_line() or turn.labelled_line():
        turn.asks_new = asks_new and bool(parse(text))  # "line 2, 3x + 1 = 10" says that it is a line
        own = notebook["lines"] and notebook["lines"][-1]["heard"] not in (MADE_BY_US, *choices)  # a question we gave them stays
        action = turn.accept(meanings, text, replace_id=len(notebook["lines"]) if corrects and own else None)
    elif everyday.asks_for_sum(text):
        turn.maths(everyday.CHECKS_SUMS, "centre") if language == ENGLISH else turn.tell("no_answers")
        action = "refuse"
    elif turn.is_beyond(text) and not notebook.get("explain"):
        action = turn.unclear("only_x")
    else:
        action = turn.command(read_command, read_move, ask_question)
    if action == "navigate":
        return {"action": "navigate", "intent": turn.navigation, "say": [], "notebook": notebook}
    if action not in KEEPS_EXAMPLE:
        turn.book["example"] = None
    if action not in KEEPS_EXPLAIN:
        turn.book["explain"] = False
    topic = last if action in KEEPS_TOPIC and not turn.topic else turn.topic
    return {"heard": heard.strip(), "action": action, "notebook": turn.book, "say": turn.say, "slip": turn.slip, "topic": topic}


class _Turn:
    """One turn. Each method changes the notebook, adds to what we say, and returns the action's name."""

    def __init__(self, text: str, notebook: dict, audio: bytes | None, language: str, progress: list[list[str]]):
        self.text, self.book, self.audio, self.language, self.progress = text, notebook, audio, language, progress
        self.mends = True
        self.asks_new = self.is_other = False
        self.last = self.topic = None  # what we explained in the last turn, and in this one
        self.slip: str | None = None  # the kind of slip in the line just added or changed
        self.say: list[dict] = []
        self.tokens = [token for token in _TOKEN.finditer(tidy(text)) if token[0] not in FILLERS] if len(text) <= MAX_TEXT else []
        self.words = {token[0] for token in self.tokens}

    # ---- speaking

    def tell(self, name: str, **values) -> None:
        """Say one of the sentences in replies.py, in the student's language."""
        self.say.append({"text": reply(name, self.language, **values), "language": self.language, "side": "centre"})

    def hint(self, text: str) -> None:
        """What they can say next. The page says it once in a visit, because the same tip after every line is tiring."""
        self.say.append({"text": text, "language": self.language, "side": "centre", "hint": True})

    def maths(self, text: str, side: str) -> None:
        """Equations are always read with English maths words."""
        self.say.append({"text": text, "language": ENGLISH, "side": side})

    def equation(self, sides: dict) -> None:
        self.maths(say_side(read_side(sides["left"])), "left")
        self.say[-1]["maths"] = sides["left"]  # for the eyes: the page draws it while we read it
        self.maths("equals", "centre")
        self.maths(say_side(read_side(sides["right"])) + ".", "right")
        self.say[-1]["maths"] = sides["right"]

    def unclear(self, name: str = "unclear") -> str:
        """Nothing changes. If we were waiting for a reply, ask again."""
        if name == "unclear" and self.language == ENGLISH and not self.book["lines"]:
            self.maths(NOT_AN_EQUATION, "centre")
        else:
            self.tell(name)
        self.ask()
        return "unclear"

    def is_beyond(self, text: str) -> bool:
        """Maths that we can't do yet, also after the words "new question", "my question is" or "solve"."""
        return any(map(beyond, (text, self.without_words(NEW | START | NEXT | QUESTION | AROUND_EQUATION), SOLVE.sub(" ", tidy(text), count=1))))

    def not_clear(self, text: str) -> str:
        """The same, in fewer words, because a question follows."""
        return self.unclear("only_x" if self.is_beyond(text) else "unclear_short")

    def ask(self) -> None:
        pending = self.book["pending"]
        if pending and pending.get("confirm"):
            from kannakku.tutor import prompt
            prompt(self, pending)
        elif pending and pending["options"]:
            self.say.append({"text": ask_which(pending["options"], self.language), "language": self.language,
                             "side": "centre"})
        elif pending and pending["replace_id"] is None:
            if pending.get("line"):
                self.equation(pending["line"])  # they did not ask for a new question, so first say what we heard
            self.tell("sure_new")
        elif pending:
            self.tell("say_new_line", n=pending["replace_id"])
        elif self.book.get("explain"):
            self.tell("explain_ask")

    def read(self, line: dict, numbered: bool = True) -> None:
        """Read the stored meaning, never the heard words, then its status."""
        if numbered:
            self.tell("line", n=line["id"])
        self.equation(line["meaning"])
        if line["status"] == "ok" and not has_x(line["meaning"]):
            self.tell("equal")
        elif line["status"] == "ok":
            self.tell("matches", other=self.compared_with(line))
        elif line["status"] == "check":
            self.feedback(line)
        elif line["status"] == "unverified":
            self.tell("cannot_verify_step")
        elif check(line["meaning"], line["meaning"]) == "unverified":
            self.tell("cannot_check_question")

    def feedback(self, line):
        root = line.get("depends_on")
        if not root:
            self.tell("check", n=line["id"])
        elif self.language == ENGLISH:
            self.maths(f"Please correct line {root} first. This step follows from that line.", "centre")
        else:
            self.tell("follows", other=root)

    def compared_with(self, line: dict) -> int:
        return max(ln["id"] for ln in self.book["lines"]
                   if ln["id"] < line["id"] and ln["status"] in ("start", "ok") and has_x(ln["meaning"]))

    # ---- changing lines

    def change(self, lines: list[dict], remember: bool = True) -> None:
        """Save new lines, check them all again, and say what is different."""
        old = self.book["lines"]
        started = self.book["pending"] and not old and self.book["history"]  # start() has already put the old lines there
        if remember and not started:
            self.book["history"] = [*self.book["history"], old][-MAX_HISTORY:]
        self.book["pending"] = None
        new = self.book["lines"] = _with_statuses(lines)
        if len(new) < len(old):
            self.tell("removed", n=len(old))
            return
        different = [i for i in range(len(new)) if i >= len(old) or new[i]["meaning"] != old[i]["meaning"]]
        for i in different:  # "Check line 2" already has the number, so do not say it twice
            self.read(new[i], numbered=len(different) > 1 or new[i]["status"] != "check")
        for i in range(different[-1] + 1 if different else 0, len(new)):
            status = new[i]["status"]
            if new[i].get("depends_on") != old[i].get("depends_on") and status == "check":
                self.tell("line", n=i + 1)
                self.feedback(new[i])
            elif status != old[i]["status"]:
                self.tell({"ok": "matches_now", "check": "check"}.get(status, "cannot_verify_line"), n=i + 1)

    def accept(self, meanings: list[dict], heard: str, replace_id: int | None) -> str:
        """Add or replace a line. With two meanings, let meaning.py choose or ask the student."""
        if self.is_other and replace_id is not None:
            return self.unclear("only_x")
        if len(meanings) == 2:
            choice = meaning.choose(heard, meanings, self.audio)
            if choice is None:
                self.book["pending"] = {"heard": heard, "options": meanings, "replace_id": replace_id}
                self.ask()
                return "ask"
            meanings = [meanings[choice]]
        lines = self.book["lines"]
        if replace_id is None:
            if self.is_next_question(meanings[0]):
                self.tell("new_question")
                return self.start(heard, meanings)
            if self.is_other and lines:
                self.book["pending"] = {"heard": heard, "options": [], "replace_id": None, "line": meanings[0]}
                self.ask()
                return "ask"
            if self.mends and (kept := self.lines_to_keep(meanings[0])) is not None:
                return self.mend(kept, heard, meanings[0])
            if self.asks_new and self.may_be_new(meanings[0]):
                self.book["pending"] = {"heard": heard, "options": [], "replace_id": None, "line": meanings[0]}
                self.ask()
                return "ask"
            if len(lines) >= MAX_LINES:
                self.book["pending"] = None
                self.tell("full", n=MAX_LINES)
                return "full"
            self.change([*lines, _line(len(lines) + 1, heard, meanings[0])])
            self.note_slip(len(lines) + 1)
            self.say_what_next()
            self.say_if_finished()
            return "add"
        same = lines[replace_id - 1]["meaning"] == meanings[0]
        self.change([_line(replace_id, heard, meanings[0]) if ln["id"] == replace_id else ln for ln in lines])
        if same:
            self.read(self.book["lines"][replace_id - 1])
        else:
            self.note_slip(replace_id)
        self.say_what_next()
        self.say_if_finished()
        return "edit"

    def lines_to_keep(self, new: dict) -> list[dict] | None:
        """The last lines are wrong, and the new one is right: they mended it. Returns the lines before the wrong ones, or None."""
        lines = self.book["lines"]
        good = len(lines)
        while good and lines[good - 1]["status"] == "check":
            good -= 1
        if good == len(lines):
            return None
        if has_x(new):
            above = _above(lines[:good], good + 1)
            mended = above and check(above["meaning"], new) == "ok" and all(has_x(line["meaning"]) for line in lines[good:])
            return lines[:good] if mended else None  # a wrong sum on the side is not what they mended
        wrong = lines[-1]["meaning"]  # a sum is the same one again only if a side is the same
        same_sum = not has_x(wrong) and (new["left"] == wrong["left"] or new["right"] == wrong["right"])
        return lines[:-1] if same_sum and is_equal(new) else None

    def mend(self, kept: list[dict], heard: str, new: dict) -> str:
        """Put the right line in place of the wrong ones. Undo brings them back."""
        self.put_away()
        self.book["lines"] = _with_statuses([*kept, _line(len(kept) + 1, heard, new)])
        self.read(self.book["lines"][-1])
        self.hint(reply("old_lines_kept", self.language))
        self.say_if_finished()
        return "edit"

    def note_slip(self, number: int) -> None:
        """Only a new slip counts, not a line that follows from a wrong one above."""
        lines = self.book["lines"]
        line, above = lines[number - 1], _above(lines, number)
        if line["status"] == "check" and (not has_x(line["meaning"]) or check(above["meaning"], line["meaning"]) == "check"):
            self.slip = (_slip(lines, number) or (OTHER,))[0]

    def say_what_next(self) -> None:
        """A new person hears their line and then silence. In English only for now: the other languages need a speaker to check them."""
        lines = self.book["lines"]
        if self.language != ENGLISH or self.is_finished():
            return
        if len(lines) == 1 and has_x(lines[0]["meaning"]) and lines[0]["status"] == "start":
            self.hint(FIRST_STEP)
        elif lines[-1]["status"] == "check":
            self.hint(ASK_WHY)

    def say_if_finished(self) -> None:
        lines = self.book["lines"]
        if not has_x(lines[-1]["meaning"]) or not self.is_finished() or lines[-1]["meaning"] == lines[0]["meaning"]:  # not again after a sum on the side
            return
        if self.language != ENGLISH:
            return self.tell("finished")
        question = next(line["meaning"] for line in lines if has_x(line["meaning"]))
        if worth := side_at_answer(question):  # put the answer back, so they know that it fits, and not only that we say so
            self.maths(f"Put it back in the question. When x is {say_value(worth[0])}, both sides are {say_value(worth[1])}.", "centre")
        self.maths(WELL_DONE, "centre")
        self.hint(NEXT_ONE)

    # ---- new questions

    def start(self, heard: str, meanings: list[dict]) -> str:
        """Begin a new question."""
        self.put_away()
        if len(meanings) == 2:
            return self.accept(meanings, heard, replace_id=None)
        self.book["lines"] = _with_statuses([_line(1, heard, meanings[0])])
        self.read(self.book["lines"][0])
        self.say_what_next()
        return "add"

    def put_away(self) -> None:
        """The old lines go to the history, so undo brings them back."""
        if self.book["lines"]:
            self.book["history"] = [*self.book["history"], self.book["lines"]][-MAX_HISTORY:]
        self.book["lines"], self.book["pending"] = [], None

    def own_question(self) -> str | None:
        """The student starts a question of their own. Returns the equation if they said it too, or "". None for anything else."""
        if self.words & START and self.words & AGAIN and self.words <= ENOUGH_TO_START_AGAIN:
            return ""
        if self.words <= ENOUGH_FOR_NEW | SMALL_WORDS:
            asked = self.words & (NEW | START) and self.words & QUESTION or self.words & START and self.words & AFRESH
            return "" if asked and not self.wants_practice() else None
        if self.words & QUESTION:  # "new question, 5x - 4 = 3x + 10", "my question is 3x = 9"
            equation = self.without_words(NEW | START | NEXT | QUESTION | AROUND_EQUATION)
            if parse(equation):
                return equation
            # "Stop. Another question. 2x + 3 = 5". Only words in front of "question" go, because "और" is more, but also a plus
            at = next(i for i, token in enumerate(self.tokens) if token[0] in QUESTION)
            before = {token[0] for token in self.tokens[:at]}
            if before & GIVE and before <= ENOUGH_FOR_NEW | STOP | SMALL_WORDS | {"1"}:  # "1 more question"
                equation = self.without(set(range(at + 1)))
                return equation if parse(equation) else None
        return None

    def to_solve(self) -> str | None:
        """"Solve 2x + 5 = 15" is how people start. During a question it could ask for the answer, so then it is refused."""
        lines = self.book["lines"]
        if self.has_open_lines() or self.book["pending"]:
            return None
        rest, found = SOLVE.subn(" ", tidy(self.text), count=1)
        rest = _Turn(rest, self.book, None, self.language, []).without(set()) if found else ""
        fits = len(lines) == 1 and any(check(lines[0]["meaning"], new) == "ok" for new in parse(rest))
        return rest if parse(rest) and not fits else None

    def answer_line(self) -> list[dict]:
        """"The answer is x equals 5" is a line of their own."""
        return parse(self.without_words(ANSWER | AROUND_EQUATION)) if self.words & ANSWER else []

    def labelled_line(self, number: int | None = None) -> list[dict]:
        """"Line two, 2x equals 10" or "my first line is 2x plus 5 equals 15". Only the line that comes next, so nothing is replaced by accident."""
        following = {number} if number else {len(self.book["lines"]) + 1, *([1] if self.is_finished() else [])}
        at = next((i for i, token in enumerate(self.tokens) if token[0] not in BEFORE_A_LINE), len(self.tokens))
        first, second = [token[0] for token in self.tokens[at:at + 2]] if len(self.tokens) > at + 1 else ("", "")
        if first in LINE:
            said = self._number_at(at + 1)
        else:
            said = (min(following) if first in NEXT else ORDINALS.get(first)) if second in LINE else None
        if said not in following:
            return []
        rest = tidy(self.text)[self.tokens[at + 1].end():]
        clear = re.match(r"\s*(?:[,.:;-](?!\d)|is\b)", rest)  # "line 1.5" is not line 1
        if not clear and (first in LINE and re.match(r"\s*(?:[.,]|x\b|எக்ஸ்)", rest)):
            return []  # "line two x equals 10": is it line 2, or 2x?
        return parse(re.sub(r"^[\s,.:;]*(?:is\b)?", " ", rest))

    def propose(self, kind, text, equation=None, target=None):
        """Ask first. Only for what the AI understood: what the parser reads for itself is written at once, and undo puts it back."""
        if self.is_other and target:
            return self.unclear("only_x")
        pending = {"confirm": kind, "options": [], "heard": text, "replace_id": target}
        if equation:
            pending["proposal"] = equation
        self.book["pending"] = pending
        self.ask()
        return "ask"

    def new_question(self, equation: str) -> str:
        """Ask once if there is work to lose. Asking for it twice also means yes, and so does "new question" with the equation."""
        pending = self.book["pending"]
        asked = pending and not pending["options"] and pending["replace_id"] is None
        if asked and pending.get("line") and not equation:
            return self.begin_line(pending)
        clear = len(parse(equation)) == 1 and self.words & (NEW | START | NEXT | GIVE)  # "my question is 2x + 5 = 15" may only repeat this one
        if self.has_open_lines() and not asked and not clear:
            self.book["pending"] = {"heard": equation, "options": [], "replace_id": None}
            self.ask()
            return "ask"
        return self.begin(equation)

    def begin_line(self, pending: dict) -> str:
        """Yes, it was a new question."""
        self.start(pending["heard"], [pending["line"]])
        self.hint(reply("old_lines_kept", self.language))
        return "add"

    def begin(self, equation: str) -> str:
        keep = self.has_open_lines()
        if meanings := parse(equation):
            action = self.start(equation, meanings)
        else:
            self.put_away()
            self.tell("say_question")
            action = "new"
        if keep and action != "ask":
            self.hint(reply("old_lines_kept", self.language))
        return action

    def is_next_question(self, new: dict) -> bool:
        """After a finished question, an equation that does not fit it starts the next one. A wrong x = 5 is still a line."""
        lines = self.book["lines"]
        above = _above(lines, len(lines) + 1)
        if above and above["status"] == "check" and has_x(new) and check(above["meaning"], new) == "ok":
            return False
        if self.is_after_the_example(new):
            return True
        if not has_x(new) or not self.is_finished():
            return False  # a sum such as 15 - 5 = 10 belongs to any question
        last = _above(lines, len(lines) + 1)
        return last is None or (not _is_answer(new) and check(last["meaning"], new) == "check")

    def may_be_new(self, new: dict) -> bool:
        """During a question: it follows from no line, no slip explains it, and it shares no part with any line. A small mistake never asks."""
        lines = [line for line in self.book["lines"] if has_x(line["meaning"])]
        if not lines or not has_x(new) or check(new, new) != "ok":
            return False
        return all(check(line["meaning"], new) == "check" and is_unrelated(line["meaning"], new) and not find_slip(line["meaning"], new)
                   for line in lines)

    def is_after_the_example(self, new: dict) -> bool:
        """They heard "Play an example", and now say a question of their own. A new try at 2x, or an answer, still belongs to the example."""
        lines = self.book["lines"]
        played = any([line["heard"] for line in old] == PLAYED for old in [lines, *self.book["history"]])
        if not lines or lines[0]["heard"] != PLAYED[0] or not played or self.is_finished():
            return False
        return has_x(new) and not _is_answer(new) and check(lines[0]["meaning"], new) == "check" and \
            new["left"] not in [line["meaning"]["left"] for line in lines]

    def question_number(self, choices: list[str]) -> int | None:
        """"question 2" or "second question". Before the first line, "2" is enough. "Next question" is the one after this.
        None for anything else."""
        lines = self.book["lines"]
        if lines and lines[0]["heard"] in choices and self.words & NEXT and self.words & QUESTION and \
                self.words <= NEXT | QUESTION | START | SMALL_WORDS:
            return choices.index(lines[0]["heard"]) + 2
        if self.words & LINE or (lines and not self.words & QUESTION):
            return None
        small = QUESTION | SMALL_WORDS | ANSWER_SMALL_WORDS - {"one"}
        names = [token[0] for token in self.tokens if token[0] not in small]
        if len(names) == 2 and names[1] == "one":  # "second one"
            names.pop()
        value = (ORDINALS.get(names[0]) or WORDS.get(names[0], names[0])) if len(names) == 1 else None
        return int(value) if isinstance(value, int) or (value and value.isdecimal()) else None

    def choose(self, number: int, choices: list[str]) -> str:
        """Start with one of the questions in the photo."""
        meanings = parse(choices[number - 1]) if number <= len(choices) else []
        if not meanings:
            self.tell("no_such_question", n=number)
            return "unclear"
        keep = self.has_open_lines()
        action = self.start(choices[number - 1], meanings)
        if keep and action == "add":
            self.hint(reply("old_lines_kept", self.language))
        return action

    def has_open_lines(self) -> bool:
        """The student has worked on this question, and it is not finished."""
        return len(self.book["lines"]) > 1 and not self.is_finished()

    def wants_practice(self) -> bool:
        give = GIVE - A if self.words & NEW else GIVE
        asked = self.words & PRACTICE or (self.words & QUESTION and self.words & give and not self.words & START) or \
            (self.words & SUM_WORDS and self.words & (QUESTION | GIVE))
        a = {"1"} if self.tokens and self.tokens[0][0] == "1" else set()  # Saaras can write एक सवाल, a question, as 1 सवाल
        return bool(asked) and self.words - a <= ENOUGH_FOR_PRACTICE | SUM_WORDS | SMALL_WORDS

    def sum_kind(self) -> str | None:
        """"Give me a fraction question" names the kind. None if they did not name one."""
        return next((kind for kind, words in SUM_KINDS.items() if self.words & words), None)

    def slip_to_practise(self, mistakes: bool) -> str | None:
        """From this question. With an empty notebook, or when they ask for their mistakes, also from earlier ones."""
        named = next((slip for slip in ("bracket", "sign") if self.words & {slip, slip + "s"}), None) if mistakes else None
        return named or (self.last_slip() if self.book["lines"] else None) or \
            (slip_to_practise(self.progress) if mistakes or not self.book["lines"] else None)

    def practice(self, easier: bool = False, harder: bool = False, same: bool = False, mistakes: bool = False) -> str:
        """A new question. The last slip decides what kind."""
        lines = self.book["lines"]
        question = lines[0]["meaning"] if lines else None
        finished = bool(lines) and self.is_finished()
        keep = self.has_open_lines()
        slip = None if easier or harder or same or self.sum_kind() else self.slip_to_practise(mistakes)
        kind = practice.one_easier(question) if easier else self.sum_kind() or \
            practice.choose_kind(None if mistakes and slip else question, slip, (finished or harder) and not same)
        new = question
        while new == question:
            new = practice.make(kind)
        self.tell("easier" if easier else "practice_slip" if slip else "practice")
        first_time = not any(old and old[0]["heard"] == MADE_BY_US for old in [*self.book["history"], lines])
        self.start(MADE_BY_US, [new])
        if first_time and self.language != ENGLISH:  # in English, they hear it when a line needs a check
            self.hint(reply("ask_why", self.language))
        if keep:
            self.hint(reply("old_lines_kept", self.language))
        return "practice"

    def teach(self) -> str:
        """Solve an example of the kind we would practise next. The notebook does not change."""
        lines = self.book["lines"]
        question = lines[0]["meaning"] if lines else None
        kind = self.sum_kind() or practice.choose_kind(question, self.last_slip() if lines else None, bool(lines) and self.is_finished())
        for name, step in practice.steps_of(self.example(kind)):
            self.tell(name)
            self.equation(step)
        self.tell("teach_end")
        return "teach"

    def example(self, kind: str) -> dict:
        """Not the student's question, their last line or the line they must fix. Not all lines, or no example may be left."""
        lines = self.book["lines"]
        wrong = [line for line in lines if line["status"] == "check"]
        return practice.example(kind, *(line["meaning"] for line in (*lines[:1], *wrong[:1], *lines[-1:])))

    # ---- when a student is stuck

    def asks_for(self) -> str | None:
        """"I'm stuck", "too hard", "slower". Every other word must be harmless, so "this is not hard" is left to the AI."""
        for phrase, kind in _PHRASES:
            around = AROUND_MISTAKES if kind == "mistakes" else AROUND_ASKS - GIVE if kind == "hard" else AROUND_ASKS | GIVE - ASKS_FOR_ANSWER  # "give me a hard one" is not "too hard"
            if phrase <= self.words and self.words - phrase <= around:
                return kind
        if self.words & START and self.words <= ENOUGH_TO_START or self.words & NEXT and self.words <= ENOUGH_FOR_NEXT:
            return "help"  # "start", or "next" when no example is open
        return None

    def asks_what_x_is(self) -> bool:
        """"What is x?", "x na enna?". Not "x enna", which can ask for the answer."""
        means = self.words & (MEANS | X_MEANS) or self.words & {"is", "s", "whats"}
        return bool(self.words & (X | X_MEANS) and "what" in map(KIND.get, self.words) and means) and self.words <= ENOUGH_ABOUT_X

    def asks_for_value(self) -> bool:
        """"What is the value of x?", "find x", "just tell me x". A line that was cut off, such as "x equals", is not that."""
        return bool(self.words & X and (self.words & {"value", "find"} or
                                        self.words & {"tell", "give"} and self.words <= X | {"just", "tell", "give"} | SMALL_WORDS or
                                        self.words & {"equal", "equals"} and "what" in map(KIND.get, self.words)))

    def asks_for_question(self) -> bool:
        """"What is my question?", "read my question". Not "read a question", which asks for a new one."""
        kinds = {KIND.get(word) for word in self.words}
        mine = kinds & {"what", "repeat"} or "read" in kinds and self.words & (MINE | {"read", "the"})
        return bool(self.words & QUESTION and mine) and not self.words & {"a", *GIVE} and \
            self.words <= QUESTION | MINE | SMALL_WORDS | {"was", "s"} | {w for w in self.words if KIND.get(w) in ("what", "repeat", "read", "is_there")}

    def read_question(self) -> str:
        if not self.book["lines"]:
            return self.help_with("help")
        self.read(self.book["lines"][0])
        if self.book["pending"]:
            self.ask()
        return "read_line"

    def asks_for_side(self) -> str | None:
        """"Read the left side", "what is on the right of line 1". Not "take 3 to the right side", which is a step they describe."""
        number, used = self.line_number()
        said = {token[0] for i, token in enumerate(self.tokens) if i not in used}
        sides = {SIDES[word] for word in said & SIDES.keys()}
        clear = said & {"side", "on", "lhs", "rhs"} and (said & ASKS_TO_HEAR or number is not None or said <= ONLY_A_SIDE)
        return sides.pop() if len(sides) == 1 and clear and said <= ENOUGH_FOR_SIDE | ONLY_A_SIDE else None

    def read_one_side(self, side: str) -> str:
        lines = self.book["lines"]
        number = self.line_number()[0]
        number = len(lines) if number is None else number
        if not self.line_exists(number):
            return "unclear"
        line_side = lines[number - 1]["meaning"][side]
        self.maths(f"Line {number}, {side} side.", "centre")
        self.maths(say_side(read_side(line_side)) + ".", side)
        self.say[-1]["maths"] = line_side
        if self.book["pending"]:
            self.ask()
        return "read_line"

    def asks_what_changed(self) -> bool:
        did = {"did", "i"} <= self.words and self.words & {"do", "change"}
        words = {word for word in self.words if not word.isdecimal() and not isinstance(WORDS.get(word), int)}
        return bool(self.words & {"what", "whats"} and (self.words & CHANGED or did)) and words <= ENOUGH_FOR_CHANGED | ORDINALS.keys()

    def what_changed(self) -> str:
        """The last two lines, one side at a time. Never a reason, a verdict or the next step."""
        lines = self.book["lines"]
        if len(lines) < 2:
            self.tell("no_steps" if lines else "empty")
        else:
            before, after = lines[-2:]
            self.maths(f"From line {before['id']} to line {after['id']}.", "centre")
            for side in ("left", "right"):
                old, new = (say_side(read_side(line["meaning"][side])) for line in (before, after))
                self.maths(f"{side.capitalize()} side did not change." if old == new else f"{side.capitalize()} side: {old}, then {new}.", side)
        if self.book["pending"]:
            self.ask()
        return "read_line"

    def help_with(self, kind: str) -> str:
        if kind in ("slower", "faster"):  # the page keeps the speed
            self.tell(kind)
            return kind
        if self.book["pending"]:  # the question we asked is what they can answer now
            self.ask()
            return "help"
        lines = self.book["lines"]
        if kind == "explain":
            self.book["explain"] = bool(self.last_step())
            self.tell("explain_ask" if self.book["explain"] else "explain_none")
            return "explain"
        if kind in ("mistakes", "like_this"):
            return self.practice(mistakes=kind == "mistakes", same=kind == "like_this")
        if kind in ("hard", "easier", "harder"):
            return self.practice(easier=kind != "harder", harder=kind == "harder")
        if kind == "stuck" and lines and not self.is_finished():
            last_good = ([line for line in lines if line["status"] in ("start", "ok") and has_x(line["meaning"])] or lines[-1:])[-1]
            move = practice.choose_kind(last_good["meaning"], self.last_slip(), False)
            self.book["example"] = {"question": self.example(move), "step": 0}
            return self.show_step()
        wrong = [line["id"] for line in lines if line["status"] == "check"]
        if not lines and self.words & (GREETING | START) and (slip := slip_to_practise(self.progress)):
            name = "mistake" if KINDS[slip] == OTHER else mistake(KINDS[slip], ENGLISH).lower().removesuffix("s")
            self.maths(f"Earlier I marked a {name}. To work on it, say, practise my mistakes.", "centre")
        if self.words & FINISHED and wrong and not self.book.get("example"):  # "am I finished?" needs a real answer first
            self.tell("check", n=wrong[0])
        self.tell("help_example" if self.book.get("example") else "help_start" if not lines else "help_done" if self.is_finished()
                  else "help_check" if wrong else "help_open")
        return "help"

    def last_step(self) -> tuple[dict, dict] | None:
        """The last line with x, and the line it was compared with. None if it does not match, or if it is the question."""
        line = _above(self.book["lines"], len(self.book["lines"]) + 1)
        if not line or line["status"] != "ok":
            return None
        above = self.book["lines"][self.compared_with(line) - 1]
        return (above, line) if find_moves(above["meaning"], line["meaning"]) else None

    def explained(self, read_move) -> str | None:
        """The AI only decides which move they described. Our maths knows which one they made, and with which number. None if they said something else."""
        step = self.last_step()
        move = step and read_move and read_move(self.text)
        if not move:
            return None
        self.tell(f"move_{move}")
        right = fits(step[0]["meaning"], step[1]["meaning"], move, self.text)
        self.book["explain"] = not right
        self.tell("explain_fits" if right else "explain_not")  # never says the real move or number
        for line in () if right else step:
            self.tell("line", n=line["id"])
            self.equation(line["meaning"])
        return "explain"

    def in_example(self) -> str | None:
        """The student heard one step of an example. None if they said something that is not about it."""
        example = self.book["example"]
        steps = [step for _, step in practice.steps_of(example["question"])]
        if self.words & (CANCEL | PUT_BACK) and self.words <= CANCEL | PUT_BACK | SMALL_WORDS:  # never remove a line of their own
            self.tell("not_changed")
            return "cancel"
        if self.match_command()[0] == "repeat":
            return self.show_step()
        said = parse(self.text)
        fits = any(new in steps or (self.book["lines"] and check(steps[0], new) == "ok") for new in said)  # they did the step themselves
        if not fits and not (self.words & ON and self.words <= ENOUGH_TO_GO_ON):
            return None
        example["step"] += 1
        return self.show_step()

    def show_step(self) -> str:
        """Say one step and wait. The numbers are never the student's, so this is not their next step."""
        example = self.book["example"]
        steps = practice.steps_of(example["question"])
        name, equation = steps[example["step"]]
        self.tell(name)
        self.equation(equation)
        if example["step"] < len(steps) - 1:
            self.hint(reply("say_next", self.language))
        else:
            self.tell("example_over")
            self.book["example"] = None
        return "example"

    def last_slip(self) -> str | None:
        """The newest slip the student made in this question, even if it is already mended."""
        question = self.book["lines"][0]["meaning"]
        for lines in [self.book["lines"], *reversed(self.book["history"])]:
            if not lines or lines[0]["meaning"] != question:
                return None
            for line in reversed(_with_statuses(lines)):
                if line["status"] == "check" and (slip := _slip(lines, line["id"])):
                    return slip[0]
        return None

    def is_finished(self) -> bool:
        """Every line matches, and the last one is x alone with a plain number. Without x, one side is a plain number."""
        lines = self.book["lines"]
        if not lines or any(line["status"] not in ("start", "ok") for line in lines):
            return False
        with_x = [line for line in lines if has_x(line["meaning"])]
        if with_x:
            return len(with_x) > 1 and _is_answer(with_x[-1]["meaning"])
        return any(_is_plain(read_side(side)) for side in lines[-1]["meaning"].values())

    def why(self, number: int | None) -> str:
        """Name the kind of slip and where to look. Never the corrected line."""
        lines = _with_statuses(self.book["lines"])
        wrong = [line["id"] for line in lines if line["status"] == "check" and number in (None, line["id"])]
        if number and lines[number - 1].get("depends_on"):
            self.tell("line", n=number)
            self.tell("follows", other=lines[number - 1]["depends_on"])
            return "why"
        last = lines[-1]
        if not wrong and number is None and self.words & HINT and has_x(last["meaning"]) and last["status"] in ("start", "ok") and not self.is_finished():
            self.explained_topic("hint", last["id"])
            self.tell("line", n=last["id"])
            self.lesson("hint")
            return "why"
        if not wrong:
            self.explained_topic("compare", number or len(lines))
            self.say_check(lines if number is None else [lines[number - 1]], one=number is not None)
            return "why"
        at = wrong[0]  # address the first error unless a specific line was requested
        self.explained_topic("mistake", at)
        line = lines[at - 1]
        self.tell("line", n=line["id"])
        if not has_x(line["meaning"]):
            self.tell("not_equal")
        elif slip := _slip(lines, line["id"]):
            self.tell(f"slip_{slip[0]}", part=slip[1])
        else:
            self.tell("slip_unknown")
        return "why"

    def why_the_sign(self) -> str:
        """"Why did the sign change?" asks about their wrong line, or about the rule."""
        if any(line["status"] == "check" for line in self.book["lines"]):
            self.why(None)
        else:
            self.explained_topic("inverse")
            self.lesson("inverse")
        if self.book["pending"]:
            self.ask()
        return "why"

    def explained_topic(self, topic: str, line: int | None = None, other: int | None = None, times: int = 1) -> None:
        self.topic = {"topic": topic, "line": line, "other": other, "times": times}

    def asks_differently(self) -> bool:
        """"Say it another way", or "why?" again. Only after an explanation."""
        if not self.last or not self.last["times"] or self.book.get("example") or self.book.get("explain"):
            return False
        from kannakku.dialogue import asks_differently
        return asks_differently(self) or self.asks_why_again()

    def asks_why_again(self) -> bool:
        return self.match_command() == ("why", None) and (not self.words & HINT or self.last["topic"] == "hint")

    def differently(self) -> str:
        from kannakku.dialogue import differently
        return differently(self, keep=self.asks_why_again())

    def lesson(self, topic: str) -> None:
        from kannakku.conversation import lesson  # here, because it imports from this file
        lesson(self, topic)

    def undo(self) -> str:
        if not self.book["history"]:
            self.tell("nothing_to_undo")
            return "undo"
        self.tell("undone")
        self.change(self.book["history"].pop(), remember=False)
        return "undo"

    def no(self) -> str:
        """Take back what was just read out: an edit goes back, otherwise the last line is removed."""
        lines, history = self.book["lines"], self.book["history"]
        if not lines:
            self.tell("empty")
        elif history and (len(history[-1]) == len(lines) or
                          len(history[-1]) > len(lines) and history[-1][len(lines) - 1]["meaning"] != lines[-1]["meaning"]):
            self.undo()  # the second case: the last line took the place of two or more wrong ones
        else:
            self.change(lines[:-1])
        return "no"

    # ---- replies to a question

    def answer_question(self) -> str:
        pending = self.book["pending"]
        if self.words and self.words <= CANCEL or everyday.SAID.get(" ".join(token[0] for token in self.tokens)) == "no":
            self.book["pending"] = None
            if pending.get("line") and not self.words & DROP and not self.is_other:  # not a new question, so it is a line of this one
                self.asks_new = False
                return self.accept([pending["line"]], pending["heard"], replace_id=None)
            self.tell("not_added" if pending["replace_id"] is None and (pending["options"] or pending.get("line")) else "not_changed")
            return "cancel"
        if pending.get("confirm"):
            if self.words & YES and self.words <= YES | SMALL_WORDS:
                self.book["pending"] = None
                if pending["confirm"] == "new":
                    return self.start(pending["heard"], [pending["proposal"]]) if "proposal" in pending else self.begin("")
                return self.accept([pending["proposal"]], pending["heard"], pending["replace_id"])
            return self.not_clear(self.text)  # say that "x = 5" was not written, then ask again
        if not pending["options"] and pending["replace_id"] is None:  # we asked "start a new question?"
            if self.words & YES and self.words <= YES | SMALL_WORDS:
                return self.begin_line(pending) if pending.get("line") else self.begin(pending["heard"])
            return self.begin(self.text) if parse(self.text) else self.not_clear(self.text)
        if not pending["options"] and self.words & EDIT:
            return self.edit()
        if pending["options"]:
            picked = {ANSWERS[word] for word in self.words if word in ANSWERS}
            if len(picked) == 1 and self.words <= ANSWERS.keys() | ANSWER_SMALL_WORDS:
                said = pending["options"][picked.pop()]
                if "purpose" in pending:
                    return self.propose(pending["purpose"], pending["heard"], said, pending["replace_id"])
                return self.accept([said], pending["heard"], pending["replace_id"])
            if (said := self.said_one_of(pending)) is not None:
                if "purpose" in pending:
                    return self.propose(pending["purpose"], pending["heard"], said, pending["replace_id"])
                return self.accept([said], pending["heard"], pending["replace_id"])
        if meanings := parse(self.text) or self.labelled_line(pending["replace_id"]):
            return self.accept(meanings, self.text, pending["replace_id"])
        if self.match_command()[0] == "repeat":
            self.ask()
            return "ask"
        return self.not_clear(self.text)

    def said_one_of(self, pending: dict) -> dict | None:
        """"The whole of x plus 1", "x plus 1 whole by 2": they said the part itself, so there is no equals in it."""
        said = [word for word in (token[0] for token in self.tokens) if word not in ANSWER_SMALL_WORDS]
        if said and said[0] in WHOLE and set(said[1:]) <= set(tidy(pending["heard"]).split()):
            return pending["options"][0]
        part = [one["left"] for one in parse(f"{self.text} = 1")]
        fits = [option for option in pending["options"] if len(part) == 1 and part[0] in (option["left"], option["right"])]
        return fits[0] if len(fits) == 1 else None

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
        self.tell("no_such_line" if self.book["lines"] else "empty", n=number)
        return False

    def edit(self) -> str:
        """"Edit line 2" asks for the new line. "Edit line 2. Three x equals 21" replaces it at once."""
        number, used = self.line_number()
        if number is None:
            return self.unclear("say_line_number")
        if not self.line_exists(number):
            return "unclear"
        used |= {i for i, token in enumerate(self.tokens) if token[0] in EDIT}
        rest = self.without(used)
        if meanings := parse(rest):
            return self.accept(meanings, rest, number)
        self.book["pending"] = {"heard": self.text, "options": [], "replace_id": number}
        if rest:
            return self.not_clear(rest)
        self.ask()
        return "ask"

    def without_words(self, words: set[str]) -> str:
        return self.without({i for i, token in enumerate(self.tokens) if token[0] in words})

    def without(self, used: set[int]) -> str:
        """The text without these words, and without small words at its ends."""
        kept = [i for i in range(len(self.tokens)) if i not in used]
        while kept and self.tokens[kept[0]][0] in SMALL_WORDS:
            kept.pop(0)
        while kept and self.tokens[kept[-1]][0] in SMALL_WORDS:
            kept.pop()
        rest = tidy(self.text)
        for i, token in enumerate(self.tokens):
            if i not in kept:
                rest = rest[:token.start()] + " " * len(token[0]) + rest[token.end():]
        return " ".join(rest.split()).strip(" ,.:") if kept else ""

    def command(self, read_command, read_move=None, ask_question=None) -> str:
        if ask_question:
            from kannakku.tutor import partial
            if re.search(r"[+*/−-]|\b(plus|minus|times|by)\b|கூட்ட|கழி", self.text, re.I) and "=" not in self.text:
                if response := partial(self, self.text):
                    return response
        if understood := everyday.answer(self):
            return understood
        if self.words & TEACH and self.words <= ENOUGH_TO_TEACH | SUM_WORDS | SMALL_WORDS:
            return self.teach()
        if self.words & PROGRESS and self.words <= ENOUGH_FOR_PROGRESS | SMALL_WORDS:
            self.say += [{"text": text, "language": self.language, "side": "centre"}
                         for text in summary(self.progress, self.language)]
            return "progress"
        if self.wants_practice():
            return self.practice()
        if self.book.get("explain") and self.match_command()[0] is None and (told := self.explained(read_move)):
            return told
        if any(KIND.get(word) == "check" for word in self.words) and self.words & MINE and \
                self.words <= ENOUGH_TO_ASK_IF_RIGHT | SMALL_WORDS:
            return self.run("check", None)
        action, number = self.match_command()
        if action is None and self.book.get("example"):  # only what a word means. Other questions would be about their own lines
            from kannakku.dialogue import meaning_of_word
            if meaning_of_word(self):
                self.tell("help_example")
                return "help"  # the example stays open
        if action is None and ask_question and not self.book.get("explain") and not self.book.get("example"):
            from kannakku.dialogue import CONCEPT, WHAT_IT_MEANS, follow_up
            # A transition or dictated sentence can contain a concept name incidentally.
            from kannakku.parser import maths_in
            bits = maths_in(self.text)
            # A concept noun alone inside a sentence is not a request for its definition.
            incidental = any(re.search(cue, self.text.lower()) for name, cue in CONCEPT.items() if name in {"equation", "coefficient", "constant", "variable", "fraction"}) and not WHAT_IT_MEANS.search(self.text.lower())
            announcing = ("=" in bits[1:] and any(i.isdecimal() for i in bits)) or incidental or len(self.tokens) > 8
            if not announcing and follow_up(self):
                return "conversation"
            if len(self.tokens) > 1 and (routed := ask_question(self)):
                return "conversation" if routed is True else routed
        if self.words & ASKS_FOR_ANSWER or self.asks_for_value():
            self.refuse()
            return "refuse"
        if action is None and read_command:
            action, number = self.ask_ai(read_command)
        if (action == "check" and self.words & {"எங்க", "எங்கே", "enga", "enge"}
                and self.words & {"தப்பு", "தவறு", "thappu"} and any(row["status"] == "check" for row in self.book["lines"])):
            action = "why"
        if action == "step":  # "minus 5 on both sides" is not a line yet
            self.tell("help_open" if self.book["lines"] else "help_start")
            return "help"
        if action in ("help", "stuck", "slower"):
            return self.help_with(action)
        if action is None and ask_question and not self.book.get("example") and not self.book.get("explain"):
            from kannakku.orchestration import clarify
            return clarify(self, "intent")
        if action is None or (number is not None and not self.line_exists(number)):
            return self.unclear() if action is None else "unclear"
        return self.run(action, number)

    def refuse(self) -> None:
        """Say no once and shortly. What they can do instead is a tip."""
        self.tell("no_answers")
        lines = self.book["lines"]
        if self.language == ENGLISH and lines and not self.book["pending"] and not self.book.get("example") and not self.is_finished():
            self.hint(ASK_WHY if any(line["status"] == "check" for line in lines) else ASK_EXAMPLE)
            return
        said = len(self.say)
        self.help_with("help")
        if not self.book["pending"]:
            self.say[said:] = [{**part, "hint": True} for part in self.say[said:]]

    def match_command(self) -> tuple[str | None, int | None]:
        """Match a command by rules. Every word must be known, so a longer request is never half obeyed."""
        number, used = self.line_number()
        said = [token[0] for i, token in enumerate(self.tokens) if i not in used]
        # Marathi का is "why" when it is alone. At the end of a question it is only a question mark
        others = [word for word in said if word not in SMALL_WORDS] or [word for word in said if word in KIND]
        if any(word not in KIND for word in others):
            return None, None
        kinds = {KIND[word] for word in others}
        if "why" in kinds or {"what", "mistake"} <= kinds:  # "why is line 2 wrong", "enna thappu"
            return ("why", number) if kinds <= {"why", "what", "mistake", "check", "is_there", "give"} else (None, None)
        if number is not None:
            kinds -= {"read", "what", "repeat", "is_there"}
            if not kinds:
                return "read_line", number
            if kinds == {"check"}:
                return "check", number
            if kinds == {"no"} and number == len(self.book["lines"]):
                return "no", None
            return None, None
        if kinds - {"repeat"} in ({"undo"}, {"no"}):
            return (kinds - {"repeat"}).pop(), None
        kinds.discard("is_there")  # only now, so "irukka illa" (is it there or not) never removes a line
        if kinds == {"mistake", "where"}:
            return "check", None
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
            self.tell("empty")
        elif action == "edit":
            self.book["pending"] = {"heard": self.text, "options": [], "replace_id": number}
            self.ask()
            return "ask"
        elif action == "why":
            heard = self.last and self.last["times"] == 0 and self.last["line"]  # "read line 2", then "why?"
            return self.why(heard if number is None and heard and lines[heard - 1]["status"] == "check" else number)
        elif action == "check":
            self.say_check(lines if number is None else [lines[number - 1]], one=number is not None)
        elif action == "read_all":
            for line in lines:
                self.read(line)
        else:
            line = lines[-1] if action == "repeat" else lines[number - 1]
            self.explained_topic("mistake", line["id"], times=0)
            self.read(line)
        return action

    def say_check(self, lines: list[dict], one: bool) -> None:
        if not one:
            if len(lines) == 1 and has_x(lines[0]["meaning"]):
                return self.tell("no_steps")
            if all(line["status"] in ("start", "ok") for line in lines):
                return self.tell("all_match" if any(has_x(line["meaning"]) for line in lines) else "all_equal")
        for line in lines:
            if line["status"] == "check":
                if one or not line.get("depends_on"):
                    self.feedback(line)
            elif line["status"] == "unverified":
                self.tell("cannot_verify_line", n=line["id"])
            elif line["status"] == "start" and one:
                self.tell("is_question" if line["id"] == 1 else "no_steps")
            elif one and not has_x(line["meaning"]):
                self.tell("line", n=line["id"])
                self.tell("equal")
            elif one:
                self.tell("line_matches", n=line["id"], other=self.compared_with(line))
