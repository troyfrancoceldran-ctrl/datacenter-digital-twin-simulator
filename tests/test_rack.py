"""Racks, the switch and the utilisation profile (SPEC §4.2): INVARIANTS B1a and B (varies)."""

import math

import pytest

import config as c
import scenarios
from assets.rack import Rack
from tests.names import RACK_BRANCH, RACK_SERVERS, RACK_TAGS, RACK_TIER

HOUR_S = c.SECONDS_PER_HOUR
DAY_S = 24 * HOUR_S


def _rack(n_servers: int) -> Rack:
    return Rack(
        name=RACK_TAGS[0],
        branch=RACK_BRANCH[RACK_TAGS[0]],
        tier=RACK_TIER[RACK_TAGS[0]],
        servers=((scenarios.r6715_server(), n_servers),),
        switch=scenarios.network_switch(),
        utilisation=scenarios.utilisation_profile(),
    )


# --- Utilisation profile -----------------------------------------------------------------------


def test_profile_hits_min_and_max_at_configured_hours() -> None:
    u = scenarios.utilisation_profile()
    assert u(c.UTIL_MIN_HOUR * HOUR_S) == pytest.approx(c.UTIL_MIN_FRAC, abs=1e-12)
    assert u(c.UTIL_MAX_HOUR * HOUR_S) == pytest.approx(c.UTIL_MAX_FRAC, abs=1e-12)


def test_profile_stays_in_band_and_repeats_daily() -> None:
    u = scenarios.utilisation_profile()
    for k in range(0, 24 * 60):
        t = k * 60.0
        assert c.UTIL_MIN_FRAC - 1e-12 <= u(t) <= c.UTIL_MAX_FRAC + 1e-12
        assert u(t + DAY_S) == pytest.approx(u(t), abs=1e-12)


def test_profile_rejects_peak_not_12h_after_low() -> None:
    from assets.utilisation import DailyCosineProfile

    with pytest.raises(ValueError):
        DailyCosineProfile(
            u_min_frac=c.UTIL_MIN_FRAC,
            u_max_frac=c.UTIL_MAX_FRAC,
            min_hour=c.UTIL_MIN_HOUR,
            max_hour=c.UTIL_MIN_HOUR + 6.0,
        )


# --- Rack --------------------------------------------------------------------------------------


def test_b1a_rack_power_is_servers_plus_switch() -> None:
    server, switch = scenarios.r6715_server(), scenarios.network_switch()
    n = RACK_SERVERS[RACK_TAGS[0]]
    rack = _rack(n)
    u_of = scenarios.utilisation_profile()
    for k in range(24):
        t = k * HOUR_S
        d = rack.demand(t)
        assert d.u_frac == u_of(t)
        assert d.p_w == pytest.approx(n * server.p_wall_w(d.u_frac) + switch.p_w, rel=1e-12)
        assert d.q_var == pytest.approx(n * server.q_var(d.u_frac) + switch.q_var(), rel=1e-12)
        assert d.p_psu_loss_w == pytest.approx(n * server.psu_split(d.u_frac)[1], rel=1e-12)
        assert d.p_nameplate_w == n * server.p_nameplate_w


def test_b1a_doubling_servers_doubles_the_server_share() -> None:
    switch = scenarios.network_switch()
    t = c.UTIL_MAX_HOUR * HOUR_S
    one, two = _rack(4).demand(t), _rack(8).demand(t)
    assert two.p_w - switch.p_w == pytest.approx(2 * (one.p_w - switch.p_w), rel=1e-12)


def test_b_rack_demand_varies_through_the_day() -> None:
    rack = _rack(RACK_SERVERS[RACK_TAGS[0]])
    p = {round(rack.demand(k * HOUR_S).p_w, 6) for k in range(24)}
    assert len(p) > 1


def test_switch_power_is_constant_with_lagging_q() -> None:
    sw = scenarios.network_switch()
    assert sw.p_w == c.SWITCH_P_W
    assert sw.q_var() == pytest.approx(c.SWITCH_P_W * math.tan(math.acos(c.SWITCH_PF)))


def test_scenario_racks_match_config() -> None:
    sc = scenarios.build_m3_grid_only()
    for rack in sc.racks:
        assert rack.branch == RACK_BRANCH[rack.name]
        assert rack.tier == RACK_TIER[rack.name]


@pytest.mark.parametrize("branch", ["AN", "ab", ""])
def test_rack_rejects_unknown_branch(branch: str) -> None:
    with pytest.raises(ValueError):
        Rack(
            name=RACK_TAGS[0],
            branch=branch,
            tier=RACK_TIER[RACK_TAGS[0]],
            servers=((scenarios.r6715_server(), 1),),
            switch=scenarios.network_switch(),
            utilisation=scenarios.utilisation_profile(),
        )
