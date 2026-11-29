"""README figures from the committed raw results (M8, ADR 0004). SIMULATION ONLY.

Reads results/*/raw and writes PNGs to docs/images/. Needs matplotlib
(pip install -r requirements-tools.txt); the simulation itself does not.
Style: one y-axis per chart, at most three series, each line labelled directly (the palette's
orange and aqua sit below 3:1 contrast on white, so labels carry identity, not colour alone).

Reproduce:
    .venv/bin/python results/figures/make_figures.py
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import config as c  # noqa: E402

OUT = ROOT / "docs" / "images"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"  # dataviz reference palette, slots 1-3
INK, INK2, GRID, REF = "#191919", "#666666", "#e6e6e6", "#999999"
DAY_S = 86_400.0


def _load(rel: str) -> list[dict]:
    with (ROOT / "results" / rel).open() as f:
        return [json.loads(line) for line in f]


def _axes(title: str, ylabel: str, xlabel: str = "minutes after the grid fails"):  # type: ignore[no-untyped-def]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.set_title(title, color=INK, loc="left", fontsize=11)
    ax.set_xlabel(xlabel, color=INK2)
    ax.set_ylabel(ylabel, color=INK2)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(REF)
    ax.tick_params(colors=INK2)
    return fig, ax


def _line(ax, x, y, color: str, label: str, dy: float = 0.0, at: int = -1) -> None:  # type: ignore[no-untyped-def]
    """Draw a line and label it directly at index ``at`` (default: its last point)."""
    ax.plot(x, y, color=color, linewidth=2, label=label, solid_capstyle="round")
    if not label:  # a single series needs no label: the title names it
        return
    ax.annotate(label, (x[at], y[at]), xytext=(6, dy), textcoords="offset points",
                color=INK, fontsize=9, va="center")  # fmt: skip


def _ref(ax, y: float, text: str) -> None:  # type: ignore[no-untyped-def]
    ax.axhline(y, color=REF, linewidth=1, linestyle=(0, (4, 3)))
    ax.annotate(text, (0, y), xytext=(4, 4), textcoords="offset points", color=INK2, fontsize=8,
                xycoords=("axes fraction", "data"))  # fmt: skip


def _save(fig, name: str) -> None:  # type: ignore[no-untyped-def]
    fig.tight_layout()
    fig.savefig(OUT / name, facecolor="white")
    plt.close(fig)
    print(f"wrote docs/images/{name}")


def m5_outage() -> None:
    recs = _load("m5_outage/raw/outage_dt10s.jsonl")
    t0 = c.OUTAGE_START_S
    x = [(r["t_s"] - t0) / 60 for r in recs]
    fig, ax = _axes(
        "Battery charge during a grid outage, no shedding (simulation)", "battery charge, %"
    )
    _line(ax, x, [100 * r["batt_soc_frac"] for r in recs], BLUE, "")
    _ref(ax, 100 * c.BATT_SOC_MIN_FRAC, "15 % floor: every rack goes off")
    ax.set_xlim(left=x[0])
    _save(fig, "m5_outage_battery.png")


def m5b_estimate() -> None:
    recs = _load("m5b_ekf/raw/ekf_seed1_dt10s_r0x2.jsonl")
    t0 = c.OUTAGE_START_S
    x = [(r["t_s"] - t0) / 60 for r in recs]
    fig, ax = _axes(
        "Estimated vs true battery charge, battery resistance x2 (simulation)", "battery charge, %"
    )
    mid = next(i for i, t in enumerate(x) if t >= 30)  # label where the two lines are apart
    _line(ax, x, [100 * r["batt_soc_frac"] for r in recs], BLUE, "true", dy=8, at=mid)
    _line(ax, x, [100 * r["batt_soc_est_frac"] for r in recs], ORANGE, "estimate", dy=-8, at=mid)
    ax.legend(frameon=False, loc="upper right", labelcolor=INK)
    ax.set_xlim(left=x[0])
    _save(fig, "m5b_estimate_r0x2.png")


def m5c_shedding() -> None:
    crit = [r[0] for r in c.RACKS if r[2] == "CRITICAL"]
    t0 = c.OUTAGE_START_S
    fig, ax = _axes(
        "IT power served to the critical racks (simulation)", "critical racks served, kW"
    )
    for rel, color, label, dy in (
        ("m5c_shedding/raw/no_shedding_seed1_r0x1.jsonl", BLUE, "no shedding", -40),
        ("m5c_shedding/raw/true_soc_seed1_r0x1.jsonl", ORANGE, "early shedding", -70),
    ):
        recs = [r for r in _load(rel) if r["t_s"] < c.OUTAGE_END_S]
        x = [(r["t_s"] - t0) / 60 for r in recs]
        y = [sum(r[f"rack:{t}:p_served_w"] for t in crit) / 1000 for r in recs]
        last_on = max(i for i, v in enumerate(y) if v > 0)  # label where the racks go off
        _line(ax, x, y, color, f"{label}: off at {x[last_on + 1]:.0f} min", dy, at=last_on)
    ax.legend(frameon=False, loc="lower left", labelcolor=INK)
    ax.set_ylim(bottom=0)
    _save(fig, "m5c_critical_served.png")


def m6_room() -> None:
    recs = _load("m6_room_outage/raw/room_dt1s_tau10s.jsonl")
    t0 = DAY_S + c.OUTAGE_START_S
    recs = [r for r in recs if r["t_s"] >= t0 - 300]
    x = [(r["t_s"] - t0) / 60 for r in recs]
    fig, ax = _axes("Rack inlet temperature after the cooling fails (simulation)", "rack inlet, °C")
    _line(ax, x, [r["inlet_c"] for r in recs], BLUE, "")
    _ref(ax, c.INLET_RECOMMENDED_MAX_C, "27 °C ASHRAE recommended max")
    _ref(ax, c.INLET_ALLOWABLE_MAX_C, "32 °C ASHRAE allowable max")
    _save(fig, "m6_room_inlet.png")


def m7_day() -> None:
    fig, ax = _axes("Rack inlet over one day (simulation)", "rack inlet, °C", "hour of day")
    for rel, color, label, dy in (
        ("m7_controller/raw/day2_fixed_dt60s.jsonl", BLUE, "fixed setpoint", 0),
        ("m7_controller/raw/day2_ctl_dt60s.jsonl", ORANGE, "Troy's controller", 0),
    ):
        recs = _load(rel)
        _line(ax, [(r["t_s"] - DAY_S) / 3600 for r in recs], [r["inlet_c"] for r in recs],
              color, label, dy)  # fmt: skip
    _ref(ax, c.INLET_RECOMMENDED_MAX_C, "27 °C recommended max")
    _ref(ax, c.INLET_RECOMMENDED_MIN_C, "18 °C recommended min")
    ax.legend(frameon=False, loc="lower right", labelcolor=INK)
    ax.set_xlim(0, 24)
    _save(fig, "m7_inlet_day.png")


def m7_outage() -> None:
    fig, ax = _axes("Rack inlet after the cooling fails: controller vs fixed (simulation)",
                    "rack inlet, °C")  # fmt: skip
    t0 = DAY_S + c.OUTAGE_START_S
    for rel, color, label, dy in (
        ("m7_controller/raw/outage_fixed_dt10s.jsonl", BLUE, "fixed setpoint", -6),
        ("m7_controller/raw/outage_ctl_dt10s.jsonl", ORANGE, "Troy's controller", 6),
    ):
        recs = _load(rel)
        _line(ax, [(r["t_s"] - t0) / 60 for r in recs], [r["inlet_c"] for r in recs],
              color, label, dy)  # fmt: skip
    _ref(ax, c.INLET_ALLOWABLE_MAX_C, "32 °C ASHRAE allowable max")
    ax.legend(frameon=False, loc="upper left", labelcolor=INK)
    _save(fig, "m7_inlet_outage.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (m5_outage, m5b_estimate, m5c_shedding, m6_room, m7_day, m7_outage):
        f()


if __name__ == "__main__":
    main()
