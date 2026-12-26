"""Sarvam's Dubbing API: speech in English becomes speech in another language.

A teacher's voice note uses it, and so does experiments/dub_demo.py. The voice is ready-made. We don't clone anybody.
"""
import io
import subprocess
import wave
from array import array

import requests

from kannakku import sarvam
from kannakku.sarvam import INVALID, SarvamError

JOBS = "/dubbing/jobs"
VOICE = "ishita"
CODES = {"od-IN": "or-IN"}  # Dubbing has another name for Odia
RATE = 16000  # samples a second, as voicenote.js sends them
SHORTEST, LONGEST = 1, 60  # seconds
QUIET = 600  # of 32,768. A recording that never gets louder has nobody talking in it


def as_wav(samples: bytes) -> bytes:
    """16-bit sound from the browser, as a .wav file. Raises ValueError if it is too short, too long or silent."""
    seconds = len(samples) / 2 / RATE
    if len(samples) % 2 or not SHORTEST <= seconds <= LONGEST or max(map(abs, array("h", samples))) < QUIET:
        raise ValueError("no usable recording")
    file = io.BytesIO()
    with wave.open(file, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(RATE)
        sound.writeframes(samples)
    return file.getvalue()


def prepare(name: str, media: bytes, kind: str, language: str) -> str:
    """Make a job and send it the recording. Nothing is paid until start()."""
    data = sarvam._post(JOBS, json={
        "src_lang": "en-IN", "target_langs": [CODES.get(language, language)], "export_options": ["audio", "srt"], "voice_cloning": False,
        "voice_id": VOICE, "num_speakers": 1, "register": "modern-colloquial", "job_name": name}).get("data")
    try:
        job, address = data["job_id"], data["upload_url"]
        # the address is already signed, so our key must not go there
        requests.put(address, data=media, timeout=300, headers={"Content-Type": kind, "x-ms-blob-type": "BlockBlob"}).raise_for_status()
    except (KeyError, TypeError):
        raise SarvamError(INVALID) from None
    except requests.RequestException:
        raise SarvamError("I couldn't send the recording. Please try again.") from None
    return job


def start(job: str) -> None:
    """From here on it costs 40 rupees for each minute of the recording."""
    sarvam._post(f"{JOBS}/{job}/start")


def look(job: str) -> dict:
    """{"state": "working", "progress": 40}, {"state": "failed"}, or "done" with the addresses of "audio" and "srt"."""
    try:
        live = sarvam._call(requests.get, f"{JOBS}/{job}/live-status")["data"]
        if live["status"] in ("failed", "deleted"):
            return {"state": "failed"}
        if live["status"] in ("completed", "partial_failure"):
            exports = sarvam._call(requests.get, f"{JOBS}/{job}/export-status", params={"limit": 20})["data"]["exports"]
            files = {export["export_type"]: export["download_url"] for export in exports if export["status"] == "completed"}
            if {"audio", "srt"} <= files.keys():
                return {"state": "done", **files}
            if live["status"] == "partial_failure" or any(export["status"] == "failed" for export in exports):
                return {"state": "failed"}
        progress = live.get("progress")
    except (KeyError, TypeError, AttributeError):
        raise SarvamError(INVALID) from None
    return {"state": "working", "progress": round(progress) if isinstance(progress, (int, float)) else 0}


def download(address: str) -> bytes:
    try:
        answer = requests.get(address, timeout=60)
        answer.raise_for_status()
    except requests.RequestException:
        raise SarvamError("I couldn't get the voice note. Please try again.") from None
    return answer.content


def as_mp3(sound: bytes) -> bytes:
    """Small enough to send in a chat."""
    try:
        return subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "1", "-b:a", "64k", "-f", "mp3", "pipe:1"],
                              input=sound, capture_output=True, check=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        raise SarvamError("I couldn't prepare the voice note. Please try again.") from None


def words_in(srt: bytes) -> list[str]:
    """What is said, without the numbers and times of the subtitles."""
    lines = (line.strip() for line in srt.decode("utf-8-sig", "replace").splitlines())
    return [line for line in lines if line and not line.isdecimal() and "-->" not in line]
