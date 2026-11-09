"""Battery instrument (M5b): sign, bias, noise statistics, determinism, input checks.

Noise and bias values here are synthetic test inputs, not claims about a real battery monitor.
"""

import math
import random
import statistics

import pytest

import scenarios
from assets.battery import LiIonPack
from assets.battery_instrument import BatteryInstrument
from engine import derive_seed

DT_S = 10.0


def _pack(soc: float = 0.6) -> LiIonPack:
    return scenarios.battery_pack(scenarios.n_parallel(), soc)


def _inst(
    sigma_i: float = 0.0, bias: float = 0.0, sigma_v: float = 0.0, seed: int = 1
) -> BatteryInstrument:
    rng = random.Random(derive_seed(seed, "battery_instrument"))
    return BatteryInstrument(rng, sigma_i, bias, sigma_v)


def test_noise_free_reads_truth_with_ekf_sign() -> None:
    b = _pack()
    b.discharge(5_000.0, DT_S)
    i, v = _inst().read(b)
    assert i == b.last_current_a > 0
    assert v == b.last_terminal_v
    b.charge(3_000.0, DT_S)
    i, v = _inst().read(b)
    assert i == -b.last_current_a < 0
    assert v == b.last_terminal_v


def test_rest_reads_zero_current() -> None:
    b = _pack()
    b.discharge(0.0, DT_S)
    assert _inst().read(b)[0] == 0.0


def test_bias_is_added_every_reading() -> None:
    b = _pack()
    b.discharge(5_000.0, DT_S)
    inst = _inst(bias=0.25)
    for _ in range(5):
        assert inst.read(b)[0] == pytest.approx(b.last_current_a + 0.25, rel=1e-12)


def test_noise_has_the_requested_spread_and_no_mean() -> None:
    b = _pack()
    b.discharge(5_000.0, DT_S)
    inst = _inst(sigma_i=0.5, sigma_v=0.2)
    reads = [inst.read(b) for _ in range(20_000)]
    di = [r[0] - b.last_current_a for r in reads]
    dv = [r[1] - b.last_terminal_v for r in reads]
    # 20 000 samples: the sample mean is within 4 standard errors and the spread within 3 %.
    assert abs(statistics.fmean(di)) < 4 * 0.5 / math.sqrt(len(di))
    assert abs(statistics.fmean(dv)) < 4 * 0.2 / math.sqrt(len(dv))
    assert statistics.stdev(di) == pytest.approx(0.5, rel=0.03)
    assert statistics.stdev(dv) == pytest.approx(0.2, rel=0.03)


def test_same_seed_same_readings_other_seed_differs() -> None:
    b = _pack()
    b.discharge(5_000.0, DT_S)
    a, a2, other = _inst(0.5, 0.1, 0.2, 1), _inst(0.5, 0.1, 0.2, 1), _inst(0.5, 0.1, 0.2, 2)
    ra = [a.read(b) for _ in range(10)]
    assert ra == [a2.read(b) for _ in range(10)]
    assert ra != [other.read(b) for _ in range(10)]


def test_reading_does_not_change_the_battery() -> None:
    b = _pack()
    b.discharge(5_000.0, DT_S)
    before = (b.state_of_charge, b.last_current_a, b.last_terminal_v, b.branch)
    _inst(0.5, 0.1, 0.2).read(b)
    assert (b.state_of_charge, b.last_current_a, b.last_terminal_v, b.branch) == before


@pytest.mark.parametrize(
    ("sigma_i", "bias", "sigma_v"),
    [(-0.1, 0.0, 0.0), (0.0, 0.0, -0.1), (math.nan, 0.0, 0.0), (0.0, math.inf, 0.0),
     (0.0, 0.0, math.inf)],
)  # fmt: skip
def test_invalid_settings_raise(sigma_i: float, bias: float, sigma_v: float) -> None:
    with pytest.raises(ValueError):
        BatteryInstrument(random.Random(0), sigma_i, bias, sigma_v)
