"""Utility grid (SPEC §4.1): INVARIANTS E6 and purity."""

import pytest

import config as c
from assets.grid import Grid
from schema import SLD_GRID

WINDOW = ((c.OUTAGE_START_S, c.OUTAGE_END_S),)


@pytest.mark.parametrize("dt_s", [1.0, 0.5, 0.1, 60.0, 300.0])
def test_e6_outage_edges_land_on_exact_ticks(dt_s: float) -> None:
    grid = Grid(name=SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=WINDOW)
    k_start = round(c.OUTAGE_START_S / dt_s)
    k_end = round(c.OUTAGE_END_S / dt_s)
    assert grid.available_at(k_start - 1, dt_s) is True
    assert grid.available_at(k_start, dt_s) is False
    assert grid.available_at(k_end - 1, dt_s) is False
    assert grid.available_at(k_end, dt_s) is True


def test_e6_edge_off_a_tick_boundary_raises() -> None:
    grid = Grid(name=SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=WINDOW)
    dt_s = 7.0  # 1800 s is not a multiple of 7 s
    assert c.OUTAGE_START_S % dt_s != 0
    with pytest.raises(ValueError):
        grid.available_at(0, dt_s)


def test_no_outages_means_always_available() -> None:
    grid = Grid(name=SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=())
    assert all(grid.available_at(k, 1.0) for k in range(0, 100_000, 997))


def test_availability_is_pure() -> None:
    grid = Grid(name=SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=WINDOW)
    k = round(c.OUTAGE_START_S)
    first = [grid.available_at(i, 1.0) for i in range(k - 3, k + 3)]
    again = [grid.available_at(i, 1.0) for i in range(k - 3, k + 3)]
    assert first == again


@pytest.mark.parametrize(
    "outages",
    [((10.0, 10.0),), ((20.0, 10.0),), ((0.0, 20.0), (10.0, 30.0)), ((-10.0, 10.0),)],
)
def test_bad_outage_windows_raise(outages: tuple[tuple[float, float], ...]) -> None:
    with pytest.raises(ValueError):
        Grid(name=SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=outages)
