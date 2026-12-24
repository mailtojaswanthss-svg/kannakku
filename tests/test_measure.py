"""Checks the measuring script with a fake Sarvam, so it uses no credits."""

from collections import Counter

import pytest

from experiments import measure
from kannakku import sarvam

SOUND = b"RIFF"


@pytest.fixture
def folder(tmp_path):
    def add(person, said, clips):
        (tmp_path / person).mkdir()
        (tmp_path / person / "said.txt").write_text(said, encoding="utf-8")
        for name, heard in clips.items():
            (tmp_path / person / name).write_text(heard, encoding="utf-8")
        return tmp_path
    return add


@pytest.fixture
def fake_sarvam(monkeypatch):
    """Each fake clip holds the text that Saaras would hear."""
    def transcribe(audio, *_):
        if audio == b"broken":
            raise sarvam.SarvamError("The service took too long. Please try again.")
        return audio.decode()

    monkeypatch.setattr(sarvam, "transcribe", transcribe)
    monkeypatch.setattr(sarvam, "speak", lambda *_: SOUND)
    monkeypatch.setattr(sarvam, "read_command", lambda *_: None)


@pytest.mark.parametrize("said, heard, outcome", [
    ("4x + 1 = 9", "4x plus 1 equals 9", measure.HEARD),
    ("(x+5)/2 = 7", "x plus 5 by 2 equals 7", measure.ASKED),
    ("x + 5/2 = 7", "x plus 5 by 2 equals 7", measure.ASKED),
    ("4x + 1 = 9", "4x plus 1 equals 5", measure.WRONG_LINE),
    ("4x + 1 = 9", "x plus 5 by 2 equals 7", measure.REPEAT),
    ("4x + 1 = 9", "banana", measure.REPEAT),
    ("4x + 1 = 9", "broken", measure.FAILED),
])
def test_each_outcome(folder, fake_sarvam, said, heard, outcome):
    [clip] = measure.find_clips(folder("asha", f"01: {said}", {"01.m4a": heard}))
    with measure.App() as app:
        assert measure.try_clip(app, clip)["outcome"] == outcome


@pytest.mark.parametrize("said, clips", [
    ("01: 2x = 6\n02: 3x = 9", {"01.m4a": ""}),          # a row without a clip
    ("01: 2x = 6", {"01.m4a": "", "02.m4a": ""}),        # a clip without a row
    ("01: 2x = 6\n01: 3x = 9", {"01.m4a": ""}),          # the same clip twice
    ("01: two x equals six", {"01.m4a": ""}),
    ("01: 2x = 6 = 6", {"01.m4a": ""}),
])
def test_mistakes_in_said_txt_stop_the_run(folder, said, clips):
    with pytest.raises(SystemExit):
        measure.find_clips(folder("asha", said, clips))


def test_the_ten_lines_we_built_with_are_kept_apart():
    assert not measure.is_new(measure.read_equation("3x - 4 = 11"))
    assert not measure.is_new(measure.read_equation("2(x+3) = 10"))
    assert measure.is_new(measure.read_equation("3x - 4 = 12"))


def test_the_100_steps_through_the_app(fake_sarvam):
    with measure.App() as app:
        assert measure.try_steps(app, measure.RIGHT) == Counter(ok=50)
        assert measure.try_steps(app, measure.WRONG) == Counter(check=50)


def result(outcome, truth="4x=8", seconds=1.0):
    parts = {"total": seconds, "Saaras": seconds / 2, "our code": 0.0, "Bulbul": seconds / 4}
    return {"person": "asha", "outcome": outcome, "truth": measure.read_equation(truth), "heard": "secret words", "seconds": parts}


def test_a_missed_target_is_said_clearly_and_nothing_private_is_written():
    results = [result(measure.HEARD)] * 8 + [result(measure.WRONG_LINE, seconds=4.0)] * 2
    text = measure.report(results, Counter(ok=49, check=1), Counter(check=49, ok=1))
    assert "8 of 10 equations right (80%)" in text
    assert text.count("TARGET MISSED") == 3
    assert "asha" not in text and "secret" not in text and "4x" not in text


def test_without_clips_the_report_makes_no_claim():
    text = measure.report([], Counter(ok=50), Counter(check=50))
    assert text.count("Not measured yet") == 3 and "Target met: 0" in text


def test_the_likely_range_is_wide_with_few_clips():
    low, high = measure.likely_range(19, 20)
    assert (round(low, 2), round(high, 2)) == (0.76, 0.99)
