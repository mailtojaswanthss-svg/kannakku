"""Counts how often slips.py names a made-up mistake as we made it. The README's number comes from here.

It uses no credits. How to run it:
    python -m experiments.count_slips
"""

import random
from collections import Counter

from kannakku.checker import check
from tests.test_slips import made_up_slips, slip


def main() -> None:
    random.seed(7)  # so everyone gets the same made-up mistakes
    counts: Counter[str] = Counter()
    renamed: Counter[str] = Counter()  # the kinds we made that got another name
    for above, line, made in made_up_slips():
        meanings = (dict(zip(("left", "right"), text.split("="))) for text in (above, line))
        if check(*meanings) != "check":
            continue  # by luck, this line is right
        found = slip(above, line)
        counts["can't tell" if found is None else "same name" if found == made else "another name"] += 1
        if found not in (made, None):
            renamed[made[0]] += 1
    print(f"{counts.total()} made-up mistakes: {dict(counts)}. Got another name: {dict(renamed)}")


if __name__ == "__main__":
    main()
