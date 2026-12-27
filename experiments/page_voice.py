"""Record the sentences that never change, in Kannakku's own voice, for the page.

They start at once, cost nothing to play, and still work when the voice service or the internet is down.
Apart from our own example, anything with an equation in it is never recorded. It is made live, and not kept.

Run this after you change a sentence in static/words.js or kannakku/replies.py. It needs ffmpeg and the key:
    python -m experiments.page_voice
It records only what is new, and tells you what that cost.
"""

import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1
from pathlib import Path

from kannakku import sarvam
from kannakku.languages import MORE
from kannakku.limits import RUPEES_PER_LETTER
from kannakku.notebook import PLAYED, WHAT_IS_X, empty, load, take_turn
from kannakku.replies import ENGLISH, LANGUAGES, REPLIES, TAMIL

STATIC = Path(__file__).resolve().parents[1] / "static"
VOICE = STATIC / "voice"

FROM_THE_PAGE = ("exampleDone", "copied", "noMic", "noInternet", "noVoice", "handsFreeOn", "handsFreeOff", "cantHandsFree",
                 "holdFlat", "moveHigher", "cameraGaveUp", "noCamera")  # their names in words.js
WITH_A_NUMBER = ("line", "matches", "check", "removed")  # their names in replies.py
LINES = 12  # most solutions are shorter. Higher line numbers are spoken live
STUDENT, STUDENT_VOICE = "student", "gokul_ta_narration"  # who asks in "Play an example". What they say is in static/story.js
ENGLISH_ONLY = (
    WHAT_IS_X, "equals", "3 x plus 1", "2 x plus 6.",  # the line in the story. Equations are always read in English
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
    student = json.loads(re.search(r"^const AND_THEN = (\[.+?\]);", page, re.MULTILINE)[1])
    spoken = [(STUDENT, text) for text in student]
    for language in LANGUAGES:
        book = empty()
        for line in PLAYED + student:
            turn = take_turn(line, load(book), language=language)
            book = turn["notebook"]
            spoken += [(part["language"], part["text"]) for part in turn["say"]]
        for answer in ("first", "second"):
            spoken += [(part["language"], part["text"]) for part in take_turn(answer, load(book), language=language)["say"]]
    return spoken


def sentences() -> dict[tuple[str, str], str]:
    """Every sentence to record: {(language, text): file name}. A new text gets a new file name."""
    page = (STATIC / "words.js").read_text(encoding="utf-8")
    pairs = [re.search(rf'^  {name}: \["(.+)",\s+"(.+)"\],$', page, re.MULTILINE).groups() for name in FROM_THE_PAGE]
    for name, pair in REPLIES.items():
        count = LINES if name in WITH_A_NUMBER else 0 if "{" in pair[0] else 1
        pairs += [tuple(text.format(n=number, other=number) for text in pair) for number in range(1, count + 1)]
    spoken = [key for pair in pairs for key in zip((ENGLISH, TAMIL), pair)] + [(ENGLISH, text) for text in ENGLISH_ONLY] + example()
    for language, words in more_words().items():
        spoken += [(language, words[name]) for name in FROM_THE_PAGE]
        for name, text in MORE[language].REPLIES.items():
            count = LINES if name in WITH_A_NUMBER else 0 if "{" in text else 1
            spoken += [(language, text.format(n=number, other=number)) for number in range(1, count + 1)]
    return {key: sha1(" ".join(key).encode()).hexdigest()[:12] + ".mp3" for key in spoken}


def record(language: str, text: str, path: Path) -> None:
    command = ["ffmpeg", "-v", "error", "-i", "-", "-ac", "1", "-b:a", "48k", "-f", "mp3", "-"]
    audio = sarvam.speak(text, ENGLISH, speaker=STUDENT_VOICE) if language == STUDENT else sarvam.speak(text, language)
    path.write_bytes(subprocess.run(command, input=audio, capture_output=True, check=True).stdout)


def main() -> None:
    VOICE.mkdir(exist_ok=True)
    wanted = sentences()
    new = [(*key, VOICE / name) for key, name in wanted.items() if not (VOICE / name).exists()]
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda sentence: record(*sentence), new))
    for path in set(VOICE.glob("*.mp3")) - {VOICE / name for name in wanted.values()}:
        path.unlink()  # the sentence was changed or removed
    table = {language: {text: name for (spoken_in, text), name in wanted.items() if spoken_in == language}
             for language in (*LANGUAGES, STUDENT)}
    (STATIC / "recorded.js").write_text(
        "// Made by experiments/page_voice.py, so do not edit it. These sentences have a recording in static/voice.\n"
        f"const RECORDED = {json.dumps(table, ensure_ascii=False, indent=2)};\n", encoding="utf-8", newline="\n")
    letters = sum(len(text) for _, text, _ in new)
    print(f"{len(wanted)} sentences, {len(new)} new, about {letters * RUPEES_PER_LETTER:.1f} rupees")


if __name__ == "__main__":
    main()
