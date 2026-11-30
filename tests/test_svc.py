"""SVC (Troy, 2026-11-30): clamps to its rating, idles with the grid out, and in the room it only
acts without the UPS (the UPS input already draws at power factor 1.00)."""

import math

import pytest

import scenarios
import sizing
from assets.svc import Svc
from output.sinks import ListSink


def test_cancels_within_rating_and_clamps_beyond() -> None:
    s = Svc("SVC-T", 1000.0)
    assert s.compensate(400.0, True) == -400.0
    assert s.compensate(-300.0, True) == 300.0
    assert s.compensate(5000.0, True) == -1000.0
    assert s.compensate(400.0, False) == 0.0


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan, math.inf])
def test_bad_rating_raises(bad: float) -> None:
    with pytest.raises(ValueError):
        Svc("SVC-T", bad)


def test_rating_is_the_racks_design_peak_reactive_power() -> None:
    q = sizing.peak_rack_q_var(scenarios.racks(), scenarios.floor_pdu())
    assert q > 0 and scenarios.svc().rating_var == q


def _run(sc) -> list[dict]:  # type: ignore[no-untyped-def]
    sink = ListSink()
    scenarios.run(sc, 1, 600.0, 6 * 3600.0, sink)
    return sink.records


def test_without_ups_the_svc_brings_grid_q_to_zero() -> None:
    plain, with_svc = (
        _run(scenarios.build_m3_grid_only()),
        _run(scenarios.build_m3_grid_only(with_svc=True)),
    )
    assert all(r["q_grid_var"] > 0 for r in plain)
    for a, b in zip(plain, with_svc, strict=True):
        assert b["q_svc_var"] == pytest.approx(-a["q_grid_var"])
        assert b["q_grid_var"] == pytest.approx(0.0, abs=1e-9)
        assert b["p_grid_w"] == a["p_grid_w"]  # an ideal SVC changes no real power


def test_with_the_ups_the_svc_idles() -> None:
    recs = _run(scenarios.build_m5_room(with_svc=True))
    assert all(r["q_svc_var"] == 0.0 for r in recs)
