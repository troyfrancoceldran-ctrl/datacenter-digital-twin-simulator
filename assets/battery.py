"""Li-ion UPS battery: a synthetic N_S x N_P pack of LG INR18650MJ1 cells (SPEC §4.4).
Software simulation only. No real battery, no measured pack data.

Re-derived (pattern only; D9) from the lunar BatteryBank in
Jarvis/lunar_microgrid_sim/assets/storage.py: charge()/discharge() return the power actually
absorbed or delivered, and the battery owns its state. Differences: SoC (charge) is the state
(D27), OCV comes from measured data with two branches (B-5), and time is in seconds.

Model, per tick of length dt (explicit: OCV and R0 read at the start-of-tick SoC):
    Q_pack = N_P * C_cell [Ah]     R0_pack = (N_S / N_P) * R0_cell * r0_factor
    OCV_pack = N_S * OCV_cell(branch, z)
    discharge: P_term = (OCV - I*R0) * I     ->  I = (OCV - sqrt(OCV^2 - 4*R0*P)) / (2*R0)
    charge:    P_term = (OCV + I*R0) * I     ->  I = (-OCV + sqrt(OCV^2 + 4*R0*P)) / (2*R0)
    z  -= I*dt / (3600*Q_pack*eta_d)          (discharge)
    z  += eta_c * I*dt / (3600*Q_pack)        (charge)
    stored energy:  E -= OCV*I*dt/(3600*eta_d)  (discharge)    E += eta_c*OCV*I*dt/3600 (charge)
    loss:  I^2*R0 + OCV*I*(1/eta_d - 1)          (discharge)
           I^2*R0 + (1 - eta_c)*OCV*I            (charge)
so terminal energy = change in stored energy + loss, exactly (INVARIANTS D5).

Gates (INVARIANTS C1, C2), each recorded in ``limit_reason``:
    discharge: "current_limit" (N_P * CELL_I_MAX_DISCHARGE_A) or "soc_floor" (would cross
               BATT_SOC_MIN_FRAC within dt; SoC then lands exactly on the floor);
    charge:    "current_limit" (N_P * CELL_I_MAX_CHARGE_A) or "full" (would cross SoC 1).
The charger rule (C-12) is the UPS's limit; ``view()`` merges it with the battery's own.

Branch (B-5): "discharge" while discharging, "charge" while charging, unchanged at rest.
Reported energy (D27): E0 = z0 * N_S * N_P * C_cell * V_nom; only differences carry meaning.
"""

import math

from assets.base_asset import BatteryView, PowerStorage
from assets.ocv import OcvTable
from config import SECONDS_PER_HOUR as _S_PER_H


class LiIonPack(PowerStorage):
    def __init__(
        self,
        name: str,
        ocv: OcvTable,
        n_series: int,
        n_parallel: int,
        cell_capacity_ah: float,
        cell_v_nominal_v: float,
        cell_r0_ohm: float,
        cell_i_max_discharge_a: float,
        cell_i_max_charge_a: float,
        coulombic_eff_charge: float,
        coulombic_eff_discharge: float,
        soc_min_frac: float,
        initial_soc_frac: float,
        initial_branch: str,
    ) -> None:
        if n_series < 1 or n_parallel < 1:
            raise ValueError("pack needs at least one cell in series and in parallel")
        if not soc_min_frac <= initial_soc_frac <= 1.0:
            raise ValueError("initial SoC must be between the floor and 1")
        if not (0.0 < coulombic_eff_charge <= 1.0 and 0.0 < coulombic_eff_discharge <= 1.0):
            raise ValueError("coulombic efficiencies must be in (0, 1]")
        self._name = name
        self._ocv = ocv
        self._n_s = n_series
        self._q_ah = n_parallel * cell_capacity_ah
        self._r0 = n_series / n_parallel * cell_r0_ohm
        self._i_dis_max = n_parallel * cell_i_max_discharge_a
        self._i_chg_max = n_parallel * cell_i_max_charge_a
        self._eta_c = coulombic_eff_charge
        self._eta_d = coulombic_eff_discharge
        self._soc_min = soc_min_frac
        self._z = initial_soc_frac
        self._branch = initial_branch
        self._e_wh = initial_soc_frac * n_series * n_parallel * cell_capacity_ah * cell_v_nominal_v
        self.limit_reason = "none"
        self.last_current_a = 0.0
        self.last_terminal_v = self._pack_ocv(initial_branch)
        self.last_loss_w = 0.0

    # --- read-only state ---------------------------------------------------------------------
    @property
    def name(self) -> str:
        return self._name

    @property
    def state_of_charge(self) -> float:
        return self._z

    @property
    def branch(self) -> str:
        return self._branch

    @property
    def energy_wh(self) -> float:
        return self._e_wh

    @property
    def max_discharge_power_w(self) -> float:
        """Power at the discharge current limit now; 0 at or below the floor."""
        if self._z <= self._soc_min:
            return 0.0
        return self._p_discharge(self._i_dis_max)

    @property
    def max_charge_power_w(self) -> float:
        """Power at the charge current limit now; 0 when full."""
        if self._z >= 1.0:
            return 0.0
        return self._p_charge(self._i_chg_max)

    # --- limits for one tick -----------------------------------------------------------------
    def _i_discharge_limit(self, dt_s: float) -> tuple[float, str]:
        i_floor = (self._z - self._soc_min) * self._q_ah * _S_PER_H * self._eta_d / dt_s
        if i_floor <= self._i_dis_max:
            return max(i_floor, 0.0), "soc_floor"
        return self._i_dis_max, "current_limit"

    def _i_charge_limit(self, dt_s: float) -> tuple[float, str]:
        i_full = (1.0 - self._z) * self._q_ah * _S_PER_H / (self._eta_c * dt_s)
        if i_full <= self._i_chg_max:
            return max(i_full, 0.0), "full"
        return self._i_chg_max, "current_limit"

    def discharge_limit_w(self, dt_s: float) -> float:
        return self._p_discharge(self._i_discharge_limit(dt_s)[0])

    def charge_limit_w(self, dt_s: float) -> float:
        return self._p_charge(self._i_charge_limit(dt_s)[0])

    def view(self, dt_s: float, charger_limit_w: float) -> BatteryView:
        return BatteryView(
            soc_frac=self._z,
            max_charge_power_w=min(self.charge_limit_w(dt_s), charger_limit_w),
            max_discharge_power_w=self.discharge_limit_w(dt_s),
        )

    # --- actions -----------------------------------------------------------------------------
    def discharge(self, p_w: float, dt_s: float) -> float:
        self._check(p_w, dt_s)
        if p_w == 0.0:
            return self._rest()
        ocv = self._pack_ocv("discharge")
        i_lim, reason = self._i_discharge_limit(dt_s)
        i_req = self._i_for_discharge(p_w, ocv)
        if i_req <= i_lim:
            i, reason = i_req, "none"
        else:
            i = i_lim
        self._branch = "discharge"
        p_term = (ocv - i * self._r0) * i
        self._z = (
            self._soc_min
            if reason == "soc_floor"
            else (self._z - i * dt_s / (_S_PER_H * self._q_ah * self._eta_d))
        )
        stored_w = ocv * i / self._eta_d
        self._e_wh -= stored_w * dt_s / _S_PER_H
        self._record(i, ocv - i * self._r0, stored_w - p_term, reason)
        return p_term

    def charge(self, p_w: float, dt_s: float) -> float:
        self._check(p_w, dt_s)
        if p_w == 0.0:
            return self._rest()
        ocv = self._pack_ocv("charge")
        i_lim, reason = self._i_charge_limit(dt_s)
        i_req = (-ocv + math.sqrt(ocv * ocv + 4.0 * self._r0 * p_w)) / (2.0 * self._r0)
        if i_req <= i_lim:
            i, reason = i_req, "none"
        else:
            i = i_lim
        self._branch = "charge"
        p_term = (ocv + i * self._r0) * i
        self._z = (
            1.0
            if reason == "full"
            else (self._z + self._eta_c * i * dt_s / (_S_PER_H * self._q_ah))
        )
        stored_w = self._eta_c * ocv * i
        self._e_wh += stored_w * dt_s / _S_PER_H
        self._record(i, ocv + i * self._r0, p_term - stored_w, reason)
        return p_term

    # --- helpers -----------------------------------------------------------------------------
    def _pack_ocv(self, branch: str) -> float:
        return self._n_s * self._ocv.ocv_v(branch, self._z)

    def _p_discharge(self, i: float) -> float:
        return (self._pack_ocv("discharge") - i * self._r0) * i

    def _p_charge(self, i: float) -> float:
        return (self._pack_ocv("charge") + i * self._r0) * i

    def _i_for_discharge(self, p_w: float, ocv: float) -> float:
        disc = ocv * ocv - 4.0 * self._r0 * p_w
        if disc < 0.0:
            return math.inf  # beyond the pack's maximum power transfer; the gate decides
        return (ocv - math.sqrt(disc)) / (2.0 * self._r0)

    def _rest(self) -> float:
        self._record(0.0, self._pack_ocv(self._branch), 0.0, "none")
        return 0.0

    def _record(self, i: float, v: float, loss_w: float, reason: str) -> None:
        self.last_current_a = i
        self.last_terminal_v = v
        self.last_loss_w = loss_w
        self.limit_reason = reason

    @staticmethod
    def _check(p_w: float, dt_s: float) -> None:
        if math.isnan(p_w) or p_w < 0.0:
            raise ValueError(f"power must be >= 0, got {p_w}")
        if not (math.isfinite(dt_s) and dt_s > 0.0):
            raise ValueError(f"dt_s must be positive and finite, got {dt_s}")
