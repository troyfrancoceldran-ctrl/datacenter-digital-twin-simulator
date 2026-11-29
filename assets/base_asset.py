"""Abstract asset contracts and the value types passed between assets (software simulation only).

Re-derived (pattern only, no code copied; D9) from Jarvis/lunar_microgrid_sim/assets/base_asset.py:
the bus depends only on these contracts, never on concrete classes, and concrete classes are named
only in scenarios.py (INVARIANTS A5). Differences from the lunar file:

- time is ``t_s`` / ``(tick, dt_s)`` in seconds, not hours;
- ``PowerStorage.max_discharge_power_w`` is declared here as an abstract property, fixing the lunar
  defect where the base class read an undeclared attribute (ARCHITECTURE_EXTRACT §3, INVARIANTS A2);
- a load returns a ``LoadDemand`` (P, Q and reporting fields), not a bare float, because racks are
  AC loads with a power factor (D5a).

Value types live here so that every other module in assets/ holds only concrete asset classes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

VALID_BRANCHES: tuple[str, ...] = ("AB", "BC", "CA")


# --- Value types ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class LoadDemand:
    """What one IT load asks for at one instant (SPEC §4.2)."""

    u_frac: float
    p_w: float
    q_var: float
    p_psu_loss_w: float  # reporting only; already inside p_w (INVARIANTS D3c)
    p_nameplate_w: float


@dataclass(frozen=True)
class BranchLoad:
    """Served power of one rack, as seen by the floor PDU."""

    rack: str
    branch: str  # "AB", "BC" or "CA"
    p_w: float
    q_var: float


@dataclass(frozen=True)
class PduResult:
    """Everything the floor PDU computes in one tick (SPEC §4.3). Keys are lower-case branches
    ("ab", "bc", "ca") and lines ("a", "b", "c"), matching schema.BRANCHES / schema.LINES."""

    p_br_w: dict[str, float]
    q_br_var: dict[str, float]
    s_br_va: dict[str, float]
    i_br_a: dict[str, float]
    i_line_a: dict[str, float]
    i_pri_a: dict[str, float]
    i_neutral_a: float
    i_imbalance_frac: float
    p_pdu_loss_w: float
    p_xfmr_loss_w: float
    p_in_w: float  # primary-side active power: sum of branches + transformer loss
    q_in_var: float  # primary-side reactive power (magnetising Q ignored, SPEC §4.3)


@dataclass(frozen=True)
class BatteryView:
    """What UPS dispatch may know about the battery (SPEC §4.5). DC terminal powers, W.

    The two limits already include the SoC floor and full-charge gates, the cell current limits
    and the charger rule (D28), so dispatch only has to respect them.
    """

    soc_frac: float
    max_charge_power_w: float
    max_discharge_power_w: float


@dataclass(frozen=True)
class DispatchResult:
    """Dispatch decision for one tick, all DC powers in W and all >= 0 (SPEC §4.5)."""

    p_rect_w: float
    p_batt_charge_w: float
    p_batt_discharge_w: float
    p_unserved_dc_w: float


# --- Contracts -----------------------------------------------------------------------------------


class Asset(ABC):
    """Anything with an SLD tag."""

    @property
    @abstractmethod
    def name(self) -> str:
        """SLD device tag (SPEC §2a)."""


class PowerSource(Asset):
    """A supply that is either available or not. Must be pure: no state cached between calls."""

    @abstractmethod
    def available_at(self, tick: int, dt_s: float) -> bool:
        """True if the source can supply power during tick ``tick`` of length ``dt_s``."""


class PowerStorage(Asset):
    """Energy storage (UPS battery, M5). Declared now so INVARIANTS A2 holds from the start."""

    @property
    @abstractmethod
    def state_of_charge(self) -> float:
        """True state of charge, 0..1."""

    @property
    @abstractmethod
    def max_discharge_power_w(self) -> float:
        """Upper limit on discharge power, W."""

    @property
    @abstractmethod
    def max_charge_power_w(self) -> float:
        """Upper limit on charge power, W."""

    @abstractmethod
    def charge(self, p_w: float, dt_s: float) -> float:
        """Absorb up to ``p_w`` for ``dt_s``; return the power actually absorbed."""

    @abstractmethod
    def discharge(self, p_w: float, dt_s: float) -> float:
        """Deliver up to ``p_w`` for ``dt_s``; return the power actually delivered."""


class Load(Asset):
    """An IT load connected line-to-line across one branch (D19)."""

    @property
    @abstractmethod
    def branch(self) -> str:
        """Branch the load is connected across: AB, BC or CA."""

    @property
    @abstractmethod
    def tier(self) -> str:
        """Shedding tier (D3a), one of config.TIER_ORDER."""

    @abstractmethod
    def demand(self, t_s: float) -> LoadDemand:
        """Demand at simulation time ``t_s``. Pure."""

    @abstractmethod
    def demand_at_utilisation(self, u: float) -> LoadDemand:
        """Demand at a given utilisation (sizing peak; capped racks in M5c). Pure."""
