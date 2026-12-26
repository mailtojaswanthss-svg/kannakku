"""Dub the demo video with Sarvam's Dubbing API, sound only, for people who can't watch it.

It costs 40 rupees a minute for each language, so it runs only when you ask. It needs ffmpeg and the key:
    python -m experiments.dub_demo demo.mp4 ta-IN
If it stops half way, give it the job number it printed. Then it does not pay again:
    python -m experiments.dub_demo demo.mp4 ta-IN dub_1234
It saves the sound and the words in recordings/, which stays out of GitHub, and shows the numbers in both. A person must
compare them and listen before anything goes in static/.
"""

import sys
import time
from pathlib import Path

from kannakku import dubbing
from kannakku.parser import maths_in

FOLDER = Path(__file__).resolve().parents[1] / "recordings"
WAIT = 15  # seconds between two looks at the job
LONGEST_WAIT = 30 * 60


def finished_files(job: str) -> dict[str, str]:
    """Wait for the sound and the words. Returns their addresses."""
    for _ in range(LONGEST_WAIT // WAIT):
        found = dubbing.look(job)
        print(found["state"], found.get("progress", ""), flush=True)
        if found["state"] == "failed":
            raise SystemExit("The job failed.")
        if found["state"] == "done":
            return found
        time.sleep(WAIT)
    raise SystemExit(f"Still not finished. Try again with the job number {job}")


def main(video: Path, language: str, job: str | None = None) -> None:
    if job is None:
        job = dubbing.prepare(video.name, video.read_bytes(), "video/mp4", language)
        print("job number:", job, flush=True)
        dubbing.start(job)
    files = finished_files(job)
    FOLDER.mkdir(exist_ok=True)
    name = FOLDER / f"demo-{language[:2]}"
    words, sound = dubbing.download(files["srt"]), dubbing.download(files["audio"])
    name.with_suffix(".srt").write_bytes(words)
    name.with_suffix(".mp3").write_bytes(dubbing.as_mp3(sound))
    for line in dubbing.words_in(words):
        print(line, maths_in(line))


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:4])
