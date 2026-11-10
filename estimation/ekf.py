"""One-state EKF for the UPS battery's state of charge (M5b). WRITTEN BY TROY. Software simulation.

Spec header, stub and tests by Claude Code (CLAUDE.md rule). The implementation is Troy's.
Re-derived (D8b, D9: no copying) from the lunar filter:
    Jarvis/lunar_microgrid_sim/estimator/include/ekf.hpp and estimator/src/ekf.cpp
Differences from the lunar filter are marked [NEW] below.

------------------------------------------------------------------------------------------------
WHAT IT DOES
------------------------------------------------------------------------------------------------
    Estimates SoC z from what an instrument reports: pack current and terminal voltage.
    - Predict: coulomb counting. Smooth, but drifts with any current-sensor bias.
    - Correct: compare the measured voltage with the voltage the model predicts at the estimate.
    The shedding controller (M5c) will act on this estimate, not on the true SoC (D8, D30).

------------------------------------------------------------------------------------------------
SIGNS AND UNITS
------------------------------------------------------------------------------------------------
    current_a    pack current in A, POSITIVE = DISCHARGING, negative = charging (as in the lunar
                filter). [NEW] The simulated battery reports a magnitude plus a direction; the
                instrument model (M5b, Claude's file) turns that into this signed current.
    voltage_v    pack terminal voltage in V (128 cells in series, not one cell).
    dt_s         seconds since the previous update, > 0. The engine's step (1, 10 or 60 s).
    z            fraction 0..1 (not percent).

------------------------------------------------------------------------------------------------
THE EQUATIONS (one update = predict, then correct)
------------------------------------------------------------------------------------------------
    Pack values (passed in, see __init__):
        Q_ah      pack capacity, Ah            R0        pack resistance, ohm
        n_s       cells in series              eta_d, eta_c  coulombic efficiencies
        OCV_pack(z) = n_s * ocv.ocv_v(branch, z)

    PREDICT
        I >= 0:  z_p = z - I*dt / (3600*Q_ah*eta_d)            same form as assets/battery.py
        I <  0:  z_p = z + eta_c*|I|*dt / (3600*Q_ah)
        z_p = clamp(z_p, 0, 1)                                 [NEW] see trap 4
        P_p = P + q_proc_per_s * dt                            [NEW] see trap 5

    CORRECT
        H      = dOCV_pack/dz at z_p                           volts per unit SoC
        V_pred = OCV_pack(z_p) - I*R0
        K      = P_p*H / (H*H*P_p + r_meas)
        z      = clamp(z_p + K*(V_meas - V_pred), 0, 1)
        P      = (1 - K*H) * P_p

    docv_dsoc() returns H. update() returns the new z and stores z, P and K.

------------------------------------------------------------------------------------------------
TRAPS
------------------------------------------------------------------------------------------------
    1. PIECEWISE-LINEAR, NOT A POLYNOMIAL [NEW]. The OCV here is a measured table
       (data/ocv/nmc_mj1_c25_rest_25c.csv), so H is the slope of the table segment that holds z:
           H = n_s * (V[i+1] - V[i]) / (s[i+1] - s[i]),   s[i] <= z < s[i+1]
       OcvTable.points(branch) gives the knots (s, V). At a knot use the segment ABOVE it (the
       same rule as assets/interp.py); at the top knot use the last segment. No chain-rule
       factor of 2 here: that was the lunar polynomial in x = 2z - 1.
    2. BORROWED RANGE [NEW]. The discharge branch has no data above 90 % SoC and the charge
       branch none below 10 %. ocv.ocv_v() then borrows the other branch (D25), so H must come
       from that same borrowed curve, or H and V_pred describe two different curves. Borrow
       exactly where ocv_v() does: only OUTSIDE the branch's own [first knot, last knot]. So on
       the discharge branch at exactly 0.90, H is the discharge 0.80-0.90 slope.
    3. PACK SCALE. ocv_v() is ONE cell. Multiply both OCV and H by n_s, or H is 128x too small.
    4. CLAMP TO [0, 1], NOT TO THE 15 % FLOOR [NEW]. ocv_v() raises outside [0, 1], so clamp the
       prediction before evaluating OCV, and clamp again after the correction. Do not clamp to
       BATT_SOC_MIN_FRAC: the estimator must be free to say "below the floor"; that is a finding,
       not an error. Never clamp P: it is a variance.
    5. PROCESS NOISE PER SECOND [NEW]. The lunar filter added a fixed q per call with a fixed 1 h
       step. This project runs at 1, 10 and 60 s, so q is per second and scales with dt;
       otherwise a 60 s run would trust its prediction 60x more than a 1 s run.
    6. H AT THE PREDICTED STATE. Evaluate H and V_pred at z_p, after the predict step.
    7. SIGN. Positive current discharges, so the predict step subtracts.
    8. ONE BRANCH ONLY. The filter uses the single `branch` it is given (SPEC §4.4), while the
       simulated battery switches branches. That mismatch is a real model error; it is measured
       later (M5b results), not hidden.
    9. NO BIAS STATE. A current-sensor bias is not estimated, so expect a steady offset. The filter
       turns unbounded drift into bounded error; measuring how big is the M5b experiment.
   10. Invalid inputs raise ValueError: NaN or inf current or voltage, dt_s <= 0 or not finite.
   11. No printing, no clock, no randomness (INVARIANTS A3). Noise belongs to the instrument model.

------------------------------------------------------------------------------------------------
TUNING (Troy's choice, recorded here and in config.py with a source or # ASSUMPTION:)
------------------------------------------------------------------------------------------------
    var0           prior variance of z: how unsure the starting guess is.
    q_proc_per_s   how much to distrust coulomb counting, per second.
    r_meas         how much to distrust the voltmeter, V^2. A starting point is the instrument's
                voltage noise squared, but that is a belief, not a measurement.
    branch         which OCV branch the filter uses (trap 8).
    No tuning to hit a target error: choose, run several seeds, then report (CLAUDE.md rule 2).
"""

import math as mt

from assets.ocv import BRANCHES, OcvTable


def docv_dsoc(ocv: OcvTable, branch: str, n_series: int, soc_frac: float) -> float:
    lo, hi = ocv.soc_range(branch)
    if not (lo <= soc_frac <= hi):
        branch = BRANCHES[1 - BRANCHES.index(branch)]  # the other branch (borrow rule)
    s, v = ocv.points(branch)

    i = len(s) - 2 if soc_frac >= s[-1] else max(k for k in range(len(s) - 1) if s[k] <= soc_frac)
    return n_series * (v[i + 1] - v[i]) / (s[i + 1] - s[i])


class Ekf:
    def __init__(
        self,
        ocv: OcvTable,
        branch: str,
        n_series: int,
        capacity_ah: float,
        r0_ohm: float,
        eta_charge: float,
        eta_discharge: float,
        soc0: float,
        var0: float,
        q_proc_per_s: float,
        r_meas: float,
    ) -> None:
        if branch not in BRANCHES:
            raise ValueError(f"unknown branch {branch!r}")
        if n_series < 1:
            raise ValueError(f"n_series must be >= 1, got {n_series}")
        if capacity_ah <= 0 or r_meas <= 0:
            raise ValueError("capacity_ah and r_meas must be > 0")
        if r0_ohm < 0 or var0 < 0 or q_proc_per_s < 0:
            raise ValueError("r0_ohm, var0 and q_proc_per_s must be >= 0")
        if not (0 < eta_charge <= 1 and 0 < eta_discharge <= 1):
            raise ValueError("efficiencies must be in (0, 1]")
        if not 0 <= soc0 <= 1:
            raise ValueError(f"soc0 must be in [0, 1], got {soc0}")

        self._ocv = ocv
        self._z = soc0
        self._p = var0
        self._k = 0.0
        self._n_s = n_series
        self.capacity_ah = capacity_ah
        self.r0_ohm = r0_ohm
        self.q_proc_per_s = q_proc_per_s
        self.r_meas = r_meas
        self.eta_discharge = eta_discharge
        self.eta_charge = eta_charge
        self._branch = branch

    @property
    def soc(self) -> float:
        return self._z

    @property
    def variance(self) -> float:
        return self._p

    @property
    def gain(self) -> float:
        return self._k

    def update(self, current_a: float, voltage_v: float, dt_s: float) -> float:
        if (
            not (mt.isfinite(current_a) and mt.isfinite(voltage_v) and mt.isfinite(dt_s))
            or dt_s <= 0
        ):
            raise ValueError("Error... Voltage and current must be finite and dt(s) > 0")

        # predict
        dz = current_a * dt_s / (3600 * self.capacity_ah)
        z_p = (
            self._z - dz / self.eta_discharge if current_a >= 0 else self._z - self.eta_charge * dz
        )
        z_p = min(max(z_p, 0.0), 1.0)
        p_p = self._p + self.q_proc_per_s * dt_s

        # correct (at z_p)
        h = docv_dsoc(self._ocv, self._branch, self._n_s, z_p)
        v_pred = self._n_s * self._ocv.ocv_v(self._branch, z_p) - current_a * self.r0_ohm
        self._k = p_p * h / (h * h * p_p + self.r_meas)
        self._z = min(max(z_p + self._k * (voltage_v - v_pred), 0.0), 1.0)
        self._p = (1 - self._k * h) * p_p
        return self._z
