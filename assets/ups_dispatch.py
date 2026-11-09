"""UPS dispatch: split one tick's DC-link power between rectifier and battery (SPEC §4.5, D2).

SOFTWARE SIMULATION ONLY. Nothing here runs on hardware.

OWNER: Troy writes the implementation (CLAUDE.md). Claude Code wrote only this header, the stub
below and tests/test_ups_dispatch.py, from the spec, before any implementation exists. Claude Code
must not edit the function body. Tests report SKIP until it is implemented.

------------------------------------------------------------------------------------------------
WHERE THIS SITS IN ONE TICK (SPEC §5, step 4)
------------------------------------------------------------------------------------------------
    racks -> rack PDUs -> transformer -> UPS output P_out
    p_dc_demand_w = P_out / eta_inv              (computed by the bus, already in W, DC side)
    -> dispatch(grid_available, p_dc_demand_w, battery_view, dt_s)  <-- THIS FUNCTION
    -> the bus applies the result: battery.charge() or battery.discharge() once, and
    grid input = p_rect_w / eta_rect.

    The online UPS is in series: while the grid is up, all IT power flows through the rectifier.

------------------------------------------------------------------------------------------------
INPUTS (all powers in W, never Wh)
------------------------------------------------------------------------------------------------
    grid_available   True if the utility is up this tick.
    p_dc_demand_w    DC power the inverter needs this tick, >= 0.
    battery          BatteryView (frozen, assets/base_asset.py):
                    soc_frac               0.15 ... 1.0 (informational)
                    max_charge_power_w     >= 0, DC terminal power the battery can absorb now
                    max_discharge_power_w  >= 0, DC terminal power it can deliver now
                    Both limits already include the SoC floor (15 %), full charge, the cell
                    current limits and the charger rule. Do not recompute them.
    dt_s             tick length in s. The limits above are already powers for this tick, so
                    a correct implementation may not need dt_s at all.

------------------------------------------------------------------------------------------------
OUTPUT: DispatchResult (frozen, assets/base_asset.py), every field in W and >= 0
------------------------------------------------------------------------------------------------
    p_rect_w            DC power from the rectifier (grid side)
    p_batt_charge_w     DC power into the battery
    p_batt_discharge_w  DC power out of the battery
    p_unserved_dc_w     DC demand nobody could supply

------------------------------------------------------------------------------------------------
CONTRACT (each line is a test in tests/test_ups_dispatch.py)
------------------------------------------------------------------------------------------------
    1. DC-link balance (INVARIANTS D1):
        p_rect_w + p_batt_discharge_w - p_batt_charge_w + p_unserved_dc_w == p_dc_demand_w
    within floating-point tolerance.
    2. Grid out:  p_rect_w == 0 (E4), and the battery cannot charge (no source to charge from).
    3. Grid up:   p_batt_discharge_w == 0 (no peak shaving: D2 needs a cited source first) and
                p_unserved_dc_w == 0 (the rectifier is unlimited in v1, an ASSUMPTION).
    4. Never charge and discharge in the same tick (E2).
    5. p_batt_charge_w <= max_charge_power_w and p_batt_discharge_w <= max_discharge_power_w.
    6. Grid out: p_unserved_dc_w == max(0, p_dc_demand_w - max_discharge_power_w), i.e. the
    battery covers as much as it can and only the rest is unserved.
    7. Pure: same inputs give the same result; nothing passed in is changed (A4). The bus may
    call this more than once per tick (it drops racks and retries, D29), so side effects
    would break the simulation.

    YOUR CHOICE: how much to charge while the grid is up, anywhere in [0, max_charge_power_w].
    Write down the rule you chose and why in this header (the README records who wrote what).

------------------------------------------------------------------------------------------------
TRAPS
------------------------------------------------------------------------------------------------
    - W versus Wh: everything here is power. Do not multiply by dt_s or divide by 3600.
    - Float balance: compute the last term from the others (e.g. unserved = demand - discharge)
    rather than three independent roundings, so line 1 holds to rounding error.
    - Do not "charge the battery from the battery": with the grid out, p_batt_charge_w is 0.
    - max_discharge_power_w can be 0 (battery at its floor) and p_dc_demand_w can be 0.
    - Do not clamp silently: if an input is invalid (negative demand, NaN), raise ValueError.
    - No printing, no clock, no randomness (INVARIANTS A3).
    
    MY CHOICE (Troy, 2026-11-09): charge with whatever room is left under a DC cap.
        Rule:  p_batt_charge_w = min(max_charge_power_w, max(0, UPS_DC_LIMIT_W - p_dc_demand_w))
            UPS_DC_LIMIT_W = DC power the inverter draws at rated output (30 kW / eta_inv),
            about 30.65 kW (config.py, DERIVED).
            
        Why:   load plus recharge never asks the rectifier for more than it supplies at full
            load, so recharging after an outage cannot push the UPS past its rating.
                    
        Limit: at high load there is less room, so the battery refills more slowly; at or above
            about 30.65 kW DC demand it does not charge at all. The charger rule (80 % -> 20 %
            of rating as load rises) is already inside max_charge_power_w; the lower one wins.
"""     
import math as mt
from assets.base_asset import BatteryView, DispatchResult
from config import UPS_DC_LIMIT_W

def dispatch(
    grid_available: bool,
    p_dc_demand_w: float,
    battery: BatteryView,
    dt_s: float,
) -> DispatchResult:
    # 1. Validate (NaN slips past "< 0", so check finiteness too)
    if (not mt.isfinite(p_dc_demand_w)) or (p_dc_demand_w < 0):
        raise ValueError(f"p_dc_demand_w must be finite and >= 0, got {p_dc_demand_w}")
    
    # 2. Grid out: battery covers what it can, rest is unserved
    if not grid_available:
        discharge = min(p_dc_demand_w, battery.max_discharge_power_w)
        unserved = p_dc_demand_w - discharge
        return DispatchResult(
            p_rect_w = 0.0,
            p_batt_charge_w = 0.0,
            p_batt_discharge_w = discharge,
            p_unserved_dc_w = unserved, 
        )
        
    # 3. Grid up: your charge rule, then rectifier from the balance
    charge = min(battery.max_charge_power_w, max(0.0, UPS_DC_LIMIT_W - p_dc_demand_w))         # my choice is around 0 to 5000
    rect = p_dc_demand_w + charge
    return DispatchResult(
        p_rect_w=rect,
        p_batt_charge_w=charge,
        p_batt_discharge_w=0.0,
        p_unserved_dc_w=0.0,
    )
    