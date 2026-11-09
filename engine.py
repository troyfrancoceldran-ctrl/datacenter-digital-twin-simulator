"""Engine: owns the tick counter and time, calls the bus once per step (SPEC §5, §8, §9).
Software simulation only.

Re-derived (pattern only; D9) from Jarvis/lunar_microgrid_sim/simulation_engine.py, where time is
``i * dt`` and never accumulated. Differences:

- ``step(dt_s)`` advances one tick and returns its record; the engine keeps no history (a sink
  does, INVARIANTS G5). Looping and pacing belong to scenarios.run and runtime/ (M4).
- dt_s is fixed by the first call; a different value later raises ValueError (G2).
- The master seed is used: each component gets its own seed derived from (seed, name) by SHA-256,
  stable across Python runs (unlike hash()). This avoids the lunar unused-seed defect
  (ARCHITECTURE_EXTRACT §6). v1 has no randomness yet, so no component asks for one.
"""

import hashlib
import math
from collections.abc import Sequence
from dataclasses import dataclass

import schema
from assets.base_asset import Load, PowerSource
from assets.battery import LiIonPack
from assets.pdu import FloorPdu
from assets.ups import Ups
from bus import Bus, DispatchFn, Record


def derive_seed(master_seed: int, component: str) -> int:
    digest = hashlib.sha256(f"{master_seed}:{component}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


@dataclass(frozen=True)
class Scenario:
    """A wired room, built only by scenarios.py (the composition root)."""

    name: str
    grid: PowerSource
    racks: Sequence[Load]
    floor_pdu: FloorPdu
    ups: Ups | None = None
    battery: LiIonPack | None = None
    dispatch: DispatchFn | None = None
    tier_order: Sequence[str] = ()


class Engine:
    def __init__(self, scenario: Scenario, seed: int) -> None:
        self._scenario = scenario
        self._seed = seed
        self._bus = Bus(
            scenario.grid,
            scenario.racks,
            scenario.floor_pdu,
            ups=scenario.ups,
            battery=scenario.battery,
            dispatch=scenario.dispatch,
            tier_order=scenario.tier_order,
        )
        self._tick = 0
        self._dt_s: float | None = None

    @property
    def tick(self) -> int:
        return self._tick

    @property
    def t_s(self) -> float:
        return self._tick * (self._dt_s or 0.0)

    @property
    def seed(self) -> int:
        return self._seed

    def component_seed(self, component: str) -> int:
        return derive_seed(self._seed, component)

    def record_keys(self) -> tuple[str, ...]:
        return (*schema.TIME_KEYS, *self._bus.record_keys())

    def step(self, dt_s: float) -> Record:
        if not (math.isfinite(dt_s) and dt_s > 0.0):
            raise ValueError(f"dt_s must be a positive finite number, got {dt_s}")
        if self._dt_s is None:
            self._dt_s = dt_s
        elif dt_s != self._dt_s:
            raise ValueError(f"dt_s changed mid-run: {self._dt_s} -> {dt_s}")
        tick = self._tick
        t_s = tick * dt_s
        record: Record = {"tick": tick, "t_s": t_s, **self._bus.step(tick, t_s, dt_s)}
        self._tick += 1
        return record
