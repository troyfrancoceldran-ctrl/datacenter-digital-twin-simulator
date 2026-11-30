"""Single source of truth for every constant in this software simulation (M2).

This is a simulation only. No value here describes a real facility, and nothing runs on hardware.

Provenance rule (CLAUDE.md, rule 1), enforced by tests/test_config_provenance.py:
every top-level constant has a comment block directly above it containing one tag:

- ``# SOURCE:``     where the value comes from (R#n = docs/REFERENCES.md row n,
                    SZ#n = docs/REFERENCES_SIZING.md row n, or a URL or data file).
- ``# ASSUMPTION:`` a one-line reason. Every assumption is also listed in README.md.
- ``# DERIVED:``    computed from other constants here, with no new number.

UNVERIFIED in a tag means the source could not be fully checked; the gap is in
docs/LIMITATIONS.md.

All M2 values are decided (docs/M2_CONFIG_WORKSHEET.md §10-§11). Thermal model parameters
belong to Troy's model/thermal.py (D12) and are not here.
"""

from typing import Final

# --- Units -------------------------------------------------------------------------------------

# SOURCE: BIPM, The International System of Units (SI Brochure), 9th ed. 2019, Table 8 (minute).
SECONDS_PER_MINUTE: Final[float] = 60.0

# SOURCE: BIPM, SI Brochure, 9th ed. 2019, Table 8 (hour).
SECONDS_PER_HOUR: Final[float] = 3600.0

# SOURCE: NIST SP 811, Appendix B.9: cubic foot per minute to m3/s, 4.719 474 E-04 (not marked
# exact; https://www.nist.gov/pml/special-publication-811, checked 2026-11-04).
M3_S_PER_CFM: Final[float] = 4.719474e-4

# SOURCE: NIST SP 811, Appendix B.9: horsepower (550 ft lbf/s) to watt, 7.456 999 E+02.
WATTS_PER_HP: Final[float] = 745.6999


# --- Time step, runs and seed ------------------------------------------------------------------

# ASSUMPTION: 1 s is far below any expected thermal time constant (SIZING step 7); a test will
# check DT_S <= tau_min / 10 once Troy's thermal parameters exist (D12). No source (SZ#53).
DT_S: Final[float] = 1.0

# ASSUMPTION: a 24 h normal day exercises a full utilisation cycle (SIZING step 7).
DAY_RUN_S: Final[float] = 24 * SECONDS_PER_HOUR

# ASSUMPTION: a 2 h outage run is long enough to drain the 10 min battery and show shedding,
# unserved load and the thermal excursion (SIZING step 7).
OUTAGE_RUN_S: Final[float] = 2 * SECONDS_PER_HOUR

# ASSUMPTION: 30 min of normal operation first, so the room starts the outage in steady state.
OUTAGE_START_S: Final[float] = 30 * SECONDS_PER_MINUTE

# DERIVED: the grid stays out until the end of the outage run, longer than the battery lasts.
OUTAGE_END_S: Final[float] = OUTAGE_RUN_S

# ASSUMPTION: any fixed integer; it only makes runs repeatable (SPEC §9). Results are reported
# across several seeds, never from this one alone.
MASTER_SEED: Final[int] = 1


# --- Grid and distribution voltages (D17, D19) -------------------------------------------------

# SOURCE: ANSI/NEMA C84.1-2020, "Electric Power Systems and Equipment, Voltage Ratings (60 Hz)"
# (R#6), title. US/Canada 60 Hz per D17.
GRID_FREQ_HZ: Final[float] = 60.0

# SOURCE: ANSI C84.1 Table 1 nominal system 480Y/277 V (R#6). Seen in the 2006 edition; the
# 2020 page is UNVERIFIED (docs/SOURCE_VERIFICATION_HANDOFF.md, R#6).
V_LL_UTILITY_V: Final[float] = 480.0

# SOURCE: ANSI C84.1 Table 1, 480Y/277 V (R#6); 2020 page UNVERIFIED.
V_LN_UTILITY_V: Final[float] = 277.0

# SOURCE: ANSI C84.1 Table 1 nominal system 208Y/120 V (R#6); 2020 page UNVERIFIED.
V_LL_SECONDARY_V: Final[float] = 208.0

# SOURCE: ANSI C84.1 Table 1, 208Y/120 V (R#6); 2020 page UNVERIFIED.
V_LN_SECONDARY_V: Final[float] = 120.0


# --- ASHRAE class A1 rack inlet limits (R#26, worksheet §1.1) ----------------------------------
# Values are cited individually; the reference card may not be reproduced.

# SOURCE: ASHRAE TC 9.9 reference card, 2021 Equipment Thermal Guidelines, Table 2.1,
# "Recommended, A1 to A4" (R#26).
INLET_RECOMMENDED_MIN_C: Final[float] = 18.0

# SOURCE: ASHRAE reference card, Table 2.1, recommended (R#26).
INLET_RECOMMENDED_MAX_C: Final[float] = 27.0

# SOURCE: ASHRAE reference card, Table 2.1, allowable A1 (R#26).
INLET_ALLOWABLE_MIN_C: Final[float] = 15.0

# SOURCE: ASHRAE reference card, Table 2.1, allowable A1 (R#26).
INLET_ALLOWABLE_MAX_C: Final[float] = 32.0

# SOURCE: ASHRAE reference card, Table 2.1 note f: 20 degC in an hour (R#26). A temperature
# change within a period, not a rate of change.
INLET_MAX_CHANGE_1H_C: Final[float] = 20.0

# SOURCE: ASHRAE reference card, Table 2.1 note f: no more than 5 degC in any 15 min (R#26).
INLET_MAX_CHANGE_15MIN_C: Final[float] = 5.0


# --- Server: Dell PowerEdge R6715, SPECpower_ssj2008 result 20250729-01531 (R#19, SZ#1) --------
# https://www.spec.org/power_ssj2008/results/res2025q3/power_ssj2008-20250729-01531.txt
# Points are active idle, then 10 % ... 100 % target load.

# SOURCE: SPECpower_ssj2008 target load levels, result 20250729-01531 (R#19); 0.0 = active idle.
SERVER_LOAD_POINTS_FRAC: Final[tuple[float, ...]] = (
    0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0,
)  # fmt: skip

# SOURCE: result 20250729-01531, average active power at each load point (R#19, SZ#1;
# worksheet §6.1).
SERVER_P_WALL_W: Final[tuple[float, ...]] = (
    72.8, 142.0, 171.0, 198.0, 225.0, 251.0, 276.0, 303.0, 324.0, 349.0, 374.0,
)  # fmt: skip

# SOURCE: result 20250729-01531 -power.txt details report, average power factor (R#19;
# worksheet §6.1).
SERVER_PF: Final[tuple[float, ...]] = (
    0.871, 0.957, 0.970, 0.974, 0.977, 0.980, 0.983, 0.985, 0.987, 0.989, 0.991,
)  # fmt: skip

# ASSUMPTION: server reactive power is lagging (Q > 0); the result gives PF magnitude only (Q4).
SERVER_Q_LAGGING: Final[bool] = True

# SOURCE: result 20250729-01531, line 208 V / 60 Hz / 1 phase (SZ#1). Kept to state the limit.
SERVER_TEST_VOLTAGE_V: Final[float] = 208.0

# SOURCE: result 20250729-01531, minimum ambient 27.8 degC at all load levels (SZ#1).
# Kept to state the limit that fan power is baked in at this inlet.
SERVER_TEST_INLET_C: Final[float] = 27.8

# SOURCE: result 20250729-01531, "1 x 800W Titanium Efficiency" PSU (SZ#1).
PSU_RATED_W: Final[float] = 800.0

# ASSUMPTION: real servers usually run two PSUs sharing load (1+1); the benchmark used one
# (SPEC §4.2). Used for the reporting-only PSU split, never to change wall power.
PSU_COUNT_PER_SERVER: Final[int] = 2

# ASSUMPTION: one of the two PSUs is the redundant spare, so nameplate counts one PSU (SPEC §4.2).
PSU_REDUNDANT_SPARES: Final[int] = 1

# SOURCE: 80 PLUS Titanium, 230 V Internal Redundant table, load points (R#20;
# https://www.clearesult.com/80plus/taxonomy/term/10, worksheet §6.1).
PSU_EFF_LOAD_POINTS_FRAC: Final[tuple[float, ...]] = (0.10, 0.20, 0.50, 1.00)

# SOURCE: 80 PLUS Titanium, 230 V Internal Redundant: 90 / 94 / 96 / 91 % (R#20, worksheet §6.1).
PSU_EFF_FRAC: Final[tuple[float, ...]] = (0.90, 0.94, 0.96, 0.91)

# ASSUMPTION: below the 10 % point (idle is 4.6 % per PSU with 1+1) hold the 10 % efficiency;
# no lower data point exists. Affects only the reporting-only PSU loss split (worksheet §10.3).
PSU_EFF_HOLD_BELOW_FIRST_POINT: Final[bool] = True


# --- Top-of-rack switch (M2-f) -----------------------------------------------------------------

# SOURCE: Arista 7050X3 Series datasheet, 7050SX3-48YC8 typical power 124 W (SZ#28, SZ#29;
# worksheet §6.1). Held constant: switches have about 15 % dynamic range (Barroso 2007, SZ#41).
SWITCH_P_W: Final[float] = 124.0

# ASSUMPTION: switch power factor 0.95, the 80 PLUS Platinum PFC floor (R#20); the switch PSU's
# 80 PLUS level is only reseller-stated (C-3, worksheet §11.4). Small effect: 124 W per rack.
SWITCH_PF: Final[float] = 0.95


# --- Racks (SIZING steps 1-2, accepted by Troy) ------------------------------------------------

# ASSUMPTION: six racks, two per branch, unequal server counts so the room is mildly unbalanced
# and shedding changes the balance (docs/SIZING.md steps 1-2). Demonstration choice, no source.
# (SLD tag, branch, tier, servers)
RACKS: Final[tuple[tuple[str, str, str, int], ...]] = (
    ("RACK-AB1", "AB", "CRITICAL", 10),
    ("RACK-AB2", "AB", "NON_CRITICAL", 8),
    ("RACK-BC1", "BC", "CRITICAL", 10),
    ("RACK-BC2", "BC", "NON_CRITICAL", 8),
    ("RACK-CA1", "CA", "CRITICAL", 10),
    ("RACK-CA2", "CA", "AUXILIARY", 6),
)

# ASSUMPTION: one top-of-rack switch per rack (docs/SIZING.md step 1).
SWITCHES_PER_RACK: Final[int] = 1

# ASSUMPTION: tier priority order, highest first; no direct source (D3a, SPEC §6).
TIER_ORDER: Final[tuple[str, ...]] = ("CRITICAL", "NON_CRITICAL", "AUXILIARY")


# --- Rack PDU (M2-g) ---------------------------------------------------------------------------

# SOURCE: Schneider Electric (APC) FAQ FA156173, metered rack PDU "approx. 5 watts", fixed
# losses only (SZ#25; checked 2026-11-04).
RACK_PDU_FIXED_W: Final[float] = 5.0

# ASSUMPTION: rack PDU resistive (I^2 R) loss set to 0; no source found (SZ#27). A stated limit.
RACK_PDU_RESISTANCE_OHM: Final[float] = 0.0


# --- Floor PDU transformer (M2-e) --------------------------------------------------------------

# ASSUMPTION: 30 kVA, the next 10 CFR 431.196(a)(2) three-phase rating above the ~20.5 kVA room
# peak (M2-e). A sizing choice, not a nameplate.
XFMR_RATED_VA: Final[float] = 30_000.0

# SOURCE: 10 CFR 431.196(a)(2), three-phase low-voltage dry-type 30 kVA minimum efficiency
# 98.23 % (https://www.law.cornell.edu/cfr/text/10/431.196; worksheet §6.1).
XFMR_EFF_AT_REF_FRAC: Final[float] = 0.9823

# SOURCE: 10 CFR 431.196(a)(2): "All efficiency values are at 35 percent per-unit load".
XFMR_REF_LOAD_FRAC: Final[float] = 0.35

# ASSUMPTION: no-load loss is half the total loss at the DOE 35 % point (equal no-load and load
# loss), which reproduces 98.23 % exactly and adds no other number (C-4). DOE efficiency is on
# rated apparent power (10 CFR 431 Subpart K App. A §5), i.e. unity PF.
XFMR_NO_LOAD_SHARE_AT_REF: Final[float] = 0.5


# --- UPS (M2-a, M2-b, M2-c; curves pending) ----------------------------------------------------

# ASSUMPTION: 30 kW puts the peak IT load near 65 % of rating, inside the ~80 % loading advice of
# a vendor FAQ (SZ#7) (docs/SIZING.md step 4).
UPS_RATED_W: Final[float] = 30_000.0

# Eaton 93PS 8-40 kW Technical Specification (SZ#24), file name "...rev014-en.pdf", footer
# "Rev 016, Updated: 10.5.2019". Downloaded by Troy and read by Claude Code, 2026-11-04.
# 400 V-class unit used as a proxy for a US 480 V UPS (M2-a, docs/LIMITATIONS.md).

# SOURCE: Eaton 93PS spec (SZ#24), load points of the efficiency and input PF tables.
UPS_LOAD_POINTS_FRAC: Final[tuple[float, ...]] = (0.25, 0.50, 0.75, 1.00)

# SOURCE: Eaton 93PS spec (SZ#24) §5.3.2 r / 6.4.1.6, efficiency in double conversion, rated
# linear load, 30 kW column (15 kW power modules): 95.0 / 96.0 / 96.0 / 95.8 % at 25 / 50 / 75 /
# 100 % load. Held at the 25 % value below 25 % load (M2-b).
UPS_EFF_FRAC: Final[tuple[float, ...]] = (0.950, 0.960, 0.960, 0.958)

# SOURCE: Eaton 93PS spec (SZ#24) heat dissipation in double conversion, 30 kW column, at 25 / 50
# / 75 / 100 % load. Used only by a test that cross-checks the efficiency transcription.
UPS_HEAT_DISSIPATION_W: Final[tuple[float, ...]] = (395.0, 629.0, 945.0, 1320.0)

# SOURCE: Eaton 93PS spec (SZ#24) §5.2.2 d, input power factor, double conversion, 30 kW column:
# 1.00 at every load point (M2-c). Printed to two decimals, so the rectifier's grid-side Q rounds
# to 0 (docs/LIMITATIONS.md).
UPS_INPUT_PF: Final[tuple[float, ...]] = (1.00, 1.00, 1.00, 1.00)

# ASSUMPTION: rectifier and inverter share the UPS loss equally, eta_rect = eta_inv = eta**0.5;
# no datasheet gives the split (C-11). Needed for battery power in SPEC §5 step 4.
UPS_INVERTER_EFF_EXPONENT: Final[float] = 0.5

# SOURCE: Galaxy VS UL brochure 998-22339634, p. 12: "Charging power in % of output power at 0-40%
# load: 80%" and "at 100% load: 20%" (https://download.se.com/files?p_Doc_Ref=SPD_ACOS-BB6PDK_EN).
# Reading "% of output power" as % of rated output is UNVERIFIED; linear interpolation between
# 40 % and 100 % is a stated assumption (README). Load points below.
UPS_CHARGE_LOAD_POINTS_FRAC: Final[tuple[float, ...]] = (0.0, 0.40, 1.00)

# SOURCE: Galaxy VS UL brochure 998-22339634, p. 12, charging power 80 / 80 / 20 % at the load
# points above (C-12). The cell 1C limit (CELL_I_MAX_CHARGE_A) also applies; the lower one wins.
UPS_CHARGE_POWER_FRAC: Final[tuple[float, ...]] = (0.80, 0.80, 0.20)

# DERIVED: DC power the inverter draws at rated output (UPS_RATED_W / eta_inv at 100 % load, with
# the C-11 split). Troy's dispatch caps rectifier DC at this, so load plus recharge never asks the
# rectifier for more than full-load inverter power (Troy's choice, 2026-11-09).
UPS_DC_LIMIT_W: Final[float] = (
    UPS_RATED_W
    / UPS_EFF_FRAC[UPS_LOAD_POINTS_FRAC.index(max(UPS_LOAD_POINTS_FRAC))]
    ** UPS_INVERTER_EFF_EXPONENT
)


# --- Battery: synthetic pack of LG INR18650MJ1 NMC cells (D8a, B-1, B-4) -----------------------
# Cell values: LG Chem "Product Specification INR18650 MJ1 3500mAh", LRB-PS-CY3450_MJ1 Rev. 1,
# 2014-08-22 (https://files.batteryjunction.com/frontend/files/lg/datasheet/LG-MJ1-Datasheet.pdf),
# checked 2026-11-04.

# SOURCE: MJ1 specification §2.1, nominal capacity 3500 mAh.
CELL_CAPACITY_AH: Final[float] = 3.5

# SOURCE: MJ1 specification §2.2, nominal (average) voltage 3.635 V.
CELL_V_NOMINAL_V: Final[float] = 3.635

# SOURCE: MJ1 specification §2.3-2.4, charge voltage 4.2 V.
CELL_V_MAX_V: Final[float] = 4.2

# SOURCE: MJ1 specification §2.6, standard discharge end voltage 2.5 V.
CELL_V_CUTOFF_V: Final[float] = 2.5

# SOURCE: MJ1 specification §2.7, "Max. Discharge Current 10A" (not stated as continuous;
# docs/LIMITATIONS.md).
CELL_I_MAX_DISCHARGE_A: Final[float] = 10.0

# SOURCE: MJ1 specification §2.5, max charge current 1.0 C (3400 mA).
CELL_I_MAX_CHARGE_A: Final[float] = 3.4

# ASSUMPTION: 128 cells in series, the series count of a vendor UPS Li-ion cabinet (Eaton Samsung
# Gen 3, 128S, LMO cells; docs/REFERENCES_BATTERY_EKF_V2.md), chosen so the MJ1 pack sits inside
# the Galaxy VS range at nominal (465 V) and full charge (538 V) (C-5 option a). Synthetic pack.
BATT_N_SERIES: Final[int] = 128

# SOURCE: Schneider Electric, Galaxy VS UL brochure 998-22339634, p. 12, 480 V column: "Nominal
# battery voltage, UPS for external batteries 20-40 kW, 80 kW: 384-576 V DC"; battery type
# "VRLA, Li-ion" (https://download.se.com/files?p_Doc_Ref=SPD_ACOS-BB6PDK_EN; checked 2026-11-04).
UPS_BATT_NOMINAL_MIN_V: Final[float] = 384.0

# SOURCE: Galaxy VS UL brochure 998-22339634, p. 12, same row: upper end 576 V DC
# (https://download.se.com/files?p_Doc_Ref=SPD_ACOS-BB6PDK_EN).
UPS_BATT_NOMINAL_MAX_V: Final[float] = 576.0

# ASSUMPTION: coulombic efficiency on charge 0.999, near the ~99.9 % measured for NMC811 full cells
# (Jung et al. 2017, doi:10.1149/2.0021707jes); not an MJ1 value. Energy loss comes from R0 (C-7).
BATT_COULOMBIC_EFF_CHARGE: Final[float] = 0.999

# ASSUMPTION: coulombic efficiency 1.0 on discharge, following Plett's convention (Plett 2004
# Part 2, §3.2); resistive loss is modelled through R0 instead (C-7).
BATT_COULOMBIC_EFF_DISCHARGE: Final[float] = 1.0

# ASSUMPTION: cell DC resistance 40 mOhm, taken from the MJ1 datasheet's AC impedance bound
# (<= 40 mOhm at 1 kHz, §4.2.1); no DC value found, real DC resistance is likely higher (C-6).
CELL_R0_OHM: Final[float] = 0.040

# ASSUMPTION: every battery result is also reported with R0 doubled, to show sensitivity to the
# unsourced resistance (C-6).
CELL_R0_SENSITIVITY_FACTORS: Final[tuple[float, ...]] = (1.0, 2.0)

# SOURCE: Fernando et al. (2023), Mendeley Data, doi:10.17632/y8nstxmdrg.1, CC BY 4.0;
# derived table, see data/ocv/ATTRIBUTION.md.
OCV_TABLE_PATH: Final[str] = "data/ocv/nmc_mj1_c25_rest_25c.csv"

# SOURCE: Tech Briefs, "VRLA vs. Li-ion batteries": "A Li-ion battery can be discharged down to
# 15 percent of its total capacity" (SZ#15, trade press; checked 2026-11-04).
BATT_SOC_MIN_FRAC: Final[float] = 0.15

# ASSUMPTION: the battery starts full, because an online UPS keeps its battery charged in normal
# use (D24). Starts on the charge branch of the OCV table.
BATT_INITIAL_SOC_FRAC: Final[float] = 1.0

# --- Battery monitor feeding the SoC estimator (M5b, D8d; Troy accepted 2026-11-29) -------------
# Eaton, "Battery Health Monitoring System" technical data sheet (SZ#57;
# https://www.eaton.com/content/dam/eaton/products/backup-power-ups-surge-it-power-distribution/backup-power-ups/technical-data-sheet-battery-health-monitoring-system.pdf).
# Read 2026-11-29. "Accuracy" there is a worst-case bound; the data sheet gives no noise figure.

# SOURCE: Eaton BHMS data sheet (SZ#57), string sensor 1DCEM (Hall effect): "Accuracy +/- 1% of
# full-scale".
BATT_MONITOR_CURRENT_ACCURACY_FRAC: Final[float] = 0.01

# ASSUMPTION: 100 A sensor, the smallest Eaton rating (50/100/.../500 A, SZ#57) above the pack's
# 60 A discharge limit (6 parallel cells x 10 A, computed in sizing.py).
BATT_MONITOR_CURRENT_RATING_A: Final[float] = 100.0

# ASSUMPTION: the full worst-case accuracy as a constant bias, sign positive (reads more discharge
# than true, so the estimate runs low: the cautious side).
BATT_MONITOR_CURRENT_BIAS_A: Final[float] = (
    BATT_MONITOR_CURRENT_ACCURACY_FRAC * BATT_MONITOR_CURRENT_RATING_A
)

# ASSUMPTION: random current noise with 3 sigma equal to the accuracy bound.
BATT_MONITOR_CURRENT_NOISE_A: Final[float] = BATT_MONITOR_CURRENT_BIAS_A / 3

# SOURCE: Eaton BHMS data sheet (SZ#57), 2 V block voltage sensor: "Relative Accuracy 0.1% of Full
# Scale Value". A lead-acid block sensor, used here for the Li-ion string (weak match, README).
BATT_MONITOR_VOLTAGE_ACCURACY_FRAC: Final[float] = 0.001

# ASSUMPTION: voltage noise with 3 sigma equal to 0.1 % of the pack's full-charge voltage
# (128 x 4.2 V); the block-sensor spec applied to the whole string.
BATT_MONITOR_VOLTAGE_NOISE_V: Final[float] = (
    BATT_MONITOR_VOLTAGE_ACCURACY_FRAC * BATT_N_SERIES * CELL_V_MAX_V / 3
)

# --- Troy's EKF tuning (M5b; accepted 2026-11-29) ---------------------------------------------
# No published universal Q/R exists for this filter (docs/REFERENCES_BATTERY_EKF_V2.md). Q and R
# are derived in scenarios.ekf_tuning() by the cited method (Rzepka et al. 2021, Energies 14(13)
# 3733, §3.2; Plett 2004 Part 2) from the monitor noise above; only these choices are new.

# ASSUMPTION: the filter is 5 % (1 sigma) unsure that the battery is full at the start (D24).
EKF_INITIAL_SD_FRAC: Final[float] = 0.05

# ASSUMPTION: q is derived for a 10 s step (the M5b run's step); the cited per-update variance
# scales with dt^2 while the filter's q scales with dt, so q is exact only at this step.
EKF_REFERENCE_DT_S: Final[float] = 10.0

# ASSUMPTION: the filter uses the discharge OCV branch, because outages discharge the battery and
# that is when the estimate matters (ekf.py trap 8: the mismatch is measured, not hidden).
EKF_BRANCH: Final[str] = "discharge"

# ASSUMPTION: 10 min of ride-through at peak IT load, inside the 5-15 min vendor and trade
# ranges (SZ#8-SZ#11); no standard (docs/SIZING.md step 5).
RIDE_THROUGH_S: Final[float] = 10 * SECONDS_PER_MINUTE


# --- Air and cooling ---------------------------------------------------------------------------

# SOURCE: Engineering ToolBox, air density 1.205 kg/m3 at 20 degC, 1 atm (SZ#38); ULA tables
# give 1.204 (SZ#39).
AIR_DENSITY_KG_M3: Final[float] = 1.205

# SOURCE: Engineering ToolBox, cp 1.006 kJ/kg K (SZ#38); 1.007 in ULA tables (SZ#39).
AIR_CP_J_PER_KG_K: Final[float] = 1006.0

# --- Room (M6 thermal model, Troy's D12) --------------------------------------------------------

# SOURCE: Rasmussen & Torell, "Data Center Projects: Establishing a Floor Plan", Schneider
# Electric (APC) White Paper 144: "dividing the room area by 28 sq ft / rack (2.6 sq meters /
# rack)" (SZ#54; http://viewer.media.bitpipe.com/979246117_954/1182534831_761/WP-144.pdf).
# Vendor rule of thumb; the paper says real rooms vary greatly. Read 2026-11-28.
ROOM_AREA_PER_RACK_M2: Final[float] = 2.6

# SOURCE: ANSI/TIA-942 computer room "Min clear height of 2.6m/8.5 ft", as summarised in
# DiMinico, "TIA-942 Datacenter Infrastructure Standard", IEEE 802.3 HSSG, Nov 2006 (SZ#55;
# https://www.ieee802.org/3/hssg/public/nov06/diminico_01_1106.pdf). A minimum, so the room
# volume is the smallest compliant one. Secondary summary; the standard itself was not read.
ROOM_CEILING_HEIGHT_M: Final[float] = 2.6

# DERIVED: room air heat capacity, J/K (racks x area x height x air density x cp). Air only; the
# server mass is separate below (Troy's D12, option A1, 2026-11-29). No wall mass.
ROOM_HEAT_CAPACITY_J_PER_K: Final[float] = (
    len(RACKS)
    * ROOM_AREA_PER_RACK_M2
    * ROOM_CEILING_HEIGHT_M
    * AIR_DENSITY_KG_M3
    * AIR_CP_J_PER_KG_K
)

# Server thermal mass (D12 option A1). Erden, "Experimental and Analytical Investigation of the
# Transient Thermal Response of Air Cooled Data Centers", PhD thesis, Syracuse University, 2013
# (SZ#56; https://surface.syr.edu/record/8177/files/Erden_syr_0659E_10633.pdf). Read 2026-11-29.

# SOURCE: Erden 2013 (SZ#56) Table 5-2: "Thermal Capacitance, Cs (J/K) 95,000" per simulated server
# chassis. The thesis itself calls it an "assumption based on material properties" (Ch. 4.4,
# not read here).
ERDEN_CHASSIS_HEAT_CAPACITY_J_PER_K: Final[float] = 95_000.0

# SOURCE: Erden 2013 (SZ#56) Tables 3-2 and 5-2: simulated servers R1C1-R3C4, four chassis per rack.
ERDEN_CHASSIS_PER_RACK: Final[int] = 4

# SOURCE: Erden 2013 (SZ#56) Table 5-2, time constants of the 12 simulated servers from the rack
# shutdown experiment, s (R1C1 ... R3C4 in order).
ERDEN_SERVER_TIME_CONSTANTS_S: Final[tuple[float, ...]] = (
    817.0, 887.0, 889.0, 930.0, 752.0, 729.0, 865.0, 821.0, 830.0, 838.0, 895.0, 879.0,
)  # fmt: skip

# ASSUMPTION: each of our racks has the thermal mass of one Erden test rack (4 chassis); our
# racks hold 6-10 servers of a different, newer model, so this is a scale choice, not a
# measurement (D12 option A1, Troy 2026-11-29).
SERVER_HEAT_CAPACITY_J_PER_K: Final[float] = (
    len(RACKS) * ERDEN_CHASSIS_PER_RACK * ERDEN_CHASSIS_HEAT_CAPACITY_J_PER_K
)

# DERIVED: mean measured server time constant, s.
SERVER_TIME_CONSTANT_S: Final[float] = sum(ERDEN_SERVER_TIME_CONSTANTS_S) / len(
    ERDEN_SERVER_TIME_CONSTANTS_S
)

# DERIVED: server-to-air thermal conductance G = C_s / tau, W/K.
SERVER_AIR_CONDUCTANCE_W_PER_K: Final[float] = SERVER_HEAT_CAPACITY_J_PER_K / SERVER_TIME_CONSTANT_S

# --- CRAH: Trane TR-COS-060-CW-( )-EC (worksheet §11.4)  ----------------
# Trane, "Precision Cooling, Chilled Water Perimeter Mounted", AH-SLB024-EN, 04/24/2020, p. 2
# (https://www.trane.com/content/dam/Trane/Commercial/global/products-systems/equipment/
# precisioncooling/AH-SLB024-EN_04242020.pdf). Vendor document, read 2026-11-04.

# SOURCE: Trane AH-SLB024-EN p. 2, TR-COS-060-CW: net sensible 25.1 kW (85.5 MBH) at 85 degF DB /
# 65.9 degF WB return, 45 degF entering water; includes motor heat.
CRAH_SENSIBLE_CAPACITY_W: Final[float] = 25_100.0

# SOURCE: Trane AH-SLB024-EN p. 2, TR-COS-060-CW: 2700 ft3/min at 0.5 inH2O external static.
CRAH_RATED_AIRFLOW_CFM: Final[float] = 2700.0

# DERIVED: rated airflow in m3/s.
CRAH_RATED_AIRFLOW_M3_S: Final[float] = CRAH_RATED_AIRFLOW_CFM * M3_S_PER_CFM

# SOURCE: Trane AH-SLB024-EN p. 2, TR-COS-060-CW: EC blower, nominal motor power 3.6 hp. A motor
# rating, not measured input power, so fan power is likely overstated (README limits).
CRAH_FAN_MOTOR_HP: Final[float] = 3.6

# DERIVED: fan motor power in W at rated airflow.
CRAH_FAN_RATED_W: Final[float] = CRAH_FAN_MOTOR_HP * WATTS_PER_HP

# SOURCE: US DOE Motor Systems Tip Sheet #11, fan affinity law: power ~ (flow ratio)^3 (SZ#34).
FAN_POWER_EXPONENT: Final[float] = 3.0

# ASSUMPTION: heat-removal coast-down time constant 10 s after power loss, about a third of the
# ~30 s airflow change Erden (2013) measured at a CRAH switch-over (p. 59); no source gives a CRAH
# decay after power loss (D20, worksheet §11.5). Never tuned.
CRAH_COAST_TAU_S: Final[float] = 10.0

# ASSUMPTION: every outage result is also reported at tau = 0 s (Erden's own modelling choice) and
# 30 s, to show sensitivity to the unsourced coast-down (worksheet §11.5).
CRAH_COAST_TAU_SENSITIVITY_S: Final[tuple[float, ...]] = (0.0, 30.0)

# ASSUMPTION: no restart delay when power returns; v1 runs never restore the grid, so this has no
# effect on v1 results (C-8d).
CRAH_RESTART_DELAY_S: Final[float] = 0.0

# --- Cooling setpoint controller (M7, Troy's control/cooling.py; accepted 2026-11-29) -----------

# SOURCE: Van Geet & Sickinger (NREL), "Best Practices Guide for Energy-Efficient Data Center
# Design", U.S. DOE FEMP, July 2024 (SZ#58): keep intake air "as close to 80°F as possible ...
# a setpoint of 77°F to 79°F may be the most practical approach". 77 degF = 25 degC, the low end
# for margin below the 27 degC recommended maximum.
# https://www.energy.gov/sites/default/files/2024-07/best-practice-guide-data-center-design.pdf
COOLING_TARGET_INLET_C: Final[float] = 25.0

# SOURCE: Trane AH-SLB024-EN p. 2, TR-COS-060-CW rated at 45 degF entering water: supply air
# cannot be colder than the chilled water. 45 degF = 7.2 degC.
# https://www.trane.com/content/dam/Trane/Commercial/global/products-systems/equipment/precisioncooling/AH-SLB024-EN_04242020.pdf
COOLING_SETPOINT_MIN_C: Final[float] = 7.2

# ASSUMPTION: supply air never warmer than the inlet target (Troy, 2026-11-29).
COOLING_SETPOINT_MAX_C: Final[float] = COOLING_TARGET_INLET_C

# ASSUMPTION: gain 0.05 degC of setpoint per degC of inlet error per tick, chosen before measuring
# inside the range a scratch sweep found stable (0.02-1.0). Per tick: about 6x slower in real time
# at dt 60 s than at 10 s.
COOLING_GAIN_PER_TICK: Final[float] = 0.05

# --- Live page what-ifs (W2) --------------------------------------------------------------------

# ASSUMPTION: the live page may scale server load between 50 % and 150 % of the daily curve
# (Troy, 2026-11-30); a demonstration range, not a measured spread.
LIVE_LOAD_SCALE_MIN: Final[float] = 0.5

# ASSUMPTION: upper end of the same range (utilisation is still capped at 100 %).
LIVE_LOAD_SCALE_MAX: Final[float] = 1.5


# --- Shedding (D3a, SPEC §6), acting on estimated SoC (D8) -------------------------------------

# ASSUMPTION: shed AUXILIARY racks below 60 % SoC; thresholds spread over the usable window so each
# tier acts in the outage run. Demonstration choice, no source (SZ#46).
SHED_AUX_SOC_FRAC: Final[float] = 0.60

# ASSUMPTION: cap NON_CRITICAL racks below 45 % SoC (same reasoning, no source, SZ#46).
CAP_NONCRIT_SOC_FRAC: Final[float] = 0.45

# ASSUMPTION: shed NON_CRITICAL racks below 30 % SoC (same reasoning, no source, SZ#46).
SHED_NONCRIT_SOC_FRAC: Final[float] = 0.30

# ASSUMPTION: restore a tier only with the grid back and SoC 10 points above its threshold, so it
# does not chatter on and off (SPEC §6).
RESTORE_MARGIN_FRAC: Final[float] = 0.10

# ASSUMPTION: 30 s minimum between shed or restore actions, in seconds so results do not depend
# on the time step (SPEC §6).
SHED_DWELL_S: Final[float] = 30.0

# ASSUMPTION: capped NON_CRITICAL servers draw their measured power at the 50 % load point
# (251 W in SERVER_P_WALL_W), so the cap adds no invented power number (C-9d).
CAP_LOAD_POINT_FRAC: Final[float] = 0.5


# --- Utilisation profile (C-10) ----------------------------------------------------------------

# SOURCE: Barroso & Hoelzle (2007), IEEE Computer 40(12), Fig. 1: servers spend most time at
# 10-50 % utilisation (SZ#41). Lower bound of the daily curve.
UTIL_MIN_FRAC: Final[float] = 0.10

# SOURCE: Barroso & Hoelzle (2007), Fig. 1, upper end of the 10-50 % band (SZ#41).
UTIL_MAX_FRAC: Final[float] = 0.50

# ASSUMPTION: the daily low is at 02:00; synthetic shape, same for all racks, no noise in v1.
UTIL_MIN_HOUR: Final[float] = 2.0

# ASSUMPTION: the daily high is at 14:00, 12 h after the low, giving a smooth cosine day.
UTIL_MAX_HOUR: Final[float] = 14.0
