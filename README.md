# Data Center Digital Twin Simulator

> **This is a software simulation.** It is not a real data center: it uses no real telemetry and runs
> on no hardware. "Digital twin" is used by analogy only, because no physical system or live data
> feeds this model (see `docs/SPEC.md`).

**Status: v1.0.0 released (2026-11-30).** The power path runs from the grid through the UPS (with its Li-ion
battery) and the transformer to the racks, with a paced runner. A battery charge estimator,
early load shedding, one cooling unit with a setpoint controller, a room temperature model and
run metrics are in, each with simulation results and figures below, plus a replay web page
and a live page with what-if controls. Later work (the M10 optimizer, a Canadian voltage
variant) is tracked in [`PROGRESS.md`](PROGRESS.md).

## Try it

- One simulated day, as fast as possible:
  `python scenarios.py --out run.jsonl`
- Ten simulated minutes, paced at 10x real time:
  `python -m runtime.runner --speed 10 --duration 600 --out run.jsonl`
- Long runs at a 1 s step write large files, so use a larger `--dt` for long runs.

## What it simulates

- **Power path:** 480 V utility → online double-conversion UPS (Li-ion battery) → step-down
  transformer → 208 V server racks
- **Servers:** 6 racks of real server models, using the measured power curve of a published
  SPECpower result
- **Cooling:** one cooling unit with a setpoint controller, with rack inlet temperature checked
  against the ASHRAE limits
- **Battery:** state of charge estimated with an Extended Kalman Filter (EKF)
- **Outages:** grid loss, battery ride-through, load shedding by priority, and cooling coast-down
- **Web pages:** a replay page and a live page with what-if controls, both with a live
  single-line diagram (see W1 and W2 below).
- **Not in v1.0:** an AI cooling setpoint optimizer (M10), trained only on this simulation's
  output.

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
- Every result reproduces with one command.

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

Every number below comes from the files in `results/`. These runs use no randomness, so the seed
does not change them.

**Grid failure, never restored** (grid lost at 30 min; [`results/m5_outage/`](results/m5_outage/))

| Time step | Battery carries full load for | All racks off at | Battery left at the end |
|---|---|---|---|
| 1 s | 57.9 min | 57.9 min | 15.0002 % |
| 10 s | 57.8 min | 58.0 min | 15.0039 % |
| 60 s | 58.0 min | 58.0 min | 15.0122 % |

![Battery charge falling to the 15 % floor about 58 minutes after the grid fails](docs/images/m5_outage_battery.png)

- About 58 min of backup at the night-time load of this made-up room. The size comes from
  [`docs/SIZING.md`](docs/SIZING.md); nothing was tuned to reach it.
- The battery stops at its 15 % floor, as designed.
- **Finding:** the priority order buys almost nothing. Low-priority racks go off only about
  1 second before the critical ones, because racks are cut only once the battery is already empty.
  Cutting low-priority racks early (M5c, below) fixes this.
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
- The battery resistance is a rough value (see `CELL_R0_OHM` below). The M5b runs below include
  double resistance; the M5 runs above do not.
- The battery's charge is known exactly in these M5 runs. The estimate a real UPS would use is
  measured below (M5b).

## Battery charge estimate (simulation results, M5b)

What it does:
- A real UPS cannot see its battery's charge directly. It measures current and voltage, both
  with errors, and estimates the charge from them.
- Here a modelled battery monitor (errors from an Eaton monitor data sheet, including a constant
  1 A current error) feeds Troy's estimator ([`estimation/ekf.py`](estimation/ekf.py)), an
  extended Kalman filter.
- Run: the M5 outage (grid lost at 30 min), 5 random seeds for the sensor noise, 10 s step.

**How far the estimate is from the true charge** (during the outage;
[`results/m5b_ekf/`](results/m5b_ekf/); percentage points of charge)

| Case | Worst error | Typical (RMS) error | Estimate when the true charge hits 15 % |
|---|---|---|---|
| Battery as modelled (5 seeds) | +0.27 to +0.29 | 0.09–0.10 | 15.26–15.29 % |
| Battery resistance twice the model's value (5 seeds) | −13.90 to −13.95 | 8.59–8.62 | 7.01–7.06 % |

![Estimated charge running about 8 points below the true charge when the battery resistance is doubled](docs/images/m5b_estimate_r0x2.png)

- When the estimator's battery model is right, the estimate stays within about 0.3 points of the
  truth, even with the 1 A sensor error. The voltage keeps pulling it back.
- **When the real battery's resistance is double what the estimator assumes, the estimate is up
  to 14 points too low.** It reads 7 % when the battery is really at 15 %. The battery
  resistance is a rough value (see `CELL_R0_OHM`), so this case matters.
- **The estimator is overconfident.** It reports its own uncertainty as about 0.02 points, far
  smaller than its real errors (0.3 points, or 14 with the resistance mismatch).
- The 1 s and 60 s steps give worst errors of +0.51 and +0.81 points (seed 1), larger than at
  10 s; its noise setting was worked out for a 10 s step.
- Reproduce: `.venv/bin/python results/m5b_ekf/measure.py`

## Early load shedding (simulation results, M5c)

What it does:
- When the grid fails, the UPS sheds less important racks early, so the battery lasts longer for
  the critical ones. Rules ([`control/shedding.py`](control/shedding.py)):
  - auxiliary racks off below 60 % charge;
  - non-critical racks limited (servers held at half load) below 45 %, off below 30 %;
  - critical racks are never touched.
- Racks come back only once the grid is back and the charge is 10 points above the threshold,
  one step at a time, at most one change every 30 s.
- The charge it acts on is either the true value or Troy's estimate (M5b).
- Run: the M5 outage, 10 s step, 5 seeds for the estimate runs.
  ([`results/m5c_shedding/`](results/m5c_shedding/))

**When the critical racks lose power** (minutes after the grid fails)

| Battery | No shedding | Shedding on the true charge | Shedding on the estimate (5 seeds) |
|---|---|---|---|
| As modelled | 58.0 | 68.0 | 67.8 |
| Resistance twice the model's value | 55.8 | 65.8 | 72.0 |

![Critical racks lose power at 58 minutes without shedding and at 68 minutes with early shedding](docs/images/m5c_critical_served.png)

- In this simulation, shedding keeps the critical racks powered about 10 minutes longer.
- With the estimate, the result matches the true-charge case when the battery is as modelled.
- With double resistance, the estimate reads about 8 points low (M5b), so racks are shed about
  8 minutes early (non-critical racks off at 42 min instead of 50). The critical racks then last
  6 minutes *longer* than with a perfect sensor. A cautious error here costs non-critical service,
  not critical uptime.
- The 5 seeds give the same times to 0.1 minute: the sensor noise is small next to the 10 s step.
- **Capping saves nothing at night:** the servers already run below the 50 % cap level, so only
  shedding cuts the load in this outage.
- The thresholds are demonstration choices with no source (see Assumptions).
- Reproduce: `.venv/bin/python results/m5c_shedding/measure.py`

## Room temperature after cooling fails (simulation results, M6)

What the simulated room does:
- One cooling unit (a modelled Trane CRAH) blows air at a fixed 13.6 °C. That value is derived:
  at the room's design peak load it brings the air exactly to ASHRAE's recommended 27 °C limit.
- The cooling unit is not on the UPS. When the grid fails it stops, and its cooling fades out
  over about 10 s.
- The servers keep running on the UPS battery, so their heat keeps going into the room.
- The room model is Troy's ([`model/thermal.py`](model/thermal.py)): the room air plus the
  heat-storing mass of the servers, which warm and cool slowly.
- The room is warmed up for one simulated day first, then the grid fails at 00:30 (night load).

**How fast the room passes the ASHRAE limits** ([`results/m6_room_outage/`](results/m6_room_outage/);
1 s time step)

| Cooling fade-out time | Air at the outage | Passes 27 °C (recommended) after | Passes 32 °C (allowable) after |
|---|---|---|---|
| 0 s (stops at once) | 19.3 °C | 20.8 min | 43.8 min |
| 10 s (used for results) | 19.3 °C | 20.9 min | 44.0 min |
| 30 s | 19.3 °C | 21.3 min | 44.4 min |

![Rack inlet rising from 19 °C past 27 °C at about 21 minutes and 32 °C at about 44 minutes after cooling fails](docs/images/m6_room_inlet.png)

- In this simulation, the room passes the allowable 32 °C limit about 44 minutes after the cooling
  fails. The UPS battery carries the servers for about 58 minutes (M5), so the room overheats
  before the battery runs out.
- The servers' stored heat matters a lot: with room air only, the same limit was passed after
  85 seconds. How fast the cooling fades (0–30 s) changes the times by under a minute.
- The 10 s and 60 s time steps agree with 1 s to within about 2 minutes.
- Reproduce: `.venv/bin/python results/m6_room_outage/measure.py`

**Limits of these results (important)**
- The server mass is borrowed from racks in a university test room (Erden 2013), not measured
  on these servers.
- No walls or floor store heat, no heat leaves through them, and the servers never shut down
  when they get hot. Real rooms warm more slowly; real servers protect themselves.
- The room is treated as fully mixed: rack inlet air equals the air going back to the cooling
  unit. Real rooms with hot/cold aisles feed the racks cooler air.

## Cooling controller vs fixed setpoint (simulation results, M7)

What changes:
- **Fixed setpoint (baseline):** the cooling unit always blows 13.6 °C air.
- **Troy's controller** ([`control/cooling.py`](control/cooling.py)): every tick it nudges the
  supply air warmer or colder to hold the rack inlet at 25 °C, the low end of the DOE/NREL
  guide's 77–79 °F advice.

**A normal day** (day 2, after a day of warm-up; [`results/m7_controller/`](results/m7_controller/))

| Run | Rack inlet (mean) | Rack inlet (range) | Time inside 18–27 °C |
|---|---|---|---|
| Fixed setpoint | 20.9 °C | 19.0–22.7 °C | 100 % |
| Troy's controller | 25.0 °C | 25.0–25.0 °C (±0.03 K) | 100 % |

**When the grid fails at 00:30** (cooling stops; the servers keep running on the UPS)

| Run | Inlet when power fails | Passes 27 °C after | Passes 32 °C after |
|---|---|---|---|
| Fixed setpoint | 19.3 °C | 21 min | 44 min |
| Troy's controller | 25.0 °C | 0.5 min | 18 min |

![Over a day the fixed setpoint lets the inlet swing between 19 and 23 °C while the controller holds 25 °C](docs/images/m7_inlet_day.png)

![After cooling fails the controlled room passes 32 °C at about 18 minutes, the fixed-setpoint room at about 44](docs/images/m7_inlet_outage.png)

- The controller holds the inlet steady at its target all day; the fixed setpoint lets it drift
  by about 4 K with the server load.
- **Trade-off:** a warmer room has less margin when cooling fails. In this simulation the room
  passes the 32 °C limit about 26 minutes sooner with the controller.
- **No energy comparison:** the cooling fan runs at full power in both runs and the chiller plant
  is not modelled, so this simulation cannot show any energy saving.
- 10 s time step; 60 s gives the same day results to within 0.2 K and outage times within 2 min.
- Reproduce: `.venv/bin/python results/m7_controller/measure.py`

## Energy and simulated PUE (simulation results, M8)

One simulated day with the grid up (day 2, 60 s step; [`results/m8_metrics/`](results/m8_metrics/)),
computed by [`output/metrics.py`](output/metrics.py):

| Run | IT energy | Utility energy | Cooling fan | UPS losses | Simulated PUE |
|---|---|---|---|---|---|
| Fixed setpoint | 264.1 kWh | 282.5 kWh | 64.4 kWh | 12.6 kWh | 1.31 |
| Troy's controller | 264.1 kWh | 282.5 kWh | 64.4 kWh | 12.6 kWh | 1.31 |

- PUE = (utility energy + cooling electricity) ÷ IT energy, counted only while the grid is up.
- **Read it as a simulated number, not a real PUE.** The chiller plant, lighting and the UPS
  room's own cooling are not modelled, so a real room would score higher.
- Both runs score the same because the cooling fan always runs at full power here. This model
  cannot show whether the controller saves energy.
- Reproduce: `.venv/bin/python results/m8_metrics/measure.py`
- Figures: `.venv/bin/python results/figures/make_figures.py` (needs
  `pip install -r requirements-tools.txt`; see [ADR 0004](docs/adr/0004-matplotlib-for-result-figures.md)).

## Replay web page (W1)

![Replay page during the outage: single-line diagram, battery, racks capped and shed, phase currents and energy so far](docs/images/w1_replay.png)

- A page that plays back one recorded run of the simulation, like a video with a time slider.
- The run has everything switched on: the grid fails at 00:30 and returns at 01:30, the battery
  carries the servers, the estimate tracks the battery, racks are shed and restored, and the room
  warms without cooling.
- It shows a live single-line diagram, the racks' states, phase currents, energy so far, and charts
  of power, battery charge and rack inlet temperature. The browser computes nothing: every number
  is from the recorded run.
- Same colours and fonts as Troy's lunar microgrid page, with a dark mode that follows your system.
- An **advanced view** redraws the single-line diagram with symbols in the style of IEC 60617
  (breakers, rectifier and inverter, battery, Δ/Y transformer, busbar, SVC). The symbols follow
  manufacturer charts; the IEC standard itself (a paid database) was not checked.
  - Breakers swing open and closed to show which circuits have power. The model has no
    protection, so nothing trips: this only shows the energised state.
  - The grid's power factor is shown live. With the online UPS it stays at 1.00.
- An **About** section at the bottom summarises this README.
- **Open it online:** https://troyfrancoceldran-ctrl.github.io/datacenter-digital-twin-simulator/
- **Or locally:** double-click `web/index.html` (no server needed).
- **Rebuild its data:** `.venv/bin/python tools/export_replay.py`
- Charts use [uPlot](web/vendor/uplot/LICENSE) (MIT), saved in the repo, not loaded from the web.
  Fonts (IBM Plex) load from Google Fonts; without internet the page falls back to system fonts.

## Live web page with what-ifs (W2)

- The same page, but the simulation runs **live on your computer** and you can change things
  while it runs:
  - fail or restore the grid;
  - override the cooling setpoint, or hand it back to Troy's controller;
  - scale the server load (50–150 %);
  - force the auxiliary or non-critical racks to shed, cap or stay on.
- Each change takes effect at the next simulation tick, never halfway through one.
- Every change is saved with its tick, so any live session can be rebuilt exactly. A real
  session with six changes, stopped abruptly, was rebuilt with all 444 ticks identical.
- A timing panel shows how late each tick started. It is **soft real-time: no deadline
  guarantee.** On the test Mac, 17 of 419 ticks overran at 60× and 105 of 395 at 300×
  (one run each; your computer will differ).
- **Run it:** `.venv/bin/python -m runtime.live_server --speed 60`, then open
  `http://127.0.0.1:8000/?live`. It warms up one simulated day first (a few seconds), and
  serves only your own computer (127.0.0.1).
- **Check a saved session replays exactly:** `.venv/bin/python -m runtime.live live_run`
- It cannot run on GitHub Pages (Pages hosts files, not Python); the online page is the replay.

## Assumptions

Every number in [`config.py`](config.py) cites a source or is listed here. These are choices made
for a **hypothetical** room, chosen before any run and never tuned to get a result. A test fails if
an assumption in `config.py` is missing from this list.

**Time and runs**
- `DT_S` = 1 s time step: much shorter than how fast room temperature changes.
- `DAY_RUN_S` = 24 h: one normal day of server load.
- `OUTAGE_RUN_S` = 2 h and `OUTAGE_START_S` = 30 min: the grid fails after 30 min and stays out
  longer than the battery lasts.
- `MASTER_SEED` = 1: only makes runs repeatable. Only the battery monitor's sensor noise is
  random; those results (M5b, M5c) are reported over 5 seeds. All other results use no randomness.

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
**Room and servers (temperature model)**
- `SERVER_HEAT_CAPACITY_J_PER_K`: each rack is given the heat-storing mass of one rack in a
  university test room (Erden 2013, 4 × 95 kJ/K). Our servers are a different, newer model, so
  this is a scale choice, not a measurement.

**Cooling unit**
- Fixed supply air (13.6 °C), derived from ASHRAE's 27 °C recommended inlet maximum and the
  design-peak heat. It is the fixed-setpoint baseline; Troy's controller (M7) moves it instead
  when switched on.
- `CRAH_COAST_TAU_S` = 10 s: after a power cut, cooling fades out over about 10 s as the fans
  spin down. No source measures this; it is estimated from a measured 30 s airflow change.
- `CRAH_COAST_TAU_SENSITIVITY_S` = 0 s and 30 s: every outage result is also shown with these
  values, so you can see how much this guess matters.
- `CRAH_RESTART_DELAY_S` = 0 s: no delay when power returns. It never comes into play in v1 runs.

**Live page what-ifs (W2)**
- `LIVE_LOAD_SCALE_MIN` = 50 % and `LIVE_LOAD_SCALE_MAX` = 150 %: how far the live page can scale
  the server load up or down. A demonstration range, not measured.

**Cooling controller (Troy's, M7)**
- `COOLING_SETPOINT_MAX_C` = 25 °C: the supply air is never warmer than the inlet target.
- `COOLING_GAIN_PER_TICK` = 0.05: how hard the controller corrects each tick, chosen before
  measuring. It acts per tick, so it reacts about 6× slower in real time at 60 s steps.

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
- Battery charge estimator settings (Troy's EKF). Its noise settings are computed from the
  monitor errors below by a published method; these three are choices:
  - `EKF_INITIAL_SD_FRAC` = 5 %: how unsure the estimator is that the battery starts full.
  - `EKF_REFERENCE_DT_S` = 10 s: the time step its noise setting is computed for.
  - `EKF_BRANCH` = discharge: which of the two measured voltage curves it uses.
- Battery monitor (what the charge estimator sees), from an Eaton monitor data sheet that gives
  only accuracy, not noise:
  - `BATT_MONITOR_CURRENT_RATING_A` = 100 A sensor, the smallest size above the pack's 60 A limit.
  - `BATT_MONITOR_CURRENT_BIAS_A` = 1 A: the full ±1 % accuracy as a constant error, reading
    slightly high.
  - `BATT_MONITOR_CURRENT_NOISE_A` = 0.33 A random error (3 × noise = the accuracy bound).
  - `BATT_MONITOR_VOLTAGE_NOISE_V` = 0.18 V random error, from a sensor spec meant for lead-acid
    blocks, applied to the whole Li-ion pack (a weak match).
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

## Contributing

- Issues and pull requests are welcome; Troy reviews every one. See
  [`CONTRIBUTING.md`](CONTRIBUTING.md) for the steps and the project's rules.

## License

- Code: [MIT](LICENSE). Third-party exceptions are listed in [`NOTICE`](NOTICE).
- `data/ocv/`: CC BY 4.0, derived from Fernando et al. (2023); see
  [`data/ocv/ATTRIBUTION.md`](data/ocv/ATTRIBUTION.md).
- `web/vendor/uplot/`: uPlot, MIT, by Leon Sorokin.

## Who wrote what and AI use

**What I did**
- The project idea, extended from my lunar microgrid simulation.
- Every design decision (logged as D-numbers in `PROGRESS.md`).
- Choosing the hardware, finding or approving every source, and approving every value in
  `config.py`.
- I wrote these four files myself:
  - `assets/ups_dispatch.py`: how UPS power is split between the servers and the battery,
    including my charging limit.
  - `estimation/ekf.py`: the battery charge estimator (extended Kalman filter).
  - `model/thermal.py`: the room temperature model (room air plus server heat mass).
  - `control/cooling.py`: the cooling setpoint controller.
- For those four files, Claude Code wrote the spec and the tests first; I wrote the code. I asked
  for step-by-step hints and syntax help along the way, and Claude Code fixed formatting (and split
  two long error messages) at my request.

**What Claude Code (Anthropic; generally Claude Opus 5.5) did**
- All other code: the engine, the electrical model (grid, UPS, battery, transformer, PDUs, racks),
  the cooling unit, the battery monitor, load shedding, the paced runner, metrics and the
  connections between all parts.
- All tests, measurement scripts and figures.
- First drafts of the documentation, which I reviewed.
- Searching for and checking sources against the values in `config.py`; I approved each one
  before it was used.

**Every result in this README comes from this software simulation.** None of it was measured on
real equipment.
