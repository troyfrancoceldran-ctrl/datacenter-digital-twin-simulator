# Build Progress

Data center power/thermal digital twin: a **software simulation only**. It is not a real data center,
not real telemetry and not a product. Nothing here runs on hardware.

> **Status, 2026-11-30:** v1.0.0 is tagged (M0–M9, W1, W2 done). Next, after v1.0: M10
> (optimizer) and the Canadian voltage variant.
> Open decisions: none for v1.0. D14 (optimizer scope) is decided at M10.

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
- **Missing or unreachable sources** are written into `docs/LIMITATIONS.md` as project
  limitations, never filled with an invented value (Troy, 2026-11-04).
- **Done means:**
  - tests pass;
  - the README states assumptions and limits;
  - raw output is saved under `results/`;
  - every README number reproduces with one command.

## Decisions

| ID | Question | Proposed default | Status |
|---|---|---|---|
| D1 | Canonical units | Time in s. Power in W (P), var (Q), VA (S). Energy stored internally as **Wh**. Reported as **kWh**, and as **MWh** for whole-system consumption. Conversion happens only in the output layer, as in the lunar sim (`assets/base_asset.py:25-26` there). | **ACCEPTED 2026-11-04** |
| D2 | What `assets/ups_dispatch.py` owns | It replaces the bus's merit-order dispatch. Each tick it decides how load power is split between the grid path and the UPS battery. That covers outage ride-through and, optionally, battery sharing with the grid while the grid is up (peak shaving). The bus only calls it. | **ACCEPTED 2026-11-04**, owner Troy. The topology fact still applies: an online UPS sits in series, so grid power also passes through its converter. Peak shaving needs a cited real-world source before it goes in. |
| D3 | Is load ever shed? | Yes, shedding is in. | **ACCEPTED 2026-11-04**. Details are in D3a. |
| D3a | What is sheddable, and in what priority order? | Proposed tiers: critical IT (never shed) > non-critical IT racks (shed, or power-capped) > auxiliary loads. Cooling is not shed directly; it is limited by the thermal model. | **ACCEPTED 2026-11-04**. A real-world source for the tiers is still needed (D16). |
| D4 | v1 asset scope | Grid, UPS, PDU, IT racks, one cooling unit. Generator, ATS, chiller and weather come later. Scale: one rack or server room (from the screenshot). | **ACCEPTED 2026-11-04** |
| D5 | AC quantities? | Yes. The grid is 3-phase AC. | **ACCEPTED 2026-11-04**. Details are in D5a. |
| D5a | AC model depth for v1 | Proposed: per-phase P and Q. Each rack is assigned to a phase, with a power factor per load. Outputs are line currents, phase imbalance and S. The UPS battery side is DC. Harmonics, transients and voltage dynamics are out of scope and stated as limits. | **ACCEPTED 2026-11-04**. Per-phase was chosen over balanced-only because rack-to-phase balancing is a real PDU concern. |
| D6 | Runner overrun policy | Never skip a physics tick; catch up and report the lag. | **ACCEPTED 2026-11-05** |
| D7 | Paced-runner output | stdout summary plus a CSV/JSONL file. A live stream comes later and would be a new dependency. | **ACCEPTED 2026-11-05**: stdout summary plus JSONL. |
| D8 | SoC estimator (EKF) in scope? | Yes (Troy, 2026-11-04). A one-state EKF for the Li-ion UPS battery, re-derived from the lunar design (`estimator/include/ekf.hpp`: coulomb-count predict, OCV-voltage correct). The shedding controller acts on the **estimated** SoC. | **ACCEPTED 2026-11-04**. D8a: **NMC**. D8b: **pure Python**, standard library only, re-derived from the lunar `ekf.hpp`, with a header naming that file. D8c: **Troy writes it** (proposed path `estimation/ekf.py`; Troy adds it to the CLAUDE.md list himself; Claude Code writes only the spec header, stub and tests). D8d: sources being searched by Troy (Claude chat and Perplexity). |
| D9 | Which lunar files may be copied (not just re-derived)? | Decide per file at each milestone. | **ACCEPTED 2026-11-05**: re-derive, do not copy. New files follow the lunar pattern and name the lunar file they re-derive from in their header. |
| D10 | Dependencies | stdlib plus `pytest` only. matplotlib is asked about at M8. | Superseded by D13 |
| D11 | Repo setup | `git init` here, with `Jarvis/` and `first_prompt_*.md` in `.gitignore` so the lunar copy is never committed. | **DONE 2026-11-04**: `git init` run, `.gitignore` verified (`git check-ignore -v Jarvis` → `.gitignore:2:Jarvis/`) |
| D12 | Thermal integration scheme and the one-tick cooling lag | **Troy decides**, because it is his file. The spec will state the stability trap. | **DECIDED 2026-11-29 (Troy):** two nodes, room air plus server mass (Erden option A1); explicit update with sub-steps of at most 10 s. |
| D13 | Professional practice toolchain | Runtime: stdlib only. Dev only: `pytest`, `pytest-cov`, `ruff` (lint and format), `mypy`. Plus `pyproject.toml`, Conventional Commits, `CHANGELOG.md`, decision records in `docs/adr/`, and a GitHub Actions CI file (it runs when Troy pushes). | **ACCEPTED 2026-11-04**. Any further dependency still needs Troy's approval. |
| D14 | What "AI-driven cooling setpoint optimizer" means here | v1 ships a fixed-setpoint baseline. The optimizer is a later milestone (M10), trained and evaluated **only on this simulation's output**. The README may say "inspired by the published DeepMind/Google approach". It may not say "modeled on", "matches" or anything about savings unless that is measured in-repo against the baseline across several seeds (CLAUDE.md). | **DEFERRED to M10** (after v1.0). v1 ships the fixed baseline and Troy's M7 controller. |
| D15 | The screenshot file | Commit it as `docs/images/core_idea.png`. It is currently untracked at the repo root, and its filename contains a non-ASCII space. | **ACCEPTED 2026-11-04**. Troy confirmed on 2026-11-29 that the image is his own work. |
| D16 | References | Troy searches for the references himself and shares the ones needed. Claude Code opens each shared link and checks it before it is cited in the README, `docs/REFERENCES.md` or `config.py`. | **LIST RECEIVED 2026-11-04** as `docs/REFERENCES.md` (Troy's file, unchanged). Link check done; content is checked per constant at M2. |
| D17 | Grid region | US/Canada 60 Hz. ANSI/NEMA C84.1 (REFERENCES #6) covers the US. Canadian voltages need CSA C235, which is not in the list yet (UNVERIFIED). | **ACCEPTED 2026-11-04**. v1 cites C84.1; Canada is added only once a CSA C235 source is shared. |
| D18 | The term "digital twin" | Keep the project name. The README adds one sentence saying it is a simulation with no physical counterpart or live data, citing the definitions (REFERENCES #43, #45). | **ACCEPTED 2026-11-04**. The sentence is written at M9. |
| D19 | Rack connection and voltages | Single-phase racks, **line-to-line at 208 V** (branches AB, BC, CA). Δ–Y step-down in the floor PDU (proposed 480 V → 208Y/120 V, to be confirmed against ANSI C84.1 at M2). Line currents come from the branch currents by phasor relation. Neutral current is reported and is 0 in v1. | **ACCEPTED 2026-11-04, amended the same day** from line-to-neutral to line-to-line (M2 worksheet option C), so the rack voltage matches the chosen server's 208 V test voltage (SPEC §4.3). |
| D20 | Cooling during an outage | The cooling unit is on the utility (non-UPS) path. On power loss its draw stops, and heat removal decays as exp(−t/τ) (fan coast-down and residual coil cold). τ is an `# ASSUMPTION:` unless sourced, and is never tuned. | **ACCEPTED 2026-11-04** (SPEC §4.6) |
| D21 | Losses that heat the room | Transformer and rack PDU losses: yes. UPS losses: no (separate electrical room). | **ACCEPTED 2026-11-04** |
| D22 | What the cooling controller sets | The CRAH supply-air setpoint, with rack inlet kept in the ASHRAE recommended envelope (REFERENCES #26). | **ACCEPTED 2026-11-04** |
| D23 | Web page (an enhanced version of the lunar page) | The browser only displays; all physics stays in Python, so no JS physics port and no conformance drift. **v1 replay page** (after M8, static, hostable on GitHub Pages): live SVG SLD, 3-phase panel (bars, imbalance, neutral current, phasor diagram, primary vs secondary currents), rack elevation view, inlet temperature against the ASHRAE bands (no invented spatial heat map), source on hover from `config.py`, energy panel with simulated PUE. **v2 live page** (after M4): records streamed from the paced runner over `http.server`; what-if controls (outage, setpoint, utilisation, force shed) applied at tick boundaries and logged, so a run replays exactly; honest timing panel. **Later:** timeline and run comparison. | **ACCEPTED 2026-11-04**, including the what-if controls. Charts: uPlot, vendored and pinned, for time series only (ADR 0002). |
| D24 | Battery state at t = 0 | Full: SoC 1.0, on the charge branch (`BATT_INITIAL_SOC_FRAC`). | **ACCEPTED 2026-11-05** (ASSUMPTION) |
| D25 | OCV where a branch has no data | Use the other branch's measured value (discharge > 90 %, charge < 10 %); anything outside 0–100 % raises. | **ACCEPTED 2026-11-05** |
| D26 | Parallel strings N_P | Computed in `sizing.py` from config (expected 6, worksheet §11.3; report and stop if not). `RIDE_THROUGH_S` becomes a checked minimum. | **ACCEPTED 2026-11-05** |
| D27 | Battery state variable | SoC. `batt_energy_wh = E0 + ∫ OCV·I dt` so D5 closes; bounds in SoC (15–100 %). | **ACCEPTED 2026-11-05** |
| D28 | Battery limits | Cell current limits × N_P, as power at the present voltage; charge also capped by the charger rule (C-12). The battery enforces its SoC gates. | **ACCEPTED 2026-11-05** |
| D29 | Battery cannot cover the load | Drop whole racks, lowest tier first, until it fits; dropped demand is `p_unserved_w`. | **ACCEPTED 2026-11-05** (ASSUMPTION) |
| D30 | Shedding controller timing | New milestone M5c, after the EKF (M5b), acting on estimated SoC. M5 drains to the floor with no early shedding. | **ACCEPTED 2026-11-05** |

## Milestones

Recommended order. Each milestone is one or more branches. M3 and M4 do not depend on Troy's three
files, so Claude Code can build them while Troy works on M5–M7.

- [x] **Pre-M0: Architecture extract** (Claude, 2026-11-03). Output: `docs/ARCHITECTURE_EXTRACT.md`.
      It is read-only analysis of the lunar sim, and no code was written.

- [x] **M0: Repo scaffold** (Claude, after D11 and D13; branch `chore/scaffold`)
      - `git init` and `.gitignore` (done under D11).
      - `pyproject.toml` (tool config), `requirements-dev.txt` (exact pins), `CHANGELOG.md`,
        `docs/adr/` (ADR 0001 records D13), `.github/workflows/ci.yml`.
      - Empty packages `assets`, `model`, `control`, `runtime`, `output`; `results/`; a scaffold
        test that every package imports.
      - Local check 2026-11-04 (Python 3.14.3): ruff check, ruff format, mypy and pytest pass
        (5 passed). CI is untested until Troy pushes. Merged to `main` 2026-11-04.

- [x] **M1: Spec before code** (Claude drafts, Troy approves; needs D1–D5)
      - `docs/SPEC.md` will cover:
        - the system boundary;
        - a one-line power diagram (grid → UPS → PDU → racks, plus the cooling unit);
        - units;
        - the order of operations inside one tick;
        - the record schema;
        - the controller interfaces.
      - `tests/INVARIANTS.md` will list conservation, purity, "varies with input", boundaries,
        determinism, and pacing-independence.

- [x] **M2: Sourced config** (Troy chooses values; Claude finds candidate sources and drafts)
      - `config.py`: each constant gets a citation or `# ASSUMPTION:` with a reason.
      - The README assumption list starts here.
      - 2026-11-04: `config.py` complete on `feat/config-py` (C-1 to C-12 decided, worksheet
        §10-§11). Thermal parameters stay with Troy (D12). Merged to `main` 2026-11-04.

- [x] **M3: Core skeleton without UPS or thermal** (Claude)
      - `assets/base_asset.py`, `engine.py` (`step(dt_s)`, integer tick counter), `bus.py`,
        `assets/grid.py`, `assets/rack.py`, `assets/server.py`, `assets/pdu.py`,
        `output/sinks.py` (names per SPEC §1; `it_load.py` dropped 2026-11-05).
      - Decisions 2026-11-05: grid feeds the floor PDU directly until the UPS lands (M5); record
        schema is staged per milestone; rack PDU loss is inside branch power (D3 amended);
        transformer load loss scales with Σ I_line²; imbalance = max deviation / mean. The last
        two are ASSUMPTIONS listed in the README.
      - Conservation is checked on every tick at two or more step sizes.
      - `scenarios.py` runs a grid-only case.
      - 2026-11-05: done on `feat/core-skeleton`. 159 tests pass (ruff, format, mypy clean).

- [x] **M4: Soft real-time runner** (Claude; needs D6, D7)
      - `runtime/clock.py`: `MonotonicClock` and `FakeClock`.
      - `runtime/runner.py`: speed factor 1×, 10× and as fast as possible.
      - Reports jitter and overruns.
      - Test: the physics history is byte-identical at every speed.
      - The jitter measurement and its raw output are saved under `results/`, labelled "soft
        real-time, no deadline guarantee".
      - 2026-11-05: done on `feat/runner`. 178 tests pass. Measurement in `results/m4_jitter/`
        (3 repeats x 1x, 10x, max). Open follow-up (Troy, maybe): an experiment on start lateness,
        e.g. a short spin-wait before each release, on its own branch.

- [x] **M5: UPS** (Claude writes `assets/ups.py` plus the `ups_dispatch.py` spec, stub and tests;
      **Troy** implements `ups_dispatch.py`; needs D2)
      - Adds a scripted grid-outage scenario.

- [x] **M5b: SoC estimator (EKF)** (Claude Code writes the spec, stub and tests; **Troy** writes `estimation/ekf.py`; after M5; needs D8d)
      - A one-state EKF fed by a modelled battery instrument (current noise and fixed bias, voltage
        noise) and seeded per SPEC §9. The shedding controller acts on the estimated SoC.
      - Measured against true SoC across several seeds, with raw output under `results/`.
      - 2026-11-09: `ekf.py` done by Troy (67 tests pass); instrument model added
        (`assets/battery_instrument.py`). Open: D8d noise/tuning values, wiring, the seeded run.

- [x] **M5c: Shedding controller** (Claude; after M5b; D30)
      - `control/shedding.py`: tier thresholds, restore margin and dwell from config (SPEC §6),
        acting on the EKF's estimated SoC.

- [x] **M6: Thermal model** (Claude writes the `model/thermal.py` spec, stub and tests; **Troy**
      implements it; needs D12)
      - The thermal update is wired in after dispatch.

- [x] **M7: Cooling setpoint control** (Claude writes `control/base.py` with a setpoint-controller
      interface, plus the `control/cooling.py` spec, stub and tests; **Troy** implements
      `cooling.py`)

- [x] **M8: Metrics and measurement** (Claude)
      - `output/metrics.py`: energy totals, unserved energy, temperature excursions, and PUE
        labelled as a simulated quantity.
      - Measurement scripts run several seeds and save raw output under `results/`.
      - Any comparison is measured inside this repo; nothing is claimed beyond that.

- [x] **M9: README and release check** (Claude drafts; **Troy** writes the AI-use disclosure and
      the who-wrote-what section in his own wording)
      - Covers assumptions, limits, and a one-command reproduction of every number.
      - Includes the room sizing procedure (summary of `docs/SIZING.md`: sourced inputs, derived
        loads, the six declared free choices and their reasons).
      - Every number is re-run to confirm it reproduces before publishing.
      - **Troy pushes.**

- [x] **W1: Web page v1, replay** (Claude; after M8; D23, ADR 0002)
      - A static page that replays a recorded JSONL run and can be hosted on GitHub Pages. Every view
        says "simulation".
      - Views: SVG single-line diagram (SPEC §2a) with live values; 3-phase panel (bars, imbalance,
        neutral current, phasors, primary vs secondary currents); rack elevation; inlet temperature
        against the ASHRAE bands; source on hover generated from `config.py`; energy and simulated
        PUE.
      - uPlot is vendored with its version, source URL and SHA-256 recorded.

- [x] **W2: Web page v2, live** (Claude; after W1 and M4)
      - The paced runner streams records to the browser over the standard-library `http.server`.
      - What-if controls (outage, setpoint, utilisation, force shed) are applied at tick boundaries
        and logged, so any run replays exactly.
      - A timing panel labelled "soft real-time, no deadline guarantee".

**Rule (Troy, 2026-11-10): major design updates and M10 wait until v1.0 is tagged.**

**Rule (Troy, 2026-11-29): v1.0 is tagged only after the web pages W1 and W2 are done.**

- [ ] **M10: AI cooling setpoint optimizer** (only after v1.0 is tagged; needs D14 and a
      dependency decision)
      - Trained only on simulation output.
      - Compared against the M7 baseline across several seeds, with raw output under `results/`.
      - Results are reported as measured, including if the optimizer does not help.

- [ ] **Canadian voltage variant** (after v1.0 is tagged; Troy, 2026-11-10)
      - A second scenario with Canadian distribution voltages taken from CSA C235 (accepted by
        Troy, 2026-11-10; store page:
        https://store.csastandards.org/store/product/2700053/?item=itemincluded).
      - Nothing enters `config.py` until the standard is read and cited (paid; not read yet).

## Log

- 2026-11-03: Architecture extract written. Findings in the lunar sim were reported, not fixed:
  - `RANDOM_SEED` is unused;
  - `main.py:148-149` leaves out the dt factor;
  - `run_hil.py` silently skips the `unserved_w` field;
  - `max_discharge_power_w` is undeclared;
  - the README and PROGRESS test counts disagree.
- 2026-11-04: PROGRESS.md created.
- 2026-11-04: Recorded D1–D5 as accepted, and opened D3a, D5a and D13–D16. The core-idea
  screenshot was read: one rack or server room; server load, UPS/PDU and an AI cooling
  setpoint optimizer.
- 2026-11-04: Accepted D3a, D5a, D13 and D15. D10 is superseded by D13. D16: Troy is
  searching for references.
- 2026-11-04: Troy shared the reference list, committed as `docs/REFERENCES.md`. Link check by
  Claude Code (curl and a browser-style fetch):
  - 39 of 47 links answer (33 with HTTP 200, 6 with 202), several after a redirect;
  - the Zenodo record (#25) loads on a second try;
  - the Dynamo PDF (#21) redirects to a hosted PDF, which was not opened;
  - 6 publisher pages refuse automated access and stay UNVERIFIED until Troy opens them in a
    browser: iso.org 22237-1 (#3) and 30173 (#43), the ISO 30134-2 mirror (#32), the ANSI C84.1
    store page (#6), the LBNL UPS page (#13) and the OAPEN record (#18).
  Effect on decisions: peak shaving (D2) has no standard, and the tier order (D3a) has no direct
  source, so both become labelled assumptions. Accepted D17 (US/Canada 60 Hz) and D18 (keep the
  name and add the disclaimer sentence).
- 2026-11-04: M0 merged to `main`. M1 drafted (`docs/SPEC.md`, `tests/INVARIANTS.md`), not yet
  approved. Accepted D19–D22, opened D23 (web page). Found that `~/Documents` is iCloud-synced:
  `.venv` and some `.git/objects` files are "dataless", and pytest hung on file reads. Work is
  paused on git and tests until Troy chooses a fix.
- 2026-11-04: M1 approved by Troy, with two additions: a single-line diagram (SPEC §2a, with
  device tags used in code and records) and hardware-level rack models (SPEC §4.2: server power
  curves from a published SPECpower result, 80 PLUS PSU split for reporting only, a ToR switch).
- 2026-11-04: M2 started (`feat/config`, `docs/M2_CONFIG_WORKSHEET.md`). Troy chose: ASHRAE class
  A1 limits; the Dell PowerEdge R6715 (SPECpower 20250729-01531) as the server type; racks
  line-to-line at 208 V (D19 amended). Troy will open the unchecked sources and look for sizing
  sources.
- 2026-11-04: Troy accepted the sizing approach (derive from the chosen hardware, with six declared
  free choices). Draft in `docs/SIZING.md`; values stay SUGGESTION until sources arrive. Found a
  gap: at idle the UPS runs at about 12.6 % load, below R#13's lowest efficiency point (25 %).
  Troy decides how to handle it. The README will include the sizing procedure (M9).
- 2026-11-04: Troy supplied `docs/SOURCE_VERIFICATION_HANDOFF.md` and `docs/REFERENCES_SIZING.md`.
  Claude Code re-checked the sources that feed constants (worksheet §6). It found 5 discrepancies,
  including that the handoff's 80 PLUS Titanium PF wording is the Platinum line. Troy accepted
  M2-a/b/c/e/f/g. M2-d (battery chemistry) is open. `docs/LIMITATIONS.md` started.
- 2026-11-04: M2-d: battery chemistry is Li-ion. D8 changed to in scope: EKF from the lunar design.
  Finding: the lunar OCV polynomial (`config.py` OCV_POLY_NMC) has no cited source, so it cannot be
  copied as a sourced constant. The lunar notes also say an LFP polynomial fit folds back
  (non-monotonic OCV).
- 2026-11-04: Troy supplied `docs/REFERENCES_BATTERY_EKF_V2.md`. Claude Code re-extracted the
  Fernando et al. (2023, CC BY 4.0) MJ1 data, and every value matches. It also found NMC hysteresis
  of up to 62 mV. B-1, B-2 and B-4 are approved; B-3 and B-5 are open. Repo health after "Keep
  Downloaded": `git fsck --full` clean; ruff, mypy and pytest pass (5 passed). Markdown excluded from
  ruff.
- 2026-11-04: B-3: the extraction script is in the repo, with SciPy as a tools-only dependency
  (ADR 0003). B-5: the battery follows both OCV branches (SPEC §4.4 amended). Derived table at
  `data/ocv/nmc_mj1_c25_rest_25c.csv` (20 rows, CC BY 4.0 attribution); it matches the earlier
  verification.
- 2026-11-04: Project moved to `~/Developer/datacenter-digital-twin-simulator` (iCloud eviction).
  First `config.py` written on `feat/config-py`: only decided values with checked sources, each
  tagged SOURCE / ASSUMPTION / DERIVED, enforced by `tests/test_config_provenance.py`. README
  assumption list started. Checked today: MJ1 datasheet, APC FAQ, Tech Briefs. The Eaton 93PS PDF
  still times out, so the UPS curves wait (C-1, C-2). Finding: PSU idle load is 4.6 % of rating,
  below the 10 % 80 PLUS point (worksheet §10.3).
- 2026-11-04: Eaton 93PS PDF read (Troy downloaded it): 30 kW efficiency and PF in `config.py`,
  checked against the datasheet heat-loss row. Troy chose C-5 (a), 128S checked against the Galaxy
  VS range, and approved C-7 (coulombic efficiencies). SPEC §4.4 amended.
- 2026-11-04: Troy approved all worksheet §11 values: Trane TR-COS-060-CW CRAH, coast-down τ = 10 s
  (Erden 2013 read; no direct source), shed thresholds, utilisation curve, R0, charge rule. `config.py`
  is complete for M2; 42 tests pass.
- 2026-11-05: Troy accepted D6 (never skip a tick, report lag), D7 (stdout summary plus JSONL)
  and D9 (re-derive lunar code, no copying). Merged branch `feat/config-py` deleted. M3 starts.
- 2026-11-05: M3 started on `feat/core-skeleton`. Troy accepted the six M3 recommendations (no UPS
  in the skeleton, staged schema, SPEC file names, D3 amended for rack PDU loss, transformer
  Σ I² load loss, imbalance definition). SPEC §4.1, §4.3, §7 and INVARIANTS D3, G4 amended.
- 2026-11-05: M3 done. One simulated day at 1 s (86 400 ticks) runs in about 14 s. IT demand is
  8128-13 796 W, which matches hand arithmetic from config.py. Findings for later milestones:
  - a 1 s day of JSONL is 218 MB, too large to commit; M4/W1 need decimated or summary output;
  - mypy already fails on `tools/extract_ocv_fernando.py` on `main` (not in CI's paths);
  - coverage now includes the root modules (Troy approved): 93 % total; `scenarios.main()` (the
    command line) has no test yet.
- 2026-11-05: M4 done. Measured on this Mac (macOS, Python 3.14.3), 600 ticks of 0.1 s:
  - physics stream identical in all 9 runs (SHA-256), so H1 holds on a real clock;
  - every paced tick starts late: p50 3.4-4.9 ms at 1x, 1.9 ms at 10x; one overrun in 3 runs at
    10x (18.7 ms late), caught up with no tick skipped (D6);
  - surprises, reported and not "fixed": lateness is larger at 1x than at 10x, and compute per tick
    is 6-9x longer when paced. Causes UNVERIFIED. Troy may want a follow-up experiment.
  - matplotlib for result figures waits until M8 (Troy).
- 2026-11-05: M5 started on `feat/ups`. Troy accepted D24–D30 (all recommended). SPEC §4.4, §4.5,
  §5 and §7 and INVARIANTS C1, C2, D5, E1 amended. `BATT_INITIAL_SOC_FRAC` added to config.
  Stated, not fixed: the rectifier is unlimited in v1 (ASSUMPTION); at peak load, load plus
  recharge may exceed the 30 kW UPS rating; the M5 run will measure and report it.
- 2026-11-09: M5 `dispatch()` implemented by Troy; 585 tests pass. Bus floor test relaxed to "within
  one tick of the smallest rack" (whole-rack drops leave the battery just above 15 %, measured).
  M5 outage run in `results/m5_outage/`: about 58 min at full load, then all racks drop within one
  tick, so tier order buys about 1 s (M5c's job). M5b started on `feat/ekf`: `estimation/ekf.py`
  spec header and stub, `tests/test_ekf.py` (66 SKIP until Troy implements it),
  `OcvTable.points()` added. Constants for the filter wait for Troy's D8d sources.
- 2026-11-09 (later): M5 closed. Troy capped grid-up charging at `UPS_DC_LIMIT_W` (DERIVED,
  30.65 kW). Recharge run at peak load (`results/m5_recharge/`): rectifier peaks at 25.5 kW, under
  the 30 kW rating; the cap never binds; full again after about 52 min. README M5 section added.
  `feat/ups` merged to `main` and pushed by Claude with Troy's permission (CLAUDE.md amended);
  CI passed on Python 3.12 and 3.14.
- 2026-11-09 (later): M5b on `feat/ekf`. Troy implemented `estimation/ekf.py` (67 spec tests
  pass). Claude added `assets/battery_instrument.py` (signed current with bias and noise, voltage
  noise, seeded RNG; 12 tests), not yet wired into the engine. Noise and tuning values wait for
  Troy's D8d sources. 664 tests pass.
- 2026-11-29: M5b, M5c, M6 and M7 done (Troy wrote `ekf.py`, the two-node `thermal.py` and
  `control/cooling.py`; Claude wrote the cooling unit, wiring, shedding and the measurements).
  - Sourced values added: room size (APC WP-144, TIA-942), server mass (Erden 2013), monitor
    accuracy (Eaton BHMS), controller target (DOE/NREL 2024), EKF tuning derived by the cited
    method (Rzepka 2021).
  - M5b: the estimate is within 0.3 pp with the nominal battery, about 14 pp low with R0 x2,
    and overconfident.
  - M6: with server mass the inlet passes 32 C about 44 min after cooling fails (85 s air only).
  - M7: the controller holds the inlet at 25 C, but the room then passes 32 C after 18 min in an
    outage instead of 44: a trade-off, reported.
  - M5c: shedding keeps the critical racks powered about 10 min longer (58 -> 68 min).
  - 841 tests pass. Next: M8 metrics (matplotlib needs Troy's OK), M9, W1, W2.
- 2026-11-29: M8 done. `output/metrics.py` (energy totals, inlet excursions, simulated PUE over
  grid-up ticks). matplotlib approved by Troy for figures only (ADR 0004, requirements-tools.txt).
  Six README figures from the committed raw results (`results/figures/make_figures.py`). Day-2
  simulated PUE 1.31 for both the fixed setpoint and Troy's controller: the fan runs at constant
  power and the chiller is not modelled, so no energy comparison is possible. 846 tests pass.
- 2026-11-29: M9 prep. Reran every measurement script (M5 outage and recharge, M5b, M5c, M6, M7,
  M8) and the figure script over the committed results: all raw files, summaries, stdout and PNGs
  came out byte-identical, after one fix (p_shed_w was written as "0" instead of "0.0" since M5c;
  equal values, different bytes). M4 not rerun: it measures this machine's wall-clock timing.
  LIMITATIONS brought up to date. v1.0 waits for W1 and W2 (Troy).
- 2026-11-29: W1 done. `web/` replay page (SLD, status, racks, phase currents, energy and
  simulated PUE, three uPlot charts) playing back a showcase run exported by
  `tools/export_replay.py`; lunar theme with dark mode (Troy's request); uPlot 1.6.32 vendored;
  JS helpers tested with `node --test web/` (now in CI). MIT licence added (Troy). Finding from
  the showcase: capping saves nothing at night (utilisation below the 50 % cap); reported, not
  changed. Phasor diagram not built (moved out of W1).
- 2026-11-30: W2 done. `runtime/live.py` (what-if inputs, command checks, log, exact replay) and
  `runtime/live_server.py` (stdlib http.server on 127.0.0.1, Server-Sent Events, POST /control);
  the web page gains a live mode with what-if controls and a timing panel. All four controls
  (Troy's choice), load range 50-150 % (ASSUMPTION), speeds 1/10/60/300x.
  - Found and fixed: the command log was buffered and lost when the server was stopped mid-run;
    logs now flush per line. A real session (6 commands, stopped abruptly) rebuilds with all
    444 ticks identical (`python -m runtime.live <folder>`).
  - Measured on this Mac, one run each: 17 of 419 ticks overran at 60x, 105 of 395 at 300x.
  - One transient connection reset loading app.js was seen once and not reproduced; cause
    UNVERIFIED.
  - 876 Python tests and 5 JS tests pass. Next: M9 final check, then v1.0 (Troy's OK).
- 2026-11-30: M9 done, v1.0. Reran every measurement script, the figures and the replay export:
  all output byte-identical except the M5c raw files, which predated the p_shed_w float fix
  (values identical; regenerated). D12 recorded as decided, D14 deferred to M10. CHANGELOG v1.0.0.
  After v1.0 (Troy's rules): M10, the CSA C235 variant, further design changes.

