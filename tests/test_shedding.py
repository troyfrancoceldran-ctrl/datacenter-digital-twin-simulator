"""M5c shedding (SPEC §6): the tier controller on its own, then wired into an outage run.

Thresholds come from config; SoC values and times here are synthetic test inputs.
"""

import math

import pytest

import config as c
import scenarios
import schema
from control.base import ShedObservation
from engine import Engine
from output.sinks import ListSink
from tests.names import RACK_TAGS, RACK_TIER

TIERS = ("AUXILIARY", "NON_CRITICAL", "CRITICAL")  # least important first, as the engine sends
CTL = scenarios.tier_shedding()


def _obs(soc: float, grid: bool, levels: dict[str, str] | None = None, t: float = 1e6,
         last: float = -math.inf) -> ShedObservation:  # fmt: skip
    lv = {t_: "on" for t_ in TIERS} | (levels or {})
    return ShedObservation(t, grid, soc, tuple((t_, lv[t_]) for t_ in TIERS), last)


def _settle(soc: float, grid: bool, levels: dict[str, str] | None = None) -> dict[str, str]:
    """Apply decide() until nothing changes (one change per call, dwell already passed)."""
    lv = {t_: "on" for t_ in TIERS} | (levels or {})
    for _ in range(10):
        new = CTL.decide(_obs(soc, grid, lv))
        if new == lv:
            return lv
        lv = new
    raise AssertionError("did not settle")


# --- the controller ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("soc", "aux", "noncrit"),
    [(0.95, "on", "on"), (0.59, "shed", "on"), (0.44, "shed", "capped"), (0.29, "shed", "shed")],
)
def test_grid_out_thresholds(soc: float, aux: str, noncrit: str) -> None:
    lv = _settle(soc, grid=False)
    assert (lv["AUXILIARY"], lv["NON_CRITICAL"], lv["CRITICAL"]) == (aux, noncrit, "on")


def test_critical_is_never_touched() -> None:
    for soc in (0.0, 0.01, 0.5):
        assert _settle(soc, grid=False)["CRITICAL"] == "on"


def test_no_restore_while_the_grid_is_out() -> None:
    lv = _settle(0.99, False, {"AUXILIARY": "shed", "NON_CRITICAL": "shed"})
    assert lv["AUXILIARY"] == lv["NON_CRITICAL"] == "shed"


@pytest.mark.parametrize(
    ("soc", "aux", "noncrit"),
    [
        (c.SHED_NONCRIT_SOC_FRAC + c.RESTORE_MARGIN_FRAC - 0.01, "shed", "shed"),
        (c.SHED_NONCRIT_SOC_FRAC + c.RESTORE_MARGIN_FRAC, "shed", "capped"),
        (c.CAP_NONCRIT_SOC_FRAC + c.RESTORE_MARGIN_FRAC, "shed", "on"),
        (c.SHED_AUX_SOC_FRAC + c.RESTORE_MARGIN_FRAC, "on", "on"),
    ],
)
def test_restore_needs_grid_and_margin(soc: float, aux: str, noncrit: str) -> None:
    lv = _settle(soc, True, {"AUXILIARY": "shed", "NON_CRITICAL": "shed"})
    assert (lv["AUXILIARY"], lv["NON_CRITICAL"]) == (aux, noncrit)


def test_one_change_per_decision_and_dwell_in_seconds() -> None:
    first = CTL.decide(_obs(0.10, False))
    assert sum(v != "on" for v in first.values()) == 1
    lv = {t_: first[t_] for t_ in TIERS}
    blocked = CTL.decide(_obs(0.10, False, lv, t=100.0, last=100.0 - c.SHED_DWELL_S / 2))
    assert blocked == lv
    allowed = CTL.decide(_obs(0.10, False, lv, t=100.0, last=100.0 - c.SHED_DWELL_S))
    assert allowed != lv


def test_pure_and_invalid_inputs() -> None:
    o = _obs(0.40, False)
    assert CTL.decide(o) == CTL.decide(o)
    with pytest.raises(ValueError):
        CTL.decide(_obs(math.nan, False))
    with pytest.raises(ValueError):
        CTL.decide(_obs(0.5, False, {"AUXILIARY": "off"}))


# --- wired into the outage run -----------------------------------------------------------------


def _outage(shedding: bool) -> list[dict]:
    sink = ListSink()
    sc = scenarios.build_m5_room(outages=((c.OUTAGE_START_S, c.OUTAGE_END_S),), shedding=shedding)
    scenarios.run(sc, 1, 10.0, c.OUTAGE_RUN_S, sink)
    return sink.records


def test_off_by_default_no_shed_keys() -> None:
    keys = Engine(scenarios.build_m5_room(), 1).record_keys()
    assert not any(k.endswith((":shed", ":cap_w")) for k in keys)


def test_outage_run_accounts_for_every_watt_and_spares_critical_racks() -> None:
    for r in _outage(True):
        assert r["p_it_demand_w"] == pytest.approx(
            r["p_it_served_w"] + r["p_shed_w"] + r["p_unserved_w"], abs=1e-6
        )
        assert r["p_shed_w"] >= 0.0 and r["p_unserved_w"] >= -1e-9
        for t in RACK_TAGS:
            if RACK_TIER[t] == "CRITICAL":
                assert not r[schema.rack_key(t, "shed")] and r[schema.rack_key(t, "cap_w")] == 0.0


def test_auxiliary_goes_before_non_critical() -> None:
    recs = _outage(True)

    def first(tier: str) -> float:
        return float(next(
            r["t_s"] for r in recs
            if any(r[schema.rack_key(t, "shed")] or r[schema.rack_key(t, "cap_w")] > 0
                   for t in RACK_TAGS if RACK_TIER[t] == tier)
        ))  # fmt: skip

    assert first("AUXILIARY") < first("NON_CRITICAL")


def test_shedding_keeps_critical_racks_powered_longer() -> None:
    def critical_off(recs: list[dict]) -> float:
        crit = [t for t in RACK_TAGS if RACK_TIER[t] == "CRITICAL"]
        off = (r for r in recs if not r["grid_available"])
        return float(
            next(
                r["t_s"] for r in off if all(r[schema.rack_key(t, "p_served_w")] == 0 for t in crit)
            )
        )

    assert critical_off(_outage(True)) > critical_off(_outage(False))


def test_bus_refuses_actions_without_shedding() -> None:
    e = Engine(scenarios.build_m5_room(), 1)
    with pytest.raises(ValueError):
        e._bus.step(0, 0.0, 10.0, {"RACK-CA2": "shed"})


def test_p_shed_is_a_float_even_without_shedding() -> None:
    # sum() of nothing is the int 0, which would write "0" instead of "0.0" to the raw JSONL
    rec = Engine(scenarios.build_m5_room(), 1).step(10.0)
    assert isinstance(rec["p_shed_w"], float)
