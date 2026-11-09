"""Tests for Troy's estimation/ekf.py, written from its spec header before it exists.

Every test calls the filter through needs(), so all of them SKIP until Troy implements it.
_ref_update() below is the header's equations written out once, as the test oracle. Pack values
come from config; currents, voltages and tuning values here are synthetic test inputs, not claims.
"""

import math

import pytest

import config as c
import scenarios
from assets.ocv import BRANCHES, OcvTable
from estimation.ekf import Ekf, docv_dsoc
from tests.spec_first import needs

OCV = scenarios.ocv_table()
N_S = c.BATT_N_SERIES
Q_AH = scenarios.n_parallel() * c.CELL_CAPACITY_AH
R0 = N_S / scenarios.n_parallel() * c.CELL_R0_OHM
ETA_C, ETA_D = 0.97, 0.98  # synthetic, deliberately not 1, so a misplaced efficiency shows
H_STEP = 1e-7
NO_TRUST = 1e30  # r_meas so large that K is ~0: the filter only counts coulombs


def _filter(branch: str = "discharge", soc0: float = 0.5, **kw: float) -> Ekf:
    args = {"var0": 0.01, "q_proc_per_s": 1e-8, "r_meas": 1e-2} | kw
    return needs(
        Ekf, OCV, branch, N_S, Q_AH, R0, ETA_C, ETA_D, soc0,
        args["var0"], args["q_proc_per_s"], args["r_meas"],
    )  # fmt: skip


def _ocv_pack(branch: str, z: float) -> float:
    return N_S * OCV.ocv_v(branch, z)


def _ref_h(branch: str, z: float) -> float:
    lo, hi = OCV.soc_range(branch)
    if not lo <= z <= hi:
        branch = BRANCHES[1 - BRANCHES.index(branch)]
    s, v = OCV.points(branch)
    i = len(s) - 2 if z >= s[-1] else max(k for k in range(len(s) - 1) if s[k] <= z)
    return N_S * (v[i + 1] - v[i]) / (s[i + 1] - s[i])


def _ref_update(
    branch: str, z: float, p: float, q: float, r: float, i_a: float, v: float, dt: float
) -> tuple[float, float, float]:
    dz = i_a * dt / (3600 * Q_AH)  # i_a < 0 (charging) makes dz negative, so z rises
    zp = z - dz / ETA_D if i_a >= 0 else z - ETA_C * dz
    zp = min(max(zp, 0.0), 1.0)
    pp = p + q * dt
    h = _ref_h(branch, zp)
    v_pred = _ocv_pack(branch, zp) - i_a * R0
    k = pp * h / (h * h * pp + r)
    return min(max(zp + k * (v - v_pred), 0.0), 1.0), (1 - k * h) * pp, k


def _knots() -> list[float]:
    return sorted({0.0, 1.0} | {s for b in BRANCHES for s in OCV.points(b)[0]})


def _midpoints() -> list[float]:
    k = _knots()
    return [(a + b) / 2 for a, b in zip(k, k[1:], strict=False)]


# --- docv_dsoc (traps 1-3) -------------------------------------------------------------------


@pytest.mark.parametrize("branch", BRANCHES)
@pytest.mark.parametrize("z", _midpoints())
def test_docv_matches_finite_difference_inside_segments(branch: str, z: float) -> None:
    fd = (_ocv_pack(branch, z + H_STEP) - _ocv_pack(branch, z - H_STEP)) / (2 * H_STEP)
    assert needs(docv_dsoc, OCV, branch, N_S, z) == pytest.approx(fd, rel=1e-5)


@pytest.mark.parametrize("branch", BRANCHES)
def test_docv_at_knots_uses_segment_above_and_last_at_top(branch: str) -> None:
    for z in _knots():
        assert needs(docv_dsoc, OCV, branch, N_S, z) == pytest.approx(_ref_h(branch, z), rel=1e-12)


def test_docv_discharge_at_090_is_own_branch_not_borrowed() -> None:
    s, v = OCV.points("discharge")
    own_last = N_S * (v[-1] - v[-2]) / (s[-1] - s[-2])
    assert needs(docv_dsoc, OCV, "discharge", N_S, 0.9) == pytest.approx(own_last, rel=1e-12)


def test_docv_is_pack_scale() -> None:
    one_cell = needs(docv_dsoc, OCV, "discharge", 1, 0.5)
    assert needs(docv_dsoc, OCV, "discharge", N_S, 0.5) == pytest.approx(N_S * one_cell)


# --- update: the equations --------------------------------------------------------------------

UPDATE_CASES = [
    # (branch, z0, current A, true z behind the measured voltage, dt s)
    ("discharge", 0.50, 30.0, 0.47, 10.0),
    ("discharge", 0.35, -15.0, 0.40, 60.0),
    ("charge", 0.95, 0.0, 0.93, 1.0),
    ("charge", 0.25, 45.0, 0.20, 60.0),
    ("discharge", 0.05, 10.0, 0.03, 10.0),  # steep low-SoC region
    ("charge", 0.05, -5.0, 0.08, 10.0),  # borrowed range on the charge branch
    ("discharge", 0.401, 60.0, 0.39, 60.0),  # predict crosses the 0.40 knot (trap 6)
]


@pytest.mark.parametrize(("branch", "z0", "i_a", "z_true", "dt"), UPDATE_CASES)
def test_one_update_matches_the_equations(
    branch: str, z0: float, i_a: float, z_true: float, dt: float
) -> None:
    v = _ocv_pack(branch, z_true) - i_a * R0
    f = _filter(branch, z0, var0=0.01, q_proc_per_s=1e-6, r_meas=0.5)
    z_ref, p_ref, k_ref = _ref_update(branch, z0, 0.01, 1e-6, 0.5, i_a, v, dt)
    assert needs(f.update, i_a, v, dt) == pytest.approx(z_ref, rel=1e-9)
    assert f.soc == pytest.approx(z_ref, rel=1e-9)
    assert f.variance == pytest.approx(p_ref, rel=1e-9)
    assert f.gain == pytest.approx(k_ref, rel=1e-9)


@pytest.mark.parametrize(("i_a", "sign"), [(40.0, -1), (-40.0, +1)])
def test_predict_only_sign_and_efficiency(i_a: float, sign: int) -> None:
    f = _filter("discharge", 0.6, r_meas=NO_TRUST)
    z = needs(f.update, i_a, 0.0, 60.0)
    dz = 40.0 * 60.0 / (3600 * Q_AH)
    expected = 0.6 - dz / ETA_D if sign < 0 else 0.6 + ETA_C * dz
    assert z == pytest.approx(expected, rel=1e-9)


def test_zero_residual_leaves_estimate_and_shrinks_variance() -> None:
    f = _filter("discharge", 0.5, var0=0.01, q_proc_per_s=1e-6)
    z = needs(f.update, 0.0, _ocv_pack("discharge", 0.5), 10.0)
    assert z == pytest.approx(0.5, abs=1e-12)
    assert 0.0 <= f.variance < 0.01 + 1e-6 * 10.0


def test_gain_is_zero_before_first_update() -> None:
    assert needs(lambda: _filter().gain) == 0.0


def test_process_noise_scales_with_dt() -> None:
    # Trap 5: one 60 s step and sixty 1 s steps add the same process variance (K ~ 0 here).
    a = _filter(var0=0.001, q_proc_per_s=1e-5, r_meas=NO_TRUST)
    b = _filter(var0=0.001, q_proc_per_s=1e-5, r_meas=NO_TRUST)
    needs(a.update, 0.0, 0.0, 60.0)
    for _ in range(60):
        needs(b.update, 0.0, 0.0, 1.0)
    assert a.variance == pytest.approx(0.001 + 1e-5 * 60, rel=1e-9)
    assert b.variance == pytest.approx(a.variance, rel=1e-9)


# --- clamps (trap 4) ---------------------------------------------------------------------------


def test_prediction_below_zero_is_clamped_not_raised() -> None:
    f = _filter("discharge", 0.01, r_meas=NO_TRUST)
    z = needs(f.update, 1e6, 0.0, 60.0)
    assert 0.0 <= z < 1e-12  # K is ~0 but not exactly 0, so the correction can nudge it up


def test_prediction_above_one_is_clamped_not_raised() -> None:
    f = _filter("charge", 0.99, r_meas=NO_TRUST)
    z = needs(f.update, -1e6, 0.0, 60.0)
    assert 1.0 - 1e-12 < z <= 1.0


def test_estimate_may_go_below_the_battery_floor() -> None:
    f = _filter("discharge", c.BATT_SOC_MIN_FRAC + 0.01, var0=0.05, r_meas=1e-4)
    z = needs(f.update, 0.0, _ocv_pack("discharge", 0.08), 1.0)
    assert z < c.BATT_SOC_MIN_FRAC


def test_variance_never_negative_over_a_long_run() -> None:
    f = _filter("discharge", 0.9, var0=0.1, q_proc_per_s=1e-9, r_meas=1e-4)
    z_true = 0.9
    for _ in range(250):  # true SoC 0.90 -> about 0.24, inside the table
        z_true -= 20.0 * 10.0 / (3600 * Q_AH * ETA_D)
        needs(f.update, 20.0, _ocv_pack("discharge", z_true) - 20.0 * R0, 10.0)
        assert f.variance >= 0.0
        assert 0.0 <= f.soc <= 1.0


# --- behaviour ---------------------------------------------------------------------------------


@pytest.mark.parametrize("branch", BRANCHES)
def test_noise_free_matched_model_converges(branch: str) -> None:
    # Same model on both sides and no noise: a wrong start must shrink, not grow (sanity, not a
    # performance claim; the M5b experiment measures the real error with noise and bias).
    f = _filter(branch, 0.80, var0=0.1, q_proc_per_s=1e-9, r_meas=1e-2)
    z_true = 0.50
    for _ in range(200):
        z_true -= 10.0 * 10.0 / (3600 * Q_AH * ETA_D)
        needs(f.update, 10.0, _ocv_pack(branch, z_true) - 10.0 * R0, 10.0)
    assert abs(f.soc - z_true) < 0.01


def test_deterministic() -> None:
    a, b = _filter(), _filter()
    for k in range(50):
        v = _ocv_pack("discharge", 0.5 - 0.001 * k)
        assert needs(a.update, 5.0, v, 10.0) == needs(b.update, 5.0, v, 10.0)


# --- invalid inputs (trap 10) -------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad",
    [
        {"branch": "rest"},
        {"n_series": 0},
        {"capacity_ah": 0.0},
        {"r0_ohm": -1.0},
        {"eta_charge": 0.0},
        {"eta_discharge": 1.1},
        {"soc0": 1.2},
        {"soc0": -0.1},
        {"var0": -1.0},
        {"q_proc_per_s": -1.0},
        {"r_meas": 0.0},
    ],
)
def test_invalid_constructor_raises(bad: dict[str, object]) -> None:
    good: dict[str, object] = {
        "ocv": OCV, "branch": "discharge", "n_series": N_S, "capacity_ah": Q_AH, "r0_ohm": R0,
        "eta_charge": ETA_C, "eta_discharge": ETA_D, "soc0": 0.5, "var0": 0.01,
        "q_proc_per_s": 1e-8, "r_meas": 1e-2,
    }  # fmt: skip
    with pytest.raises(ValueError):
        needs(Ekf, **(good | bad))


@pytest.mark.parametrize(
    ("i_a", "v", "dt"),
    [(math.nan, 450.0, 1.0), (math.inf, 450.0, 1.0), (1.0, math.nan, 1.0), (1.0, 450.0, 0.0),
     (1.0, 450.0, -1.0), (1.0, 450.0, math.inf)],
)  # fmt: skip
def test_invalid_update_raises(i_a: float, v: float, dt: float) -> None:
    f = _filter()
    with pytest.raises(ValueError):
        needs(f.update, i_a, v, dt)


def test_ocv_points_accessor_matches_table() -> None:
    # OcvTable.points() was added for this filter (M5b); it must agree with ocv_v at the knots.
    for b in BRANCHES:
        s, v = OCV.points(b)
        assert all(OCV.ocv_v(b, x) == pytest.approx(y) for x, y in zip(s, v, strict=True))
    assert isinstance(OCV, OcvTable)
