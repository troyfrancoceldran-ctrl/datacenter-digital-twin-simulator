// Pure helpers for the replay page (W1). Software simulation display only: no physics here.
// Works in the browser (window.ReplayLib) and in Node's built-in test runner (module.exports).
(function (root) {
  "use strict";

  // "01:05" from seconds since 00:00 of the shown day.
  function clock(tS) {
    const m = Math.floor(tS / 60);
    return String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
  }

  // One rack's state at tick i: "shed" (by the controller), "capped", "off" (dropped because the
  // battery could not carry it) or "on".
  function rackState(series, tag, i) {
    if (series["rack:" + tag + ":shed"][i]) return "shed";
    if (series["rack:" + tag + ":cap_w"][i] > 0) return "capped";
    if (series["rack:" + tag + ":p_served_w"][i] === 0 && series["rack:" + tag + ":p_demand_w"][i] > 0) {
      return "off";
    }
    return "on";
  }

  // Energy totals from tick 0 to tick i inclusive, kWh, and simulated PUE over grid-up ticks
  // (same definition as output/metrics.py: (utility + cooling) / IT served, grid up only).
  function energySoFar(series, i, dtS) {
    const k = dtS / 3.6e6;
    let it = 0, utility = 0, cooling = 0, itUp = 0, facilityUp = 0;
    for (let j = 0; j <= i; j++) {
      it += series.p_it_served_w[j] * k;
      utility += series.p_grid_w[j] * k;
      cooling += series.p_cooling_w[j] * k;
      if (series.grid_available[j]) {
        itUp += series.p_it_served_w[j] * k;
        facilityUp += (series.p_grid_w[j] + series.p_cooling_w[j]) * k;
      }
    }
    return { itKwh: it, utilityKwh: utility, coolingKwh: cooling, pue: itUp > 0 ? facilityUp / itUp : null };
  }

  // Number with a fixed count of decimals, or an en dash when missing.
  function fmt(v, decimals) {
    return v === null || v === undefined || Number.isNaN(v) ? "–" : Number(v).toFixed(decimals);
  }

  // p50 and p95 of tick start lateness, seconds (nearest-rank); nulls when there is no data.
  function timingStats(values) {
    if (!values.length) return { p50: null, p95: null };
    const v = [...values].sort((a, b) => a - b);
    const at = (q) => v[Math.min(v.length - 1, Math.ceil((q / 100) * v.length) - 1)];
    return { p50: at(50), p95: at(95) };
  }

  const api = { clock, rackState, energySoFar, fmt, timingStats };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.ReplayLib = api;
})(typeof window !== "undefined" ? window : globalThis);
