# Test invariants

**Status: APPROVED by Troy, 2026-11-04 (M1).** Tests are written from this list **before** the code.
The class structure comes from the lunar sim's `tests/INVARIANTS.md` (ARCHITECTURE_EXTRACT §7).
The content is new.

Section numbers like "SPEC §5" refer to `docs/SPEC.md`.

## Rules for every test

1. **Assert relationships, not magic numbers.** Read constants from `config.py`, and never retype
   them in a test.
2. **Never retype names.** Asset and record-key names come from the code (a `tests/names.py` helper).
3. **A model that returns a constant must fail.** Every model gets at least one "varies with input"
   test (class B).
4. **Assert the gate, not the clamp** (class C). When a limit is hit, check that the right branch
   ran, not only that the output is in range.
5. **Spec-first skips.** Tests for Troy's three files call `needs(fn, ...)`, which turns
   `NotImplementedError` into `pytest.skip`. A missing implementation is SKIP, never FAIL.
6. **No silent skips of data.** Comparing records with a missing key is an error (the lunar
   `run_hil.py` defect).
7. **Full runs are session-scoped and read-only.** Tests that mutate state build fresh objects.

## A. Structural

- A1. Every ABC member is abstract where the spec says so, and every property is a real `@property`.
- A2. `PowerStorage.max_discharge_power_w` is declared in the base class.
- A3. **Physics purity.** No module in `assets/`, `model/`, `control/` or `engine.py` imports
  `time` or `datetime` or calls `print`. Checked by an AST scan; this also covers Troy's files.
- A4. Controllers and `ups_dispatch` do not mutate their inputs. The test passes frozen or copied
  inputs and compares them before and after.
- A5. `scenarios.py` is the only module that names concrete asset classes.
- A7. **SLD agreement:** every tag marked modelled (M) in the SPEC §2a diagram appears in
  `scenarios.py` and in the record keys. Every rack key uses an SLD tag.
- A6. **Honesty check on config.** Every constant in `config.py` has a citation comment or an
  `# ASSUMPTION:` tag. A test parses the file.

## B. Behaviour varies with input

- B1. Server wall power rises when utilisation rises. It equals the measured active-idle point at
  `u = 0` and the 100 % point at `u = 1`, and it passes through every measured point (values read
  from config, never retyped).
- B1a. Rack power is the sum of its servers and its switch. Doubling the server count roughly
  doubles the server share.
- B2. UPS efficiency differs between at least two load fractions.
- B3. Cooling heat removal rises with `return_c − setpoint_c` until it reaches capacity.
- B4. Thermal: more IT heat gives a higher `inlet_c` after the same time. More removal gives a
  lower one.
- B5. The cooling controller's setpoint is not constant in every observation. This is skipped for
  the fixed-setpoint baseline, which is constant by design and documented as such.

## C. Gate, not clamp

- C1. A battery at `BATT_SOC_MIN_FRAC` delivers 0, and the **SoC-floor** branch is the reason (not
  the current limit). (Restated in SoC, 2026-11-05.)
- C2. A battery asked to charge above its limit absorbs at most its charge limit, and the
  limiting branch (cell current or charger rule) is the reason; at SoC 1 it absorbs 0 and
  full charge is the reason.
- C3. CRAH capacity: when `q` hits `CRAH_CAPACITY_W`, the capacity branch is the reason.

## D. Conservation (every tick of a full run, at two or more `dt_s` values)

- D1. **DC link:** `p_rect + p_batt_discharge − p_batt_charge + p_unserved_dc = p_dc_demand`.
- D2. **UPS:** `p_ups_in = p_ups_out + p_ups_loss + (charge drawn from the rectifier)`, with the
  battery terms on the DC side as in SPEC §4.4.
- D3. **PDU chain:** `p_ups_out = Σ_branches p_br + p_xfmr_loss`, and
  `Σ_branches p_br = p_it_served + p_pdu_loss`. (Amended 2026-11-05: the rack PDU loss flows
  through its branch, so branch and line currents include it. In the M3 skeleton there is no UPS,
  so `p_grid` takes the place of `p_ups_out`.)
- D3a. **Transformer step-down:** with no loss, primary apparent power equals secondary apparent
  power. Balanced secondary currents scale to the primary by the voltage ratio. An unbalanced
  secondary gives unequal primary currents (the delta phasor relation).
- D3b. **Line-to-line loads (D19):** `i_neutral_a == 0` on every tick in v1, because all racks
  are line-to-line. With balanced branches, each line current is √3 × the branch current.
  Loading one branch only gives two equal non-zero line currents and a third line current of 0.
- D3c. **PSU split (no double counting):** for every server, `p_dc_w + p_psu_loss_w = P_wall`.
  Wall power is identical with and without the PSU model attached.
- D4. **IT accounting:** `p_it_demand = p_it_served + p_shed + p_unserved`. Every term is ≥ 0.
- D5. **Whole system, energy over a run:** `E_grid = E_it + E_cooling + E_losses + ΔE_batt_stored
  + E_batt_losses`, with `E_batt_losses` from `p_batt_loss_w`. Computed in Wh within a stated
  floating-point tolerance.
- D6. **Thermal steady state** (Troy's model): with constant inputs, the state settles where heat
  in equals heat removed.

## E. Boundaries

- E1. `BATT_SOC_MIN_FRAC ≤ batt_soc_frac ≤ 1` on every tick (restated in SoC, 2026-11-05).
- E2. The battery never charges and discharges in the same tick.
- E3. `S ≥ |P|` and `S ≥ |Q|` per branch. All currents are ≥ 0, and `i_imbalance_frac` is ≥ 0.
- E4. During an outage, `p_grid_w = 0` and `p_rect_w = 0`. If cooling is not on the UPS (D20),
  `p_cooling_w = 0`.
- E5. The setpoint stays within its configured bounds.
- E4a. **Cooling coast-down (D20):** at the outage tick, `p_cooling_w` drops to 0. `q_removed_w` is
  then > 0 and strictly decreasing through the outage, and it is about
  `q_at_loss · exp(−1)` one `CRAH_COAST_TAU_S` after the loss. The result matches across two
  `dt_s` values within one tick.
- E6. Outage window edges: availability at `start_s` is out and at `end_s` is back. This is checked
  with integer ticks, so float time cannot land one tick off.

## F. Control policy

- F1. A CRITICAL rack is never shed or capped, on any tick, in any scenario.
- F2. Tier order: no NON_CRITICAL rack is shed while an AUXILIARY load is still served. The same
  order applies to unserved power.
- F3. Hysteresis: no shed and restore pair on the same rack within the dwell time.
- F4. **dt independence:** the time of the first shed action, in seconds, matches within one tick
  at two different `dt_s` values.
- F5. Controllers act only on the start-of-tick `Observation` (SPEC §5, step 1).

## G. Engine, time and determinism

- G1. `t_s == tick * dt_s` exactly. Time is computed, never accumulated.
- G2. Changing `dt_s` mid-run raises `ValueError`.
- G3. A fresh engine with the same scenario, seed and `dt_s` produces an identical record stream.
- G4. Every record has exactly the keys the engine declares, and those keys are a subset of the
  full SPEC §7 key list held in code. No key is missing and no extra key is undeclared.
  (Amended 2026-11-05: the schema grows with each milestone; it reaches the full §7 list once the
  UPS, cooling unit and thermal model are wired in.)
- G5. A long run at a small `dt_s` streams to a sink and does not keep its history in memory.

## H. Soft real-time runner (M4)

- H1. **Pacing independence:** the record stream at 1×, 10× and as-fast-as-possible is
  byte-identical (FakeClock).
- H2. Deadlines are absolute: after K ticks at speed s on a FakeClock, `deadline_K == t0 + K·dt_s/s`
  exactly.
- H3. An injected overrun is counted, and no physics tick is skipped (D6, proposed).
- H4. Timing data goes only to the timing sink and never into a physics record.
- H5. Only `runtime/` reads a clock (an extension of A3).

## I. Output and units

- I1. kWh and MWh appear only in `output/`. Physics records hold W and Wh only.
- I2. Wh → kWh → MWh conversions are exact factors of 1000.
- I3. Every reported PUE is labelled "simulated".

## J. Scenario regressions (added once results exist)

- Golden traces are pinned only **after** a result has been measured and reported (CLAUDE.md:
  measure first). A regression test is never written to hit an expected number.

## Planned layout

| File | Classes |
|---|---|
| `tests/test_structure.py` | A |
| `tests/test_server.py`, `test_rack.py`, `test_pdu.py`, `test_ups.py`, `test_cooling_unit.py` | B, C, D3a–D3c, E |
| `tests/test_ups_dispatch.py` | D1, E2, A4 (SKIP until Troy implements) |
| `tests/test_thermal.py` | B4, D6 (SKIP until Troy implements) |
| `tests/test_cooling.py` | B5, E5 (SKIP until Troy implements) |
| `tests/test_bus.py` | D, E4, F |
| `tests/test_engine.py` | G |
| `tests/test_runner.py` | H |
| `tests/test_output.py` | I |
