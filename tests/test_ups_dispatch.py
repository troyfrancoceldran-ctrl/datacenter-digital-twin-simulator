"""Tests for Troy's assets/ups_dispatch.py, written from its spec header before it exists.

Every test calls dispatch through needs(), so all of them SKIP until Troy implements it.
Numbering follows the CONTRACT in the file header. The powers below are synthetic test inputs
(a full, a mid and an empty battery; demands from 0 to above the battery limit), not claims.
"""

import itertools
import math

import pytest

from assets.base_asset import BatteryView, DispatchResult
from assets.ups_dispatch import dispatch
from tests.spec_first import needs

DT_S = 1.0
VIEWS = (
    BatteryView(soc_frac=1.0, max_charge_power_w=0.0, max_discharge_power_w=25_000.0),  # full
    BatteryView(soc_frac=0.5, max_charge_power_w=8_000.0, max_discharge_power_w=25_000.0),
    BatteryView(soc_frac=0.3, max_charge_power_w=8_000.0, max_discharge_power_w=5_000.0),
    BatteryView(soc_frac=0.15, max_charge_power_w=8_000.0, max_discharge_power_w=0.0),  # floor
)
DEMANDS_W = (0.0, 1.0, 4_672.0, 14_000.0, 21_094.0, 30_000.0)
CASES = list(itertools.product((True, False), DEMANDS_W, VIEWS))


def _ids(case: tuple[bool, float, BatteryView]) -> str:
    grid, d, v = case
    return f"{'up' if grid else 'out'}-{d:g}W-soc{v.soc_frac:g}"


def _run(grid: bool, demand: float, view: BatteryView) -> DispatchResult:
    return needs(dispatch, grid, demand, view, DT_S)


@pytest.fixture(params=CASES, ids=[_ids(c) for c in CASES])
def case(request: pytest.FixtureRequest) -> tuple[bool, float, BatteryView, DispatchResult]:
    grid, demand, view = request.param
    return grid, demand, view, _run(grid, demand, view)


Case = tuple[bool, float, BatteryView, DispatchResult]


def test_returns_a_dispatch_result_with_finite_nonnegative_fields(case: Case) -> None:
    *_, r = case
    assert isinstance(r, DispatchResult)
    for v in (r.p_rect_w, r.p_batt_charge_w, r.p_batt_discharge_w, r.p_unserved_dc_w):
        assert math.isfinite(v) and v >= 0.0


def test_1_dc_link_balance(case: Case) -> None:
    _, demand, _, r = case
    lhs = r.p_rect_w + r.p_batt_discharge_w - r.p_batt_charge_w + r.p_unserved_dc_w
    assert lhs == pytest.approx(demand, rel=1e-12, abs=1e-9)


def test_2_grid_out_no_rectifier_no_charging(case: Case) -> None:
    grid, _, _, r = case
    if not grid:
        assert r.p_rect_w == 0.0
        assert r.p_batt_charge_w == 0.0


def test_3_grid_up_no_discharge_no_unserved(case: Case) -> None:
    grid, _, _, r = case
    if grid:
        assert r.p_batt_discharge_w == 0.0
        assert r.p_unserved_dc_w == 0.0


def test_4_never_charge_and_discharge_together(case: Case) -> None:
    *_, r = case
    assert not (r.p_batt_charge_w > 0.0 and r.p_batt_discharge_w > 0.0)


def test_5_battery_limits_respected(case: Case) -> None:
    _, _, view, r = case
    assert r.p_batt_charge_w <= view.max_charge_power_w
    assert r.p_batt_discharge_w <= view.max_discharge_power_w


def test_6_grid_out_battery_covers_what_it_can(case: Case) -> None:
    grid, demand, view, r = case
    if not grid:
        expected = max(0.0, demand - view.max_discharge_power_w)
        assert r.p_unserved_dc_w == pytest.approx(expected, rel=1e-12, abs=1e-9)


def test_7_pure_same_inputs_same_result_and_inputs_unchanged() -> None:
    view = VIEWS[1]
    before = BatteryView(view.soc_frac, view.max_charge_power_w, view.max_discharge_power_w)
    a = _run(False, 14_000.0, view)
    b = _run(False, 14_000.0, view)
    assert a == b
    assert view == before


def test_varies_with_demand() -> None:
    view = VIEWS[1]
    results = {_run(False, d, view) for d in DEMANDS_W}
    assert len(results) > 1


@pytest.mark.parametrize("bad", [-1.0, math.nan])
def test_invalid_demand_raises(bad: float) -> None:
    with pytest.raises(ValueError):
        needs(dispatch, True, bad, VIEWS[1], DT_S)
