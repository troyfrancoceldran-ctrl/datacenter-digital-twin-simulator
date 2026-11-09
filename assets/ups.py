"""Online double-conversion UPS (VFI): rectifier, DC link and inverter losses (SPEC §4.4).
Software simulation only. Efficiency points come from the Eaton 93PS datasheet (M2-a), used as a
proxy for a 480 V unit (docs/LIMITATIONS.md).

Re-derived (pattern only; D9) from the lunar fixed-efficiency stage,
Jarvis/lunar_microgrid_sim/converters.py, with a load-dependent efficiency and two stages.

- eta(P_out): piecewise-linear through the datasheet points at 25/50/75/100 % of rating. Below
  the first point it is held at the first value (M2-b, stated limit; ``efficiency_held`` reports
  it). Above the rating it raises: an overloaded UPS is out of the model's range.
- Stage split (C-11 ASSUMPTION): eta_inv = eta ** k, eta_rect = eta ** (1 - k), with
  k = UPS_INVERTER_EFF_EXPONENT. Both stages use eta at the present output load, including power
  the rectifier sends to the battery (a simplification, stated here).
- Rack reactive power stops at the inverter (SPEC §2 fact 2). The grid sees the rectifier input
  PF, interpolated from the datasheet (1.00 at every point, M2-c), so Q_grid = 0 in v1.
- Charger rule (C-12): charging power as a share of the UPS rating, interpolated against output
  load fraction. The battery's cell current limit also applies; BatteryView takes the lower one.
- The rectifier has no power limit in v1 (ASSUMPTION, SPEC §4.5).
"""

import math
from collections.abc import Sequence

from assets.interp import interp_linear


class Ups:
    def __init__(
        self,
        name: str,
        rated_w: float,
        load_points_frac: Sequence[float],
        eff_frac: Sequence[float],
        input_pf: Sequence[float],
        inverter_eff_exponent: float,
        charge_load_points_frac: Sequence[float],
        charge_power_frac: Sequence[float],
    ) -> None:
        if rated_w <= 0 or not 0.0 < inverter_eff_exponent < 1.0:
            raise ValueError("rating must be > 0 and the exponent in (0, 1)")
        self.name = name
        self.rated_w = rated_w
        self._pts = tuple(load_points_frac)
        self._eff = tuple(eff_frac)
        self._pf = tuple(input_pf)
        self._k = inverter_eff_exponent
        self._chg_pts = tuple(charge_load_points_frac)
        self._chg = tuple(charge_power_frac)

    def _load_frac(self, p_out_w: float) -> float:
        if math.isnan(p_out_w) or p_out_w < 0:
            raise ValueError(f"UPS output must be >= 0, got {p_out_w}")
        frac = p_out_w / self.rated_w
        if frac > 1.0:
            raise ValueError(f"UPS overloaded: {p_out_w:.1f} W > rating {self.rated_w:.1f} W")
        return frac

    def efficiency_held(self, p_out_w: float) -> bool:
        return self._load_frac(p_out_w) < self._pts[0]

    def efficiency(self, p_out_w: float) -> float:
        frac = self._load_frac(p_out_w)
        if frac < self._pts[0]:
            return self._eff[0]  # M2-b hold rule
        return interp_linear(frac, self._pts, self._eff)

    def eta_inv(self, p_out_w: float) -> float:
        return float(self.efficiency(p_out_w) ** self._k)

    def eta_rect(self, p_out_w: float) -> float:
        return float(self.efficiency(p_out_w) ** (1.0 - self._k))

    def input_pf(self, p_out_w: float) -> float:
        frac = self._load_frac(p_out_w)
        return self._pf[0] if frac < self._pts[0] else interp_linear(frac, self._pts, self._pf)

    def p_dc_demand_w(self, p_out_w: float) -> float:
        """DC power the inverter draws to deliver ``p_out_w``."""
        return 0.0 if p_out_w == 0.0 else p_out_w / self.eta_inv(p_out_w)

    def p_in_w(self, p_rect_w: float, p_out_w: float) -> float:
        """AC grid power drawn by the rectifier to deliver ``p_rect_w`` DC."""
        return 0.0 if p_rect_w == 0.0 else p_rect_w / self.eta_rect(p_out_w)

    def charge_limit_w(self, p_out_w: float) -> float:
        frac = self._load_frac(p_out_w)
        return interp_linear(frac, self._chg_pts, self._chg) * self.rated_w
