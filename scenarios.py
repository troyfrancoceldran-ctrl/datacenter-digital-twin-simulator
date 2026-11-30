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
import random
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import config as c
import schema
import sizing
from assets import ups_dispatch
from assets.battery import LiIonPack
from assets.battery_instrument import BatteryInstrument, InstrumentNoise
from assets.cooling_unit import CoolingUnit
from assets.grid import Grid
from assets.ocv import OcvTable
from assets.pdu import FloorPdu, RackPdu, Transformer
from assets.rack import Rack
from assets.server import NetworkSwitchModel, PsuModel, ServerModel
from assets.svc import Svc
from assets.ups import Ups
from assets.utilisation import DailyCosineProfile
from control.cooling import CoolingController
from control.shedding import TierShedding
from engine import Engine, LiveInputs, Scenario
from estimation.ekf import Ekf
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


def racks(live: LiveInputs | None = None) -> tuple[Rack, ...]:
    server, switch, base = r6715_server(), network_switch(), utilisation_profile()
    profile = base if live is None else (lambda t: min(1.0, base(t) * live.load_scale))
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


def cooling_unit(coast_tau_s: float = c.CRAH_COAST_TAU_S) -> CoolingUnit:
    """coast_tau_s is for the CRAH_COAST_TAU_SENSITIVITY_S runs only; config value by default."""
    return CoolingUnit(
        name=schema.SLD_CRAH,
        airflow_m3_s=c.CRAH_RATED_AIRFLOW_M3_S,
        air_density_kg_m3=c.AIR_DENSITY_KG_M3,
        air_cp_j_per_kg_k=c.AIR_CP_J_PER_KG_K,
        capacity_w=c.CRAH_SENSIBLE_CAPACITY_W,
        fan_w=c.CRAH_FAN_RATED_W,
        coast_tau_s=coast_tau_s,
        restart_delay_s=c.CRAH_RESTART_DELAY_S,
    )


def svc() -> Svc:
    """SVC sized to the racks' design-peak reactive power (sizing.py, no new number)."""
    return Svc(name=schema.SLD_SVC, rating_var=sizing.peak_rack_q_var(racks(), floor_pdu()))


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


class EkfTuning(NamedTuple):
    """Troy's EKF choices (D8d); values need sources or ASSUMPTION tags before config uses them."""

    branch: str
    soc0: float
    var0: float
    q_proc_per_s: float
    r_meas: float


def soc_ekf(t: EkfTuning) -> Ekf:
    """Troy's EKF on the nominal pack (base R0, even in R0-sensitivity runs: a real model error)."""
    n_p = n_parallel()
    return Ekf(
        ocv=ocv_table(),
        branch=t.branch,
        n_series=c.BATT_N_SERIES,
        capacity_ah=n_p * c.CELL_CAPACITY_AH,
        r0_ohm=c.BATT_N_SERIES / n_p * c.CELL_R0_OHM,
        eta_charge=c.BATT_COULOMBIC_EFF_CHARGE,
        eta_discharge=c.BATT_COULOMBIC_EFF_DISCHARGE,
        soc0=t.soc0,
        var0=t.var0,
        q_proc_per_s=t.q_proc_per_s,
        r_meas=t.r_meas,
    )


def tier_shedding() -> TierShedding:
    """M5c shedding thresholds from config (SPEC §6)."""
    return TierShedding(
        shed_aux=c.SHED_AUX_SOC_FRAC,
        cap_noncrit=c.CAP_NONCRIT_SOC_FRAC,
        shed_noncrit=c.SHED_NONCRIT_SOC_FRAC,
        restore_margin=c.RESTORE_MARGIN_FRAC,
        dwell_s=c.SHED_DWELL_S,
    )


def ekf_tuning() -> EkfTuning:
    """Troy's EKF tuning, derived from the monitor noise (docs/REFERENCES_BATTERY_EKF_V2.md):
    Q_z per update = (dt / (3600 Q_Ah))^2 sigma_I^2 at EKF_REFERENCE_DT_S, as q per second;
    R = sigma_V^2 + (R0_pack sigma_I)^2. The 1 A bias is left out of Q on purpose (trap 9)."""
    n_p = n_parallel()
    q_ah = n_p * c.CELL_CAPACITY_AH
    r0_pack = c.BATT_N_SERIES / n_p * c.CELL_R0_OHM
    sigma_i, sigma_v = c.BATT_MONITOR_CURRENT_NOISE_A, c.BATT_MONITOR_VOLTAGE_NOISE_V
    dt = c.EKF_REFERENCE_DT_S
    return EkfTuning(
        branch=c.EKF_BRANCH,
        soc0=c.BATT_INITIAL_SOC_FRAC,
        var0=c.EKF_INITIAL_SD_FRAC**2,
        q_proc_per_s=(dt / (c.SECONDS_PER_HOUR * q_ah)) ** 2 * sigma_i**2 / dt,
        r_meas=sigma_v**2 + (r0_pack * sigma_i) ** 2,
    )


def monitor_noise() -> InstrumentNoise:
    """The battery monitor from config (Eaton BHMS accuracy, SZ#57)."""
    return InstrumentNoise(
        sigma_i_a=c.BATT_MONITOR_CURRENT_NOISE_A,
        bias_a=c.BATT_MONITOR_CURRENT_BIAS_A,
        sigma_v_v=c.BATT_MONITOR_VOLTAGE_NOISE_V,
    )


def battery_instrument(noise: InstrumentNoise) -> Callable[[random.Random], BatteryInstrument]:
    """The engine calls this with the instrument's seeded RNG (SPEC §9)."""
    return lambda rng: BatteryInstrument(rng, *noise)


# --- Scenarios ------------------------------------------------------------------------------------


def build_m3_grid_only(
    outages: Sequence[tuple[float, float]] = (), with_svc: bool = False
) -> Scenario:
    return Scenario(
        name="m3_grid_only",
        grid=Grid(name=schema.SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=outages),
        racks=racks(),
        floor_pdu=floor_pdu(),
        svc=svc() if with_svc else None,
    )


def build_m5_room(
    outages: Sequence[tuple[float, float]] = (),
    initial_soc_frac: float = c.BATT_INITIAL_SOC_FRAC,
    r0_factor: float = 1.0,
    estimator: tuple[InstrumentNoise, EkfTuning] | None = None,
    cooling: bool = False,
    coast_tau_s: float = c.CRAH_COAST_TAU_S,
    controller: bool = False,
    shedding: bool = False,
    live: LiveInputs | None = None,
    with_svc: bool = False,
) -> Scenario:
    """Grid -> UPS (Troy's dispatch) -> floor PDU -> racks. No cooling or thermal yet.

    ``estimator`` adds the instrument and Troy's EKF (M5b); ``cooling`` adds the CRAH and Troy's
    room thermal model (M6) at the derived supply setpoint; ``controller`` (needs ``cooling``)
    lets Troy's M7 controller move that setpoint, starting from it; ``shedding`` adds the M5c
    tier shedding (on the EKF estimate if ``estimator`` is given). All off by default."""
    if controller and not cooling:
        raise ValueError("the setpoint controller needs cooling=True")
    rs, pdu = racks(live), floor_pdu()
    override = (
        None if live is None else (lambda: {"auto": None, "out": False, "up": True}[live.grid])
    )
    return Scenario(
        name="m5_room",
        grid=Grid(
            name=schema.SLD_GRID, v_ll_v=c.V_LL_UTILITY_V, outages=outages, override=override
        ),
        racks=rs,
        floor_pdu=pdu,
        ups=ups(),
        battery=battery_pack(n_parallel(), initial_soc_frac, r0_factor),
        dispatch=ups_dispatch.dispatch,
        tier_order=c.TIER_ORDER,
        ekf=None if estimator is None else soc_ekf(estimator[1]),
        instrument=None if estimator is None else battery_instrument(estimator[0]),
        cooling=cooling_unit(coast_tau_s) if cooling else None,
        supply_setpoint_c=sizing.supply_setpoint_c(rs, pdu) if cooling else None,
        setpoint_controller=CoolingController() if controller else None,
        shed_controller=tier_shedding() if shedding else None,
        cap_u_frac=c.CAP_LOAD_POINT_FRAC,
        live=live,
        svc=svc() if with_svc else None,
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
