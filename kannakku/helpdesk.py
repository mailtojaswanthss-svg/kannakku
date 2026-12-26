"""The voice help desk for teachers and parents: one agent, made in Sarvam Voice Agents.

The browser talks to Sarvam directly. We only ask for the short-lived address of a call, so our key stays here.
"""
import os
import re
from urllib.parse import urlencode, urlsplit

import requests

from kannakku.sarvam import SarvamError

HOST = "apps.sarvam.ai"  # production.py lets our page connect only to this one
UNAVAILABLE = "The help desk is unavailable. Please try again later."


def agent() -> tuple[str, ...] | None:
    """HELPDESK_AGENT is organisation/workspace/app, and Voice Agents has a key of its own: it refuses SARVAM_API_KEY.
    Without both there is no help desk, and the page doesn't show one."""
    parts = re.fullmatch(r"([\w.-]+)/([\w.-]+)/([\w.-]+)", os.getenv("HELPDESK_AGENT", "").strip())
    return parts.groups() if parts and _key() else None


def _key() -> str:
    return os.getenv("VOICE_AGENTS_API_KEY", "").strip()


def call_address() -> str:
    organisation, workspace, app = agent()
    try:
        answer = requests.get(f"https://{HOST}/api/app-runtime/orgs/{organisation}/workspaces/{workspace}/apps/{app}/url",
                              params={"interaction_type": "call"}, timeout=15,
                              headers={"X-API-Key": _key()})
        address = answer.json()["url"] if answer.status_code == 200 else None
    except (requests.RequestException, ValueError, KeyError, TypeError):
        address = None
    else:
        if answer.status_code != 200:
            print(f"help desk: Sarvam said {answer.status_code}")
    if not isinstance(address, str) or urlsplit(address)[:2] != ("wss", HOST):
        raise SarvamError(UNAVAILABLE)
    return address + ("&" if "?" in address else "?") + urlencode({
        "user_identifier": "kannakku-website", "user_identifier_type": "custom",
        "input_sample_rate": 16000, "output_sample_rate": 16000, "interaction_type": "call"})
