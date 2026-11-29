"""W1 exporter: every field the page reads is there, aligned, and matches the simulation."""

import json

import pytest

import config as c
from tools import export_replay as ex

# a short window (day 2, 00:25-00:40) keeps the test fast; it still crosses the 00:30 outage
DATA = ex.build(start_s=ex.DAY_S + 1500.0, end_s=ex.DAY_S + 2400.0, dt_s=ex.DT_S)


def test_every_field_present_and_aligned() -> None:
    n = len(DATA["t_s"])
    assert n == round(900.0 / ex.DT_S)
    assert set(DATA["series"]) == set(ex.FIELDS)
    assert all(len(v) == n for v in DATA["series"].values())
    assert DATA["t_s"][0] == 0.0


def test_window_crosses_the_outage_and_says_simulation() -> None:
    grid = DATA["series"]["grid_available"]
    assert grid[0] is True and grid[-1] is False
    assert "SIMULATION" in DATA["label"]


def test_rounding_only_changes_the_fifth_decimal() -> None:
    soc = DATA["series"]["batt_soc_frac"]
    assert all(abs(v - round(v, 4)) < 1e-12 for v in soc)


def test_sources_are_the_config_tag_lines() -> None:
    src = ex.config_sources(("UPS_RATED_W", "BATT_SOC_MIN_FRAC"))
    assert src["UPS_RATED_W"].startswith("ASSUMPTION:")
    assert src["BATT_SOC_MIN_FRAC"].startswith("SOURCE:")
    with pytest.raises(KeyError):
        ex.config_sources(("NOT_A_CONSTANT",))


def test_json_is_strict_and_racks_match_config() -> None:
    json.dumps(DATA, allow_nan=False)
    assert [r["tag"] for r in DATA["racks"]] == [r[0] for r in c.RACKS]
