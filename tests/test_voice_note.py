"""A teacher's voice note, dubbed. Sarvam is made up here, so nothing is paid."""
import io
import json
import struct
import wave
from unittest.mock import Mock

import pytest

import app as web
from kannakku import dubbing, sarvam
from kannakku.limits import Budget

TALK = struct.pack("<2h", 9000, -9000) * dubbing.RATE  # 2 seconds
SRT = "\ufeff1\n00:00:00,000 --> 00:00:02,000\nவணக்கம்\n\n2\n00:00:02,000 --> 00:00:03,000\n2x + 5 = 15\n".encode()


@pytest.fixture
def studio(monkeypatch):
    """Sarvam's side: every call to it, and the answers we choose."""
    seen, answers = [], {"live": {"status": "running", "progress": 41.6}, "exports": []}

    def call(method, path, bearer=False, **more):
        seen.append(path)
        if path == dubbing.JOBS:
            answers["job"] = more["json"]
            return {"data": {"job_id": "dub_1", "upload_url": "https://store.example/x"}}
        if path.endswith("live-status"):
            return {"data": answers["live"]}
        return {"data": {"exports": answers["exports"]}}

    monkeypatch.setenv("SARVAM_API_KEY", "test")
    monkeypatch.setattr(sarvam, "_call", call)
    monkeypatch.setattr(dubbing.requests, "put", Mock())
    monkeypatch.setattr(dubbing.requests, "get", lambda address, timeout: Mock(content=SRT if address.endswith("srt") else b"wav"))
    monkeypatch.setattr(dubbing, "as_mp3", lambda sound: b"mp3")
    monkeypatch.setattr(web, "notes", Budget(1, 2))
    return seen, answers


def send(sound=TALK, language="ta-IN", visitor="1.1.1.1"):
    return web.app.test_client().post("/api/voice-note", data={"language": language, "sound": (io.BytesIO(sound), "note")},
                                      environ_base={"REMOTE_ADDR": visitor})


def look(note):
    return web.app.test_client().post("/api/voice-note/look", json={"note": note})


def test_from_the_recording_to_the_sound(studio):
    seen, answers = studio
    note = send(language="od-IN").get_json()["note"]
    job = answers["job"]
    assert seen == [dubbing.JOBS, f"{dubbing.JOBS}/dub_1/start"]
    assert job["target_langs"] == ["or-IN"] and job["voice_cloning"] is False and "editor_flow" not in job
    sent = dubbing.requests.put.call_args
    assert "api-subscription-key" not in sent.kwargs["headers"]  # our key stays with Sarvam
    with wave.open(io.BytesIO(sent.kwargs["data"])) as file:
        assert (file.getframerate(), file.getnchannels(), file.getnframes()) == (16000, 1, 32000)
    assert look(note).get_json() == {"state": "working", "progress": 42, "error": None}
    answers["live"] = {"status": "completed"}
    assert look(note).get_json()["state"] == "working"  # the files are still being written
    answers["exports"] = [{"export_type": kind, "status": "completed", "download_url": f"https://store.example/{kind}"} for kind in ("audio", "srt")]
    assert look(note).get_json() == {"state": "done", "language": "od-IN", "sound": "bXAz", "words": ["வணக்கம்", "2x + 5 = 15"], "error": None}


@pytest.mark.parametrize("live, exports", [
    ({"status": "failed"}, []), ({"status": "deleted"}, []), ({"status": "partial_failure"}, []),
    ({"status": "completed"}, [{"export_type": "audio", "status": "failed"}])])
def test_a_failed_job(studio, live, exports):
    note = send().get_json()["note"]
    studio[1].update(live=live, exports=exports)
    assert look(note).get_json()["state"] == "failed"


@pytest.mark.parametrize("sound", [b"", b"\0" * 64000, TALK[:8000], TALK[:-1], TALK * 31])
def test_nothing_is_paid_for_a_bad_recording(studio, sound):
    assert send(sound).status_code == 400 and not studio[0]


@pytest.mark.parametrize("language", ["en-IN", "fr-FR", "", None])
def test_only_our_own_languages(studio, language):
    assert send(language=language or "").status_code == 400 and not studio[0]


def test_two_a_day_for_everybody_and_one_an_hour_for_each(studio):
    assert send().status_code == 200
    assert "this hour" in send().get_json()["error"]
    assert send(visitor="2.2.2.2").status_code == 200
    assert "tomorrow" in send(visitor="3.3.3.3").get_json()["error"]
    assert studio[0].count(dubbing.JOBS) == 2


def test_only_an_unpaid_failure_gives_the_note_back(studio, monkeypatch):
    fail = Mock(side_effect=sarvam.SarvamError("No."))
    with monkeypatch.context() as m:
        m.setattr(dubbing, "prepare", fail)
        assert send().status_code == 502
    with monkeypatch.context() as m:
        m.setattr(dubbing, "start", fail)
        assert send().status_code == 502
    assert send().status_code == 429  # start() may have worked, so it counts


@pytest.mark.parametrize("body", [None, [], {}, {"note": 7}, {"note": "dub_1"}, {"note": json.dumps(["dub_1", "ta-IN"])}])
def test_nobody_can_look_at_another_job(studio, body):
    assert web.app.test_client().post("/api/voice-note/look", json=body).status_code == 404 and not studio[0]
