"""M4 measurement: pacing jitter of the soft real-time runner on a real clock.

SIMULATION ONLY. SOFT REAL-TIME PACING; NO DEADLINE GUARANTEE. Numbers depend on this machine,
its load at the time and the OS scheduler; they describe one run on one laptop, nothing more.

What it does:
- runs the M3 grid-only scenario for N_TICKS ticks of DT_S at speeds 1x, 10x and as fast as
  possible, REPEATS times each, with MonotonicClock;
- saves each run's timing records to raw/<speed>_rep<r>.timing.jsonl;
- hashes each run's physics stream (SHA-256 of the JSONL bytes) instead of saving it, and checks
  every hash is identical (INVARIANTS H1 on a real clock);
- writes summary.json and prints the summaries.

Reproduce (about 3.5 min wall):
    .venv/bin/python results/m4_jitter/measure.py
"""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import config as c  # noqa: E402
import scenarios  # noqa: E402
from engine import Engine  # noqa: E402
from output.sinks import JsonlSink  # noqa: E402
from runtime.clock import MonotonicClock  # noqa: E402
from runtime.runner import (  # noqa: E402
    AS_FAST_AS_POSSIBLE,
    format_summary,
    run_paced,
    summary_dict,
)

# Measurement design (chosen before running; not tuned):
DT_S = 0.1  # small step so 1x gives many ticks per wall second
N_TICKS = 600  # 60 s of wall time at 1x
REPEATS = 3
SPEEDS = (("1x", 1.0), ("10x", 10.0), ("max", AS_FAST_AS_POSSIBLE))

HERE = Path(__file__).resolve().parent


class Sha256Sink:
    def __init__(self) -> None:
        self._h = hashlib.sha256()

    def write(self, record: dict[str, Any]) -> None:
        self._h.update((json.dumps(record, allow_nan=False) + "\n").encode())

    def close(self) -> None:
        pass

    def hexdigest(self) -> str:
        return self._h.hexdigest()


def main() -> int:
    raw = HERE / "raw"
    raw.mkdir(exist_ok=True)
    runs = []
    for rep in range(1, REPEATS + 1):
        for tag, speed in SPEEDS:
            physics = Sha256Sink()
            timing = JsonlSink(raw / f"{tag}_rep{rep}.timing.jsonl")
            engine = Engine(scenarios.build_m3_grid_only(), seed=c.MASTER_SEED)
            s = run_paced(engine, DT_S, N_TICKS, speed, MonotonicClock(), physics, timing)
            timing.close()
            print(f"--- {tag}, repeat {rep}")
            print(format_summary(s))
            print(f"  physics sha256 {physics.hexdigest()}")
            runs.append({"tag": tag, "repeat": rep, "physics_sha256": physics.hexdigest(),
                         **summary_dict(s)})  # fmt: skip
    hashes = {r["physics_sha256"] for r in runs}
    identical = len(hashes) == 1
    print(f"physics stream identical across all {len(runs)} runs: {identical}")
    (HERE / "summary.json").write_text(
        json.dumps(
            {
                "design": {"dt_s": DT_S, "n_ticks": N_TICKS, "repeats": REPEATS},
                "physics_identical_across_runs": identical,
                "runs": runs,
            },
            indent=2,
            allow_nan=False,
        )
        + "\n"  # fmt: skip
    )
    return 0 if identical else 1


if __name__ == "__main__":
    sys.exit(main())
