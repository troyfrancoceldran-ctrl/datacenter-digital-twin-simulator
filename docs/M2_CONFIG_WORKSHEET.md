# M2 worksheet: values for `config.py`

**Status: DRAFT, 2026-11-04.** Claude Code checked each source and recorded what it says. **Troy
chooses** each value. `config.py` is written only from rows that have a decision.

**How to read this**

- **Checked:** Claude Code opened the source and read the value itself.
- **UNVERIFIED:** the source could not be opened or read. Troy opens it, or the constant becomes an
  `# ASSUMPTION:`.
- **ASSUMPTION:** there is no source. The value needs a one-line reason, and it goes into the README
  assumptions list.
- **R#n** is entry n in `docs/REFERENCES.md`.

---

## 1. Checked today

### 1.1 ASHRAE inlet-temperature envelope (R#26): checked

Source: ASHRAE TC 9.9 Reference Card, *2021 Equipment Thermal Guidelines for Data Processing
Environments*, © 2021, 2024, from the 5th ed. Revised and Expanded. Table 2.1 is on page 2, its note f
on page 3, and Table 2.2 on page 4. All values are rack **inlet** dry-bulb temperatures.

| Constant | Value | Where |
|---|---|---|
| `INLET_RECOMMENDED_MIN_C` / `_MAX_C` | 18 / 27 °C | Table 2.1, "Recommended, A1 to A4" |
| `INLET_ALLOWABLE_A1_MIN_C` / `_MAX_C` | 15 / 32 °C | Table 2.1, A1 |
| `INLET_ALLOWABLE_A2_MIN_C` / `_MAX_C` | 10 / 35 °C | Table 2.1, A2 |
| (H1 high-density class) | recommended 18 to 22 °C, allowable 15 to 25 °C | Table 2.2 |
| `INLET_MAX_CHANGE_1H_C` / `_15MIN_C` | 20 °C in an hour, and no more than 5 °C in any 15 minutes | Table 2.1, note f |

- **Correction for REFERENCES #26:** the card's own title is "2021 Equipment Thermal Guidelines…",
  and it calls the inlet-temperature limit in note f a "temperature change within a specified period
  of time and not a rate of change".
- **Usage note:** the card says it "may not be quoted or reproduced without permission". Citing
  individual values with a reference is normal; copying the table into the repo is not. `config.py`
  and the README will cite values only.
- **Bonus:** note f gives a real limit on how fast inlet temperature may change. That makes a good
  metric for the outage scenario at M8 (D20 coast-down).
- **Decision for Troy:** which equipment class to use. **A1** is the one for enterprise servers in a
  tightly controlled data center (card p. 6). That is proposed.

### 1.2 Server type: SPECpower_ssj2008 results (R#19), checked

Shortlist from results published in 2025 Q3. Wall power and PF come from each result's
`-power.txt` details report. "PSU" is the benchmark configuration.

| Result | Vendor / model (as SPEC names it) | Form | CPU | PSU in test | P at 100 % | P at active idle | PF at 100 % / idle | Test voltage |
|---|---|---|---|---|---|---|---|---|
| [20250729-01531](https://www.spec.org/power_ssj2008/results/res2025q3/power_ssj2008-20250729-01531.txt) | Dell Inc. PowerEdge R6715 | 1U, 1 node | AMD EPYC 9845 | 1 × 800 W | 374 W | 72.8 W | 0.991 / 0.871 | 208 V |
| [20250724-01530](https://www.spec.org/power_ssj2008/results/res2025q3/power_ssj2008-20250724-01530.txt) | Compal SR230-2 | 2U, 1 node | Intel Xeon 6787P | 1 × 1300 W | 753 W | 166 W | 0.992 / 0.918 | 227–230 V |
| [20250613-01526](https://www.spec.org/power_ssj2008/results/res2025q3/power_ssj2008-20250613-01526.txt) | Quanta D44N-1U | 1U, 1 node | AMD EPYC 9965 | 1 × 1600 W | 834 W | 128 W | 0.997 / 0.920 | 220–221 V |
| [20250811-01533](https://www.spec.org/power_ssj2008/results/res2025q3/power_ssj2008-20250811-01533.txt) | H3C UniServer R4900 G7 | 2U, 1 node | Intel Xeon 6780E | 1 × 1600 W | 669 W | 169 W | not read yet | not read yet |

Each result also has all 11 points (active idle and 10 %…100 %) for power and PF. Claude Code
copies these into `config.py` only after Troy picks a result.

**Findings that affect the model**

1. **The benchmarks run with one PSU.** All four were tested with a single PSU, but real servers
   usually run two (1+1) sharing the load. SPEC §4.2 already keeps wall power from the measurement
   and uses the PSU model only to split it for reporting. Labelling the 1+1 configuration an
   `# ASSUMPTION:` is still needed.
2. **The test voltages (208–230 V) do not match D19's 120 V.** D19 puts racks line-to-neutral on
   208Y/120 V, so each server sees 120 V. Every shortlisted server was measured at 208–230 V. PSU
   efficiency and PF are a little different at 120 V, and 120 V doubles the current for the same
   power. Options for Troy (this does **not** change D19 by itself):
   - (a) Keep 120 V line-to-neutral and label the voltage difference as a stated limit.
   - (b) Use 415Y/240 V line-to-neutral: 240 V per server, close to the test voltage, and still one
     phase per rack, so the D5a and D19 model is unchanged. Whether 415Y/240 V is a nominal voltage
     in ANSI C84.1 is **UNVERIFIED**.
   - (c) Racks line-to-line at 208 V. That matches the Dell test voltage, but each rack spans two
     phases, which reopens D19.
3. The older REFERENCES sample (#19, res2022q4-01196) is a 2-node ARM system with one shared PSU.
   Its summary file has no PF. It is not a good fit for a typical rack server.

**Proposed:** Dell PowerEdge R6715, 20250729-01531. It is 1U, its power range suits a small room, and
its test voltage of 208 V is the closest to this project's distribution.

### 1.3 SPEC fair use (R#19)

SPEC's fair-use rules apply when results are used publicly. Before M9, Troy reads
https://www.spec.org/products/fairuse/spec_power/ (the link loads; its content has not been
checked). The README cites the result URL and does not present derived numbers as SPEC metrics.

---

## 2. Not yet checked: Troy to open, or the value becomes an `# ASSUMPTION:`

| Constant | Candidate source | Why not checked |
|---|---|---|
| `V_LL_UTILITY` (480Y/277), `V_LL_SECONDARY` / `V_LN_SECONDARY` (208Y/120), 60 Hz | ANSI C84.1 (R#6) | Paywalled; the sales page blocks automated access. 60 Hz is in the standard's title on the sales page. |
| `UPS_EFF_25/50/75/100` (double conversion) | LBNL UPS report, Table ES1 (R#13) | The page blocks automated access. |
| `PSU_EFF_10/20/50/100` | 80 PLUS 230 V Internal Redundant table (R#20) | The program page lists the category but not the numbers. The per-level pages were not opened. |
| `XFMR_EFF` | US DOE efficiency standard for low-voltage dry-type distribution transformers | Not in REFERENCES. Troy to find. |
| Shed fractions | LBNL-5763E (R#40) | The PDF downloaded, but text extraction needs a tool that is not installed (poppler). Troy can read Sec. 4.0 and Sec. 5.1. |
| Battery chemistry and efficiencies | IEEE 1184-2022 (R#11) | Paywalled. |
| Air `c_p` and density | Needs a citation (an engineering handbook or NIST) | Not in REFERENCES. |

---

## 3. No source expected: labelled `# ASSUMPTION:` with a reason

These are either **scenario design choices** (sizing a hypothetical room) or quantities that have no
public source. Troy picks the values. Claude Code does not propose numbers, so that nothing is tuned
toward a result.

| Constant | Kind | Notes |
|---|---|---|
| `DT_S` (time step), run length, `SEED` | Scenario | `dt_s` must be small next to the thermal time constant (D12). |
| Number of racks, servers per rack, phase of each rack, tier of each rack | Scenario | Racks are spread over phases A, B and C. Some imbalance is useful for showing neutral current. |
| `UPS_RATED_W`, `BATT_CAPACITY_WH` (from a ride-through time at full IT load), `BATT_MIN_WH`, charge and discharge limits | Scenario | Sizing choices, stated as such. |
| `UPS_INPUT_PF` | ASSUMPTION | No source found (R#15 gap). |
| `RACK_PDU_EFFICIENCY` | ASSUMPTION | No source (R#9 gap). |
| ToR switch power and PF | ASSUMPTION, or a datasheet Troy picks | |
| `CRAH_CAPACITY_W`, airflow, fan power model | Scenario plus ASSUMPTION | No CRAH curves (REFERENCES §6 gap). |
| `CRAH_COAST_TAU_S` | ASSUMPTION | D20. Never tuned. |
| Shed and restore SoC thresholds, dwell time in seconds | ASSUMPTION | Informed by R#40 once it has been read. |
| Utilisation profile | Scenario | Synthetic, or a scaled trace (R#22–R#25). Scaling is an assumption. |
| Thermal parameters | **Troy** (D12, model/thermal.py) | Structure from R#28 and R#29. |

---

## 4. Decisions for Troy

1. ASHRAE class for the limits: A1 (proposed), or another?
2. Server type: pick one result from §1.2 (proposed: Dell R6715, 01531).
3. The voltage mismatch in §1.2, finding 2: option (a), (b) or (c)?
4. The §2 sources: will you open them, or should those values become assumptions for now?
5. The §3 scenario sizes: your values, or should Claude Code draft a starter scenario for you to
   change? Any draft would be labelled as Claude Code's suggestion, with a reason for each number.

---

## 5. Decisions recorded (2026-11-04)

1. ASHRAE class: **A1**. Recommended 18–27 °C, allowable 15–32 °C, change limits from note f.
2. Server type: **Dell PowerEdge R6715**, SPECpower result 20250729-01531, tested Jun 29, 2025. The
   result lists its PSU as "1 x 800W Titanium Efficiency", so the PSU model uses the **80 PLUS
   Titanium** row of the 230 V Internal Redundant table (R#20, still to be read).
3. Voltage: **option (c)**, racks line-to-line at 208 V. D19 is amended and the SPEC (§2a, §4.2,
   §4.3, §7) and INVARIANTS D3b are updated.
4. The §2 sources: Troy opens them.
5. The §3 sizes: Troy looks for sources (the prompt is in the conversation of 2026-11-04).

---

## 6. Claude Code verification of Troy's new sources (2026-11-04)

Troy supplied `docs/SOURCE_VERIFICATION_HANDOFF.md` (the six unchecked items) and
`docs/REFERENCES_SIZING.md` (53 sizing rows), both written by his Claude chat. Claude Code
re-checked every source that feeds a constant. **SZ#n** means row n of `REFERENCES_SIZING.md`.

### 6.1 Checked: matches the handoff

| Item | What Claude Code read | Result |
|---|---|---|
| R#13 UPS report | The PDF itself (`UPS_Report_2005.pdf`), with text extracted by stdlib zlib. Cover: "December, 2005", My Ton, Brian Fortenbury, Ecos Consulting / EPRI Solutions. Table ES1, page 1: double-conversion 81–93 % / 85–94 % / 86–95 % / 86–95 % at 25/50/75/100 % load. "AVERAGE OF ALL UNITS" 86/89/90/90 %, with the note "A straight average was used". | **Matches** |
| R#20 80 PLUS Titanium, 230 V Internal Redundant | The operator page `clearesult.com/80plus/taxonomy/term/10`: 10 % "90.00", 20 % 94.00 %, 50 % 96.00 %, 100 % 91.00 %. | **Efficiencies match** |
| DOE 10 CFR 431.196(a)(2) | The LII text: three-phase 15 kVA 97.89, 30 kVA 98.23, 45 kVA 98.40, 75 kVA 98.60, 112.5 kVA 98.74 %. "manufactured on or after January 1, 2016, but before April 23, 2029". **"All efficiency values are at 35 percent per-unit load"**, with linear interpolation between ratings. | **Matches.** This also resolves SZ#47's open question about the test load point (35 %). |
| Dell R6715 curve (SZ#1) | The SPEC `-power.txt` details report. W at 100…10 %: 374, 349, 324, 303, 276, 251, 225, 198, 171, 142, then idle 72.8. **PF**: 0.991, 0.989, 0.987, 0.985, 0.983, 0.980, 0.977, 0.974, 0.970, 0.957, then idle 0.871. Measured at 208 V. | **Matches**, and the full PF curve is now recorded |
| Arista 7050X3 datasheet (SZ#28) | The official `arista.com` PDF loads. Its "Typical/Max Power" row contains "124W / 301W" next to "170W / 325W". The column-to-model mapping comes from the reseller (SZ#29). | **Matches** (official PDF; the column mapping is confirmed only by the reseller) |
| Air properties (SZ#38) | Engineering ToolBox: density "1.205 kg/m3 at 20 °C"; cp "1.006 kJ/kgK" at 0 °C and 1 bara. | **Matches** |

### 6.2 Discrepancies found: Troy decides; nothing was changed in his files

1. **80 PLUS Titanium power factor.** The handoff says Titanium is "PFC > .95 at 20%". On the
   operator page that line belongs to **Platinum**. The Titanium entry reads "PFC .90 at 5%",
   "PFC .90 at 10%", "PFC .96 at 20%", "PFC .96 at 50%", "PFC .96 at 100%". Since our PF comes from
   the measured Dell curve, this matters only if the README cites 80 PLUS PF requirements.
2. **The DOE table label.** SZ#47 calls the 2016 table "Table 2 to Paragraph (a)(1)". In the LII text
   the 2016-to-2029 requirement is **paragraph (a)(2)**, and the printed table heading inside it
   reads "Table 2 to Paragraph (a)(1)". Cite it as 10 CFR 431.196(a)(2), as the handoff does. The
   values are the same.
3. **ISO/IEC 30134-2 has a 2026 edition.** The handoff says a second edition (January 2026) replaced
   the 2016 edition and its amendment (REFERENCES #32). iso.org returns 403 to Claude Code, so this
   is **UNVERIFIED**. PUE is cited at M8; Troy confirms the edition in a browser before then.
4. **The Dell benchmark ran at a 27.8 °C inlet**, just above the A1 recommended maximum (27 °C) but
   inside A1 allowable (15–32 °C). Server fan power in the measured curve reflects that inlet. At
   cooler inlets the fans likely draw less, so the model may slightly overstate IT power. This is a
   **stated limit**, not something to correct.
5. **ANSI C84.1-2020** is only partly verified. The handoff shows 480Y/277 V and 208Y/120 V in Table
   1 of the **2006** edition, and the page in the 2020 edition is unresolved. `config.py` will cite it
   with the handoff's suggested wording and mark the 2020 page UNVERIFIED.

### 6.3 Not re-checked by Claude Code (cited only when a constant uses them)

Vendor UPS datasheets (SZ#19–24; the Eaton PDF timed out), the battery trade sources (SZ#13–16), the
APC rack PDU FAQ (SZ#25), the Upsite airflow posts (SZ#31–33), the DOE fan tip sheet (SZ#34), the LBNL
2025 Update (SZ#42), and LBNL-5763E per-test percentages (the handoff marks them partly unresolved).
Each one is opened before the constant that cites it goes into `config.py`.

---

## 7. New decisions for Troy (from the new sources)

| # | Decision | Options | Claude Code's suggestion |
|---|---|---|---|
| M2-a | UPS efficiency curve | (1) R#13 historical range (pick the low, mid or high value); (2) a modern vendor datasheet near 30 kW (Eaton 93PS 20/40 kW, SZ#24, 400 V class); (3) ENERGY STAR 480 V Galaxy VM (SZ#21, US voltage, but 180 kVA) | **(2)** as the curve, with R#13 cited as the historical context and the 400 V proxy stated as a limit |
| M2-b | UPS below 25 % load (idle is about 12.6 %) | Hold the 25 % value / find low-load data / a smaller UPS | Hold the 25 % value and state it as a limit. No source found has points below 25 %. |
| M2-c | UPS input PF | A constant, or vs load (SZ#19, SZ#23: about 0.92–0.95 at 25 %, 0.99 at 50–100 %) | **vs load**, interpolated from the same datasheet as M2-a |
| M2-d | Battery chemistry | VRLA (minimum about 50 % SoC, SZ#15) or Li-ion (minimum about 15 %, SZ#15) | Troy's choice. Both are sourced only from trade press. |
| M2-e | Transformer size and loss model | kVA rating, plus how efficiency varies with load (DOE gives only the 35 % point) | **30 kVA** (the next listed rating above about 20.5 kVA peak), 98.23 % at 35 % load. A no-load plus load-loss split is an `# ASSUMPTION:` that reproduces exactly 98.23 % at 35 %. |
| M2-f | ToR switch | Arista 7050SX3-48YC8: 124 W typical, constant (Barroso 2007: switches have about a 15 % dynamic range) | Use **124 W constant**. Switch PF is an `# ASSUMPTION:` (no source). |
| M2-g | Rack PDU loss | APC metered PDU about 5 W fixed (SZ#25, vendor). I²R loss: no source. | **5 W fixed** per rack PDU (vendor), with I²R set to 0 and stated as a limit |

### 7.1 Troy's answers (2026-11-04)

- **Accepted as suggested:** M2-a, M2-b, M2-c, M2-e, M2-f, M2-g.
- **M2-d (battery chemistry): Li-ion** (Troy, 2026-11-04). The subtype (NMC or LFP) is D8a.
- **Rule:** a missing or unreachable source is written into `docs/LIMITATIONS.md` as a project
  limitation. The value is never invented.

---

## 8. Battery and EKF sources: Claude Code verification (2026-11-04)

Source file: `docs/REFERENCES_BATTERY_EKF.md` (Troy's research, unchanged). **BE#** refers to its
sections.

### 8.1 Checked

| Item | What Claude Code found | Result |
|---|---|---|
| CALCE data page (BE §1) | The page loads. The INR18650-20R section has direct download links. Terms text: "Use of this data for publication purposes should include references to the CALCE article(s)…". **No licence** is stated. | Matches the file |
| CALCE heading swap (BE findings) | The "Low Current OCV" text describes pulse relaxation "at every 10% SOC" (an incremental-type test). The "Incremental Current OCV" text describes a continuous C/20 discharge and charge with "Average voltage of charging and discharging" (a low-current-type test). | **Confirmed**: the headings and procedures are swapped |
| CALCE 25 °C files | `SP1_25C_LC_OCV_11_5_2015.zip` 200, `SP3_25C_LC_OCV_11_16_2015.zip` 200, `SP3_25C_IC_OCV_12_2_2015.zip` 200, initial-capacity files 200. **`SP1_25C_IC_OCV_12_2_2015.zip` returns 404.** | **New finding**: one file is missing on the server |
| CALCE A123 LFP file (BE §7) | `A123_OCV-10-20120629.zip` 200 | Downloads |
| TI BQ76952 (BE §5) | Product page: coulomb counter "input offset error < 1 µV (typical)", cell voltage "< 10 mV (typical)". | Matches |
| TI INA240 (BE §5) | Product page: input offset ±25 µV max, gain error 0.2 %, gain drift 2.5 ppm/°C. The offset **drift** shown is **0.05 µV/°C typical**. The file's "250 nV/°C maximum" is not on the product page (it may be in the datasheet). | Mostly matches; the max drift is UNVERIFIED |
| Plett 2004 Part 1 PDF (BE §6) | The author-hosted PDF loads (200, application/pdf). Content not re-read; the EKF equations are Troy's file (D8c). | Loads |
| SAE 2026 CE paper and Bayreuth record (BE §4) | Both pages load. | Loads |

### 8.2 Not reachable by Claude Code: Troy to open in a browser, or record as a limitation

- The Samsung INR18650-20R datasheet mirror (akkuparts24.de) returns 403 to scripts. This datasheet
  is the source for 2.0 Ah, 3.6 V, 2.5–4.2 V, 22 A continuous and ≤18 mΩ at 1 kHz.
- The Eaton Samsung Li-ion guide spec (.docx) timed out. It is the source for the 128S architecture
  and 486 V nominal, 380 V end of discharge.

### 8.3 Decisions for Troy

| # | Decision | Options | Claude Code's suggestion |
|---|---|---|---|
| B-1 | OCV data file | CALCE 20R **low-current** (continuous C/20) at 25 °C, sample 1 or 3; or the **incremental** (rest-based) test, where only sample 3 downloads | Use the test whose recorded current trace shows rests, which is the true OCV. Decide after inspecting the files, as the handoff advises. |
| B-2 | CALCE data in a public repo | (a) Commit the raw CALCE files; (b) commit only a **derived OCV table** (SoC to V), cited to CALCE; (c) commit a **download-and-derive script** only, with the data fetched at run time | **(c) plus (b)**: the script is the reproducible path, and the small derived table lets tests run without network access. Raw files are never committed, because no licence is stated. Recorded in LIMITATIONS either way. |
| B-3 | Who writes the OCV extraction script | Troy (it is battery modelling, next to his EKF) or Claude Code (a data tool under `tools/`, with Troy reviewing the method) | Troy's choice |
| B-4 | Synthetic pack | 128S (vendor architecture) × N parallel 20R cells, sized for 10 min | Size N in `docs/SIZING.md` from the derived equation. The pack is labelled **synthetic**, not an Eaton or Samsung product (BE §3). |

---

## 9. Battery and EKF sources, version 2: Claude Code verification (2026-11-04)

Source file: `docs/REFERENCES_BATTERY_EKF_V2.md` (Troy's research, pasted and saved unchanged).
It **replaces CALCE** as the OCV source, because its data has an open licence.

### 9.1 Checked by re-extracting the data

- **Licence:** the Mendeley landing page says "Licence CC BY 4.0". Its citation is "Fernando, Alexa;
  Kuipers, Matthias; Angenendt, Georg; Kairies, Kai-Philipp; Dubarry, Matthieu (2023), 'Relaxation
  data for commercial NMC and LFP cells', Mendeley Data, v1, http://doi.org/10.17632/y8nstxmdrg.1".
- **Download:** the formatted-data ZIP (1,247,758 bytes) contains `Readme.txt`, `plot_relaxation_data.m`,
  and Protocol 1 and 2 `.mat` files for NMC and LFP. The MAT header reads "MATLAB 5.0 MAT-file".
- **README:** the columns are Voltage (V), Time (s), C-rate of the previous step, DOD (%) and
  Temperature (°C). Protocol 1 `.dis` rows 1–10 are C/25, 100 % to 10 % DOD, at 25 °C.
- **Extraction:** a scratch script outside the repo used SciPy in a throwaway venv, so the project
  dependencies are unchanged. **Every value in the reference's NMC and LFP tables matches exactly**.
  The NMC discharge endpoints from 0 % to 90 % SoC are 2.908, 2.928, 2.945, 3.142, 3.196, 3.435,
  3.620, 3.796, 3.987 and 4.076 V. Every endpoint is at t = 14,399.99 s, rate 25 (C/25), temperature
  25 °C. Both sequences are monotonic.
- **Charge branch:** 4.166 V at 100 % SoC and 4.084 V at 90 % SoC (cha row 5) both match.

### 9.2 New observation (not in the reference): NMC hysteresis is large

The C/25 four-hour rest endpoints, charge branch against discharge branch, at the same SoC:

| SoC | Discharge (V) | Charge (V) | Gap |
|---|---|---|---|
| 20 % | 3.435 | 3.497 | 62 mV |
| 40 % | 3.620 | 3.642 | 22 mV |
| 60 % | 3.796 | 3.838 | 42 mV |
| 80 % | 3.987 | 4.016 | 29 mV |
| 90 % | 4.076 | 4.084 | 8 mV |

- The gaps are far larger than any voltage-sensor noise in the references (±5 mV).
- If the battery simulation uses one OCV curve and the EKF uses the same curve, hysteresis disappears
  (the matched-model limitation).
- If the battery simulation uses the branch it is on (charge or discharge) while the EKF uses one
  curve, the EKF sees a real model error.
- **Troy decides (B-5)** how hysteresis enters the simulated battery. It is next to his EKF file.

### 9.3 Effect on decisions B-1 to B-4

| # | Update | Claude Code's suggestion |
|---|---|---|
| B-1 | The OCV source is now **Fernando et al. (2023), LG INR18650MJ1, NMC-811, 25 °C, C/25 four-hour rest endpoints** (replacing CALCE) | Accept. A real rest-based OCV with an open licence. |
| B-2 | CC BY 4.0 **allows** committing a derived table, with attribution | Commit the 10-point (plus 100 % charge-end) table as CSV with a CC BY 4.0 attribution note, plus the extraction script for reproduction. Raw .mat files are not committed. |
| B-3 | Who writes the extraction script | Troy's choice. It needs SciPy to read `.mat` v5, which **is a new dev dependency**: it needs approval and an ADR, or the script stays outside the repo and only the CSV is committed. |
| B-4 | The cell is now MJ1 (3.5 Ah, 3.635 V nominal, 10 A max discharge, vendor sheet) | Size the synthetic pack **by power, not energy**: the reference shows an energy-only pack would need about 6C, but MJ1 allows about 2.86C. That means more parallel strings than the energy target needs. The equation goes in `docs/SIZING.md`, and the result is labelled synthetic. |
| B-5 | Hysteresis (new) | Troy decides: (a) ignore it, using one curve for both the simulated battery and the EKF, with a matched-model limitation; or (b) the simulated battery switches between branches while the EKF uses one curve, so the error is measured and reported |

### 9.4 Also from the reference (not re-checked)

- The **Eaton Samsung Gen 3 cabinet cells are LMO, not NMC** (its manual, Table 12). The Eaton
  cabinet is only a voltage and topology example.
- Delta UZR Gen3 is **NMC**: 140S, 518 V nominal.
- These are vendor documents. Each will be opened before its value enters `config.py`.

### 9.5 Troy's answers (2026-11-04)

- **Approved as suggested:** B-1 (Fernando MJ1 OCV), B-2 (a derived CSV with CC BY 4.0
  attribution, no raw files) and B-4 (pack sized by power).
- **B-3:** Claude Code writes the extraction script, in the repo, licences permitting. It is
  `tools/extract_ocv_fernando.py`; SciPy is tools-only (ADR 0003).
- **B-5: option (b).** The simulated battery follows the charge or discharge branch, and the EKF uses
  one curve (SPEC §4.4).

---

## 10. `config.py` first version (2026-11-04)

`config.py` holds only values that are decided **and** whose source Claude Code checked. Each one
carries a `SOURCE:`, `ASSUMPTION:` or `DERIVED:` tag, and `tests/test_config_provenance.py` fails if a
tag is missing or an assumption is not listed in the README.

### 10.1 Sources checked today for this step

- **LG MJ1 datasheet** (PDF opened): 3500 mAh nominal, 3400 mAh minimum, 3.635 V, 4.2 V charge,
  2.5 V cutoff, max charge 1.0C (3400 mA), "Max. Discharge Current 10A". Matches the reference.
- **APC FAQ FA156173** (SZ#25): metered rack PDU "approx. 5 watts"; the FAQ says this excludes
  resistive losses. Matches.
- **Tech Briefs** (SZ#15): "A Li-ion battery can be discharged down to 15 percent of its total
  capacity." Matches.
- **Eaton 93PS 8–40 kW datasheet** (SZ#24): **could not be opened**. The server timed out on both
  curl and the web fetcher, as in the earlier session. UPS curves stay out of `config.py`.

### 10.2 Still open (not in `config.py`)

| # | Value | What is needed |
|---|---|---|
| C-1 | UPS efficiency at 25/50/75/100 % | **DONE 2026-11-04.** 30 kW column: 95.0 / 96.0 / 96.0 / 95.8 % at 25 / 50 / 75 / 100 %. Cross-checked against the datasheet's heat-dissipation row (§10.5). In `config.py`. |
| C-2 | UPS input PF vs load | **DONE 2026-11-04.** Troy read §5.2.2 d in a browser; Claude Code then read the PDF Troy downloaded. It has a 30 kW row: 1.00 at 100/75/50/25 % load. In `config.py`. |
| C-3 | Switch PF | No source. Needs an assumed value. |
| C-4 | Transformer no-load vs load loss split | Assumed split that reproduces 98.23 % at 35 % load (M2-e). Needs the split fraction. |
| C-5 | Battery series count `N_S` | **DONE 2026-11-04 (option a).** 128S. Nominal 465 V and full charge 538 V both inside the Galaxy VS 384–576 V DC range (brochure p. 12, checked by Claude Code). `N_P` is derived by power once R0 is set. |
| C-6 | Cell resistance `R0_cell` | No DC source; the datasheet gives only ≤40 mΩ AC at 1 kHz. Needs an assumed value. |
| C-7 | Battery efficiencies | **DONE 2026-11-04.** Coulombic: 0.999 on charge, 1.0 on discharge (Plett convention). Energy loss from R0. SPEC §4.4 amended. |
| C-8 | CRAH design ΔT, fan power, coast-down τ, restart delay | No sources (SZ#37). Airflow follows from capacity and ΔT with the sourced air properties. |
| C-9 | Shed and restore SoC thresholds, dwell time | No source (SZ#46). |
| C-10 | Utilisation profile | Synthetic shape, or a scaled public trace (R#22–R#25). |

### 10.3 New finding

With 1+1 PSUs sharing load, each PSU runs at 72.8 / 2 / 800 = **4.6 %** of its rating at active
idle. That is below the lowest 80 PLUS point (10 %). This affects only the reporting-only PSU loss
split. It needs a rule like M2-b (hold the 10 % value), stated as a limit.

### 10.4 Troy's reading of the Eaton 93PS rev014 PF table (2026-11-04)

Input power factor, double conversion, §5.2.2 d, at 100 / 75 / 50 / 25 % load, as Troy pasted it:

| Rating | 100 % | 75 % | 50 % | 25 % |
|---|---|---|---|---|
| 8 kW | 1.00 | 0.99 | 0.99 | 0.95 |
| 10 kW | 1.00 | 1.00 | 0.99 | 0.97 |
| 15 kW | 1.00 | 1.00 | 1.00 | 0.99 |
| 20 kW | 1.00 | 1.00 | 0.99 | 0.98 |
| 30 kW | 1.00 | 1.00 | 1.00 | 1.00 |
| 40 kW | 1.00 | 1.00 | 1.00 | 1.00 |

**Findings (reported, nothing changed to fit):**
- **The 30 kW PF is flat at 1.00.** M2-c expected PF to fall at light load (about 0.92–0.95 at
  25 %, SZ findings item 6). That holds for the small units, not for the 30 kW row. With 1.00 the
  rectifier draws no reactive power from the grid in the model.
- **rev014 differs from rev001.** SZ#19 (8–10 kW, rev001) lists 0.99 / 0.99 / 0.98 / 0.92 for
  8 kW; rev014 lists 1.00 / 0.99 / 0.99 / 0.95. The newer revision is used.
- **A 30 kW row exists here**, so the efficiency table probably has one too. SZ#24 quoted only the
  20 and 40 kW efficiencies. C-1 waits for that row.

### 10.5 Claude Code's reading of the Eaton 93PS PDF (2026-11-04)

Troy downloaded the PDF and shared it; Claude Code read all 6 pages. The PDF is vendor copyright
and is not committed.

- **Revision:** the file name says rev014, but every page footer reads "Rev 016, Updated:
  10.5.2019". `config.py` cites both.
- **Efficiency, double conversion, 30 kW column** (marked "15 kW power module"): 95.8 / 96.0 /
  96.0 / 95.0 % at 100 / 75 / 50 / 25 % load. SZ#24 quoted only the 20 and 40 kW columns.
- **Cross-check:** loss = P_out × (1/η − 1) gives 395 / 625 / 938 / 1315 W. The datasheet's
  heat-dissipation row is 395 / 629 / 945 / 1320 W. They agree within 0.8 %, so the transcription
  is right. A test repeats this check.
- **PF table** matches Troy's paste (§10.4).
- **Load PF:** rated 1.0, permitted 0.8 lagging to 0.8 leading. The Dell server PF (0.871–0.991)
  is inside that range.
- **New finding, battery voltage (affects C-5):** this UPS's battery section is for **12 V VRLA**
  blocks: 384 V internal, **336–480 V** external. With MJ1 cells (3.635 V nominal, 4.2 V max):
  - 128S: 465 V nominal (inside), 538 V at full charge (above 480 V);
  - 140S: 509 V nominal (above 480 V), 588 V at full charge;
  - the largest count with nominal voltage inside 480 V is 132S (479.8 V).
  The Li-ion pack is synthetic in any case, and the Galaxy VS range (384–576 V nominal) is a
  different UPS. Troy decides which battery-voltage range the model should respect.
- **Charger limit (relevant to the battery charge limit, SZ#18):** with 2 × 15 kW power modules,
  default 10 A, configurable 2–36 A at load ≤ 80 % and 2–20 A above 80 %. This is a VRLA charger
  setting; whether it applies to the synthetic Li-ion pack is Troy's choice.

### 10.6 Troy's answers (2026-11-04)

- **C-5: option (a).** 128S, checked against the Galaxy VS nominal battery range (384–576 V DC,
  480 V column, p. 12, read by Claude Code). The pack does not fit the Eaton 93PS VRLA range
  (336–480 V) when charged; that UPS supplies only the efficiency and PF curves.
- **C-7: approved.** Coulombic efficiencies 0.999 / 1.0. SPEC §4.4 renamed `ETA_CHG`/`ETA_DIS`.
- **Seen in the same brochure** (for the open battery charge limit): Galaxy VS charging power is
  "80 %" of output power at 0–40 % load and "20 %" at 100 % load. Not used yet.

---

## 11. Suggested values for the open items: DRAFT, awaiting Troy (2026-11-04)

**Status: SUGGESTION.** Claude Code's drafts, written before any simulation run, so nothing here is
tuned to a result. Nothing goes into `config.py` until Troy approves it. Every value without a
source becomes an `# ASSUMPTION:` in `config.py`, the README and `docs/LIMITATIONS.md`.

### 11.1 Suggestions

| # | Item | Suggested value | Why | Source status |
|---|---|---|---|---|
| C-3 | Switch PF | **0.95** | The Arista mirror lists a 500 W PSU (PWR-501AC-R); 124 W is about 25 % of it. 80 PLUS Platinum requires PFC ≥ 0.95 at its test point (R#20). The switch is 124 W of a ~3.9 kW rack, so the effect is small. | ASSUMPTION. The switch PSU's 80 PLUS level is not verified. |
| C-4 | Transformer loss split | **No-load 94.6 W, load loss 772.2 W at rated load** | Equal no-load and load loss at the DOE 35 % point, so the DOE point is the efficiency peak. It is the neutral choice: it reproduces 98.23 % exactly and adds no other number. | ASSUMPTION. Also assumes the DOE efficiency is at unity PF (10 CFR 431.193, not checked). |
| C-6 | Cell resistance `R0_cell` | **40 mΩ** | The only number the MJ1 datasheet gives (≤ 40 mΩ AC at 1 kHz). DC resistance is usually higher, so the voltage drop is likely understated. M5 reports a sensitivity run at 2 × R0. | ASSUMPTION (datasheet AC bound used as DC). |
| C-11 *(new)* | UPS rectifier / inverter efficiency split | **η_rect = η_inv = √η** | SPEC step 4 needs the inverter share of η for battery power. No datasheet splits it. An equal split adds no number. | ASSUMPTION. |
| C-12 *(new)* | Battery charge limit | **The lower of:** the Galaxy VS rule (80 % of rated output at 0–40 % load, 20 % at 100 %, linear between) and the cell 1C limit (3.4 A per cell) | Both are sourced. With 6 strings the cell limit (about 11.0 kW at 4.2 V) is lower than the Galaxy VS rule below about 77 % load. | Galaxy VS p. 12 (checked). "% of output power" is read as % of **rated** output: UNVERIFIED wording. |
| C-8a | CRAH design ΔT (return − supply) | **11.1 K (20 °F)** | "Traditional cooling units are designed around about a 20 °F air-side ΔT" (SZ#33); also SZ#32. Airflow then follows: 25.8 kW ÷ (ρ · cp · 11.1 K) = **1.92 m³/s (about 4,060 CFM)**. | Trade sources (SZ#32, SZ#33), not re-checked by Claude Code yet. |
| C-8b | CRAH fan power | **Troy finds one vendor CRAH datasheet near 25–30 kW** (fan kW at rated airflow), then scale by the fan affinity law (SZ#34). Fallback: an ASSUMPTION. | No source in the reference files. Fan power drives simulated PUE, so it should come from a datasheet if possible. | Open. |
| C-8c | Coast-down τ | **Read Erden (2013) Ch. 3, Experiment 3 (p. 51)** for a measured CRAH transient (SZ#36, free PDF). Fallback: **60 s**, with runs at 30 / 60 / 120 s all reported. | The only candidate source found. Reporting three values prevents picking the one that looks best. | Open. |
| C-8d | CRAH restart delay | **0 s** | In both v1 runs the grid stays out until the end, so restart never happens. Stated as a limit. | ASSUMPTION, with no effect on v1 results. |
| C-9a | Shed thresholds (on **estimated** SoC, D8) | **AUXILIARY shed below 60 %; NON_CRITICAL capped below 45 %, shed below 30 %** | The thresholds are spread over the usable window (100 % down to the 15 % floor), so each tier acts during the outage run. A demonstration choice, not an optimum. | ASSUMPTION. No source (SZ#46). |
| C-9b | Restore | **When the grid is back and SoC is 10 points above the shed threshold** | Hysteresis stops on/off chatter (SPEC §6). | ASSUMPTION. |
| C-9c | Dwell time | **30 s** | Given in seconds, so the result is the same at any `dt_s` (SPEC §6). | ASSUMPTION. |
| C-9d | Cap level for NON_CRITICAL | **251 W per server**, the measured power at 50 % load | Taken from the measured curve, so the cap adds no invented number. | SOURCE for the value (R#19); choosing 50 % is an ASSUMPTION. |
| C-10 | Utilisation profile | **Smooth daily curve, 10 % at 02:00 to 50 % at 14:00, same for all racks, no noise in v1** | Barroso & Hölzle: servers spend most time at 10–50 % utilisation (SZ#41, Fig. 1). The shape and times are assumptions. | Bounds sourced (SZ#41); shape is an ASSUMPTION. |
| PSU | PSU efficiency below 10 % load | **Hold the 10 % value (90 %)** | Same rule as M2-b. Idle is 4.6 % of rating per PSU; it affects only the reported PSU loss split. | ASSUMPTION, stated as a limit. |

### 11.2 Arithmetic behind the suggestions

From `config.py` values, assuming PF ≈ 1 for transformer loading. Recomputed in code at M3/M5.

| Quantity | Peak | Idle |
|---|---|---|
| IT servers | 19,448 W | 3,785.6 W |
| + 6 switches + 6 rack PDUs | 744 W + 30 W | 744 W + 30 W |
| Transformer load / loss (C-4) | 67.4 % / 445.5 W | 15.2 % / 112.4 W |
| UPS output (load fraction) | 20,667.5 W (68.9 %) | 4,672.0 W (15.6 %) |
| Battery DC at peak (η = 96.0 %, η_inv = √η = 0.980) | about 21,094 W | |
| CRAH capacity, 1.25 × peak heat | 25,834 W | |

### 11.3 Findings from the arithmetic (reported, not adjusted)

- **Pack size by power (B-4):** at the 15 % SoC floor the MJ1 rest voltage is 3.316 V. At 10 A and
  R0 = 40 mΩ the terminal voltage is 2.916 V, so N_P ≥ 21,094 / (128 × 10 × 2.916) = 5.65 → **6
  parallel strings (128S6P)**.
- **The power-sized pack lasts much longer than 10 min.** 128S6P stores 9.77 kWh nominal, and
  8.31 kWh above the 15 % floor. At peak that is roughly **24 min**, not 10. The cell's current
  limit, not the ride-through target, sets the size. `RIDE_THROUGH_S` therefore becomes a minimum
  that the pack must meet, and the real runtime is reported as a result. The 2 h outage still
  outlasts it.
- **The idle UPS load is 15.6 %** once switches, PDUs and transformer loss are included (SIZING
  said 12.6 % for servers only). It is still below the 25 % datasheet point (M2-b).

### 11.4 Claude Code's source search (2026-11-04), after Troy said "you may"

| Item | What Claude Code found and read | Effect on §11.1 |
|---|---|---|
| C-8b CRAH fan power | **Trane, "Precision Cooling, Chilled Water Perimeter Mounted", AH-SLB024-EN, 04/24/2020** (vendor PDF on trane.com, read p. 2). Model TR-COS-060-CW-( )-EC: net sensible **25.1 kW** (85.5 MBH) at 85 °F DB / 65.9 °F WB return, 45 °F EWT, high flow (10 °F ΔTw), "Includes motor heat @ rated ft3/min & esp"; **2700 ft³/min** at 0.5 inH2O esp; backward-curved EC blower, **nominal motor power 3.6 hp**. Model 096-CW: 39.6 kW, 4800 ft³/min, 4.1 hp. | New suggestion below. |
| C-8a CRAH ΔT | From the same Trane row: 2700 ft³/min = 1.274 m³/s, so 25.1 kW implies an air ΔT of **16.25 K** at rated conditions. The trade rule (SZ#33) was 20 °F = 11.1 K. | Replace the trade ΔT with the datasheet's airflow. |
| C-8c coast-down τ | Erden (2013) PDF: core.ac.uk and surface.syr.edu both return **403** to Claude Code. A related ITU paper covers **chilled-water interruption**, not fan power loss, so it fits D20 only partly. | Troy downloads the PDF (as with Eaton). Until then, fallback stays. |
| C-4 transformer test PF | **10 CFR 431 Subpart K, Appendix A §5** (Cornell LII text, read): η = 100 · P_os / (P_os + P_ts), with P_os = P_or · L, where P_or is "the rated transformer apparent power (name plate)". Efficiency is computed on **apparent** power, so kVA is treated as W, which is the same as unity PF. Also §2.2: load loss referenced to 75 °C for dry-type. | Confirms the §11.2 arithmetic (189.2 W loss at 35 %). |
| C-3 switch PF | Only **reseller** pages (e.g. CDW) say the 7050X3 PSUs (PWR-511-AC) are 80 PLUS Platinum. No Arista document found. The earlier PWR-501AC-R lead is tied to a different switch (7050CX3-32S). | 0.95 stays an ASSUMPTION; the reseller claim is noted as secondary support only. |

**New suggestion for the CRAH (replaces C-8a, C-8b and the 1.25 margin):**
- Model the CRAH on **Trane TR-COS-060-CW-EC**: 25.1 kW sensible, 1.274 m³/s rated airflow, fan
  motor 3.6 hp (2,685 W).
- The room's peak heat (20,667 W, §11.2) is 82 % of 25.1 kW, a margin of **1.21**. This **replaces
  the assumed 1.25 margin** with a real catalogue size, so one assumption goes away.
  The 096 model (39.6 kW) would give a margin of 1.92, much more oversized.
- Fan power at other airflows follows the affinity law, power ∝ flow³ (SZ#34).
- **Limits to state:** "nominal motor power" is a motor rating, not measured input power at the
  rated point, so fan power is likely **overstated** (simulated PUE slightly pessimistic). The
  capacity is at an 85 °F (29.4 °C) return-air rating point; other return temperatures differ. No
  supply voltage is printed in this brochure. Vendor document, not committed.

### 11.5 Erden (2013) read in full (2026-11-04)

Erden, H. S. (2013), *Experimental and Analytical Investigation of the Transient Thermal Response
of Air Cooled Data Centers*, PhD dissertation, Syracuse University (SZ#36). Troy downloaded the
PDF; Claude Code read all pages. © Erden 2013, All Rights Reserved: values are cited, the PDF is not
committed.

**What it measures (lab room 44.6 m², two 100 kW CRAHs, 12 simulated servers):**

| Event | Result | Page | Fits our D20 case? |
|---|---|---|---|
| Chilled water cut, **fans still running** | CRAH coil time constant about **70 s** (bulk metal plus trapped water) | p. 48 | **No.** Our CRAH loses power, so its fans stop and no air crosses the coil. |
| Chilled water restored | about 15 s (Shields 2009: 20 s) | p. 48, p. 6 | No |
| CRAH switch-over (one off, one on) | Room airflow recovers in **about 30 s** (fan ramp up/down); chilled-water valve responds after about 85 s | p. 59 | **Partly.** It is the only measured fan spin timescale. |
| CRAH fan failure (no airflow), 34.5 kW | Server inlet rises **8 °C in about 90 s**; his model treats the airflow loss as immediate | p. 63, App. E | Same kind of event (no cooling airflow). A cross-check for later, **not a target to tune to**. |
| Room air time constant | about 40–45 s | p. 54 | Thermal model context (D12, Troy) |
| Simulated server | time constant 12–15 min, thermal capacitance about 95 kJ/K; IBM BladeCenter about 5 min | pp. 75–77, p. 31 | Thermal model context (D12). Lab hardware, not the R6715. |

**Findings (reported, nothing adjusted):**
- **No source gives a CRAH heat-removal decay after power loss.** The 70 s value is for a
  different event (fans running). Using it would misapply the source.
- **The 60 s fallback in §11.1 has no support** and should be dropped.
- Physically, when the fans stop, airflow and coil heat transfer stop together, so the decay is set
  by fan spin-down. Erden's only fan timescale is the about 30 s flow change at a switch-over, and
  his own model uses an immediate loss.
- Khankari (2010), cited on p. 13: with CRAHs not on UPS, more than 90 % of heat during the cooling
  loss goes into room air and rack enclosures. That supports D20's setup and points to room thermal
  mass as the main factor (Troy's D12 model), not the CRAH decay.

**Revised suggestion for C-8c (replaces 60 s):**
- **τ = 10 s**, an ASSUMPTION derived from Erden's about 30 s airflow change (about 3τ to near zero).
- Report every outage run also at **τ = 0** (Erden's own modelling choice) and **τ = 30 s**, so the
  result's sensitivity to this unsourced number is visible.
- Possible later cross-check: Erden's 8 °C in about 90 s (34.5 kW in 44.6 m²). Different room and
  load, so it is a sanity check only, never a calibration target.

### 11.6 Troy's answer (2026-11-04)

- **All §11 suggestions approved**, with the revisions in §11.4 (Trane CRAH replaces the 1.25 margin
  and the trade ΔT) and §11.5 (coast-down τ = 10 s, with 0 s and 30 s runs).
- All values are now in `config.py`. Unit conversions cite NIST SP 811 Appendix B.9 (checked).
- M2 `config.py` is complete. Thermal parameters remain Troy's (D12, `model/thermal.py`).
