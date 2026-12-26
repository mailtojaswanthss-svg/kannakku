"""Stops one visitor, or many together, from using up our Sarvam credits."""

import threading
import time
from collections.abc import Callable

HOUR, DAY = 3600, 24 * 3600

# Sarvam's prices, in rupees
RUPEES_PER_CLIP = 0.25  # 30 seconds, the longest clip Saaras takes, at 0.49 a minute
RUPEES_PER_DICTATION = 0.25  # Dictate, 30 seconds at 0.50 a minute
RUPEES_PER_LETTER = 0.002  # Bulbul, 2 per 1,000 characters
RUPEES_PER_TRANSLATED_LETTER = 0.002  # Translate, 2 per 1,000 characters
RUPEES_PER_PHOTO = 0.5  # Document AI, for one page
RUPEES_PER_COMMAND = 0.05  # our safe guess for one short chat model call, and for its backup when it fails

RUPEES_PER_DRAFT = 0.5  # our safe guess for one run of the question agent. We measured about 0.17, at the price of 105B

RUPEES_PER_CALL = 10.5  # the help desk: 3 minutes, the longest call, at 3.50 a minute


class Budget:
    """Counts what we may have spent. It guesses high, so the real cost is lower.

    shortcut: kept in memory, so a restart clears it and each server process counts alone. Run one
    process, or move the counts to a shared store if the app grows.
    """

    def __init__(self, visitor_per_hour: float, everyone_per_day: float, clock: Callable[[], float] = time.time):
        self.visitor_per_hour, self.everyone_per_day, self.clock = visitor_per_hour, everyone_per_day, clock
        self.lock = threading.Lock()
        self.hour = self.day = -1
        self.visitors: dict[str, float] = {}
        self.everyone = 0.0

    def spend(self, visitor: str, rupees: float) -> str | None:
        """Count a call before we make it. Returns None if it is allowed, or the limit that was reached."""
        with self.lock:
            now = self.clock()
            if now // HOUR != self.hour:
                self.hour, self.visitors = now // HOUR, {}
            if now // DAY != self.day:
                self.day, self.everyone = now // DAY, 0.0
            if self.everyone + rupees > self.everyone_per_day:
                return "day"
            if self.visitors.get(visitor, 0.0) + rupees > self.visitor_per_hour:
                return "hour"
            self.everyone += rupees
            self.visitors[visitor] = self.visitors.get(visitor, 0.0) + rupees
            return None
