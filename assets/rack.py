"""IT rack: servers plus one top-of-rack switch on one line-to-line branch (SPEC §4.2, D19).
Software simulation only.

Re-derived (pattern only; D9) from the lunar ``Load`` subclasses in
Jarvis/lunar_microgrid_sim/assets/loads.py: state the load depends on (here the utilisation
profile) is injected at construction, as the lunar ThermalControl receives its environment.

Demand: P = sum(count * P_wall(u)) + P_switch, Q likewise. Shedding and capping arrive with the
shedding controller; in M3 every rack is served in full while the grid is up.
"""

from collections.abc import Callable, Sequence

from assets.base_asset import VALID_BRANCHES, Load, LoadDemand
from assets.server import NetworkSwitchModel, ServerModel


class Rack(Load):
    def __init__(
        self,
        name: str,
        branch: str,
        tier: str,
        servers: Sequence[tuple[ServerModel, int]],
        switch: NetworkSwitchModel,
        utilisation: Callable[[float], float],
    ) -> None:
        if branch not in VALID_BRANCHES:
            raise ValueError(f"{name}: branch {branch!r} not in {VALID_BRANCHES}")
        if any(n < 0 for _, n in servers):
            raise ValueError(f"{name}: negative server count")
        self._name = name
        self._branch = branch
        self._tier = tier
        self._servers = tuple(servers)
        self._switch = switch
        self._utilisation = utilisation

    @property
    def name(self) -> str:
        return self._name

    @property
    def branch(self) -> str:
        return self._branch

    @property
    def tier(self) -> str:
        return self._tier

    def demand(self, t_s: float) -> LoadDemand:
        return self.demand_at_utilisation(self._utilisation(t_s))

    def demand_at_utilisation(self, u: float) -> LoadDemand:
        """Demand at a given utilisation (used by sizing.py for the u = 1 peak)."""
        p = self._switch.p_w
        q = self._switch.q_var()
        psu_loss = 0.0
        nameplate = 0.0
        for server, n in self._servers:
            p += n * server.p_wall_w(u)
            q += n * server.q_var(u)
            psu_loss += n * server.psu_split(u)[1]
            nameplate += n * server.p_nameplate_w
        return LoadDemand(u_frac=u, p_w=p, q_var=q, p_psu_loss_w=psu_loss, p_nameplate_w=nameplate)
