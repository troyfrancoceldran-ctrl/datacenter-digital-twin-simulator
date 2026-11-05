"""Three-phase phasor helpers for line-to-line racks (SPEC §4.3, D19). Software simulation only.

New file; the lunar sim is DC. Conventions:

- Line-to-neutral reference: V_a at 0 deg, V_b at -120 deg, V_c at +120 deg (positive sequence),
  |V_LN| = V_LL / sqrt(3).
- Line-to-line: V_AB = V_a - V_b (at +30 deg), V_BC = V_b - V_c, V_CA = V_c - V_a.
- A branch drawing complex power S = P + jQ from voltage V carries I = conj(S / V), so lagging
  (Q > 0) current trails its voltage.
- Line currents by Kirchhoff at each line: I_a = I_AB - I_CA, I_b = I_BC - I_AB, I_c = I_CA - I_BC.
  They always sum to zero (3-wire), so the neutral carries nothing in v1.
"""

import cmath
import math
from collections.abc import Sequence

_A = cmath.exp(-2j * math.pi / 3)  # rotation of -120 deg


def ln_voltage_phasors(v_ll_v: float) -> tuple[complex, complex, complex]:
    v_ln = v_ll_v / math.sqrt(3)
    return (complex(v_ln, 0.0), v_ln * _A, v_ln * _A * _A)


def ll_voltage_phasors(v_ll_v: float) -> dict[str, complex]:
    va, vb, vc = ln_voltage_phasors(v_ll_v)
    return {"AB": va - vb, "BC": vb - vc, "CA": vc - va}


def branch_current(p_w: float, q_var: float, v: complex) -> complex:
    if p_w == 0.0 and q_var == 0.0:
        return 0j
    return (complex(p_w, q_var) / v).conjugate()


def line_currents(i_ab: complex, i_bc: complex, i_ca: complex) -> tuple[complex, complex, complex]:
    return (i_ab - i_ca, i_bc - i_ab, i_ca - i_bc)


def imbalance_frac(magnitudes: Sequence[float]) -> float:
    """max |I_k - I_avg| / I_avg; 0 when every current is 0.

    ASSUMPTION (SPEC §4.3, README): same form as the common voltage-unbalance definition; not
    checked against a standard.
    """
    avg = sum(magnitudes) / len(magnitudes)
    if avg == 0.0:
        return 0.0
    return max(abs(m - avg) for m in magnitudes) / avg
