"""Checks the page without a browser: its files are served, and its words fit together."""

import json
import re

import pytest

from app import app
from experiments.page_voice import more_words, sentences
from kannakku.notebook import take_turn
from kannakku.replies import ENGLISH, TAMIL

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
