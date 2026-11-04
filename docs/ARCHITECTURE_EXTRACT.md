# Architecture extract: lunar microgrid simulation → data center twin

This document describes how a **software simulation** (the lunar microgrid sim) is built, so that a
second **software simulation** (the data center power/thermal twin) can reuse its architecture.
Nothing here describes real hardware, real telemetry or measured data center behaviour.

**Conventions**

- All `file:line` references are relative to `Jarvis/lunar_microgrid_sim/` unless they start with
  `CLAUDE.md` (this project's root).
- **UNVERIFIED** marks anything I read about but did not run or could not confirm from source.
- I did **not** run the lunar test suite. Running pytest would write `__pycache__` / `.pytest_cache`
  into the read-only Jarvis folder. Every pass/fail count quoted below comes from that project's own
  docs and is UNVERIFIED.
- No numeric constants are proposed for the data center. Troy decides those, with sources.

---

## 1. Module map

"Imports" lists only in-project imports. "Duck-typed" means the module uses an object without
importing its class.

| Module | Job (one sentence) | In-project imports |
|---|---|---|
| `config.py` | Single source of truth for every scenario constant and the `LoadPriority` enum (`config.py:1-7`, `config.py:165-170`). | none (stdlib `enum` only, `config.py:9`) |
| `environment.py` | Pure model of the lunar day/night cycle and solar elevation as a function of `t_hours` (`environment.py:178-202`). | `config` (`environment.py:174-175`) |
| `assets/base_asset.py` | Abstract contracts `PowerSource`, `PowerStorage`, `Load`; the bus depends only on these (`assets/base_asset.py:9-13`). | `config.LoadPriority` (`assets/base_asset.py:193`) |
| `assets/generation.py` | Concrete sources `PVArray`, `FissionSurfacePower` (`assets/generation.py:293`, `:324`). | `assets.base_asset`, `config` (`assets/generation.py:281-291`) |
| `assets/storage.py` | Concrete storage `BatteryBank` (including OCV/terminal/instrument model) and `RegenerativeFuelCell` (`assets/storage.py:539`, `:652`). | `assets.base_asset`, `config` (`assets/storage.py:512-536`) |
| `assets/loads.py` | Concrete loads `ECLSS`, `ThermalControl`, `CommsArray`, `SciencePayload` (`assets/loads.py:168-252`). | `assets.base_asset`, `config` (`assets/loads.py:153-165`) |
| `power_bus.py` | One tick of energy balance: measure, decide, re-measure, dispatch, observe, record (`power_bus.py:26-34`, `:437-576`). | `config.TIME_STEP_HOURS`, `topology.cable_temperature_k` (`power_bus.py:258-259`). Duck-typed: sources, storage, loads, controller, environment, buses, converters, estimator (`power_bus.py:265-288`). |
| `controller.py` | `ControlStrategy` ABC and `AutonomousController`: priority shed/restore with hysteresis and dwell (`controller.py:288-368`). | `config` (`controller.py:282-285`) |
| `simulation_engine.py` | Fixed-step loop calling `bus.step(i*dt, dt)`, plus CSV/JSON export and a summary (`simulation_engine.py:138-199`). | `config` (`simulation_engine.py:135`). Duck-typed: bus. |
| `metrics.py` | Post-run KPIs computed from the history list alone (energy totals, LOLP/LOLE, shed episodes, failure modes, dawn reserves) (`metrics.py:172-322`). | `config.SOC_SHED_THRESHOLD` (`metrics.py:169`) |
| `topology.py` | DC feeders and buses: resistance vs temperature, I²R loss, conductor sizing, and the outpost's physical layout (`topology.py:249-442`). | `config` (`topology.py:240-246`) |
| `converters.py` | Fixed-efficiency power-electronics stage per asset (`converters.py:100-145`). | `config.CONVERTER_EFFICIENCY` (`converters.py:97`) |
| `soc_estimator.py` | ctypes binding to the C++ EKF and `FleetEstimator`, which feeds the controller an inferred SoC (`soc_estimator.py:57-227`). | none in Python; loads `estimator/build/libekf_c.*` (`soc_estimator.py:62-83`). Duck-typed: `BatteryBank`. |
| `protection.py` | Offline SSPC fault/coordination analysis (I²t trip curves, prospective fault current). Not in the tick loop. | `config` (`protection.py:273-279`) |
| `visualization.py` | matplotlib figures from a history, with light/dark themes (`visualization.py:160-501`). | `config`, `metrics` (`visualization.py:167-168`) |
| `main.py` | The only place concrete classes are named: `build_outpost()` wires the bus, and `run_scenario()` runs and reports (`main.py:9-15`, `:82-175`). | `config`, `controller`, `environment`, `power_bus`, `simulation_engine`, `topology`, `converters`, `assets.*` (`main.py:70-79`); lazily `soc_estimator`, `metrics`, `visualization` (`main.py:118`, `:166`, `:171`). |
| `hil_controller.py` | `HardwareController(ControlStrategy)`, which sends each tick's controller decision to an ESP32 over serial (`hil_controller.py:64-204`). | `controller.ControlStrategy` (`hil_controller.py:53`); `pyserial` |
| web port (`web/src/*.js`) | JavaScript port of the core for the browser single-line diagram; `config.js` is generated from `config.py` (`web/tools/export_config.py:36`). | mirrors the Python graph (e.g. `web/src/outpost.js:6-13`, `web/src/powerBus.js:6-7`) |
| web tools | `export_golden.py` writes Python runs to `web/golden/*.json`; `run_conformance.py` replays them through the JS under JavaScriptCore (`web/tools/run_conformance.py:1-30`). | `main`, `environment`, `simulation_engine` (`web/tools/export_golden.py:45-47`) |
| `firmware/` | C++ port of `AutonomousController` (`firmware/src/controller.cpp`) plus an Arduino serial wrapper (`firmware/src/main.cpp:1-27`). | golden from `firmware/tools/export_controller_golden.py`; host side `firmware/tools/run_hil.py:34-37` |
| `estimator/` (C++) | EKF library; `battery_params.hpp` is generated from `config.py` (`estimator/tools/export_params.py:1-25`). | consumed by `soc_estimator.py` via ctypes |
| `tests/` | pytest suite organised by invariant class (`tests/INVARIANTS.md`), plus `mutation_check.py` and `palette_check.py`. | `conftest.py` imports `controller`, `environment`, `main`, `simulation_engine`, `assets.*` (`tests/conftest.py:29-34`) |

Dependency direction: `config` ← everything; `assets/*` ← `base_asset`; `power_bus` knows only
interfaces; `main` is the composition root. Nothing in the core imports `metrics`, `visualization`
or `main`.

---

## 2. One tick

Entry: `SimulationEngine.run()` (`simulation_engine.py:154-159`) loops
`for i in range(self.n_steps): self.history.append(self.bus.step(i * self.dt_hours, self.dt_hours))`.
Time is `i * dt` and is never accumulated (`simulation_engine.py:25-29`).

Inside `PowerBus.step(t_hours, dt_hours)` (`power_bus.py:437-576`):

| # | Phase | What happens | State read | State written |
|---|---|---|---|---|
| 0 | Context | `environment.is_daylight(t)` → `cable_temperature_k(...)` (`power_bus.py:439-440`) | environment (pure) | — |
| 1 | **Estimation (read)** | `soc` = `estimator.aggregate_soc(storage)` if an estimator is attached, otherwise true `aggregate_soc` (`power_bus.py:446-447`, `:337-356`). The estimate was updated at the end of the *previous* tick. | storage energy, EKF state | — |
| 1 | Measure | `ceiling_w = Σ device.available_discharge_power_w(dt)` (`power_bus.py:448`, `assets/base_asset.py:240-245`); `gen_by_source = {s.available_power(t, env)}` (`power_bus.py:450-453`); losses to bus via converter then feeder (`power_bus.py:455-459`, `:290-306`); demand at bus (`power_bus.py:461-472`); `headroom_w = gen_bus + ceiling − demand_bus` (`power_bus.py:473`) | sources (pure), storage, `load.shed` | — |
| 2 | **Control** | `action = controller.update(t, soc, loads, headroom_w)` (`power_bus.py:476`). May flip **one** `load.shed` (`controller.py:322-368`). | `_last_change_h` dwell memory | `load.shed`, `controller._last_change_h` |
| 3 | Re-measure | demand recomputed post-shed; `net_w = generation_bus − demand_bus` (`power_bus.py:481-483`) | `load.shed` | — |
| 4 | **Dispatch** | `net > 0` → `_dispatch_surplus` charges storage in list (merit) order, remainder is `curtailed_w` (`power_bus.py:491-494`, `:370-407`). `net < 0` → `_dispatch_deficit` discharges in merit order, remainder is `shortfall_w` (`power_bus.py:495-498`, `:409-435`). At most one `charge`/`discharge` call per device per tick (`power_bus.py:179-180`). | storage | `BatteryBank.energy_wh`, `RegenerativeFuelCell.h2_mass_kg` |
| 4b | **Estimation (update)** | `estimator.observe(energy_before, energy_after, dt)` (`power_bus.py:513-516`) → derives current, calls `battery.measure(current, rng)` (noise + bias), then `filter.update(..., dt_hours*3600)` (`soc_estimator.py:192-209`). | battery energy | EKF state, estimator RNG, `estimator.history` |
| 5 | **Recording** | Builds one flat dict: totals, losses, then `gen:`, `floss:`, `soc:`, `flow:`, `load:`, `shed:` and optional `est:` columns (`power_bus.py:525-575`; schema `power_bus.py:203-255`). Returned to the engine, which appends it to `history`. | everything | `engine.history` (in the engine, not the bus) |

The bus keeps no state between ticks (`power_bus.py:118-120`). All mutable state lives in storage
devices, `load.shed`, the controller's dwell dict and the optional estimator. The controller acts
on start-of-tick measurements before dispatch (`power_bus.py:36-40`).

---

## 3. Interfaces

### Abstract base classes

**`PowerSource`** (`assets/base_asset.py:196-204`)
- `name: str`
- `available_power(self, t_hours: float, environment) -> float` [abstract]. Must be **pure**: "never
  cache on self" (`assets/base_asset.py:52-54`).

**`PowerStorage`** (`assets/base_asset.py:207-245`)
- `name: str`
- `state_of_charge -> float` [abstract **@property**] (`:212-216`)
- `charge(self, power_w, dt_hours) -> float` [abstract]: returns power *actually* absorbed (`:218-221`)
- `discharge(self, power_w, dt_hours) -> float` [abstract]: returns power *actually* delivered (`:223-226`)
- `deliverable_energy_wh -> float` [abstract @property, bus-side] (`:228-232`)
- `deliverable_capacity_wh -> float` [abstract @property, constant] (`:234-238`)
- `available_discharge_power_w(self, dt_hours) -> float` [concrete, must not be overridden] (`:240-245`)
- **Hidden requirement:** the concrete method reads `self.max_discharge_power_w`
  (`assets/base_asset.py:244`), but the ABC never declares it. A subclass without that attribute
  fails only at runtime, on the first ceiling query.

**`Load`** (`assets/base_asset.py:248-262`)
- `name: str`, `priority: LoadPriority`, `shed: bool = False`
- `demand(self, t_hours) -> float` [abstract]
- `effective_demand(self, t_hours) -> float` [concrete: 0 if shed]

**`ControlStrategy`** (`controller.py:288-297`)
- `name: str`
- `update(self, t_hours, aggregate_soc, loads, headroom_w) -> Load | None` [abstract]
- Contract: "A strategy may mutate `load.shed` and NOTHING else" (`controller.py:40-43`).
  `headroom_w` deliberately has no default (`controller.py:94-97`).

### Implicit (duck-typed) interfaces the bus also relies on

- **Environment:** `is_daylight(t)` (`power_bus.py:439`); sources call `solar_*_fraction(t)` (`assets/generation.py:310-321`).
- **Estimator:** `aggregate_soc(storage)`, `observe(before_wh, after_wh, dt_hours)`, `.battery.energy_wh`,
  `.soc`, `.counted`, `.filter.gain`, `.filter.variance` (`power_bus.py:486-487`, `:513-516`, `:557-564`).
  This couples the bus to exactly one battery.
- **Converter:** `delivered_w`, `drawn_w`, `efficiency` (`power_bus.py:300-323`, `:390-391`).
- **Feeder:** `name`, `nominal_voltage_v`, `loss_w(power, voltage, temperature_k)` (`power_bus.py:286`, `:325-335`).
- **Name binding:** feeders and converters attach to assets **by string name**. A mismatch fails
  silently with 0 W loss (defect D-03, `power_bus.py:103-110`, `topology.py:365-368`).

### What a new asset would have to implement

| New asset | Closest base | Must implement | Where the lunar interface does not fit |
|---|---|---|---|
| Server rack (IT load) | `Load` | `name`, `priority`, `demand(t)` | `demand(t)` receives only time. A rack whose power depends on utilisation traces or inlet temperature needs that state injected at construction, as `ThermalControl` gets `environment` (`assets/loads.py:184-202`). Whether IT load is ever "shed" is a policy question (§10). |
| UPS / battery | `PowerStorage` | the five abstract members, plus a `max_discharge_power_w` attribute | The bus treats storage as **parallel** devices in merit order with surplus and curtailment (`power_bus.py:50-63`). An online UPS sits **in series** on the critical path, with conversion loss even when the grid is healthy. Per CLAUDE.md the dispatch policy belongs in `assets/ups_dispatch.py`, which Troy writes. |
| CRAH / cooling unit | `Load` (for its electrical draw) | `demand(t)` | Cooling power depends on thermal state and a setpoint, not on `t` alone. `ControlStrategy` may only flip `load.shed`, so a setpoint controller (`control/cooling.py`, Troy's file) needs a **new** controller interface. |
| Utility grid | `PowerSource` | `available_power(t, env)` | Fits; a scripted outage can follow the FSP pattern (`assets/generation.py:339-345`). |
| Generator / ATS (if modelled) | `PowerSource` | `available_power` | Start delay or transfer time is state, which breaks the "pure source" rule (`assets/base_asset.py:52-54`). Needs a stateful-source variant. |
| PDU | `Converter`-like | `delivered_w` / `drawn_w` | Fits as a loss stage. A per-circuit current limit with tripping would be new, and is closer to `protection.py`. |

---

## 4. Lunar-specific vs generic

### Modules

| Module | Verdict | Reason |
|---|---|---|
| `simulation_engine.py` | **Generic** (rename units) | Knows nothing about watts (`simulation_engine.py:37-38`). Only `dt_hours` naming and the in-memory history are lunar-sized assumptions (§5). |
| `assets/base_asset.py` | **Needs generalizing** | Pattern is reusable. Units are hours; `max_discharge_power_w` is undeclared; `available_power` takes a lunar environment. |
| `power_bus.py` | **Needs generalizing** | Measure→decide→dispatch→observe→record ordering and the conservation identity are generic. It hardwires lunar cable temperature (`power_bus.py:259`, `:440`), `is_daylight` in the record (`:527`), a single-battery estimator (`:486`, `:557-564`), parallel merit-order storage, and has no thermal state. |
| `controller.py` | **Needs generalizing** | The Strategy ABC and the hysteresis/dwell idea are reusable. The policy is SoC-driven load shedding over lunar priority tiers, with dwell in hours. |
| `converters.py` | **Generic** | Fixed-efficiency stage built from the bus's own asset list (`converters.py:130-145`). |
| `metrics.py` | **Mostly generic** | `timestep_hours`, `_integrate`, `_episodes`, `reliability`, `energy_totals` are generic (`metrics.py:172-237`). `reactant_margin` is lunar-dawn specific (`metrics.py:306-319`). |
| `topology.py` | **Needs generalizing** | `Feeder`/`DCBus` I²R physics is generic DC. Layout, cable temperatures and ISPSIS span limits are lunar (`topology.py:249-251`, `:373-442`). A data center is largely AC; whether that matters is open (§10). |
| `protection.py` | **Lunar-only for now** | DC SSPC fault analysis, offline. The I²t idea could inform PDU breakers later. |
| `soc_estimator.py` + `estimator/` | **Lunar-only / defer** | Depends on a compiled C++ library (`soc_estimator.py:74-83`). Not required for a first data center model. |
| `visualization.py` | **Needs generalizing** | The theme and palette machinery is generic. Night shading and the x-label "hours since lunar dawn" are lunar (`visualization.py:254`, `:270-281`). Needs matplotlib, a dependency to ask about. |
| `main.py` | **Pattern generic, contents lunar** | The composition-root pattern (only file naming concrete classes) is worth copying. The parts list is lunar. |
| `environment.py` | **Lunar-only (drop)** | Synodic-cycle day/night. A data center needs an outdoor-conditions model or none. |
| `assets/generation.py`, `assets/loads.py`, `RegenerativeFuelCell` | **Lunar-only (drop)** | PV, fission reactor, ECLSS, comms, science and RFC. Only the outage-window pattern carries over. |
| `BatteryBank` mechanics (`assets/storage.py:539-631`) | **Needs generalizing** | Energy bookkeeping with floor/ceiling clamps and efficiency in the right direction is generic. Its constants are lunar, and the OCV/instrument part is estimator-only. |
| `hil_controller.py`, `firmware/` | **Drop** | CLAUDE.md rule 4: nothing in this project runs on a board. |
| `web/` port and conformance | **Drop for now** | The pattern (golden + tick-for-tick conformance) is valuable if a second implementation is ever added. |
| `tests/` patterns | **Generic** | See §7. |

### Constants (`config.py`)

| Lines | Group | Verdict | Reason |
|---|---|---|---|
| `:13` | `TIME_STEP_HOURS` | **Generalize** | Becomes a seconds-based step (CLAUDE.md "Time step is a config value in seconds"). |
| `:21-31` | Lunar synodic period, sim duration, `N_STEPS` | **Drop / redefine** | Lunar cycle; duration must come from the new scenario. |
| `:33` | `RANDOM_SEED` | **Generalize** | The concept is required by CLAUDE.md, but this constant is declared and never used (§6). |
| `:40-67` | PV, solar, FSP | **Drop** | Lunar generation. |
| `:72-101` | Battery capacity, power, SoC band, efficiencies, coulombic efficiency | **Concept generic, values drop** | UPS battery needs its own sourced values. |
| `:105-113` | SoC shed/restore thresholds, dwell | **Concept generic, values drop** | The hysteresis-plus-dwell pattern carries over; numbers do not. |
| `:118-135` | H₂ / RFC | **Drop** | Lunar storage. |
| `:142-160` | ECLSS, thermal, comms, science loads | **Drop** | Lunar loads. |
| `:165-170` | `LoadPriority` | **Generalize** | Tier mechanism is generic; tier names are lunar. |
| `:184-246` | ISPSIS bus voltages, FSP separation, rad-hard limits, aluminium conductor, lunar cable temperatures, loss budgets, converter efficiency | **Mostly drop** | Lunar/space electrical constraints. The loss-budget and converter-efficiency concepts are generic. |
| `:259-314` | SSPC protection, fault-current multiples | **Drop** | DC space switchgear. |
| `:353-410` | OCV polynomial, cell count, internal R, sensor noise/bias | **Drop (estimator)** | Only needed if SoC estimation is modelled. |

---

## 5. Time

**Where the step is defined:** `config.py:13` (`TIME_STEP_HOURS: float = 1.0`). Engine default
(`simulation_engine.py:141-142`); bus default (`power_bus.py:437`). Every `charge`/`discharge`
converts W→Wh with `dt_hours` (e.g. `assets/storage.py:586`, `:603`, `:694`, `:712`).

**Where wall-clock time is read:**

| Location | Read | In the physics path? |
|---|---|---|
| `hil_controller.py:92`, `:122` | `time.sleep(...)` | **Yes, when HIL is used**: it sits inside a `ControlStrategy`, so it runs inside `bus.step`. Not used in default runs. |
| `firmware/tools/run_hil.py:48`, `:51` | `time.time()` for elapsed seconds | No (harness) |
| `results/measure_ekf_vs_counting.py:81`, `:90` | `datetime.now` for output filenames | No (harness) |
| `web/sld.template.html:1189-1198` (also `web/sld.html:2605-2610`) | `requestAnimationFrame` timestamp, one tick per >40 ms | No. It **replays a precomputed history**; it does not pace physics. |

No wall-clock reads exist in `config`, `environment`, `assets/*`, `power_bus`, `controller`,
`simulation_engine` or `metrics` (grep for `time.time|monotonic|perf_counter|sleep|datetime`).

**What assumes 1 hour, or hours as the unit:**

1. Units are hours throughout the API (`t_hours`, `dt_hours`, `*_HOURS`). Energy is Wh. The EKF is
   the only consumer of seconds (`soc_estimator.py:204`, `dt_hours * 3600.0`).
2. `main.py:148-149` sums `feeder_loss_w` and `converter_loss_w` and divides by 1000 **without
   multiplying by dt**. The printed "kWh" is correct only at dt = 1 h.
3. `MIN_ACTION_DWELL_HOURS` must exceed the step (`config.py:108-113`, enforced by
   `tests/test_controller.py:35-42`). That test passes at any smaller step, so it is not a
   1-hour assumption, but the constant's rationale is hour-based.
4. The controller takes **one action per tick** (`controller.py:36-38`). The power branch bypasses
   dwell (`controller.py:325-336`). At a 1-s step the shed staircase compresses from hours into
   seconds, so behaviour depends on dt.
5. `FleetEstimator(q_proc=1e-9)` is "process variance **per step**" (`soc_estimator.py:164`, `:169-170`).
   Its meaning changes with dt.
6. Hardcoded run length in the UI: `web/sld.template.html:1174` labels the axis `"1440 h"`.
7. Test fixtures assume a 1440-tick run (`tests/conftest.py:77-88`). Scenario pins are absolute
   numbers from the 1-h run (`tests/test_scenarios.py:34-39`).

**What would break or degrade at a 1-second step:**

- **Memory and export size.** `history` is a list of ~46+-key dicts held in memory
  (`simulation_engine.py:147`, `:158`). At 1 s, one simulated day is 86,400 records. The 60-day
  scenario would be ~5.2 million records, and `to_json` writes them in one `json.dump`
  (`simulation_engine.py:176-182`). The engine docstring sizes the 1440-row JSON at 611 KB
  (`simulation_engine.py:109-113`). Linear extrapolation is **UNVERIFIED** but implies
  gigabytes. Records need to stream to a sink.
- **Float time at fractional-hour steps.** `t = i * dt_hours` with `dt_hours = 1/3600` is not exact.
  Boundary tests such as `t % period < window` (`assets/loads.py:222-227`) can land one tick off.
  The no-drift test compares `i * TIME_STEP_HOURS` against itself (`tests/test_engine.py:48-52`), so
  it would not catch this. Fix: integer tick index plus `dt_s`, with time in seconds.
- **Controller semantics** (point 4 above) and **estimator tuning** (point 5).
- **Energy-limited ceiling.** `deliverable_energy_wh / dt_hours` (`assets/base_asset.py:244-245`) grows
  very large as dt shrinks, so the ceiling becomes purely rating-limited. That is physically
  right, but it changes which failure mode metrics report.
- **Physics is otherwise dt-correct.** The conservation identity is tested at dt = 0.25 h
  (`tests/test_engine.py:70-76`, fixture `tests/conftest.py:91-96`). Whether it holds at 1 s is
  UNVERIFIED.

---

## 6. Determinism

- **Declared seed:** `RANDOM_SEED = 42` (`config.py:33`), exported to JS (`web/src/config.js:37`).
  **It is never used.** The only reference outside its definition is a comment (`config.py:401`).
- **Actual RNG:** one `random.Random(seed)` instance per `FleetEstimator`, default `seed=12345`
  (`soc_estimator.py:166`, `:185`). It is consumed only by `BatteryBank.measure` via `rng.gauss`
  (`assets/storage.py:646-650`). The sensor bias is a fixed constant, not a draw (`config.py:395-404`).
  There is no global `random.seed`, no numpy RNG and no `Math.random` in the web port.
- **Default runs use no randomness.** Without `--estimated`, nothing draws a random number. Runs
  are a deterministic function of config.
- **Exact reproduction holds for:** repeated Python runs on the same machine with a fresh bus. Dict
  insertion order and `sum` order are fixed. The results script sweeps explicit seeds
  (`results/measure_ekf_vs_counting.py:102-105`).
- **Reproduction may break for:**
  1. Reusing an engine: `run()` continues from the previous end state (`simulation_engine.py:79-83`,
     `tests/test_engine.py:79-90`).
  2. Cross-language runs: the JS port agrees to about 5e-10 relative, limited by the golden file's
     10 significant digits, not bit-exactly (`web/README.md`, "How closely they actually agree";
     conformance tolerance `web/src/conformance.js:39`).
  3. The C++ EKF across compilers or flags (e.g. FMA contraction). UNVERIFIED; not tested in the
     repo as far as I found.
  4. HIL: floats are sent as text at fixed precision (`hil_controller.py:175-179`), so decisions near
     a threshold could differ.
  5. `run_hil.py` compares a field `"unserved_w"` that no record contains (`firmware/tools/run_hil.py:39-40`).
     The loop silently skips missing keys (`:61-62`), so `shortfall_w` is never compared. This
     silent-skip pattern is worth avoiding in the new project.

---

## 7. Tests

**Organisation:** one file per module, mapped to lettered invariant classes in
`tests/INVARIANTS.md` (layout at `tests/INVARIANTS.md:150-168`). The classes are:
- A, structural
- B, behaviour varies with input
- C, assert the gate, not the clamp
- D, conservation
- E, boundary operators
- F, control policy
- G, engine and export
- H, scenario regressions

Shared full runs are session-scoped and read-only; mutating tests use fresh fixtures
(`tests/conftest.py:17-24`, `:37-96`). Asset names are read from the classes, never retyped
(`tests/names.py:1-24`).

| Kind | Where |
|---|---|
| **Invariant** | Conservation every tick (`tests/test_power_bus.py:31-37`), flows and loads sum (`:40-58`), never charge and discharge at once (`:60-65`), ECLSS never shed (`:90`), bus stateless (`:99`), step not idempotent (`:150`). Properties are real `@property` (`tests/test_storage.py:35-42`); ceiling not overridden (`:44-49`). Clock no-drift and truncation (`tests/test_engine.py:48-67`). Purity (`tests/test_environment.py:150`, `tests/test_generation.py:163`). Policy rules including the D-01 regression (`tests/test_controller.py:58-186`). |
| **Golden-trace / regression** | Python pins: `tests/test_scenarios.py` (e.g. totals at `:34-39`, outage at `:92-125`). Cross-language goldens: `web/golden/{bare,topology,full,ekf}.json` from `web/tools/export_golden.py` / `export_ekf_golden.py`; `firmware/test/controller_golden.json` from `firmware/tools/export_controller_golden.py`, recorded by **wrapping** `controller.update`, not by reconstructing inputs (`firmware/tools/export_controller_golden.py:19-21`). |
| **Conformance** | JS vs Python tick-for-tick (`web/src/conformance.js`, `web/tools/run_conformance.py`); C++ controller vs Python decisions (`firmware/test/test_controller.cpp`); C++ EKF (`estimator/test/test_ekf.cpp`); software vs hardware (`firmware/tools/run_hil.py`). |
| **Test of the tests** | `tests/mutation_check.py` re-injects every shipped bug and requires the suite to go red. It mutates only below the module docstring (`tests/mutation_check.py:14-20`). |
| **Spec-first skips** | `needs(call)` turns `NotImplementedError` into `pytest.skip` (`tests/test_topology.py:39-50`, `tests/test_protection.py:42-47`). |

**Claimed counts (UNVERIFIED, not run):** `PROGRESS.md:9` says "312 passed"; `README.md:114` says
"300 tests". The two disagree.

**Patterns the new project should copy:**
1. The `needs()` skip helper. It is exactly CLAUDE.md's "missing implementations report SKIP, not
   FAIL" for Troy's three files.
2. An `INVARIANTS.md` written before the tests, with lettered classes.
3. Conservation asserted on every tick of a full run, at more than one dt.
4. "Varies with input" tests: a model that returns a constant passes value checks (`tests/INVARIANTS.md:8-14`).
5. Assert relationships, not values (`MIN_ACTION_DWELL > TIME_STEP`, `tests/test_controller.py:42`).
6. `names.py`: never retype names; never hardcode config values in tests (`tests/INVARIANTS.md:28-32`).
7. Session-scoped read-only runs plus fresh fixtures for mutation.
8. `mutation_check.py` once real bugs exist to re-inject.
9. New for this project: **physics output identical regardless of pacing speed**. The runner must
   not change the record stream (§8).

---

## 8. Real-time (soft, wall-clock paced) runner proposal

This makes **no hard real-time guarantee**. Python on a desktop OS has GC pauses, scheduler
latency and `time.sleep` granularity. The runner measures and reports lateness; it does not
prevent it.

### Split

```
physics (pure)     engine.step(dt_s) -> record          no clock, no sleep, no print
runner  (pacing)   Runner(engine, clock, speed, sink)   the ONLY module that reads a clock
output  (sinks)    sink.write(record) / sink.close()    CSV, JSONL, stdout, later a stream
```

### Minimal physics interface

- `Engine.step(dt_s) -> dict`: advances by one tick using an **integer** tick counter, with
  `t_s = tick * dt_s`. This keeps the lunar rule "computed, never accumulated"
  (`simulation_engine.py:25-29`) and avoids the fractional-hour float issue in §5.
- `Engine.tick -> int`, `Engine.t_s -> float` (read-only).
- Batch mode stays as a loop over `step` (today's `run()`), writing to a sink instead of an
  unbounded list.

### Clock abstraction (`runtime/clock.py`)

- `Clock` protocol: `now() -> float` (seconds) and `sleep_until(t: float) -> None`.
- `MonotonicClock`: `time.monotonic()` and `time.sleep(max(0, t - now()))`.
- `FakeClock`: `now()` returns a value the test advances; `sleep_until` jumps the time. This makes
  runner tests deterministic and lets overruns be injected.

### Pacing (`runtime/runner.py`)

- Speed factor `s` ∈ {1, 10, …, ∞}. At ∞ there is no sleep (as fast as possible).
- **Absolute deadlines:** `deadline_k = t0 + k * dt_s / s`, never `last + dt`. This is the same
  no-drift reasoning as the engine.
- Per tick: `sleep_until(deadline_k)` → `start = now()` → `engine.step(dt_s)` → `end = now()`.
  - lateness = `start − deadline_k`
  - compute = `end − start`
  - overrun when `end > deadline_{k+1}`
- **Overrun policy:** physics never skips a tick. Late ticks run back-to-back until the runner
  catches up, and the lag is reported. Whether to also offer "drop wall-clock slots and keep
  falling behind" is a decision for Troy (§10).
- Timing data goes to a **separate** timing sink, not into the physics record. The physics
  history is then byte-identical at 1×, 10× and ∞. That property is testable, and is the main
  test of the split.

### Jitter and overrun report

Report count of ticks, overrun count and fraction, lateness p50/p95/p99/max, compute-time
p50/p95/max, and the achieved speed factor (sim seconds ÷ wall seconds). Print it as measured.
Label it "soft real-time pacing on <OS/Python version>; no deadline guarantee."

### Existing code that can be called unchanged (structurally)

- `PowerBus.step(t, dt)` ordering (`power_bus.py:437-576`). The runner calls it through the engine
  and never touches it. In the new project it would be the data center bus, with units in seconds.
- Storage `charge`/`discharge` mechanics (`assets/storage.py:580-612`), whose only time input is dt.
- `ControlStrategy.update` (`controller.py:293-297`), whose only time input is `t`.
- `metrics.*` on a history (`metrics.py:172-322`); dt is inferred from the records (`metrics.py:172-176`).
- `SimulationEngine.to_csv` logic (`simulation_engine.py:166-174`), moved into a sink.

The new project will **re-derive** these patterns rather than import the lunar files. Copying any
file needs Troy's approval and a header note (CLAUDE.md).

---

## 9. Proposed layout

Every file below is "new" in this repo. "Derives from" means its pattern comes from that lunar
file, and code is copied only with approval. **Troy** marks the files Troy writes himself; Claude
Code writes only the spec header, stub and tests for those.

```
Data Center Digital Twin Sim/
├── CLAUDE.md                      existing
├── README.md                      new — assumptions, limits, who-wrote-what (Troy's wording)
├── config.py                      from config.py (single source of truth; seconds; every constant cited or # ASSUMPTION:)
├── scenarios.py                   from main.py (composition root: only file naming concrete classes)
├── engine.py                      from simulation_engine.py (step(dt_s), integer tick, writes to a sink)
├── bus.py                         from power_bus.py (measure → decide → dispatch → thermal update → record)
├── assets/
│   ├── base_asset.py              from assets/base_asset.py (declare max_discharge_power_w; seconds)
│   ├── grid.py                    from assets/generation.py (FissionSurfacePower outage-window pattern only)
│   ├── ups.py                     from assets/storage.py (BatteryBank energy bookkeeping pattern)
│   ├── ups_dispatch.py            Troy — stub + spec header + tests only
│   ├── it_load.py                 from assets/loads.py (Load subclass; trace/state injected at construction)
│   ├── cooling_unit.py            from assets/loads.py ThermalControl (state-injected load)
│   └── pdu.py                     from converters.py (loss stage)
├── model/
│   └── thermal.py                 Troy — stub + spec header + tests only
├── control/
│   ├── base.py                    from controller.py (ControlStrategy ABC) + new setpoint-controller ABC
│   └── cooling.py                 Troy — stub + spec header + tests only
├── runtime/
│   ├── clock.py                   new (Clock protocol, MonotonicClock, FakeClock)
│   └── runner.py                  new (paced runner, jitter/overrun report)
├── output/
│   ├── sinks.py                   from simulation_engine.py to_csv/to_json (streaming CSV/JSONL)
│   └── metrics.py                 from metrics.py (generic parts only)
├── tests/
│   ├── INVARIANTS.md              from tests/INVARIANTS.md (structure; new content)
│   ├── conftest.py                from tests/conftest.py
│   ├── names.py                   from tests/names.py
│   ├── test_engine.py             from tests/test_engine.py
│   ├── test_bus.py                from tests/test_power_bus.py
│   ├── test_ups.py                from tests/test_storage.py
│   ├── test_ups_dispatch.py       new (spec-first, SKIP until Troy implements)
│   ├── test_thermal.py            new (spec-first, SKIP until Troy implements)
│   ├── test_cooling.py            new (spec-first, SKIP until Troy implements)
│   ├── test_runner.py             new (FakeClock; history identical across speeds)
│   └── mutation_check.py          from tests/mutation_check.py (later)
├── results/                       measurement scripts + raw output (CLAUDE.md)
└── docs/
    └── ARCHITECTURE_EXTRACT.md    this file
```

Plots are left out on purpose: matplotlib is a dependency to ask about first.

---

## 10. Risks and open questions for Troy

**Where the lunar design would mislead a data center model**

1. **Parallel vs series storage.** The lunar bus puts storage in parallel, dispatches in merit
   order, and has surplus and curtailment (`power_bus.py:50-63`, `:491-498`). An online UPS is in
   series with the critical load, has loss at all times, and there is no "surplus" to curtail when
   the grid is up. Copying the bus as-is would model the wrong topology.
2. **Control means shedding.** `ControlStrategy` may only flip `load.shed` (`controller.py:40-43`).
   Cooling control sets a continuous setpoint. A second controller interface is needed.
3. **Loads are pure functions of time.** Cooling power depends on heat from IT power that was
   actually served, and on a thermal state. The thermal update has to run after dispatch, like
   `estimator.observe` (`power_bus.py:508-516`). Cooling demand then lags thermal state by one tick.
   - Is that lag acceptable?
   - How does it interact with dt versus the thermal time constant (an explicit-Euler stability
     question for `model/thermal.py`)?
4. **Hours and Wh everywhere.** Mixing units during the port is the likeliest silent bug. Note the
   existing `main.py:148-149` dt omission.
5. **One action per tick** makes shedding speed depend on dt (§5, point 4).
6. **DC, watts only.** The lunar model has no AC, power factor or reactive power. Is the twin
   watts-only (an assumption to state), or does the PDU/UPS chain need AC quantities?
7. **Pure sources.** Generator start delay or ATS transfer is stateful, which breaks
   `assets/base_asset.py:52-54`.

**Decisions only Troy can make**

8. Canonical units: seconds plus joules, or seconds plus Wh?
9. Is `assets/ups_dispatch.py` the policy that **replaces** the bus's merit-order dispatch, or a policy
   **inside** the UPS asset? This sets what `bus.py` may contain without writing Troy's file.
10. Is IT load ever shed or throttled, or is it always served (with shortfall only reported)?
11. Which assets are in scope for v1: grid, UPS, PDU, IT racks, CRAH? Are generator/ATS, chiller or
    outdoor weather in or out?
12. Runner overrun policy: always catch up (proposed), or also a "fall behind and report" mode?
13. Output layer for the paced runner: stdout, a CSV/JSONL file, or a live stream? A WebSocket server
    would be a new dependency.
14. Is SoC estimation (the EKF) in scope? It pulls in a C++ build (`soc_estimator.py:74-83`).
    Proposed: out of scope.
15. Which lunar files may be copied versus re-written? Each copy needs your approval and a header note.

**Things found in the lunar repo, reported, not fixed (read-only)**

16. `RANDOM_SEED` is declared but unused (`config.py:33`). The new project should plumb its seed
    explicitly into every RNG, for example one `random.Random` per component derived from a
    master seed.
17. `run_hil.py` silently skips a nonexistent `"unserved_w"` field (`firmware/tools/run_hil.py:39-40`, `:61-62`).
18. `main.py:148-149` prints loss kWh without a dt factor.
19. `PowerStorage` uses `max_discharge_power_w` without declaring it (`assets/base_asset.py:244`).
20. Test count claims disagree (`PROGRESS.md:9` "312 passed" vs `README.md:114` "300 tests"). Not run here.
