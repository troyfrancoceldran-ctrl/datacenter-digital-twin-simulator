"""Floor PDU (step-down transformer TX-1 + remote power panel) and rack PDUs (SPEC §4.3).
Software simulation only.

Re-derived (pattern only; D9) from the lunar loss stage, Jarvis/lunar_microgrid_sim/converters.py:
a stage that sits between source and load and turns power into loss. The 3-phase AC math is new.

Transformer TX-1, 480 V delta primary / 208Y/120 V secondary:
- Ideal part. Winding k (k = a, b, c) couples secondary phase k to the primary delta winding
  across lines (A,B), (B,C), (C,A). Turns ratio n = V_LL_pri / V_LN_sec. Winding current on the
  primary = I_sec_k / n; primary line currents by Kirchhoff at the delta corners:
  I_A = w_a - w_c, I_B = w_b - w_a, I_C = w_c - w_b. Complex power is conserved (INVARIANTS D3a).
  The secondary leads the primary by 30 deg in this labelling; the angle has no effect on any
  recorded magnitude.
- Loss (config C-4 and SPEC §4.3 ASSUMPTION): loss_ref = P_ref * (1/eta_ref - 1) at
  P_ref = ref_load_frac * rated_VA (unity PF, DOE basis). No-load loss = share * loss_ref, always
  present while energised. Load loss = (1 - share) * loss_ref * sum|I_line|^2 / (3 * I_ref^2),
  I_ref = P_ref / (sqrt(3) * V_LL_sec), so a balanced unity-PF load at P_ref reproduces eta_ref.
- Stated limits: primary currents exclude magnetising and loss current; magnetising Q is ignored.

Rack PDU: fixed loss plus I^2 R. The I^2 R term uses the rack's own current, not the current
including the PDU's own loss (a second-order effect; R is 0 in v1, config RACK_PDU_RESISTANCE_OHM).
The loss is taken as resistive (Q = 0) and flows through the branch (INVARIANTS D3, amended).

Neutral current: every v1 load is line-to-line, so the neutral carries nothing and is reported
as exactly 0.0 (INVARIANTS D3b). A line-to-neutral load would need this to be computed.
"""

import math
from collections.abc import Mapping, Sequence

from assets import three_phase as tp
from assets.base_asset import BranchLoad, PduResult

_BRANCH_KEYS = {"AB": "ab", "BC": "bc", "CA": "ca"}
_LINE_KEYS = ("a", "b", "c")


class Transformer:
    def __init__(
        self,
        name: str,
        v_ll_pri_v: float,
        v_ll_sec_v: float,
        rated_va: float,
        eff_at_ref_frac: float,
        ref_load_frac: float,
        no_load_share_at_ref: float,
    ) -> None:
        if not 0.0 < eff_at_ref_frac < 1.0 or not 0.0 <= no_load_share_at_ref <= 1.0:
            raise ValueError("efficiency must be in (0, 1) and no-load share in [0, 1]")
        self.name = name
        self.v_ll_pri_v = v_ll_pri_v
        self.v_ll_sec_v = v_ll_sec_v
        p_ref_w = ref_load_frac * rated_va
        loss_ref_w = p_ref_w * (1.0 / eff_at_ref_frac - 1.0)
        self._no_load_w = no_load_share_at_ref * loss_ref_w
        self._load_loss_ref_w = (1.0 - no_load_share_at_ref) * loss_ref_w
        i_ref_a = p_ref_w / (math.sqrt(3) * v_ll_sec_v)
        self._sum_i2_ref = 3.0 * i_ref_a**2
        self._n = v_ll_pri_v / (v_ll_sec_v / math.sqrt(3))

    @property
    def no_load_loss_w(self) -> float:
        return self._no_load_w

    def loss_w(self, i_sec_lines: Sequence[complex], energised: bool) -> float:
        if not energised:
            return 0.0
        sum_i2 = sum(abs(i) ** 2 for i in i_sec_lines)
        return self._no_load_w + self._load_loss_ref_w * sum_i2 / self._sum_i2_ref

    def secondary_ln_phasors(self) -> tuple[complex, complex, complex]:
        return tp.ln_voltage_phasors(self.v_ll_sec_v)

    def primary_ln_phasors(self) -> tuple[complex, complex, complex]:
        """Equivalent line-to-neutral primary voltages consistent with the winding coupling."""
        va, vb, vc = self.secondary_ln_phasors()
        v_ab, v_bc, v_ca = self._n * va, self._n * vb, self._n * vc  # delta winding voltages
        # For a 3-wire delta, line-to-neutral equivalents satisfy V_A - V_B = V_AB etc. and sum
        # to zero: V_A = (V_AB - V_CA) / 3, and cyclically.
        return ((v_ab - v_ca) / 3, (v_bc - v_ab) / 3, (v_ca - v_bc) / 3)

    def primary_line_currents(
        self, i_sec_lines: Sequence[complex]
    ) -> tuple[complex, complex, complex]:
        wa, wb, wc = (i / self._n for i in i_sec_lines)
        return (wa - wc, wb - wa, wc - wb)


class RackPdu:
    def __init__(self, name: str, fixed_w: float, resistance_ohm: float) -> None:
        if fixed_w < 0 or resistance_ohm < 0:
            raise ValueError("rack PDU losses cannot be negative")
        self.name = name
        self.fixed_w = fixed_w
        self.resistance_ohm = resistance_ohm

    def loss_w(self, i_a: float, energised: bool) -> float:
        if not energised:
            return 0.0
        return self.fixed_w + i_a**2 * self.resistance_ohm


class FloorPdu:
    def __init__(
        self,
        name: str,
        transformer: Transformer,
        rack_pdus: Mapping[str, RackPdu],
        v_ll_sec_v: float,
    ) -> None:
        self.name = name
        self.transformer = transformer
        self._rack_pdus = dict(rack_pdus)
        self._v_ll = v_ll_sec_v
        self._v_br = tp.ll_voltage_phasors(v_ll_sec_v)

    def distribute(self, loads: Sequence[BranchLoad], energised: bool) -> PduResult:
        p_br = dict.fromkeys(_BRANCH_KEYS, 0.0)
        q_br = dict.fromkeys(_BRANCH_KEYS, 0.0)
        p_pdu_loss = 0.0
        for ld in loads:
            rpdu = self._rack_pdus[ld.rack]  # KeyError for an unknown rack: never silently 0 W
            if not energised:
                if ld.p_w != 0.0 or ld.q_var != 0.0:
                    raise ValueError(f"{ld.rack}: served power while the PDU is de-energised")
                continue
            loss = rpdu.loss_w(math.hypot(ld.p_w, ld.q_var) / self._v_ll, energised=True)
            p_pdu_loss += loss
            p_br[ld.branch] += ld.p_w + loss
            q_br[ld.branch] += ld.q_var

        i_br = {b: tp.branch_current(p_br[b], q_br[b], self._v_br[b]) for b in _BRANCH_KEYS}
        lines = tp.line_currents(i_br["AB"], i_br["BC"], i_br["CA"])
        primary = self.transformer.primary_line_currents(lines)
        line_mags = tuple(abs(i) for i in lines)
        p_xfmr_loss = self.transformer.loss_w(lines, energised)
        return PduResult(
            p_br_w={_BRANCH_KEYS[b]: p_br[b] for b in _BRANCH_KEYS},
            q_br_var={_BRANCH_KEYS[b]: q_br[b] for b in _BRANCH_KEYS},
            s_br_va={_BRANCH_KEYS[b]: math.hypot(p_br[b], q_br[b]) for b in _BRANCH_KEYS},
            i_br_a={_BRANCH_KEYS[b]: abs(i_br[b]) for b in _BRANCH_KEYS},
            i_line_a=dict(zip(_LINE_KEYS, line_mags, strict=True)),
            i_pri_a={k: abs(i) for k, i in zip(_LINE_KEYS, primary, strict=True)},
            i_neutral_a=0.0,
            i_imbalance_frac=tp.imbalance_frac(line_mags),
            p_pdu_loss_w=p_pdu_loss,
            p_xfmr_loss_w=p_xfmr_loss,
            p_in_w=sum(p_br.values()) + p_xfmr_loss,
            q_in_var=sum(q_br.values()),
        )
