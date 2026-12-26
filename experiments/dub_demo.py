"""Dub the demo video with Sarvam's Dubbing API, sound only, for people who can't watch it.

It costs 40 rupees a minute for each language, so it runs only when you ask. It needs ffmpeg and the key:
    python -m experiments.dub_demo demo.mp4 ta-IN
If it stops half way, give it the job number it printed. Then it does not pay again:
    python -m experiments.dub_demo demo.mp4 ta-IN dub_1234
It saves the sound and the words in recordings/, which stays out of GitHub, and shows the numbers in both. A person must
compare them and listen before anything goes in static/.
"""

import subprocess
import sys
import time
from pathlib import Path

import requests

from kannakku import sarvam
from kannakku.parser import maths_in

JOBS = "/dubbing/jobs"
VOICE = "ishita"  # one ready-made voice. We don't clone anybody
FOLDER = Path(__file__).resolve().parents[1] / "recordings"
WAIT = 15  # seconds between two looks at the job
LONGEST_WAIT = 30 * 60


def create(video: Path, language: str) -> tuple[str, str]:
    """Ask for a job. Nothing is paid until start()."""
    job = sarvam._post(JOBS, json={
        "src_lang": "en-IN", "target_langs": [language], "export_options": ["audio", "srt"], "voice_cloning": False,
        "voice_id": VOICE, "num_speakers": 1, "register": "modern-colloquial", "job_name": video.name})["data"]
    return job["job_id"], job["upload_url"]


def start(video: Path, job: str, upload_url: str) -> None:
    with video.open("rb") as file:  # the address is already signed, so our key must not go there
        requests.put(upload_url, data=file, timeout=300, headers={"Content-Type": "video/mp4", "x-ms-blob-type": "BlockBlob"}).raise_for_status()
    sarvam._post(f"{JOBS}/{job}/start")


def finished_files(job: str) -> dict[str, str]:
    """Wait for the sound and the words. Returns their addresses."""
    for _ in range(LONGEST_WAIT // WAIT):
        live = sarvam._call(requests.get, f"{JOBS}/{job}/live-status")["data"]
        print(live["status"], live.get("progress"), flush=True)
        if live["status"] in ("failed", "deleted"):
            raise SystemExit(f"The job {live['status']}: {live.get('error_message')}")
        if live["status"] in ("completed", "partial_failure"):
            exports = sarvam._call(requests.get, f"{JOBS}/{job}/export-status", params={"limit": 20})["data"]["exports"]
            files = {export["export_type"]: export["download_url"] for export in exports if export["status"] == "completed"}
            if len(files) == 2:
                return files
        time.sleep(WAIT)
    raise SystemExit(f"Still not finished. Try again with the job number {job}")


def main(video: Path, language: str, job: str | None = None) -> None:
    if job is None:
        job, upload_url = create(video, language)
        print("job number:", job, flush=True)
        start(video, job, upload_url)
    files = finished_files(job)
    FOLDER.mkdir(exist_ok=True)
    name = FOLDER / f"demo-{language[:2]}"
    words = requests.get(files["srt"], timeout=60).content.decode("utf-8-sig")
    name.with_suffix(".srt").write_text(words, encoding="utf-8")
    name.with_suffix(".wav").write_bytes(requests.get(files["audio"], timeout=300).content)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", name.with_suffix(".wav"), "-ac", "1", "-b:a", "48k", name.with_suffix(".mp3")], check=True)
    for line in words.splitlines():
        if line.strip() and not line.strip().isdecimal() and "-->" not in line:
            print(line, maths_in(line))


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:4])
