"""Real notebook and request handling with a scripted planner, no API calls."""
import json

import pytest

import app
from kannakku import orchestration, sarvam
from tests.test_checkpoint_tutor import send, setup


@pytest.fixture
def planner(monkeypatch):
    states = []
    monkeypatch.setattr(app, "_spend", lambda *_: None)
    monkeypatch.setattr(sarvam, "_post", lambda *a, **kw: pytest.fail("unexpected network"))

    def install(*plans):
        def route(text, language, lines, state):
            states.append((lines, state))
            return plans[len(states)-1]
        monkeypatch.setattr(sarvam, "student_intent", route)
        return states
    return install


def test_retry_only_accepts_evidenced_equation(planner):
    states = planner({"intent": "add", "expression": "8x=40"},
                     {"intent": "add", "expression": "8x=32"})
    result = send("okay so um jot down 8x=32 for us", setup())
    assert states[1][1]["validation_error"] == "equation"
    assert not result["notebook"]["lines"]
    assert result["notebook"]["pending"]["proposal"]["right"] == "32"


def test_no_third_attempt_or_invented_equation(planner):
    plan = {"intent": "add", "expression": "8x=40"}
    states = planner(plan, plan)
    result = send("okay so um jot down 8x=32 for us", setup())
    assert len(states) == 2 and result["action"] == "unclear"
    assert not result["notebook"]["pending"] and not result["notebook"]["lines"]


def test_recent_untrusted_data():
    assert orchestration.recent("{" * 3000, 1) == []
    data = [{"action": "add", "transcript": "secret"}] * 8 + [{"action": "erase"}]
    assert orchestration.recent(json.dumps(data), 1) == [{"action": "add", "lesson": None}] * 3


def test_relative_reference_and_verified_context(planner):
    states = planner({"intent": "recall", "line": 1})
    result = send("could you play my latest entry aloud for me please", setup("x+1=5", "x=7"))
    assert states[0][0][-1]["status"] == "check"
    assert result["topic"]["line"] == 2


def test_no_navigation_from_text(planner):
    plan = {"intent": "navigate", "destination": "home"}
    planner(plan, plan)
    result = send("would you transport me to the beginning please", setup(), screen="notebook")
    assert result["action"] == "unclear"


@pytest.mark.parametrize("key,value", [("line", True), ("other", -1), ("intent", "erase"),
                                       ("expression", "a"*201), ("destination", "javascript:")])
def test_invalid_fields(monkeypatch, key, value):
    plan = dict(intent="add", expression="", old="", line=None, other=None, topic="unknown", destination="unknown")
    plan[key] = value
    monkeypatch.setattr(sarvam, "_classify", lambda *a, **kw: plan)
    with pytest.raises(sarvam.SarvamError):
        sarvam.student_intent("test", "en-IN", [], {})


def test_check_cannot_narrow_verdict_without_reference(planner):
    planner({"intent": "check", "line": 1})
    result = send("can you audit the work in my notebook please", setup("x+1=5", "x=7"))
    assert result["say"][0]["text"] == "Check line 2."


def test_unchanged_edit_cannot_be_presented_as_a_correction(planner):
    plan = {"intent": "edit", "expression": "8x=32", "line": 1}
    planner(plan, plan)
    result = send("okay so um jot down 8x=32 for us", setup("8x=32"))
    assert result["action"] == "unclear"
    assert not result["notebook"]["pending"]
