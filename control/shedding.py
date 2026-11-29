"""Load-shedding controller (M5c, SPEC §6, D3a, D30). Software simulation only.

New file; re-derived (pattern only, D9) from the lunar outpost's shedding by priority tier, with
its one-action-per-tick problem fixed by a dwell time in seconds (ARCHITECTURE_EXTRACT §5).

Levels per tier: "on" < "capped" < "shed". CRITICAL is always "on".
- Grid out: AUXILIARY is shed below shed_aux; NON_CRITICAL is capped below cap_noncrit and shed
  below shed_noncrit. A tier never gets less severe while the grid is out.
- Grid up: each tier steps back one level at a time once the SoC is restore_margin above the
  threshold that set it (hysteresis, so racks do not chatter on and off).
- Dwell: at most one change of any tier per dwell_s seconds (seconds, not ticks: the same at
  every dt).
Pure: the current levels and the time of the last change arrive in the observation.
"""

import math

from control.base import ShedController, ShedObservation

LEVELS = ("on", "capped", "shed")


class TierShedding(ShedController):
    def __init__(
        self,
        shed_aux: float,
        cap_noncrit: float,
        shed_noncrit: float,
        restore_margin: float,
        dwell_s: float,
    ) -> None:
        if not 0.0 < shed_noncrit < cap_noncrit < 1.0 or not 0.0 < shed_aux < 1.0:
            raise ValueError("need 0 < shed_noncrit < cap_noncrit < 1 and 0 < shed_aux < 1")
        if restore_margin < 0.0 or dwell_s < 0.0:
            raise ValueError("restore margin and dwell must be >= 0")
        self._aux, self._cap, self._shed = shed_aux, cap_noncrit, shed_noncrit
        self._margin, self._dwell = restore_margin, dwell_s

    def _target(self, tier: str, soc: float, grid_up: bool, now: str) -> str:
        if tier == "AUXILIARY":
            if not grid_up:
                return "shed" if soc < self._aux else now
            return "on" if now == "shed" and soc >= self._aux + self._margin else now
        if tier == "NON_CRITICAL":
            if not grid_up:
                want = "shed" if soc < self._shed else "capped" if soc < self._cap else "on"
                return max(want, now, key=LEVELS.index)
            if now == "shed" and soc >= self._shed + self._margin:
                return "capped"
            if now == "capped" and soc >= self._cap + self._margin:
                return "on"
            return now
        return "on"  # CRITICAL, or any tier without a rule

    def decide(self, obs: ShedObservation) -> dict[str, str]:
        if not (math.isfinite(obs.soc_frac) and math.isfinite(obs.t_s)):
            raise ValueError(f"need finite SoC and time, got {obs.soc_frac}, {obs.t_s}")
        now = dict(obs.levels)
        if any(v not in LEVELS for v in now.values()):
            raise ValueError(f"unknown level in {obs.levels}")
        if obs.t_s - obs.last_change_t_s < self._dwell:
            return now
        for tier, level in obs.levels:  # one change per dwell: first tier that wants to move
            target = self._target(tier, obs.soc_frac, obs.grid_available, level)
            if target != level:
                return {**now, tier: target}
        return now
