# 0002: uPlot for web time-series charts

- **Status:** Accepted
- **Date:** 2026-11-04
- **Decision in PROGRESS.md:** D23 (chart approach)
- **Decided by:** Troy

## Context

The web page (D23) needs time-series charts: power, temperature, battery SoC and phase currents.
At 1-second steps one simulated day is 86,400 points per series, and the live page appends points
while it runs. Writing axes, zoom, tooltips, live append and downsampling by hand is routine work
that shows little of the project's power-engineering content. ADR 0001 requires an ADR for any new
dependency.

## Decision

- Use **uPlot** (MIT licence) for **time-series charts only**.
- The single-line diagram, rack elevation view and phasor diagram are this project's own SVG code.
  No library draws them.
- uPlot is **vendored**: one pinned release file, its CSS and its LICENSE are committed under
  `web/vendor/uplot/`. There is no CDN at runtime and no npm build step. The exact version, source
  URL and SHA-256 are recorded in `web/vendor/uplot/VERSION` when it is added (at the web
  milestone), not guessed here.
- The Python simulation stays standard-library only. uPlot exists only in the browser page.

## Alternatives considered

- **Hand-written SVG/canvas charts:** zero dependencies, but about 300–500 lines of generic chart
  code (axes, zoom, tooltips, live append, downsampling). Rejected to save time for the
  domain-specific views.
- **Chart.js:** larger, and aimed at general dashboards rather than dense time series.
- **D3:** very flexible, but much more code to write for plain line charts.
- **Loading from a CDN:** simpler, but the page would break offline and the version could change.
  Rejected in favour of vendoring.

## Consequences

- Upgrading uPlot is a deliberate commit that changes the vendored file and the `VERSION` record.
- The licence file ships with the page.
- If uPlot ever does not fit (for example, a chart type it lacks), that chart is drawn by hand
  rather than adding a second library without approval.
