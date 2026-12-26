"""Tells the student how their mistakes have changed. The browser keeps the list, and sends it when they ask.

The list has one item for each question, oldest first: the kinds of slip made in it, such as [["sign"], [], ["other"]].
"""

from collections import Counter

from kannakku.practice import FOR_SLIP
from kannakku.replies import mistake, reply

OTHER = "other"  # a wrong step that slips.py could not name
KINDS = {**dict.fromkeys(FOR_SLIP, OTHER), OTHER: OTHER, "sign": "sign", "minus": "sign", "bracket": "bracket",
         **dict.fromkeys(("one_side", "opposite", "took_away", "upside_down"), "divide")}
ENOUGH = 3  # questions. With fewer, a change means nothing
RECENT = 5
MOST_QUESTIONS = MOST_SLIPS = 50


def load_progress(data) -> list[list[str]]:
    """Check the list from the browser. Raises ValueError."""
    if not isinstance(data, list) or len(data) > MOST_QUESTIONS:
        raise ValueError("bad progress")
    for slips in data:
        if not isinstance(slips, list) or len(slips) > MOST_SLIPS or \
                not all(isinstance(slip, str) for slip in slips):
            raise ValueError("bad progress")
    return [[slip if slip in KINDS else OTHER for slip in slips] for slips in data]  # an old page may know other names


def slip_to_practise(progress: list[list[str]]) -> str | None:
    """The newest slip that we can practise. It is gone after two questions in a row without a slip."""
    clean = 0
    for slips in reversed(progress):
        if known := [slip for slip in slips if slip in FOR_SLIP]:
            return known[-1]
        clean = 0 if slips else clean + 1
        if clean == 2:
            break
    return None


def summary(progress: list[list[str]], language: str) -> list[str]:
    """Only counts of what was marked "check". It never says that the rest is correct."""
    if len(progress) < ENOUGH:
        return [reply("progress_early", language)]
    before, now = (Counter(KINDS[slip] for slips in part for slip in slips)
                   for part in (progress[:-RECENT], progress[-RECENT:]))
    earlier, recent = len(progress[:-RECENT]), len(progress[-RECENT:])
    if not before + now:
        return [reply("progress_none", language, n=len(progress))]
    return [reply("progress_change" if earlier else "progress_recent", language, what=mistake(kind, language),
                  now=now[kind], n=recent, before=before[kind], m=earlier)
            for kind, _ in (before + now).most_common(2)]
