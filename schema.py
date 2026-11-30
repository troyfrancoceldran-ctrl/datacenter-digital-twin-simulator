"""Record key names (SPEC §7) and SLD device tags (SPEC §2a) for this software simulation.

This is the one place key strings are spelled. The bus builds records from these helpers, and
tests read them from here, so nobody retypes a key name (INVARIANTS rule 2).

The schema is staged (SPEC §7, 2026-11-05): each milestone records only the keys of the assets it
wires in. ``full_v1_keys`` is the complete v1 list; INVARIANTS G4 checks that the keys an engine
declares are a subset of it.

New file; no lunar code. The lunar sim spells its keys inline in power_bus.py (ARCHITECTURE_EXTRACT
§2, step 5); keeping them here instead is a deliberate change.
"""

# --- SLD tags (SPEC §2a) -----------------------------------------------------------------------
SLD_GRID = "UTIL-1"
SLD_UPS = "UPS-1"
SLD_BATTERY = "BAT-1"
SLD_TRANSFORMER = "TX-1"
SLD_FLOOR_PDU = "PDU-1"
SLD_RPP = "RPP-1"
SLD_CRAH = "CRAH-1"
SLD_SVC = "SVC-1"
RACK_PDU_PREFIX = "RPDU-"  # RPDU-AB1 feeds RACK-AB1

BRANCHES: tuple[str, ...] = ("ab", "bc", "ca")
LINES: tuple[str, ...] = ("a", "b", "c")

_BRANCH_QUANTITIES = (("p", "w"), ("q", "var"), ("s", "va"), ("i", "a"))

# --- Key groups --------------------------------------------------------------------------------
TIME_KEYS: tuple[str, ...] = ("tick", "t_s")
GRID_KEYS: tuple[str, ...] = ("grid_available", "p_grid_w", "q_grid_var", "s_grid_va")
UPS_KEYS: tuple[str, ...] = (
    "p_ups_in_w",
    "p_ups_out_w",
    "p_ups_loss_w",
    "p_batt_charge_w",
    "p_batt_discharge_w",
    "p_batt_loss_w",
    "batt_energy_wh",
    "batt_soc_frac",
)
SVC_KEYS: tuple[str, ...] = ("q_svc_var",)  # W2 extra, optional
ESTIMATOR_KEYS: tuple[str, ...] = ("batt_soc_est_frac", "batt_soc_est_var")  # M5b, optional
XFMR_KEYS: tuple[str, ...] = ("p_xfmr_loss_w", *(f"i_pri_{x}_a" for x in LINES))
PDU_KEYS: tuple[str, ...] = (
    "p_pdu_loss_w",
    *(f"{q}_br_{b}_{u}" for b in BRANCHES for q, u in _BRANCH_QUANTITIES),
    *(f"i_line_{x}_a" for x in LINES),
    "i_neutral_a",
    "i_imbalance_frac",
)
TOTAL_KEYS: tuple[str, ...] = ("p_it_demand_w", "p_it_served_w", "p_shed_w", "p_unserved_w")
COOLING_KEYS: tuple[str, ...] = ("cooling_setpoint_c", "q_removed_w", "p_cooling_w")
THERMAL_KEYS: tuple[str, ...] = ("inlet_c", "return_c")

RACK_FIELDS_M3: tuple[str, ...] = (
    "u_frac",
    "p_demand_w",
    "p_served_w",
    "q_served_var",
    "p_psu_loss_w",
    "p_nameplate_w",
)
RACK_FIELDS_SHEDDING: tuple[str, ...] = ("shed", "cap_w")


def rack_key(tag: str, field: str) -> str:
    """Per-rack key, e.g. ``rack:RACK-AB1:p_served_w``."""
    return f"rack:{tag}:{field}"


def rack_keys(tags: tuple[str, ...], fields: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(rack_key(t, f) for t in tags for f in fields)


def full_v1_keys(rack_tags: tuple[str, ...]) -> tuple[str, ...]:
    """Every key SPEC §7 lists for v1 (Troy's thermal model may add more, declared by it)."""
    return (
        *TIME_KEYS,
        *GRID_KEYS,
        *UPS_KEYS,
        *XFMR_KEYS,
        *PDU_KEYS,
        *rack_keys(rack_tags, RACK_FIELDS_M3 + RACK_FIELDS_SHEDDING),
        *TOTAL_KEYS,
        *COOLING_KEYS,
        *THERMAL_KEYS,
    )
