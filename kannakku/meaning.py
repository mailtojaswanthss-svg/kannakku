"""Chooses between two meanings of the same words."""


def choose(heard: str, options: list[dict], audio: bytes | None) -> int | None:
    """Return 0 or 1 for the meaning that was meant, or None to ask the student.

    It always asks for now. Prompt 6 puts the pause model here, if it scores well on new people.
    It is never given the earlier lines, so it cannot prefer the meaning that makes a step correct.
    """
    return None
