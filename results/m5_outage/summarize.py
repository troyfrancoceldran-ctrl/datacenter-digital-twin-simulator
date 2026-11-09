"""M5 outage run: summarise the raw JSONL (software simulation, not measured hardware).

Reproduce (from the repo root):
    for dt in 1 10 60; do .venv/bin/python scenarios.py --scenario m5 --outage --dt $dt \
        --duration 7200 --out results/m5_outage/raw/outage_dt${dt}s.jsonl; done
    .venv/bin/python results/m5_outage/summarize.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import config as c  # noqa: E402

HERE = Path(__file__).parent
WH_PER_WS = 1 / 3600


def summarize(path: Path) -> dict:
    recs = [json.loads(line) for line in path.open()]
    dt = recs[1]["t_s"] - recs[0]["t_s"]
    racks = sorted({k.split(":")[1] for k in recs[0] if k.startswith("rack:")})
    out = [r for r in recs if not r["grid_available"]]
    t_out = out[0]["t_s"]
    drops = {}
    for r in out:
        for t in racks:
            dropped = r[f"rack:{t}:p_served_w"] == 0.0 and r[f"rack:{t}:p_demand_w"] > 0
            if t not in drops and dropped:
                drops[t] = r["t_s"] - t_out
    first_unserved = next(r["t_s"] for r in out if r["p_unserved_w"] > 0)
    return {
        "dt_s": dt,
        "outage_start_s": t_out,
        "full_load_ride_through_s": first_unserved - t_out,
        "rack_drop_s_after_outage": dict(sorted(drops.items(), key=lambda kv: kv[1])),
        "all_racks_dropped_s_after_outage": max(drops.values()) if len(drops) == len(racks) else -1,
        "soc_start": out[0]["batt_soc_frac"],
        "soc_end": recs[-1]["batt_soc_frac"],
        "soc_floor": c.BATT_SOC_MIN_FRAC,
        "batt_delivered_wh": sum(r["p_batt_discharge_w"] for r in out) * dt * WH_PER_WS,
        "batt_loss_wh": sum(r["p_batt_loss_w"] for r in out) * dt * WH_PER_WS,
        "it_served_during_outage_wh": sum(r["p_it_served_w"] for r in out) * dt * WH_PER_WS,
        "it_unserved_wh": sum(r["p_unserved_w"] for r in out) * dt * WH_PER_WS,
        "max_batt_discharge_w": max(r["p_batt_discharge_w"] for r in out),
    }


def main() -> None:
    results = [summarize(HERE / "raw" / f"outage_dt{dt}s.jsonl") for dt in (1, 10, 60)]
    (HERE / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print("SIMULATION ONLY. M5 outage, grid lost at 30 min and not restored, seed 1.")
    for s in results:
        print(
            f"dt={s['dt_s']:g}s"
            f"  full-load ride-through {s['full_load_ride_through_s'] / 60:.1f} min"
            f"  all racks off {s['all_racks_dropped_s_after_outage'] / 60:.1f} min"
            f"  SoC {s['soc_start']:.4f} -> {s['soc_end']:.6f}"
            f"  battery out {s['batt_delivered_wh']:.0f} Wh, loss {s['batt_loss_wh']:.1f} Wh"
            f"  IT unserved {s['it_unserved_wh']:.0f} Wh"
        )
        print(f"        drop order (s after outage): {s['rack_drop_s_after_outage']}")


if __name__ == "__main__":
    main()
