"""Soft real-time runner: calls engine.step(dt_s) on a wall-clock schedule (SPEC §10, M4).

SOFT REAL-TIME PACING; NO DEADLINE GUARANTEE. This is a software simulation on a desktop OS. The
runner measures lateness and overruns; it does not prevent them.

New file, following the proposal in ARCHITECTURE_EXTRACT §8 (the lunar sim has no paced runner):

- Release time of tick k: release_k = t0 + k * dt_s / speed, computed with one multiply, never by
  adding periods, so there is no drift (INVARIANTS H2).
- Per tick: sleep_until(release_k) -> start -> engine.step(dt_s) -> end.
  lateness = start - release_k; compute = end - start; overrun if end > release_{k+1}.
- Overrun policy (D6): no physics tick is ever skipped. Late ticks run back-to-back until the
  runner catches up, and the lag is reported.
- speed = AS_FAST_AS_POSSIBLE (infinity): no sleeping; release and lateness are recorded as None.
- Physics records go to the physics sink unchanged; timing goes only to the timing sink, so the
  physics stream is identical at every speed (H1, H4).

Command line (D7: stdout summary plus JSONL files):
    python -m runtime.runner --speed 10 --duration 600 --out results/run.jsonl
"""

import argparse
import math
import platform
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Any, Protocol

from output.sinks import JsonlSink, Sink
from runtime.clock import Clock, MonotonicClock

AS_FAST_AS_POSSIBLE = math.inf
LABEL = "soft real-time pacing; no deadline guarantee"


class Steppable(Protocol):
    def step(self, dt_s: float) -> dict[str, Any]: ...


@dataclass(frozen=True)
class TimingSummary:
    label: str
    platform: str
    speed: float
    dt_s: float
    n_ticks: int
    sim_s: float
    wall_s: float
    achieved_speed: float | None
    overruns: int
    late_ticks: int
    lateness_p50_s: float | None
    lateness_p95_s: float | None
    lateness_p99_s: float | None
    max_lateness_s: float | None
    compute_p50_s: float
    compute_p95_s: float
    compute_max_s: float


def _percentile(sorted_vals: Sequence[float], q: float) -> float:
    """Nearest-rank percentile, q in (0, 100]."""
    rank = max(1, math.ceil(q / 100 * len(sorted_vals)))
    return sorted_vals[rank - 1]


def platform_label() -> str:
    return f"{platform.system()} {platform.release()}, Python {platform.python_version()}"


def run_paced(
    engine: Steppable,
    dt_s: float,
    n_ticks: int,
    speed: float,
    clock: Clock,
    physics_sink: Sink,
    timing_sink: Sink,
) -> TimingSummary:
    if math.isnan(speed) or speed <= 0:
        raise ValueError(f"speed must be > 0 (or AS_FAST_AS_POSSIBLE), got {speed}")
    if n_ticks < 1:
        raise ValueError("n_ticks must be at least 1")
    paced = not math.isinf(speed)

    t0 = clock.now()
    lateness: list[float] = []
    compute: list[float] = []
    overruns = 0
    for k in range(n_ticks):
        release = t0 + k * dt_s / speed if paced else None  # H2: exactly this expression
        if release is not None:
            clock.sleep_until(release)
        start = clock.now()
        record = engine.step(dt_s)
        end = clock.now()
        physics_sink.write(record)

        late = start - release if release is not None else None
        overrun = paced and end > t0 + (k + 1) * dt_s / speed
        overruns += int(overrun)
        compute.append(end - start)
        if late is not None:
            lateness.append(late)
        timing_sink.write(
            {
                "tick": k,
                "release_s": release,
                "start_s": start,
                "lateness_s": late,
                "compute_s": end - start,
                "overrun": overrun,
            }
        )
    wall_s = clock.now() - t0
    sim_s = n_ticks * dt_s

    lat = sorted(lateness)
    comp = sorted(compute)
    return TimingSummary(
        label=LABEL,
        platform=platform_label(),
        speed=speed,
        dt_s=dt_s,
        n_ticks=n_ticks,
        sim_s=sim_s,
        wall_s=wall_s,
        achieved_speed=sim_s / wall_s if wall_s > 0 else None,
        overruns=overruns,
        late_ticks=sum(1 for x in lat if x > 0),
        lateness_p50_s=_percentile(lat, 50) if lat else None,
        lateness_p95_s=_percentile(lat, 95) if lat else None,
        lateness_p99_s=_percentile(lat, 99) if lat else None,
        max_lateness_s=lat[-1] if lat else None,
        compute_p50_s=_percentile(comp, 50),
        compute_p95_s=_percentile(comp, 95),
        compute_max_s=comp[-1],
    )


def format_summary(s: TimingSummary) -> str:
    def ms(x: float | None) -> str:
        return "n/a" if x is None else f"{x * 1e3:.3f} ms"

    speed = "as fast as possible" if math.isinf(s.speed) else f"{s.speed:g}x"
    achieved = "n/a" if s.achieved_speed is None else f"{s.achieved_speed:.2f}x"
    return "\n".join(
        [
            f"SIMULATION ONLY. {s.label.upper()} ({s.platform})",
            f"  speed {speed}, dt {s.dt_s:g} s, {s.n_ticks} ticks, "
            f"{s.sim_s:g} s simulated in {s.wall_s:.3f} s wall (achieved {achieved})",
            f"  overruns {s.overruns}, late ticks {s.late_ticks}",
            f"  lateness p50 {ms(s.lateness_p50_s)}, p95 {ms(s.lateness_p95_s)}, "
            f"p99 {ms(s.lateness_p99_s)}, max {ms(s.max_lateness_s)}",
            f"  compute  p50 {ms(s.compute_p50_s)}, p95 {ms(s.compute_p95_s)}, "
            f"max {ms(s.compute_max_s)}",
        ]
    )


def summary_dict(s: TimingSummary) -> dict[str, Any]:
    d = asdict(s)
    d["speed"] = "as_fast_as_possible" if math.isinf(s.speed) else s.speed  # JSON has no inf
    return d


def main(argv: Sequence[str] | None = None) -> int:
    import config as c  # local: keeps the module importable without side effects
    import scenarios
    from engine import Engine

    ap = argparse.ArgumentParser(description=f"Paced M3 skeleton run ({LABEL}).")
    ap.add_argument("--speed", default="1", help="1, 10, ... or 'max' for as fast as possible")
    ap.add_argument("--dt", type=float, default=c.DT_S, help="time step, s")
    ap.add_argument("--duration", type=float, required=True, help="simulated time, s")
    ap.add_argument("--seed", type=int, default=c.MASTER_SEED)
    ap.add_argument("--out", required=True, help="physics JSONL path")
    ap.add_argument("--timing-out", help="timing JSONL path (default: <out>.timing.jsonl)")
    args = ap.parse_args(argv)

    speed = AS_FAST_AS_POSSIBLE if args.speed == "max" else float(args.speed)
    n = round(args.duration / args.dt)
    if n < 1 or not math.isclose(n * args.dt, args.duration, rel_tol=1e-12):
        raise SystemExit(f"duration {args.duration} s is not a whole number of {args.dt} s ticks")
    timing_path = args.timing_out or f"{args.out}.timing.jsonl"
    physics, timing = JsonlSink(args.out), JsonlSink(timing_path)
    try:
        engine = Engine(scenarios.build_m3_grid_only(), seed=args.seed)
        summary = run_paced(engine, args.dt, n, speed, MonotonicClock(), physics, timing)
    finally:
        physics.close()
        timing.close()
    print(format_summary(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
