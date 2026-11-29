"""output/metrics.py: hand-checked totals on synthetic records, then a real run's consistency."""

import pytest

import config as c
import scenarios
from output import metrics
from output.sinks import ListSink


def _rec(
    grid: bool, it: float, grid_w: float, cool: float = 0.0, inlet: float = 22.0,
    unserved: float = 0.0, shed: float = 0.0,
) -> dict:  # fmt: skip
    return {
        "grid_available": grid, "p_it_served_w": it, "p_grid_w": grid_w, "p_cooling_w": cool,
        "p_unserved_w": unserved, "p_shed_w": shed,
        "p_ups_loss_w": grid_w - it if grid else 0.0, "inlet_c": inlet,
    }  # fmt: skip


def test_hand_checked_totals_and_pue() -> None:
    # one hour at 1 kW IT through 1.1 kW utility plus 0.4 kW cooling, then one hour on battery
    recs = [_rec(True, 1000.0, 1100.0, 400.0)] * 60 + [
        _rec(False, 800.0, 0.0, 0.0, 30.0, 200.0)
    ] * 60
    m = metrics.compute(recs, 60.0)
    assert m.duration_s == 7200.0
    assert m.it_served_kwh == pytest.approx(1.0 + 0.8)
    assert m.it_unserved_kwh == pytest.approx(0.2)
    assert m.utility_kwh == pytest.approx(1.1)
    assert m.cooling_kwh == pytest.approx(0.4)
    assert m.simulated_pue == pytest.approx((1.1 + 0.4) / 1.0)  # grid-up hour only
    assert m.inlet_max_c == 30.0
    assert m.s_above_27c == 3600.0 and m.s_above_32c == 0.0 and m.s_below_18c == 0.0


def test_no_grid_up_means_no_pue_and_no_inlet_means_none() -> None:
    recs = [{"grid_available": False, "p_it_served_w": 500.0, "p_grid_w": 0.0}]
    m = metrics.compute(recs, 10.0)
    assert m.simulated_pue is None and m.inlet_max_c is None and m.cooling_kwh == 0.0


@pytest.mark.parametrize("bad", [((), 10.0), ([_rec(True, 1.0, 1.0)], 0.0)])
def test_invalid_inputs_raise(bad: tuple) -> None:
    with pytest.raises(ValueError):
        metrics.compute(*bad)


def test_real_day_with_cooling_is_consistent() -> None:
    sink = ListSink()
    scenarios.run(scenarios.build_m5_room(cooling=True), 1, 60.0, 86_400.0, sink)
    m = metrics.compute(sink.records, 60.0)
    assert m.it_unserved_kwh == 0.0 and m.it_shed_kwh == 0.0
    assert m.utility_kwh > m.it_served_kwh  # UPS, PDU and transformer losses
    assert m.simulated_pue is not None and m.simulated_pue > 1.0
    fan_kwh = c.CRAH_FAN_RATED_W * 86_400.0 / 3.6e6
    assert m.cooling_kwh == pytest.approx(fan_kwh)
