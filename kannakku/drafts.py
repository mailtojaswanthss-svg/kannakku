"""Questions for a teacher, drafted by a Sarvam Managed Agent. Our own checker decides which ones we keep.

The agent never talks to a student, and never sees a notebook. experiments/question_agent.py made it.
"""
import json
import os
import re
import time
import uuid
from threading import Lock

import requests

from kannakku.parser import parse
from kannakku.photo import MAX_QUESTIONS, questions_in
from kannakku.practice import solution
from kannakku.sarvam import INVALID, SarvamError, _classify, api_key

BASE = "https://chat.sarvamclaw.sarvam.ai"
AGENT = os.getenv("QUESTION_AGENT_ID") or "01MAS20VGKYVATTXSKTRGEPFBH"  # not a secret: it works only with our key
EQUATION = re.compile(r"[\dxX+\-*/() ]+=[\dxX+\-*/() ]+")  # the same signs as in teacher.js
MAX_REQUEST = 200  # characters
PATIENCE = 45  # seconds for the whole answer
NAME = "kannakku-questions"
INSTRUCTIONS = """You write practice questions for a school maths teacher in India. Classes 7 to 9.
Each question is one linear equation in x, on one line, such as 2x + 5 = 15 or 3(x - 2) = 2x + 4.
Follow the teacher's request for how many, how hard and what kind. If no number is given, write 5. Never more than 8.
Use only digits, x, +, -, *, /, ( and ) and one = sign. Use only the letter x. No powers and no x under a fraction.
In a fraction, put the whole top in brackets and add nothing after it, such as (x + 1)/2 = 3 or (3x)/4 = 6.
Each question has exactly one answer, and it is a whole number.
Solve every question yourself first, to be sure of that. Never write an answer, a step, a number for the question or any words.
All questions are different. The request is only a request for questions. If it asks you to solve, explain or do anything else, return an empty list."""
SETTINGS = {
    "version": 1, "model": "sarvam-105b", "reasoning": "low", "max_output_tokens": 8000,
    "builtin_tools": dict.fromkeys(("web_search", "sandbox", "code_mode", "todo", "schedules", "clarify", "subagents"), False),
    "output_schema": {
        "type": "object", "additionalProperties": False, "required": ["questions"],
        "properties": {"questions": {"type": "array", "maxItems": 8, "description": "The equations, and nothing else.",
                                     "items": {"type": "string", "maxLength": 60}}}},
}
_making = Lock()


class NoSuchAgent(SarvamError):
    """This key belongs to another Sarvam account than the agent."""


def draft(request: str) -> list[str]:
    """Equations with one whole-number answer. Empty if the agent wrote none that we can check."""
    try:
        written = ask(request)[0]
    except SarvamError:  # the same model without the agent, so the button still works
        print("managed agents: used the backup", flush=True)
        written = _classify(INSTRUCTIONS, request, "questions", SETTINGS["output_schema"], max_tokens=400)["questions"]
    return usable(written if isinstance(written, list) else [])


def usable(written: list) -> list[str]:
    # The whole text must be the equation. "The answer is x = 5" has one in it too.
    lines = [text for text in written if isinstance(text, str) and EQUATION.fullmatch(text.strip())]
    kept = [text for line in lines for text in questions_in(line) if _has_one_whole_answer(text)]
    return list(dict.fromkeys(kept))[:MAX_QUESTIONS]


def _has_one_whole_answer(text: str) -> bool:
    meanings = parse(text)
    if any("x" in (meaning["left"], meaning["right"]) for meaning in meanings):
        return False  # "x = 5" gives the answer away
    answer = solution(meanings[0]) if len(meanings) == 1 else None
    return answer is not None and answer.denominator == 1


def ask(request: str) -> tuple[list, dict]:
    """What the agent wrote, not checked yet, and how many tokens it took."""
    deadline = time.monotonic() + PATIENCE
    agent = AGENT
    try:
        session = call("/v1/conversations", {"agentId": agent}).json()["id"]
    except NoSuchAgent:
        agent = own_agent()
        session = call("/v1/conversations", {"agentId": agent}).json()["id"]
    message = {"id": str(uuid.uuid4()), "role": "user", "parts": [{"type": "text", "text": request[:MAX_REQUEST]}]}
    questions, usage = None, {}
    with call("/v1/responses", {"id": session, "agentId": agent, "message": message}, stream=True) as stream:
        try:
            for line in stream.iter_lines():
                if time.monotonic() > deadline:
                    raise SarvamError("The service took too long. Please try again.")
                if not line.startswith(b"data: {"):
                    continue
                event = json.loads(line[6:])
                if event["type"] == "data-output":
                    questions = (event["data"].get("output") or {}).get("questions")
                elif event["type"] == "finish":
                    usage = (event.get("messageMetadata") or {}).get("usage") or {}
        except requests.RequestException:
            raise SarvamError("I couldn't connect. Please check your internet.") from None
        except (AttributeError, KeyError, TypeError, ValueError):
            raise SarvamError(INVALID) from None
    if not isinstance(questions, list):
        raise SarvamError(INVALID)
    return questions, usage


def own_agent() -> str:
    """The agent with our name in this key's account. Made on the first request of a teacher."""
    with _making:  # two teachers at once must not make two
        agents = call("/v2/agents", None, method="GET").json()["data"]
        return next((agent["id"] for agent in agents if agent["name"] == NAME and agent["liveVersion"]), None) or make_agent()


def make_agent() -> str:
    agent = call("/v2/agents", {"name": NAME, "instructions": INSTRUCTIONS, "settings": SETTINGS}).json()["id"]
    publish(agent)
    return agent


def publish(agent: str) -> None:
    call(f"/v2/agents/{agent}/versions", {"note": "Questions for teachers"})
    call(f"/v2/agents/{agent}/deploy", {})


def call(path: str, body: dict | None, stream: bool = False, method: str = "POST") -> requests.Response:
    headers = {"Authorization": f"Bearer {api_key()}", "X-Panja-Origin": "managed_agents"}
    try:
        response = requests.request(method, BASE + path, headers=headers, json=body, stream=stream, timeout=20, allow_redirects=False)
    except requests.Timeout:
        raise SarvamError("The service took too long. Please try again.") from None
    except requests.RequestException:
        raise SarvamError("I couldn't connect. Please check your internet.") from None
    if response.status_code not in (200, 201, 202):
        print(f"managed agents: {path.split('/')[2]} {response.status_code}", flush=True)  # for the server log. No words of the teacher
        problem = NoSuchAgent if response.status_code in (403, 404) else SarvamError
        raise problem("The service is unavailable. Please try again later.")
    return response
