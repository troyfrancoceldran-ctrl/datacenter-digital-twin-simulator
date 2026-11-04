# Data Center Digital Twin Simulator

> **This is a software simulation.** It is not a real data center: it uses no real telemetry and runs
> on no hardware. "Digital twin" is used by analogy only, because no physical system or live data
> feeds this model (see `docs/SPEC.md`).

**Status: work in progress.** Planning and the specification are done. The simulation code is not
written yet. Progress is tracked in [`PROGRESS.md`](PROGRESS.md).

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

## Assumptions

Every number in [`config.py`](config.py) cites a source or is listed here. These are choices made
for a **hypothetical** room, chosen before any run and never tuned to get a result. A test fails if
an assumption in `config.py` is missing from this list.

**Time and runs**
- `DT_S` = 1 s time step: much shorter than how fast room temperature changes.
- `DAY_RUN_S` = 24 h: one normal day of server load.
- `OUTAGE_RUN_S` = 2 h and `OUTAGE_START_S` = 30 min: the grid fails after 30 min and stays out
  longer than the battery lasts.
- `MASTER_SEED` = 1: only makes runs repeatable. Results are always reported over several seeds.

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
- `CRAH_CAPACITY_MARGIN` = 1.25: the cooling unit can remove 25 % more heat than the peak. No
  source gives a margin.

More assumptions will be added as the open values are decided (see
[`docs/M2_CONFIG_WORKSHEET.md`](docs/M2_CONFIG_WORKSHEET.md) §10).

## Who wrote what and AI use

- To be written by Troy, in his own words.
