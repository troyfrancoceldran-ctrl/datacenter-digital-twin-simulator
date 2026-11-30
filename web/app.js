// Replay (W1) and live (W2) page. Display only: every number comes from the simulation (D23).
// Replay: plays back window.REPLAY (tools/export_replay.py). Live (/?live): data arrives from the
// local server (runtime/live_server.py) one tick at a time; what-ifs are POSTed to /control.
(function () {
  "use strict";
  const lib = window.ReplayLib;
  const $ = (id) => document.getElementById(id);
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const LIVE = new URLSearchParams(location.search).has("live");

  function start(D) {
    const S = D.series;
    const n = () => D.t_s.length;
    const slider = $("slider");
    $("scenario").textContent = LIVE
      ? `${D.label}. ${D.dt_s} s step at ${D.speed}× (${D.timing_label}).`
      : `${D.label}. Scenario: ${D.scenario}. Seed ${D.seed}, ${D.dt_s} s step.`;

    // Hover sources (D23): the config.py comment behind each limit shown.
    $("t-inlet").title = `ASHRAE limits: ${D.sources.INLET_RECOMMENDED_MAX_C}`;
    $("t-setpoint").title = `Controller target: ${D.sources.COOLING_TARGET_INLET_C}`;
    $("t-soc").title = `Floor: ${D.sources.BATT_SOC_MIN_FRAC}`;

    const updateSimple = window.ReplaySld.build($("sld"), D);
    const updateIec = window.ReplaySld.buildIec($("sld-iec"), D);
    const updateSld = (i) => { updateSimple(i); updateIec(i); };
    const setView = (iec) => {
      $("sld").hidden = iec;
      $("sld-iec").hidden = !iec;
      $("iec-note").hidden = !iec;
      $("view-simple").setAttribute("aria-pressed", String(!iec));
      $("view-iec").setAttribute("aria-pressed", String(iec));
      try { localStorage.setItem("sld-view", iec ? "iec" : "simple"); } catch (e) { /* view still works */ }
    };
    $("view-simple").addEventListener("click", () => setView(false));
    $("view-iec").addEventListener("click", () => setView(true));
    let saved = null;
    try { saved = localStorage.getItem("sld-view"); } catch (e) { /* private mode: default view */ }
    setView(saved === "iec");
    const rackLis = D.racks.map((r) => {
      const li = document.createElement("li");
      li.innerHTML = `<b>${r.tag}</b><span class="tier">${r.tier.replace("_", "-").toLowerCase()}</span> · <span class="st-text"></span>`;
      $("racks").appendChild(li);
      return li;
    });

    const PH = ["a", "b", "c"];
    let phaseMax = Math.max(0, ...PH.flatMap((p) => S["i_line_" + p + "_a"] || []));
    const phaseEls = PH.map((p) => {
      const row = document.createElement("div");
      row.className = "phase";
      row.innerHTML = `<span>Line ${p.toUpperCase()}</span><div class="bar"><div class="fill"></div></div><span class="val"></span>`;
      $("phases").appendChild(row);
      return { fill: row.querySelector(".fill"), val: row.querySelector(".val") };
    });

    // --- charts (uPlot, ADR 0002) -------------------------------------------------------------
    let idx = 0;
    const markerPlugin = {
      hooks: {
        draw: (u) => {
          if (!n()) return;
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
    const col = (k) => S[k] || [];
    const kw = (k) => () => col(k).map((v) => v / 1000);
    const pct = (k) => () => col(k).map((v) => 100 * v);
    const raw = (k) => () => col(k);
    const flat = (v) => () => D.t_s.map(() => v);
    const axisX = { incrs: [900, 1800, 3600], values: (u, ticks) => ticks.map(lib.clock), stroke: css("--ink-2"), grid: { stroke: css("--grid") }, ticks: { stroke: css("--grid") } };
    const axisY = { stroke: css("--ink-2"), grid: { stroke: css("--grid") }, ticks: { stroke: css("--grid") } };
    const specs = [
      ["c-power", [line("IT served", css("--series-1")), line("Utility in", css("--series-2")), line("Battery out", css("--series-3"))],
        [kw("p_it_served_w"), kw("p_grid_w"), kw("p_batt_discharge_w")]],
      ["c-soc", [line("True", css("--series-1")), line("Estimate", css("--series-2")), ref("15 % floor", 100 * D.limits.soc_floor)],
        [pct("batt_soc_frac"), pct("batt_soc_est_frac"), flat(100 * D.limits.soc_floor)]],
      ["c-inlet", [line("Rack inlet", css("--series-1")), ref("27 °C recommended max", D.limits.inlet_max_c),
        ref("32 °C allowable max", D.limits.inlet_allowable_max_c)],
        [raw("inlet_c"), flat(D.limits.inlet_max_c), flat(D.limits.inlet_allowable_max_c)]],
    ];
    const dataOf = (ys) => [D.t_s, ...ys.map((f) => f())];
    const charts = specs.map(([id, series, ys]) => {
      const host = $(id);
      return new uPlot({
        width: host.clientWidth, height: 220, plugins: [markerPlugin],
        scales: { x: { time: false } }, axes: [axisX, axisY],
        series: [{ label: "Time", value: (u, v) => (v == null ? "–" : lib.clock(v)) },
          ...series.map((sr) => ({ ...sr, value: (u, v) => lib.fmt(v, 1) }))],
      }, dataOf(ys), host);
    });
    window.addEventListener("resize", () => charts.forEach((u, k) => u.setSize({ width: $(specs[k][0]).clientWidth, height: 220 })));

    // --- one frame ----------------------------------------------------------------------------
    function show(i) {
      idx = i;
      slider.max = String(n() - 1);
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

    // Live: append one tick from the server and show it (the page always follows the newest tick).
    function append(rec) {
      for (const [k, v] of Object.entries(rec)) {
        if (k === "kind" || k === "t_s") continue;
        (S[k] = S[k] || []).push(v);
      }
      D.t_s.push(rec.t_s - D.start_t_s);
      phaseMax = Math.max(phaseMax, ...PH.map((p) => rec["i_line_" + p + "_a"]));
      if (!pending) {  // redraw at most once per frame, so a late page's backlog stays fast
        pending = true;
        requestAnimationFrame(() => {
          pending = false;
          charts.forEach((u, k) => u.setData(dataOf(specs[k][2])));
          show(n() - 1);
        });
      }
    }
    let pending = false;

    if (n()) show(0);
    return { show, append, n, idx: () => idx };
  }

  // --- replay ---------------------------------------------------------------------------------
  function replay() {
    const D = window.REPLAY;
    const app = start(D);
    const slider = $("slider");
    let playing = false, last = 0, simT = 0;
    function frame(now) {
      if (!playing) return;
      simT += ((now - last) / 1000) * Number($("speed").value);
      last = now;
      const i = Math.min(app.n() - 1, Math.floor(simT / D.dt_s));
      if (i !== app.idx()) app.show(i);
      if (i >= app.n() - 1) setPlaying(false);
      else requestAnimationFrame(frame);
    }
    function setPlaying(on) {
      playing = on;
      $("play").textContent = on ? "Pause" : "Play";
      $("play").setAttribute("aria-pressed", String(on));
      if (on) {
        if (app.idx() >= app.n() - 1) app.show(0);
        simT = app.idx() * D.dt_s;
        last = performance.now();
        requestAnimationFrame(frame);
      }
    }
    $("play").addEventListener("click", () => setPlaying(!playing));
    slider.addEventListener("input", () => {
      app.show(Number(slider.value));
      simT = app.idx() * D.dt_s;
    });
  }

  // --- live -----------------------------------------------------------------------------------
  async function live() {
    document.body.classList.add("live");
    document.title = "Data Center Live";
    $("title").textContent = "Data Center Digital Twin: live";
    $("subtitle").innerHTML = "A <strong>software simulation</strong> running now on this computer. No real data center, no real telemetry.";
    const meta = await (await fetch("/meta")).json();
    const app = start({ ...meta, series: {}, t_s: [] });
    const lateness = [];
    let overruns = 0, ticks = 0;
    const status = (text, bad) => {
      $("ctl-status").textContent = text;
      $("ctl-status").className = bad ? "bad" : "";
    };

    const es = new EventSource("/events");
    es.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.kind === "tick") app.append(msg);
      else if (msg.kind === "timing") {
        ticks += 1;
        if (msg.overrun) overruns += 1;
        if (msg.lateness_s != null) lateness.push(msg.lateness_s);
        const t = lib.timingStats(lateness);
        $("tm-p50").textContent = t.p50 == null ? "–" : `${lib.fmt(1000 * t.p50, 1)} ms`;
        $("tm-p95").textContent = t.p95 == null ? "–" : `${lib.fmt(1000 * t.p95, 1)} ms`;
        $("tm-over").textContent = `${overruns} of ${ticks}`;
      }
    };
    es.onerror = () => status("Connection to the local server lost (is it still running?).", true);

    async function send(cmd) {
      try {
        const r = await fetch("/control", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cmd) });
        const body = await r.json();
        if (r.ok) status(`Queued for the next tick: ${JSON.stringify(body.queued)}`, false);
        else status(`Rejected: ${body.error}`, true);
      } catch (e) {
        status(`Could not reach the local server: ${e}`, true);
      }
    }
    document.querySelectorAll("[data-grid]").forEach((b) => b.addEventListener("click", () => send({ type: "grid", state: b.dataset.grid })));
    $("sp-input").min = meta.limits.setpoint_min_c;
    $("sp-input").max = meta.limits.setpoint_max_c;
    $("sp-apply").addEventListener("click", () => send({ type: "setpoint", value_c: Number($("sp-input").value) }));
    $("sp-auto").addEventListener("click", () => send({ type: "setpoint", value_c: null }));
    $("load-input").min = 100 * meta.limits.load_scale_min;
    $("load-input").max = 100 * meta.limits.load_scale_max;
    $("load-input").addEventListener("input", () => ($("load-val").textContent = `${$("load-input").value} %`));
    $("load-apply").addEventListener("click", () => send({ type: "load", scale: Number($("load-input").value) / 100 }));
    $("shed-apply").addEventListener("click", () => send({ type: "shed", tier: $("shed-tier").value, level: $("shed-level").value }));
  }

  if (LIVE) live();
  else replay();
})();
