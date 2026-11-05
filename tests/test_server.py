"""Server and PSU models (SPEC §4.2): INVARIANTS B1, D3c and a class-C gate."""

import math

import pytest

import config as c
import scenarios
from assets.server import PsuModel, ServerModel

U_GRID = [i / 200 for i in range(201)]


@pytest.fixture
def server() -> ServerModel:
    return scenarios.r6715_server()


def test_b1_wall_power_passes_through_every_measured_point(server: ServerModel) -> None:
    for u, p in zip(c.SERVER_LOAD_POINTS_FRAC, c.SERVER_P_WALL_W, strict=True):
        assert server.p_wall_w(u) == pytest.approx(p, rel=1e-12)


def test_b1_wall_power_is_idle_at_zero_and_max_at_one(server: ServerModel) -> None:
    assert server.p_wall_w(0.0) == pytest.approx(c.SERVER_P_WALL_W[0])
    assert server.p_wall_w(1.0) == pytest.approx(c.SERVER_P_WALL_W[-1])


def test_b1_wall_power_rises_with_utilisation(server: ServerModel) -> None:
    p = [server.p_wall_w(u) for u in U_GRID]
    assert all(b > a for a, b in zip(p, p[1:], strict=False))


def test_wall_power_is_piecewise_linear_between_points(server: ServerModel) -> None:
    pts, w = c.SERVER_LOAD_POINTS_FRAC, c.SERVER_P_WALL_W
    for i in range(len(pts) - 1):
        mid = (pts[i] + pts[i + 1]) / 2
        assert server.p_wall_w(mid) == pytest.approx((w[i] + w[i + 1]) / 2, rel=1e-12)


@pytest.mark.parametrize("u", [-1e-9, 1.0 + 1e-9, math.nan])
def test_utilisation_outside_range_raises(server: ServerModel, u: float) -> None:
    with pytest.raises(ValueError):
        server.p_wall_w(u)


def test_power_factor_passes_through_measured_points(server: ServerModel) -> None:
    for u, pf in zip(c.SERVER_LOAD_POINTS_FRAC, c.SERVER_PF, strict=True):
        assert server.pf(u) == pytest.approx(pf, rel=1e-12)


def test_reactive_power_follows_pf_and_sign_assumption(server: ServerModel) -> None:
    sign = 1.0 if c.SERVER_Q_LAGGING else -1.0
    for u in U_GRID:
        p, pf = server.p_wall_w(u), server.pf(u)
        assert server.q_var(u) == pytest.approx(sign * p * math.tan(math.acos(pf)), rel=1e-12)


def test_d3c_psu_split_sums_to_wall_power(server: ServerModel) -> None:
    for u in U_GRID:
        p_dc, p_loss = server.psu_split(u)
        assert p_dc + p_loss == pytest.approx(server.p_wall_w(u), rel=1e-12)
        assert 0.0 < p_loss < p_dc


def test_d3c_psu_model_does_not_change_wall_power(server: ServerModel) -> None:
    # Same server, a very different PSU curve: wall power must be identical (no double counting).
    other_psu = PsuModel(
        rated_w=c.PSU_RATED_W,
        count=c.PSU_COUNT_PER_SERVER,
        spares=c.PSU_REDUNDANT_SPARES,
        eff_load_points_frac=c.PSU_EFF_LOAD_POINTS_FRAC,
        eff_frac=tuple(0.5 for _ in c.PSU_EFF_FRAC),
        hold_below_first_point=True,
    )
    other = ServerModel(
        result_id=server.result_id,
        load_points_frac=c.SERVER_LOAD_POINTS_FRAC,
        wall_w=c.SERVER_P_WALL_W,
        pf_points=c.SERVER_PF,
        q_lagging=c.SERVER_Q_LAGGING,
        psu=other_psu,
    )
    for u in U_GRID:
        assert other.p_wall_w(u) == server.p_wall_w(u)
        assert other.psu_split(u) != server.psu_split(u)


def test_psu_efficiency_matches_table_at_its_points(server: ServerModel) -> None:
    for frac, eff in zip(c.PSU_EFF_LOAD_POINTS_FRAC, c.PSU_EFF_FRAC, strict=True):
        assert server.psu.efficiency(frac) == pytest.approx(eff, rel=1e-12)


def test_c_gate_psu_below_first_point_uses_the_hold_rule() -> None:
    # Gate, not clamp: with the hold rule off, a load below the first 80 PLUS point is an error,
    # so the held value seen with the rule on comes from that rule and nothing else.
    below = c.PSU_EFF_LOAD_POINTS_FRAC[0] / 2
    held = scenarios.r6715_server().psu
    strict_psu = PsuModel(
        rated_w=held.rated_w,
        count=held.count,
        spares=held.spares,
        eff_load_points_frac=held.eff_load_points_frac,
        eff_frac=held.eff_frac,
        hold_below_first_point=False,
    )
    assert held.efficiency(below) == c.PSU_EFF_FRAC[0]
    with pytest.raises(ValueError):
        strict_psu.efficiency(below)


def test_psu_above_last_point_raises(server: ServerModel) -> None:
    with pytest.raises(ValueError):
        server.psu.efficiency(c.PSU_EFF_LOAD_POINTS_FRAC[-1] * 1.01)


def test_nameplate_counts_active_psus_only(server: ServerModel) -> None:
    active = c.PSU_COUNT_PER_SERVER - c.PSU_REDUNDANT_SPARES
    assert server.p_nameplate_w == active * c.PSU_RATED_W
