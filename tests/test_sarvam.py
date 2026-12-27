"""Offline contract tests. No credentials, recordings or HTTP access required."""
import base64
import io
import json
import wave
from unittest.mock import Mock

import pytest
import requests

from kannakku import sarvam as api
from kannakku.parser import parse
from kannakku.replies import LANGUAGES


def reply(body, status=200):
    response = Mock(status_code=status)
    response.json.return_value = body
    return response


@pytest.fixture(autouse=True)
def post(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "test-only")
    mock = Mock()
    monkeypatch.setattr(requests, "post", mock)
    monkeypatch.setattr(api.time, "sleep", Mock())
    return mock


def request(post, path, bearer=False):
    args, kwargs = post.call_args
    assert args == ("https://api.sarvam.ai" + path,)
    assert kwargs["timeout"] == 20 and kwargs["allow_redirects"] is False
    header = {"Authorization": "Bearer test-only"} if bearer else {"api-subscription-key": "test-only"}
    assert kwargs["headers"] == header
    return kwargs


def test_saaras(post):
    body = {"transcript": "two x", "language_code": "en-IN", "language_probability": 0.9}
    post.return_value = reply(dict(body, request_id="ignored"))
    assert api.transcribe_clip(b"clip", "en-IN", "verbatim") == body
    sent = request(post, "/speech-to-text")
    assert sent["files"]["file"] == ("clip", b"clip", "application/octet-stream")
    data = sent["data"]
    terms = json.loads(data.pop("keyterms"))
    assert "whole by" in terms and "கூட" in terms and len(terms) <= 50
    assert data == {"model": "saaras:v4", "language_code": "en-IN", "mode": "verbatim"}


def test_bulbul(post):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", ""))
        wav.writeframes(bytes(32))
    audio = buffer.getvalue()
    post.return_value = reply({"audios": [base64.b64encode(audio).decode()]})
    assert api.speak("வணக்கம்", "ta-IN") == audio
    data = request(post, "/text-to-speech")["json"]
    assert data == {"text": "வணக்கம்", "language_code": "ta-IN", "pace": 1.0,
                    "model": "bulbul:v4-flash", "output_audio_codec": "wav",
                    "speaker": "meenakshi_ta_narration"}


def test_more_languages_have_their_own_voice_and_no_tamil_hints(post):
    assert set(api.LANGUAGES) == set(LANGUAGES)
    assert all(f"_{language[:2].replace('od', 'or')}_" in api.VOICES[language] for language in LANGUAGES if language != "en-IN")
    post.return_value = reply({"transcript": "2x", "language_code": "hi-IN", "language_probability": 0.9})
    api.transcribe_clip(b"clip", "hi-IN", "codemix")
    terms = json.loads(request(post, "/speech-to-text")["data"]["keyterms"])
    assert "whole by" in terms and "கூட" not in terms


HEARD = "x plus one by two equals three"
OPTIONS = parse(HEARD)


def prism(label, scores):
    return reply({"answers": {"meaning": {"choice": label, "confidence": 0.99,
                                          "probabilities": scores}}})


def test_prism_uses_probability_not_confidence(post):
    post.return_value = prism("b", {"a": 0.49, "b": 0.51})
    assert api.choose_meaning(HEARD, OPTIONS) == (OPTIONS[1], 0.51)
    data = request(post, "/v2/systemone")["json"]
    assert data["model"] == "sarvam-prism" and data["state"] == HEARD
    question = data["questions"]["meaning"]
    assert question["type"] == "choice"
    assert list(question["criteria"].values()) == [m["left"] + " = " + m["right"] for m in OPTIONS]


@pytest.mark.parametrize("label,scores", [
    ("c", {"a": 1, "b": 0}), ("a", {"a": True, "b": 0}), ("a", {"a": 0.7}),
    ("a", {"a": 0.2, "b": 0.8}), ("a", {"a": 1, "b": 1}),
])
def test_invalid_prism(post, label, scores):
    post.return_value = prism(label, scores)
    with pytest.raises(api.SarvamError):
        api.choose_meaning(HEARD, OPTIONS)


def chat(content, reason="stop"):
    return reply({"choices": [{"message": {"content": content}, "finish_reason": reason}]})


def test_command(post):
    command = {"action": "edit", "line": 2}
    post.return_value = chat(json.dumps(command))
    assert api.interpret_command("line two edit pannu") == command
    data = request(post, "/v2/chat/completions", bearer=True)["json"]
    assert data["model"] == "sarvam-105b-conversations"
    assert data["messages"][1]["content"] == "line two edit pannu"
    schema = data["response_format"]["json_schema"]
    assert schema["strict"] and not schema["schema"]["additionalProperties"]


@pytest.mark.parametrize("content", [
    "solve this", "null", '{"action":"solve","line":null}', '{"action":"read","line":true}',
    '{"action":"edit","line":null}', '{"action":"edit","line":0}', '{"action":"undo","line":3}',
    '{"action":"read","line":null,"say":"unsafe"}', '{"action":"repeat"}',
])
def test_reject_untrusted_commands(post, content):
    post.return_value = chat(content)
    with pytest.raises(api.SarvamError):
        api.interpret_command("request")


@pytest.mark.parametrize("status", [429, 500, 503])
def test_retry_limit(post, status):
    post.return_value = reply({}, status)
    with pytest.raises(api.SarvamError):
        api.transcribe_clip(b"clip")
    assert post.call_count == 3
    assert [call.args for call in api.time.sleep.call_args_list] == [(1,), (3,)]


def test_retry_reuses_audio(post):
    post.side_effect = [reply({}, 503), reply({"transcript": "read"})]
    assert api.transcribe_clip(b"clip")["transcript"] == "read"
    assert post.call_args_list[0] == post.call_args_list[1]


@pytest.mark.parametrize("status", [302, 400, 401, 402, 403, 413, 422, 502, 504])
def test_no_retry_or_provider_details(post, status):
    post.return_value = reply({"error": "private"}, status)
    with pytest.raises(api.SarvamError) as exc:
        api.transcribe_clip(b"clip")
    assert "private" not in str(exc.value)
    post.assert_called_once()


@pytest.mark.parametrize("error", [requests.Timeout, requests.ConnectionError])
def test_network_failure(post, error, caplog):
    post.side_effect = error("private test-only")
    with pytest.raises(api.SarvamError) as exc:
        api.transcribe_clip(b"private")
    for secret in ("private", "test-only"):
        assert secret not in str(exc.value) + caplog.text
    post.assert_called_once()


@pytest.mark.parametrize("failure", [requests.Timeout(), requests.ConnectionError(), reply({}, 503), reply({}, 429)])
def test_a_backup_model_answers_when_105b_fails(post, failure):
    command = {"action": "read", "line": 2}
    post.side_effect = [failure, chat(json.dumps(command))]
    assert api.interpret_command("line two") == command
    first, second = (call.kwargs["json"] for call in post.call_args_list)
    assert (first.pop("model"), second.pop("model")) == ("sarvam-105b-conversations", "gemma4") and first == second
    api.time.sleep.assert_not_called()  # the student does not wait for 105B to come back


def test_the_backup_gets_the_same_checks(post):
    post.side_effect = [reply({}, 503), chat('{"action":"solve","line":null}')]
    with pytest.raises(api.SarvamError):
        api.interpret_command("request")


def test_no_backup_for_an_answer_we_refuse(post):
    post.return_value = chat("solve this")
    with pytest.raises(api.SarvamError):
        api.interpret_command("request")
    post.assert_called_once()


@pytest.mark.parametrize("body", [None, [], {}, {"transcript": " "}, {"transcript": 7},
                                  {"transcript": "one", "language_probability": 2}])
def test_bad_transcript(post, body):
    post.return_value = reply(body)
    with pytest.raises(api.SarvamError):
        api.transcribe_clip(b"clip")


@pytest.mark.parametrize("items", [[], ["!"], ["YWJj"], ["one", "two"], None])
def test_bad_audio(post, items):
    post.return_value = reply({"audios": items})
    with pytest.raises(api.SarvamError):
        api.speak("hello", "en-IN")


def test_no_key_or_invalid_input_never_sent(post, monkeypatch):
    for call in (lambda: api.speak("x" * 2501, "en-IN"), lambda: api.transcribe_clip(b""),
                 lambda: api.transcribe_clip(b"clip", "invalid"), lambda: api.interpret_command(" ")):
        with pytest.raises(api.SarvamError):
            call()
    monkeypatch.setenv("SARVAM_API_KEY", "")
    with pytest.raises(api.SarvamError, match="key"):
        api.speak("hello", "en-IN")
    post.assert_not_called()


def test_invalid_json(post):
    post.return_value = reply(None)
    post.return_value.json.side_effect = ValueError("private")
    with pytest.raises(api.SarvamError):
        api.transcribe_clip(b"clip")


def test_truncated_command_is_never_acted_on(post):
    post.return_value = chat('{"action":"undo","line":null}', "length")
    with pytest.raises(api.SarvamError):
        api.interpret_command("request")


def test_reject_corrupt_wav_with_valid_magic_bytes(post):
    corrupt = b"RIFF" + bytes(4) + b"WAVE" + bytes(40)
    post.return_value = reply({"audios": [base64.b64encode(corrupt).decode()]})
    with pytest.raises(api.SarvamError):
        api.speak("hello", "en-IN")


def wants(want, probability=0.9):
    rest = (1 - probability) / (len(api.WANTS) - 1)
    return prism(want, {name: probability if name == want else rest for name in api.WANTS})


@pytest.mark.parametrize("want,line,expected", [
    ("read", 2, "read_line"), ("read", None, "read_all"), ("edit", 3, None), ("check", 1, "check"), ("edit", 2, "edit"),
])
def test_prism_picks_the_action_and_105b_the_line(post, want, line, expected):
    post.side_effect = [wants(want), chat(json.dumps({"action": "check", "line": line}))]
    assert api.read_command("command", 2) == ({"action": expected, "line": line} if expected else None)


@pytest.mark.parametrize("want,probability,expected", [
    ("none", 0.9, None), ("edit", 0.59, None), ("repeat", 0.6, {"action": "repeat", "line": None}),
])
def test_no_line_is_looked_up_when_prism_is_unsure_or_none_is_needed(post, want, probability, expected):
    post.return_value = wants(want, probability)
    assert api.read_command("command", 2) == expected
    assert request(post, "/v2/systemone")["json"]["model"] == "sarvam-prism"


def test_flask_turn_uses_real_client_with_mocked_http(post):
    from app import app

    post.return_value = reply({"transcript": "2x + 5 = 15"})
    form = {"audio": (io.BytesIO(b"clip"), "private.webm"), "language": "ta-IN",
            "notebook": json.dumps({"lines": [], "pending": None, "history": []})}
    response = app.test_client().post("/api/turn", data=form)
    assert response.get_json()["action"] == "add"
    post.assert_called_once()
    assert post.call_args.kwargs["files"]["file"][0] == "clip"


def test_ignore_command_if_provider_refused(post):
    post.side_effect = [wants("edit"), reply({"choices": [{"finish_reason": "stop", "message": {
        "refusal": "declined", "content": '{"action":"edit","line":1}'}}]})]
    with pytest.raises(api.SarvamError):
        api.read_command("request", 1)


def test_nested_response_failure(post):
    post.return_value = reply(None)
    post.return_value.json.side_effect = RecursionError()
    with pytest.raises(api.SarvamError):
        api.transcribe_clip(b"clip")


# ---- a photo of a page

JPEG = b"\xff\xd8\xff photo"
PAGE = {"documents": [{"pages": [{"blocks": [{"text": "second", "reading_order": 2}, {"text": "first", "reading_order": 1}]}]}]}


def test_read_page(post, monkeypatch):
    post.return_value = reply({"job_id": "job_1", "status": "pending"}, 201)
    get = Mock(side_effect=[reply({"status": "pending"}), reply({"status": "completed"}), reply(PAGE)])
    monkeypatch.setattr(requests, "get", get)
    assert api.read_page(JPEG, "ta-IN") == "first\nsecond"
    sent = request(post, "/doc-ai/v1/job/parse")
    assert sent["data"] == {"language": "ta-IN", "output_format": "md"}
    assert sent["files"]["file"] == ("page.jpeg", JPEG, "image/jpeg")
    assert [call.args[0].rsplit("/", 2)[1:] for call in get.call_args_list] == [
        ["job_1", "status"], ["job_1", "status"], ["job_1", "results"]]


@pytest.mark.parametrize("job,status", [
    ({"job_id": "../secret"}, "completed"), ({}, "completed"), ({"job_id": "a"}, "failed"), ({"job_id": "a"}, None)])
def test_read_page_fails(post, monkeypatch, job, status):
    post.return_value = reply(job, 201)
    monkeypatch.setattr(requests, "get", Mock(side_effect=[reply({"status": status}), reply({"documents": None})]))
    with pytest.raises(api.SarvamError):
        api.read_page(JPEG, "ta-IN")


def test_only_photos_are_sent(post):
    with pytest.raises(api.SarvamError):
        api.read_page(b"%PDF", "ta-IN")
    assert not post.called


@pytest.mark.parametrize("language,text,sent", [
    ("kn-IN", "150 ಅನ್ನು ನೋಡಿ.", "ನೂರ ಐವತ್ತು ಅನ್ನು ನೋಡಿ."), ("kn-IN", "990 x", "ಒಂಬೈನೂರ ತೊಂಬತ್ತು x"),
    ("kn-IN", "105, 151, 200, 1150, 12.150 150.5", "105, 151, 200, 1150, 12.150 150.5"), ("en-IN", "150", "150"),
])
def test_kannada_numbers_that_bulbul_reads_wrong_are_sent_as_words(language, text, sent):
    """Heard on 27 December: Bulbul said 150 as 100 in Kannada. A blind student could not know."""
    assert api._numbers_it_can_say(text, language) == sent
