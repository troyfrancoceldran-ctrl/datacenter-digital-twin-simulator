"""Li-ion pack (SPEC §4.4, D24, D27, D28): INVARIANTS C1, C2, E1 and per-tick energy closure."""

import math

import pytest

import config as c
import scenarios
from assets.battery import LiIonPack

N_P = 6  # a test pack size only; the scenario's N_P comes from sizing.py (D26)
DT_S = 1.0


def _pack(soc: float = c.BATT_INITIAL_SOC_FRAC, r0_factor: float = 1.0) -> LiIonPack:
    return scenarios.battery_pack(n_parallel=N_P, initial_soc_frac=soc, r0_factor=r0_factor)


def _q_pack_ah() -> float:
    return N_P * c.CELL_CAPACITY_AH


def _r_pack() -> float:
    return c.BATT_N_SERIES / N_P * c.CELL_R0_OHM


# --- Initial state and E1 ------------------------------------------------------------------------


def test_initial_state_from_config() -> None:
    p = _pack()
    assert p.state_of_charge == c.BATT_INITIAL_SOC_FRAC
    assert p.branch == "charge"
    e0 = c.BATT_INITIAL_SOC_FRAC * c.BATT_N_SERIES * N_P * c.CELL_CAPACITY_AH * c.CELL_V_NOMINAL_V
    assert p.energy_wh == pytest.approx(e0)


def test_e1_soc_stays_in_bounds_while_draining_and_refilling() -> None:
    p = _pack()
    for _ in range(4000):
        p.discharge(p.discharge_limit_w(DT_S), DT_S)
        assert c.BATT_SOC_MIN_FRAC <= p.state_of_charge <= 1.0
    for _ in range(8000):
        p.charge(p.charge_limit_w(DT_S), DT_S)
        assert c.BATT_SOC_MIN_FRAC <= p.state_of_charge <= 1.0


# --- C1, C2: gates, not clamps -------------------------------------------------------------------


def test_c1_at_floor_delivers_zero_because_of_soc_floor() -> None:
    p = _pack(soc=c.BATT_SOC_MIN_FRAC)
    assert p.max_discharge_power_w == 0.0
    assert p.discharge(5_000.0, DT_S) == 0.0
    assert p.limit_reason == "soc_floor"


def test_c1_reaching_the_floor_lands_exactly_on_it() -> None:
    p = _pack(soc=c.BATT_SOC_MIN_FRAC + 1e-4)
    p.discharge(1e9, DT_S)
    assert p.limit_reason == "soc_floor"
    assert p.state_of_charge == c.BATT_SOC_MIN_FRAC


def test_c2_large_charge_request_is_cut_by_cell_current() -> None:
    p = _pack(soc=0.5)
    absorbed = p.charge(1e9, DT_S)
    assert p.limit_reason == "current_limit"
    i_max = N_P * c.CELL_I_MAX_CHARGE_A
    ocv = c.BATT_N_SERIES * scenarios.ocv_table().ocv_v("charge", 0.5)
    assert absorbed == pytest.approx((ocv + i_max * _r_pack()) * i_max, rel=1e-12)


def test_c2_full_battery_absorbs_zero_because_full() -> None:
    p = _pack(soc=1.0)
    assert p.charge(5_000.0, DT_S) == 0.0
    assert p.limit_reason == "full"


def test_discharge_current_limit_gate() -> None:
    p = _pack(soc=0.8)
    p.discharge(1e9, DT_S)
    assert p.limit_reason == "current_limit"


def test_request_within_limits_is_met_exactly() -> None:
    p = _pack(soc=0.8)
    assert p.discharge(10_000.0, DT_S) == pytest.approx(10_000.0, rel=1e-12)
    assert p.limit_reason == "none"


# --- Terminal voltage, branches and energy -------------------------------------------------------


def test_terminal_voltage_is_ocv_minus_i_r0_on_discharge() -> None:
    p = _pack(soc=0.6)
    ocv = c.BATT_N_SERIES * scenarios.ocv_table().ocv_v("discharge", 0.6)
    p.discharge(12_000.0, DT_S)
    i = p.last_current_a
    assert i > 0
    assert p.last_terminal_v == pytest.approx(ocv - i * _r_pack(), rel=1e-12)
    assert p.last_terminal_v * i == pytest.approx(12_000.0, rel=1e-12)


def test_branch_follows_current_and_holds_at_rest() -> None:
    p = _pack(soc=0.6)
    p.discharge(1_000.0, DT_S)
    assert p.branch == "discharge"
    p.discharge(0.0, DT_S)
    assert p.branch == "discharge"
    p.charge(1_000.0, DT_S)
    assert p.branch == "charge"
    p.charge(0.0, DT_S)
    assert p.branch == "charge"


@pytest.mark.parametrize("r0_factor", c.CELL_R0_SENSITIVITY_FACTORS)
@pytest.mark.parametrize("direction", ["charge", "discharge"])
def test_energy_closes_every_tick(direction: str, r0_factor: float) -> None:
    p = _pack(soc=0.6, r0_factor=r0_factor)
    for _ in range(50):
        e_before = p.energy_wh
        if direction == "charge":
            terminal_w = p.charge(4_000.0, DT_S)
            stored_change_wh = p.energy_wh - e_before
            assert terminal_w * DT_S / 3600 == pytest.approx(
                stored_change_wh + p.last_loss_w * DT_S / 3600, rel=1e-12
            )
        else:
            terminal_w = p.discharge(15_000.0, DT_S)
            stored_change_wh = e_before - p.energy_wh
            assert stored_change_wh == pytest.approx(
                (terminal_w + p.last_loss_w) * DT_S / 3600, rel=1e-12
            )
        assert p.last_loss_w > 0


def test_soc_follows_coulomb_counting() -> None:
    p = _pack(soc=0.6)
    p.discharge(15_000.0, DT_S)
    expected = 0.6 - p.last_current_a * DT_S / 3600 / _q_pack_ah() / c.BATT_COULOMBIC_EFF_DISCHARGE
    assert p.state_of_charge == pytest.approx(expected, rel=1e-12)
    soc = p.state_of_charge
    p.charge(4_000.0, DT_S)
    expected = soc + c.BATT_COULOMBIC_EFF_CHARGE * p.last_current_a * DT_S / 3600 / _q_pack_ah()
    assert p.state_of_charge == pytest.approx(expected, rel=1e-12)


def test_doubling_r0_raises_losses() -> None:
    a, b = _pack(soc=0.6, r0_factor=1.0), _pack(soc=0.6, r0_factor=2.0)
    a.discharge(15_000.0, DT_S)
    b.discharge(15_000.0, DT_S)
    assert b.last_loss_w > a.last_loss_w


def test_view_merges_charger_limit_and_own_limits() -> None:
    p = _pack(soc=0.5)
    own = p.charge_limit_w(DT_S)
    assert p.view(DT_S, charger_limit_w=own / 2).max_charge_power_w == own / 2
    assert p.view(DT_S, charger_limit_w=own * 2).max_charge_power_w == own
    v = p.view(DT_S, charger_limit_w=math.inf)
    assert v.soc_frac == p.state_of_charge
    assert v.max_discharge_power_w == p.discharge_limit_w(DT_S)


@pytest.mark.parametrize("bad", [-1.0, math.nan])
def test_negative_or_nan_power_raises(bad: float) -> None:
    with pytest.raises(ValueError):
        _pack(soc=0.5).discharge(bad, DT_S)
    with pytest.raises(ValueError):
        _pack(soc=0.5).charge(bad, DT_S)
