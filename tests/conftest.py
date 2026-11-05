"""Shared, session-scoped full runs (INVARIANTS rule 7: read-only; mutating tests build fresh)."""

import pytest

import config
import scenarios
from engine import Engine

# Two step sizes for every conservation check (INVARIANTS class D).
DAY_DT_S: tuple[float, ...] = (60.0, 300.0)


def _run(scenario: scenarios.Scenario, dt_s: float, duration_s: float) -> tuple[dict, ...]:
    engine = Engine(scenario, seed=config.MASTER_SEED)
    n = round(duration_s / dt_s)
    return tuple(engine.step(dt_s) for _ in range(n))


@pytest.fixture(scope="session", params=DAY_DT_S, ids=lambda d: f"dt={d:g}s")
def day_run(request: pytest.FixtureRequest) -> tuple[float, tuple[dict, ...]]:
    """One normal day, grid always available (M3 skeleton, no UPS)."""
    dt_s = request.param
    return dt_s, _run(scenarios.build_m3_grid_only(), dt_s, config.DAY_RUN_S)


@pytest.fixture(scope="session")
def outage_run() -> tuple[float, tuple[dict, ...]]:
    """Grid outage with no UPS yet: every rack loses power for the window."""
    dt_s = DAY_DT_S[0]
    scenario = scenarios.build_m3_grid_only(outages=((config.OUTAGE_START_S, config.OUTAGE_END_S),))
    return dt_s, _run(scenario, dt_s, config.OUTAGE_RUN_S)
