"""Live run with what-if controls (W2). SOFT REAL-TIME PACING; NO DEADLINE GUARANTEE.

Software simulation only. This module holds the parts that need no network:
- check_command(): the trust boundary for commands from the page; anything unknown or out of
  range raises ValueError and changes nothing.
- LiveEngine: wraps an Engine for run_paced (M4). Commands queue from any thread and are applied
  only at the start of a tick, then stepped; each applied command is logged with its tick.
- replay(): rebuilds a run from its command log; INVARIANT: same seed, dt and log -> identical
  records (checked in tests/test_live.py).
The HTTP side (page, Server-Sent Events, POST /control) is in runtime/live_server.py.
"""

import math
import queue
from typing import Any

import config as c
import scenarios
from engine import Engine, LiveInputs, Scenario
from output.sinks import Sink

TIERS = tuple(c.TIER_ORDER)
LEVELS = ("on", "capped", "shed")


def _number(v: Any) -> bool:
    return isinstance(v, int | float) and not isinstance(v, bool) and math.isfinite(v)


def check_command(cmd: Any) -> dict[str, Any]:
    """Return a clean copy of a valid command, or raise ValueError."""
    if not isinstance(cmd, dict) or not isinstance(cmd.get("type"), str):
        raise ValueError("command must be an object with a string 'type'")
    kind = cmd["type"]
    if kind == "grid" and cmd.get("state") in ("auto", "out", "up") and len(cmd) == 2:
        return {"type": "grid", "state": cmd["state"]}
    if kind == "setpoint" and set(cmd) == {"type", "value_c"}:
        v = cmd["value_c"]
        if v is None:
            return {"type": "setpoint", "value_c": None}
        if _number(v) and c.COOLING_SETPOINT_MIN_C <= v <= c.COOLING_SETPOINT_MAX_C:
            return {"type": "setpoint", "value_c": float(v)}
    if kind == "load" and set(cmd) == {"type", "scale"}:
        v = cmd["scale"]
        if _number(v) and c.LIVE_LOAD_SCALE_MIN <= v <= c.LIVE_LOAD_SCALE_MAX:
            return {"type": "load", "scale": float(v)}
    if kind == "shed" and set(cmd) == {"type", "tier", "level"}:
        tier, level = cmd["tier"], cmd["level"]
        if tier in TIERS and tier != "CRITICAL" and level in (*LEVELS, "auto"):
            return {"type": "shed", "tier": tier, "level": level}
    raise ValueError(f"rejected command: {cmd!r}")


def apply_command(inputs: LiveInputs, cmd: dict[str, Any]) -> None:
    """Apply a command already checked by check_command()."""
    if cmd["type"] == "grid":
        inputs.grid = cmd["state"]
    elif cmd["type"] == "setpoint":
        inputs.setpoint_c = cmd["value_c"]
    elif cmd["type"] == "load":
        inputs.load_scale = cmd["scale"]
    elif cmd["type"] == "shed":
        if cmd["level"] == "auto":
            inputs.forced.pop(cmd["tier"], None)
        else:
            inputs.forced[cmd["tier"]] = cmd["level"]


def live_scenario(inputs: LiveInputs) -> Scenario:
    """Everything on, as in the W1 showcase, but with the what-ifs wired to ``inputs``."""
    return scenarios.build_m5_room(
        estimator=(scenarios.monitor_noise(), scenarios.ekf_tuning()),
        cooling=True,
        controller=True,
        shedding=True,
        live=inputs,
        with_svc=True,
    )


class LiveEngine:
    """Steppable for run_paced: applies queued commands at tick boundaries, logs them."""

    def __init__(self, seed: int, log_sink: Sink | None = None) -> None:
        self.inputs = LiveInputs()
        self.engine = Engine(live_scenario(self.inputs), seed)
        self._queue: queue.SimpleQueue[dict[str, Any]] = queue.SimpleQueue()
        self._log_sink = log_sink
        self.log: list[dict[str, Any]] = []

    def submit(self, cmd: Any) -> dict[str, Any]:
        """Check and queue a command (any thread). Raises ValueError if it is rejected."""
        clean = check_command(cmd)
        self._queue.put(clean)
        return clean

    def step(self, dt_s: float) -> dict[str, Any]:
        while not self._queue.empty():
            cmd = self._queue.get()
            apply_command(self.inputs, cmd)
            entry = {"tick": self.engine.tick, **cmd}
            self.log.append(entry)
            if self._log_sink is not None:
                self._log_sink.write(entry)
        return self.engine.step(dt_s)


def replay(log: list[dict[str, Any]], seed: int, dt_s: float, n_ticks: int) -> list[dict]:
    """Rebuild a live run from its command log (commands applied at their logged tick)."""
    inputs = LiveInputs()
    engine = Engine(live_scenario(inputs), seed)
    by_tick: dict[int, list[dict[str, Any]]] = {}
    for entry in log:
        by_tick.setdefault(entry["tick"], []).append(check_command(
            {k: v for k, v in entry.items() if k != "tick"}))  # fmt: skip
    records = []
    for k in range(n_ticks):
        for cmd in by_tick.get(k, []):
            apply_command(inputs, cmd)
        records.append(engine.step(dt_s))
    return records


def check_folder(folder: str, seed: int, dt_s: float, warmup_ticks: int) -> tuple[int, int]:
    """Rebuild a saved live run (runtime.live_server --out) and compare it tick by tick.

    Returns (ticks compared, ticks that differ)."""
    import json
    from pathlib import Path

    out = Path(folder)
    log = [json.loads(x) for x in (out / "commands.jsonl").read_text().splitlines()]
    live = [json.loads(x) for x in (out / "records.jsonl").read_text().splitlines()]
    rebuilt = replay(log, seed, dt_s, warmup_ticks + len(live))[warmup_ticks:]
    differ = sum(json.loads(json.dumps(a)) != b for a, b in zip(rebuilt, live, strict=True))
    return len(live), differ


if __name__ == "__main__":
    import sys

    folder = sys.argv[1] if len(sys.argv) > 1 else "live_run"
    # shortcut: assumes the server ran with its default --dt 10 and --seed; add flags if those vary
    n, bad = check_folder(folder, c.MASTER_SEED, 10.0, round(24 * c.SECONDS_PER_HOUR / 10.0))
    print(f"SIMULATION ONLY. Replayed {n} live ticks from {folder}/: {bad} differ.")
    raise SystemExit(1 if bad else 0)
