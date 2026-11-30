"""W2 live core: command checks, tick-boundary application, and exact replay from the log."""

import math

import pytest

import config as c
from output.sinks import ListSink
from runtime.clock import FakeClock
from runtime.live import LiveEngine, check_command, replay
from runtime.runner import run_paced

DT_S = 60.0
SEED = 1


def _live_run(commands_at: dict[int, list[dict]], n: int) -> tuple[LiveEngine, list[dict]]:
    live = LiveEngine(SEED)
    out = []
    for k in range(n):
        for cmd in commands_at.get(k, []):
            live.submit(cmd)
        out.append(live.step(DT_S))
    return live, out


COMMANDS: dict[int, list[dict]] = {
    5: [{"type": "grid", "state": "out"}, {"type": "load", "scale": 1.4}],
    20: [{"type": "shed", "tier": "AUXILIARY", "level": "shed"}],
    30: [{"type": "setpoint", "value_c": 12.0}, {"type": "grid", "state": "up"}],
    45: [{"type": "grid", "state": "auto"}, {"type": "setpoint", "value_c": None}],
    50: [{"type": "shed", "tier": "AUXILIARY", "level": "auto"}, {"type": "load", "scale": 1.0}],
}


def test_replay_from_the_log_is_identical() -> None:
    live, records = _live_run(COMMANDS, 80)
    assert [e["tick"] for e in live.log] == [5, 5, 20, 30, 30, 45, 45, 50, 50]
    assert replay(live.log, SEED, DT_S, 80) == records


def test_commands_act_from_their_tick_not_before() -> None:
    _, recs = _live_run(COMMANDS, 60)
    assert recs[4]["grid_available"] and not recs[5]["grid_available"]
    assert not recs[29]["grid_available"] and recs[30]["grid_available"]
    assert not recs[19]["rack:RACK-CA2:shed"] and recs[20]["rack:RACK-CA2:shed"]
    assert recs[30]["cooling_setpoint_c"] == 12.0
    assert recs[4]["rack:RACK-AB1:u_frac"] < recs[5]["rack:RACK-AB1:u_frac"]


def test_works_under_the_paced_runner() -> None:
    live = LiveEngine(SEED)
    live.submit({"type": "grid", "state": "out"})
    phys, timing = ListSink(), ListSink()
    run_paced(live, DT_S, 10, 60.0, FakeClock(0.0), phys, timing)
    assert live.log == [{"tick": 0, "type": "grid", "state": "out"}]
    assert not phys.records[0]["grid_available"]


@pytest.mark.parametrize(
    "bad",
    [
        None, "grid", {"type": "grid"}, {"type": "grid", "state": "off"},
        {"type": "grid", "state": "out", "extra": 1},
        {"type": "setpoint", "value_c": c.COOLING_SETPOINT_MIN_C - 0.1},
        {"type": "setpoint", "value_c": math.nan}, {"type": "setpoint", "value_c": True},
        {"type": "load", "scale": c.LIVE_LOAD_SCALE_MAX + 0.01}, {"type": "load", "scale": "1"},
        {"type": "shed", "tier": "CRITICAL", "level": "shed"},
        {"type": "shed", "tier": "AUXILIARY", "level": "off"}, {"type": "reboot"},
    ],
)  # fmt: skip
def test_bad_commands_are_rejected_and_change_nothing(bad: object) -> None:
    live = LiveEngine(SEED)
    with pytest.raises(ValueError):
        live.submit(bad)
    live.step(DT_S)
    assert live.log == []


def test_good_commands_round_trip() -> None:
    for cmds in COMMANDS.values():
        for cmd in cmds:
            assert check_command(cmd) == cmd
