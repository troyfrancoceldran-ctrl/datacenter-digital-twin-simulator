"""Synthetic daily server utilisation profile (config C-10). Software simulation only.

New file; no lunar equivalent. A smooth cosine day:

    u(t) = mid - amp * cos(2*pi * (h - min_hour) / 24),  h = hours since t = 0 (mod 24)

with mid = (u_min + u_max) / 2 and amp = (u_max - u_min) / 2, so u = u_min at min_hour and
u = u_max twelve hours later. The 12 h spacing is what a single cosine can express; any other
spacing raises instead of silently moving the peak. Same profile for every rack, no noise (v1).
"""

import math
from dataclasses import dataclass

from config import SECONDS_PER_HOUR

_HOURS_PER_DAY = 24.0  # definition of a day; the profile is daily by construction


@dataclass(frozen=True)
class DailyCosineProfile:
    u_min_frac: float
    u_max_frac: float
    min_hour: float
    max_hour: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.u_min_frac <= self.u_max_frac <= 1.0:
            raise ValueError("need 0 <= u_min <= u_max <= 1")
        if (self.max_hour - self.min_hour) % _HOURS_PER_DAY != _HOURS_PER_DAY / 2:
            raise ValueError("a single cosine needs the peak 12 h after the low")

    def __call__(self, t_s: float) -> float:
        h = t_s / SECONDS_PER_HOUR
        mid = (self.u_min_frac + self.u_max_frac) / 2
        amp = (self.u_max_frac - self.u_min_frac) / 2
        u = mid - amp * math.cos(2 * math.pi * (h - self.min_hour) / _HOURS_PER_DAY)
        return min(max(u, 0.0), 1.0)  # guards float rounding only; u_min/u_max are inside [0, 1]
