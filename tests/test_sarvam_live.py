"""Opt-in paid API smoke tests using fixed public phrases only.

Set KANNAKKU_LIVE_SARVAM=1 and SARVAM_API_KEY in the process environment.
Run python -m pytest tests/test_sarvam_live.py. No files are uploaded or saved.
"""
import os

import pytest

from kannakku import sarvam
from kannakku.parser import parse

pytestmark = pytest.mark.skipif(
    os.getenv("KANNAKKU_LIVE_SARVAM") != "1" or not os.getenv("SARVAM_API_KEY", "").strip(),
    reason="Live Sarvam tests require explicit opt-in and an environment key",
)


def test_live_bulbul_and_saaras():
    audio = sarvam.speak("Repeat the last line.", "en-IN")
    assert audio.startswith(b"RIFF")
    assert sarvam.transcribe(audio, "test.wav", "en-IN", "codemix")


def test_live_prism():
    heard = "x plus one by two equals three"
    options = parse(heard)
    option, probability = sarvam.choose_meaning(heard, options)
    assert option in options and 0.5 <= probability <= 1


def test_live_command():
    assert sarvam.read_command("Please read line three", 3) == {"action": "read_line", "line": 3}


@pytest.mark.parametrize("question,language,topic", [
    ("Why does line two match line one?", "en-IN", "compare"),
    ("What mistake did I make?", "en-IN", "mistake"),
    ("Why should I subtract instead of add?", "en-IN", "inverse"),
    ("What does coefficient mean?", "en-IN", "coefficient"),
    ("Help me understand this step.", "en-IN", "compare"),
    ("What should I consider next?", "en-IN", "hint"),
    ("coefficient na enna?", "ta-IN", "coefficient"),
    ("गुणांक का क्या मतलब है?", "hi-IN", "coefficient"),
])
def test_live_question_routing(question, language, topic):
    lines = [{"line": 1, "left": "2x+5", "right": "15", "status": "start"},
             {"line": 2, "left": "2x", "right": "10", "status": "ok"}]
    result = sarvam.question_topic(question, language, lines)
    assert result["topic"] == topic
    if "line two" in question:
        assert {result["line"], result["other"]} == {1, 2}
