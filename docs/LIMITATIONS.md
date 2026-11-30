# Project limitations

This file lists what this **software simulation** does not model, or models with weak or unreachable
sources. **Troy's rule (2026-11-04):** when a source is missing or unreachable, the gap is written
here as a limitation. The value is not invented, and the gap is not hidden. The README (M9) copies
this list.

Each entry gives what the limitation is, why it exists, and what it affects. R#n is
`docs/REFERENCES.md`, SZ#n is `docs/REFERENCES_SIZING.md`, and worksheet § refers to
`docs/M2_CONFIG_WORKSHEET.md`.

## Scope (by design, SPEC §1)

- No generator, ATS, chiller plant or outdoor weather. One room and one cooling unit.
- No harmonics, transients, voltage sag or swell, or voltage dynamics. Voltages are nominal constants.
- No protection: breakers are drawn on the SLD but never trip.
- No peak shaving. No standard was found (R#15).
- Battery charge is estimated by a one-state EKF from a simulated monitor (M5b); the true charge is
  also recorded, for comparison only.
- The thermal model is lumped, with two nodes: room air and server mass (D12, Troy's file). It has
  no spatial temperature field, so the web page shows no room heat map.
- **The room is fully mixed:** rack inlet air equals the air returning to the CRAH. Real rooms with
  hot and cold aisles feed the racks cooler air.
- **No walls, floor or ceiling** store heat, and no heat leaves through them; servers never shut
  down when they get hot. After a cooling failure the simulated room keeps warming for as long as
  the UPS carries the servers (M6).

## Electrical sources

- **ANSI C84.1-2020:** 480Y/277 V and 208Y/120 V are confirmed in Table 1 of the **2006** edition.
  The 2020 page was not checked against a licensed copy (worksheet §6.2 item 5).
- **UPS efficiency** comes from a 400 V-class vendor datasheet (Eaton 93PS, SZ#24) used as a proxy
  for a US 480 V unit (M2-a). The R#13 figures are 2005-era hardware and are cited as history only.
- **UPS input power factor** is the Eaton 93PS 30 kW row (rev014 §5.2.2 d): 1.00 at every load
  point, printed to two decimals. The grid side therefore shows no reactive power from the UPS.
  Read by Troy in a browser; Claude Code could not open the PDF.
- **UPS efficiency below 25 % load** is held at its 25 % value. No source found has lower points,
  and the room idles at about 12.6 % of UPS rating (M2-b).
- **Transformer loss:** DOE gives a minimum efficiency only at 35 % load (10 CFR 431.196(a)(2)). The
  split into no-load and load losses is an assumption (M2-e).
- **Rack PDU:** fixed self-consumption only (vendor, SZ#25). I²R loss is set to 0. PDU phase
  balancing has no authoritative source (R#9).
- **Top-of-rack switch:** constant power (vendor typical, SZ#28). Its power factor is an assumption.
- **Battery** values (efficiency, minimum SoC, charge rate) come from trade press and vendor sources
  only (SZ#13–18). No standard was read; IEEE 1184 is paywalled.

## IT load

- **Server power** is one SPECpower result (Dell R6715, 20250729-01531): a vendor-tuned Java
  benchmark, not a real service workload.
- **The benchmark ran with one PSU.** Real servers usually run 1+1. Wall power is kept as measured,
  and the PSU split is for reporting only.
- **The benchmark inlet was 27.8 °C** (above the A1 recommended 27 °C). Fan power at other inlet
  temperatures is not modelled, so IT power may be slightly overstated at cooler inlets.
- **Utilisation** is a synthetic daily cosine between 10 % and 50 % (bounds from Barroso & Hölzle
  2007, a 2007-era fleet). Times of day and shape are assumptions; all racks follow the same curve.

## Cooling

- **The CRAH is one catalogue unit** (Trane TR-COS-060-CW-EC, 25.1 kW). Its fan power is the
  **nominal motor rating** (3.6 hp), not measured input power, and it runs at that power whenever
  the grid is up (fixed airflow, no part-load curve). Capacity is rated at 85 °F (29.4 °C) return
  air; other conditions differ. The brochure prints no supply voltage.
- **No chiller plant**, lighting or UPS-room cooling is modelled, so the simulated PUE understates a
  real one, and no cooling-energy comparison is possible (M8: 1.31 for both setpoint strategies).
- **Room size** comes from a vendor rule of thumb (2.6 m² per rack, APC WP-144) and the TIA-942
  *minimum* ceiling height (2.6 m), so the room volume is the smallest compliant one.
- **Server thermal mass is borrowed:** each rack gets the mass of one rack in Erden's university
  test room (4 × 95 kJ/K, a value the thesis itself calls an assumption from material
  properties). Our servers are a different, newer model.
- The **coast-down time constant** after power loss has no source (D20). Erden (2013) measures a
  70 s coil time constant only for chilled-water loss with fans running, a different event. The
  10 s value is estimated from his 30 s airflow change and is reported with 0 s and 30 s runs.
- No N+1 cooling. Margin over peak heat is about 1.2× from the catalogue size, not a design rule.

## Standards status not verified

- **ISO/IEC 30134-2** (PUE): a 2026 edition is reported, but iso.org could not be opened
  (worksheet §6.2 item 3).
- **LBNL-5763E** per-test shed percentages are only partly resolved (handoff, R#40).
- **ASHRAE reference card:** values are cited individually; the card may not be reproduced.

## Control choices

- **Shed and restore thresholds**, dwell time and the cap level have no source (SZ#46). They are
  chosen so each tier acts in the outage run, not to optimise anything.
- **The SVC is an ideal steady-state model** (Troy's addition, 2026-11-30): it cancels reactive
  power at the utility point up to its rating, with no losses, thyristor dynamics, harmonics or
  voltage control. Its rating is the racks' design-peak reactive power (2.87 kvar, computed, not
  sourced). With the online UPS the grid already sees power factor 1.00, so it idles at 0 var;
  it only acts in the no-UPS scenario. The cooling fan's power factor is not modelled.
- **The DC link's earthing is not modelled;** the advanced diagram labels it floating.
- **Racks are shed or dropped whole.** Capping holds a rack's servers at their measured 50 % load
  point; real systems can cap more finely.
- **Capping does nothing at night:** the servers then run at about 10-15 % load, below the 50 %
  cap, so a "capped" rack draws exactly what it would uncapped (seen in the W1 showcase run).
  Only shedding saves battery energy at night. Reported, not changed (CAP_LOAD_POINT_FRAC).
- **The cooling controller's gain acts per tick:** it reacts about 6× slower in real time at a 60 s
  step than at 10 s. Its 25 °C inlet target (DOE/NREL guide) leaves less margin in an outage: the
  room passes 32 °C after about 18 min instead of 44 (M7).
- The switch power factor, the transformer loss split and the UPS rectifier/inverter split are
  assumptions with small effects (README).

## Timing

- **Soft real-time only.** The runner reports lateness and overruns. It makes no deadline guarantee.
- **Every paced tick starts late** on the test Mac: about 3-5 ms at 1x and about 2 ms at 10x
  (p50, `results/m4_jitter/`). Why it is larger at 1x is UNVERIFIED (likely OS sleep overshoot).
- **Compute time per tick is 6-9x longer when paced** than when run flat out (p50 about 0.4-0.7 ms
  vs 0.07 ms). The cause is UNVERIFIED (likely CPU power saving between sleeps).
- **Timing results describe one machine.** They change with hardware, OS version and background
  load; they are not a performance claim.

## Battery and estimator (added 2026-11-04)

- **The pack is synthetic:** LG MJ1 NMC cells scaled to a vendor-like series string. It is not a
  real UPS battery product. The Eaton cabinet used as a voltage example has LMO cells, not NMC.
- **The OCV curve comes from one cell type** (LG INR18650MJ1, Fernando et al. 2023, CC BY 4.0), with
  10 rest points at 25 °C. There is no temperature dependence or ageing, and the pack is treated as
  identical, balanced cells (no weakest-cell cutoff).
- **Hysteresis:** the charge and discharge rest voltages differ by up to 62 mV (worksheet §9.2). How
  this is handled is decision B-5.
- **Mixed vendor sources for the UPS:** efficiency and PF come from the Eaton 93PS (400 V,
  VRLA), while the battery voltage range comes from the Galaxy VS (480 V, Li-ion capable). No single
  UPS gives all three for a 30 kW, 480 V, Li-ion setup.
- **Coulombic efficiency** (0.999 charge, 1.0 discharge) is close to NMC811 lab results, not
  measured for MJ1. Self-discharge is not modelled.
- **Internal resistance is the AC bound used as DC** (40 mΩ at 1 kHz). The M5b and M5c results are
  also shown with it doubled; the M5, M6 and M7 results are not.
- **UPS charging rule** comes from the Galaxy VS brochure; reading "% of output power" as % of rating
  and the straight line between its points are assumptions.
- **Internal resistance is constant.** The MJ1 datasheet's ≤40 mΩ is 1 kHz AC impedance, not a
  measured DC resistance against SoC.
- **The power limit sets the pack size:** MJ1's 10 A maximum (about 2.86C) is labelled "Max.
  Discharge Current", not explicitly continuous.
- **A one-state EKF cannot estimate sensor bias.** Voltage feedback limits drift but can leave a
  persistent SoC offset. This is measured and reported, not claimed away.
- **Nearly matched model:** the simulated battery and the EKF share the same cell data, except that
  the EKF uses one OCV branch and the nominal resistance. Results are a software demonstration,
  not validation against real battery dynamics.
- **The EKF is overconfident:** it reports about 0.02 percentage points of uncertainty while its
  real error is about 0.3 points, or 14 points when the battery resistance is doubled (M5b).
- **EKF noise settings are derived for a 10 s step;** at 1 s and 60 s the error is larger.
- **Sensor noise levels are assumptions.** Vendor accuracy specs are bounds, not noise standard
  deviations.
