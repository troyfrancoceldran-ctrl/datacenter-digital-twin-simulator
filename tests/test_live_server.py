"""W2 server: /meta, /control checks, the event stream and the logs, on a real localhost port."""

import json
import math
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from runtime import live_server as ls


@pytest.fixture
def server(tmp_path: Path):  # type: ignore[no-untyped-def]
    # a short, unpaced run (no warm-up) so the test is fast; port 0 picks a free port
    srv, sim = ls.serve(math.inf, 60.0, 1.0, 1, tmp_path, 0, warmup_s=0.0)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", sim, tmp_path
    srv.shutdown()


def _post(url: str, body: bytes, ctype: str = "application/json") -> tuple[int, dict]:
    req = urllib.request.Request(url + "/control", data=body, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_meta_and_page(server) -> None:  # type: ignore[no-untyped-def]
    url, _, _ = server
    meta = json.loads(urllib.request.urlopen(url + "/meta", timeout=5).read())
    assert "SIMULATION" in meta["label"] and meta["dt_s"] == 60.0
    assert b"<title>" in urllib.request.urlopen(url + "/", timeout=5).read()


def test_control_accepts_good_and_rejects_bad(server) -> None:  # type: ignore[no-untyped-def]
    url, _, _ = server
    assert _post(url, b'{"type": "grid", "state": "out"}')[0] == 200
    assert _post(url, b'{"type": "grid", "state": "off"}')[0] == 400
    assert _post(url, b"not json")[0] == 400
    assert _post(url, b'{"type": "grid", "state": "out"}', "text/plain")[0] == 415
    assert _post(url, b"x" * (ls.MAX_BODY + 1))[0] == 413


def test_events_stream_ticks_and_logs_are_written(server) -> None:  # type: ignore[no-untyped-def]
    url, sim, out = server
    stream = urllib.request.urlopen(url + "/events", timeout=5)
    _post(url, b'{"type": "grid", "state": "out"}')
    sim.start()
    kinds, ticks = set(), []
    for raw in stream:
        line = raw.decode().strip()
        if line.startswith("data: "):
            msg = json.loads(line[6:])
            kinds.add(msg["kind"])
            if msg["kind"] == "tick":
                ticks.append(msg)
        if len(ticks) >= 3 and "timing" in kinds:
            break
    assert ticks[0]["grid_available"] is False  # the command acted from tick 0
    sim.join(timeout=10)
    log = [json.loads(x) for x in (out / "commands.jsonl").read_text().splitlines()]
    assert log == [{"tick": 0, "type": "grid", "state": "out"}]
    assert len((out / "records.jsonl").read_text().splitlines()) == 60


def test_bad_speed_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        ls.serve(7.0, 60.0, 1.0, 1, tmp_path, 0, warmup_s=0.0)


def test_late_page_gets_the_run_so_far(server) -> None:  # type: ignore[no-untyped-def]
    url, sim, _ = server
    sim.start()
    sim.join(timeout=10)  # the whole (short) run finishes before this page connects
    stream = urllib.request.urlopen(url + "/events", timeout=5)
    ticks = 0
    for raw in stream:
        line = raw.decode().strip()
        if line.startswith("data: ") and json.loads(line[6:])["kind"] == "tick":
            ticks += 1
            if ticks == 60:
                break
    assert ticks == 60


def test_command_log_is_on_disk_before_the_run_ends(server) -> None:  # type: ignore[no-untyped-def]
    # the server can be stopped at any time; the log must already be readable (replayable)
    url, _, out = server
    _post(url, b'{"type": "load", "scale": 1.2}')
    ls.Handler.live.step(60.0)  # one tick applies the queued command; the run is not closed
    log = (out / "commands.jsonl").read_text().splitlines()
    assert [json.loads(x) for x in log] == [{"tick": 0, "type": "load", "scale": 1.2}]


def test_saved_live_run_replays_identically(server) -> None:  # type: ignore[no-untyped-def]
    from runtime.live import check_folder

    url, sim, out = server
    _post(url, b'{"type": "grid", "state": "out"}')
    sim.start()
    sim.join(timeout=10)
    assert check_folder(str(out), 1, 60.0, 0) == (60, 0)
