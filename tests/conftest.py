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


# --- M5 room (UPS in series). These call Troy's ups_dispatch, so they SKIP until it exists. ----

M5_DT_S: tuple[float, ...] = (10.0, 60.0)


def _run_m5(dt_s: float, duration_s: float, **kwargs: object) -> tuple[dict, ...]:
    from tests.spec_first import needs

    return needs(_run, scenarios.build_m5_room(**kwargs), dt_s, duration_s)  # type: ignore[arg-type]


@pytest.fixture(scope="session", params=M5_DT_S, ids=lambda d: f"dt={d:g}s")
def m5_outage_run(request: pytest.FixtureRequest) -> tuple[float, tuple[dict, ...]]:
    """2 h run, grid lost at OUTAGE_START_S and never restored (config)."""
    dt_s = request.param
    outages = ((config.OUTAGE_START_S, config.OUTAGE_END_S),)
    return dt_s, _run_m5(dt_s, config.OUTAGE_RUN_S, outages=outages)


@pytest.fixture(scope="session")
def m5_recharge_run() -> tuple[float, tuple[dict, ...]]:
    """Grid up for 1 h with the battery starting half full, so the charging path runs."""
    dt_s = M5_DT_S[1]
    return dt_s, _run_m5(dt_s, config.SECONDS_PER_HOUR, initial_soc_frac=0.5)
