"""M5b wiring: the engine feeds the instrument's readings to Troy's EKF and records the estimate.

Noise and tuning values here are synthetic test inputs (placeholders until D8d), not claims.
"""

import dataclasses

import pytest

import config as c
import scenarios
import schema
from assets.battery_instrument import InstrumentNoise
from engine import Engine
from output.sinks import ListSink

DT_S = 60.0
OUTAGE = ((c.OUTAGE_START_S, c.OUTAGE_END_S),)
TUNING = scenarios.EkfTuning(branch="discharge", soc0=1.0, var0=1e-4, q_proc_per_s=1e-8, r_meas=1.0)
NOISY = InstrumentNoise(sigma_i_a=0.5, bias_a=0.0, sigma_v_v=0.5)
CLEAN = InstrumentNoise(sigma_i_a=0.0, bias_a=0.0, sigma_v_v=0.0)


def _run(
    estimator: tuple[InstrumentNoise, scenarios.EkfTuning] | None, seed: int = 1
) -> list[dict]:
    sink = ListSink()
    sc = scenarios.build_m5_room(outages=OUTAGE, estimator=estimator)
    scenarios.run(sc, seed, DT_S, c.OUTAGE_RUN_S, sink)
    return sink.records


def test_off_by_default_keys_unchanged() -> None:
    rec = _run(None)[0]
    assert not set(schema.ESTIMATOR_KEYS) & set(rec)
    assert "batt_soc_est_frac" not in Engine(scenarios.build_m5_room(), 1).record_keys()


def test_estimate_recorded_every_tick_and_in_range() -> None:
    recs = _run((NOISY, TUNING))
    keys = Engine(scenarios.build_m5_room(estimator=(NOISY, TUNING)), 1).record_keys()
    assert set(schema.ESTIMATOR_KEYS) <= set(keys)
    for r in recs:
        assert set(r) == set(keys)
        assert 0.0 <= r["batt_soc_est_frac"] <= 1.0
        assert r["batt_soc_est_var"] >= 0.0


def test_estimator_does_not_change_the_physics() -> None:
    plain, est = _run(None), _run((NOISY, TUNING))
    for a, b in zip(plain, est, strict=True):
        assert {k: b[k] for k in a} == a


def test_same_seed_same_estimate_other_seed_differs() -> None:
    a = [r["batt_soc_est_frac"] for r in _run((NOISY, TUNING), seed=1)]
    assert a == [r["batt_soc_est_frac"] for r in _run((NOISY, TUNING), seed=1)]
    assert a != [r["batt_soc_est_frac"] for r in _run((NOISY, TUNING), seed=2)]


def test_clean_instrument_estimate_falls_during_the_outage() -> None:
    # Sanity only (no accuracy claim): with no noise or bias the estimate must go down while the
    # battery carries the load. How close it stays is the M5b measurement.
    recs = _run((CLEAN, TUNING))
    t_out = next(r for r in recs if not r["grid_available"])["t_s"]
    before = next(r for r in recs if r["t_s"] == t_out - DT_S)["batt_soc_est_frac"]
    later = next(r for r in recs if r["t_s"] == t_out + 30 * DT_S)["batt_soc_est_frac"]
    assert later < before


def test_ekf_without_instrument_raises() -> None:
    sc = scenarios.build_m5_room(estimator=(NOISY, TUNING))
    with pytest.raises(ValueError):
        Engine(dataclasses.replace(sc, instrument=None), 1)


def test_estimator_without_battery_raises() -> None:
    sc = scenarios.build_m5_room(estimator=(NOISY, TUNING))
    with pytest.raises(ValueError):
        Engine(dataclasses.replace(sc, battery=None), 1)


def test_ekf_tuning_is_derived_from_the_monitor_noise() -> None:
    t = scenarios.ekf_tuning()
    n_p = scenarios.n_parallel()
    dt, q_ah = c.EKF_REFERENCE_DT_S, n_p * c.CELL_CAPACITY_AH
    sigma_i, sigma_v = c.BATT_MONITOR_CURRENT_NOISE_A, c.BATT_MONITOR_VOLTAGE_NOISE_V
    r0_pack = c.BATT_N_SERIES / n_p * c.CELL_R0_OHM
    assert t.q_proc_per_s * dt == pytest.approx((dt * sigma_i / (3600 * q_ah)) ** 2)
    assert t.r_meas == pytest.approx(sigma_v**2 + (r0_pack * sigma_i) ** 2)
    assert (t.branch, t.soc0) == (c.EKF_BRANCH, c.BATT_INITIAL_SOC_FRAC)
    assert t.var0 == pytest.approx(c.EKF_INITIAL_SD_FRAC**2)
