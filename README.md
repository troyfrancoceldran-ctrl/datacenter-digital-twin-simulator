# Data Center Digital Twin Simulator

> **This is a software simulation.** It is not a real data center: it uses no real telemetry and runs
> on no hardware. "Digital twin" is used by analogy only, because no physical system or live data
> feeds this model (see `docs/SPEC.md`).

**Status: work in progress.** The power path runs from the grid through the UPS (with its Li-ion
battery) and the transformer to the racks, with a paced runner. The battery estimator, early load
shedding, cooling and room temperature are not written yet. Progress is tracked in
[`PROGRESS.md`](PROGRESS.md).

## Try it

- One simulated day, as fast as possible:
  `python scenarios.py --out run.jsonl`
- Ten simulated minutes, paced at 10x real time:
  `python -m runtime.runner --speed 10 --duration 600 --out run.jsonl`
- Long runs at a 1 s step write large files, so use a larger `--dt` for long runs.

## What it will simulate

- **Power path:** 480 V utility → online double-conversion UPS (Li-ion battery) → step-down
  transformer → 208 V server racks
- **Servers:** 6 racks of real server models, using the measured power curve of a published
  SPECpower result
- **Cooling:** one cooling unit with a setpoint controller, with rack inlet temperature checked
  against the ASHRAE limits
- **Battery:** state of charge estimated with an Extended Kalman Filter (EKF)
- **Outages:** grid loss, battery ride-through, load shedding by priority, and cooling coast-down
- **Later:** a web page with a live single-line diagram, and an AI cooling setpoint optimizer trained
  only on this simulation's output

## Where to look

- [`PROGRESS.md`](PROGRESS.md): milestones and decisions
- [`docs/SPEC.md`](docs/SPEC.md): how the simulation works, including the single-line diagram
- [`docs/SIZING.md`](docs/SIZING.md): how the room was sized
- [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md): what is not modelled, and why
- [`docs/REFERENCES.md`](docs/REFERENCES.md) and the other `docs/REFERENCES_*.md` files: the
  sources

## Rules this project follows

- Every number cites a source or is labelled as an assumption.
- No claim of savings or accuracy unless it is measured in this repo.
- Every result will be reproducible with one command.

## Paced runs (soft real-time)

The runner can play the simulation at real time, at 10x, or as fast as possible. It is **soft
real-time: no deadline guarantee.** Measured on one Mac (macOS, Python 3.14), 600 ticks of
0.1 s, 3 repeats per speed ([`results/m4_jitter/`](results/m4_jitter/)):

| Speed | Time between ticks | Typical start delay (p50) | Worst start delay | Overruns |
|---|---|---|---|---|
| 1x | 100 ms | 3.4-4.9 ms | 13.4 ms | 0 in 3 runs |
| 10x | 10 ms | 1.9 ms | 18.7 ms | 1 in 3 runs |
| As fast as possible | none | n/a | n/a | n/a (606-849x real time) |

- Every paced tick started a little late; the runner never skipped a tick and caught up after
  the one overrun.
- On this Mac the physics output was identical in all 9 runs (same SHA-256), whatever the speed.
- Across machines, compare values within 1e-9, not file hashes: floating-point results can differ
  in the last digits. A rerun on another machine matched to about 1e-14, but its file hashes
  differed (reported by that rerun; not repeated here, UNVERIFIED).
- Reproduce: `.venv/bin/python results/m4_jitter/measure.py` (about 3.5 min). Numbers will differ
  on another machine or under other load.

## UPS and battery (simulation results, M5)

What the simulated UPS does:
- While the grid is up, the rectifier feeds the servers and recharges the battery.
- When the grid fails, the battery takes over with no gap (an "online" UPS).
- When the battery can no longer carry everything, whole racks are switched off, lowest priority
  first.
- The rule that splits power between servers and battery is Troy's code
  ([`assets/ups_dispatch.py`](assets/ups_dispatch.py)).

No figures yet: plotting is added at milestone M8. Every number below comes from the files in
`results/`. These runs use no randomness, so the seed does not change them.

**Grid failure, never restored** (grid lost at 30 min; [`results/m5_outage/`](results/m5_outage/))

| Time step | Battery carries full load for | All racks off at | Battery left at the end |
|---|---|---|---|
| 1 s | 57.9 min | 57.9 min | 15.0002 % |
| 10 s | 57.8 min | 58.0 min | 15.0039 % |
| 60 s | 58.0 min | 58.0 min | 15.0122 % |

- About 58 min of backup at the night-time load of this made-up room. The size comes from
  [`docs/SIZING.md`](docs/SIZING.md); nothing was tuned to reach it.
- The battery stops at its 15 % floor, as designed.
- **Finding:** the priority order buys almost nothing. Low-priority racks go off only about
  1 second before the critical ones, because racks are cut only once the battery is already empty.
  Cutting low-priority racks early is the next milestone (M5c).
- Reproduce: see the command at the top of
  [`results/m5_outage/summarize.py`](results/m5_outage/summarize.py).

**Grid returns at peak load with an empty battery** (grid out 13:00–14:00;
[`results/m5_recharge/`](results/m5_recharge/))

| Time step | Battery when grid returns | Peak power through the rectifier | Back to full after |
|---|---|---|---|
| 10 s | 15.3 % | 25.5 kW | 52.5 min |
| 60 s | 16.6 % | 25.5 kW | 52.0 min |

- Servers plus recharging peak at about 25.5 kW, below the UPS's 30 kW rating.
- Troy's charging cap (30.65 kW) never had to act in this run.
- What limits charging to about 11 kW is probably the cells' charge-current limit. Not checked
  (UNVERIFIED).
- Reproduce: `.venv/bin/python results/m5_recharge/measure.py`

**Limits of these results**
- One made-up room, one battery design, one load curve. Not a real UPS or real data.
- The battery resistance is a rough value (see `CELL_R0_OHM` below). Runs with double resistance
  are planned but not done yet.
- The battery's charge is known exactly here. A real UPS has to estimate it; that estimator is
  milestone M5b.

## Assumptions

Every number in [`config.py`](config.py) cites a source or is listed here. These are choices made
for a **hypothetical** room, chosen before any run and never tuned to get a result. A test fails if
an assumption in `config.py` is missing from this list.

**Time and runs**
- `DT_S` = 1 s time step: much shorter than how fast room temperature changes.
- `DAY_RUN_S` = 24 h: one normal day of server load.
- `OUTAGE_RUN_S` = 2 h and `OUTAGE_START_S` = 30 min: the grid fails after 30 min and stays out
  longer than the battery lasts.
- `MASTER_SEED` = 1: only makes runs repeatable. Nothing random is simulated yet, so the seed
  does not change current results. Once sensor noise is added (M5b), results will be reported
  over several seeds.

**Room layout**
- `RACKS`: 6 racks, 2 on each pair of phases, with 10, 8 or 6 servers. The uneven split makes the
  three phases slightly unbalanced on purpose, to show phase currents.
- `SWITCHES_PER_RACK` = 1 network switch per rack.
- `TIER_ORDER`: critical racks are never shed, then non-critical, then auxiliary. No standard
  gives this order.

**Equipment**
- `SERVER_Q_LAGGING`: server reactive power is assumed inductive (lagging). The benchmark gives
  only its size.
- `PSU_COUNT_PER_SERVER` = 2 and `PSU_REDUNDANT_SPARES` = 1: two power supplies per server, one as
  a spare. The benchmark tested with one. This only affects reported PSU losses, not wall power.
- `RACK_PDU_RESISTANCE_OHM` = 0: wiring losses inside the rack power strip are ignored (no source).
- `XFMR_RATED_VA` = 30 kVA: the next standard transformer size above the room's peak load.
- `UPS_RATED_W` = 30 kW: peak server load is about 65 % of the UPS rating, inside vendor advice of
  about 80 %.
- `RIDE_THROUGH_S` = 10 min of battery at peak load, inside the 5–15 min range in vendor and trade
  sources. No standard sets this.
- `BATT_N_SERIES` = 128 battery cells in series, copied from a real UPS battery cabinet design.
  This keeps the pack voltage inside the range a 480 V UPS accepts. The pack itself is made up.
- `BATT_COULOMBIC_EFF_CHARGE` = 0.999 and `BATT_COULOMBIC_EFF_DISCHARGE` = 1.0: almost no charge
  is lost when charging, close to lab results for this battery type, but not measured for this
  cell. Heat loss in the battery comes from its internal resistance instead.
**Cooling unit**
- `CRAH_COAST_TAU_S` = 10 s: after a power cut, cooling fades out over about 10 s as the fans
  spin down. No source measures this; it is estimated from a measured 30 s airflow change.
- `CRAH_COAST_TAU_SENSITIVITY_S` = 0 s and 30 s: every outage result is also shown with these
  values, so you can see how much this guess matters.
- `CRAH_RESTART_DELAY_S` = 0 s: no delay when power returns. It never comes into play in v1 runs.

**Small equipment details**
- `PSU_EFF_HOLD_BELOW_FIRST_POINT`: below 10 % load, power-supply efficiency stays at its 10 %
  value. This only changes reported losses, not power drawn.
- `SWITCH_PF` = 0.95: the network switch's power factor. No datasheet gives it.
- `XFMR_NO_LOAD_SHARE_AT_REF` = 0.5: the transformer's losses are split half fixed, half
  load-dependent at its test point. This matches the federal efficiency exactly.
- `UPS_INVERTER_EFF_EXPONENT` = 0.5: the UPS's two conversion stages lose equal amounts.
- The UPS charging rule is read as a share of the UPS rating, with straight lines between the
  brochure's points.

**Model choices (definitions, not numbers)**
- Phase current imbalance is the largest gap from the average line current, divided by that
  average. This is the usual voltage-unbalance formula used for current; not checked against a
  standard.
- When the three phases are unequal, the transformer's load-dependent loss grows with the sum of
  the squared line currents (resistive heating per phase). Its magnetising current is ignored.

**Battery**
- `CELL_R0_OHM` = 40 mΩ: the cell's internal resistance. The datasheet gives only an AC value,
  used here as DC. The real DC value is probably higher.
- `CELL_R0_SENSITIVITY_FACTORS`: every battery result is also shown with double resistance.
- `BATT_INITIAL_SOC_FRAC` = 100 %: the battery starts full, as a UPS battery normally is.
- When the battery cannot carry the whole load, whole racks are switched off, lowest priority
  first. Real systems may cut power more finely.
- The UPS rectifier has no power limit in this model.
- Grid-up charging (Troy's rule): the battery charges only with the room left under
  `UPS_DC_LIMIT_W`, the power the inverter draws at full rated output (about 30.65 kW). This is
  computed from the UPS datasheet values, not a new number.
- Experiment choice, not a setting: the recharge run puts the outage at 13:00–14:00, so the grid
  returns at the daily peak.

**Load shedding and server load**
- `SHED_AUX_SOC_FRAC` = 60 %, `CAP_NONCRIT_SOC_FRAC` = 45 %, `SHED_NONCRIT_SOC_FRAC` = 30 %: when
  each rack group is cut or limited as the battery drains. Chosen so each step shows up in the
  outage run; no source.
- `RESTORE_MARGIN_FRAC` = 10 points and `SHED_DWELL_S` = 30 s: stop racks switching on and off
  repeatedly.
- `CAP_LOAD_POINT_FRAC` = 50 %: a limited server draws its measured power at 50 % load.
- `UTIL_MIN_HOUR` = 02:00 and `UTIL_MAX_HOUR` = 14:00: server load is lowest at night and
  highest in the afternoon, following a smooth daily curve between 10 % and 50 %.

Where each value comes from: [`docs/M2_CONFIG_WORKSHEET.md`](docs/M2_CONFIG_WORKSHEET.md) §10–§11.

## Who wrote what and AI use

- I made every design decision, project idea(extended from my lunar microgrid simulation), approving config.py values, and writing dispatch() function and its charging rule. I also wrote the estimation/ekf,thermal model, and control systems program. 
- The rest of the components(program) and markdown file are written by Claude Code (Anthropic)
