"""One tick of the electrical chain (SPEC §5, steps 3-4). Software simulation only.

    M3 path (no UPS):  grid -> floor PDU -> rack PDUs -> racks
    M5 path (UPS):     grid -> rectifier -> DC link (+ battery) -> inverter -> floor PDU -> racks

Re-derived (pattern only; D9) from Jarvis/lunar_microgrid_sim/power_bus.py: the bus keeps no state
between ticks, works only through asset contracts, and returns one flat record dict. Differences:
time is (tick, dt_s) in seconds; record keys come from schema.py and are checked on every tick
(INVARIANTS G4, rule 6); the UPS is in series, not a parallel storage device.

M5 order inside step 4 (SPEC §5, D29):
    1. served loads -> floor PDU -> UPS output P_out
    2. p_dc_demand = P_out / eta_inv
    3. dispatch(grid_available, p_dc_demand, battery view, dt)   (Troy's ups_dispatch, pure)
    4. if p_unserved_dc > 0: drop the next whole rack (lowest tier first; within a tier, the last
       in the scenario's list first) and go back to 1. If every rack is already dropped, the
       inverter stops: the PDU is de-energised and P_out = 0.
    5. apply the decision to the battery once (charge or discharge), never both (E2)
    6. grid input = rectifier DC / eta_rect; Q from the rectifier input PF (1.00 -> 0 var)
The battery must deliver what dispatch asked for (it asked within the view's limits); if it
does not, the bus raises instead of continuing with an unbalanced DC link.

Shedding (M5c, SPEC §6): step() may take one action per rack from the shedding controller:
"on", "capped" (servers held at the cap utilisation, so they draw their measured power there) or
"shed" (0 W). That power is p_shed_w; the whole-rack drop above still covers anything the
battery cannot carry, as p_unserved_w.
"""

import math
from collections.abc import Callable, Mapping, Sequence

import schema
from assets.base_asset import BatteryView, BranchLoad, DispatchResult, Load, PduResult, PowerSource
from assets.battery import LiIonPack
from assets.pdu import FloorPdu
from assets.svc import Svc
from assets.ups import Ups

Record = dict[str, float | int | bool]
DispatchFn = Callable[[bool, float, BatteryView, float], DispatchResult]

_DELIVERY_REL_TOL = 1e-9  # battery vs dispatch request; rounding only


class Bus:
    def __init__(
        self,
        grid: PowerSource,
        racks: Sequence[Load],
        floor_pdu: FloorPdu,
        ups: Ups | None = None,
        battery: LiIonPack | None = None,
        dispatch: DispatchFn | None = None,
        tier_order: Sequence[str] = (),
        shedding: bool = False,
        cap_u_frac: float = 1.0,
        svc: Svc | None = None,
    ) -> None:
        names = [r.name for r in racks]
        if len(set(names)) != len(names):
            raise ValueError("rack names must be unique")
        has_ups = [ups is not None, battery is not None, dispatch is not None]
        if any(has_ups) and not all(has_ups):
            raise ValueError("a UPS needs its battery and a dispatch function")
        self._grid = grid
        self._racks = tuple(racks)
        self._pdu = floor_pdu
        self._ups = ups
        self._battery = battery
        self._dispatch = dispatch
        self._rack_tags = tuple(names)
        self._by_name = {r.name: r for r in racks}
        self._cap_u = cap_u_frac
        if ups is not None:
            unknown = {r.tier for r in racks} - set(tier_order)
            if unknown:
                raise ValueError(f"tiers missing from tier_order: {sorted(unknown)}")
            rank = {t: i for i, t in enumerate(tier_order)}
            idx = {r.name: i for i, r in enumerate(racks)}
            # Least important tier first; within a tier, the last rack in the list first.
            self._drop_order = tuple(
                r.name for r in sorted(racks, key=lambda r: (-rank[r.tier], -idx[r.name]))
            )
        self._shedding = shedding
        self._svc = svc
        self._keys = (
            *schema.GRID_KEYS,
            *(schema.SVC_KEYS if svc is not None else ()),
            *(schema.UPS_KEYS if ups is not None else ()),
            *schema.XFMR_KEYS,
            *schema.PDU_KEYS,
            *schema.rack_keys(self._rack_tags, schema.RACK_FIELDS_M3),
            *(schema.rack_keys(self._rack_tags, schema.RACK_FIELDS_SHEDDING) if shedding else ()),
            *schema.TOTAL_KEYS,
        )

    def record_keys(self) -> tuple[str, ...]:
        return self._keys

    def step(
        self, tick: int, t_s: float, dt_s: float, actions: Mapping[str, str] | None = None
    ) -> Record:
        grid_up = self._grid.available_at(tick, dt_s)
        actions = actions or {}
        if actions and not self._shedding:
            raise ValueError("this bus was built without shedding")
        requested = {r.name: r.demand(t_s) for r in self._racks}
        shed = {n for n, a in actions.items() if a == "shed"}
        demands = dict(requested)
        for n, a in actions.items():
            if a == "capped":
                u = min(requested[n].u_frac, self._cap_u)
                demands[n] = self._by_name[n].demand_at_utilisation(u)
            elif a not in ("on", "shed"):
                raise ValueError(f"unknown action {a!r} for {n}")

        def loads_for(served: set[str]) -> list[BranchLoad]:
            return [
                BranchLoad(
                    rack=r.name,
                    branch=r.branch,
                    p_w=demands[r.name].p_w if r.name in served else 0.0,
                    q_var=demands[r.name].q_var if r.name in served else 0.0,
                )
                for r in self._racks
            ]

        vals: Record = {}
        if self._ups is None:
            served = set(self._rack_tags) - shed if grid_up else set()
            loads = loads_for(served)
            pdu = self._pdu.distribute(loads, energised=grid_up)
            p_grid, q_grid = pdu.p_in_w, pdu.q_in_var
        else:
            served, loads, pdu, p_grid, q_grid, ups_vals = self._ups_path(
                grid_up, dt_s, loads_for, set(self._rack_tags) - shed
            )
            vals.update(ups_vals)

        if self._svc is not None:  # cancels reactive power at the utility point, up to its rating
            q_svc = self._svc.compensate(q_grid, grid_up)
            vals["q_svc_var"] = q_svc
            q_grid += q_svc
        p_demand = sum(d.p_w for d in requested.values())
        p_served = sum(ld.p_w for ld in loads)
        p_shed = sum((requested[n].p_w for n in shed), 0.0) + sum(  # 0.0 start: float even if empty
            (requested[n].p_w - demands[n].p_w for n, a in actions.items() if a == "capped"), 0.0
        )
        vals.update(
            {
                "grid_available": grid_up,
                "p_grid_w": p_grid,
                "q_grid_var": q_grid,
                "s_grid_va": math.hypot(p_grid, q_grid),
                "p_xfmr_loss_w": pdu.p_xfmr_loss_w,
                "p_pdu_loss_w": pdu.p_pdu_loss_w,
                "i_neutral_a": pdu.i_neutral_a,
                "i_imbalance_frac": pdu.i_imbalance_frac,
                "p_it_demand_w": p_demand,
                "p_it_served_w": p_served,
                "p_shed_w": p_shed,
                "p_unserved_w": p_demand - p_served - p_shed,
            }
        )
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
            on = ld.rack in served
            vals[schema.rack_key(ld.rack, "u_frac")] = requested[ld.rack].u_frac
            vals[schema.rack_key(ld.rack, "p_demand_w")] = requested[ld.rack].p_w
            vals[schema.rack_key(ld.rack, "p_served_w")] = ld.p_w
            vals[schema.rack_key(ld.rack, "q_served_var")] = ld.q_var
            vals[schema.rack_key(ld.rack, "p_psu_loss_w")] = d.p_psu_loss_w if on else 0.0
            vals[schema.rack_key(ld.rack, "p_nameplate_w")] = d.p_nameplate_w
            if self._shedding:
                capped = actions.get(ld.rack) == "capped"
                vals[schema.rack_key(ld.rack, "shed")] = ld.rack in shed
                vals[schema.rack_key(ld.rack, "cap_w")] = d.p_w if capped else 0.0

        if len(vals) != len(self._keys):
            extra = set(vals) - set(self._keys)
            raise KeyError(f"undeclared record keys: {sorted(extra)}")
        return {k: vals[k] for k in self._keys}  # KeyError if a declared key is missing

    def _ups_path(
        self,
        grid_up: bool,
        dt_s: float,
        loads_for: Callable[[set[str]], list[BranchLoad]],
        start: set[str],
    ) -> tuple[set[str], list[BranchLoad], PduResult, float, float, Record]:
        ups, battery, dispatch = self._ups, self._battery, self._dispatch
        assert ups is not None and battery is not None and dispatch is not None

        served = set(start)
        drop_queue = [n for n in self._drop_order if n in served]
        energised = True
        while True:
            loads = loads_for(served)
            pdu = self._pdu.distribute(loads, energised=energised)
            p_out = pdu.p_in_w
            p_dc = ups.p_dc_demand_w(p_out)
            view = battery.view(dt_s, charger_limit_w=ups.charge_limit_w(p_out))
            res = dispatch(grid_up, p_dc, view, dt_s)
            if res.p_unserved_dc_w <= 0.0 or not energised:
                break
            if drop_queue:
                served.discard(drop_queue.pop(0))
            else:
                energised = False  # nothing left to drop: the inverter stops

        if res.p_batt_discharge_w > 0.0:
            got = battery.discharge(res.p_batt_discharge_w, dt_s)
            self._check_delivery("discharge", res.p_batt_discharge_w, got)
            p_chg, p_dis = 0.0, got
        elif res.p_batt_charge_w > 0.0:
            got = battery.charge(res.p_batt_charge_w, dt_s)
            self._check_delivery("charge", res.p_batt_charge_w, got)
            p_chg, p_dis = got, 0.0
        else:
            battery.discharge(0.0, dt_s)  # at rest: records zero current and loss
            p_chg = p_dis = 0.0

        p_in = ups.p_in_w(res.p_rect_w, p_out) if grid_up else 0.0
        if not grid_up and res.p_rect_w != 0.0:
            raise RuntimeError("dispatch used the rectifier with the grid out")
        pf = ups.input_pf(p_out)
        q_in = p_in * math.tan(math.acos(pf))
        p_loss = (p_in - res.p_rect_w) + (p_dc - p_out)
        ups_vals: Record = {
            "p_ups_in_w": p_in,
            "p_ups_out_w": p_out,
            "p_ups_loss_w": p_loss,
            "p_batt_charge_w": p_chg,
            "p_batt_discharge_w": p_dis,
            "p_batt_loss_w": battery.last_loss_w,
            "batt_energy_wh": battery.energy_wh,
            "batt_soc_frac": battery.state_of_charge,
        }
        return served, loads, pdu, p_in, q_in, ups_vals

    @staticmethod
    def _check_delivery(what: str, asked_w: float, got_w: float) -> None:
        if not math.isclose(asked_w, got_w, rel_tol=_DELIVERY_REL_TOL, abs_tol=1e-9):
            raise RuntimeError(
                f"battery {what}: dispatch asked {asked_w:.6f} W, battery gave {got_w:.6f} W "
                "(dispatch exceeded the BatteryView limits)"
            )
