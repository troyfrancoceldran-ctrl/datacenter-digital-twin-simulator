"""Room thermal model (M6). WRITTEN BY TROY. Software simulation, not a real room.

Spec header, stub and tests by Claude Code (CLAUDE.md rule). The implementation, the structure
(how many nodes) and the integration scheme (D12) are Troy's.
New file; the lunar sim has no thermal model. Structure reference: Erden, Khalifa & Schmidt 2014
(REFERENCES #28; lumped capacitance of servers, room air and CRAH) and the free thesis (#29).

------------------------------------------------------------------------------------------------
WHERE THIS SITS IN ONE TICK (SPEC §5, steps 5-6)
------------------------------------------------------------------------------------------------
    5. cooling_unit.operate(setpoint_c, return_c from the START of the tick, ...) -> q_removed_w
    6. thermal.step(state, it_heat_w, q_removed_w, dt_s)  <-- THIS FUNCTION
    it_heat_w = IT served power + transformer and rack PDU losses (D21). UPS losses heat a
    separate electrical room and are NOT in it_heat_w.
    The cooling unit removes  q = m_dot * c_p * (return_c - supply_c)  (SPEC §4.6), using
    return_c from the previous step: that is the ONE-TICK LAG (D12).

------------------------------------------------------------------------------------------------
INPUTS AND OUTPUT (W, J, degC, s)
------------------------------------------------------------------------------------------------
    state         ThermalState from the previous step (or initial_state()).
    it_heat_w     heat into the room this tick, W, >= 0.
    q_removed_w   heat the cooling unit took out this tick, W, >= 0.
    dt_s          tick length, s, > 0 (the engine runs 1, 10 or 60 s).
    returns       a NEW ThermalState. Never change the one passed in.

    ThermalState must have at least (add any fields you need, e.g. a server-mass temperature):
        inlet_c        rack inlet air temperature; what ASHRAE limits and the controller use
        return_c       air temperature returning to the cooling unit
        stored_heat_j  heat stored in all your thermal masses, sum(C_i * T_i), J, relative to
                    0 degC. Lets the tests check the energy balance without knowing your nodes.

------------------------------------------------------------------------------------------------
CONTRACT (each line is a test in tests/test_thermal.py)
------------------------------------------------------------------------------------------------
    1. ENERGY BALANCE, every step, any structure:
           new.stored_heat_j - old.stored_heat_j == (it_heat_w - q_removed_w) * dt_s
    to rounding. Heat moving between your own nodes must cancel out.
    2. DIRECTION: with more it_heat_w (everything else equal), inlet_c and return_c are never
    lower. Heat in > heat out: stored heat rises; heat out > heat in: it falls.
    3. CLOSED-LOOP STEADY STATE: run step() in a loop where the cooling law above is fed the
    previous return_c. Whatever your structure, at steady state q_removed = it_heat, so
           return_c -> supply_c + it_heat_w / (m_dot * c_p)
    must be reached (within 0.01 K in 24 simulated hours) at dt = 1, 10 and 60 s, without
    a growing oscillation.
    4. initial_state(temp_c) puts every node at temp_c (so inlet_c == return_c == temp_c).
    5. Pure and deterministic: same inputs, same output; no clock, no printing, no randomness.
    6. Invalid inputs raise ValueError: NaN or inf anywhere, it_heat_w < 0, q_removed_w < 0,
    dt_s <= 0.

------------------------------------------------------------------------------------------------
TRAPS
------------------------------------------------------------------------------------------------
    1. STABILITY (the one-tick lag). For one air node of capacity C (J/K) with explicit Euler:
           T[k+1] = T[k] + dt/C * (P - m_dot*c_p*(T[k] - T_supply))
    The error shrinks by the factor (1 - dt*m_dot*c_p/C) each step:
        dt*m_dot*c_p/C < 1   smooth approach
        1 < ... < 2          overshoots, oscillates, still settles
        > 2                  oscillation GROWS: the run blows up
    With the CRAH airflow in config.py, m_dot*c_p is about 1.5 kW/K. Room air alone is small
    (about 1.2 kJ/K per m^3), so check this ratio at dt = 60 s for the C you choose. Fixes:
    more realistic mass (servers, walls; see #28/#29), a smaller dt, or an implicit/exact
    update. Which one is your D12 decision; write it down here.
    2. UNITS: C in J/K, power in W, dt in s, so dT = W * s / (J/K) = K. No 3600 anywhere.
    3. Do not clamp temperatures to make a run look stable. If it blows up, that is a finding.
    4. Every capacity or conductance you use goes in config.py with a SOURCE or # ASSUMPTION:
    (CLAUDE.md rule 1). Values from #28/#29 must cite the table or page.
    5. The cooling unit, not this model, applies the CRAH capacity limit and the outage
    coast-down (D20). Here q_removed_w is just an input.

------------------------------------------------------------------------------------------------
YOUR CHOICES (Troy; record each with its reason, here and in PROGRESS D12)
------------------------------------------------------------------------------------------------
    - Structure: how many nodes (room air only, or air + server mass, ...).
    - Integration scheme: explicit Euler, implicit Euler or exact exponential (trap 1).
    - Capacities and conductances, each sourced or tagged.
"""

import math as mt
from dataclasses import dataclass

from config import ROOM_HEAT_CAPACITY_J_PER_K as C
from config import SERVER_AIR_CONDUCTANCE_W_PER_K as G
from config import SERVER_HEAT_CAPACITY_J_PER_K as C_S


@dataclass(frozen=True)
class ThermalState:
    inlet_c: float
    return_c: float
    stored_heat_j: float
    server_c: float


def initial_state(temp_c: float) -> ThermalState:
    if not mt.isfinite(temp_c):
        raise ValueError(f"temp_c must be finite, got {temp_c}")
    return ThermalState(
        inlet_c=temp_c, return_c=temp_c, server_c=temp_c, stored_heat_j=(C + C_S) * temp_c
    )


def step(state: ThermalState, it_heat_w: float, q_removed_w: float, dt_s: float) -> ThermalState:
    if not all(mt.isfinite(x) for x in (it_heat_w, q_removed_w, dt_s)):
        raise ValueError(
            f"inputs must be finite, got it_heat_w={it_heat_w}, "
            f"q_removed_w={q_removed_w}, dt_s={dt_s}"
        )
    if it_heat_w < 0 or q_removed_w < 0 or dt_s <= 0:
        raise ValueError(
            f"need it_heat_w >= 0, q_removed_w >= 0, dt_s > 0, "
            f"got {it_heat_w}, {q_removed_w}, {dt_s}"
        )

    n = mt.ceil(dt_s / 10)  # sub-steps: 1 at 1 s or 10 s, 6 at 60 s
    h = dt_s / n  # length of one sub-step, s

    t_a = state.return_c  # air
    t_s = state.server_c  # servers

    for _ in range(n):
        heat_flow = G * (t_s - t_a)  # servers -> air, W (compute first)
        t_s = t_s + (it_heat_w - heat_flow) * h / C_S
        t_a = t_a + (heat_flow - q_removed_w) * h / C

    return ThermalState(
        inlet_c=t_a,
        return_c=t_a,
        server_c=t_s,
        stored_heat_j=C * t_a + C_S * t_s,
    )
