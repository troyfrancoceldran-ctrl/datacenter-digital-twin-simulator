"""Piecewise-linear table lookup shared by the hardware models (software simulation only).

New file; no lunar equivalent. Outside the table range it raises instead of extrapolating, so any
hold or clamp rule must be written by the caller where it can be seen and tested (INVARIANTS C).
"""

import math
from bisect import bisect_right
from collections.abc import Sequence


def interp_linear(x: float, xs: Sequence[float], ys: Sequence[float]) -> float:
    """Linear interpolation through (xs, ys). xs strictly increasing. Raises ValueError outside."""
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("table needs at least two points and equal lengths")
    if math.isnan(x) or x < xs[0] or x > xs[-1]:
        raise ValueError(f"{x} outside table range [{xs[0]}, {xs[-1]}]")
    if x == xs[-1]:
        return ys[-1]
    i = bisect_right(xs, x) - 1
    x0, x1, y0, y1 = xs[i], xs[i + 1], ys[i], ys[i + 1]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
