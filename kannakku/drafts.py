"""Questions for a teacher, drafted by a Sarvam Managed Agent. Our own checker decides which ones we keep.

The agent never talks to a student, and never sees a notebook. experiments/question_agent.py made it.
"""
import json
import os
import re
import time
import uuid

import requests

from kannakku.parser import parse
from kannakku.photo import MAX_QUESTIONS, questions_in
from kannakku.practice import solution
from kannakku.sarvam import INVALID, SarvamError, api_key

BASE = "https://chat.sarvamclaw.sarvam.ai"
AGENT = os.getenv("QUESTION_AGENT_ID") or "01MAS20VGKYVATTXSKTRGEPFBH"  # not a secret: it works only with our key
EQUATION = re.compile(r"[\dxX+\-*/() ]+=[\dxX+\-*/() ]+")  # the same signs as in teacher.js
MAX_REQUEST = 200  # characters
PATIENCE = 45  # seconds for the whole answer


def draft(request: str) -> list[str]:
    """Equations with one whole-number answer. Empty if the agent wrote none that we can check."""
    return usable(ask(request)[0])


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
    session = call("/v1/conversations", {"agentId": AGENT}).json()["id"]
    message = {"id": str(uuid.uuid4()), "role": "user", "parts": [{"type": "text", "text": request[:MAX_REQUEST]}]}
    questions, usage = None, {}
    with call("/v1/responses", {"id": session, "agentId": AGENT, "message": message}, stream=True) as stream:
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


def call(path: str, body: dict, stream: bool = False, method: str = "POST") -> requests.Response:
    headers = {"Authorization": f"Bearer {api_key()}", "X-Panja-Origin": "managed_agents"}
    try:
        response = requests.request(method, BASE + path, headers=headers, json=body, stream=stream, timeout=20, allow_redirects=False)
    except requests.Timeout:
        raise SarvamError("The service took too long. Please try again.") from None
    except requests.RequestException:
        raise SarvamError("I couldn't connect. Please check your internet.") from None
    if response.status_code not in (200, 201, 202):
        print(f"managed agents: {path.split('/')[2]} {response.status_code}", flush=True)  # for the server log. No words of the teacher
        raise SarvamError("The service is unavailable. Please try again later.")
    return response
