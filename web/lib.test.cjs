// Tests for web/lib.js with Node's built-in runner (no npm packages): node --test web/lib.test.cjs
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const lib = require("./lib.js");

test("clock formats seconds since midnight", () => {
  assert.equal(lib.clock(0), "00:00");
  assert.equal(lib.clock(3900), "01:05");
  assert.equal(lib.clock(10799), "02:59");
});

test("rack state priority: shed, capped, dropped, on", () => {
  const s = {
    "rack:R:shed": [true, false, false, false],
    "rack:R:cap_w": [0, 900, 0, 0],
    "rack:R:p_served_w": [0, 900, 0, 1200],
    "rack:R:p_demand_w": [1200, 1200, 1200, 1200],
  };
  assert.deepEqual([0, 1, 2, 3].map((i) => lib.rackState(s, "R", i)), ["shed", "capped", "off", "on"]);
});

test("energy so far and simulated PUE over grid-up ticks only", () => {
  // one hour at 1 kW IT, 1.1 kW utility, 0.4 kW cooling (grid up), then one hour on battery
  const n = 60;
  const s = { p_it_served_w: [], p_grid_w: [], p_cooling_w: [], grid_available: [] };
  for (let j = 0; j < 2 * n; j++) {
    const up = j < n;
    s.p_it_served_w.push(up ? 1000 : 800);
    s.p_grid_w.push(up ? 1100 : 0);
    s.p_cooling_w.push(up ? 400 : 0);
    s.grid_available.push(up);
  }
  const e = lib.energySoFar(s, 2 * n - 1, 60);
  assert.ok(Math.abs(e.itKwh - 1.8) < 1e-9);
  assert.ok(Math.abs(e.utilityKwh - 1.1) < 1e-9);
  assert.ok(Math.abs(e.pue - 1.5) < 1e-9);
  assert.equal(lib.energySoFar({ ...s, grid_available: s.grid_available.map(() => false) }, 0, 60).pue, null);
});

test("timing stats use nearest rank and handle no data", () => {
  assert.deepEqual(lib.timingStats([]), { p50: null, p95: null });
  const v = Array.from({ length: 100 }, (_, i) => (i + 1) / 1000);
  assert.deepEqual(lib.timingStats(v), { p50: 0.05, p95: 0.095 });
  assert.deepEqual(lib.timingStats([0.003]), { p50: 0.003, p95: 0.003 });
});

test("fmt handles missing values", () => {
  assert.equal(lib.fmt(1.23456, 2), "1.23");
  assert.equal(lib.fmt(null, 2), "–");
  assert.equal(lib.fmt(NaN, 1), "–");
});
