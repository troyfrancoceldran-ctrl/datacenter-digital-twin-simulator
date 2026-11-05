"""Floor PDU transformer and rack PDUs (SPEC §4.3): INVARIANTS D3, D3a, D3b, E3, B, C."""

import math

import pytest

import config as c
import scenarios
from assets import three_phase as tp
from assets.base_asset import BranchLoad
from assets.pdu import RackPdu, Transformer
from tests.names import RACK_BRANCH, RACK_TAGS

P_REF_W = c.XFMR_REF_LOAD_FRAC * c.XFMR_RATED_VA
LOSS_REF_W = P_REF_W * (1.0 / c.XFMR_EFF_AT_REF_FRAC - 1.0)


def _sec_lines(p_w: dict[str, float], q_var: dict[str, float]) -> tuple[complex, ...]:
    v = tp.ll_voltage_phasors(c.V_LL_SECONDARY_V)
    ib = {k: tp.branch_current(p_w[k], q_var[k], v[k]) for k in ("AB", "BC", "CA")}
    return tp.line_currents(ib["AB"], ib["BC"], ib["CA"])


def _balanced(total_p_w: float, total_q_var: float = 0.0) -> tuple[complex, ...]:
    third = {k: total_p_w / 3 for k in ("AB", "BC", "CA")}
    q = {k: total_q_var / 3 for k in ("AB", "BC", "CA")}
    return _sec_lines(third, q)


UNBALANCED = _sec_lines(
    {"AB": 6000.0, "BC": 2500.0, "CA": 900.0}, {"AB": 900.0, "BC": 300.0, "CA": 0.0}
)


@pytest.fixture
def xfmr() -> Transformer:
    return scenarios.floor_transformer()


# --- Transformer losses -------------------------------------------------------------------------


def test_efficiency_at_doe_reference_point_matches_config(xfmr: Transformer) -> None:
    loss = xfmr.loss_w(_balanced(P_REF_W), energised=True)
    assert P_REF_W / (P_REF_W + loss) == pytest.approx(c.XFMR_EFF_AT_REF_FRAC, rel=1e-12)


def test_no_load_loss_is_configured_share_of_reference_loss(xfmr: Transformer) -> None:
    zero = (0j, 0j, 0j)
    expected = c.XFMR_NO_LOAD_SHARE_AT_REF * LOSS_REF_W
    assert xfmr.no_load_loss_w == pytest.approx(expected, rel=1e-12)
    assert xfmr.loss_w(zero, energised=True) == pytest.approx(expected, rel=1e-12)


def test_de_energised_transformer_has_no_loss(xfmr: Transformer) -> None:
    assert xfmr.loss_w((0j, 0j, 0j), energised=False) == 0.0


def test_b_loss_rises_with_load(xfmr: Transformer) -> None:
    losses = [xfmr.loss_w(_balanced(f * c.XFMR_RATED_VA), True) for f in (0.1, 0.3, 0.6, 0.9)]
    assert all(b > a for a, b in zip(losses, losses[1:], strict=False))


def test_load_loss_scales_with_sum_of_squared_line_currents(xfmr: Transformer) -> None:
    # ASSUMPTION (SPEC §4.3): load loss is proportional to sum |I_line|^2.
    lines = UNBALANCED
    i_ref = P_REF_W / (math.sqrt(3) * c.V_LL_SECONDARY_V)
    ratio = sum(abs(i) ** 2 for i in lines) / (3 * i_ref**2)
    load_loss_ref = (1 - c.XFMR_NO_LOAD_SHARE_AT_REF) * LOSS_REF_W
    expected = xfmr.no_load_loss_w + load_loss_ref * ratio
    assert xfmr.loss_w(lines, energised=True) == pytest.approx(expected, rel=1e-12)


# --- Ideal Δ–Y step-down (D3a) -------------------------------------------------------------------


def _complex_power(v: tuple[complex, ...], i: tuple[complex, ...]) -> complex:
    return sum((vk * ik.conjugate() for vk, ik in zip(v, i, strict=True)), 0j)


@pytest.mark.parametrize("lines", [_balanced(9000.0, 1500.0), UNBALANCED], ids=["bal", "unbal"])
def test_d3a_ideal_transformer_conserves_complex_power(
    xfmr: Transformer, lines: tuple[complex, ...]
) -> None:
    s_sec = _complex_power(xfmr.secondary_ln_phasors(), lines)
    s_pri = _complex_power(xfmr.primary_ln_phasors(), xfmr.primary_line_currents(lines))
    assert s_pri.real == pytest.approx(s_sec.real, rel=1e-12)
    assert s_pri.imag == pytest.approx(s_sec.imag, rel=1e-12, abs=1e-9)


def test_d3a_balanced_primary_current_scales_by_voltage_ratio(xfmr: Transformer) -> None:
    lines = _balanced(9000.0, 1500.0)
    ratio = c.V_LL_SECONDARY_V / c.V_LL_UTILITY_V
    for i_pri, i_sec in zip(xfmr.primary_line_currents(lines), lines, strict=True):
        assert abs(i_pri) == pytest.approx(abs(i_sec) * ratio, rel=1e-12)


def test_d3a_unbalanced_secondary_gives_unequal_primary(xfmr: Transformer) -> None:
    mags = [abs(i) for i in xfmr.primary_line_currents(UNBALANCED)]
    assert max(mags) - min(mags) > 1e-3 * max(mags)


# --- Rack PDU -----------------------------------------------------------------------------------


def test_rack_pdu_fixed_loss_when_energised() -> None:
    rpdu = scenarios.rack_pdu(RACK_TAGS[0])
    for i_a in (0.0, 5.0, 20.0):
        expected = c.RACK_PDU_FIXED_W + i_a**2 * c.RACK_PDU_RESISTANCE_OHM
        assert rpdu.loss_w(i_a, energised=True) == pytest.approx(expected)
    assert rpdu.loss_w(10.0, energised=False) == 0.0


def test_c_gate_rack_pdu_resistive_term_acts_only_with_resistance() -> None:
    with_r = RackPdu(name=RACK_TAGS[0], fixed_w=c.RACK_PDU_FIXED_W, resistance_ohm=0.01)
    assert with_r.loss_w(20.0, True) - with_r.loss_w(0.0, True) == pytest.approx(20.0**2 * 0.01)


# --- Floor PDU as a whole -----------------------------------------------------------------------


def _loads(scale: float) -> list[BranchLoad]:
    return [
        BranchLoad(rack=tag, branch=RACK_BRANCH[tag], p_w=scale * (1 + k), q_var=0.1 * scale * k)
        for k, tag in enumerate(RACK_TAGS)
    ]


def test_d3_floor_pdu_chain() -> None:
    pdu = scenarios.floor_pdu()
    loads = _loads(800.0)
    r = pdu.distribute(loads, energised=True)
    p_served = sum(x.p_w for x in loads)
    assert sum(r.p_br_w.values()) == pytest.approx(p_served + r.p_pdu_loss_w, rel=1e-12)
    assert sum(r.q_br_var.values()) == pytest.approx(sum(x.q_var for x in loads), rel=1e-12)
    assert r.p_in_w == pytest.approx(sum(r.p_br_w.values()) + r.p_xfmr_loss_w, rel=1e-12)
    assert r.q_in_var == pytest.approx(sum(r.q_br_var.values()), rel=1e-12)
    assert r.p_pdu_loss_w == pytest.approx(len(RACK_TAGS) * c.RACK_PDU_FIXED_W)


def test_d3b_e3_floor_pdu_currents_and_bounds() -> None:
    r = scenarios.floor_pdu().distribute(_loads(800.0), energised=True)
    assert r.i_neutral_a == 0.0
    for b in r.p_br_w:
        assert r.s_br_va[b] >= abs(r.p_br_w[b]) and r.s_br_va[b] >= abs(r.q_br_var[b])
        assert r.i_br_a[b] == pytest.approx(r.s_br_va[b] / c.V_LL_SECONDARY_V)
    assert all(i >= 0.0 for i in [*r.i_br_a.values(), *r.i_line_a.values(), *r.i_pri_a.values()])
    assert r.i_imbalance_frac == tp.imbalance_frac(tuple(r.i_line_a.values()))
    assert r.i_imbalance_frac > 0.0  # these loads are unequal on purpose


def test_floor_pdu_de_energised_is_all_zero() -> None:
    r = scenarios.floor_pdu().distribute(_loads(0.0), energised=False)
    assert r.p_in_w == 0.0 and r.p_pdu_loss_w == 0.0 and r.p_xfmr_loss_w == 0.0
    assert all(v == 0.0 for v in [*r.i_line_a.values(), *r.i_pri_a.values()])


def test_floor_pdu_rejects_unknown_rack() -> None:
    bad = [BranchLoad(rack="RACK-XX9", branch="AB", p_w=1.0, q_var=0.0)]
    with pytest.raises(KeyError):
        scenarios.floor_pdu().distribute(bad, energised=True)
