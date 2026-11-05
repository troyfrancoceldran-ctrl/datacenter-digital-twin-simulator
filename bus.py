"""One tick of the electrical chain: grid -> floor PDU -> rack PDUs -> racks (SPEC §5, steps 3-4).
Software simulation only.

Re-derived (pattern only; D9) from Jarvis/lunar_microgrid_sim/power_bus.py: the bus keeps no state
between ticks, works only through asset contracts, and returns one flat record dict. Differences:
time is (tick, dt_s) in seconds; record keys come from schema.py; the record is checked against
the declared key list on every tick, so a key is never missing or extra (INVARIANTS G4, rule 6).

M3 skeleton (2026-11-05): there is no UPS yet, so the grid feeds the floor PDU directly. With the
grid out, nothing is served and all IT demand is recorded as unserved. Shedding, the UPS, cooling
and thermal steps are added in later milestones.
"""

from collections.abc import Sequence

import schema
from assets.base_asset import BranchLoad, Load, PowerSource
from assets.pdu import FloorPdu

Record = dict[str, float | int | bool]


class Bus:
    def __init__(self, grid: PowerSource, racks: Sequence[Load], floor_pdu: FloorPdu) -> None:
        names = [r.name for r in racks]
        if len(set(names)) != len(names):
            raise ValueError("rack names must be unique")
        self._grid = grid
        self._racks = tuple(racks)
        self._pdu = floor_pdu
        self._rack_tags = tuple(names)
        self._keys = (
            *schema.GRID_KEYS,
            *schema.XFMR_KEYS,
            *schema.PDU_KEYS,
            *schema.rack_keys(self._rack_tags, schema.RACK_FIELDS_M3),
            *schema.TOTAL_KEYS,
        )

    def record_keys(self) -> tuple[str, ...]:
        return self._keys

    def step(self, tick: int, t_s: float, dt_s: float) -> Record:
        energised = self._grid.available_at(tick, dt_s)

        # Step 3: demand at t_s (no shed or cap actions in M3).
        demands = {r.name: r.demand(t_s) for r in self._racks}

        # Step 4: served power, then the PDU chain.
        loads = [
            BranchLoad(
                rack=r.name,
                branch=r.branch,
                p_w=demands[r.name].p_w if energised else 0.0,
                q_var=demands[r.name].q_var if energised else 0.0,
            )
            for r in self._racks
        ]
        pdu = self._pdu.distribute(loads, energised)

        p_demand = sum(d.p_w for d in demands.values())
        p_served = sum(ld.p_w for ld in loads)
        vals: Record = {
            "grid_available": energised,
            "p_grid_w": pdu.p_in_w,
            "q_grid_var": pdu.q_in_var,
            "s_grid_va": (pdu.p_in_w**2 + pdu.q_in_var**2) ** 0.5,
            "p_xfmr_loss_w": pdu.p_xfmr_loss_w,
            "p_pdu_loss_w": pdu.p_pdu_loss_w,
            "i_neutral_a": pdu.i_neutral_a,
            "i_imbalance_frac": pdu.i_imbalance_frac,
            "p_it_demand_w": p_demand,
            "p_it_served_w": p_served,
            "p_shed_w": 0.0,
            "p_unserved_w": p_demand - p_served,
        }
        for x in schema.LINES:
            vals[f"i_pri_{x}_a"] = pdu.i_pri_a[x]
            vals[f"i_line_{x}_a"] = pdu.i_line_a[x]
        for b in schema.BRANCHES:
            vals[f"p_br_{b}_w"] = pdu.p_br_w[b]
            vals[f"q_br_{b}_var"] = pdu.q_br_var[b]
            vals[f"s_br_{b}_va"] = pdu.s_br_va[b]
            vals[f"i_br_{b}_a"] = pdu.i_br_a[b]
        for ld in loads:
            d = demands[ld.rack]
            vals[schema.rack_key(ld.rack, "u_frac")] = d.u_frac
            vals[schema.rack_key(ld.rack, "p_demand_w")] = d.p_w
            vals[schema.rack_key(ld.rack, "p_served_w")] = ld.p_w
            vals[schema.rack_key(ld.rack, "q_served_var")] = ld.q_var
            vals[schema.rack_key(ld.rack, "p_psu_loss_w")] = d.p_psu_loss_w if energised else 0.0
            vals[schema.rack_key(ld.rack, "p_nameplate_w")] = d.p_nameplate_w

        if len(vals) != len(self._keys):
            extra = set(vals) - set(self._keys)
            raise KeyError(f"undeclared record keys: {sorted(extra)}")
        return {k: vals[k] for k in self._keys}  # KeyError if a declared key is missing
