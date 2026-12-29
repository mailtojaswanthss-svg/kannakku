"""Regression contracts for the unified notebook shell; no paid service calls."""
from html.parser import HTMLParser
from pathlib import Path

from app import app

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = {}
        self.labels = set()
        self.scripts = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, attrs["id"]
            self.ids[attrs["id"]] = (tag, attrs)
        if tag == "label" and "for" in attrs:
            self.labels.add(attrs["for"])
        if tag == "script":
            self.scripts.append(attrs.get("src", ""))


def page():
    return Page(app.test_client().get("/").text)


def test_every_existing_workflow_still_has_its_native_control():
    parsed = page()
    expected = {
        "talk": "button", "voice-nav": "button", "begin": "button", "language": "select",
        "typing": "form", "typed": "input", "options": "div", "lines": "ol", "reply": "p",
        "hands-free": "button", "take-photo": "button", "guide": "button", "photo": "input",
        "view": "video", "voice": "fieldset", "contrast": "button", "dark": "dialog",
        "dark-talk": "button", "lights-on": "button", "lights-off": "button", "example": "button",
        "play-line": "button", "make-link": "form", "questions": "textarea", "ask-questions": "form",
        "wanted": "input", "link-status": "p", "link-questions": "ol", "send-link": "button",
        "record-note": "button", "make-note": "button", "note-sound": "audio", "note-language": "select",
        "call": "button", "demo-tamil": "audio", "announcer": "p", "share": "button",
    }
    for control, tag in expected.items():
        assert parsed.ids[control][0] == tag, control


def test_typed_and_teacher_fields_have_associated_labels():
    assert {"typed", "questions", "wanted", "language", "note-language"} <= page().labels


def test_new_shell_does_not_load_the_old_cinema_or_gpu_renderer():
    parsed = page()
    assert "cinema" not in parsed.ids
    assert {"workspace", "settings", "teachers", "empty-notebook"} <= parsed.ids.keys()
    assert "/static/presentation.js" in parsed.scripts
    assert "/static/shell.js" in parsed.scripts
    assert not any(name in "/static/field.js /static/stage.js /static/studio/bridge.js" for name in parsed.scripts)
    shell = (ROOT / "static/shell.js").read_text(encoding="utf-8")
    assert "requestAnimationFrame" not in shell and "fetch(" not in shell
    assert 'location.hash.startsWith("#q=")' in shell


def test_transcript_is_not_a_competing_live_region():
    parsed = page()
    assert "aria-live" not in parsed.ids["reply"][1]
    assert parsed.ids["announcer"][1]["role"] == "status"
    assert "autoplay" not in parsed.ids["demo-tamil"][1]
    assert "autoplay" not in parsed.ids["note-sound"][1]


def test_numbered_line_is_defined_without_showing_a_correction():
    html = app.test_client().get("/").text
    assert "One numbered line is one complete equation" in html
    assert "its left side, the = sign and the right side together" in html
    assert "Line 1 is the question you start with; line 2 is your own next full equation" in html
    assert "Kannakku does not give the correction" in html
    assert "2x = 10" not in html and "x = 5" not in html


def test_visible_feature_map_stays_outside_the_hideable_story_and_has_real_targets():
    html = app.test_client().get("/").text
    parsed = page()
    targets = {
        "talk", "typed", "repeat", "undo", "workspace", "teach-me", "get-question", "progress",
        "language", "contrast", "theme-day", "text-size", "ear-check", "slow", "reduce-motion", "lights-off",
        "take-photo", "teachers", "voice-nav", "begin", "demo-tamil",
    }
    workspace_controls = {"read-all", "check-work", "share", "hands-free"}
    assert html.index('id="features"') > html.index('id="workspace"')
    assert targets <= parsed.ids.keys()
    assert workspace_controls <= parsed.ids.keys()
    assert all(f'href="#{target}"' in html for target in targets)
    assert 'href="#example" data-words="playExample"' in html
    assert 'href="#workspace" data-words="readAll"' in html
    assert 'href="#workspace" data-words="check"' in html
    assert 'href="#workspace" data-words="share"' in html
    assert 'href="#lights-off" data-words="tryDark"' in html
    assert 'href="#hands-free" data-words="handsFree"' in html
    assert "feature-map-art" not in html


def test_feature_directory_copy_and_voice_dock_group_are_clear():
    html = app.test_client().get("/").text
    assert "Small notebook. Big toolbox." in html
    assert "Hear a graph. Solve a word problem." in html
    assert "Choose a tool to go straight to it." in html
    assert 'class="bar" role="region" aria-label="Voice notebook controls"' in html



def test_legacy_stage_api_is_available_without_a_rendering_loop():
    presentation = (ROOT / "static/presentation.js").read_text(encoding="utf-8")
    assert all(f"function {name}(" in presentation for name in (
        "startStage", "aimCamera", "raise", "restFloor", "follow", "putOut", "stopFollowing"))
    assert "requestAnimationFrame" not in presentation
    assert 'children[index]?.classList.add' in presentation
