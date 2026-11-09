"""UPS losses and charger rule (SPEC §4.4; M2-a, M2-b, C-11, C-12): INVARIANTS B2 and gates."""

import pytest

import config as c
import scenarios
from assets.ups import Ups


@pytest.fixture
def ups() -> Ups:
    return scenarios.ups()


def test_efficiency_passes_through_datasheet_points(ups: Ups) -> None:
    for frac, eff in zip(c.UPS_LOAD_POINTS_FRAC, c.UPS_EFF_FRAC, strict=True):
        assert ups.efficiency(frac * c.UPS_RATED_W) == pytest.approx(eff, rel=1e-12)


def test_b2_efficiency_differs_between_loads(ups: Ups) -> None:
    effs = {ups.efficiency(f * c.UPS_RATED_W) for f in (0.25, 0.5, 1.0)}
    assert len(effs) > 1


def test_efficiency_held_below_first_point_and_reported(ups: Ups) -> None:
    low = c.UPS_LOAD_POINTS_FRAC[0] / 2 * c.UPS_RATED_W
    assert ups.efficiency(low) == c.UPS_EFF_FRAC[0]
    assert ups.efficiency_held(low) is True
    assert ups.efficiency_held(c.UPS_LOAD_POINTS_FRAC[0] * c.UPS_RATED_W) is False


def test_overload_raises(ups: Ups) -> None:
    with pytest.raises(ValueError):
        ups.efficiency(c.UPS_RATED_W * 1.01)


def test_stage_split_multiplies_back_to_total(ups: Ups) -> None:
    for f in (0.1, 0.3, 0.6, 0.9):
        p = f * c.UPS_RATED_W
        assert ups.eta_rect(p) * ups.eta_inv(p) == pytest.approx(ups.efficiency(p), rel=1e-12)
        assert ups.eta_inv(p) == pytest.approx(ups.efficiency(p) ** c.UPS_INVERTER_EFF_EXPONENT)


def test_dc_demand_and_input_power(ups: Ups) -> None:
    p_out = 0.6 * c.UPS_RATED_W
    p_dc = ups.p_dc_demand_w(p_out)
    assert p_dc == pytest.approx(p_out / ups.eta_inv(p_out), rel=1e-12)
    assert ups.p_in_w(p_dc, p_out) == pytest.approx(p_out / ups.efficiency(p_out), rel=1e-12)
    assert ups.p_dc_demand_w(0.0) == 0.0


def test_datasheet_heat_dissipation_cross_check(ups: Ups) -> None:
    # Eaton heat-dissipation row vs the efficiency row: loss = P_out (1/eta - 1). Same datasheet,
    # so they should agree to the precision the datasheet prints (whole watts, 3-digit eta).
    for frac, heat in zip(c.UPS_LOAD_POINTS_FRAC, c.UPS_HEAT_DISSIPATION_W, strict=True):
        p_out = frac * c.UPS_RATED_W
        loss = ups.p_in_w(ups.p_dc_demand_w(p_out), p_out) - p_out
        assert loss == pytest.approx(heat, rel=0.05)


def test_charger_rule_points(ups: Ups) -> None:
    for frac, share in zip(c.UPS_CHARGE_LOAD_POINTS_FRAC, c.UPS_CHARGE_POWER_FRAC, strict=True):
        assert ups.charge_limit_w(frac * c.UPS_RATED_W) == pytest.approx(share * c.UPS_RATED_W)


def test_charger_rule_falls_with_load(ups: Ups) -> None:
    a = ups.charge_limit_w(0.5 * c.UPS_RATED_W)
    b = ups.charge_limit_w(0.9 * c.UPS_RATED_W)
    assert b < a
