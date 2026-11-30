"""Local server for the live page (W2). SOFT REAL-TIME PACING; NO DEADLINE GUARANTEE.

Software simulation only. Standard library only (http.server). Binds to 127.0.0.1: it is a local
demo, not a service. Routes:
    GET  /            the web/ page (open /?live for live mode)
    GET  /meta        racks, limits, config sources, dt and speed (JSON)
    GET  /events      Server-Sent Events: one "tick" and one "timing" message per tick
    POST /control     a what-if command (JSON, application/json only, <= 1 kB), see runtime/live.py
The run: one simulated day of warm-up as fast as possible (not streamed), then the paced run from
00:00 on day 2 with commands applied at tick boundaries. Records, timing and the command log are
written as JSONL to --out, so the run can be replayed (runtime/live.replay).

    python -m runtime.live_server --speed 60
"""

import argparse
import json
import math
import threading
from collections.abc import Sequence
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Empty, SimpleQueue
from typing import Any

import config as c
from output.sinks import JsonlSink, Sink
from runtime.clock import MonotonicClock
from runtime.live import LiveEngine
from runtime.runner import LABEL, run_paced
from tools.export_replay import FIELDS, SOURCED, config_sources

ROOT = Path(__file__).resolve().parents[1]
SPEEDS = (1.0, 10.0, 60.0, 300.0)
MAX_BODY = 1024
DAY_S = 24 * c.SECONDS_PER_HOUR


class Broadcast:
    """Sink that fans each record out to every connected page (one queue per client)."""

    def __init__(self, kind: str, keys: Sequence[str] | None, hub: "Hub") -> None:
        self._kind, self._keys, self._hub = kind, keys, hub

    def write(self, record: dict[str, Any]) -> None:
        body = record if self._keys is None else {k: record[k] for k in self._keys}
        self._hub.publish({"kind": self._kind, **body})

    def close(self) -> None:
        pass


class Hub:
    """Fans messages out to every page; a page that connects late (or reloads) first gets the
    whole run so far, so its charts are never empty mid-run."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._clients: list[SimpleQueue[str]] = []
        self._history: list[str] = []  # shortcut: whole run in memory (~25 MB per day at 10 s)

    def subscribe(self) -> SimpleQueue[str]:
        q: SimpleQueue[str] = SimpleQueue()
        with self._lock:
            for line in self._history:
                q.put(line)
            self._clients.append(q)
        return q

    def unsubscribe(self, q: SimpleQueue[str]) -> None:
        with self._lock:
            self._clients.remove(q)

    def publish(self, msg: dict[str, Any]) -> None:
        line = json.dumps(msg, allow_nan=False)
        with self._lock:
            self._history.append(line)
            for q in self._clients:
                q.put(line)


class Tee:
    def __init__(self, *sinks: Sink) -> None:
        self._sinks = sinks

    def write(self, record: dict[str, Any]) -> None:
        for s in self._sinks:
            s.write(record)

    def close(self) -> None:
        for s in self._sinks:
            s.close()


def meta(dt_s: float, speed: float, start_t_s: float) -> dict[str, Any]:
    return {
        "label": "SIMULATION ONLY - live run, not a real data center or real telemetry",
        "timing_label": LABEL,
        "dt_s": dt_s,
        "speed": speed,
        "start_t_s": start_t_s,
        "racks": [{"tag": t, "branch": b, "tier": tier} for t, b, tier, _ in c.RACKS],
        "limits": {
            "ups_rated_w": c.UPS_RATED_W,
            "soc_floor": c.BATT_SOC_MIN_FRAC,
            "inlet_min_c": c.INLET_RECOMMENDED_MIN_C,
            "inlet_max_c": c.INLET_RECOMMENDED_MAX_C,
            "inlet_allowable_max_c": c.INLET_ALLOWABLE_MAX_C,
            "v_ll_utility_v": c.V_LL_UTILITY_V,
            "setpoint_min_c": c.COOLING_SETPOINT_MIN_C,
            "setpoint_max_c": c.COOLING_SETPOINT_MAX_C,
            "load_scale_min": c.LIVE_LOAD_SCALE_MIN,
            "load_scale_max": c.LIVE_LOAD_SCALE_MAX,
        },
        "sources": config_sources(SOURCED),
    }


class Handler(SimpleHTTPRequestHandler):
    live: LiveEngine
    hub: Hub
    meta_json: bytes

    def log_message(self, format: str, *args: Any) -> None:  # keep the console readable
        pass

    def _json(self, code: int, obj: Any) -> None:
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/meta":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(self.meta_json)))
            self.end_headers()
            self.wfile.write(self.meta_json)
        elif self.path == "/events":
            self._events()
        else:
            super().do_GET()

    def _events(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        q = self.hub.subscribe()
        try:
            while True:
                try:
                    line = q.get(timeout=15)
                    self.wfile.write(f"data: {line}\n\n".encode())
                except Empty:
                    self.wfile.write(b": keep-alive\n\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            self.hub.unsubscribe(q)

    def do_POST(self) -> None:
        if self.path != "/control":
            self._json(404, {"error": "not found"})
            return
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self._json(415, {"error": "send application/json"})  # also blocks cross-site forms
            return
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 < length <= MAX_BODY:
            self._json(413, {"error": f"body must be 1-{MAX_BODY} bytes"})
            return
        try:
            cmd = self.live.submit(json.loads(self.rfile.read(length)))
        except (ValueError, json.JSONDecodeError) as exc:
            self._json(400, {"error": str(exc)})
            return
        self._json(200, {"ok": True, "queued": cmd})


def serve(speed: float, dt_s: float, hours: float, seed: int, out: Path, port: int,
          warmup_s: float = DAY_S) -> tuple[ThreadingHTTPServer, threading.Thread]:  # fmt: skip
    """Warm up, start the paced run in a thread and return the (not yet serving) server."""
    if not (speed in SPEEDS or math.isinf(speed)):
        raise ValueError(f"speed must be one of {SPEEDS}")
    out.mkdir(parents=True, exist_ok=True)
    hub = Hub()
    commands = JsonlSink(str(out / "commands.jsonl"), flush_each=True)
    live = LiveEngine(seed, log_sink=commands)
    for _ in range(round(warmup_s / dt_s)):  # day 1, not streamed, no commands yet
        live.step(dt_s)
    keys = ("t_s", *FIELDS)
    physics = Tee(
        JsonlSink(str(out / "records.jsonl"), flush_each=True), Broadcast("tick", keys, hub)
    )
    timing = Tee(
        JsonlSink(str(out / "timing.jsonl"), flush_each=True), Broadcast("timing", None, hub)
    )
    n_ticks = round(hours * c.SECONDS_PER_HOUR / dt_s)

    def run() -> None:
        try:
            run_paced(live, dt_s, n_ticks, speed, MonotonicClock(), physics, timing)
        finally:
            for s in (physics, timing, commands):
                s.close()

    handler = partial(Handler, directory=str(ROOT / "web"))
    Handler.live, Handler.hub = live, hub
    Handler.meta_json = json.dumps(meta(dt_s, speed, warmup_s)).encode()
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    server.daemon_threads = True
    return server, threading.Thread(target=run, daemon=True)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=f"Live page for the simulation ({LABEL}).")
    ap.add_argument("--speed", type=float, default=60.0, choices=SPEEDS)
    ap.add_argument("--dt", type=float, default=10.0, help="time step, s")
    ap.add_argument("--hours", type=float, default=24.0, help="live run length, simulated hours")
    ap.add_argument("--seed", type=int, default=c.MASTER_SEED)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--out", type=Path, default=Path("live_run"), help="folder for the JSONL logs")
    args = ap.parse_args(argv)
    print("SIMULATION ONLY. Warming up one simulated day...")
    server, sim = serve(args.speed, args.dt, args.hours, args.seed, args.out, args.port)
    sim.start()
    print(f"Live page: http://127.0.0.1:{args.port}/?live  ({LABEL}). Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
    print(f"Logs in {args.out}/ (records, timing, commands): replay with runtime.live.replay.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
