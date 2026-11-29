"""Cooling setpoint controller (M7). WRITTEN BY TROY. Software simulation, not a real BMS.

Spec header, stub and tests by Claude Code (CLAUDE.md rule). The control law is Troy's.
New file; the lunar sim has no cooling controller.

------------------------------------------------------------------------------------------------
WHAT IT DOES (D22, SPEC §5 step 2)
------------------------------------------------------------------------------------------------
    Each tick, choose the CRAH supply-air setpoint so the rack inlet stays inside the ASHRAE
    recommended envelope (INLET_RECOMMENDED_MIN_C .. INLET_RECOMMENDED_MAX_C, 18-27 degC).
    The CRAH then removes q = m_dot * c_p * (return_c - setpoint_c), up to its capacity.
    v1's fixed baseline (D14) is sizing.supply_setpoint_c(): about 13.6 degC, never changing.
    Your controller is compared against that baseline later (M10), never claimed better untested.

------------------------------------------------------------------------------------------------
INTERFACE
------------------------------------------------------------------------------------------------
    class CoolingController(SetpointController):     control/base.py
        __init__(...)          your gains/targets; every number from config.py (SOURCE or
                            # ASSUMPTION:), never typed in here.
        setpoint(obs) -> float supply setpoint for this tick, degC.
        limits() -> (lo, hi)   the range setpoint() always stays inside, degC.

    Observation (control/base.py): t_s, grid_available, inlet_c, return_c, setpoint_c (last
    tick's), it_heat_w (last tick's room heat). All start-of-tick values.

------------------------------------------------------------------------------------------------
CONTRACT (each line is a test in tests/test_cooling_controller.py)
------------------------------------------------------------------------------------------------
    1. PURE: the same Observation gives the same setpoint; nothing is stored between calls.
       Need an integrator? Use the velocity form: new = obs.setpoint_c + k * error, so the
    memory lives in the Observation (the previous setpoint), not in self.
    2. BOUNDED: lo <= setpoint(obs) <= hi for any valid obs, including during an outage and
    with a very hot or very cold room (no wind-up past the limits).
    3. DIRECTION: with everything else equal, a hotter inlet never gives a higher setpoint.
    4. CLOSED LOOP: with the CRAH (assets/cooling_unit.py) and your room model (model/thermal.py)
    at a constant room heat, the inlet settles inside 18-27 degC within 6 simulated hours, at
    the night load and at the design peak (dt = 10 s).
    5. Invalid observation (NaN or inf temperatures, setpoint or heat) raises ValueError.
    6. No printing, no clock, no randomness (INVARIANTS A3).

------------------------------------------------------------------------------------------------
TRAPS
------------------------------------------------------------------------------------------------
    1. LAG: the setpoint acts on next tick's cooling, and the room answers within about
    C/(m_dot*c_p) (30 s for air only, much longer with server mass). A high gain with this
    lag oscillates. Start small; check contract 4 at dt = 10 s and 60 s.
    2. SIGN: inlet too hot -> LOWER the supply setpoint (more cooling). Raising it is backwards.
    3. LIMITS FROM PHYSICS: a chilled-water CRAH cannot supply air colder than its entering water
    (Trane rating: 45 degF water). The upper limit should keep inlet <= 27 degC at your load.
    Both need a SOURCE or # ASSUMPTION: in config.py.
    4. OUTAGE: the CRAH has no power, so whatever you return changes nothing then. Do not let
    an integrator run away while the inlet climbs; contract 2 checks it.
    5. Do not tune gains to make one result look good (CLAUDE.md rule 2). Choose, then measure.

------------------------------------------------------------------------------------------------
YOUR CHOICES (Troy; record each with its reason here and in PROGRESS)
------------------------------------------------------------------------------------------------
    - MY CHOICES (Troy, 2026-11-29):
    - Control law: proportional control in velocity form,
          new = clamp(obs.setpoint_c + k * (target - obs.inlet_c), lo, hi).

    Why: the memory is the previous setpoint passed in through the Observation, so the
    controller stays pure, and the inlet settles exactly at the target (no steady error).
    The clamp is also the anti-wind-up during an outage.

    - Target inlet: 25 degC (77 degF), the low end of the DOE/NREL 2024 guide's 77-79 degF
    intake setpoint, leaving 2 K of margin below ASHRAE's 27 degC recommended maximum.

    - Limits: lo = 7.2 degC, the Trane CRAH's 45 degF entering chilled water (supply air
    cannot be colder); hi = 25 degC, supply never warmer than the inlet target.

    - Gain: k = 0.05 degC per degC of error per tick, chosen before measuring, inside the
    0.02-1.0 range a scratch test found stable. Limit: it acts per tick, so it reacts
    about 6x slower in real time at dt = 60 s than at dt = 10 s.
"""

import math as mt

from config import (
    COOLING_GAIN_PER_TICK as k,
)
from config import (
    COOLING_SETPOINT_MAX_C as hi,
)
from config import (
    COOLING_SETPOINT_MIN_C as lo,
)
from config import (
    COOLING_TARGET_INLET_C as target,
)
from config import (
    INLET_RECOMMENDED_MAX_C,
    INLET_RECOMMENDED_MIN_C,
)
from control.base import Observation, SetpointController


class CoolingController(SetpointController):
    def __init__(self) -> None:
        if not lo < hi:
            raise ValueError(f"Need lo < hi, got {lo}, {hi}.")
        if k <= 0:
            raise ValueError(f"Gain must be > 0, got {k}.")
        if not INLET_RECOMMENDED_MIN_C <= target <= INLET_RECOMMENDED_MAX_C:
            raise ValueError(f"Target must be inside 18-27 C, got {target}.")
        self._target = target
        self._k = k
        self._lo = lo
        self._hi = hi

    def limits(self) -> tuple[float, float]:
        return self._lo, self._hi

    def setpoint(self, obs: Observation) -> float:
        values = (obs.inlet_c, obs.return_c, obs.setpoint_c, obs.it_heat_w)
        if not all(mt.isfinite(x) for x in values):
            raise ValueError(f"Observation must be finite, got {values}.")
        error = target - obs.inlet_c  # too hot -> negative -> setpoint goes down
        new = obs.setpoint_c + k * error  # velocity form: memory is obs.setpoint_c
        return min(max(new, lo), hi)  # clamp to [lo, hi]; also stops wind-up
