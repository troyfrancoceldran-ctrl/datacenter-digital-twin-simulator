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

Not here yet (open decisions, docs/M2_CONFIG_WORKSHEET.md §10):
switch PF, transformer loss split, cell resistance,
battery charge limit, CRAH airflow, fan power, coast-down and restart delay,
shed and restore thresholds, and the utilisation profile.
"""

from typing import Final

# --- Units -------------------------------------------------------------------------------------

# SOURCE: BIPM, The International System of Units (SI Brochure), 9th ed. 2019, Table 8 (minute).
SECONDS_PER_MINUTE: Final[float] = 60.0

# SOURCE: BIPM, SI Brochure, 9th ed. 2019, Table 8 (hour).
SECONDS_PER_HOUR: Final[float] = 3600.0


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


# --- Top-of-rack switch (M2-f) -----------------------------------------------------------------

# SOURCE: Arista 7050X3 Series datasheet, 7050SX3-48YC8 typical power 124 W (SZ#28, SZ#29;
# worksheet §6.1). Held constant: switches have about 15 % dynamic range (Barroso 2007, SZ#41).
SWITCH_P_W: Final[float] = 124.0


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

# SOURCE: Fernando et al. (2023), Mendeley Data, doi:10.17632/y8nstxmdrg.1, CC BY 4.0;
# derived table, see data/ocv/ATTRIBUTION.md.
OCV_TABLE_PATH: Final[str] = "data/ocv/nmc_mj1_c25_rest_25c.csv"

# SOURCE: Tech Briefs, "VRLA vs. Li-ion batteries": "A Li-ion battery can be discharged down to
# 15 percent of its total capacity" (SZ#15, trade press; checked 2026-11-04).
BATT_SOC_MIN_FRAC: Final[float] = 0.15

# ASSUMPTION: 10 min of ride-through at peak IT load, inside the 5-15 min vendor and trade
# ranges (SZ#8-SZ#11); no standard (docs/SIZING.md step 5).
RIDE_THROUGH_S: Final[float] = 10 * SECONDS_PER_MINUTE


# --- Air and cooling ---------------------------------------------------------------------------

# SOURCE: Engineering ToolBox, air density 1.205 kg/m3 at 20 degC, 1 atm (SZ#38); ULA tables
# give 1.204 (SZ#39).
AIR_DENSITY_KG_M3: Final[float] = 1.205

# SOURCE: Engineering ToolBox, cp 1.006 kJ/kg K (SZ#38); 1.007 in ULA tables (SZ#39).
AIR_CP_J_PER_KG_K: Final[float] = 1006.0

# ASSUMPTION: one CRAH sized at 1.25 x peak room heat, no N+1; no source for a margin (SZ#37,
# docs/SIZING.md step 6).
CRAH_CAPACITY_MARGIN: Final[float] = 1.25
