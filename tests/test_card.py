"""The recording card trains and scores the pause model, so a wrong label would spoil the result."""

import re
from collections import Counter
from pathlib import Path

from experiments.measure import is_new, read_equation, same
from kannakku.parser import parse

ROOT = Path(__file__).resolve().parent.parent
CARD = (ROOT / "docs" / "recording-card.html").read_text(encoding="utf-8")
LINES = [(words, read_equation(means)) for means, words in re.findall(r'data-means="([^"]+)">.*?<span>([^<]+)</span>', CARD)]


def test_every_line_has_two_meanings_and_the_label_is_one_of_them():
    assert len(LINES) == 20
    for words, truth in LINES:
        options = parse(words)
        assert len(options) == 2 and any(same(truth, option) for option in options), words


def test_the_words_alone_never_give_the_meaning_away():
    """Each sentence is read once with each meaning, and never twice in a row."""
    assert all(count == 2 for count in Counter(words for words, _ in LINES).values())
    first = {}
    for words, truth in LINES:
        assert not (words in first and same(first[words], truth)), words
        first.setdefault(words, truth)
    assert all(a[0] != b[0] for a, b in zip(LINES, LINES[1:]))
    grouped = [any("(" in side for side in truth.values()) for _, truth in LINES]
    assert sum(grouped) == 10 and sum(grouped[:10]) == 5


def test_the_label_file_matches_the_card_and_counts_as_new_equations():
    rows = (ROOT / "experiments" / "card.txt").read_text(encoding="utf-8").splitlines()
    assert [row[:4] for row in rows] == [f"{n:02}: " for n in range(1, 21)]
    assert all(same(read_equation(row[4:]), truth) for row, (_, truth) in zip(rows, LINES))
    assert all(is_new(truth) for _, truth in LINES)


def test_the_card_never_mentions_pausing():
    """If we tell people to pause, the model only learns our instruction."""
    assert not re.search(r"paus|gap|slow|stop|breath", CARD.split("</style>")[1], re.IGNORECASE)
