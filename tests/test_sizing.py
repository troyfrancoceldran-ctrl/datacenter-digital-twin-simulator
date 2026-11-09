"""Battery pack sizing in code (D26, worksheet §11.3, SIZING step 5).

These tests check the sizing relationships, not a pinned answer: N_P is whatever the formula gives
from config.py (expected 6 by hand; Claude Code reports the computed value, and stops if it is not
6). Ride-through is a minimum the pack must meet; the real runtime is reported as a result.
"""

import math

import pytest

import config as c
import scenarios
import sizing


def test_peak_it_uses_full_utilisation() -> None:
    racks = scenarios.racks()
    server, switch = scenarios.r6715_server(), scenarios.network_switch()
    n_servers = sum(r[3] for r in c.RACKS)
    expected = n_servers * server.p_wall_w(1.0) + len(c.RACKS) * switch.p_w
    assert sum(r.demand_at_utilisation(1.0).p_w for r in racks) == pytest.approx(expected)


def test_peak_dc_power_chain() -> None:
    racks, pdu, ups = scenarios.racks(), scenarios.floor_pdu(), scenarios.ups()
    p_out = sizing.peak_ups_output_w(racks, pdu)
    it = sum(r.demand_at_utilisation(1.0).p_w for r in racks)
    assert p_out > it  # PDU and transformer losses on top
    assert sizing.peak_dc_power_w(racks, pdu, ups) == pytest.approx(ups.p_dc_demand_w(p_out))


def test_terminal_voltage_at_floor_and_full_current() -> None:
    v = sizing.cell_v_term_at_floor_v(scenarios.ocv_table())
    ocv_floor = scenarios.ocv_table().ocv_v("discharge", c.BATT_SOC_MIN_FRAC)
    assert v == pytest.approx(ocv_floor - c.CELL_I_MAX_DISCHARGE_A * c.CELL_R0_OHM)
    assert v >= c.CELL_V_CUTOFF_V


def test_n_parallel_matches_its_formula() -> None:
    n_p = scenarios.n_parallel()
    p_dc = sizing.peak_dc_power_w(scenarios.racks(), scenarios.floor_pdu(), scenarios.ups())
    v = sizing.cell_v_term_at_floor_v(scenarios.ocv_table())
    assert n_p == math.ceil(p_dc / (c.BATT_N_SERIES * c.CELL_I_MAX_DISCHARGE_A * v))
    # The chosen pack can deliver peak DC power at the floor and full cell current.
    assert n_p * c.BATT_N_SERIES * c.CELL_I_MAX_DISCHARGE_A * v >= p_dc


@pytest.mark.parametrize("r0_factor", c.CELL_R0_SENSITIVITY_FACTORS)
def test_ride_through_at_peak_meets_the_minimum(r0_factor: float) -> None:
    p_dc = sizing.peak_dc_power_w(scenarios.racks(), scenarios.floor_pdu(), scenarios.ups())
    pack = scenarios.battery_pack(
        n_parallel=scenarios.n_parallel(),
        initial_soc_frac=c.BATT_INITIAL_SOC_FRAC,
        r0_factor=r0_factor,
    )
    assert sizing.ride_through_s(pack, p_dc, dt_s=1.0) >= c.RIDE_THROUGH_S
