"""M5b: how well Troy's EKF tracks the true battery charge. SIMULATION ONLY.

Scenario: the M5 outage run (grid lost at 30 min, never restored, 2 h), with the Eaton-based
battery monitor (1 A bias, noise) feeding Troy's EKF tuned in scenarios.ekf_tuning().
- 5 seeds (the monitor noise is random; the seed sets it), dt 10 s (the step q is derived for);
- also R0 x2 in the battery (CELL_R0_SENSITIVITY_FACTORS) while the EKF keeps the nominal R0,
  and dt 1 s and 60 s for seed 1, to show sensitivity.
Reported: estimate minus true SoC (percentage points): worst, RMS and at the end of the outage,
and the estimate when the true SoC first hits the 15 % floor.
Raw files keep only the columns used here, for every tick.

Reproduce:
    .venv/bin/python results/m5b_ekf/measure.py
"""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import config as c  # noqa: E402
import scenarios  # noqa: E402

HERE = Path(__file__).parent
SEEDS = (1, 2, 3, 4, 5)
KEYS = ("t_s", "grid_available", "batt_soc_frac", "batt_soc_est_frac", "batt_soc_est_var")


class _SlimSink:
    def __init__(self, path: Path) -> None:
        self._f = path.open("w", encoding="utf-8")

    def write(self, record: dict) -> None:
        self._f.write(json.dumps({k: record[k] for k in KEYS}) + "\n")

    def close(self) -> None:
        self._f.close()


def measure(seed: int, dt_s: float, r0_factor: float) -> dict:
    path = HERE / "raw" / f"ekf_seed{seed}_dt{dt_s:g}s_r0x{r0_factor:g}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    sc = scenarios.build_m5_room(
        outages=((c.OUTAGE_START_S, c.OUTAGE_END_S),),
        r0_factor=r0_factor,
        estimator=(scenarios.monitor_noise(), scenarios.ekf_tuning()),
    )
    sink = _SlimSink(path)
    try:
        scenarios.run(sc, seed, dt_s, c.OUTAGE_RUN_S, sink)
    finally:
        sink.close()
    recs = [json.loads(line) for line in path.open()]
    err = [100 * (r["batt_soc_est_frac"] - r["batt_soc_frac"]) for r in recs]
    out = [e for e, r in zip(err, recs, strict=True) if not r["grid_available"]]
    # whole-rack drops leave the true SoC just above the floor (M5 finding), so "at the floor"
    # means within 0.1 percentage points of it
    floor = next((r for r in recs if r["batt_soc_frac"] <= c.BATT_SOC_MIN_FRAC + 1e-3), None)
    return {
        "seed": seed,
        "dt_s": dt_s,
        "r0_factor": r0_factor,
        "worst_err_pp": max(out, key=abs),
        "rms_err_pp": math.sqrt(sum(e * e for e in out) / len(out)),
        "end_err_pp": err[-1],
        "est_when_true_at_floor_pct": None if floor is None else 100 * floor["batt_soc_est_frac"],
        "final_sd_pp": 100 * math.sqrt(recs[-1]["batt_soc_est_var"]),
    }


def main() -> None:
    runs = [(s, 10.0, 1.0) for s in SEEDS]
    runs += [(s, 10.0, f) for s in SEEDS for f in c.CELL_R0_SENSITIVITY_FACTORS if f != 1.0]
    runs += [(1, 1.0, 1.0), (1, 60.0, 1.0)]
    results = [measure(*r) for r in runs]
    (HERE / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print(
        "SIMULATION ONLY. M5b: EKF estimate minus true SoC during the outage (percentage points)."
    )
    for s in results:
        floor = s["est_when_true_at_floor_pct"]
        print(
            f"seed {s['seed']} dt={s['dt_s']:g}s R0x{s['r0_factor']:g}"
            f"  worst {s['worst_err_pp']:+.2f}  RMS {s['rms_err_pp']:.2f}"
            f"  end {s['end_err_pp']:+.2f}"
            f"  estimate when true hits 15 %: {'n/a' if floor is None else f'{floor:.2f} %'}"
            f"  filter 1-sigma at end {s['final_sd_pp']:.2f}"
        )


if __name__ == "__main__":
    main()
