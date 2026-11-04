"""Consistency checks on config.py values. They check shape and physics sense, not tuning."""

from pathlib import Path

import config as c

ROOT = Path(__file__).resolve().parent.parent


def test_server_curve_tables_align() -> None:
    n = len(c.SERVER_LOAD_POINTS_FRAC)
    assert n == len(c.SERVER_P_WALL_W) == len(c.SERVER_PF) == 11


def test_server_load_points_span_idle_to_full() -> None:
    pts = c.SERVER_LOAD_POINTS_FRAC
    assert pts[0] == 0.0 and pts[-1] == 1.0
    assert all(b > a for a, b in zip(pts, pts[1:], strict=False))


def test_server_power_rises_with_load() -> None:
    # Piecewise-linear interpolation (SPEC §4.2) needs a monotonic measured curve.
    p = c.SERVER_P_WALL_W
    assert all(b > a for a, b in zip(p, p[1:], strict=False))


def test_power_factors_in_range() -> None:
    assert all(0.0 < pf <= 1.0 for pf in c.SERVER_PF)


def test_psu_tables_align_and_in_range() -> None:
    assert len(c.PSU_EFF_LOAD_POINTS_FRAC) == len(c.PSU_EFF_FRAC)
    assert all(0.0 < e < 1.0 for e in c.PSU_EFF_FRAC)


def test_ups_tables_align_and_in_range() -> None:
    n = len(c.UPS_LOAD_POINTS_FRAC)
    assert n == len(c.UPS_INPUT_PF) == len(c.UPS_EFF_FRAC) == len(c.UPS_HEAT_DISSIPATION_W)
    pts = c.UPS_LOAD_POINTS_FRAC
    assert all(b > a for a, b in zip(pts, pts[1:], strict=False))
    assert all(0.0 < pf <= 1.0 for pf in c.UPS_INPUT_PF)
    assert all(0.0 < e < 1.0 for e in c.UPS_EFF_FRAC)


def test_ups_efficiency_matches_datasheet_heat_dissipation() -> None:
    # Transcription check: loss = P_out * (1/eta - 1) should reproduce the datasheet's own
    # heat-dissipation row. Efficiency is printed to 0.1 %, so allow 2 % relative difference.
    for frac, eta, heat_w in zip(
        c.UPS_LOAD_POINTS_FRAC, c.UPS_EFF_FRAC, c.UPS_HEAT_DISSIPATION_W, strict=True
    ):
        loss_w = frac * c.UPS_RATED_W * (1.0 / eta - 1.0)
        assert abs(loss_w - heat_w) / heat_w < 0.02, (frac, loss_w, heat_w)


def test_psu_redundancy_leaves_one_active() -> None:
    assert c.PSU_COUNT_PER_SERVER - c.PSU_REDUNDANT_SPARES >= 1


def test_ashrae_envelope_ordered() -> None:
    assert c.INLET_ALLOWABLE_MIN_C < c.INLET_RECOMMENDED_MIN_C
    assert c.INLET_RECOMMENDED_MIN_C < c.INLET_RECOMMENDED_MAX_C
    assert c.INLET_RECOMMENDED_MAX_C < c.INLET_ALLOWABLE_MAX_C


def test_wye_voltages_consistent() -> None:
    # Nominal 480Y/277 and 208Y/120: V_LL / V_LN is sqrt(3) to the stated rounding.
    assert abs(c.V_LL_UTILITY_V / c.V_LN_UTILITY_V - 3**0.5) < 0.01
    assert abs(c.V_LL_SECONDARY_V / c.V_LN_SECONDARY_V - 3**0.5) < 0.01


def test_racks_cover_three_branches_with_known_tiers() -> None:
    assert {r[1] for r in c.RACKS} == {"AB", "BC", "CA"}
    assert {r[2] for r in c.RACKS} <= set(c.TIER_ORDER)
    assert len({r[0] for r in c.RACKS}) == len(c.RACKS)  # unique SLD tags
    assert all(r[3] > 0 for r in c.RACKS)


def test_fractions_in_range() -> None:
    for x in (c.XFMR_EFF_AT_REF_FRAC, c.XFMR_REF_LOAD_FRAC, c.BATT_SOC_MIN_FRAC):
        assert 0.0 < x < 1.0


def test_cell_voltage_window_ordered() -> None:
    assert c.CELL_V_CUTOFF_V < c.CELL_V_NOMINAL_V < c.CELL_V_MAX_V


def test_pack_voltage_inside_ups_battery_range() -> None:
    # C-5 (a): nominal and full-charge pack voltage inside the Galaxy VS nominal range.
    for v_cell in (c.CELL_V_NOMINAL_V, c.CELL_V_MAX_V):
        v_pack = c.BATT_N_SERIES * v_cell
        assert c.UPS_BATT_NOMINAL_MIN_V <= v_pack <= c.UPS_BATT_NOMINAL_MAX_V, v_pack


def test_coulombic_efficiencies_in_range() -> None:
    assert 0.0 < c.BATT_COULOMBIC_EFF_CHARGE <= 1.0
    assert 0.0 < c.BATT_COULOMBIC_EFF_DISCHARGE <= 1.0


def test_outage_inside_run() -> None:
    assert 0.0 < c.OUTAGE_START_S < c.OUTAGE_END_S <= c.OUTAGE_RUN_S


def test_ocv_table_exists() -> None:
    assert (ROOT / c.OCV_TABLE_PATH).is_file()


def test_time_step_divides_runs() -> None:
    # An integer tick count keeps t_s = tick * dt_s exact at the run end (SPEC §5).
    for run in (c.DAY_RUN_S, c.OUTAGE_RUN_S, c.OUTAGE_START_S):
        assert (run / c.DT_S).is_integer()
