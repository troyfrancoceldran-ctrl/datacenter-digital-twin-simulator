"""M5c: does early load shedding keep the critical racks powered longer? SIMULATION ONLY.

Scenario: the M5 outage (grid lost at 30 min, back at 2 h), dt 10 s. Cases:
- no shedding (M5 behaviour);
- shedding on the true SoC (a perfect battery sensor);
- shedding on Troy's EKF estimate with the Eaton-based monitor, 5 seeds;
each for the nominal battery and for battery R0 x2 (the EKF keeps the nominal R0; M5b showed it
then reads about 8 points low).
Reported: when the critical racks lose power (minutes after the outage), when each tier is first
shed or capped, and the true SoC at those moments.
Raw files keep only the columns used here, for every tick.

Reproduce:
    .venv/bin/python results/m5c_shedding/measure.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import config as c  # noqa: E402
import scenarios  # noqa: E402
import schema  # noqa: E402

HERE = Path(__file__).parent
DT_S = 10.0
SEEDS = (1, 2, 3, 4, 5)
TAGS = tuple(r[0] for r in c.RACKS)
TIER = {r[0]: r[2] for r in c.RACKS}
CRIT = tuple(t for t in TAGS if TIER[t] == "CRITICAL")
RACK_COLS = tuple(schema.rack_key(t, f) for t in TAGS for f in ("p_served_w", "shed", "cap_w"))
KEYS = ("t_s", "grid_available", "batt_soc_frac", "p_shed_w", "p_unserved_w", *RACK_COLS)


class _SlimSink:
    def __init__(self, path: Path) -> None:
        self._f = path.open("w", encoding="utf-8")

    def write(self, record: dict) -> None:
        keys = [*KEYS, *(["batt_soc_est_frac"] if "batt_soc_est_frac" in record else [])]
        self._f.write(json.dumps({k: record.get(k) for k in keys}) + "\n")

    def close(self) -> None:
        self._f.close()


def _first(recs: list[dict], cond) -> dict | None:  # type: ignore[no-untyped-def]
    return next((r for r in recs if r["t_s"] >= c.OUTAGE_START_S and cond(r)), None)


def measure(case: str, seed: int, r0_factor: float) -> dict:
    shedding = case != "no_shedding"
    est = (scenarios.monitor_noise(), scenarios.ekf_tuning()) if case == "ekf" else None
    path = HERE / "raw" / f"{case}_seed{seed}_r0x{r0_factor:g}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    sc = scenarios.build_m5_room(
        outages=((c.OUTAGE_START_S, c.OUTAGE_END_S),),
        r0_factor=r0_factor,
        estimator=est,
        shedding=shedding,
    )
    sink = _SlimSink(path)
    try:
        scenarios.run(sc, seed, DT_S, c.OUTAGE_RUN_S, sink)
    finally:
        sink.close()
    recs = [json.loads(line) for line in path.open()]
    t0 = c.OUTAGE_START_S

    def mins(r: dict | None) -> float | None:
        return None if r is None else (r["t_s"] - t0) / 60

    def soc(r: dict | None) -> float | None:
        return None if r is None else 100 * r["batt_soc_frac"]

    crit_off = _first(recs, lambda r: all(r[schema.rack_key(t, "p_served_w")] == 0 for t in CRIT))
    out = {"case": case, "seed": seed, "r0_factor": r0_factor,
           "critical_off_min": mins(crit_off)}  # fmt: skip
    for tier, what in (("AUXILIARY", "shed"), ("NON_CRITICAL", "cap_w"), ("NON_CRITICAL", "shed")):
        racks = [t for t in TAGS if TIER[t] == tier]
        hit = _first(
            recs, lambda r, racks=racks, what=what: any(r[schema.rack_key(t, what)] for t in racks)
        )
        name = f"{tier.lower()}_{'capped' if what == 'cap_w' else 'shed'}"
        out[f"{name}_min"], out[f"{name}_true_soc_pct"] = mins(hit), soc(hit)
    return out


def main() -> None:
    runs = []
    for f in c.CELL_R0_SENSITIVITY_FACTORS:  # each battery gets its own no-shedding and true runs
        runs += [("no_shedding", 1, f), ("true_soc", 1, f)] + [("ekf", s, f) for s in SEEDS]
    results = [measure(*r) for r in runs]
    (HERE / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print("SIMULATION ONLY. M5c: minutes after the outage (true SoC % at that moment).")

    def fmt(m: float | None, s: float | None = None) -> str:
        return "never" if m is None else f"{m:5.1f}" + ("" if s is None else f" ({s:4.1f} %)")

    for s in results:
        aux = fmt(s["auxiliary_shed_min"], s["auxiliary_shed_true_soc_pct"])
        cap = fmt(s["non_critical_capped_min"], s["non_critical_capped_true_soc_pct"])
        shed = fmt(s["non_critical_shed_min"], s["non_critical_shed_true_soc_pct"])
        print(
            f"{s['case']:11} seed {s['seed']} R0x{s['r0_factor']:g}"
            f"  aux shed {aux}  noncrit capped {cap}  noncrit shed {shed}"
            f"  critical off {fmt(s['critical_off_min'])}"
        )


if __name__ == "__main__":
    main()
