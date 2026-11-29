"""M8: one simulated day's energy and temperature metrics. SIMULATION ONLY.

Day 2 (after a day of warm-up), grid up, dt 60 s, cooling on, fixed setpoint vs Troy's controller.
Metrics from output/metrics.py. Simulated PUE understates a real PUE: no chiller plant, lighting or
UPS-room cooling, and the CRAH fan runs at constant rated power, so both runs draw the same
cooling electricity. One seed: nothing random is simulated here.
The record streams are the same runs as results/m7_controller/raw/day2_*_dt60s.jsonl, so they
are not saved again here.

Reproduce:
    .venv/bin/python results/m8_metrics/measure.py
"""

import dataclasses
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import config as c  # noqa: E402
import scenarios  # noqa: E402
from output import metrics  # noqa: E402
from output.sinks import ListSink  # noqa: E402

HERE = Path(__file__).parent
DT_S = 60.0
DAY_S = 24 * c.SECONDS_PER_HOUR


def main() -> None:
    results = {}
    for name, ctl in (("fixed_setpoint", False), ("troys_controller", True)):
        sink = ListSink()
        sc = scenarios.build_m5_room(cooling=True, controller=ctl)
        scenarios.run(sc, c.MASTER_SEED, DT_S, 2 * DAY_S, sink)
        day2 = [r for r in sink.records if r["t_s"] >= DAY_S]
        results[name] = dataclasses.asdict(metrics.compute(day2, DT_S))
    (HERE / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print("SIMULATION ONLY. M8: day-2 metrics (kWh; simulated PUE excludes chiller and lighting).")
    for name, m in results.items():
        print(
            f"{name:16}  IT {m['it_served_kwh']:.1f}  utility {m['utility_kwh']:.1f}"
            f"  cooling fan {m['cooling_kwh']:.1f}  UPS loss {m['ups_loss_kwh']:.1f}"
            f"  simulated PUE {m['simulated_pue']:.3f}  inlet max {m['inlet_max_c']:.2f} C"
            f"  above 27 C {m['s_above_27c']:g} s  below 18 C {m['s_below_18c']:g} s"
        )


if __name__ == "__main__":
    main()
