"""Checks on the derived OCV table (data/ocv). Standard library only; no SciPy needed."""

import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "ocv"
CSV_PATH = DATA / "nmc_mj1_c25_rest_25c.csv"


def _branches() -> dict[str, list[tuple[float, float]]]:
    out: dict[str, list[tuple[float, float]]] = {}
    with CSV_PATH.open(newline="") as f:
        for row in csv.DictReader(f):
            point = (float(row["soc_percent"]), float(row["rest_voltage_v"]))
            out.setdefault(row["branch"], []).append(point)
    return {k: sorted(v) for k, v in out.items()}


def test_both_branches_present() -> None:
    assert set(_branches()) == {"discharge", "charge"}


def test_each_branch_strictly_increasing() -> None:
    # The EKF needs a monotonic OCV(SoC); a fold-back would make SoC unobservable.
    for name, points in _branches().items():
        volts = [v for _, v in points]
        assert all(b > a for a, b in zip(volts, volts[1:], strict=False)), name


def test_soc_within_0_to_100() -> None:
    for points in _branches().values():
        assert all(0.0 <= soc <= 100.0 for soc, _ in points)


def test_charge_rest_above_discharge_rest() -> None:
    # Hysteresis sign in this dataset (worksheet §9.2): at every shared SoC the
    # charge-branch rest voltage is higher. A sign flip would mean a column mix-up.
    branches = _branches()
    dis = dict(branches["discharge"])
    shared = [(soc, v) for soc, v in branches["charge"] if soc in dis]
    assert shared
    assert all(v > dis[soc] for soc, v in shared)


def test_attribution_present() -> None:
    text = (DATA / "ATTRIBUTION.md").read_text()
    assert "CC BY 4.0" in text
    assert "10.17632/y8nstxmdrg.1" in text
