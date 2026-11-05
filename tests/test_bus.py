"""One tick of the M3 electrical chain, checked on every tick of full runs at two step sizes.

INVARIANTS D3 (amended 2026-11-05), D3b, D4, E3, E4. M3 has no UPS, so the grid feeds the floor
PDU directly and p_grid_w takes the place of p_ups_out_w. Scalar key names are the SPEC §7
contract; a typo raises KeyError (records are dicts), so it can never pass silently.
"""

import math

import pytest

import config as c
from schema import BRANCHES, LINES, rack_key
from tests.names import RACK_TAGS

Run = tuple[float, tuple[dict, ...]]
REL = 1e-9


def _close(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=REL, abs_tol=1e-9)


def test_d3_pdu_chain_every_tick(day_run: Run) -> None:
    _, records = day_run
    for r in records:
        p_br = sum(r[f"p_br_{b}_w"] for b in BRANCHES)
        assert _close(r["p_grid_w"], p_br + r["p_xfmr_loss_w"]), r["tick"]
        assert _close(p_br, r["p_it_served_w"] + r["p_pdu_loss_w"]), r["tick"]
        assert _close(r["q_grid_var"], sum(r[f"q_br_{b}_var"] for b in BRANCHES)), r["tick"]


def test_rack_sums_match_totals_every_tick(day_run: Run) -> None:
    _, records = day_run
    for r in records:
        served = sum(r[rack_key(t, "p_served_w")] for t in RACK_TAGS)
        demand = sum(r[rack_key(t, "p_demand_w")] for t in RACK_TAGS)
        assert _close(served, r["p_it_served_w"]) and _close(demand, r["p_it_demand_w"])


def test_d4_it_accounting_every_tick(day_run: Run) -> None:
    _, records = day_run
    for r in records:
        parts = (r["p_it_served_w"], r["p_shed_w"], r["p_unserved_w"])
        assert all(x >= 0.0 for x in parts)
        assert _close(r["p_it_demand_w"], sum(parts))


def test_rack_pdu_loss_is_fixed_while_energised(day_run: Run) -> None:
    _, records = day_run
    expected = len(RACK_TAGS) * c.RACK_PDU_FIXED_W
    assert all(_close(r["p_pdu_loss_w"], expected) for r in records)


def test_d3b_e3_currents_and_bounds_every_tick(day_run: Run) -> None:
    _, records = day_run
    for r in records:
        assert r["i_neutral_a"] == 0.0
        for b in BRANCHES:
            s, p, q = r[f"s_br_{b}_va"], r[f"p_br_{b}_w"], r[f"q_br_{b}_var"]
            assert s >= abs(p) - 1e-9 and s >= abs(q) - 1e-9
            assert r[f"i_br_{b}_a"] >= 0.0
        for x in LINES:
            assert r[f"i_line_{x}_a"] >= 0.0 and r[f"i_pri_{x}_a"] >= 0.0
        assert r["i_imbalance_frac"] >= 0.0
        assert r["s_grid_va"] >= abs(r["p_grid_w"]) - 1e-9


def test_grid_only_day_serves_all_demand(day_run: Run) -> None:
    _, records = day_run
    for r in records:
        assert r["grid_available"] is True
        assert r["p_unserved_w"] == 0.0 and r["p_shed_w"] == 0.0


def test_b_grid_power_varies_through_the_day(day_run: Run) -> None:
    _, records = day_run
    p = [r["p_grid_w"] for r in records]
    assert max(p) > min(p)


def test_e4_outage_without_ups_cuts_all_it_power(outage_run: Run) -> None:
    dt_s, records = outage_run
    k_start = round(c.OUTAGE_START_S / dt_s)
    k_end = round(c.OUTAGE_END_S / dt_s)
    for r in records:
        out = k_start <= r["tick"] < k_end
        assert r["grid_available"] is (not out)
        if out:
            assert r["p_grid_w"] == 0.0 and r["q_grid_var"] == 0.0
            assert r["p_it_served_w"] == 0.0 and r["p_xfmr_loss_w"] == 0.0
            assert r["p_pdu_loss_w"] == 0.0
            assert r["p_unserved_w"] == pytest.approx(r["p_it_demand_w"]) and r["p_unserved_w"] > 0
            assert all(r[f"i_line_{x}_a"] == 0.0 for x in LINES)
        else:
            assert r["p_unserved_w"] == 0.0
    assert any(k_start <= r["tick"] < k_end for r in records)
