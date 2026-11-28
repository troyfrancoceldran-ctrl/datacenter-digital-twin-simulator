"""Tests for Troy's model/thermal.py, written from its spec header before it exists.

Every test calls the model through needs(), so all of them SKIP until Troy implements it.
Numbering follows the CONTRACT in the file header. Heat loads and temperatures here are
synthetic test inputs, not claims; m_dot*c_p comes from config (CRAH airflow and air cp).
"""

import dataclasses
import math

import pytest

import config as c
from model.thermal import ThermalState, initial_state, step
from tests.spec_first import needs

MCP_W_PER_K = c.AIR_DENSITY_KG_M3 * c.CRAH_RATED_AIRFLOW_M3_S * c.AIR_CP_J_PER_KG_K
SUPPLY_C = 18.0
DTS_S = (1.0, 10.0, 60.0)
HEATS_W = (0.0, 5_000.0, 14_000.0)


def _start(temp_c: float = 22.0) -> ThermalState:
    return needs(initial_state, temp_c)


# --- 1. energy balance -------------------------------------------------------------------------


@pytest.mark.parametrize("dt", DTS_S)
@pytest.mark.parametrize("heat", HEATS_W)
@pytest.mark.parametrize("removed", (0.0, 8_000.0, 25_000.0))
def test_1_energy_balance_every_step(dt: float, heat: float, removed: float) -> None:
    s = _start()
    for _ in range(20):
        new = needs(step, s, heat, removed, dt)
        expected = (heat - removed) * dt
        assert new.stored_heat_j - s.stored_heat_j == pytest.approx(expected, rel=1e-9, abs=1e-6)
        s = new


# --- 2. direction ------------------------------------------------------------------------------


@pytest.mark.parametrize("dt", DTS_S)
def test_2_more_heat_never_cooler(dt: float) -> None:
    lo, hi = _start(), _start()
    for _ in range(50):
        lo, hi = needs(step, lo, 5_000.0, 6_000.0, dt), needs(step, hi, 9_000.0, 6_000.0, dt)
        assert hi.inlet_c >= lo.inlet_c
        assert hi.return_c >= lo.return_c


@pytest.mark.parametrize(
    ("heat", "removed", "sign"), [(9_000.0, 4_000.0, 1), (2_000.0, 7_000.0, -1)]
)
def test_2_stored_heat_follows_net_heat(heat: float, removed: float, sign: int) -> None:
    s = _start()
    new = needs(step, s, heat, removed, 10.0)
    assert sign * (new.stored_heat_j - s.stored_heat_j) > 0


# --- 3. closed loop with the one-tick lag (trap 1) ---------------------------------------------


@pytest.mark.parametrize("dt", DTS_S)
@pytest.mark.parametrize("heat", (5_000.0, 14_000.0))
def test_3_closed_loop_settles_at_the_energy_balance(dt: float, heat: float) -> None:
    target = SUPPLY_C + heat / MCP_W_PER_K
    s = _start(SUPPLY_C)
    first_err = abs(s.return_c - target)
    peak_late_err = 0.0
    n = round(24 * c.SECONDS_PER_HOUR / dt)
    for k in range(n):
        q = max(0.0, MCP_W_PER_K * (s.return_c - SUPPLY_C))  # previous tick's return: the lag
        s = needs(step, s, heat, q, dt)
        assert math.isfinite(s.return_c), f"blew up at tick {k}"
        if k > n // 2:
            peak_late_err = max(peak_late_err, abs(s.return_c - target))
    assert abs(s.return_c - target) < 0.01
    assert peak_late_err <= first_err  # no growing oscillation in the second half


# --- 4. initial state --------------------------------------------------------------------------


@pytest.mark.parametrize("temp", (15.0, 22.0, 32.0))
def test_4_initial_state_is_uniform(temp: float) -> None:
    s = _start(temp)
    assert s.inlet_c == pytest.approx(temp)
    assert s.return_c == pytest.approx(temp)


# --- 5. pure and deterministic -----------------------------------------------------------------


def test_5_pure_same_inputs_same_result_input_unchanged() -> None:
    s = _start()
    before = dataclasses.replace(s)
    a, b = needs(step, s, 9_000.0, 6_000.0, 10.0), needs(step, s, 9_000.0, 6_000.0, 10.0)
    assert a == b
    assert s == before
    assert a is not s


# --- 6. invalid inputs -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("heat", "removed", "dt"),
    [(-1.0, 0.0, 1.0), (0.0, -1.0, 1.0), (math.nan, 0.0, 1.0), (0.0, math.inf, 1.0),
     (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, math.nan)],
)  # fmt: skip
def test_6_invalid_inputs_raise(heat: float, removed: float, dt: float) -> None:
    s = _start()
    with pytest.raises(ValueError):
        needs(step, s, heat, removed, dt)


def test_6_invalid_initial_temperature_raises() -> None:
    with pytest.raises(ValueError):
        needs(initial_state, math.nan)
