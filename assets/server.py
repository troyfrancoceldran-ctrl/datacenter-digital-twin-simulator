"""Server, PSU and network switch hardware models (SPEC §4.2). Software simulation only.

New file; the lunar sim has no hardware-level load models. Constants arrive through the
constructor from scenarios.py, which reads config.py (one source of truth).

ServerModel: wall power and PF are piecewise-linear through one published SPECpower_ssj2008
result (R#19). Q = P * tan(acos(PF)), lagging if configured (Q4 ASSUMPTION).

PsuModel: splits wall power into DC output and PSU loss for reporting only. It never changes wall
power, because SPECpower already measures at the wall (INVARIANTS D3c). Load is shared equally
among all installed PSUs; the 80 PLUS load fraction is DC output / rated output, solved by fixed
point iteration because efficiency depends on the output it produces.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from assets.interp import interp_linear

# Fixed-point iterations for the PSU split. The efficiency slope is small, so 50 iterations
# converge far below float precision; a fixed count keeps runs deterministic.
_PSU_SOLVE_ITERATIONS = 50


@dataclass(frozen=True)
class PsuModel:
    rated_w: float
    count: int
    spares: int
    eff_load_points_frac: Sequence[float]
    eff_frac: Sequence[float]
    hold_below_first_point: bool

    def efficiency(self, load_frac: float) -> float:
        """80 PLUS efficiency at a per-PSU output load fraction.

        Below the first table point the efficiency is held at the first value only if
        ``hold_below_first_point`` is set (config ASSUMPTION); otherwise it is an error.
        Above the last point it is always an error.
        """
        first = self.eff_load_points_frac[0]
        if load_frac < first:
            if not self.hold_below_first_point:
                raise ValueError(f"PSU load {load_frac:.4f} below first 80 PLUS point {first}")
            return self.eff_frac[0]
        return interp_linear(load_frac, self.eff_load_points_frac, self.eff_frac)

    @property
    def p_nameplate_w(self) -> float:
        """Active (non-spare) PSUs times rating."""
        return (self.count - self.spares) * self.rated_w


@dataclass(frozen=True)
class ServerModel:
    result_id: str
    load_points_frac: Sequence[float]
    wall_w: Sequence[float]
    pf_points: Sequence[float]
    q_lagging: bool
    psu: PsuModel

    def p_wall_w(self, u_frac: float) -> float:
        return interp_linear(u_frac, self.load_points_frac, self.wall_w)

    def pf(self, u_frac: float) -> float:
        return interp_linear(u_frac, self.load_points_frac, self.pf_points)

    def q_var(self, u_frac: float) -> float:
        sign = 1.0 if self.q_lagging else -1.0
        return sign * self.p_wall_w(u_frac) * math.tan(math.acos(self.pf(u_frac)))

    def psu_split(self, u_frac: float) -> tuple[float, float]:
        """(p_dc_w, p_psu_loss_w) with p_dc_w + p_psu_loss_w == p_wall_w. Reporting only."""
        p_wall = self.p_wall_w(u_frac)
        capacity_w = self.psu.count * self.psu.rated_w
        eff = self.psu.efficiency(p_wall / capacity_w)  # first guess: input-referred load
        for _ in range(_PSU_SOLVE_ITERATIONS):
            eff = self.psu.efficiency(eff * p_wall / capacity_w)
        p_dc = eff * p_wall
        return p_dc, p_wall - p_dc

    @property
    def p_nameplate_w(self) -> float:
        return self.psu.p_nameplate_w


@dataclass(frozen=True)
class NetworkSwitchModel:
    """Top-of-rack switch: constant power and PF (SPEC §4.2). Never capped."""

    p_w: float
    pf: float
    q_lagging: bool

    def q_var(self) -> float:
        sign = 1.0 if self.q_lagging else -1.0
        return sign * self.p_w * math.tan(math.acos(self.pf))
