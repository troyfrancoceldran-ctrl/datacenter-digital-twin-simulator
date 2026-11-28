"""M6 wiring: CRAH and Troy's room thermal model inside the engine (SPEC §5 steps 5-6).

Checks the plumbing only (keys, lag, power path, energy into the room), not how warm the room
gets: that is a measurement, reported from results/.
"""

import dataclasses

import pytest

import config as c
import scenarios
import schema
import sizing
from engine import Engine
from output.sinks import ListSink

DT_S = 10.0
OUTAGE = ((c.OUTAGE_START_S, c.OUTAGE_END_S),)
MCP = c.AIR_DENSITY_KG_M3 * c.CRAH_RATED_AIRFLOW_M3_S * c.AIR_CP_J_PER_KG_K


def _run(cooling: bool, duration_s: float = c.OUTAGE_START_S + 120.0) -> list[dict]:
    sink = ListSink()
    scenarios.run(
        scenarios.build_m5_room(outages=OUTAGE, cooling=cooling), 1, DT_S, duration_s, sink
    )
    return sink.records


def test_off_by_default_no_room_keys() -> None:
    keys = Engine(scenarios.build_m5_room(), 1).record_keys()
    assert not set(schema.COOLING_KEYS + schema.THERMAL_KEYS) & set(keys)


def test_setpoint_is_derived_from_ashrae_max_and_design_peak() -> None:
    rs, pdu = scenarios.racks(), scenarios.floor_pdu()
    expected = c.INLET_RECOMMENDED_MAX_C - sizing.peak_ups_output_w(rs, pdu) / MCP
    assert sizing.supply_setpoint_c(rs, pdu) == pytest.approx(expected)
    assert _run(True, 60.0)[0]["cooling_setpoint_c"] == pytest.approx(expected)


def test_room_keys_every_tick_and_electrical_physics_unchanged() -> None:
    plain, cooled = _run(False), _run(True)
    keys = set(schema.COOLING_KEYS + schema.THERMAL_KEYS)
    for a, b in zip(plain, cooled, strict=True):
        assert keys <= set(b)
        assert {k: b[k] for k in a} == a


def test_grid_up_room_settles_at_the_energy_balance() -> None:
    r = next(x for x in reversed(_run(True)) if x["grid_available"])
    heat = r["p_it_served_w"] + r["p_xfmr_loss_w"] + r["p_pdu_loss_w"]
    assert r["return_c"] == pytest.approx(r["cooling_setpoint_c"] + heat / MCP, abs=0.05)
    assert r["p_cooling_w"] == c.CRAH_FAN_RATED_W


def test_outage_stops_cooling_power_and_the_room_warms() -> None:
    recs = _run(True)
    out = [r for r in recs if not r["grid_available"]]
    assert out and all(r["p_cooling_w"] == 0.0 for r in out)
    assert out[-1]["q_removed_w"] < out[0]["q_removed_w"]  # coast-down
    assert out[-1]["inlet_c"] > out[0]["inlet_c"]


def test_cooling_without_setpoint_raises() -> None:
    sc = scenarios.build_m5_room(cooling=True)
    with pytest.raises(ValueError):
        Engine(dataclasses.replace(sc, supply_setpoint_c=None), 1)
