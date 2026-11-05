"""Composition root: the only module that constructs concrete asset classes (INVARIANTS A5).
Software simulation only: not a real data center, no real telemetry, nothing runs on hardware.

Re-derived (pattern only; D9) from ``build_outpost`` / ``run_scenario`` in
Jarvis/lunar_microgrid_sim/main.py. Every value comes from config.py.

M3 skeleton: ``build_m3_grid_only`` wires grid -> floor PDU -> racks with no UPS, cooling or
thermal model. It is a stepping stone, not the v1 room (SPEC §2 puts the UPS in series).

Run one day and write JSONL:
    python scenarios.py --out results/m3_grid_only_day.jsonl
"""

import argparse
import math
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import config as c
import schema
import sizing
from assets import ups_dispatch
from assets.battery import LiIonPack
from assets.grid import Grid
from assets.ocv import OcvTable
from assets.pdu import FloorPdu, RackPdu, Transformer
from assets.rack import Rack
from assets.server import NetworkSwitchModel, PsuModel, ServerModel
from assets.ups import Ups
from assets.utilisation import DailyCosineProfile
from engine import Engine, Scenario
from output.sinks import JsonlSink, Sink

__all__ = ["Scenario", "build_m3_grid_only", "build_m5_room", "run"]

ROOT = Path(__file__).resolve().parent

SPECPOWER_RESULT_ID = "power_ssj2008-20250729-01531"  # R#19, the result config.SERVER_* cites


# --- Hardware -------------------------------------------------------------------------------------


def r6715_server() -> ServerModel:
    psu = PsuModel(
        rated_w=c.PSU_RATED_W,
        count=c.PSU_COUNT_PER_SERVER,
        spares=c.PSU_REDUNDANT_SPARES,
        eff_load_points_frac=c.PSU_EFF_LOAD_POINTS_FRAC,
        eff_frac=c.PSU_EFF_FRAC,
        hold_below_first_point=c.PSU_EFF_HOLD_BELOW_FIRST_POINT,
    )
    return ServerModel(
        result_id=SPECPOWER_RESULT_ID,
        load_points_frac=c.SERVER_LOAD_POINTS_FRAC,
        wall_w=c.SERVER_P_WALL_W,
        pf_points=c.SERVER_PF,
        q_lagging=c.SERVER_Q_LAGGING,
        psu=psu,
    )


def network_switch() -> NetworkSwitchModel:
    # SWITCH_PF is an ASSUMPTION in config; lagging follows the same Q4 assumption as servers.
    return NetworkSwitchModel(p_w=c.SWITCH_P_W, pf=c.SWITCH_PF, q_lagging=c.SERVER_Q_LAGGING)


def utilisation_profile() -> DailyCosineProfile:
    return DailyCosineProfile(
        u_min_frac=c.UTIL_MIN_FRAC,
        u_max_frac=c.UTIL_MAX_FRAC,
        min_hour=c.UTIL_MIN_HOUR,
        max_hour=c.UTIL_MAX_HOUR,
    )


def floor_transformer() -> Transformer:
    return Transformer(
        name=schema.SLD_TRANSFORMER,
        v_ll_pri_v=c.V_LL_UTILITY_V,
        v_ll_sec_v=c.V_LL_SECONDARY_V,
        rated_va=c.XFMR_RATED_VA,
        eff_at_ref_frac=c.XFMR_EFF_AT_REF_FRAC,
        ref_load_frac=c.XFMR_REF_LOAD_FRAC,
        no_load_share_at_ref=c.XFMR_NO_LOAD_SHARE_AT_REF,
    )


def rack_pdu(rack_tag: str) -> RackPdu:
    suffix = rack_tag.removeprefix("RACK-")
    return RackPdu(
        name=f"{schema.RACK_PDU_PREFIX}{suffix}",
        fixed_w=c.RACK_PDU_FIXED_W,
        resistance_ohm=c.RACK_PDU_RESISTANCE_OHM,
    )


def floor_pdu() -> FloorPdu:
    return FloorPdu(
        name=schema.SLD_FLOOR_PDU,
        transformer=floor_transformer(),
        rack_pdus={tag: rack_pdu(tag) for tag, *_ in c.RACKS},
        v_ll_sec_v=c.V_LL_SECONDARY_V,
    )


def racks() -> tuple[Rack, ...]:
    server, switch, profile = r6715_server(), network_switch(), utilisation_profile()
    if c.SWITCHES_PER_RACK != 1:
        raise ValueError("Rack models exactly one top-of-rack switch")
    return tuple(
        Rack(
            name=tag,
            branch=branch,
            tier=tier,
            servers=((server, n_servers),),
            switch=switch,
            utilisation=profile,
        )
        for tag, branch, tier, n_servers in c.RACKS
    )


def ocv_table() -> OcvTable:
    return OcvTable.from_csv(ROOT / c.OCV_TABLE_PATH)


def ups() -> Ups:
    return Ups(
        name=schema.SLD_UPS,
        rated_w=c.UPS_RATED_W,
        load_points_frac=c.UPS_LOAD_POINTS_FRAC,
        eff_frac=c.UPS_EFF_FRAC,
        input_pf=c.UPS_INPUT_PF,
        inverter_eff_exponent=c.UPS_INVERTER_EFF_EXPONENT,
        charge_load_points_frac=c.UPS_CHARGE_LOAD_POINTS_FRAC,
        charge_power_frac=c.UPS_CHARGE_POWER_FRAC,
    )


def n_parallel() -> int:
    """N_P computed from config (D26); never typed in."""
    p_dc = sizing.peak_dc_power_w(racks(), floor_pdu(), ups())
    return sizing.n_parallel_for(p_dc, sizing.cell_v_term_at_floor_v(ocv_table()))


def battery_pack(n_parallel: int, initial_soc_frac: float, r0_factor: float = 1.0) -> LiIonPack:
    """r0_factor is for the CELL_R0_SENSITIVITY_FACTORS runs only; 1.0 is the base case."""
    return LiIonPack(
        name=schema.SLD_BATTERY,
        ocv=ocv_table(),
        n_series=c.BATT_N_SERIES,
        n_parallel=n_parallel,
        cell_capacity_ah=c.CELL_CAPACITY_AH,
        cell_v_nominal_v=c.CELL_V_NOMINAL_V,
        cell_r0_ohm=c.CELL_R0_OHM * r0_factor,
        cell_i_max_discharge_a=c.CELL_I_MAX_DISCHARGE_A,
        cell_i_max_charge_a=c.CELL_I_MAX_CHARGE_A,
        coulombic_eff_charge=c.BATT_COULOMBIC_EFF_CHARGE,
        coulombic_eff_discharge=c.BATT_COULOMBIC_EFF_DISCHARGE,
        soc_min_frac=c.BATT_SOC_MIN_FRAC,
        initial_soc_frac=initial_soc_frac,
        initial_branch="charge",  # D24: a full UPS battery was last charged
    )


# --- Scenarios ------------------------------------------------------------------------------------


def build_m3_grid_only(outages: Sequence[tuple[float, float]] = ()) -> Scenario:
    return Scenario(
        name="m3_grid_only",
        grid=Grid(name=schema.SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=outages),
        racks=racks(),
        floor_pdu=floor_pdu(),
    )


def build_m5_room(
    outages: Sequence[tuple[float, float]] = (),
    initial_soc_frac: float = c.BATT_INITIAL_SOC_FRAC,
    r0_factor: float = 1.0,
) -> Scenario:
    """Grid -> UPS (Troy's dispatch) -> floor PDU -> racks. No cooling or thermal yet."""
    return Scenario(
        name="m5_room",
        grid=Grid(name=schema.SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=outages),
        racks=racks(),
        floor_pdu=floor_pdu(),
        ups=ups(),
        battery=battery_pack(n_parallel(), initial_soc_frac, r0_factor),
        dispatch=ups_dispatch.dispatch,
        tier_order=c.TIER_ORDER,
    )


@dataclass(frozen=True)
class RunSummary:
    scenario: str
    seed: int
    dt_s: float
    duration_s: float
    n_ticks: int


def run(scenario: Scenario, seed: int, dt_s: float, duration_s: float, sink: Sink) -> RunSummary:
    """Step a fresh engine as fast as possible, streaming every record to ``sink``."""
    n = round(duration_s / dt_s)
    if n <= 0 or not math.isclose(n * dt_s, duration_s, rel_tol=1e-12):
        raise ValueError(f"duration {duration_s} s is not a whole number of {dt_s} s ticks")
    engine = Engine(scenario, seed=seed)
    for _ in range(n):
        sink.write(engine.step(dt_s))
    return RunSummary(scenario.name, seed, dt_s, duration_s, n)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="M3 grid-only skeleton run (software simulation).")
    ap.add_argument("--out", required=True, help="JSONL output path")
    ap.add_argument("--dt", type=float, default=c.DT_S, help="time step, s")
    ap.add_argument("--duration", type=float, default=c.DAY_RUN_S, help="run length, s")
    ap.add_argument("--seed", type=int, default=c.MASTER_SEED)
    ap.add_argument("--scenario", choices=("m3", "m5"), default="m3")
    ap.add_argument(
        "--outage", action="store_true", help="grid out from OUTAGE_START_S to OUTAGE_END_S"
    )
    args = ap.parse_args(argv)
    outages = ((c.OUTAGE_START_S, c.OUTAGE_END_S),) if args.outage else ()
    scenario = build_m5_room(outages) if args.scenario == "m5" else build_m3_grid_only(outages)
    sink = JsonlSink(args.out)
    try:
        s = run(scenario, args.seed, args.dt, args.duration, sink)
    finally:
        sink.close()
    print(
        f"SIMULATION ONLY (no cooling or thermal model yet). "
        f"{s.scenario}: {s.n_ticks} ticks of {s.dt_s:g} s, seed {s.seed} -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
