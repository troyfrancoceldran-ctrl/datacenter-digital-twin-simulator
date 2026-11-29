"""Run metrics computed from a record stream (SPEC §7, M8). Software simulation only.

New file. Totals are computed here, never stored in the record (SPEC §7, D1).

- Energy: each record holds powers for its whole tick, so energy = sum(power) * dt.
- Simulated PUE = (utility energy into the UPS + cooling unit electricity) / IT energy served,
  over the ticks with the grid up only (on battery the utility draw is zero, so a PUE over an
  outage means nothing). Definition after The Green Grid WP #49 (REFERENCES #31).
  It is a *simulated* quantity and understates a real PUE: the chiller plant, lighting and the
  UPS room's own cooling are not modelled.
- Inlet excursions: time above the ASHRAE recommended (27 degC) and allowable (32 degC) maxima
  and below the recommended minimum (18 degC), counted per tick (a tick counts if its end-of-tick
  inlet is outside).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import config as c

_WH_PER_J = 1 / 3600


@dataclass(frozen=True)
class RunMetrics:
    duration_s: float
    it_served_kwh: float
    it_unserved_kwh: float
    it_shed_kwh: float
    utility_kwh: float  # into the UPS (or the PDU with no UPS)
    cooling_kwh: float  # CRAH electricity; 0 without cooling
    ups_loss_kwh: float
    simulated_pue: float | None  # grid-up ticks only; None if there are none
    inlet_max_c: float | None
    s_above_27c: float
    s_above_32c: float
    s_below_18c: float


def _kwh(recs: Sequence[dict[str, Any]], key: str, dt_s: float) -> float:
    return sum(float(r.get(key, 0.0)) for r in recs) * dt_s * _WH_PER_J / 1000


def compute(records: Sequence[dict[str, Any]], dt_s: float) -> RunMetrics:
    if not records:
        raise ValueError("no records")
    if not dt_s > 0:
        raise ValueError(f"dt_s must be > 0, got {dt_s}")
    up = [r for r in records if r["grid_available"]]
    it_up = _kwh(up, "p_it_served_w", dt_s)
    facility_up = _kwh(up, "p_grid_w", dt_s) + _kwh(up, "p_cooling_w", dt_s)
    inlets = [float(r["inlet_c"]) for r in records if "inlet_c" in r]

    def secs(cond: Any) -> float:
        return sum(dt_s for t in inlets if cond(t))

    return RunMetrics(
        duration_s=len(records) * dt_s,
        it_served_kwh=_kwh(records, "p_it_served_w", dt_s),
        it_unserved_kwh=_kwh(records, "p_unserved_w", dt_s),
        it_shed_kwh=_kwh(records, "p_shed_w", dt_s),
        utility_kwh=_kwh(records, "p_grid_w", dt_s),
        cooling_kwh=_kwh(records, "p_cooling_w", dt_s),
        ups_loss_kwh=_kwh(records, "p_ups_loss_w", dt_s),
        simulated_pue=facility_up / it_up if it_up > 0 else None,
        inlet_max_c=max(inlets) if inlets else None,
        s_above_27c=secs(lambda t: t > c.INLET_RECOMMENDED_MAX_C),
        s_above_32c=secs(lambda t: t > c.INLET_ALLOWABLE_MAX_C),
        s_below_18c=secs(lambda t: t < c.INLET_RECOMMENDED_MIN_C),
    )
