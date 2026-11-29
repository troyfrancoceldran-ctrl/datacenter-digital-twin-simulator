"""M7: Troy's cooling controller against the fixed-setpoint baseline. SIMULATION ONLY.

Two cases, each run with the fixed 13.6 degC supply (baseline) and with the controller:
- normal day: one simulated day of warm-up, then day 2 with the grid up; inlet mean, min, max,
  share of time inside the ASHRAE recommended 18-27 degC, and the setpoint range;
- outage: same warm-up, grid lost at 00:30 on day 2 (as in M6); inlet at the outage and the
  time to pass 27 and 32 degC.
dt 10 s and 60 s. One seed: nothing random is simulated here, so the seed changes nothing.

Not measured: cooling energy. The CRAH fan runs at a constant rated power and the chiller plant
is out of scope, so both runs draw the same cooling electricity in this simulation. No energy
claim can be made from these runs.

Reproduce:
    .venv/bin/python results/m7_controller/measure.py
The two 10 s day-2 raw files (about 29 MB each) are not committed; this command regenerates them.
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
DAY_S = 24 * c.SECONDS_PER_HOUR
OUTAGE_AT_S = DAY_S + c.OUTAGE_START_S
DTS_S = (10.0, 60.0)


class _WindowSink(JsonlSink):
    def __init__(self, path: str, from_t_s: float) -> None:
        super().__init__(path)
        self._from = from_t_s

    def write(self, record: dict) -> None:
        if record["t_s"] >= self._from:
            super().write(record)


def _run(name: str, controller: bool, dt: float, outage: bool) -> list[dict]:
    path = HERE / "raw" / f"{name}_{'ctl' if controller else 'fixed'}_dt{dt:g}s.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    if outage:
        duration, keep_from = OUTAGE_AT_S + c.SECONDS_PER_HOUR, OUTAGE_AT_S - 600.0
        outages: tuple[tuple[float, float], ...] = ((OUTAGE_AT_S, duration),)
    else:
        duration, keep_from, outages = 2 * DAY_S, DAY_S, ()
    sc = scenarios.build_m5_room(outages=outages, cooling=True, controller=controller)
    sink = _WindowSink(str(path), keep_from)
    try:
        scenarios.run(sc, c.MASTER_SEED, dt, duration, sink)
    finally:
        sink.close()
    return [json.loads(line) for line in path.open()]


def _first_above(recs: list[dict], t0: float, dt: float, limit_c: float) -> float | None:
    # a record stamped t_s holds the room at the END of its tick, t_s + dt
    hits = (r["t_s"] + dt - t0 for r in recs if r["t_s"] >= t0 and r["inlet_c"] > limit_c)
    return next(hits, None)


def normal_day(controller: bool, dt: float) -> dict:
    day = _run("day2", controller, dt, outage=False)
    inlets = [r["inlet_c"] for r in day]
    sps = [r["cooling_setpoint_c"] for r in day]
    inside = sum(c.INLET_RECOMMENDED_MIN_C <= t <= c.INLET_RECOMMENDED_MAX_C for t in inlets)
    return {
        "case": "normal_day",
        "controller": controller,
        "dt_s": dt,
        "inlet_mean_c": sum(inlets) / len(inlets),
        "inlet_min_c": min(inlets),
        "inlet_max_c": max(inlets),
        "share_inside_18_27": inside / len(inlets),
        "setpoint_min_c": min(sps),
        "setpoint_max_c": max(sps),
    }


def outage(controller: bool, dt: float) -> dict:
    recs = _run("outage", controller, dt, outage=True)
    before = [r for r in recs if r["t_s"] < OUTAGE_AT_S][-1]
    return {
        "case": "outage",
        "controller": controller,
        "dt_s": dt,
        "inlet_at_outage_c": before["inlet_c"],
        "s_to_27c": _first_above(recs, OUTAGE_AT_S, dt, c.INLET_RECOMMENDED_MAX_C),
        "s_to_32c": _first_above(recs, OUTAGE_AT_S, dt, c.INLET_ALLOWABLE_MAX_C),
    }


def main() -> None:
    results = [f(ctl, dt) for f in (normal_day, outage) for ctl in (False, True) for dt in DTS_S]
    (HERE / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print("SIMULATION ONLY. M7: Troy's controller vs the fixed 13.6 C baseline, seed 1.")
    for s in results:
        who = "controller" if s["controller"] else "fixed     "
        if s["case"] == "normal_day":
            print(
                f"day 2   {who} dt={s['dt_s']:g}s  inlet mean {s['inlet_mean_c']:.2f} C"
                f" (min {s['inlet_min_c']:.2f}, max {s['inlet_max_c']:.2f})"
                f"  inside 18-27 C {100 * s['share_inside_18_27']:.1f} %"
                f"  setpoint {s['setpoint_min_c']:.2f}-{s['setpoint_max_c']:.2f} C"
            )
        else:
            t27, t32 = s["s_to_27c"], s["s_to_32c"]
            print(
                f"outage  {who} dt={s['dt_s']:g}s  inlet at outage {s['inlet_at_outage_c']:.2f} C"
                f"  to 27 C {'never' if t27 is None else f'{t27 / 60:.1f} min'}"
                f"  to 32 C {'never' if t32 is None else f'{t32 / 60:.1f} min'}"
            )


if __name__ == "__main__":
    main()
