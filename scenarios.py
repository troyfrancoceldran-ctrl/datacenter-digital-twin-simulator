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

import config as c
import schema
from assets.grid import Grid
from assets.pdu import FloorPdu, RackPdu, Transformer
from assets.rack import Rack
from assets.server import NetworkSwitchModel, PsuModel, ServerModel
from assets.utilisation import DailyCosineProfile
from engine import Engine, Scenario
from output.sinks import JsonlSink, Sink

__all__ = ["Scenario", "build_m3_grid_only", "run"]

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


# --- Scenarios ------------------------------------------------------------------------------------


def build_m3_grid_only(outages: Sequence[tuple[float, float]] = ()) -> Scenario:
    return Scenario(
        name="m3_grid_only",
        grid=Grid(name=schema.SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=outages),
        racks=racks(),
        floor_pdu=floor_pdu(),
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
    args = ap.parse_args(argv)
    sink = JsonlSink(args.out)
    try:
        s = run(build_m3_grid_only(), args.seed, args.dt, args.duration, sink)
    finally:
        sink.close()
    print(
        f"SIMULATION ONLY (M3 skeleton: no UPS, cooling or thermal model). "
        f"{s.scenario}: {s.n_ticks} ticks of {s.dt_s:g} s, seed {s.seed} -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
