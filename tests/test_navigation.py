"""No network or real recordings."""
import io
import json

import pytest

import app
from kannakku import navigation as nav
from kannakku.notebook import empty


@pytest.mark.parametrize("phrase", [
    "Start", "Begin!", "Let's begin.", "Open Kannakku", "Open kannaku", "Open kannak", "Start பண்ணுங்க",
    "தொடங்கு", "शुरू करें", "ప్రారంభించండి", "തുടങ്ങുക", "ಪ್ರಾರಂಭಿಸಿ", "শুরু করুন", "सुरू करा",
    "શરૂ કરો", "ਸ਼ੁਰੂ ਕਰੋ", "ଆରମ୍ଭ କରନ୍ତୁ",
])
def test_start(phrase):
    assert nav.navigate(phrase, "home", [], lambda: pytest.fail("unexpected request")) == "start"


@pytest.mark.parametrize(("phrase", "action"), [
    ("previous option", "previous"), ("where am I?", "where"), ("read available options", "options"),
    ("அடுத்த விருப்பம்", "next"), ("select pannunga", "select"), ("நான் எங்க இருக்கேன்", "where"),
    ("take me to the home screen", "home"), ("முகப்பு", "home"), ("ஹோம்போ", "home"),
    ("Please open practice", "practice"), ("change language", "language"), ("தமிழ்", "ta-IN"),
    ("slower", "slow"), ("go back", "back"), ("my progress", "progress"), ("scan textbook", "scan"),
    ("Please move focus to the button after this", "next"), ("take me to preferences", "settings"),
    ("Tamil demo", "dub"), ("Play the demo in Tamil", "dub"), ("The demo in Tamil. Dubbed by Sarvam.", "dub"),
    ("choose option 12", "option:12"), ("show me all the controls", "options"),
])
def test_controls(phrase, action):
    assert nav.navigate(phrase, "notebook", [], lambda: True) == action


@pytest.mark.parametrize("text", ["next step", "read line one", "why?", "edit line 1 3x=9", "2x+5=15",
                                  "start a new question", "go back to line 2", "undo", "லைன் 1 படிங்க"])
def test_notebook_keeps_its_commands(text):
    assert nav.navigate(text, "notebook", [], lambda: True) is None


@pytest.mark.parametrize("text", ["I open the brackets", "open the bracket", "bracket open pannu",
                                  "I move to the other side", "I switch to the other side"])
def test_a_student_can_explain_a_step(text):
    assert nav.navigate(text, "notebook", [], lambda: pytest.fail("model")) is None


def test_no_math_on_menus_or_dictated_text():
    assert nav.navigate("x=9", "home", [], lambda: True) == "unknown"
    assert nav.navigate("x=9", "typing", [], lambda: True) == "dictate:x=9"
    assert nav.navigate("press me", "teacher", ["Press me"], lambda: True) == "control:0"


def test_model_is_budgeted_and_cannot_click(monkeypatch):
    def classify(prompt, text, name, schema):
        assert "settings" in prompt and name == "navigation"
        return {"intent": "select"}
    monkeypatch.setattr(nav.sarvam, "_classify", classify)
    assert nav.navigate("focus elsewhere", "settings", [], lambda: False) == "unknown"
    monkeypatch.setattr(nav.sarvam, "_classify", lambda *_: {"intent": "home"})
    assert nav.navigate("focus elsewhere", "settings", [], lambda: True) == "unknown"
    assert nav.navigate("focus elsewhere", "settings", [], lambda: False) == "home"


def test_precedes_math_only_for_opted_in_audio(monkeypatch):
    monkeypatch.setattr(app.sarvam, "transcribe", lambda *_: "open Kannakku")
    monkeypatch.setattr(app, "_spend", lambda *_: None)
    monkeypatch.setattr(app, "has_steps", lambda *_: pytest.fail("math parsing"))
    data = dict(notebook=json.dumps(empty()), language="en-IN", screen="home")
    client = app.app.test_client()
    assert client.post("/api/turn", data=dict(data, audio=(io.BytesIO(b"clip"), "mic"))).json == {
        "action": "navigate", "intent": "start", "say": [], "error": None}
    # A dictated line is read back, so the live server has to know it.
    monkeypatch.setattr(app.sarvam, "transcribe", lambda *_: "3x=12")
    answer = client.post("/api/turn", data=dict(data, screen="typing", audio=(io.BytesIO(b"clip"), "mic"))).json
    assert answer["say"] == [{"text": "3x=12", "language": "en-IN", "side": "centre"}]
    monkeypatch.setattr(app, "has_steps", lambda *_: False)  # typed lines are never navigation
    assert client.post("/api/turn", data=dict(data, text="x=5")).json["action"] == "add"



@pytest.mark.parametrize("screen", ["notebook", "practice", "progress", "dark"])
@pytest.mark.parametrize("text", ["Show me an example", "can you show me an example please",
                                  "another example", "teach me", "உதாரணம் சொல்லுங்க", "udharanam sollunga",
                                  "teach me the answer", "teach me the next step"])
def test_teaching_and_refusals_keep_the_original_notebook_route(screen, text):
    assert nav.navigate(text, screen, ["Teach me", "Play an example"], lambda: pytest.fail("model")) is None


@pytest.mark.parametrize("text", ["play an example", "could you show me an example please",
                                  "walk me through a similar example", "give me a worked example"])
def test_implicit_lesson_never_plays_the_landing_demo(text):
    assert nav.navigate(text, "notebook", [], lambda: True) == "teach"
    assert nav.navigate("play an example", "home", [], lambda: True) == "example"
    assert nav.navigate("show me an example", "home", [], lambda: True) is None
