// Replay page (W1): plays back window.REPLAY (written by tools/export_replay.py).
// Display only: every number comes from the recorded simulation run (D23).
(function () {
  "use strict";
  const D = window.REPLAY;
  const S = D.series;
  const lib = window.ReplayLib;
  const n = D.t_s.length;
  const $ = (id) => document.getElementById(id);
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  $("scenario").textContent = `${D.label}. Scenario: ${D.scenario}. Seed ${D.seed}, ${D.dt_s} s step.`;
  const slider = $("slider");
  slider.max = String(n - 1);

  // Hover sources (D23): the config.py comment behind each limit shown.
  $("t-inlet").title = `ASHRAE limits: ${D.sources.INLET_RECOMMENDED_MAX_C}`;
  $("t-setpoint").title = `Controller target: ${D.sources.COOLING_TARGET_INLET_C}`;
  $("t-soc").title = `Floor: ${D.sources.BATT_SOC_MIN_FRAC}`;

  const updateSld = window.ReplaySld.build($("sld"), D);

  const rackLis = D.racks.map((r) => {
    const li = document.createElement("li");
    li.innerHTML = `<b>${r.tag}</b><span class="tier">${r.tier.replace("_", "-").toLowerCase()}</span> · <span class="st-text"></span>`;
    $("racks").appendChild(li);
    return li;
  });

  const PH = ["a", "b", "c"];
  const phaseMax = Math.max(...PH.flatMap((p) => S["i_line_" + p + "_a"]));
  const phaseEls = PH.map((p) => {
    const row = document.createElement("div");
    row.className = "phase";
    row.innerHTML = `<span>Line ${p.toUpperCase()}</span><div class="bar"><div class="fill"></div></div><span class="val"></span>`;
    $("phases").appendChild(row);
    return { fill: row.querySelector(".fill"), val: row.querySelector(".val") };
  });

  // --- charts (uPlot, ADR 0002) ---------------------------------------------------------------
  let idx = 0;
  const markerPlugin = {
    hooks: {
      draw: (u) => {
        const x = u.valToPos(D.t_s[idx], "x", true);
        const ctx = u.ctx;
        ctx.save();
        ctx.setLineDash([]);
        ctx.strokeStyle = css("--ink");
        ctx.lineWidth = 1.5 * devicePixelRatio;
        ctx.beginPath();
        ctx.moveTo(x, u.bbox.top);
        ctx.lineTo(x, u.bbox.top + u.bbox.height);
        ctx.stroke();
        ctx.restore();
      },
    },
  };
  const ref = (label, v) => ({ label, stroke: css("--ink-2"), width: 1, dash: [4, 3], values: () => v, points: { show: false } });
  const line = (label, color) => ({ label, stroke: color, width: 2, points: { show: false } });
  const kw = (k) => S[k].map((v) => v / 1000);
  const pct = (k) => S[k].map((v) => 100 * v);
  const flat = (v) => D.t_s.map(() => v);
  const axisX = { incrs: [900, 1800, 3600], values: (u, ticks) => ticks.map(lib.clock), stroke: css("--ink-2"), grid: { stroke: css("--grid") }, ticks: { stroke: css("--grid") } };
  const axisY = { stroke: css("--ink-2"), grid: { stroke: css("--grid") }, ticks: { stroke: css("--grid") } };

  const specs = [
    ["c-power", [line("IT served", css("--series-1")), line("Utility in", css("--series-2")), line("Battery out", css("--series-3"))],
      [kw("p_it_served_w"), kw("p_grid_w"), kw("p_batt_discharge_w")], 1],
    ["c-soc", [line("True", css("--series-1")), line("Estimate", css("--series-2")), ref("15 % floor", 100 * D.limits.soc_floor)],
      [pct("batt_soc_frac"), pct("batt_soc_est_frac"), flat(100 * D.limits.soc_floor)], 1],
    ["c-inlet", [line("Rack inlet", css("--series-1")), ref("27 °C recommended max", D.limits.inlet_max_c),
      ref("32 °C allowable max", D.limits.inlet_allowable_max_c)],
      [S.inlet_c, flat(D.limits.inlet_max_c), flat(D.limits.inlet_allowable_max_c)], 1],
  ];
  const charts = specs.map(([id, series, ys, dec]) => {
    const host = $(id);
    return new uPlot({
      width: host.clientWidth, height: 220, plugins: [markerPlugin],
      scales: { x: { time: false } }, axes: [axisX, axisY],
      series: [{ label: "Time", value: (u, v) => (v == null ? "–" : lib.clock(v)) },
        ...series.map((sr) => ({ ...sr, value: (u, v) => lib.fmt(v, dec) }))],
    }, [D.t_s, ...ys], host);
  });
  window.addEventListener("resize", () => charts.forEach((u, k) => u.setSize({ width: $(specs[k][0]).clientWidth, height: 220 })));

  // --- one frame ------------------------------------------------------------------------------
  function show(i) {
    idx = i;
    slider.value = String(i);
    $("clock").textContent = lib.clock(D.t_s[i]);
    $("t-grid").textContent = S.grid_available[i] ? "up" : "OUT";
    $("t-soc").textContent = `${lib.fmt(100 * S.batt_soc_frac[i], 1)} %`;
    $("t-est").textContent = `${lib.fmt(100 * S.batt_soc_est_frac[i], 1)} %`;
    $("t-inlet").textContent = `${lib.fmt(S.inlet_c[i], 1)} °C`;
    $("t-setpoint").textContent = S.grid_available[i] ? `${lib.fmt(S.cooling_setpoint_c[i], 1)} °C` : "CRAH off";
    $("t-it").textContent = `${lib.fmt(S.p_it_served_w[i] / 1000, 1)} kW`;
    updateSld(i);
    D.racks.forEach((r, k) => {
      const st = lib.rackState(S, r.tag, i);
      rackLis[k].className = st;
      rackLis[k].querySelector(".st-text").textContent = st;
    });
    PH.forEach((p, k) => {
      const v = S["i_line_" + p + "_a"][i];
      phaseEls[k].fill.style.width = `${phaseMax > 0 ? (100 * v) / phaseMax : 0}%`;
      phaseEls[k].val.textContent = `${lib.fmt(v, 1)} A`;
    });
    $("imbalance").textContent = `${lib.fmt(100 * S.i_imbalance_frac[i], 1)} %`;
    $("primary").textContent = PH.map((p) => lib.fmt(S["i_pri_" + p + "_a"][i], 1)).join(" / ") + " A";
    const e = lib.energySoFar(S, i, D.dt_s);
    $("e-it").textContent = `${lib.fmt(e.itKwh, 1)} kWh`;
    $("e-utility").textContent = `${lib.fmt(e.utilityKwh, 1)} kWh`;
    $("e-cooling").textContent = `${lib.fmt(e.coolingKwh, 1)} kWh`;
    $("e-pue").textContent = lib.fmt(e.pue, 2);
    charts.forEach((u) => u.redraw(false));
  }

  // --- playback -------------------------------------------------------------------------------
  let playing = false, last = 0, simT = 0;
  function frame(now) {
    if (!playing) return;
    simT += ((now - last) / 1000) * Number($("speed").value);
    last = now;
    const i = Math.min(n - 1, Math.floor(simT / D.dt_s));
    if (i !== idx) show(i);
    if (i >= n - 1) setPlaying(false);
    else requestAnimationFrame(frame);
  }
  function setPlaying(on) {
    playing = on;
    $("play").textContent = on ? "Pause" : "Play";
    $("play").setAttribute("aria-pressed", String(on));
    if (on) {
      if (idx >= n - 1) idx = 0;
      simT = idx * D.dt_s;
      last = performance.now();
      requestAnimationFrame(frame);
    }
  }
  $("play").addEventListener("click", () => setPlaying(!playing));
  slider.addEventListener("input", () => {
    show(Number(slider.value));
    simT = idx * D.dt_s;
  });
  show(0);
})();
