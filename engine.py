"""Engine: owns the tick counter and time, calls the bus once per step (SPEC §5, §8, §9).
Software simulation only.

Re-derived (pattern only; D9) from Jarvis/lunar_microgrid_sim/simulation_engine.py, where time is
``i * dt`` and never accumulated. Differences:

- ``step(dt_s)`` advances one tick and returns its record; the engine keeps no history (a sink
  does, INVARIANTS G5). Looping and pacing belong to scenarios.run and runtime/ (M4).
- dt_s is fixed by the first call; a different value later raises ValueError (G2).
- The master seed is used: each component gets its own seed derived from (seed, name) by SHA-256,
  stable across Python runs (unlike hash()). This avoids the lunar unused-seed defect
  (ARCHITECTURE_EXTRACT §6). Only the battery instrument (M5b) asks for one.
- Optional SoC estimator (M5b): after each bus step the engine reads the battery through the
  instrument and updates Troy's EKF. The estimate is an observation, so it lives here, not in the
  bus; it never feeds back into the physics yet (M5c will act on it).
- Optional cooling and room thermal (M6, SPEC §5 steps 5-6): the CRAH reads the START-of-tick
  return air (one-tick lag, D12) and runs only while the grid is up (D20); Troy's thermal model
  then takes IT served + transformer + PDU losses as room heat (D21). The room starts at the
  supply temperature and settles within minutes. The thermal state lives here: the bus keeps
  none between ticks.
"""

import hashlib
import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

import schema
from assets.base_asset import Load, PowerSource
from assets.battery import LiIonPack
from assets.battery_instrument import BatteryInstrument
from assets.cooling_unit import CoolingUnit
from assets.pdu import FloorPdu
from assets.svc import Svc
from assets.ups import Ups
from bus import Bus, DispatchFn, Record
from control.base import Observation, SetpointController, ShedController, ShedObservation
from estimation.ekf import Ekf
from model import thermal


def derive_seed(master_seed: int, component: str) -> int:
    digest = hashlib.sha256(f"{master_seed}:{component}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


@dataclass
class LiveInputs:
    """What-if inputs for the live page (W2). Changed only between ticks (runtime/live.py), and
    logged with their tick so a live run can be rebuilt exactly. Defaults change nothing."""

    grid: str = "auto"  # "auto" (outage schedule), "out" or "up"
    setpoint_c: float | None = None  # None: the setpoint controller (or fixed setpoint) decides
    load_scale: float = 1.0  # multiplies server utilisation (capped at 1.0)
    forced: dict[str, str] = field(default_factory=dict)  # tier -> "on" | "capped" | "shed"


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
    ekf: Ekf | None = None
    # built by scenarios.py (A5); the engine only supplies the seeded RNG (SPEC §9)
    instrument: Callable[[random.Random], BatteryInstrument] | None = None
    cooling: CoolingUnit | None = None
    supply_setpoint_c: float | None = None  # fixed setpoint, or the controller's first one
    setpoint_controller: SetpointController | None = None  # M7; None = fixed setpoint
    shed_controller: ShedController | None = None  # M5c; acts on the EKF estimate if present
    cap_u_frac: float = 1.0  # utilisation a capped rack's servers are held at (M5c)
    live: LiveInputs | None = None  # W2 what-ifs; grid and load hooks are built by scenarios.py
    svc: Svc | None = None  # optional SVC at the utility point (Troy, 2026-11-30)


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
            shedding=scenario.shed_controller is not None,
            cap_u_frac=scenario.cap_u_frac,
            svc=scenario.svc,
        )
        self._tick = 0
        self._dt_s: float | None = None
        self._instrument: BatteryInstrument | None = None
        if (scenario.ekf is None) != (scenario.instrument is None):
            raise ValueError("give the EKF and the battery instrument together, or neither")
        if scenario.instrument is not None:
            if scenario.battery is None:
                raise ValueError("an SoC estimator needs a battery")
            rng = random.Random(self.component_seed("battery_instrument"))
            self._instrument = scenario.instrument(rng)
        if (scenario.cooling is None) != (scenario.supply_setpoint_c is None):
            raise ValueError("give the cooling unit and its supply setpoint together, or neither")
        self._room: thermal.ThermalState | None = None
        if scenario.supply_setpoint_c is not None:
            self._room = thermal.initial_state(scenario.supply_setpoint_c)
        if scenario.setpoint_controller is not None and scenario.cooling is None:
            raise ValueError("a setpoint controller needs the cooling unit")
        self._setpoint_c = scenario.supply_setpoint_c
        if scenario.shed_controller is not None and scenario.battery is None:
            raise ValueError("the shedding controller needs a battery")
        # least important tier first, so it is the first to be shed
        tiers = [
            t for t in reversed(scenario.tier_order) if any(r.tier == t for r in scenario.racks)
        ]
        self._levels = {t: "on" for t in tiers}
        self._last_change_t_s = -math.inf
        self._last_heat_w = 0.0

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
        est = schema.ESTIMATOR_KEYS if self._instrument is not None else ()
        room = (*schema.COOLING_KEYS, *schema.THERMAL_KEYS) if self._room is not None else ()
        return (*schema.TIME_KEYS, *self._bus.record_keys(), *est, *room)

    def step(self, dt_s: float) -> Record:
        if not (math.isfinite(dt_s) and dt_s > 0.0):
            raise ValueError(f"dt_s must be a positive finite number, got {dt_s}")
        if self._dt_s is None:
            self._dt_s = dt_s
        elif dt_s != self._dt_s:
            raise ValueError(f"dt_s changed mid-run: {self._dt_s} -> {dt_s}")
        tick = self._tick
        t_s = tick * dt_s
        actions = self._shed_actions(tick, t_s, dt_s)
        record: Record = {"tick": tick, "t_s": t_s, **self._bus.step(tick, t_s, dt_s, actions)}
        ekf, battery = self._scenario.ekf, self._scenario.battery
        if self._instrument is not None and ekf is not None and battery is not None:
            i_a, v_v = self._instrument.read(battery)
            record["batt_soc_est_frac"] = ekf.update(i_a, v_v, dt_s)
            record["batt_soc_est_var"] = ekf.variance
        cooling, setpoint = self._scenario.cooling, self._setpoint_c
        if self._room is not None and cooling is not None and setpoint is not None:
            heat_w = (
                float(record["p_it_served_w"])
                + float(record["p_xfmr_loss_w"])
                + float(record["p_pdu_loss_w"])
            )
            powered = bool(record["grid_available"])
            ctl = self._scenario.setpoint_controller
            live = self._scenario.live
            if live is not None and live.setpoint_c is not None:  # manual override (W2)
                setpoint = self._setpoint_c = live.setpoint_c
            elif (
                ctl is not None
            ):  # SPEC §5 step 2: start-of-tick room, last tick's setpoint and heat
                obs = Observation(
                    t_s,
                    powered,
                    self._room.inlet_c,
                    self._room.return_c,
                    setpoint,
                    self._last_heat_w,
                )
                setpoint = self._setpoint_c = ctl.setpoint(obs)
            self._last_heat_w = heat_w
            q_w, p_cool_w = cooling.operate(setpoint, self._room.return_c, powered, t_s)
            self._room = thermal.step(self._room, heat_w, q_w, dt_s)
            record.update(
                {
                    "cooling_setpoint_c": setpoint,
                    "q_removed_w": q_w,
                    "p_cooling_w": p_cool_w,
                    "inlet_c": self._room.inlet_c,
                    "return_c": self._room.return_c,
                }
            )
        self._tick += 1
        return record

    def _shed_actions(self, tick: int, t_s: float, dt_s: float) -> dict[str, str] | None:
        """SPEC §5 steps 1-2 for shedding: start-of-tick grid and SoC -> one action per rack."""
        ctl, battery = self._scenario.shed_controller, self._scenario.battery
        if ctl is None or battery is None:
            return None
        ekf = self._scenario.ekf
        soc = ekf.soc if ekf is not None else battery.state_of_charge
        obs = ShedObservation(
            t_s=t_s,
            grid_available=self._scenario.grid.available_at(tick, dt_s),
            soc_frac=soc,
            levels=tuple(self._levels.items()),
            last_change_t_s=self._last_change_t_s,
        )
        new = ctl.decide(obs)
        if new != self._levels:
            self._levels, self._last_change_t_s = dict(new), t_s
        live = self._scenario.live
        levels = {**self._levels, **(live.forced if live is not None else {})}  # W2 manual tiers
        return {r.name: levels.get(r.tier, "on") for r in self._scenario.racks}
