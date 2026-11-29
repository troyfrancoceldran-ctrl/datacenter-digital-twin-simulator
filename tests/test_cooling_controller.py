"""Tests for Troy's control/cooling.py, written from its spec header before it exists.

Every test calls the controller through needs(), so all of them SKIP until Troy implements it.
Numbering follows the CONTRACT in the file header. Temperatures and heat loads are synthetic
test inputs except the night and design-peak heats, which come from the simulation's own sizing.
"""

import math

import pytest

import config as c
import scenarios
import sizing
from control.base import Observation
from control.cooling import CoolingController
from model import thermal
from tests.spec_first import needs

NIGHT_HEAT_W = 8_500.0  # about the room heat at the 02:00 low (results/m6_room_outage)
PEAK_HEAT_W = sizing.peak_ups_output_w(scenarios.racks(), scenarios.floor_pdu())


def _ctl() -> CoolingController:
    return needs(CoolingController)


def _obs(
    inlet: float = 22.0, setpoint: float = 15.0, grid: bool = True, heat: float = 9_000.0
) -> Observation:
    return Observation(
        t_s=0.0, grid_available=grid, inlet_c=inlet, return_c=inlet, setpoint_c=setpoint,
        it_heat_w=heat,
    )  # fmt: skip


INLETS = (10.0, 18.0, 22.0, 27.0, 35.0, 60.0)
SETPOINTS = (5.0, 13.6, 20.0, 30.0)


# --- 1. pure -----------------------------------------------------------------------------------


def test_1_pure_same_observation_same_setpoint() -> None:
    ctl, o = _ctl(), _obs()
    first = needs(ctl.setpoint, o)
    assert all(needs(ctl.setpoint, o) == first for _ in range(5))


# --- 2. bounded --------------------------------------------------------------------------------


@pytest.mark.parametrize("grid", (True, False))
@pytest.mark.parametrize("inlet", INLETS)
@pytest.mark.parametrize("prev", SETPOINTS)
def test_2_setpoint_always_inside_limits(grid: bool, inlet: float, prev: float) -> None:
    ctl = _ctl()
    lo, hi = needs(ctl.limits)
    assert math.isfinite(lo) and math.isfinite(hi) and lo < hi
    assert lo <= needs(ctl.setpoint, _obs(inlet, prev, grid)) <= hi


def test_2_no_wind_up_during_a_long_outage() -> None:
    ctl = _ctl()
    lo, hi = needs(ctl.limits)
    sp = (lo + hi) / 2
    for k in range(3600):  # an hour at 1 s with the room getting hotter and hotter
        sp = needs(ctl.setpoint, _obs(inlet=25.0 + 0.01 * k, setpoint=sp, grid=False))
        assert lo <= sp <= hi


# --- 3. direction ------------------------------------------------------------------------------


@pytest.mark.parametrize("prev", SETPOINTS)
def test_3_hotter_inlet_never_raises_the_setpoint(prev: float) -> None:
    ctl = _ctl()
    sps = [needs(ctl.setpoint, _obs(inlet, prev)) for inlet in INLETS]
    assert all(b <= a for a, b in zip(sps, sps[1:], strict=False))


# --- 4. closed loop ----------------------------------------------------------------------------


@pytest.mark.parametrize("start", ("lo", "hi"))
@pytest.mark.parametrize("heat", (NIGHT_HEAT_W, PEAK_HEAT_W))
@pytest.mark.parametrize("dt", (10.0, 60.0))
def test_4_closed_loop_inlet_settles_in_the_ashrae_envelope(
    start: str, heat: float, dt: float
) -> None:
    # Start from the worst setpoint (each limit) so the controller has to act, then require the
    # inlet inside 18-27 degC and steady (under 0.5 K swing) over the last simulated hour.
    ctl = _ctl()
    crah = scenarios.cooling_unit()
    lo, hi = needs(ctl.limits)
    sp = lo if start == "lo" else hi
    room = needs(thermal.initial_state, sp + heat / crah.m_dot_cp_w_per_k)
    n = round(6 * c.SECONDS_PER_HOUR / dt)
    last_hour: list[float] = []
    for k in range(n):
        obs = Observation(k * dt, True, room.inlet_c, room.return_c, sp, heat)
        sp = needs(ctl.setpoint, obs)
        q, _ = crah.operate(sp, room.return_c, True, k * dt)
        room = needs(thermal.step, room, heat, q, dt)
        assert math.isfinite(room.inlet_c), f"blew up at tick {k}"
        if k * dt >= 5 * c.SECONDS_PER_HOUR:
            last_hour.append(room.inlet_c)
    tol = 1e-9  # the fixed baseline is designed to land exactly on 27 degC at the design peak
    assert all(
        c.INLET_RECOMMENDED_MIN_C - tol <= t <= c.INLET_RECOMMENDED_MAX_C + tol for t in last_hour
    )
    assert max(last_hour) - min(last_hour) < 0.5


# --- 5. invalid observation --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("inlet", "setpoint", "heat"),
    [(math.nan, 15.0, 9e3), (math.inf, 15.0, 9e3), (22.0, math.nan, 9e3), (22.0, 15.0, math.nan)],
)
def test_5_invalid_observation_raises(inlet: float, setpoint: float, heat: float) -> None:
    with pytest.raises(ValueError):
        needs(_ctl().setpoint, _obs(inlet, setpoint, True, heat))
