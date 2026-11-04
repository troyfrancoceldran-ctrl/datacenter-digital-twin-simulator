# Room sizing procedure

**Status: DRAFT, 2026-11-04.** These are Claude Code's suggestions, accepted in principle by Troy.
Values marked SUGGESTION remain open until Troy confirms them or a source replaces them. This
procedure sizes a **hypothetical** server room for a **software simulation**. It is not a design for
a real facility.

**The rule:** every size is either derived by arithmetic from a sourced value, or is one of six
declared free choices. Each free choice is an `# ASSUMPTION:` with a reason. The values were chosen
**before** any simulation run and are not tuned toward a result (CLAUDE.md rule 2).

---

## Step 0: sourced inputs

| Symbol | Value | Source |
|---|---|---|
| `P_IDLE_W` | 72.8 W | SPECpower_ssj2008 result 20250729-01531, Dell PowerEdge R6715, active idle |
| `P_PEAK_W` | 374 W | Same result, 100 % target load |
| `PF_IDLE`, `PF_PEAK` | 0.871, 0.991 | Same result, `-power.txt` details report |
| Rack voltage `V_BR` | 208 V line-to-line | D19, matching the result's 208 V test voltage. Nominal value UNVERIFIED against ANSI C84.1 (R#6). |
| Inlet limits | 18–27 °C recommended, 15–32 °C allowable (A1) | ASHRAE reference card, Table 2.1 (R#26) |

**Update 2026-11-04:** sources for the pending terms are now checked (`docs/M2_CONFIG_WORKSHEET.md`
§6). The switch is about 124 W typical if M2-f is accepted, which would add 6 × 124 = 744 W to the IT
load. The UPS, transformer and battery values wait on Troy's decisions M2-a to M2-e. Symbols stay
symbols until then.

## Step 1: free choice: racks and tiers (SUGGESTION)

**Six racks, two per branch.** Three branches is the minimum that exercises the 3-phase math. Two
racks per branch lets each branch hold racks of different tiers, so shedding visibly changes the
balance.

| Rack | Branch | Tier (D3a) | Servers |
|---|---|---|---|
| RACK-AB1 | A–B | CRITICAL | 10 |
| RACK-AB2 | A–B | NON_CRITICAL | 8 |
| RACK-BC1 | B–C | CRITICAL | 10 |
| RACK-BC2 | B–C | NON_CRITICAL | 8 |
| RACK-CA1 | C–A | CRITICAL | 10 |
| RACK-CA2 | C–A | AUXILIARY | 6 |

Each rack also holds one top-of-rack switch.

- **Reason for unequal server counts:** branch C–A carries less load (16 servers, against 18 on the
  other branches). The room is therefore mildly unbalanced even before any shedding, which exercises
  the line-current and imbalance outputs. This choice is made for demonstration, not taken from a
  source.
- **AUXILIARY** is the lowest-priority rack (for example batch or test work). v1 has no other
  auxiliary loads.

## Step 2: free choice: servers per rack (SUGGESTION, set in Step 1)

10 / 8 / 6 servers of 1U each, plus a 1U switch, fit easily in a standard rack. The 42U height
(EIA-310) is UNVERIFIED and is in the sizing prompt. The counts were chosen to keep each rack's
branch circuit current moderate (Step 3 check), not to match a surveyed density.

## Step 3: derived: IT load and currents (arithmetic)

| Quantity | Formula | Value (servers only; + n·`P_SW_W` pending) |
|---|---|---|
| IT peak, whole room | 52 × 374 W | **19,448 W** |
| IT idle, whole room | 52 × 72.8 W | **3,785.6 W** |
| Branch A–B or B–C peak | 18 × 374 W | 6,732 W |
| Branch C–A peak | 16 × 374 W | 5,984 W |
| Largest rack peak (10 servers) | 10 × 374 W | 3,740 W |
| Largest rack current at peak | 3,740 / (208 × 0.991) | ≈ 18.1 A |
| Branch A–B current at peak | 6,732 / (208 × 0.991) | ≈ 32.7 A |
| Nameplate (largest rack) | 10 × 800 W PSU (1 PSU, as tested) | 8,000 W, more than 2× the measured peak (the R#16 point) |

**Check to source later:** the rack branch-circuit rating and the continuous-load rule. The NEC
continuous-load rule is UNVERIFIED and not in REFERENCES. Branch circuits are drawn only, not modelled.

## Step 4: free choice: UPS headroom (SUGGESTION)

- **Suggested rating `UPS_RATED_W` = 30,000 W.** The peak IT load is then about 65 % of rating
  (19,448 / 30,000), which leaves headroom for the switches and for future growth. Schneider's sizing FAQ (vendor,
  `REFERENCES_SIZING.md` row 7) recommends a connected load of about 80 % of capacity. 65 % is
  inside that.
- **Problem found while sizing:** at idle IT load the UPS is at about **12.6 %** of rating
  (3,785.6 / 30,000). R#13 gives efficiency points only from 25 % to 100 % load. Below 25 % the
  model has no data, so options are:
  - (a) hold efficiency constant at the 25 % value, and state this as a limit;
  - (b) find a source with low-load points;
  - (c) size the UPS smaller.
  **This is Troy's decision.** It is not fixed by tuning.

## Step 5: free choice: battery ride-through (SUGGESTION)

- **Suggested: 10 minutes at peak IT load.** This sits inside the vendor and trade ranges in
  `docs/REFERENCES_SIZING.md` rows 8–11: 5–10 min (Legrand, vendor), 10 min at 100 % load
  (FacilitiesNet, one practitioner), 5–15 min for a server room (gse.kz, retailer). None of these
  is a standard, so the value stays an `# ASSUMPTION:` that cites them. v1 has no generator (§1 of the SPEC), so the battery is
  the only backup. Ten minutes is long enough for the outage scenario to show the shed tiers acting
  and the cooling coast-down (D20) heating the room. Typical ride-through values are in the sizing
  prompt, item 2.
- **Battery energy:**
  `BATT_CAPACITY_WH = P_IT_peak × t / (η_inv × η_dis) / (1 − SOC_MIN_FRAC)`.
  The first factor is 19,448 W × 10/60 h = **3,241.3 Wh**. The η values and the SoC reserve are
  pending sources (sizing prompt, item 3).

## Step 6: free choice: cooling capacity (SUGGESTION)

- **Heat to remove at peak:** `Q_peak = P_IT_peak + n·P_SW + P_rack_PDU_loss + P_xfmr_loss` (D21).
  The UPS losses are excluded because the UPS is in a separate room.
- **Suggested: `CRAH_CAPACITY_W = 1.25 × Q_peak`,** a single unit (v1 has one CRAH, so no N+1).
  With servers only, this is about 24.3 kW, finalised once the pending terms are known. The
  1.25 margin is an `# ASSUMPTION:`, pending the sizing prompt (item 7).

**Update 2026-11-04:** superseded by a catalogue unit. The CRAH is the Trane TR-COS-060-CW-EC
(25.1 kW sensible, worksheet §11.4), about 1.2× the room's peak heat. The 1.25 margin is no longer
used.

## Step 7: free choice: time step and run length (SUGGESTION)

- **Suggested `DT_S` = 1 s.** It must be much smaller than the shortest thermal time constant in
  Troy's model (D12). Once Troy's parameters exist, a test checks `DT_S ≤ τ_min / 10`. The factor
  10 is an `# ASSUMPTION:`.
- **Suggested runs:**
  - a 24 h normal day (utilisation profile only);
  - a 2 h outage scenario, with the grid lost at 30 min for longer than the battery lasts, so that
    shedding, unserved load and the thermal excursion are all exercised.

---

## Summary of free choices

| # | Choice | Suggested value | Pending source (sizing prompt item) |
|---|---|---|---|
| 1 | Racks and tiers | 6 racks, 2 per branch | 1 |
| 2 | Servers per rack | 10 / 8 / 6 | 1 |
| 3 | UPS headroom | 30 kW rating (about 65 % at peak) | 2 |
| 4 | Battery ride-through | 10 min at peak IT | 2, 3 |
| 5 | Cooling capacity | Trane TR-COS-060-CW-EC, 25.1 kW (about 1.2× peak); replaced the 1.25 margin | 7 |
| 6 | Time step, runs | 1 s; a 24 h day and a 2 h outage | 12 |

If a source later gives a different typical value, the value changes **before** results are
reported, and the change is logged in `PROGRESS.md`.
