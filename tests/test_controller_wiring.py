"""M7 wiring: Troy's cooling controller moves the CRAH setpoint inside the engine.

Plumbing only: off by default, the setpoint stays inside the controller's limits, the inlet
tracks the target on average, the electrical physics is unchanged. How well it controls is a
measurement (results/m7_controller).
"""

import dataclasses

import pytest

import config as c
import scenarios
from engine import Engine
from output.sinks import ListSink

DT_S = 60.0
DAY_S = 86_400.0


def _day2(controller: bool) -> list[dict]:
    sink = ListSink()
    sc = scenarios.build_m5_room(cooling=True, controller=controller)
    scenarios.run(sc, 1, DT_S, 2 * DAY_S, sink)
    return [r for r in sink.records if r["t_s"] >= DAY_S]


def test_off_by_default_setpoint_is_fixed() -> None:
    day = _day2(False)
    assert len({r["cooling_setpoint_c"] for r in day}) == 1


def test_on_setpoint_moves_inside_limits_and_inlet_tracks_target() -> None:
    day = _day2(True)
    sps = [r["cooling_setpoint_c"] for r in day]
    assert len(set(sps)) > 1
    assert all(c.COOLING_SETPOINT_MIN_C <= s <= c.COOLING_SETPOINT_MAX_C for s in sps)
    mean_inlet = sum(r["inlet_c"] for r in day) / len(day)
    assert mean_inlet == pytest.approx(c.COOLING_TARGET_INLET_C, abs=0.5)


def test_controller_does_not_change_the_electrical_physics() -> None:
    plain, ctl = _day2(False), _day2(True)
    room = {"cooling_setpoint_c", "q_removed_w", "inlet_c", "return_c"}
    for a, b in zip(plain, ctl, strict=True):
        assert {k: v for k, v in a.items() if k not in room} == {
            k: v for k, v in b.items() if k not in room
        }


def test_controller_needs_cooling() -> None:
    with pytest.raises(ValueError):
        scenarios.build_m5_room(controller=True)
    sc = scenarios.build_m5_room(cooling=True, controller=True)
    with pytest.raises(ValueError):
        Engine(dataclasses.replace(sc, cooling=None, supply_setpoint_c=None), 1)
