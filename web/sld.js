// Single-line diagram for the replay page (W1, SPEC §2a). Own SVG, no library (ADR 0002).
// Re-derived in pattern (D9) from the lunar web/sld.html: boxes for devices, lines that are
// solid when energised and grey-dashed when not, live values beside each device.
(function (root) {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";

  function el(parent, tag, attrs, text) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
    if (text !== undefined) e.textContent = text;
    parent.appendChild(e);
    return e;
  }

  function box(svg, x, y, w, h, name, sub, valId, title) {
    const g = el(svg, "g");
    el(g, "rect", { x, y, width: w, height: h, class: "sld-box" });
    const t = el(g, "text", { x: x + 8, y: y + 18, class: "sld-name" }, name);
    if (title) el(t, "title", {}, title);
    if (sub) el(g, "text", { x: x + 8, y: y + 35, class: "sld-val" }, sub);
    if (valId) el(g, "text", { x: x + 8, y: y + h - 9, class: "sld-val", id: valId }, "–");
    return g;
  }

  // Build the diagram into `host`; returns an update(i) function for tick i.
  function build(host, data) {
    const racks = data.racks;
    const rowH = 50, top = 30;
    const height = top + racks.length * rowH + 10;
    const svg = el(host, "svg", { viewBox: `0 0 940 ${Math.max(height, 330)}`, role: "img",
      "aria-label": "Single-line diagram: utility, UPS with battery, transformer, PDU, six racks, and the cooling unit on the utility" });
    const lines = {};
    const line = (id, d, extra) => (lines[id] = el(svg, "path", { d, class: "sld-line", ...(extra || {}) }));

    line("util", "M140 65 H200");
    line("crah", "M75 96 V260");
    line("bat", "M260 96 V150");
    line("ups", "M320 65 H384");
    line("tx", "M441 65 H500");
    line("bus", `M640 65 H640 M640 ${top} V${top + (racks.length - 1) * rowH + 20}`);
    line("pdu", "M610 65 H640");

    box(svg, 20, 36, 120, 60, "UTIL-1", `${data.limits.v_ll_utility_v} V`, "v-util", data.sources.V_LL_UTILITY_V);
    box(svg, 200, 36, 120, 60, "UPS-1", "online UPS", "v-ups", data.sources.UPS_RATED_W);
    box(svg, 200, 150, 140, 60, "BAT-1", "Li-ion", "v-bat", data.sources.BATT_SOC_MIN_FRAC);
    box(svg, 20, 260, 130, 60, "CRAH-1", "cooling (utility)", "v-crah", data.sources.CRAH_SENSIBLE_CAPACITY_W);
    el(svg, "circle", { cx: 400, cy: 65, r: 16, class: "sld-box" });
    el(svg, "circle", { cx: 425, cy: 65, r: 16, class: "sld-box" });
    el(svg, "text", { x: 384, y: 102, class: "sld-name" }, "TX-1");
    el(svg, "text", { x: 384, y: 117, class: "sld-val" }, "480Δ / 208Y");
    el(svg, "text", { x: 384, y: 132, class: "sld-val", id: "v-tx" }, "–");
    box(svg, 500, 36, 110, 60, "PDU-1", "floor PDU", "v-pdu");

    const rackEls = racks.map((r, k) => {
      const y = top + k * rowH;
      line("rack" + k, `M640 ${y + 20} H690`);
      const g = el(svg, "g");
      const rect = el(g, "rect", { x: 690, y, width: 240, height: 40, class: "sld-box sld-rack on" });
      el(g, "text", { x: 698, y: y + 16, class: "sld-name" }, `${r.tag} · ${r.branch}`);
      const val = el(g, "text", { x: 698, y: y + 32, class: "sld-val" }, "–");
      return { rect, val, tier: r.tier.replace("_", "-").toLowerCase() };
    });

    const lib = root.ReplayLib;
    const s = data.series;
    const set = (id, live, cls) => lines[id].setAttribute("class", "sld-line" + (live ? (cls ? " " + cls : "") : " dead"));
    const txt = (id, v) => (svg.getElementById ? svg.getElementById(id) : document.getElementById(id)).textContent = v;

    return function update(i) {
      const grid = s.grid_available[i];
      const upsOut = s.p_ups_out_w[i];
      const dis = s.p_batt_discharge_w[i], chg = s.p_batt_charge_w[i];
      set("util", grid); set("crah", grid);
      set("ups", upsOut > 0); set("tx", upsOut > 0); set("pdu", upsOut > 0); set("bus", upsOut > 0);
      set("bat", dis > 0 || chg > 0, "batt");
      const pfS = s.p_grid_w[i] > 0 ? s.p_grid_w[i] / Math.hypot(s.p_grid_w[i], s.q_grid_var[i]) : null;
      txt("v-util", grid ? `${lib.fmt(s.p_grid_w[i] / 1000, 1)} kW · PF ${lib.fmt(pfS, 2)}` : "grid out");
      txt("v-ups", `out ${lib.fmt(upsOut / 1000, 1)} kW`);
      const flow = dis > 0 ? `−${lib.fmt(dis / 1000, 1)} kW` : chg > 0 ? `+${lib.fmt(chg / 1000, 1)} kW` : "idle";
      txt("v-bat", `${lib.fmt(100 * s.batt_soc_frac[i], 1)} % · ${flow}`);
      txt("v-crah", grid ? `fan ${lib.fmt(s.p_cooling_w[i] / 1000, 1)} kW` : "no power");
      txt("v-tx", `loss ${lib.fmt(s.p_xfmr_loss_w[i], 0)} W`);
      txt("v-pdu", `loss ${lib.fmt(s.p_pdu_loss_w[i], 0)} W`);
      racks.forEach((r, k) => {
        const st = lib.rackState(s, r.tag, i);
        const served = s["rack:" + r.tag + ":p_served_w"][i];
        rackEls[k].rect.setAttribute("class", "sld-box sld-rack " + st);
        rackEls[k].val.textContent = `${rackEls[k].tier} · ${st} · ${lib.fmt(served / 1000, 2)} kW`;
        set("rack" + k, served > 0);
      });
    };
  }

  // Advanced view: the same circuit drawn top-down with symbols in the style of IEC 60617
  // (Troy, 2026-11-30). Shapes follow manufacturer comparison charts (Eaton MZ081001EN, "Comparison
  // of NEMA and IEC schematic diagrams"; Autodesk "IEC-60617 Symbol Preview"); the standard itself
  // (a paid database) was not read, so this is "in the style of", not a certified drawing.
  // Breakers use the standard symbol but never open: the model has no protection (LIMITATIONS).
  function buildIec(host, data) {
    const racks = data.racks;
    const X = 170;  // main column
    const busY = 560, rackY = 640;
    const svg = el(host, "svg", { viewBox: "0 0 940 720", role: "img",
      "aria-label": "Single-line diagram with symbols in the style of IEC 60617: grid source, breakers, UPS rectifier and inverter with battery on the DC link, delta-wye transformer, PDU busbar, branch breakers, six racks, and the cooling unit motor on the utility" });
    const lines = {};
    const wire = (id, d) => (lines[id] = el(svg, "path", { d, class: "sld-line" }));
    const sym = (d, extra) => el(svg, "path", { d, class: "iec-sym", ...(extra || {}) });
    const label = (x, y, text, cls) => el(svg, "text", { x, y, class: cls || "sld-name" }, text);
    const value = (x, y, id) => el(svg, "text", { x, y, class: "sld-val", id }, "–");
    // IEC circuit breaker: blade pivots on the lower contact; the fixed contact carries a cross.
    // The blade is drawn closed (touching) when its circuit has power and swings open when it
    // loses it, animated by CSS. The model has no protection: this shows energised state only.
    const blades = {};
    const breaker = (x, y, tag) => {
      const b = el(svg, "line", { x1: x, y1: y + 26, x2: x, y2: y, class: "iec-sym iec-blade" });
      b.style.transformOrigin = `${x}px ${y + 26}px`;
      blades[tag] = b;
      sym(`M${x - 5} ${y - 5} l10 10 M${x + 5} ${y - 5} l-10 10`);
      label(x + 12, y + 18, tag, "iec-tag");
    };
    // Converter: square with a diagonal, AC/DC marks in opposite corners.
    const converter = (x, y, a, b, tag) => {
      el(svg, "rect", { x: x - 26, y, width: 52, height: 52, class: "iec-box" });
      sym(`M${x - 26} ${y + 52} L${x + 26} ${y}`);
      label(x - 21, y + 18, a, "iec-mark");
      label(x + 7, y + 46, b, "iec-mark");
      label(x + 36, y + 22, tag, "sld-name");
    };

    // utility source and incoming breaker
    el(svg, "circle", { cx: X, cy: 42, r: 20, class: "iec-box" });
    label(X - 7, 47, "~", "iec-mark");
    label(X + 32, 36, `UTIL-1 · ${data.limits.v_ll_utility_v} V 3~`);
    value(X + 32, 52, "i-util");
    wire("util", `M${X} 62 V100 M${X} 126 V160`);
    breaker(X, 100, "Q1");
    // cooling unit branch (utility side, not on the UPS)
    wire("crah", `M${X} 160 H60 V196 M60 222 V262`);
    breaker(60, 196, "Q2");
    el(svg, "circle", { cx: 60, cy: 284, r: 22, class: "iec-box" });
    label(50, 290, "M", "iec-mark");
    label(68, 300, "~", "iec-mark");
    label(20, 328, "CRAH-1 fan");
    value(20, 344, "i-crah");
    // UPS: rectifier, DC link with battery, inverter
    // SVC branch on the utility side: breaker, then a capacitor and a reactor in parallel.
    const V = 470;
    wire("svc", `M${X} 160 H${V} V176 M${V} 202 V226 M${V - 22} 226 H${V + 22} M${V - 22} 226 V236 M${V + 22} 226 V236`);
    breaker(V, 176, "Q4");
    sym(`M${V - 32} 236 H${V - 12} M${V - 32} 244 H${V - 12} M${V - 22} 244 V258`);  // capacitor
    sym(`M${V + 22} 236 a5 5 0 0 1 0 10 a5 5 0 0 1 0 10 a5 5 0 0 1 0 10 V266`);  // reactor
    sym(`M${V - 22} 258 V266 H${V + 22}`);
    label(V + 34, 240, "SVC-1");
    value(V + 34, 256, "i-svc");
    wire("rect", `M${X} 160 V190`);
    converter(X, 190, "~", "=", "rectifier");
    wire("dc", `M${X} 242 V300`);
    wire("bat", `M${X} 270 H300 V300`);
    for (let k = 0; k < 3; k++) {  // battery: long/short plate pairs
      const y = 300 + k * 10;
      sym(`M282 ${y} H318`, { "stroke-width": 2.5 });
      sym(`M291 ${y + 5} H309`, { "stroke-width": 2.5 });
    }
    label(326, 312, "BAT-1 Li-ion");
    value(326, 328, "i-bat");
    label(326, 344, "DC link: floating (earthing not modelled)", "iec-tag");
    converter(X, 300, "=", "~", "inverter");
    label(X + 36, 340, "UPS-1", "sld-name");
    value(X + 36, 356, "i-ups");
    wire("out", `M${X} 352 V380 M${X} 406 V430`);
    breaker(X, 380, "Q3");
    // transformer: two circles, delta primary, wye secondary
    el(svg, "circle", { cx: X, cy: 450, r: 20, class: "iec-box" });
    el(svg, "circle", { cx: X, cy: 478, r: 20, class: "iec-box" });
    sym(`M${X - 7} 452 L${X} 440 L${X + 7} 452 Z`);
    sym(`M${X} 480 V488 M${X} 480 L${X - 6} 473 M${X} 480 L${X + 6} 473`);
    label(X + 30, 456, "TX-1 480 V Δ / 208Y/120 V");
    value(X + 30, 472, "i-tx");
    wire("bus", `M${X} 498 V${busY} M40 ${busY} H900`);
    lines.bus.classList.add("iec-bus");
    label(40, busY - 10, "PDU-1 busbar");
    value(160 + X, busY - 10, "i-pdu");
    // branch breakers and racks
    const step = 860 / racks.length;
    const rackEls = racks.map((r, k) => {
      const x = 40 + step * (k + 0.5);
      wire("rack" + k, `M${x} ${busY} V${busY + 22} M${x} ${busY + 48} V${rackY}`);
      breaker(x, busY + 22, `Q${10 + k}`);
      const rect = el(svg, "rect", { x: x - 69, y: rackY, width: 138, height: 58, class: "sld-box sld-rack on" });
      label(x - 61, rackY + 17, r.tag);
      const t1 = el(svg, "text", { x: x - 61, y: rackY + 33, class: "sld-val" }, "–");
      const t2 = el(svg, "text", { x: x - 61, y: rackY + 49, class: "sld-val" }, "–");
      return { rect, t1, t2, tier: r.tier.replace("_", "-").toLowerCase(), branch: r.branch };
    });

    const lib = root.ReplayLib;
    const s = data.series;
    const set = (id, live, cls) => lines[id].setAttribute("class", "sld-line" + (id === "bus" ? " iec-bus" : "") + (live ? (cls ? " " + cls : "") : " dead"));
    const sw = (tag, closed) => {
      blades[tag].style.transform = closed ? "rotate(0deg)" : "rotate(-28deg)";
      blades[tag].setAttribute("aria-label", `${tag} ${closed ? "closed" : "open"}`);
    };
    const txt = (id, v) => (svg.getElementById(id).textContent = v);
    return function update(i) {
      const grid = s.grid_available[i];
      const upsOut = s.p_ups_out_w[i];
      const dis = s.p_batt_discharge_w[i], chg = s.p_batt_charge_w[i];
      set("util", grid); set("crah", grid); set("rect", grid);
      set("dc", upsOut > 0 || chg > 0); set("bat", dis > 0 || chg > 0, "batt");
      set("out", upsOut > 0); set("bus", upsOut > 0); set("svc", grid);
      sw("Q1", grid); sw("Q2", grid); sw("Q4", grid); sw("Q3", upsOut > 0);
      const p = s.p_grid_w[i], q = s.q_grid_var[i];
      const pf = p > 0 ? p / Math.hypot(p, q) : null;
      txt("i-util", grid ? `${lib.fmt(p / 1000, 1)} kW · PF ${lib.fmt(pf, 2)} · ${lib.fmt(q / 1000, 2)} kvar` : "grid out");
      txt("i-svc", grid ? `${lib.fmt(s.q_svc_var[i] / 1000, 2)} kvar` : "off");
      txt("i-crah", grid ? `${lib.fmt(s.p_cooling_w[i] / 1000, 1)} kW` : "no power");
      const flow = dis > 0 ? `−${lib.fmt(dis / 1000, 1)} kW` : chg > 0 ? `+${lib.fmt(chg / 1000, 1)} kW` : "idle";
      txt("i-bat", `${lib.fmt(100 * s.batt_soc_frac[i], 1)} % · ${flow}`);
      txt("i-ups", `out ${lib.fmt(upsOut / 1000, 1)} kW`);
      txt("i-tx", `loss ${lib.fmt(s.p_xfmr_loss_w[i], 0)} W`);
      txt("i-pdu", `loss ${lib.fmt(s.p_pdu_loss_w[i], 0)} W`);
      racks.forEach((r, k) => {
        const st = lib.rackState(s, r.tag, i);
        const served = s["rack:" + r.tag + ":p_served_w"][i];
        rackEls[k].rect.setAttribute("class", "sld-box sld-rack " + st);
        rackEls[k].t1.textContent = `${rackEls[k].tier} · ${rackEls[k].branch}`;
        rackEls[k].t2.textContent = `${st} · ${lib.fmt(served / 1000, 2)} kW`;
        set("rack" + k, served > 0);
        sw(`Q${10 + k}`, served > 0);
      });
    };
  }

  root.ReplaySld = { build, buildIec };
})(window);
