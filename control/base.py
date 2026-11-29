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
