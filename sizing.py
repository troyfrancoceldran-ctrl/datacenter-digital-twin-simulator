"""Battery pack sizing, computed from config values (D26; SIZING step 5; worksheet §11.3).
Software simulation only. Pure functions over already-built objects (scenarios.py builds them).

New file; no lunar equivalent.

    P_dc_peak = UPS DC demand at peak IT load (every server at u = 1, all racks served)
    V_term    = OCV_discharge(BATT_SOC_MIN_FRAC) - CELL_I_MAX_DISCHARGE_A * CELL_R0_OHM   (per cell)
    N_P       = ceil(P_dc_peak / (BATT_N_SERIES * CELL_I_MAX_DISCHARGE_A * V_term))

The pack must still deliver peak power at the SoC floor and full cell current (B-4). The
ride-through target (RIDE_THROUGH_S) is then a minimum a test checks; the real runtime is a
result, measured by ``ride_through_s``.
"""

import math
from collections.abc import Sequence

import config as c
from assets.base_asset import BranchLoad
from assets.battery import LiIonPack
from assets.ocv import OcvTable
from assets.pdu import FloorPdu
from assets.rack import Rack
from assets.ups import Ups


def peak_ups_output_w(racks: Sequence[Rack], floor_pdu: FloorPdu) -> float:
    loads = []
    for r in racks:
        d = r.demand_at_utilisation(1.0)
        loads.append(BranchLoad(rack=r.name, branch=r.branch, p_w=d.p_w, q_var=d.q_var))
    return floor_pdu.distribute(loads, energised=True).p_in_w


def supply_setpoint_c(racks: Sequence[Rack], floor_pdu: FloorPdu) -> float:
    """Fixed CRAH supply air for v1 (Troy, 2026-11-28): the design-peak room heat (all servers at
    100 %) brings the fully mixed room exactly to the ASHRAE recommended inlet maximum."""
    m_dot_cp = c.AIR_DENSITY_KG_M3 * c.CRAH_RATED_AIRFLOW_M3_S * c.AIR_CP_J_PER_KG_K
    return c.INLET_RECOMMENDED_MAX_C - peak_ups_output_w(racks, floor_pdu) / m_dot_cp


def peak_rack_q_var(racks: Sequence[Rack], floor_pdu: FloorPdu) -> float:
    """Reactive power the racks draw at the utility side at design peak (all servers at 100 %),
    as if no UPS sat in between. Used to size the SVC (Troy, 2026-11-30) without a new number."""
    loads = []
    for r in racks:
        d = r.demand_at_utilisation(1.0)
        loads.append(BranchLoad(rack=r.name, branch=r.branch, p_w=d.p_w, q_var=d.q_var))
    return floor_pdu.distribute(loads, energised=True).q_in_var


def peak_dc_power_w(racks: Sequence[Rack], floor_pdu: FloorPdu, ups: Ups) -> float:
    return ups.p_dc_demand_w(peak_ups_output_w(racks, floor_pdu))


def cell_v_term_at_floor_v(ocv: OcvTable) -> float:
    v_ocv = ocv.ocv_v("discharge", c.BATT_SOC_MIN_FRAC)
    return v_ocv - c.CELL_I_MAX_DISCHARGE_A * c.CELL_R0_OHM


def n_parallel_for(p_dc_peak_w: float, v_term_cell_v: float) -> int:
    if v_term_cell_v < c.CELL_V_CUTOFF_V:
        raise ValueError("terminal voltage at the floor is below the cell cut-off")
    return math.ceil(p_dc_peak_w / (c.BATT_N_SERIES * c.CELL_I_MAX_DISCHARGE_A * v_term_cell_v))


def ride_through_s(pack: LiIonPack, p_w: float, dt_s: float) -> float:
    """Seconds the pack delivers ``p_w`` in full, from its present state. Mutates ``pack``."""
    if p_w <= 0.0:
        raise ValueError("ride-through needs a positive power")
    t = 0.0
    while pack.discharge(p_w, dt_s) >= p_w * (1.0 - 1e-12):
        t += dt_s
    return t
