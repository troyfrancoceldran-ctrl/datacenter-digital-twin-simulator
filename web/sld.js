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
    const svg = el(host, "svg", { viewBox: `0 0 900 ${Math.max(height, 330)}`, role: "img",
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
      const rect = el(g, "rect", { x: 690, y, width: 200, height: 40, class: "sld-box sld-rack on" });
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
      txt("v-util", grid ? `${lib.fmt(s.p_grid_w[i] / 1000, 1)} kW` : "grid out");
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

  root.ReplaySld = { build };
})(window);
