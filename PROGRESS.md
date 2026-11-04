# Build Progress

Data center power/thermal digital twin: a **software simulation only**. It is not a real data center,
not real telemetry and not a product. Nothing here runs on hardware.

> **Status, 2026-11-04:** M0 not started. The architecture extract is done
> (`docs/ARCHITECTURE_EXTRACT.md`). Open decisions D1–D12 below block M1 onward.

## Working agreement

Taken from `CLAUDE.md`. That file wins if the two ever disagree.

- **Troy writes:** `model/thermal.py`, `control/cooling.py`, `assets/ups_dispatch.py`.
  - For each of those, Claude Code writes only the spec header, a `NotImplementedError` stub, and
    tests derived from the spec. Missing implementations report SKIP.
- **Claude Code writes:** everything else, after Troy approves the spec for that milestone.
- **When Troy says one of his files is done:** Claude Code runs the tests, reports the failing line
  and why, and never edits Troy's code.
- **Git:** one branch per task, diff shown before every commit, small commits. Claude Code never
  pushes.
- **Numbers:** every constant either cites a source or is tagged `# ASSUMPTION:`. No tuning toward
  an expected result. Surprising results are reported and work stops.
- **Done means:**
  - tests pass;
  - the README states assumptions and limits;
  - raw output is saved under `results/`;
  - every README number reproduces with one command.

## Decisions

| ID | Question | Proposed default | Status |
|---|---|---|---|
| D1 | Canonical units | Seconds for time. Watts for power. Joules or Wh for energy: **Troy picks one**. | OPEN |
| D2 | What `assets/ups_dispatch.py` owns | The policy for when the UPS charges or discharges. The bus calls it; the bus does not do merit-order dispatch. | OPEN |
| D3 | Is IT load ever shed or throttled? | No. IT load is always demanded, and any shortfall is reported, not hidden. | OPEN |
| D4 | v1 asset scope | Grid, UPS, PDU, IT racks, one cooling unit. Generator, ATS, chiller and weather come later. | OPEN |
| D5 | AC quantities or watts only? | Watts only, stated as an assumption in the README. | OPEN |
| D6 | Runner overrun policy | Never skip a physics tick; catch up and report the lag. | OPEN |
| D7 | Paced-runner output | stdout summary plus a CSV/JSONL file. A live stream comes later and would be a new dependency. | OPEN |
| D8 | SoC estimator (EKF) in scope? | No. | OPEN |
| D9 | Which lunar files may be copied (not just re-derived)? | Decide per file at each milestone. | OPEN |
| D10 | Dependencies | stdlib plus `pytest` only. matplotlib is asked about at M8. | OPEN |
| D11 | Repo setup | `git init` here, with `Jarvis/` and `first_prompt_*.md` in `.gitignore` so the lunar copy is never committed. | **DONE 2026-11-04**: `git init` run, `.gitignore` verified (`git check-ignore -v Jarvis` → `.gitignore:2:Jarvis/`) |
| D12 | Thermal integration scheme and the one-tick cooling lag | **Troy decides**, because it is his file. The spec will state the stability trap. | OPEN |

## Milestones

Recommended order. Each milestone is one or more branches. M3 and M4 do not depend on Troy's three
files, so Claude Code can build them while Troy works on M5–M7.

- [x] **Pre-M0: Architecture extract** (Claude, 2026-11-03). Output: `docs/ARCHITECTURE_EXTRACT.md`.
      It is read-only analysis of the lunar sim, and no code was written.

- [ ] **M0: Repo scaffold** (Claude, after D10 and D11)
      - `git init`, `.gitignore` (excluding `Jarvis/`, `__pycache__/`, `.venv/`), `requirements.txt`,
        empty package folders.
      - First commit on `main`. Work after that happens on branches.

- [ ] **M1: Spec before code** (Claude drafts, Troy approves; needs D1–D5)
      - `docs/SPEC.md` will cover:
        - the system boundary;
        - a one-line power diagram (grid → UPS → PDU → racks, plus the cooling unit);
        - units;
        - the order of operations inside one tick;
        - the record schema;
        - the controller interfaces.
      - `tests/INVARIANTS.md` will list conservation, purity, "varies with input", boundaries,
        determinism, and pacing-independence.

- [ ] **M2: Sourced config** (Troy chooses values; Claude finds candidate sources and drafts)
      - `config.py`: each constant gets a citation or `# ASSUMPTION:` with a reason.
      - The README assumption list starts here.

- [ ] **M3: Core skeleton without UPS or thermal** (Claude)
      - `assets/base_asset.py`, `engine.py` (`step(dt_s)`, integer tick counter), `bus.py`,
        `assets/grid.py`, `assets/it_load.py`, `assets/pdu.py`, `output/sinks.py`.
      - Conservation is checked on every tick at two or more step sizes.
      - `scenarios.py` runs a grid-only case.

- [ ] **M4: Soft real-time runner** (Claude; needs D6, D7)
      - `runtime/clock.py`: `MonotonicClock` and `FakeClock`.
      - `runtime/runner.py`: speed factor 1×, 10× and as fast as possible.
      - Reports jitter and overruns.
      - Test: the physics history is byte-identical at every speed.
      - The jitter measurement and its raw output are saved under `results/`, labelled "soft
        real-time, no deadline guarantee".

- [ ] **M5: UPS** (Claude writes `assets/ups.py` plus the `ups_dispatch.py` spec, stub and tests;
      **Troy** implements `ups_dispatch.py`; needs D2)
      - Adds a scripted grid-outage scenario.

- [ ] **M6: Thermal model** (Claude writes the `model/thermal.py` spec, stub and tests; **Troy**
      implements it; needs D12)
      - The thermal update is wired in after dispatch.

- [ ] **M7: Cooling setpoint control** (Claude writes `control/base.py` with a setpoint-controller
      interface, plus the `control/cooling.py` spec, stub and tests; **Troy** implements
      `cooling.py`)

- [ ] **M8: Metrics and measurement** (Claude)
      - `output/metrics.py`: energy totals, unserved energy, temperature excursions, and PUE
        labelled as a simulated quantity.
      - Measurement scripts run several seeds and save raw output under `results/`.
      - Any comparison is measured inside this repo; nothing is claimed beyond that.

- [ ] **M9: README and release check** (Claude drafts; **Troy** writes the AI-use disclosure and
      the who-wrote-what section in his own wording)
      - Covers assumptions, limits, and a one-command reproduction of every number.
      - Every number is re-run to confirm it reproduces before publishing.
      - **Troy pushes.**

## Log

- 2026-11-03: Architecture extract written. Findings in the lunar sim were reported, not fixed:
  - `RANDOM_SEED` is unused;
  - `main.py:148-149` leaves out the dt factor;
  - `run_hil.py` silently skips the `unserved_w` field;
  - `max_discharge_power_w` is undeclared;
  - the README and PROGRESS test counts disagree.
- 2026-11-04: PROGRESS.md created.
