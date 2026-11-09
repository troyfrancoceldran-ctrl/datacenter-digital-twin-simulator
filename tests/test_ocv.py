"""OCV table (SPEC §4.4, D25): measured points on both branches and the borrow rule."""

import csv
from pathlib import Path

import pytest

import config as c
import scenarios
from assets.ocv import OcvTable

ROOT = Path(__file__).resolve().parent.parent


def _rows() -> list[tuple[str, float, float]]:
    with (ROOT / c.OCV_TABLE_PATH).open() as f:
        return [
            (r["branch"], float(r["soc_percent"]) / 100, float(r["rest_voltage_v"]))
            for r in csv.DictReader(f)
        ]


@pytest.fixture
def ocv() -> OcvTable:
    return scenarios.ocv_table()


def test_passes_through_every_measured_point(ocv: OcvTable) -> None:
    for branch, soc, v in _rows():
        assert ocv.ocv_v(branch, soc) == pytest.approx(v, abs=1e-12)


def test_both_branches_rise_with_soc(ocv: OcvTable) -> None:
    for branch in ("discharge", "charge"):
        v = [ocv.ocv_v(branch, k / 100) for k in range(15, 101)]
        assert all(b >= a for a, b in zip(v, v[1:], strict=False))


def test_borrow_rule_discharge_above_its_data_uses_charge_branch(ocv: OcvTable) -> None:
    top = max(s for b, s, _ in _rows() if b == "discharge")
    for soc in (top + 0.01, 0.95, 1.0):
        assert ocv.ocv_v("discharge", soc) == ocv.ocv_v("charge", soc)


def test_borrow_rule_charge_below_its_data_uses_discharge_branch(ocv: OcvTable) -> None:
    bottom = min(s for b, s, _ in _rows() if b == "charge")
    for soc in (0.0, bottom / 2):
        assert ocv.ocv_v("charge", soc) == ocv.ocv_v("discharge", soc)


@pytest.mark.parametrize("soc", [-0.01, 1.01, float("nan")])
def test_outside_zero_to_one_raises(ocv: OcvTable, soc: float) -> None:
    with pytest.raises(ValueError):
        ocv.ocv_v("discharge", soc)


def test_unknown_branch_raises(ocv: OcvTable) -> None:
    with pytest.raises(ValueError):
        ocv.ocv_v("rest", 0.5)
