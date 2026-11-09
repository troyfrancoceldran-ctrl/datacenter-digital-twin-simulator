"""M5 recharge run: does load plus battery recharge exceed the UPS limits? SIMULATION ONLY.

Question (PROGRESS 2026-11-05): when the grid returns at peak load with an empty battery, does
the rectifier get asked for more than the UPS can supply?

Scenario (choices of this experiment, not physics constants):
- utilisation peaks at UTIL_MAX_HOUR (14:00); the grid is out 13:00-14:00, so the battery is near
  its floor when the grid returns at peak load;
- run 0:00-20:00 so the recharge can finish; seed 1; dt 10 s and 60 s.

Reported per dt (rectifier DC = inverter DC demand + battery charge, grid up only):
- peak rectifier DC vs UPS_DC_LIMIT_W (Troy's cap) and vs UPS_RATED_W;
- peak UPS output, peak charge power, ticks where the cap binds, time to full.

Reproduce:
    .venv/bin/python results/m5_recharge/measure.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import config as c  # noqa: E402
import scenarios  # noqa: E402
from output.sinks import JsonlSink  # noqa: E402

HERE = Path(__file__).parent
OUTAGE = (13 * c.SECONDS_PER_HOUR, c.UTIL_MAX_HOUR * c.SECONDS_PER_HOUR)
DURATION_S = 20 * c.SECONDS_PER_HOUR
DTS_S = (10.0, 60.0)
BIND_TOL_W = 1e-6  # cap counts as binding when rectifier DC is within rounding of it


def measure(dt_s: float) -> dict:
    path = HERE / "raw" / f"recharge_dt{dt_s:g}s.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    sink = JsonlSink(str(path))
    try:
        scenarios.run(
            scenarios.build_m5_room(outages=(OUTAGE,)), c.MASTER_SEED, dt_s, DURATION_S, sink
        )
    finally:
        sink.close()
    recs = [json.loads(line) for line in path.open()]
    ups = scenarios.ups()
    after = [r for r in recs if r["grid_available"] and r["t_s"] >= OUTAGE[1]]
    rect = [ups.p_dc_demand_w(r["p_ups_out_w"]) + r["p_batt_charge_w"] for r in after]
    full = next((r["t_s"] for r in after if r["batt_soc_frac"] >= 1.0), None)
    return {
        "dt_s": dt_s,
        "soc_when_grid_returns": after[0]["batt_soc_frac"],
        "peak_rectifier_dc_w": max(rect),
        "ups_dc_limit_w": c.UPS_DC_LIMIT_W,
        "ups_rated_w": c.UPS_RATED_W,
        "ticks_cap_binds": sum(x >= c.UPS_DC_LIMIT_W - BIND_TOL_W for x in rect),
        "peak_ups_out_w": max(r["p_ups_out_w"] for r in after),
        "peak_charge_w": max(r["p_batt_charge_w"] for r in after),
        "peak_grid_in_w": max(r["p_ups_in_w"] for r in after),
        "full_after_grid_return_s": None if full is None else full - OUTAGE[1],
        "soc_end": recs[-1]["batt_soc_frac"],
    }


def main() -> None:
    results = [measure(dt) for dt in DTS_S]
    (HERE / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print("SIMULATION ONLY. M5 recharge: grid out 13:00-14:00, back at peak load, seed 1.")
    for s in results:
        full = s["full_after_grid_return_s"]
        print(
            f"dt={s['dt_s']:g}s  SoC at grid return {s['soc_when_grid_returns']:.4f}"
            f"  peak rectifier DC {s['peak_rectifier_dc_w']:.0f} W"
            f" (cap {s['ups_dc_limit_w']:.0f} W, binds {s['ticks_cap_binds']} ticks)"
            f"  peak UPS out {s['peak_ups_out_w']:.0f} W  peak charge {s['peak_charge_w']:.0f} W"
            f"  peak grid in {s['peak_grid_in_w']:.0f} W"
            f"  full after {'not reached' if full is None else f'{full / 60:.1f} min'}"
        )


if __name__ == "__main__":
    main()
