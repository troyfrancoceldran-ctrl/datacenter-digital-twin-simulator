"""CRAH cooling unit (SPEC §4.6, D20): heat removal, capacity limit, fan power, coast-down.

Temperatures, times and the synthetic restart delay are test inputs, not claims.
"""

import math

import pytest

import config as c
import scenarios
from assets.cooling_unit import CoolingUnit

MCP = c.CRAH_RATED_AIRFLOW_M3_S * c.AIR_DENSITY_KG_M3 * c.AIR_CP_J_PER_KG_K
SET_C = 18.0


def _unit(tau: float = c.CRAH_COAST_TAU_S, delay: float = 0.0) -> CoolingUnit:
    return CoolingUnit(
        "CRAH-T", c.CRAH_RATED_AIRFLOW_M3_S, c.AIR_DENSITY_KG_M3, c.AIR_CP_J_PER_KG_K,
        c.CRAH_SENSIBLE_CAPACITY_W, c.CRAH_FAN_RATED_W, tau, delay,
    )  # fmt: skip


def test_scenario_unit_uses_config_and_sld_tag() -> None:
    u = scenarios.cooling_unit()
    assert u.name == "CRAH-1"
    assert u.m_dot_cp_w_per_k == pytest.approx(MCP)


@pytest.mark.parametrize("ret", (18.0, 20.0, 24.0, 30.0))
def test_powered_heat_removal_is_m_cp_dt_below_capacity(ret: float) -> None:
    q, p = _unit().operate(SET_C, ret, True, 0.0)
    assert q == pytest.approx(min(MCP * (ret - SET_C), c.CRAH_SENSIBLE_CAPACITY_W))
    assert p == c.CRAH_FAN_RATED_W


def test_capacity_limit() -> None:
    q, _ = _unit().operate(SET_C, SET_C + 100.0, True, 0.0)
    assert q == c.CRAH_SENSIBLE_CAPACITY_W


def test_no_heating_when_return_is_colder_than_setpoint() -> None:
    assert _unit().operate(SET_C, SET_C - 3.0, True, 0.0)[0] == 0.0


def test_coast_down_decays_with_tau_and_draws_no_power() -> None:
    u = _unit(tau=10.0)
    q0, _ = u.operate(SET_C, 24.0, True, 0.0)
    q_loss, p = u.operate(SET_C, 24.0, False, 100.0)
    assert (q_loss, p) == (pytest.approx(q0), 0.0)
    q_tau, _ = u.operate(SET_C, 24.0, False, 110.0)
    assert q_tau == pytest.approx(q0 / math.e)
    q_late, _ = u.operate(SET_C, 30.0, False, 200.0)
    assert q_late == pytest.approx(q0 * math.exp(-10.0))  # return temperature no longer matters


def test_tau_zero_stops_at_once() -> None:
    u = _unit(tau=0.0)
    u.operate(SET_C, 24.0, True, 0.0)
    assert u.operate(SET_C, 24.0, False, 10.0) == (0.0, 0.0)


@pytest.mark.parametrize("tau", c.CRAH_COAST_TAU_SENSITIVITY_S)
def test_sensitivity_taus_are_accepted(tau: float) -> None:
    u = scenarios.cooling_unit(coast_tau_s=tau)
    u.operate(SET_C, 24.0, True, 0.0)
    assert u.operate(SET_C, 24.0, False, 1.0)[1] == 0.0


def test_power_return_resumes_at_once_with_no_delay() -> None:
    u = _unit()
    u.operate(SET_C, 24.0, True, 0.0)
    u.operate(SET_C, 24.0, False, 10.0)
    q, p = u.operate(SET_C, 26.0, True, 20.0)
    assert q == pytest.approx(MCP * 8.0)
    assert p == c.CRAH_FAN_RATED_W


def test_restart_delay_keeps_coasting_then_resumes() -> None:
    u = _unit(tau=10.0, delay=30.0)
    q0, _ = u.operate(SET_C, 24.0, True, 0.0)
    u.operate(SET_C, 24.0, False, 100.0)
    q, p = u.operate(SET_C, 24.0, True, 110.0)  # power back, still inside the delay
    assert (q, p) == (pytest.approx(q0 / math.e), 0.0)
    q, p = u.operate(SET_C, 24.0, True, 140.0)  # delay over
    assert (q, p) == (pytest.approx(q0), c.CRAH_FAN_RATED_W)


def test_second_outage_coasts_from_the_latest_running_q() -> None:
    u = _unit(tau=10.0)
    u.operate(SET_C, 24.0, True, 0.0)
    u.operate(SET_C, 24.0, False, 10.0)
    q1, _ = u.operate(SET_C, 20.0, True, 20.0)
    assert u.operate(SET_C, 20.0, False, 30.0)[0] == pytest.approx(q1)


@pytest.mark.parametrize(
    ("setpoint", "ret", "t"), [(math.nan, 24.0, 0.0), (18.0, math.inf, 0.0), (18.0, 24.0, math.nan)]
)
def test_invalid_inputs_raise(setpoint: float, ret: float, t: float) -> None:
    with pytest.raises(ValueError):
        _unit().operate(setpoint, ret, True, t)


@pytest.mark.parametrize(
    "bad", ({"airflow": 0.0}, {"capacity": -1.0}, {"fan": -1.0}, {"tau": -1.0})
)
def test_invalid_settings_raise(bad: dict[str, float]) -> None:
    a = {"airflow": 1.0, "capacity": 1e4, "fan": 100.0, "tau": 10.0} | bad
    with pytest.raises(ValueError):
        CoolingUnit("X", a["airflow"], 1.2, 1006.0, a["capacity"], a["fan"], a["tau"], 0.0)
