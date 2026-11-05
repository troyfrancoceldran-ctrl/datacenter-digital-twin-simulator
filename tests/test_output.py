"""Output layer: JSONL sink (D7) and INVARIANTS I1."""

import json
import math
from pathlib import Path

import pytest

import config as c
import scenarios
import schema
from engine import Engine
from output.sinks import JsonlSink, ListSink
from tests.names import RACK_TAGS


def _records(n: int) -> list[dict]:
    eng = Engine(scenarios.build_m3_grid_only(), seed=c.MASTER_SEED)
    return [eng.step(60.0) for _ in range(n)]


def test_jsonl_round_trip(tmp_path: Path) -> None:
    recs = _records(5)
    path = tmp_path / "run.jsonl"
    sink = JsonlSink(path)
    for r in recs:
        sink.write(r)
    sink.close()
    lines = path.read_text().splitlines()
    assert len(lines) == len(recs)
    assert [json.loads(line) for line in lines] == recs


def test_jsonl_rejects_nan(tmp_path: Path) -> None:
    sink = JsonlSink(tmp_path / "bad.jsonl")
    with pytest.raises(ValueError):
        sink.write({"x": math.nan})
    sink.close()


def test_list_sink_keeps_records_in_order() -> None:
    sink = ListSink()
    recs = _records(3)
    for r in recs:
        sink.write(r)
    assert sink.records == recs


def test_i1_no_kwh_or_mwh_in_physics_records() -> None:
    keys = set(_records(1)[0]) | set(schema.full_v1_keys(RACK_TAGS))
    assert not [k for k in keys if k.endswith(("_kwh", "_mwh"))]
