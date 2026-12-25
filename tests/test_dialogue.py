"""Real turn and verifier, no network. Only synthetic notebook state and audio."""
import pytest

from experiments.dialogue_eval import Session
from kannakku import dialogue, sarvam
from kannakku.notebook import load
from kannakku.replies import LANGUAGES


@pytest.fixture
def student(monkeypatch):
    monkeypatch.setattr(sarvam, "explanation", lambda *_: None)
    monkeypatch.setattr(sarvam, "_post", lambda *a, **k: pytest.fail("Unexpected external call"))
    return Session("en-IN")


def commit(student, text, action="add"):
    before = load(student.book)
    proposal, _ = student.send(text)
    assert proposal["action"] == "confirm"
    assert student.book == before and proposal["slip"] is None
    result, _ = student.send("yes")
    assert result["action"] == action
    return result


@pytest.mark.parametrize("wrong", ["2x=100", "x=10", "2x=-10", "2x+5=50"])
def test_reject_misheard_edit(student, wrong):
    commit(student, "2x+5=15")
    commit(student, "2x=10")
    before = load(student.book)
    result, _ = student.send("edit line two, " + wrong)
    assert result["action"] == "confirm" and result["say"][0]["text"] == "Line 2."
    assert "=".join(p["maths"] for p in result["say"] if "maths" in p) == wrong
    for text in ("yes but wait", "repeat", "okay", "no"):
        student.send(text)
        assert student.book == before
    assert not student.token


def test_audio_readback_requires_explicit_yes(student, monkeypatch):
    monkeypatch.setattr(sarvam, "speak", lambda *args: b"test")
    monkeypatch.setattr(sarvam, "transcribe", lambda *args: "2x+5=50")
    assert student.send("2x+5=15", True)[0]["action"] == "confirm"
    assert not student.book["lines"]
    monkeypatch.setattr(sarvam, "transcribe", lambda *args: "No.")
    assert student.send("no", True)[0]["action"] == "cancel"
    assert not student.book["lines"]
    commit(student, "2x+5=15")
    assert len(student.book["history"]) == 1


def test_pending_ambiguity_and_edit(student):
    commit(student, "2x=10")
    student.send("edit line one")
    student.send("x plus one by two equals three")
    assert len(student.book["pending"]["options"]) == 2
    commit(student, "second", "edit")
    assert student.book["lines"][0]["meaning"]["left"] == "x+1/2"
    student.send("undo")
    assert student.book["lines"][0]["meaning"]["left"] == "2x"


def test_stale_tampered_and_expired(student, monkeypatch):
    student.send("2x=10")
    saved = student.token
    student.token = "junk" + saved
    assert student.send("yes")[0]["action"] == "cancel"
    commit(student, "x=1")
    student.token = saved
    assert student.send("yes")[0]["action"] == "cancel"
    student.send("x=3")
    monkeypatch.setattr(dialogue, "MAX_AGE", -1)
    assert student.send("yes")[0]["action"] == "cancel"
    assert len(student.book["lines"]) == 1


def test_memory_is_bounded_and_reset_after_edit(student):
    commit(student, "2x=10")
    assert student.send("What does coefficient mean?")[0]["topic"] == "coefficient"
    for text in ("why?", "help me", "I do not understand", "explain differently"):
        result = student.send(text)[0]
        assert result["topic"] == "coefficient"
    history = dialogue._tokens.loads(student.token)["recent"]
    assert len(history) == 3 and history[-1]["question"] == text
    assert history[0]["explanation"] != history[1]["explanation"]
    commit(student, "edit line one, 2x=12", "edit")
    assert not student.token
    assert student.send("help me")[0]["topic"] == "hint"


def test_confirm_example_before_leaving_context(student):
    commit(student, "2x+5=15")
    assert student.send("I'm stuck")[0]["action"] == "confirm"
    assert not student.book["example"]
    student.send("no")
    assert not student.book["example"]
    student.send("I'm stuck")
    assert student.send("yes")[0]["action"] == "example"
    student.send("no")
    assert not student.book["example"] and len(student.book["lines"]) == 1


def test_correctness_survives_rephrasing_and_language_change(student):
    commit(student, "2x+5=15")
    bad = commit(student, "2x=20")
    assert bad["notebook"]["lines"][-1]["status"] == "check"
    assert student.send("why?")[0]["topic"] == "mistake"
    student.language = "ta-IN"
    result = student.send("வேற மாதிரி சொல்லுங்க")[0]
    assert result["topic"] == "mistake" and all(p["language"] == "ta-IN" for p in result["say"])
    assert not student.book["example"]
    commit(student, "edit line 2, 2x=10", "edit")
    assert student.book["lines"][-1]["status"] == "ok"
    assert student.send("ஏன்?")[0]["topic"] == "compare"


def test_model_follow_is_bound_to_session(student, monkeypatch):
    commit(student, "2x=10")
    student.send("What does coefficient mean?")
    monkeypatch.setattr(sarvam, "asks_about_maths", lambda *_: True)

    def follow(text, language, context, memory):
        assert memory[-1]["topic"] == "coefficient"
        assert context[0]["left"] == "2x"
        return dict(topic="follow", line=999, other=None)

    monkeypatch.setattr(sarvam, "question_topic", follow)
    result = student.send("Could you unpack the previous idea?")[0]
    assert result["topic"] == "coefficient" and "copies" in result["say"][0]["text"]
    assert len(student.book["lines"]) == 1


def test_complete_confirmation_languages():
    assert set(dialogue.PROMPT) == set(LANGUAGES)


def test_why_after_read_targets_an_earlier_mistake(student):
    commit(student, "2x+5=15")
    commit(student, "2x=20")
    commit(student, "x=5")
    student.send("read line two")
    result = student.send("why?")[0]
    assert result["topic"] == "mistake"
    assert result["say"][0]["text"] == "Line 2."


def test_arithmetic_and_unverified_steps_never_become_verified(student):
    commit(student, "x=x")
    commit(student, "2x=2x")
    for question in ("why?", "explain differently", "help me"):
        result = student.send(question)[0]
        assert "verify" in result["say"][0]["text"]
    assert student.book["lines"][-1]["status"] == "unverified"


@pytest.mark.parametrize("language,yes,no", [("en-IN", "yes", "no"), ("ta-IN", "ஆம்", "இல்லை"),
                                            ("ta-IN", "aama", "illa")])
def test_multilingual_confirmation(student, language, yes, no):
    student.language = language
    student.send("2x+5=50")
    assert student.send(no)[0]["action"] == "cancel"
    student.send("2x+5=15")
    assert student.send(yes)[0]["action"] == "add"
    assert student.book["lines"][0]["meaning"]["right"] == "15"


def test_saaras_y_after_a_concept_question(student, monkeypatch):
    student.send("What does coefficient mean?")
    monkeypatch.setattr(sarvam, "speak", lambda *args: b"test")
    monkeypatch.setattr(sarvam, "transcribe", lambda *args: "Y.")
    result = student.send("why?", True)[0]
    assert result["topic"] == "coefficient"
    assert "copies" in result["say"][0]["text"]


def test_too_hard_does_not_replace_work_without_confirmation(student):
    commit(student, "3x+4=19")
    assert student.send("too hard")[0]["action"] == "confirm"
    assert student.send("no")[0]["action"] == "cancel"
    assert student.book["lines"][0]["meaning"]["left"] == "3x+4"
    student.send("too hard")
    assert student.send("yes")[0]["action"] == "practice"
