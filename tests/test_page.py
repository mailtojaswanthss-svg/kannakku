"""Checks the page without a browser: its files are served, and its words fit together."""

import json
import re

import pytest

from app import app
from experiments.page_voice import more_words, read_by, sentences
from kannakku.notebook import empty, load, take_turn
from kannakku.parser import parse
from kannakku.replies import ENGLISH, LANGUAGES, TAMIL
from kannakku.speech import aloud
from production import page_words

client = app.test_client()


def read(path):
    return client.get(path).text.replace("\r\n", "\n")  # Git on Windows changes the ends of lines


PAGE = read("/")
WORDS = read("/static/words.js")
SCRIPTS = "".join(read(path) for path in re.findall(r'src="(/static/[\w-]+\.js)"', PAGE))
NOTEBOOK = {
    "lines": [
        {"id": 1, "heard": "", "meaning": {"left": "2x+5", "right": "15"}, "status": "start"},
        {"id": 2, "heard": "", "meaning": {"left": "2x", "right": "20"}, "status": "check"},
    ],
    "pending": None,
    "history": [[]],
}


@pytest.mark.parametrize("path", re.findall(r'(?:src|href)="(/static/[^"]+)"', PAGE))
def test_every_file_of_the_page_is_served(path):
    assert client.get(path).status_code == 200


def test_every_word_on_the_page_exists_in_both_languages():
    known = set(re.findall(r"^  (\w+): \[", WORDS, re.MULTILINE))
    used = set(re.findall(r'data-(?:words|name)="(\w+)"', PAGE)) | set(re.findall(r'\bwords\("(\w+)"\)', SCRIPTS))
    assert used <= known
    assert len(known) == len(re.findall(r'^  \w+: \[".+",\s+".*[஀-௿].*"\],$', WORDS, re.MULTILINE))

    for language, words in more_words().items():
        assert words.keys() == known | {"help"} and all(words.values()), language
        assert f'value="{language}"' in PAGE


def test_the_app_understands_every_command_in_the_help():
    commands = re.findall(r'^  \["(.+)", "(.+)"\],$', WORDS, re.MULTILINE)
    assert len(commands) >= 6
    for pair in commands:
        for heard, language in zip(pair, (ENGLISH, TAMIL)):
            assert take_turn(heard, NOTEBOOK, language=language)["action"] != "unclear", heard


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_example_needs_no_live_voice(language):
    """A judge presses "Play an example" first. It must work when Sarvam is slow, down, or over our limit."""
    book, recorded, actions = empty(), sentences(), []
    first, then = (json.loads(re.search(rf"^const {name} = (\[.+?\]);", read("/static/story.js"), re.MULTILINE)[1])
                   for name in ("EXAMPLE", "AND_THEN"))
    said = json.loads(re.search(r"^const EXAMPLE_SAID = (\[.+?\]);", read("/static/story.js"), re.MULTILINE)[1])
    assert all(("student", line) in recorded for line in said + then)
    assert [parse(line) for line in said] == [parse(line) for line in first]  # the student says what we send
    for line in first + then:
        turn = take_turn(line, load(book), language=language)
        book = turn["notebook"]
        actions.append(turn["action"])
        assert not [part for part in read_by(language, turn["say"]) if part not in recorded]
    assert actions == ["add", "add", "why", "edit", "ask"] and [line["status"] for line in book["lines"]] == ["start", "ok"]
    for answer in ("first", "second"):  # a judge can press one of the two buttons
        turn = take_turn(answer, load(book), language=language)
        assert turn["action"] == "add" and all(part in recorded for part in read_by(language, turn["say"]))


def test_every_sentence_the_page_says_itself_has_a_recording():
    """If this fails, you changed a sentence. Run: python -m experiments.page_voice"""
    table = json.loads(re.search(r"{.*}", read("/static/recorded.js"), re.DOTALL)[0])
    recorded = {(language, text): name for language, names in table.items() for text, name in names.items()}
    assert recorded == sentences()
    assert all(client.get(f"/static/voice/{name}").status_code == 200 for name in recorded.values())

    texts = {name: pair for name, *pair in re.findall(r'^  (\w+): \["(.+)",\s+"(.+)"\],$', WORDS, re.MULTILINE)}
    said = {name for call in re.findall(r"\b(?:tellWords|ours)\(([^)]+)\)", SCRIPTS) for name in re.findall(r'"(\w+)"', call)}
    assert {"noMic", "noInternet", "service", "heardNothing"} <= said
    for name in said:
        assert (ENGLISH, texts[name][0]) in recorded and (TAMIL, texts[name][1]) in recorded, name
        assert all((language, words[name]) in recorded for language, words in more_words().items()), name


def test_every_id_is_used_once():
    ids = re.findall(r'\sid="([^"]+)"', PAGE)
    assert len(ids) == len(set(ids))


def test_voice_navigation_can_name_every_player_and_never_goes_silent_on_a_list():
    for name in re.findall(r'<audio [^>]*aria-labelledby="([\w-]+)"', PAGE):
        assert re.search(rf'id="{name}"[^>]*>([^<]+)<', PAGE)[1] in page_words()  # the live server says only these
    assert "<audio" in PAGE and not re.search(r"<audio [^>]*aria-label=", PAGE)
    assert 'node.matches("a,select,' in read("/static/navigation.js")  # a script can't open a list
