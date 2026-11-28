"""Battery instrument: what a battery monitor would report to the EKF (M5b). Software simulation.

New file; no lunar equivalent (the lunar sim added sensor noise inside its battery class).

Reads the simulated pack after each tick and returns
    current_a  = s * I_true + bias_a + N(0, sigma_i_a)    s = +1 discharging, -1 charging
    voltage_v  = V_term_true + N(0, sigma_v_v)
so the sign matches the EKF (positive = discharging). At rest I_true is 0, so the sign is moot.

- The noise values are constructor arguments, not config constants yet: they need sources or
  ASSUMPTION tags (D8d, Troy). Until then only tests use this class.
- Randomness comes only from the ``random.Random`` passed in, seeded per component from the
  master seed (SPEC §9). No global random, no clock.
- Bias is constant for the whole run: it is the error the EKF cannot remove (ekf.py trap 9).
"""

import math
import random
from typing import NamedTuple, Protocol


class InstrumentNoise(NamedTuple):
    """Instrument settings; values need sources or ASSUMPTION tags before config uses them."""

    sigma_i_a: float
    bias_a: float
    sigma_v_v: float


class _Readable(Protocol):
    @property
    def branch(self) -> str: ...

    last_current_a: float
    last_terminal_v: float


class BatteryInstrument:
    def __init__(
        self, rng: random.Random, sigma_i_a: float, bias_a: float, sigma_v_v: float
    ) -> None:
        for name, x in (("sigma_i_a", sigma_i_a), ("sigma_v_v", sigma_v_v)):
            if not (math.isfinite(x) and x >= 0.0):
                raise ValueError(f"{name} must be finite and >= 0, got {x}")
        if not math.isfinite(bias_a):
            raise ValueError(f"bias_a must be finite, got {bias_a}")
        self._rng = rng
        self._sigma_i = sigma_i_a
        self._bias = bias_a
        self._sigma_v = sigma_v_v

    def read(self, battery: _Readable) -> tuple[float, float]:
        """(current_a, voltage_v) as the instrument reports them after the last tick."""
        sign = 1.0 if battery.branch == "discharge" else -1.0
        i_true = sign * battery.last_current_a
        current = i_true + self._bias + self._rng.gauss(0.0, self._sigma_i)
        voltage = battery.last_terminal_v + self._rng.gauss(0.0, self._sigma_v)
        return current, voltage
