"""Soft real-time runner (SPEC §10, ARCHITECTURE_EXTRACT §8): INVARIANTS H1-H5.

All pacing tests use FakeClock, so they are deterministic and take no wall time. The one
MonotonicClock test only checks that real sleeping moves time forward; it asserts no timing bound,
because nothing here is guaranteed (soft real-time, no deadline guarantee).
"""

import ast
import json
from pathlib import Path

import pytest

import config as c
import scenarios
from engine import Engine
from output.sinks import JsonlSink, ListSink
from runtime.clock import FakeClock, MonotonicClock
from runtime.runner import AS_FAST_AS_POSSIBLE, LABEL, TimingSummary, run_paced

ROOT = Path(__file__).resolve().parent.parent
DT_S = 60.0
N_TICKS = 120


def _engine() -> Engine:
    return Engine(scenarios.build_m3_grid_only(), seed=c.MASTER_SEED)


class _CostlyEngine:
    """Wraps an engine and advances a FakeClock inside step(), to inject compute time."""

    def __init__(self, engine: Engine, clock: FakeClock, cost_s: dict[int, float]) -> None:
        self._engine, self._clock, self._cost = engine, clock, cost_s

    def step(self, dt_s: float) -> dict:
        k = self._engine.tick
        record = self._engine.step(dt_s)
        self._clock.advance(self._cost.get(k, 0.0))
        return record


def _run(speed: float, tmp: Path, name: str) -> tuple[bytes, TimingSummary, list[dict]]:
    clock = FakeClock(start_s=1000.0)
    physics = JsonlSink(tmp / f"{name}.jsonl")
    timing = ListSink()
    summary = run_paced(_engine(), DT_S, N_TICKS, speed, clock, physics, timing)
    physics.close()
    return (tmp / f"{name}.jsonl").read_bytes(), summary, timing.records


# --- H1 pacing independence -------------------------------------------------------------------


def test_h1_physics_stream_is_byte_identical_at_every_speed(tmp_path: Path) -> None:
    speeds = (1.0, 10.0, AS_FAST_AS_POSSIBLE)
    streams = [_run(s, tmp_path, f"s{i}")[0] for i, s in enumerate(speeds)]
    assert streams[0] == streams[1] == streams[2]
    assert streams[0].count(b"\n") == N_TICKS


def test_h1_paced_stream_equals_unpaced_engine(tmp_path: Path) -> None:
    paced, _, _ = _run(10.0, tmp_path, "paced")
    eng = _engine()
    direct = "".join(json.dumps(eng.step(DT_S), allow_nan=False) + "\n" for _ in range(N_TICKS))
    assert paced == direct.encode()


# --- H2 absolute deadlines --------------------------------------------------------------------


@pytest.mark.parametrize("speed", [1.0, 10.0, 3.0, 7.0])
def test_h2_deadlines_are_absolute(speed: float, tmp_path: Path) -> None:
    _, _, timing = _run(speed, tmp_path, "h2")
    t0 = 1000.0
    for rec in timing:
        k = rec["tick"]
        assert rec["release_s"] == t0 + k * DT_S / speed  # exact: one multiply, never accumulated


def test_h2_on_time_ticks_start_exactly_at_release(tmp_path: Path) -> None:
    _, summary, timing = _run(10.0, tmp_path, "ontime")
    assert all(rec["lateness_s"] == 0.0 for rec in timing)
    assert summary.overruns == 0


def test_h2_as_fast_as_possible_never_sleeps() -> None:
    clock = FakeClock(start_s=0.0)
    timing = ListSink()
    run_paced(_engine(), DT_S, N_TICKS, AS_FAST_AS_POSSIBLE, clock, ListSink(), timing)
    assert clock.now() == 0.0  # no compute cost injected and no sleep: time never moved
    assert all(rec["release_s"] is None and rec["lateness_s"] is None for rec in timing.records)


# --- H3 overruns are counted, no tick is skipped (D6) -----------------------------------------


def test_h3_injected_overrun_is_counted_and_no_tick_skipped() -> None:
    speed = 10.0
    period = DT_S / speed
    clock = FakeClock(start_s=0.0)
    # Tick 5 takes 3.5 periods: it overruns, and ticks 6-8 start late and catch up.
    eng = _CostlyEngine(_engine(), clock, {5: 3.5 * period})
    physics, timing = ListSink(), ListSink()
    summary = run_paced(eng, DT_S, N_TICKS, speed, clock, physics, timing)

    assert [r["tick"] for r in physics.records] == list(range(N_TICKS))  # D6: none skipped
    by_tick = {r["tick"]: r for r in timing.records}
    assert by_tick[6]["lateness_s"] == pytest.approx(2.5 * period)
    assert by_tick[7]["lateness_s"] == pytest.approx(1.5 * period)
    assert by_tick[8]["lateness_s"] == pytest.approx(0.5 * period)
    assert by_tick[9]["lateness_s"] == 0.0  # caught up
    # Overrun = a tick ends after the next tick's release (ARCHITECTURE_EXTRACT §8). Tick 5 and
    # the catch-up ticks 6 and 7 end late; tick 8 ends before tick 9's release.
    assert [k for k, r in sorted(by_tick.items()) if r["overrun"]] == [5, 6, 7]
    assert summary.overruns == 3
    assert summary.max_lateness_s == pytest.approx(2.5 * period)


def test_h3_summary_counts_and_achieved_speed() -> None:
    speed = 10.0
    clock = FakeClock(start_s=0.0)
    summary = run_paced(_engine(), DT_S, N_TICKS, speed, clock, ListSink(), ListSink())
    assert summary.n_ticks == N_TICKS
    assert summary.sim_s == N_TICKS * DT_S
    # Last tick starts at (N-1) periods; with zero compute the run ends there.
    assert summary.wall_s == pytest.approx((N_TICKS - 1) * DT_S / speed)
    assert summary.label == LABEL


# --- H4 timing stays out of physics records ---------------------------------------------------


def test_h4_timing_keys_never_enter_physics_records(tmp_path: Path) -> None:
    _, _, timing = _run(10.0, tmp_path, "h4")
    physics_keys = set(_engine().record_keys())
    timing_only = set(timing[0]) - {"tick"}
    assert timing_only and not (timing_only & physics_keys)


# --- H5 only runtime/ reads a clock -----------------------------------------------------------


def _reads_clock(path: Path) -> bool:
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import) and any(
            a.name.split(".")[0] in {"time", "datetime"} for a in node.names
        ):
            return True
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and node.module.split(".")[0] in {"time", "datetime"}
        ):
            return True
    return False


def test_h5_only_runtime_reads_a_clock() -> None:
    skip = {"tests", "Jarvis", ".venv", "tools", "runtime"}
    offenders = [
        str(p.relative_to(ROOT))
        for p in ROOT.rglob("*.py")
        if p.relative_to(ROOT).parts[0] not in skip and _reads_clock(p)
    ]
    assert offenders == []


# --- Labels and argument checks ---------------------------------------------------------------


def test_label_says_no_guarantee() -> None:
    assert "soft real-time" in LABEL and "no deadline guarantee" in LABEL


@pytest.mark.parametrize("speed", [0.0, -1.0, float("nan")])
def test_bad_speed_raises(speed: float) -> None:
    with pytest.raises(ValueError):
        run_paced(_engine(), DT_S, 1, speed, FakeClock(0.0), ListSink(), ListSink())


def test_monotonic_clock_moves_forward() -> None:
    clock = MonotonicClock()
    a = clock.now()
    clock.sleep_until(a + 0.001)
    assert clock.now() >= a + 0.001


def test_cli_writes_physics_and_timing_and_prints_label(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from runtime.runner import main

    out = tmp_path / "run.jsonl"
    assert main(["--speed", "max", "--dt", "60", "--duration", "3600", "--out", str(out)]) == 0
    assert out.read_text().count("\n") == 60
    assert Path(f"{out}.timing.jsonl").read_text().count("\n") == 60
    printed = capsys.readouterr().out
    assert "SIMULATION ONLY" in printed and LABEL.upper() in printed


def test_summary_dict_is_json_safe_at_max_speed() -> None:
    from runtime.runner import summary_dict

    s = run_paced(_engine(), DT_S, 3, AS_FAST_AS_POSSIBLE, FakeClock(0.0), ListSink(), ListSink())
    json.dumps(summary_dict(s), allow_nan=False)  # raises if inf or NaN slipped through
