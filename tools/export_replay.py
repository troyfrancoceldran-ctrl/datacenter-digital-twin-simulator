"""Export the W1 showcase run for the replay web page. Software simulation only.

Runs one scenario with everything on (UPS + battery, Troy's EKF on the Eaton-based monitor,
early shedding, CRAH with Troy's controller, two-node room), one day of warm-up, then writes
day 2 from 00:00 to 03:00 to web/data/run.js as `window.REPLAY = {...};`. A .js file (not .json)
lets index.html open straight from disk, with no web server.

- Grid lost 00:30-01:30 on day 2, so the page shows shedding, the battery, the room warming and
  the racks coming back one step at a time.
- Columnar: one array per field. Floats are rounded to 4 decimals for size; the page only
  displays them. Full-precision runs live under results/.
- `sources`: the provenance tag line (SOURCE / ASSUMPTION / DERIVED) of the config constants the
  page shows on hover, read from config.py's comments.

Usage:
    .venv/bin/python tools/export_replay.py
"""

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config as c  # noqa: E402
import scenarios  # noqa: E402
import schema  # noqa: E402
from output.sinks import ListSink  # noqa: E402

DAY_S = 24 * c.SECONDS_PER_HOUR
DT_S = 10.0
START_S, END_S = DAY_S, DAY_S + 3 * c.SECONDS_PER_HOUR
OUTAGE = (DAY_S + 30 * c.SECONDS_PER_MINUTE, DAY_S + 90 * c.SECONDS_PER_MINUTE)
TAGS = tuple(r[0] for r in c.RACKS)
FIELDS = (
    "grid_available", "p_grid_w", "q_grid_var", "q_svc_var", "p_ups_out_w", "p_ups_loss_w",
    "p_batt_charge_w",
    "p_batt_discharge_w", "batt_soc_frac", "batt_soc_est_frac", "p_xfmr_loss_w", "p_pdu_loss_w",
    "i_pri_a_a", "i_pri_b_a", "i_pri_c_a", "i_line_a_a", "i_line_b_a", "i_line_c_a",
    "i_imbalance_frac", "p_it_demand_w", "p_it_served_w", "p_shed_w", "p_unserved_w",
    "cooling_setpoint_c", "q_removed_w", "p_cooling_w", "inlet_c", "return_c",
    *schema.rack_keys(TAGS, ("p_demand_w", "p_served_w", "shed", "cap_w")),
)  # fmt: skip
SOURCED = (
    "UPS_RATED_W", "CRAH_SENSIBLE_CAPACITY_W", "BATT_SOC_MIN_FRAC", "INLET_RECOMMENDED_MIN_C",
    "INLET_RECOMMENDED_MAX_C", "INLET_ALLOWABLE_MAX_C", "COOLING_TARGET_INLET_C",
    "SHED_AUX_SOC_FRAC", "CAP_NONCRIT_SOC_FRAC", "SHED_NONCRIT_SOC_FRAC", "V_LL_UTILITY_V",
)  # fmt: skip


def config_sources(names: tuple[str, ...]) -> dict[str, str]:
    """The comment block directly above each constant in config.py, joined into one line."""
    text = (ROOT / "config.py").read_text()
    lines = text.splitlines()
    out: dict[str, str] = {}
    for node in ast.parse(text).body:
        target = node.target if isinstance(node, ast.AnnAssign) else None
        if isinstance(target, ast.Name) and target.id in names:
            block: list[str] = []
            i = node.lineno - 2
            while i >= 0 and lines[i].lstrip().startswith("#"):
                block.insert(0, lines[i].strip().lstrip("#").strip())
                i -= 1
            out[target.id] = " ".join(block)
    missing = set(names) - set(out)
    if missing:
        raise KeyError(f"no config comment for {sorted(missing)}")
    return out


def _round(v: object) -> object:
    return round(v, 4) if isinstance(v, float) else v


def build(start_s: float = START_S, end_s: float = END_S, dt_s: float = DT_S) -> dict:
    sc = scenarios.build_m5_room(
        outages=(OUTAGE,),
        estimator=(scenarios.monitor_noise(), scenarios.ekf_tuning()),
        shedding=True,
        cooling=True,
        controller=True,
        with_svc=True,
    )
    sink = ListSink()
    scenarios.run(sc, c.MASTER_SEED, dt_s, end_s, sink)
    recs = [r for r in sink.records if r["t_s"] >= start_s]
    return {
        "label": "SIMULATION ONLY - not a real data center or real telemetry",
        "scenario": (
            "m5_room + EKF + shedding + cooling + Troy's controller + SVC; grid out 00:30-01:30"
        ),
        "seed": c.MASTER_SEED,
        "dt_s": dt_s,
        "t_s": [r["t_s"] - start_s for r in recs],
        "series": {k: [_round(r[k]) for r in recs] for k in FIELDS},
        "racks": [{"tag": t, "branch": b, "tier": tier} for t, b, tier, _ in c.RACKS],
        "limits": {
            "ups_rated_w": c.UPS_RATED_W,
            "soc_floor": c.BATT_SOC_MIN_FRAC,
            "inlet_min_c": c.INLET_RECOMMENDED_MIN_C,
            "inlet_max_c": c.INLET_RECOMMENDED_MAX_C,
            "inlet_allowable_max_c": c.INLET_ALLOWABLE_MAX_C,
            "v_ll_utility_v": c.V_LL_UTILITY_V,
        },
        "sources": config_sources(SOURCED),
    }


def main() -> None:
    data = build()
    out = ROOT / "web" / "data" / "run.js"
    out.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(data, separators=(",", ":"), allow_nan=False)
    out.write_text(f"window.REPLAY = {body};\n", encoding="utf-8")
    print(f"SIMULATION ONLY. wrote {out.relative_to(ROOT)}: {len(data['t_s'])} ticks, "
          f"{out.stat().st_size / 1e6:.1f} MB")  # fmt: skip


if __name__ == "__main__":
    main()
