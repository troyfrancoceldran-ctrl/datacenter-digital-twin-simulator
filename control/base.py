"""Controller interfaces (SPEC §5 step 2, §8). Software simulation only.

Controllers are pure: they read a frozen Observation and return a value; they never change the
simulation themselves. Any memory a controller needs (an integrator, a previous output) must come
in through the Observation, so a run replays exactly from its records.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    """What a controller may know at the start of a tick. Fields grow as controllers need them."""

    t_s: float
    grid_available: bool
    inlet_c: float  # rack inlet air, start of tick
    return_c: float  # air returning to the CRAH, start of tick
    setpoint_c: float  # supply setpoint used last tick
    it_heat_w: float  # heat into the room last tick (IT + transformer + PDU losses, D21)


class SetpointController(ABC):
    @abstractmethod
    def setpoint(self, obs: Observation) -> float:
        """CRAH supply-air setpoint for this tick, degC."""


@dataclass(frozen=True)
class ShedObservation:
    """What the shedding controller may know at the start of a tick (SPEC §6). A separate type
    from Observation so the cooling controller's inputs stay unchanged."""

    t_s: float
    grid_available: bool
    soc_frac: float  # the estimate when the EKF runs, else the true SoC
    levels: tuple[tuple[str, str], ...]  # (tier, "on" | "capped" | "shed") from last tick
    last_change_t_s: float  # when any tier last changed; -inf before the first change


class ShedController(ABC):
    @abstractmethod
    def decide(self, obs: ShedObservation) -> dict[str, str]:
        """New level per tier."""
