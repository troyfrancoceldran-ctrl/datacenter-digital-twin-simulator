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

## Who wrote what and AI use

- To be written by Troy, in his own words.
