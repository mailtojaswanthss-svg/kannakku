"""The agent that writes questions for a teacher. Every answer of Sarvam is made up."""
import json

import pytest
import requests

import app
import production
from kannakku import drafts
from kannakku.sarvam import SarvamError

client = app.app.test_client()
GOOD = ["2x + 3 = x + 7", "(x + 5)/3 = 4", "3(x - 2) = 2x + 4"]


class Answer:
    def __init__(self, status=200, body=None, events=()):
        self.status_code, self.body, self.events = status, body, events

    def json(self):
        return self.body

    def iter_lines(self):
        yield from (b"data: " + json.dumps(event).encode() for event in self.events)
        yield b"data: [DONE]"

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def no_backup(*_, **__):
    raise SarvamError("The service is unavailable. Please try again later.")


def sarvam_says(monkeypatch, *events, status=200):
    sent = []

    def request(method, url, **options):
        sent.append((url, options["json"]))
        return Answer(status, {"id": "s1"}, events)

    monkeypatch.setenv("SARVAM_API_KEY", "test")
    monkeypatch.setattr(drafts.requests, "request", request)
    return sent


def test_we_keep_only_questions_that_our_checker_can_solve():
    bad = ["The answer is x = 5", "Subtract 5 to get 2x = 10", "x = 5", "5 = x", "2x = 5", "x*x = 4", "x = x + 1",
           "2x + 1 = 2x + 1", "2y = 4", "1/2x = 3", "2x + 5", "", 7, None, "2x = 10\nx = 5"]
    assert drafts.usable([*bad, *GOOD, GOOD[0]]) == GOOD
    assert len(drafts.usable([f"x + {n} = 20" for n in range(1, 13)])) == 8


def test_a_draft_from_start_to_end(monkeypatch):
    sent = sarvam_says(monkeypatch, {"type": "text-delta", "delta": "Hello"},
                       {"type": "data-output", "data": {"output": {"questions": [*GOOD, "x = 4"]}}}, {"type": "finish"})
    answer = client.post("/api/draft", json={"text": "3 easy ones"})
    assert answer.json == {"questions": GOOD, "say": [], "error": None}
    assert [url.rsplit("/", 1)[1] for url, _ in sent] == ["conversations", "responses"]
    assert sent[1][1]["message"]["parts"] == [{"type": "text", "text": "3 easy ones"}]


@pytest.mark.parametrize("events", [[], [{"type": "data-output", "data": {"output": None}}], [{"type": "data-output-error"}],
                                    [{"no": "type"}], [{"type": "data-output", "data": {"output": {"questions": "2x = 4"}}}]])
def test_a_broken_answer_is_one_clear_message(monkeypatch, events):
    sarvam_says(monkeypatch, *events)
    monkeypatch.setattr(drafts, "_classify", no_backup)
    answer = client.post("/api/draft", json={"text": "5 questions"})
    assert answer.status_code == 502 and answer.json["error"] and "questions" not in answer.json


@pytest.mark.parametrize("there", [True, False])
def test_a_key_from_another_account_uses_its_own_agent(monkeypatch, there):
    sent = []

    def request(method, url, **options):
        path, body = url.removeprefix(drafts.BASE), options["json"]
        sent.append((method, path))
        if path == "/v1/conversations" and body["agentId"] == drafts.AGENT:
            return Answer(404)
        if method == "GET":
            return Answer(200, {"data": [{"id": "draft", "name": drafts.NAME, "liveVersion": None}, {"id": "other", "name": "travel", "liveVersion": 1},
                                         *([{"id": "mine", "name": drafts.NAME, "liveVersion": 1}] if there else [])]})
        assert path != "/v1/responses" or body["agentId"] == "mine"
        return Answer(200, {"id": "mine"}, [{"type": "data-output", "data": {"output": {"questions": GOOD}}}])

    monkeypatch.setenv("SARVAM_API_KEY", "test")
    monkeypatch.setattr(drafts.requests, "request", request)
    monkeypatch.setattr(drafts, "_classify", lambda *_, **__: pytest.fail("the agent works"))
    assert drafts.draft("3 easy ones") == GOOD
    made = [("POST", "/v2/agents"), ("POST", "/v2/agents/mine/versions"), ("POST", "/v2/agents/mine/deploy")]
    assert [call for call in sent if call in made] == ([] if there else made)


def test_the_same_model_helps_when_the_agent_cannot(monkeypatch):
    sarvam_says(monkeypatch, status=401)
    monkeypatch.setattr(drafts, "_classify", lambda *_, **__: {"questions": [*GOOD, "x = 5"]})
    assert client.post("/api/draft", json={"text": "3 easy ones"}).json["questions"] == GOOD


def test_problems_with_the_service(monkeypatch):
    sarvam_says(monkeypatch, status=409)
    with pytest.raises(SarvamError, match="unavailable"):
        drafts.ask("5 questions")

    def slow(*_, **__):
        raise requests.Timeout
    monkeypatch.setattr(drafts.requests, "request", slow)
    with pytest.raises(SarvamError, match="too long"):
        drafts.ask("5 questions")


@pytest.mark.parametrize("body", [{}, [], {"text": 1}, {"text": " "}, {"text": "x" * 201}])
def test_a_bad_request_costs_nothing(monkeypatch, body):
    monkeypatch.setattr(app.drafts, "ask", lambda *_: pytest.fail("a run costs money"))
    assert client.post("/api/draft", json=body).status_code == 400


def test_the_limit_counts_it(monkeypatch):
    monkeypatch.setattr(app.drafts, "ask", lambda *_: pytest.fail("a run costs money"))
    monkeypatch.setattr(app, "_spend", lambda rupees: "hour" if rupees == app.RUPEES_PER_DRAFT else None)
    assert client.post("/api/draft", json={"text": "5 questions"}).status_code == 429


def test_other_sites_cannot_use_it():
    assert "/api/draft" in production.TURNS
    assert "The questions are in the box. Read them, change what you like, then make the link." in production.page_words()
