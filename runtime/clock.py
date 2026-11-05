"""Clocks for the soft real-time runner (SPEC §10, ARCHITECTURE_EXTRACT §8). Software simulation.

runtime/ is the only package allowed to read a clock (INVARIANTS H5). Physics never sees one.

- MonotonicClock: time.monotonic() and time.sleep(). Sleep granularity, scheduler latency and GC
  pauses make wake-ups late by an amount nothing here controls; the runner measures it.
- FakeClock: time moves only when the runner sleeps or a test calls advance(), so pacing tests are
  deterministic and overruns can be injected.

New file; the lunar sim has no paced runner.
"""

import time
from typing import Protocol


class Clock(Protocol):
    def now(self) -> float: ...
    def sleep_until(self, t_s: float) -> None: ...


class MonotonicClock:
    def now(self) -> float:
        return time.monotonic()

    def sleep_until(self, t_s: float) -> None:
        delay = t_s - time.monotonic()
        if delay > 0:
            time.sleep(delay)


class FakeClock:
    def __init__(self, start_s: float) -> None:
        self._now = start_s

    def now(self) -> float:
        return self._now

    def sleep_until(self, t_s: float) -> None:
        self._now = max(self._now, t_s)

    def advance(self, dt_s: float) -> None:
        if dt_s < 0:
            raise ValueError("a clock cannot go backwards")
        self._now += dt_s
