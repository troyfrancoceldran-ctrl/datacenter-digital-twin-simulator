"""Cell open-circuit voltage vs SoC, two branches (SPEC §4.4, B-5, D25). Software simulation only.

Data: data/ocv/nmc_mj1_c25_rest_25c.csv, derived from Fernando et al. (2023), CC BY 4.0
(see data/ocv/ATTRIBUTION.md). The lunar sim used an uncited polynomial (OCV_POLY_NMC), which is
why it is not re-used here (PROGRESS log 2026-11-04).

- Piecewise-linear through the measured rest voltages of each branch; no fitting.
- Borrow rule (D25): where a branch has no data (discharge above its top point, charge below its
  bottom point), the other branch's measured curve is used at that SoC.
- SoC outside [0, 1] or NaN raises ValueError.
"""

import csv
import math
from pathlib import Path

from assets.interp import interp_linear

BRANCHES: tuple[str, ...] = ("discharge", "charge")


class OcvTable:
    def __init__(self, points: dict[str, tuple[tuple[float, ...], tuple[float, ...]]]) -> None:
        if set(points) != set(BRANCHES):
            raise ValueError(f"need exactly the branches {BRANCHES}")
        for branch, (socs, volts) in points.items():
            if len(socs) != len(volts) or len(socs) < 2:
                raise ValueError(f"{branch}: need at least two points")
            if any(b <= a for a, b in zip(socs, socs[1:], strict=False)):
                raise ValueError(f"{branch}: SoC points must increase")
        self._points = points

    @classmethod
    def from_csv(cls, path: str | Path) -> "OcvTable":
        rows: dict[str, list[tuple[float, float]]] = {b: [] for b in BRANCHES}
        with Path(path).open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows[r["branch"]].append(
                    (float(r["soc_percent"]) / 100.0, float(r["rest_voltage_v"]))
                )
        points = {}
        for b, pts in rows.items():
            pts.sort()
            points[b] = (tuple(s for s, _ in pts), tuple(v for _, v in pts))
        return cls(points)

    def points(self, branch: str) -> tuple[tuple[float, ...], tuple[float, ...]]:
        """Measured (SoC fractions, cell volts) of ``branch``, SoC increasing. Read-only."""
        return self._points[branch]

    def soc_range(self, branch: str) -> tuple[float, float]:
        socs = self._points[branch][0]
        return socs[0], socs[-1]

    def ocv_v(self, branch: str, soc_frac: float) -> float:
        """Cell OCV in volts on ``branch`` at ``soc_frac``."""
        if branch not in BRANCHES:
            raise ValueError(f"unknown branch {branch!r}")
        if math.isnan(soc_frac) or not 0.0 <= soc_frac <= 1.0:
            raise ValueError(f"SoC {soc_frac} outside [0, 1]")
        lo, hi = self.soc_range(branch)
        if not lo <= soc_frac <= hi:
            other = BRANCHES[1 - BRANCHES.index(branch)]
            o_lo, o_hi = self.soc_range(other)
            if not o_lo <= soc_frac <= o_hi:
                raise ValueError(f"SoC {soc_frac} has no data on either branch")
            branch = other  # D25 borrow rule
        socs, volts = self._points[branch]
        return interp_linear(soc_frac, socs, volts)
