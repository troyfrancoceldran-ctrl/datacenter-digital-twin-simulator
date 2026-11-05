"""Phasor helpers for line-to-line racks (SPEC §4.3, D19): INVARIANTS D3b, E3."""

import cmath
import math

import pytest

import config as c
from assets import three_phase as tp

V_LL = c.V_LL_SECONDARY_V


def test_line_to_line_voltages_are_differences_of_line_to_neutral() -> None:
    va, vb, vc = tp.ln_voltage_phasors(V_LL)
    v = tp.ll_voltage_phasors(V_LL)
    assert v["AB"] == pytest.approx(va - vb)
    assert v["BC"] == pytest.approx(vb - vc)
    assert v["CA"] == pytest.approx(vc - va)
    assert all(abs(x) == pytest.approx(V_LL) for x in v.values())


@pytest.mark.parametrize("p_w,q_var", [(1000.0, 0.0), (1000.0, 300.0), (500.0, -200.0)])
def test_branch_current_magnitude_and_angle(p_w: float, q_var: float) -> None:
    v = tp.ll_voltage_phasors(V_LL)["BC"]
    i = tp.branch_current(p_w, q_var, v)
    assert abs(i) == pytest.approx(math.hypot(p_w, q_var) / V_LL)
    assert cmath.phase(i) == pytest.approx(cmath.phase(v) - math.atan2(q_var, p_w))
    # Complex power drawn by the branch: S = V * conj(I).
    s = v * i.conjugate()
    assert s.real == pytest.approx(p_w) and s.imag == pytest.approx(q_var)


def test_d3b_balanced_branches_give_sqrt3_line_currents() -> None:
    v = tp.ll_voltage_phasors(V_LL)
    ib = {k: tp.branch_current(2000.0, 400.0, v[k]) for k in ("AB", "BC", "CA")}
    lines = tp.line_currents(ib["AB"], ib["BC"], ib["CA"])
    for i in lines:
        assert abs(i) == pytest.approx(math.sqrt(3) * abs(ib["AB"]))


def test_d3b_one_branch_only_gives_two_equal_lines_and_a_zero() -> None:
    v = tp.ll_voltage_phasors(V_LL)
    i_ab = tp.branch_current(2000.0, 400.0, v["AB"])
    ia, ib, ic = tp.line_currents(i_ab, 0j, 0j)
    assert abs(ia) == pytest.approx(abs(i_ab))
    assert abs(ib) == pytest.approx(abs(i_ab))
    assert abs(ic) == 0.0


def test_line_currents_sum_to_zero_three_wire() -> None:
    v = tp.ll_voltage_phasors(V_LL)
    lines = tp.line_currents(
        tp.branch_current(3000.0, 600.0, v["AB"]),
        tp.branch_current(1000.0, 100.0, v["BC"]),
        tp.branch_current(2000.0, 0.0, v["CA"]),
    )
    assert abs(sum(lines)) == pytest.approx(0.0, abs=1e-9)


def test_imbalance_definition() -> None:
    assert tp.imbalance_frac((10.0, 10.0, 10.0)) == 0.0
    assert tp.imbalance_frac((0.0, 0.0, 0.0)) == 0.0
    # One branch only: lines (I, I, 0), mean 2I/3, worst deviation 2I/3 -> 1.0.
    assert tp.imbalance_frac((5.0, 5.0, 0.0)) == pytest.approx(1.0)
    assert tp.imbalance_frac((12.0, 9.0, 9.0)) == pytest.approx(2.0 / 10.0)
    assert tp.imbalance_frac((3.0, 1.0, 2.0)) >= 0.0
