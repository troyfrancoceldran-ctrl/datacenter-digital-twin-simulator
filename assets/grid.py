"""Utility grid: a 3-phase source that is available or in a scripted outage (SPEC §4.1).
Software simulation only.

Re-derived (pattern only; D9) from the lunar scripted-outage source,
Jarvis/lunar_microgrid_sim/assets/generation.py (FissionSurfacePower). Pure: no state changes
between calls. Voltage is constant (no sag or swell) and capacity is unlimited while available;
both are stated limits.

Outage windows are [start_s, end_s). They are converted to integer ticks for each dt_s, and an
edge that is not a whole number of ticks raises ValueError, so float time can never put an edge
one tick off (INVARIANTS E6).
"""

import math
from collections.abc import Sequence

from assets.base_asset import PowerSource

# An edge counts as "on a tick" if edge/dt is within this relative distance of an integer.
# This absorbs binary rounding (1800 / 0.1 = 18000.000000000004), nothing physical.
_EDGE_REL_TOL = 1e-9


def _edge_tick(edge_s: float, dt_s: float) -> int:
    k = edge_s / dt_s
    k_int = round(k)
    if not math.isclose(k, k_int, rel_tol=_EDGE_REL_TOL, abs_tol=_EDGE_REL_TOL):
        raise ValueError(f"outage edge {edge_s} s is not a whole number of {dt_s} s ticks")
    return k_int


class Grid(PowerSource):
    def __init__(self, name: str, v_ll_v: float, outages: Sequence[tuple[float, float]]) -> None:
        windows = sorted((float(a), float(b)) for a, b in outages)
        for a, b in windows:
            if a < 0 or b <= a:
                raise ValueError(f"bad outage window [{a}, {b})")
        for (_, b0), (a1, _) in zip(windows, windows[1:], strict=False):
            if a1 < b0:
                raise ValueError("outage windows overlap")
        self._name = name
        self.v_ll_v = v_ll_v
        self._windows = tuple(windows)

    @property
    def name(self) -> str:
        return self._name

    def available_at(self, tick: int, dt_s: float) -> bool:
        return not any(_edge_tick(a, dt_s) <= tick < _edge_tick(b, dt_s) for a, b in self._windows)
