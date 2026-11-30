"""Static VAR compensator at the utility connection (Troy, 2026-11-30). Software simulation only.

New file; the lunar sim has none. A deliberately simple steady-state model: each tick the SVC
injects reactive power to cancel the reactive power drawn at the utility point, up to its rating:
    q_svc = -clamp(q_grid, -rating, +rating)       q_grid_net = q_grid + q_svc
(q > 0 lagging/inductive drawn from the grid; q_svc < 0 means the SVC supplies vars.)
No thyristor dynamics, harmonics, losses or voltage control: those are out of scope (SPEC §1).
It is off (0 var) while the grid is out. With the online UPS in the path the utility already sees
power factor 1.00 (Eaton 93PS input PF), so the SVC sits at 0 var; it only acts in the no-UPS case.
"""

import math

from assets.base_asset import Asset


class Svc(Asset):
    def __init__(self, name: str, rating_var: float) -> None:
        if not (math.isfinite(rating_var) and rating_var > 0.0):
            raise ValueError(f"rating must be finite and > 0, got {rating_var}")
        self._name = name
        self.rating_var = rating_var

    @property
    def name(self) -> str:
        return self._name

    def compensate(self, q_grid_var: float, grid_up: bool) -> float:
        """Reactive power the SVC injects this tick (negative = supplying vars)."""
        if not math.isfinite(q_grid_var):
            raise ValueError(f"q_grid_var must be finite, got {q_grid_var}")
        if not grid_up:
            return 0.0
        return -max(-self.rating_var, min(self.rating_var, q_grid_var))
