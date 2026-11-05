"""Engine, time and determinism: INVARIANTS G1-G5 and SPEC §9 seeding."""

import pytest

import config as c
import scenarios
import schema
from engine import Engine, derive_seed
from output.sinks import ListSink
from tests.names import RACK_TAGS


def _engine() -> Engine:
    return Engine(scenarios.build_m3_grid_only(), seed=c.MASTER_SEED)


@pytest.mark.parametrize("dt_s", [0.1, 1.0, 60.0])
def test_g1_time_is_tick_times_dt_exactly(dt_s: float) -> None:
    eng = _engine()
    for k in range(50):
        r = eng.step(dt_s)
        assert r["tick"] == k
        assert r["t_s"] == k * dt_s  # exact: computed, never accumulated
    assert eng.tick == 50 and eng.t_s == 50 * dt_s


def test_g2_changing_dt_mid_run_raises() -> None:
    eng = _engine()
    eng.step(1.0)
    with pytest.raises(ValueError):
        eng.step(2.0)


@pytest.mark.parametrize("dt_s", [0.0, -1.0, float("nan"), float("inf")])
def test_g2_bad_dt_raises(dt_s: float) -> None:
    with pytest.raises(ValueError):
        _engine().step(dt_s)


def test_g3_same_scenario_seed_and_dt_give_identical_records() -> None:
    a, b = _engine(), _engine()
    assert [a.step(60.0) for _ in range(200)] == [b.step(60.0) for _ in range(200)]


def test_g4_record_has_exactly_the_declared_keys() -> None:
    eng = _engine()
    declared = eng.record_keys()
    assert len(declared) == len(set(declared))
    for _ in range(3):
        r = eng.step(1.0)
        assert list(r) == list(declared)


def test_g4_declared_keys_are_inside_the_full_spec_schema() -> None:
    declared = set(_engine().record_keys())
    full = set(schema.full_v1_keys(RACK_TAGS))
    assert declared <= full, declared - full


def test_g4_every_rack_key_uses_an_sld_tag() -> None:
    rack_keys = [k for k in _engine().record_keys() if k.startswith("rack:")]
    tags = {k.split(":")[1] for k in rack_keys}
    assert tags == set(RACK_TAGS)


def test_g5_long_run_streams_and_keeps_no_history() -> None:
    eng = _engine()
    n = 2000

    class Counter:
        count = 0

        def write(self, record: dict) -> None:
            self.count += 1

        def close(self) -> None:
            pass

    sink = Counter()
    for _ in range(n):
        sink.write(eng.step(1.0))
    assert sink.count == n

    def big_containers(obj: object, depth: int) -> list[str]:
        found: list[str] = []
        for name, val in vars(obj).items():
            if isinstance(val, list | dict | tuple | set) and len(val) >= n:
                found.append(name)
            elif depth > 0 and hasattr(val, "__dict__") and not isinstance(val, type):
                found += [f"{name}.{x}" for x in big_containers(val, depth - 1)]
        return found

    assert big_containers(eng, depth=2) == []


def test_run_helper_writes_every_tick_to_the_sink() -> None:
    sink = ListSink()
    summary = scenarios.run(
        scenarios.build_m3_grid_only(), seed=c.MASTER_SEED, dt_s=60.0, duration_s=3600.0, sink=sink
    )
    assert summary.n_ticks == 60 == len(sink.records)


def test_run_helper_rejects_duration_not_a_multiple_of_dt() -> None:
    with pytest.raises(ValueError):
        scenarios.run(
            scenarios.build_m3_grid_only(), seed=1, dt_s=7.0, duration_s=100.0, sink=ListSink()
        )


def test_derive_seed_is_stable_and_per_component() -> None:
    assert derive_seed(1, "RACK-AB1") == derive_seed(1, "RACK-AB1")
    assert derive_seed(1, "RACK-AB1") != derive_seed(1, "RACK-AB2")
    assert derive_seed(1, "RACK-AB1") != derive_seed(2, "RACK-AB1")
    assert isinstance(derive_seed(1, "x"), int)
