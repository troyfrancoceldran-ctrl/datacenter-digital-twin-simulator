"""CRAH cooling unit (SPEC §4.6, D20). Software simulation; a modelled Trane TR-COS-060-CW.

New file; the lunar sim has no cooling unit.

Model, per call (one per tick, SPEC §5 step 5):
    powered:   q = clamp(m_dot * c_p * (T_return - T_supply), 0, capacity)    p_electric = fan
    unpowered: p_electric = 0;  q = q_at_loss * exp(-(t - t_loss) / tau)     (D20 coast-down)
               tau = 0 means cooling stops at once.
    restored:  the unit stays in coast-down for restart_delay_s, then runs normally.

- T_return is the START-of-tick return air (one-tick lag, D12); T_supply is the setpoint.
- Fixed airflow (rated, constant-speed fan) and fan power at its motor rating: there are no
  verified CRAH part-load curves (REFERENCES §6). The motor rating overstates real input power.
- The rated capacity is net sensible and includes motor heat (Trane), so q is the net heat taken
  out of the room and the fan's electricity is not added to the room again.
- Chilled water is assumed always available; the chiller plant is out of scope (SPEC §1).
- Stateful by design (D20): it remembers the last powered q and when power was lost or restored.
"""

import math

from assets.base_asset import Asset


class CoolingUnit(Asset):
    def __init__(
        self,
        name: str,
        airflow_m3_s: float,
        air_density_kg_m3: float,
        air_cp_j_per_kg_k: float,
        capacity_w: float,
        fan_w: float,
        coast_tau_s: float,
        restart_delay_s: float,
    ) -> None:
        positive = (airflow_m3_s, air_density_kg_m3, air_cp_j_per_kg_k, capacity_w)
        if not all(math.isfinite(x) and x > 0.0 for x in positive):
            raise ValueError("airflow, density, cp and capacity must be finite and > 0")
        if not all(math.isfinite(x) and x >= 0.0 for x in (fan_w, coast_tau_s, restart_delay_s)):
            raise ValueError("fan power, coast tau and restart delay must be finite and >= 0")
        self._name = name
        self._mcp = airflow_m3_s * air_density_kg_m3 * air_cp_j_per_kg_k
        self._cap = capacity_w
        self._fan = fan_w
        self._tau = coast_tau_s
        self._delay = restart_delay_s
        self._q_last = 0.0  # last q while running normally
        self._t_loss: float | None = None  # start of the current coast-down
        self._q_at_loss = 0.0
        self._t_restore: float | None = None

    @property
    def name(self) -> str:
        return self._name

    @property
    def m_dot_cp_w_per_k(self) -> float:
        return self._mcp

    def operate(
        self, setpoint_c: float, return_air_c: float, powered: bool, t_s: float
    ) -> tuple[float, float]:
        """(q_removed_w, p_electric_w) for this tick."""
        if not all(math.isfinite(x) for x in (setpoint_c, return_air_c, t_s)):
            raise ValueError(f"inputs must be finite, got {setpoint_c}, {return_air_c}, {t_s}")
        if not powered:
            self._t_restore = None
            if self._t_loss is None:
                self._t_loss, self._q_at_loss = t_s, self._q_last
            return self._coast(t_s), 0.0
        if self._t_loss is not None:  # power is back
            if self._t_restore is None:
                self._t_restore = t_s
            if t_s - self._t_restore < self._delay:
                return self._coast(t_s), 0.0
            self._t_loss = self._t_restore = None
        q = min(max(self._mcp * (return_air_c - setpoint_c), 0.0), self._cap)
        self._q_last = q
        return q, self._fan

    def _coast(self, t_s: float) -> float:
        assert self._t_loss is not None
        if self._tau == 0.0:
            return 0.0
        return self._q_at_loss * math.exp(-(t_s - self._t_loss) / self._tau)
