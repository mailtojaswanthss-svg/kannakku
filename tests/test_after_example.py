"""After "Play an example", the student's own question must not become line 3 of our example."""

import re
from pathlib import Path

import pytest

from kannakku.notebook import PLAYED
from tests.test_notebook import Session


def test_the_page_plays_the_same_two_lines():
    page = (Path(__file__).parents[1] / "static" / "story.js").read_text(encoding="utf-8")
    assert re.findall(r'"([^"]+)"', re.search(r"const EXAMPLE = \[(.+?)\]", page)[1]) == PLAYED


def test_their_own_question_is_line_1():
    s = Session(*PLAYED)
    assert s.hear("5x + 3 = 2x + 24") == "New question. Line 1. 5 x plus 3 equals 2 x plus 24." and s.reply["slip"] is None
    assert s.hear("3x = 27").endswith("Check line 2.") and "the 3" in s.hear("why?")


@pytest.mark.parametrize("words,lines", [
    ("why?", PLAYED), ("edit line 2, 2x = 10", ["2x+5=15", "2x=10"]), ("2x = 10", ["2x+5=15", "2x=10"]),
    ("x = 5", ["2x+5=15", "x=5"]), ("x = 10", [*PLAYED, "x=10"]), ("2x = 12", [*PLAYED, "2x=12"]), ("15 - 5 = 10", [*PLAYED, "15-5=10"]),
])
def test_they_can_still_work_on_the_example(words, lines):
    s = Session(*PLAYED)
    s.hear(words)
    assert s.lines == lines


def test_also_after_they_mended_the_example_and_undo_brings_it_back():
    s = Session(*PLAYED, "2x = 10")
    s.hear("7x - 1 = 13")
    assert s.lines == ["7x-1=13"]
    s.hear("undo")
    assert s.lines == ["2x+5=15", "2x=10"]


@pytest.mark.parametrize("words,lines", [
    ("5x + 3 = 2x + 24", ["5x+3=2x+24"]), ("second", None), ("no", ["2x+5=15", "2x=10"]), ("x = 5", ["2x+5=15", "2x=10", "x=5"]),
])
def test_after_the_whole_example_they_can_answer_or_go_on(words, lines):
    page = (Path(__file__).parents[1] / "static" / "story.js").read_text(encoding="utf-8")
    s = Session(*PLAYED, *re.findall(r'"([^"]+)"', re.search(r"const AND_THEN = \[(.+?)\]", page)[1]))
    s.hear(words)
    assert s.lines == lines if lines else len(s.lines) == 1 and s.notebook["pending"] is None


def test_the_same_question_of_their_own_is_not_the_example():
    s = Session("2x+5=15", "2x = 10")
    assert "start a new question?" in s.hear("7x - 1 = 13") and s.lines == ["2x+5=15", "2x=10"]  # it asks, and never starts by itself
