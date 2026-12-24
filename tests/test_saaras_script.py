"""Checks the voice test script with fake replies, so it uses no credits."""

from datetime import timedelta

from experiments import saaras_test as script


def fake_saaras(monkeypatch):
    sent = []

    def transcribe(clip, mode, key):
        sent.append((clip.name, mode))
        return "ரெண்டு x", "ta-IN", 0.5

    monkeypatch.setattr(script, "transcribe", transcribe)
    return sent


def test_marks_survive_a_second_run_and_new_recordings_are_sent_again(tmp_path, monkeypatch):
    sent = fake_saaras(monkeypatch)
    clip = tmp_path / "recordings" / "asha" / "01.m4a"
    clip.parent.mkdir(parents=True)
    clip.write_bytes(b"first try")
    results = tmp_path / "results.csv"

    def run():
        clips = script.find_clips(tmp_path / "recordings")
        return script.send_new_clips(clips, script.load(results), results, "fake key")

    rows = run()
    assert len(sent) == 2  # one clip, two modes
    monkeypatch.setattr("builtins.input", lambda _: "y")
    script.ask_for_marks(rows, results)

    run()
    assert len(sent) == 2  # nothing sent twice
    assert [r["usable"] for r in script.load(results)] == ["y", "y"]
    assert script.load(results)[0]["heard"] == "ரெண்டு x"

    clip.write_bytes(b"second try")
    run()
    assert len(sent) == 4  # the new recording was sent
    assert [r["usable"] for r in script.load(results)] == ["", ""]


def test_a_failed_clip_is_not_saved_so_it_is_tried_again(tmp_path, monkeypatch):
    def broken(clip, mode, key):
        raise RuntimeError("status 500")

    monkeypatch.setattr(script, "transcribe", broken)
    clip = tmp_path / "asha" / "2.wav"
    clip.parent.mkdir()
    clip.write_bytes(b"sound")

    rows = script.send_new_clips(script.find_clips(tmp_path), [], tmp_path / "results.csv", "fake key")

    assert rows == []


def test_clip_is_sent_with_a_file_type(tmp_path, monkeypatch):
    """Saaras answers 400 if the file type is missing."""
    clip = tmp_path / "01.m4a"
    clip.write_bytes(b"sound")
    sent = {}

    class Reply:
        status_code, ok, elapsed = 200, True, timedelta(seconds=1)

        def json(self):
            return {"transcript": "2x + 5 = 15", "language_code": None}

    def post(url, **kwargs):
        sent.update(kwargs)
        return Reply()

    monkeypatch.setattr(script.requests, "post", post)

    assert script.transcribe(clip, "verbatim", "fake key") == ("2x + 5 = 15", "", 1.0)
    assert sent["files"]["file"] == ("01.m4a", b"sound", "application/octet-stream")


def test_badly_named_clips_are_skipped(tmp_path):
    folder = tmp_path / "asha"
    folder.mkdir()
    for name in ("01.m4a", "1.wav", "10.ogg", "11.wav", "WhatsApp Audio.ogg"):
        (folder / name).write_bytes(b"sound")

    assert sorted(script.find_clips(tmp_path)) == [("asha", 1), ("asha", 10)]
