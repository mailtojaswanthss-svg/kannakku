"""Hear a graph: which curve, what we say about it, and the heights that the page plays."""

import json

import pytest

from app import app
from kannakku.graphs import AGAIN, CANT, CROSSES, LISTEN, MEET, WHICH, points_of
from kannakku.notebook import empty, load
from tests.test_notebook import Session


@pytest.mark.parametrize("said,facts", [
    ("play the graph of 2x + 1", "The graph of y equals 2 x plus 1. It is a straight line. It goes up as you move right. For each step to the right, it goes up by 2. It crosses the y line at 1, and the x line at minus 1 by 2."),
    ("how does the graph of y = -3x + 6 look", "The graph of y equals minus 3 x plus 6. It is a straight line. It goes down as you move right. For each step to the right, it goes down by 3. It crosses the y line at 6, and the x line at 2."),
    ("graph of x squared", "The graph of y equals x squared. It is a curve like the letter U. It meets the x line once. Its lowest point is where x is 0, and y is 0. It goes through the middle, where x and y are both zero."),
    ("play the graph of 4 minus x squared", "The graph of y equals 4 minus x squared. It is a curve like the letter U, upside down. It meets the x line 2 times. Its highest point is where x is 0, and y is 4. It crosses the y line at 4, and the x line at minus 2, and 2."),
    ("how does y equals x squared plus 1 look on a graph", "The graph of y equals x squared, plus 1. It is a curve like the letter U. It never reaches the x line. Its lowest point is where x is 0, and y is 1. It crosses the y line at 1."),
    ("graph x cubed", "The graph of y equals x cubed. It goes up all the way. It meets the x line once. It goes through the middle, where x and y are both zero."),
    ("plot y = 5", "The graph of y equals 5. It is a flat line. Its height is always 5."),
    ("play the graph of x + y = 5", "The graph of y equals 5 minus x. It is a straight line. It goes down as you move right. For each step to the right, it goes down by 1. It crosses the y line at 5, and the x line at 5."),
    ("play the graph of sin x", "The graph of y equals sin x. It is a wave. It starts at zero, goes up to 1, and then down to minus 1. One whole wave takes 360 degrees.")])
def test_it_describes_a_graph(said, facts):
    s = Session()
    assert " ".join(s.hear(said).split()) == f"{LISTEN} {facts} {AGAIN}"
    assert " ".join(s.hear("repeat").split()) == f"{LISTEN} {facts} {AGAIN}" and not s.lines


@pytest.mark.parametrize("said,answer", [("play the graph of banana", CANT), ("play the graph of 1 by x", CANT), ("graph of x to the power of 5", CANT), ("graph of x + y + z = 1", CANT), ("play the graph", WHICH)])
def test_it_says_what_it_cannot_play(said, answer):
    assert Session().hear(said) == answer


def test_the_heights():
    def curve(text):
        return points_of([text])["curves"][0]
    up, down, bowl = curve("2x+1"), curve("6-3x"), curve("x^2-4")
    assert up == sorted(up) and down == sorted(down, reverse=True)
    assert bowl[0] == bowl[-1] == max(bowl) and min(bowl) == bowl[60] < 0 and points_of(["x^2-4"])["zero"] == 0.5
    one, other = points_of(["5-x", "x-1"])["curves"]
    assert min(abs(a - b) for a, b in zip(one, other)) < 0.02 and one[0] > other[0] and one[-1] < other[-1]  # we hear them meet


@pytest.mark.parametrize("curves", [["0"], ["1000"], ["x"], ["100x"], ["x/100"], ["x^2+100"], ["x^2-10000"], ["x^3-3x"], ["-x^3+300x^2"], ["1000000x-1"], ["1000000x-1", "x"], ["sinx"], ["x", "x"], ["x", "x+1"], ["100x", "5"]])
def test_every_height_is_on_the_page(curves):
    made = points_of(curves)
    assert 0 <= made["zero"] <= 1 and all(len(points) == 121 and all(-1 <= height <= 1 for height in points) for points in made["curves"])


def test_the_graph_of_their_question_does_not_give_the_answer():
    s = Session("x squared minus 5 x plus 6 equals 0")
    said = s.hear("play the graph")
    assert said.endswith(f"It meets the x line 2 times. {CROSSES} {AGAIN}") and " at " not in said.replace(LISTEN, "")
    assert " at " not in s.hear("play the graph of x squared minus 5 x plus 6").replace(LISTEN, "")  # by its name, it is the same one
    assert "minus 16, and the x line at minus 4, and 4" in s.hear("play the graph of x squared minus 16")  # another one
    s.hear("x = 2 or x = 3")
    assert "the x line at 2, and 3" in s.hear("play the graph") and len(s.lines) == 2
    assert MEET in Session("x + y = 5", "x - y = 1").hear("play the graph")
    assert "x line at 5" not in Session("2x + 5 = 15").hear("how does its graph look")


def test_the_page_gets_the_points_and_can_send_the_graph_back():
    def turn(text, book):
        return app.test_client().post("/api/turn", data={"text": text, "notebook": json.dumps(book), "language": "en-IN"}).get_json()
    first = turn("play the graph of x squared", empty())
    assert [len(part["graph"]["curves"]) for part in first["say"] if "graph" in part] == [1]
    assert turn("repeat", first["notebook"])["say"] == first["say"]
    assert turn("2x = 6", first["notebook"])["notebook"]["graph"] is None
    for damaged in (5, "hello", "question", "x^99", "x" * 500):
        with pytest.raises(ValueError):
            load({**empty(), "graph": damaged})
