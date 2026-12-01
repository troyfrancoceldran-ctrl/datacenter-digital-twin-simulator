# Specification: data center power/thermal simulation, v1

**Status: APPROVED by Troy, 2026-11-04 (M1).** No code exists yet. This file is the contract the code
and the tests are written from.

This is a **software simulation**. It is not a real data center, it reads no real telemetry, and
nothing in it runs on hardware. The project keeps the name "digital twin" (D18), but no physical
system or live data feeds it.

No numeric constants appear in this spec. Each symbol below becomes a `config.py` constant at M2,
with either a citation from `docs/REFERENCES.md` (cited as **R#n**) or an `# ASSUMPTION:` tag.

Decision IDs (D1, D2, ...) refer to the table in `PROGRESS.md`. Questions raised by this spec, and
Troy's answers (D19–D22), are in section 11.

---

## 1. System boundary (D4)

**In scope, v1:** one server room fed from a US/Canada 60 Hz 3-phase utility service (D17).

| Asset | Module | Writer | What it is |
|---|---|---|---|
| Utility grid | `assets/grid.py` | Claude | 3-phase source at nominal voltage. Available or in outage, following a scripted schedule. |
| Online UPS | `assets/ups.py` | Claude | Double-conversion (VFI, R#10). It has a rectifier, a DC link, a battery and an inverter. It handles losses and battery energy bookkeeping only. |
| UPS dispatch | `assets/ups_dispatch.py` | **Troy** | Splits each tick's DC-link power between rectifier and battery (D2). |
| PDU | `assets/pdu.py` | Claude | Floor PDU with a 3-phase step-down transformer (D19), feeding rack PDUs. It is a loss stage, and it computes per-phase P, Q, S and current on both sides of the transformer (D5a). |
| IT racks | `assets/rack.py`, `assets/server.py` | Claude | N racks, each on one phase. A rack holds hardware models: servers (power curve from a published measured result, R#19), redundant PSUs (R#20) and a top-of-rack switch (§4.2). |
| Cooling unit | `assets/cooling_unit.py` | Claude | One CRAH. Its electrical draw and heat removal depend on a setpoint and the thermal state. |
| Thermal model | `model/thermal.py` | **Troy** | Lumped-capacitance room and IT thermal state (R#28, R#29). |
| Shedding controller | `control/shedding.py` | Claude | Decides which racks to shed or cap, by tier (D3a). |
| Cooling controller | `control/cooling.py` | **Troy** | Chooses the CRAH setpoint. v1 is a fixed-setpoint baseline (D14). |

**Out of scope, v1, stated as limits:**
- generator and ATS;
- chiller plant and outdoor weather;
- more than one room or CRAH;
- harmonics, transients and voltage dynamics (D5a);
- protection and breaker trips;
- peak shaving (no standard found, R#15);
- SoC estimation (D8, proposed);
- the AI optimizer (M10).

---

## 2. Power and heat flow overview

This is a block diagram of energy flow. The electrical single-line diagram is in §2a.

```
                        3-phase 60 Hz utility (available / outage, scripted)
                                        │
                     ┌──────────────────┴────────────────────┐
                     │ (non-UPS path, D20)                    │ (critical path)
                     ▼                                        ▼
              ┌─────────────┐                     ┌────────────────────────┐
              │ Cooling unit│                     │ Online UPS (VFI)       │
              │ (CRAH)      │                     │ rectifier → DC link →  │
              │ coasts down │                     │ inverter; battery on   │
              │ on outage   │                     │ DC link (DC side, D5a) │
              └─────────────┘                     └───────────┬────────────┘
                     │ heat removed                           │ 3-phase AC, higher voltage
                     ▼                                        ▼
              ┌─────────────┐                     ┌────────────────────────┐
              │ Room thermal│◄── heat from IT     │ Floor PDU: step-down   │
              │ model (Troy)│    + PDU losses     │ transformer (Δ–Y, D19) │
              └─────────────┘    (D21)            │ primary I ↔ secondary I│
                                                  └───────────┬────────────┘
                                                              │ 3-phase 4-wire, lower voltage
                                                              ▼
                                                  ┌────────────────────────┐
                                                  │ Rack PDUs (per-branch  │
                                                  │ P, Q, S; line I, N I)  │
                                                  └───┬────────┬────────┬──┘
                                                    A–B      B–C      C–A
                                                      │        │        │
                                                   racks    racks    racks
                                               (single-phase, line-to-line 208 V)
```

**Topology facts the code must respect:**
1. The UPS is **in series**. Grid power to the IT load always passes through the rectifier and the
   inverter, so the UPS has losses even when the grid is healthy (D2).
2. **The rack load's reactive power stops at the inverter.** The grid sees the UPS input power
   factor, not the rack power factor. Per-phase Q on the grid side is a property of the rectifier.
3. The battery is DC. Its power has no Q and no phase.

---

## 2a. Single-line diagram (SLD)

A single-line diagram draws one line for a 3-phase circuit. The ASCII version below is the
reference. The web pages (D23, W1 and W2) render the same diagram as SVG, with live values.

- Device tags (`UTIL-1`, `CB-1`, `TX-1`, ...) are the names used in code and in record keys.
- Every element is either **modelled** (M) or **drawn only** (D). A drawn-only element is shown
  because a real SLD would have it, but it has no physics in v1 (a stated limit).
- Voltages are from ANSI C84.1 Table 1 (R#6), seen in the 2006 edition; the 2020 page is
  UNVERIFIED (see `config.py`).

```
   UTIL-1  Utility service, 480Y/277 V, 3φ 4W, 60 Hz               (M: available / outage)
      │
     ─┴─  M-1 revenue meter                                          (D)
      │
     [ ]  CB-M  main breaker                                         (D)
      │
 ═════╪══════════════════════════ MSB-1  main switchboard, 480 V ═══════════════════════
      │                                                     │
     [ ]  CB-1                                             [ ]  CB-4                   (D)
      │                                                     │
 ┌────┴──────────────── UPS-1  online double-conversion ─┐  │
 │  REC-1 rectifier (AC→DC)                       (M)    │  │
 │     │                                                 │  │
 │  ═══╪═══ DC link ═══╤═══                       (M)    │  │
 │     │               │                                 │  │
 │     │             BAT-1  battery string (DC)   (M)    │  │
 │     │                                                 │  │
 │  INV-1 inverter (DC→AC)                        (M)    │  │
 │  - - static bypass and maintenance bypass - -  (D)    │  │
 └────┬──────────────────────────────────────────────────┘  │
      │ 480 V 3φ 3W                                         │
     [ ]  CB-2  UPS output breaker                    (D)   │
      │                                                     │
 ┌────┴──────────── PDU-1  floor PDU ────────────────────┐  ┌┴──────────────────────────┐
 │  TX-1  480 V Δ  /  208Y/120 V  step-down      (M)    │  │ MP-1  mechanical panel    │
 │     │                                                 │  │       480 V (non-UPS)  (D)│
 │  ═══╪═══ RPP-1  remote power panel, 208Y/120 V (M)    │  │   │                       │
 │     │  branch breakers CB-A1.. CB-Cn           (D)    │  │  CRAH-1  cooling unit  (M)│
 └─────┼─────────────────────────────────────────────────┘  │  (coast-down on outage)   │
       │                                                     └───────────────────────────┘
   ┌───┴──────────────┬──────────────────┐
   A–B 208 V          B–C 208 V          C–A 208 V   (M: per-branch P, Q, S; line currents; neutral I)
   │ 2-pole           │ 2-pole           │ 2-pole
 RPDU-AB1 → RACK-AB1  RPDU-BC1 → RACK-BC1  RPDU-CA1 → RACK-CA1   ...   (rack PDU strips, M)
```

**Rules for the SLD**
- The SLD, `scenarios.py` and the record keys must agree. A test checks that every modelled (M)
  tag appears in the scenario and in the records (INVARIANTS A7).
- Breakers are drawn only. Protection, trips and coordination are out of scope (§1).
- The SLD is redrawn whenever the topology changes. It is part of the spec, not decoration.

---

## 3. Units (D1)

| Quantity | Unit in code | Name suffix | Notes |
|---|---|---|---|
| Time, time step | s | `_s` | `t_s = tick * dt_s`, computed and never accumulated. |
| Active power | W | `_w` | |
| Reactive power | var | `_var` | Positive means lagging (inductive). The sign of PSU reactive power is an assumption (Q4). |
| Apparent power | VA | `_va` | |
| Voltage | V (RMS) | `_v` | Line-to-neutral unless the name says `_ll`. |
| Current | A (RMS) | `_a` | |
| Energy (stored state) | Wh | `_wh` | Battery energy and all internal energy sums. |
| Energy (reported) | kWh, or MWh for whole-system totals | `_kwh`, `_mwh` | Converted **only** in `output/`. |
| Temperature | °C | `_c` | Temperature differences are also in °C. |
| Fractions | 0–1 | `_frac` | SoC, utilisation, efficiency, imbalance. |

Physics code never converts to kWh or MWh. Every name carries its unit suffix.

---

## 4. Asset models

All symbols in *italics* become `config.py` constants at M2.

### 4.1 Grid (`assets/grid.py`)
- `available_at(tick, dt_s) -> bool` reads a scripted outage schedule (a list of `[start_s, end_s)`
  windows). It is pure. Window edges are converted to integer ticks, and an edge that does not land
  on a tick boundary raises `ValueError`, so float time can never put an edge one tick off (E6).
  (Amended 2026-11-05 from `available(t_s)`.)
- Nominal voltage *V_LL_UTILITY*: 480Y/277 V, from ANSI C84.1 Table 1 (R#6), seen in the 2006
  edition; the 2020 page is UNVERIFIED (see `config.py`). The voltage is constant, with no sag or
  swell (a stated limit).
- Capacity is unlimited while available. Any service limit is an M2 assumption.

### 4.2 IT racks and hardware (`assets/rack.py`, `assets/server.py`)

Racks are built from models of real hardware types. The models are simplified ("not accurate to
the smallest detail"), but every curve traces to a published measurement or is tagged
`# ASSUMPTION:`.

**Server type (`ServerModel`, `assets/server.py`)**
- A server type is defined by **one published SPECpower_ssj2008 result** (R#19), cited by its
  result-file URL. It gives measured wall power at active idle and at 10 %, 20 %, …, 100 % target
  load, plus the measured average power factor.
- Wall power: `P_wall(u)` is piecewise-linear through the measured points, with `u ∈ [0, 1]`. The
  linear idle-to-max model (R#16) and Dynamo Fig. 1 (R#21) are cross-checks, not inputs.
- Power factor: `PF(u)` is interpolated from the same result. `Q = P_wall · tan(acos(PF))`, lagging
  (Q4, `# ASSUMPTION:` on the sign).
- **Stated limits:**
  - SPECpower is a Java workload that vendors tune for the benchmark. Real services draw
    differently. SPEC's fair-use rules (R#19) apply when results are published.
  - Fan power rising with inlet temperature is not modelled in v1. It is already included at the
    benchmark's own inlet conditions, and there is no source in REFERENCES for the dependence.
  - No real model or vendor name is invented. A server type is named only as the SPECpower result
    names it.

**PSUs (inside `ServerModel`)**
- *N_PSU* with redundancy (proposed 1+1, load shared equally). There is a PSU efficiency curve
  `η_psu(load fraction)` from the 80 PLUS tables (R#20), with a rated power per PSU.
- **No double counting:** SPECpower already measures at the wall, so the PSU model does **not**
  change wall power. It splits wall power into `p_dc_w = P_wall · η_psu` and
  `p_psu_loss_w = P_wall − p_dc_w`, for reporting only. Both become room heat.
- Nameplate: `p_nameplate_w = N_PSU_active × PSU rating`. It is recorded so that nameplate can be
  compared with actual draw (the point R#16 makes about provisioning).

**Top-of-rack switch (`NetworkSwitchModel`)**
- Constant power and PF. Values come from a cited datasheet, or are an `# ASSUMPTION:`.

**Rack (`assets/rack.py`)**
- It has: `name` (an SLD tag, e.g. `RACK-AB1`), `branch ∈ {AB, BC, CA}` (the phase pair it is
  connected across, D19),
  `tier ∈ {CRITICAL, NON_CRITICAL, AUXILIARY}` (D3a), a list of `(ServerModel, count)`, one switch,
  and a utilisation profile `u(t_s) ∈ [0, 1]` injected at construction.
  - The profile is synthetic, or a scaled public trace (R#22–R#25). Scaling a fleet trace down to
    one room is an `# ASSUMPTION:` and is stated as one.
- Demand: `P_demand = Σ servers P_wall(u) + P_switch`. `Q_demand` likewise.
- Capping applies to servers only (power capping, R#39). The switch is never capped.
- Served power: `P_served = 0` if shed, the capped value if capped, and `P_demand` otherwise. It is
  reduced further if the UPS cannot deliver (section 5, step 4).
- All served IT electrical power becomes heat in the room.

### 4.3 PDU (`assets/pdu.py`, D19)

The PDU has two stages, so the 3-phase step-down is visible in the output.

**Stage 1: step-down transformer (floor PDU).**
- Primary: 3-wire delta at *V_LL_UTILITY* (proposed 480 V). Secondary: 4-wire wye at *V_LL_SECONDARY*
  / *V_LN_SECONDARY* (proposed 208Y/120 V). Both values must be confirmed against R#6 at M2
  (UNVERIFIED).
- The model is an ideal Δ–Y transformer plus a loss term. The turns ratio comes from the two
  voltages. Primary line currents are computed from the secondary phase currents by the delta
  phasor relation, so an unbalanced secondary appears correctly on the primary. The loss is
  *XFMR_EFFICIENCY* vs load. There is no source in REFERENCES yet. A candidate for Troy to look up
  is the US DOE efficiency standard for low-voltage dry-type distribution transformers; it is
  otherwise an `# ASSUMPTION:`.
- Recorded on both sides: the line currents, so the step-down (lower voltage, higher current) shows
  in every record.

**Stage 2: rack PDUs (secondary side).**
- Racks are **single-phase, line-to-line at *V_LL_SECONDARY*** (proposed 208 V; D19, amended
  2026-11-04). Each rack is connected across one branch: AB, BC or CA. This matches the measured
  test voltage of the chosen server (SPECpower result 20250729-01531, 208 V).
- Per branch b ∈ {AB, BC, CA}: `P_b = Σ (P_served + rack PDU loss)(racks on b)`, `Q_b = Σ Q_served`
  (rack PDU loss is taken as resistive; amended 2026-11-05, INVARIANTS D3),
  `S_b = √(P_b² + Q_b²)`, and the branch current `I_b = S_b / V_LL_SECONDARY`, at angle
  `∠V_b − atan2(Q_b, P_b)`.
- **Line currents** come from the branch currents by the phasor relation (Kirchhoff's current law
  at each line):
  `I_A = I_AB − I_CA`, `I_B = I_BC − I_AB`, `I_C = I_CA − I_BC`.
  With balanced branches, each line current is √3 times the branch current. Unbalanced branches
  give unequal line currents. These line currents are what the transformer secondary carries.
- **Neutral current:** with only line-to-line loads, no current flows in the neutral, so
  `i_neutral_a = 0`. It is still reported, and it becomes non-zero only if a line-to-neutral load is
  added later. A test checks that it is exactly 0 in v1 (INVARIANTS D3b).
- Current imbalance: `max_k |I_k − I_avg| / I_avg` over the line currents (0 when all are 0).
  **ASSUMPTION (2026-11-05):** same form as the common voltage-unbalance definition; not checked
  against a standard. PDU phase balancing has no authoritative source (R#9).
- **Transformer load loss under unbalance (ASSUMPTION, 2026-11-05):** the load-dependent loss
  scales with `Σ_k |I_line_k|²` on the secondary, normalised so a balanced unity-PF load at the DOE
  reference point gives exactly *XFMR_EFF_AT_REF*. Primary currents are those of an ideal
  transformer (no magnetising or loss current); magnetising Q is ignored (stated limit).
- Rack PDU loss: *RACK_PDU_EFFICIENCY* (UNSOURCED, an `# ASSUMPTION:` unless a source is found).

### 4.4 UPS (`assets/ups.py`)
- Efficiency depends on output load fraction: `η(P_out / *UPS_RATED_W*)`, interpolated linearly from
  points at 25/50/75/100 % load.
  - **Amended 2026-11-04 (M2-a, M2-b):** the points come from the Eaton 93PS datasheet
    (REFERENCES_SIZING row 24, vendor, 400 V class). R#13 is cited as history only. Below 25 % load,
    efficiency is held at its 25 % value (a stated limit).
- Rectifier input power factor varies with load, interpolated from the same datasheet (M2-c).
- **Battery state (amended 2026-11-05, D27):** the state is SoC `z` (charge, not energy), plus the
  active OCV branch. Bounds are `BATT_SOC_MIN_FRAC ≤ z ≤ 1`. The battery starts at
  `BATT_INITIAL_SOC_FRAC` on the charge branch (D24).
  - Reported energy: `batt_energy_wh = E0 + ∫ OCV_branch(z) · I dt`, with
    `E0 = z0 · N_S · N_P · CELL_CAPACITY_AH · CELL_V_NOMINAL_V`. Only differences of this value
    carry meaning; it closes the whole-system energy balance (INVARIANTS D5) exactly.
  - Battery loss each tick: `I² · R0_pack · dt`, plus the coulombic loss on charge
    `(1 − η_c) · OCV · I · dt`. Recorded as `p_batt_loss_w`.
  - OCV and R0 are evaluated at the **start-of-tick** SoC (explicit update).
- **Battery limits (amended 2026-11-05, D28):** cell current limits `CELL_I_MAX_DISCHARGE_A` and
  `CELL_I_MAX_CHARGE_A`, times *N_P*, turned into terminal power limits each tick at the present
  OCV and R0. The charge limit is also capped by the charger rule (C-12); the lower one wins. The
  battery itself enforces the SoC floor and full charge (gates C1, C2). Efficiencies: coulombic
  efficiencies *BATT_COULOMBIC_EFF_CHARGE* and
  *BATT_COULOMBIC_EFF_DISCHARGE* (amended 2026-11-04, C-7: these scale charge (Ah), not energy;
  energy loss comes from `I² · R0_pack`). Chemistry context is in R#11
  and R#12 (R#12 applies to lead-acid only).
- **Battery electrical model (amended 2026-11-04: M2-d Li-ion, D8a NMC, B-1, B-4, B-5).**
  - **Cells and pack:** a synthetic pack of LG INR18650MJ1 NMC cells, *N_S* (= `BATT_N_SERIES`,
    128, C-5) in series × *N_P* in
    parallel. *N_P* is sized by the cell's discharge-current limit, not by energy alone (B-4,
    `docs/SIZING.md`). **Computed in code (2026-11-05, D26):** `sizing.py` derives *N_P* from
    config values; `RIDE_THROUGH_S` is a minimum a test checks, and the real runtime is reported.
  - **OCV from data:** pack OCV is `N_S · OCV_cell(z)`, with `OCV_cell` interpolated piecewise-linearly
    from `data/ocv/nmc_mj1_c25_rest_25c.csv` (Fernando et al. 2023, CC BY 4.0). There is no
    extrapolation outside the measured SoC range of a branch. **Boundary rule (2026-11-05, D25):**
    where a branch has no data (discharge above 90 % SoC, charge below 10 %), the other branch's
    measured value is used; at 90 % the branches differ by 8 mV. Any SoC outside 0–100 % raises.
  - **Two branches (hysteresis, B-5):** the simulated battery uses the **discharge** branch while
    discharging and the **charge** branch while charging. At rest it keeps the branch of its last
    non-zero current. Switching instantly between branches is an `# ASSUMPTION:`; real hysteresis
    changes gradually.
  - **Terminal voltage:** `V = OCV_branch(z) − I · R0_pack`, with `R0_pack = (N_S / N_P) · R0_cell`.
    R0 is constant and labelled an `# ASSUMPTION:`, because the MJ1 datasheet gives only 1 kHz AC
    impedance.
  - **EKF (Troy's `estimation/ekf.py`, M5b):** it uses **one** OCV curve of Troy's choosing. The
    difference between the branches is therefore a real model error, and it is measured and
    reported.
- `charge(p_w, dt_s) -> float` returns the power actually absorbed. `discharge(p_w, dt_s) -> float`
  returns the power actually delivered. The battery never charges and discharges in the same tick.
- The `max_discharge_power_w` attribute is **declared** in the base class. This avoids the lunar
  defect (ARCHITECTURE_EXTRACT §3).

### 4.5 UPS dispatch (`assets/ups_dispatch.py`, **Troy**)
- The full spec header is in the stub (M5, 2026-11-05). Summary here.
- `dispatch(grid_available: bool, p_dc_demand_w: float, battery: BatteryView, dt_s: float) -> DispatchResult`
- `BatteryView` (frozen) has `soc_frac`, `max_charge_power_w` and `max_discharge_power_w`. The two
  limits are DC terminal powers that already include the SoC gates, the current limits and the
  charger rule.
- `DispatchResult` has the fields `p_rect_w ≥ 0`, `p_batt_charge_w ≥ 0`, `p_batt_discharge_w ≥ 0`
  and `p_unserved_dc_w ≥ 0`.
- **Contract:**
  - DC-link balance: `p_rect_w + p_batt_discharge_w − p_batt_charge_w + p_unserved_dc_w = p_dc_demand_w`.
  - While the grid is out, `p_rect_w = 0`.
  - The battery does not charge and discharge in the same tick.
  - The battery limits are respected.
  - While the grid is up, the battery does not discharge (no peak shaving, D2) and nothing is
    unserved: the rectifier is unlimited in v1 (ASSUMPTION, 2026-11-05).
  - `p_unserved_dc_w > 0` only when the demand exceeds `max_discharge_power_w` with the grid out.
  - The function is pure: it returns a decision, and the bus applies it.
  - Troy chooses how much to charge while the grid is up, up to `max_charge_power_w`.

### 4.6 Cooling unit (`assets/cooling_unit.py`)
- `operate(setpoint_c, return_air_c, powered: bool, t_s: float) -> (q_removed_w, p_electric_w)`.
- Heat removal: `q = ṁ · c_p · (T_return − T_supply)`, limited to *CRAH_CAPACITY_W*. The value of
  c_p for air needs a citation.
- Fan and electrical power: there are no verified CRAH curves (REFERENCES §6 says this is a gap). This model is
  an `# ASSUMPTION:` from fan laws and an energy balance, stated in the README.
- **Loss of power is gradual (D20).** The cooling unit is on the utility (non-UPS) path. When
  power is lost:
  - its electrical draw drops to 0 immediately;
  - heat removal decays as `q(t) = q_at_loss · exp(−(t_s − t_loss_s) / *CRAH_COAST_TAU_S*)`.
    This represents fan coast-down and the residual cold in the coil.
  When power returns, normal operation resumes. Any restart delay is a separate constant, an
  `# ASSUMPTION:` unless sourced.
  - This makes the cooling unit **stateful**: it stores `t_loss_s` and `q_at_loss`. That state lives
    in the asset, as the battery's energy does.
  - *CRAH_COAST_TAU_S* has no source in REFERENCES. It is an `# ASSUMPTION:` and must not be tuned
    to make a result look better (CLAUDE.md rule 2). Many real sites put CRAH fans on the UPS
    ("continuous cooling"). That is a scenario switch for later, not v1.
- `operate(setpoint_c, return_air_c, powered, t_s)` therefore also takes `t_s`.

### 4.7 Thermal model (`model/thermal.py`, **Troy**; D12 open)
- Interface only here. The full spec header, including the stability trap, is in the stub
  (`model/thermal.py`, written 2026-11-28); tests in `tests/test_thermal.py`.
- `ThermalState` also carries `stored_heat_j` (sum of C·T over Troy's nodes), so the energy
  balance can be tested without knowing his structure.
- `step(state: ThermalState, it_heat_w: float, q_removed_w: float, dt_s: float) -> ThermalState`.
  It is pure and returns a new state.
- `ThermalState` holds at least `inlet_c` (the rack inlet air temperature, which is what the
  controller and ASHRAE limits refer to, R#26) and `return_c`. Other states (for example server
  mass) are Troy's choice. The structure follows R#28.

---

## 5. Order of operations in one tick: `Engine.step(dt_s) -> Record`

Steps 1–2 use **start-of-tick** state only. The physics reads no clock, does not sleep and does
not print.

| # | Phase | What happens |
|---|---|---|
| 0 | Time | `t_s = tick * dt_s`. If `dt_s` differs from the first call's value, raise `ValueError`. |
| 1 | Observe | Build a frozen `Observation`: `t_s`, grid availability at `t_s`, battery SoC, thermal state, last tick's per-rack served power, and the shed/cap state. |
| 2 | Control | `shedding.decide(obs) -> {rack: Action}` and `cooling.setpoint(obs) -> setpoint_c`. Controllers return values and mutate nothing. The bus applies the actions. |
| 3 | Demand | Each rack's `P_demand` and `Q_demand` at `t_s`, after shed and cap actions. |
| 4 | Electrical | Per-phase sums → PDU loss → UPS output power → `p_dc_demand_w = P_ups_out / η_inv`, using the inverter share of η (exact split at M2) → **`ups_dispatch`** → battery `charge`/`discharge` → grid input power. If `p_unserved_dc_w > 0`, whole racks are dropped in tier order, lowest tier first (AUXILIARY, NON_CRITICAL, then CRITICAL; within a tier, last in `config.RACKS` first), and step 4 is repeated until nothing is unserved; dropped demand is `p_unserved_w` (ASSUMPTION, D29, 2026-11-05). The battery is then charged or discharged once. |
| 5 | Cooling | `cooling_unit.operate(setpoint_c, start-of-tick return_c, powered=grid_available, t_s)`. This uses the start-of-tick thermal state, which creates a **one-tick lag** (D12, Troy). During an outage, heat removal coasts down (D20). |
| 6 | Thermal | `thermal.step(state, it_heat_w, q_removed_w, dt_s)`. `it_heat_w` is the IT served power plus the transformer and rack PDU losses (D21). |
| 7 | Record | Build one flat `Record` (section 7). `tick += 1`. Return the record. |

---

## 6. Shedding (D3, D3a)

- **Tiers:** CRITICAL is never shed or capped. NON_CRITICAL is capped first, then shed. AUXILIARY is
  shed first. The tier order is an `# ASSUMPTION:` (no direct source). Shed fractions are informed
  by R#40, and capping behaviour by R#39.
- **Triggers:** the grid is out and battery SoC is below a shed threshold. A restore threshold above
  it provides hysteresis.
- **Dwell time** is given in **seconds**, so the outcome is the same at every `dt_s`. This avoids
  the lunar one-action-per-tick problem (ARCHITECTURE_EXTRACT §5, point 4).
- **Unserved power** (step 4) is taken from the lowest tier first, so critical load is the last to
  lose power.
- The shedding controller is ordinary code (`control/shedding.py`, Claude). It is not one of Troy's
  three files.

---

## 7. Record schema

There is one flat dict per tick. Keys carry unit suffixes, and no key is ever missing (a missing key
raises an error; it is never skipped silently).

| Group | Keys |
|---|---|
| Time | `tick`, `t_s` |
| Grid | `grid_available`, `p_grid_w`, `q_grid_var`, `s_grid_va` |
| UPS | `p_ups_in_w`, `p_ups_out_w`, `p_ups_loss_w`, `p_batt_charge_w`, `p_batt_discharge_w`, `p_batt_loss_w` (added 2026-11-05 for D5), `batt_energy_wh`, `batt_soc_frac` |
| Transformer | `p_xfmr_loss_w`; primary line currents `i_pri_X_a` for X ∈ {a, b, c} |
| Rack PDUs | `p_pdu_loss_w`; per branch X ∈ {ab, bc, ca}: `p_br_X_w`, `q_br_X_var`, `s_br_X_va`, `i_br_X_a`; secondary line currents `i_line_Y_a` for Y ∈ {a, b, c}; `i_neutral_a`; `i_imbalance_frac` |
| Racks | per rack R (SLD tag): `rack:R:u_frac`, `rack:R:p_demand_w`, `rack:R:p_served_w`, `rack:R:q_served_var`, `rack:R:p_psu_loss_w`, `rack:R:p_nameplate_w`, `rack:R:shed`, `rack:R:cap_w` |
| Totals | `p_it_demand_w`, `p_it_served_w`, `p_shed_w`, `p_unserved_w` |
| Cooling | `cooling_setpoint_c`, `q_removed_w`, `p_cooling_w` |
| Thermal | `inlet_c`, `return_c`, plus any extra state keys Troy's model declares |

**Staged schema (2026-11-05):** each milestone adds the keys of the assets it wires in. M3 (no
UPS, cooling or thermal) records Time, Grid, Transformer, Rack PDUs, Totals and the rack keys
except `shed` and `cap_w`, which arrive with the shedding controller. The full list lives in code
(`schema.py`), and G4 checks the present keys against it.

Energy totals, kWh, MWh and PUE are **not** in the record. `output/metrics.py` computes them from
the record stream (D1). PUE is labelled "simulated PUE" and defined as in R#31 and R#32.

---

## 8. Interfaces

```python
# engine.py
class Engine:
    def __init__(self, scenario: Scenario, seed: int) -> None: ...
    def step(self, dt_s: float) -> Record: ...
    @property
    def tick(self) -> int: ...
    @property
    def t_s(self) -> float: ...

# control/base.py
class ShedController(ABC):
    def decide(self, obs: Observation) -> dict[str, Action]: ...  # pure, returns actions

class SetpointController(ABC):
    def setpoint(self, obs: Observation) -> float: ...            # pure, returns °C

# output/sinks.py
class Sink(Protocol):
    def write(self, record: Record) -> None: ...
    def close(self) -> None: ...
```

- `scenarios.py` is the composition root, and the only file that names concrete classes. This is
  the lunar `main.build_outpost` pattern.

---

## 9. Determinism

- `Engine(scenario, seed)` takes an explicit master seed. Each component that needs randomness gets
  its own `random.Random` from a seed derived from (master seed, component name). There is no global
  `random`, no unused seed constant (the lunar defect, ARCHITECTURE_EXTRACT §6), and no wall-clock
  input.
- v1 may use no randomness at all. If synthetic utilisation noise is added, it uses the component
  RNG described above.
- A fresh engine with the same scenario, seed and `dt_s` produces an identical record stream on the
  same machine. Across machines, records must agree within 1e-9 (relative); file hashes may differ.

---

## 10. Soft real-time runner (M4; D6 and D7 open)

This follows ARCHITECTURE_EXTRACT §8. The runner is the **only** module that reads a clock.

- It uses absolute deadlines: `deadline_k = t0 + k · dt_s / speed`. The speed is 1×, 10× or as fast
  as possible.
- It never skips a physics tick (D6, proposed).
- It records lateness, compute time and overruns to a **separate** timing sink.
- The physics record stream must be identical at every speed.
- Every output says: "soft real-time pacing; no deadline guarantee".

---

## 11. Open questions raised by this spec

| Q | Question | Answer | Decision |
|---|---|---|---|
| Q1 | Distribution voltage and rack connection | **Amended 2026-11-04:** single-phase racks, **line-to-line at 208 V** (option C in the M2 worksheet), so the rack voltage matches the measured server test voltage. Line currents come from the branch currents by phasor relation. Neutral current is reported and is 0 in v1. The Δ–Y step-down stays. | **D19 ACCEPTED, amended** |
| Q2 | Is the cooling unit on the UPS? | No, it is on the utility path. On an outage, heat removal decays gradually rather than stopping instantly (§4.6). | **D20 ACCEPTED** (with coast-down) |
| Q3 | Which losses become room heat? | PDU and transformer losses: yes (in the room). UPS losses: no (separate electrical room). | **D21 ACCEPTED** |
| Q4 | Rack reactive power sign | Lagging (Q > 0) as an `# ASSUMPTION:`. R#19 gives PF magnitude only. | Folded into M2 |
| Q5 | What the cooling controller controls | The CRAH supply-air setpoint, constrained so that `inlet_c` stays in the ASHRAE recommended envelope (R#26). | **D22 ACCEPTED** |
