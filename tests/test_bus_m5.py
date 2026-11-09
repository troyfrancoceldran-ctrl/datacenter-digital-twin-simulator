"""M5 room: grid -> UPS (rectifier, DC link, battery, inverter) -> floor PDU -> racks.

INVARIANTS D2, D3, D4, D5, E1, E2, E4 and the rack-drop rule (D29), on every tick of full runs at
two step sizes. These runs call Troy's ups_dispatch, so they SKIP until it is implemented.
"""

import math

import pytest

import config as c
import scenarios
from schema import BRANCHES, rack_key
from tests.names import RACK_TAGS, RACK_TIER

Run = tuple[float, tuple[dict, ...]]
WH_PER_WS = 1 / 3600


def _close(a: float, b: float, rel: float = 1e-9) -> bool:
    return math.isclose(a, b, rel_tol=rel, abs_tol=1e-6)


def _pack_nominal_wh() -> float:
    n_p = scenarios.n_parallel()
    return c.BATT_N_SERIES * n_p * c.CELL_CAPACITY_AH * c.CELL_V_NOMINAL_V


def _e0_wh() -> float:
    return c.BATT_INITIAL_SOC_FRAC * _pack_nominal_wh()


def test_d2_ups_balance_every_tick(m5_outage_run: Run) -> None:
    _, recs = m5_outage_run
    for r in recs:
        rhs = r["p_ups_out_w"] + r["p_ups_loss_w"] + r["p_batt_charge_w"] - r["p_batt_discharge_w"]
        assert _close(r["p_ups_in_w"], rhs), r["tick"]
        assert r["p_ups_loss_w"] >= 0.0


def test_d3_ups_output_feeds_the_pdu_chain(m5_outage_run: Run) -> None:
    _, recs = m5_outage_run
    for r in recs:
        p_br = sum(r[f"p_br_{b}_w"] for b in BRANCHES)
        assert _close(r["p_ups_out_w"], p_br + r["p_xfmr_loss_w"]), r["tick"]
        assert _close(p_br, r["p_it_served_w"] + r["p_pdu_loss_w"]), r["tick"]


def test_d4_it_accounting(m5_outage_run: Run) -> None:
    _, recs = m5_outage_run
    for r in recs:
        parts = (r["p_it_served_w"], r["p_shed_w"], r["p_unserved_w"])
        assert all(x >= 0.0 for x in parts)
        assert _close(r["p_it_demand_w"], sum(parts))


def test_battery_energy_closes_every_tick(m5_outage_run: Run) -> None:
    dt_s, recs = m5_outage_run
    e_prev = _e0_wh()
    for r in recs:
        net_in_wh = (r["p_batt_charge_w"] - r["p_batt_discharge_w"]) * dt_s * WH_PER_WS
        stored_wh = r["batt_energy_wh"] - e_prev
        assert _close(net_in_wh, stored_wh + r["p_batt_loss_w"] * dt_s * WH_PER_WS), r["tick"]
        e_prev = r["batt_energy_wh"]


def test_d5_whole_system_energy_over_the_run(m5_outage_run: Run) -> None:
    dt_s, recs = m5_outage_run
    e_grid = sum(r["p_grid_w"] for r in recs) * dt_s * WH_PER_WS
    e_used = (
        sum(
            r["p_it_served_w"]
            + r["p_pdu_loss_w"]
            + r["p_xfmr_loss_w"]
            + r["p_ups_loss_w"]
            + r["p_batt_loss_w"]
            for r in recs
        )
        * dt_s
        * WH_PER_WS
    )
    delta_batt = recs[-1]["batt_energy_wh"] - _e0_wh()
    assert e_grid == pytest.approx(e_used + delta_batt, rel=1e-9)


def test_e1_e2_battery_bounds_and_direction(m5_outage_run: Run) -> None:
    _, recs = m5_outage_run
    for r in recs:
        assert c.BATT_SOC_MIN_FRAC <= r["batt_soc_frac"] <= 1.0
        assert not (r["p_batt_charge_w"] > 0 and r["p_batt_discharge_w"] > 0)


def test_e4_outage_grid_zero_battery_carries_load(m5_outage_run: Run) -> None:
    dt_s, recs = m5_outage_run
    k0 = round(c.OUTAGE_START_S / dt_s)
    for r in recs:
        if r["tick"] >= k0:
            assert r["grid_available"] is False
            assert r["p_grid_w"] == 0.0 and r["p_ups_in_w"] == 0.0
            assert r["p_batt_charge_w"] == 0.0
        else:
            assert r["grid_available"] is True and r["p_batt_discharge_w"] == 0.0


def test_battery_reaches_floor_and_load_is_dropped(m5_outage_run: Run) -> None:
    # Racks drop whole (D29), so the battery stops once even the smallest rack no longer fits in
    # one tick: it ends at or just above the floor (measured 2026-11-09: +0.004 % SoC at 10 s,
    # +0.012 % at 60 s).
    # Bound: leftover energy < smallest rack demand x dt. Nominal-V and AC-side demand both make
    # this check stricter than the true limit, not looser.
    dt_s, recs = m5_outage_run
    last = recs[-1]
    smallest_rack_w = min(last[rack_key(t, "p_demand_w")] for t in RACK_TAGS)
    stranded_wh = (last["batt_soc_frac"] - c.BATT_SOC_MIN_FRAC) * _pack_nominal_wh()
    assert last["batt_soc_frac"] >= c.BATT_SOC_MIN_FRAC
    assert stranded_wh < smallest_rack_w * dt_s * WH_PER_WS
    assert any(r["p_unserved_w"] > 0 for r in recs)


def test_d29_racks_dropped_lowest_tier_first(m5_outage_run: Run) -> None:
    _, recs = m5_outage_run
    order = {t: i for i, t in enumerate(c.TIER_ORDER)}  # 0 = most important
    for r in recs:
        dropped = [
            t for t in RACK_TAGS
            if r[rack_key(t, "p_served_w")] == 0.0 and r[rack_key(t, "p_demand_w")] > 0.0
        ]  # fmt: skip
        served = [t for t in RACK_TAGS if t not in dropped]
        if dropped and served:
            most_important_dropped = min(order[RACK_TIER[t]] for t in dropped)
            least_important_served = max(order[RACK_TIER[t]] for t in served)
            assert most_important_dropped >= least_important_served, r["tick"]
        unserved = sum(r[rack_key(t, "p_demand_w")] for t in dropped)
        assert _close(r["p_unserved_w"], unserved), r["tick"]


def test_grid_side_q_is_zero_with_unity_input_pf(m5_outage_run: Run) -> None:
    # Rack Q stops at the inverter (SPEC §2 fact 2); the rectifier PF is 1.00 (M2-c).
    _, recs = m5_outage_run
    assert all(r["q_grid_var"] == 0.0 for r in recs)


def test_recharge_with_grid_up(m5_recharge_run: Run) -> None:
    _, recs = m5_recharge_run
    assert all(r["p_batt_discharge_w"] == 0.0 and r["p_unserved_w"] == 0.0 for r in recs)
    socs = [r["batt_soc_frac"] for r in recs]
    assert all(b >= a for a, b in zip(socs, socs[1:], strict=False))
    assert c.BATT_SOC_MIN_FRAC <= socs[-1] <= 1.0
