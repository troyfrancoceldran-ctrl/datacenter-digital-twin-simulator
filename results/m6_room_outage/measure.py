"""M6: how fast the room warms after the cooling unit loses power. SIMULATION ONLY.

Troy's air-only, one-node room model (D12) has no server or wall mass and no heat loss through
the walls, and the servers never shut down. So after the first few minutes the room temperature
is not physical (it keeps rising without limit). This script reports only the early part:
- inlet at the moment of the outage (end of the last powered tick), the time to pass the ASHRAE
  recommended (27 C) and allowable (32 C) inlet maxima, and the inlet 60 s and 120 s after;
- at dt 1, 10 and 60 s, for each coast-down tau (CRAH_COAST_TAU_S and the sensitivity values);
- one seed: nothing random is simulated here, so the seed changes nothing.

Run: grid lost at OUTAGE_START_S (30 min), stopped 10 min later.
Reproduce:
    .venv/bin/python results/m6_room_outage/measure.py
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
DTS_S = (1.0, 10.0, 60.0)
TAUS_S = (c.CRAH_COAST_TAU_S, *c.CRAH_COAST_TAU_SENSITIVITY_S)
DURATION_S = c.OUTAGE_START_S + 10 * c.SECONDS_PER_MINUTE


def _first_above(recs: list[dict], t0: float, dt: float, limit_c: float) -> float | None:
    # a record stamped t_s holds the room at the END of its tick, t_s + dt
    hits = (r["t_s"] + dt - t0 for r in recs if r["t_s"] >= t0 and r["inlet_c"] > limit_c)
    return next(hits, None)


def measure(dt_s: float, tau_s: float) -> dict:
    path = HERE / "raw" / f"room_dt{dt_s:g}s_tau{tau_s:g}s.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    sink = JsonlSink(str(path))
    outages = ((c.OUTAGE_START_S, c.OUTAGE_END_S),)
    sc = scenarios.build_m5_room(outages=outages, cooling=True, coast_tau_s=tau_s)
    try:
        scenarios.run(sc, c.MASTER_SEED, dt_s, DURATION_S, sink)
    finally:
        sink.close()
    recs = [json.loads(line) for line in path.open()]
    t0 = next(r["t_s"] for r in recs if not r["grid_available"])
    before = [r for r in recs if r["t_s"] < t0][-1]
    at = {s: min(recs, key=lambda r, s=s: abs(r["t_s"] + dt_s - (t0 + s))) for s in (60.0, 120.0)}
    return {
        "dt_s": dt_s,
        "coast_tau_s": tau_s,
        "supply_setpoint_c": recs[0]["cooling_setpoint_c"],
        "inlet_before_outage_c": before["inlet_c"],
        "s_to_27c": _first_above(recs, t0, dt_s, c.INLET_RECOMMENDED_MAX_C),
        "s_to_32c": _first_above(recs, t0, dt_s, c.INLET_ALLOWABLE_MAX_C),
        "inlet_60s_c": at[60.0]["inlet_c"],
        "inlet_120s_c": at[120.0]["inlet_c"],
    }


def main() -> None:
    results = [measure(dt, tau) for tau in TAUS_S for dt in DTS_S]
    (HERE / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print("SIMULATION ONLY. M6 room after cooling loss (air-only model), seed 1.")
    print(f"supply setpoint {results[0]['supply_setpoint_c']:.2f} C")
    for s in results:
        print(
            f"tau={s['coast_tau_s']:g}s dt={s['dt_s']:g}s"
            f"  inlet before {s['inlet_before_outage_c']:.2f} C"
            f"  to 27 C {s['s_to_27c']:g} s  to 32 C {s['s_to_32c']:g} s"
            f"  at +60 s {s['inlet_60s_c']:.1f} C  at +120 s {s['inlet_120s_c']:.1f} C"
        )


if __name__ == "__main__":
    main()
