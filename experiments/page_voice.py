"""Record the sentences that never change, in Kannakku's own voice, for the page.

They start at once, cost nothing to play, and still work when the voice service or the internet is down.
Apart from our own example, anything with an equation in it is never recorded. It is made live, and not kept.

Run this after you change a sentence in static/words.js or kannakku/replies.py. It needs ffmpeg and the key:
    python -m experiments.page_voice
It records only what is new, and tells you what that cost. With --cost, it only tells you what it would cost.
"""

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1
from pathlib import Path

from kannakku import graphs, higher, homework, sarvam, stories, story_talk, tamil_stories
from kannakku.higher_bank import WORDS
from kannakku.languages import MORE
from kannakku.limits import RUPEES_PER_LETTER
from kannakku.notebook import ASK_EXAMPLE, ASK_WHY, FIRST_STEP, NEXT_ONE, NOT_AN_EQUATION, PLAYED, WELL_DONE, WHAT_IS_X, empty, load, take_turn
from kannakku.replies import ENGLISH, LANGUAGES, REPLIES, TAMIL
from kannakku.speech import aloud
from kannakku.tamil_maths import in_tamil

STATIC = Path(__file__).resolve().parents[1] / "static"
VOICE = STATIC / "voice"

FROM_THE_PAGE = ("exampleDone", "copied", "noMic", "noInternet", "noVoice", "handsFreeOn", "handsFreeOff", "cantHandsFree",
                 "holdFlat", "moveHigher", "cameraGaveUp", "noCamera")  # their names in words.js
WITH_A_NUMBER = ("line", "matches", "check", "removed")  # their names in replies.py
LINES = 12  # most solutions are shorter. Higher line numbers are spoken live
STUDENT, STUDENT_VOICE = "student", "dev_en_conversational"  # who asks in "Play an example". What they say is in static/story.js
TAMIL_READER = "ta-reader"  # English maths in the Tamil voice, so a Tamil student hears one voice. The same name is in static/sound.js
GRAPHS = ("2x+1", "1-2x", "x^2", "x^2+1", "x^2-1", "1-x^2", "x^3", "-x^3", "x^3-3x", "3x-x^3", "x^3-3x+2", "x^3-3x+9", "sinx", "cosx")  # one of every kind
ENGLISH_ONLY = (  # not in REPLIES. What has Tamil in tamil_words.py is recorded in Tamil too
    WHAT_IS_X, FIRST_STEP, ASK_WHY, ASK_EXAMPLE, NOT_AN_EQUATION, WELL_DONE, NEXT_ONE,
    higher.SAY_ANSWER, higher.SECOND, higher.ONE_MORE, higher.NEVER_MEET, higher.OTHER_KIND, higher.CANT, higher.OVER, higher.NOT_OVER, higher.NO_NUMBER, higher.MENU, higher.MORE_MATHS, higher.LESSON_OVER,
    homework.ON_THE_PAGE, homework.NOTHING_YET, homework.HAND_IN, *(topic["how"] for topic in higher.LESSONS.values()),
    *story_talk.SENTENCES, *stories.QUESTIONS, *graphs.SENTENCES, graphs.MIDDLE, *(fact for curve in GRAPHS for fact in graphs.facts(curve, hides=True)),
    *dict.fromkeys(why for topic in higher.LESSONS.values() for why, _ in topic["example"] if why), *(meaning for _, meaning in WORDS),
    "3 x plus 1, equals, 2 x plus 6.",  # the line in the story. Equations are always read in English
    "The service took too long. Please try again.",  # from sarvam.py, which has no Tamil
    "I couldn't connect. Please check your internet.",
    "The service couldn't process that input. Please try again.",
)


def more_words() -> dict[str, dict]:
    """The words in static/more-words.js, which are written as JSON."""
    page = (STATIC / "more-words.js").read_text(encoding="utf-8")
    return json.loads(page[page.index("= {") + 2:page.rindex(";")])


def example() -> list[tuple[str, str]]:
    """Every sentence in "Play an example", in every language, up to the answer to its last question."""
    page = (STATIC / "story.js").read_text(encoding="utf-8")
    first, student = (json.loads(re.search(rf"^const {name} = (\[.+?\]);", page, re.MULTILINE)[1]) for name in ("EXAMPLE_SAID", "AND_THEN"))
    spoken = [(STUDENT, text) for text in first + student]
    for language in LANGUAGES:
        book = empty()
        for line in PLAYED + student:
            turn = take_turn(line, load(book), language=language)
            book = turn["notebook"]
            spoken += read_by(language, turn["say"])
        for answer in ("first", "second"):
            spoken += read_by(language, take_turn(answer, load(book), language=language)["say"])
    return spoken


def read_by(page_language: str, parts: list[dict]) -> list[tuple[str, str]]:
    return [(TAMIL_READER if page_language == TAMIL and language == ENGLISH else language, text) for language, text in aloud(parts)]


def sentences() -> dict[tuple[str, str], str]:
    """Every sentence to record: {(language, text): file name}. A new text gets a new file name."""
    page = (STATIC / "words.js").read_text(encoding="utf-8")
    pairs = [re.search(rf'^  {name}: \["(.+)",\s+"(.+)"\],$', page, re.MULTILINE).groups() for name in FROM_THE_PAGE]
    for name, pair in REPLIES.items():
        count = LINES if name in WITH_A_NUMBER else 0 if "{" in pair[0] else 1
        pairs += [tuple(text.format(n=number, other=number) for text in pair) for number in range(1, count + 1)]
    spoken = [key for pair in pairs for key in zip((ENGLISH, TAMIL), pair)] + [(ENGLISH, text) for text in ENGLISH_ONLY] + example()
    spoken += [(TAMIL, part["text"]) for part in in_tamil([{"text": text, "language": ENGLISH, "side": "centre"} for text in ENGLISH_ONLY]) if part["language"] == TAMIL]
    spoken += [(TAMIL, text) for text in tamil_stories.QUESTIONS]
    spoken += [(ENGLISH, json.loads(re.search(r'^const FIRST_TALK = (".+");', page, re.MULTILINE)[1])), (TAMIL_READER, "3 x plus 1, equals, 2 x plus 6.")]
    for language, words in more_words().items():
        spoken += [(language, words[name]) for name in FROM_THE_PAGE]
        for name, text in MORE[language].REPLIES.items():
            count = LINES if name in WITH_A_NUMBER else 0 if "{" in text else 1
            spoken += [(language, text.format(n=number, other=number)) for number in range(1, count + 1)]
    by = {ENGLISH: sarvam.VOICES[ENGLISH], STUDENT: STUDENT_VOICE}  # another voice needs another file, or browsers keep the old one
    return {(language, text): sha1(f"{by.get(language, language)} {text}".encode()).hexdigest()[:12] + ".mp3" for language, text in spoken}


def record(language: str, text: str, path: Path) -> None:
    command = ["ffmpeg", "-v", "error", "-i", "-", "-ac", "1", "-b:a", "48k", "-f", "mp3", "-"]
    speaker = {STUDENT: STUDENT_VOICE, TAMIL_READER: sarvam.VOICES[TAMIL]}.get(language)
    audio = sarvam.speak(text, ENGLISH if speaker else language, speaker=speaker)
    path.write_bytes(subprocess.run(command, input=audio, capture_output=True, check=True).stdout)


def main() -> None:
    if "--cost" in sys.argv:
        letters = sum(len(text) for (_, text), name in sentences().items() if not (VOICE / name).exists())
        return print(f"about {letters * RUPEES_PER_LETTER:.1f} rupees for {letters} letters")
    VOICE.mkdir(exist_ok=True)
    wanted = sentences()
    new = [(*key, VOICE / name) for key, name in wanted.items() if not (VOICE / name).exists()]
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda sentence: record(*sentence), new))
    for path in set(VOICE.glob("*.mp3")) - {VOICE / name for name in wanted.values()}:
        path.unlink()  # the sentence was changed or removed
    table = {language: {text: name for (spoken_in, text), name in wanted.items() if spoken_in == language}
             for language in (*LANGUAGES, TAMIL_READER, STUDENT)}
    (STATIC / "recorded.js").write_text(
        "// Made by experiments/page_voice.py, so do not edit it. These sentences have a recording in static/voice.\n"
        f"const RECORDED = {json.dumps(table, ensure_ascii=False, indent=2)};\n", encoding="utf-8", newline="\n")
    letters = sum(len(text) for _, text, _ in new)
    print(f"{len(wanted)} sentences, {len(new)} new, about {letters * RUPEES_PER_LETTER:.1f} rupees")


if __name__ == "__main__":
    main()
