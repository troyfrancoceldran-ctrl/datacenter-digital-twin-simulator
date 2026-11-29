# 0004: matplotlib for result figures

- **Status:** Accepted
- **Date:** 2026-11-29
- **Decision in PROGRESS.md:** D10 (matplotlib asked about at M8), D13
- **Decided by:** Troy

## Context

The README rules ask for figures and plots of every result. The standard library cannot draw a
PNG, and the web pages' chart library (uPlot, ADR 0002) is for the browser, not for static images
in the README.

## Decision

- **matplotlib** (Matplotlib licence, BSD-style; pulls in NumPy, Pillow and others) is used **only**
  by the figure script in `results/figures/`, which reads the committed raw output.
- It is pinned in `requirements-tools.txt` with the other optional tools (ADR 0003), not in
  `requirements-dev.txt`. The simulation, its tests and CI do not need it.
- Figures are committed as PNGs, so the README shows them without anyone installing matplotlib.

## Alternatives considered

- **Hand-written SVG from the standard library:** no dependency, but axes, ticks and legends are a
  lot of code to get right and check.
- **No figures:** breaks the README rule, and tables alone are harder to read for non-experts.

## Consequences

- Regenerating the figures needs `pip install -r requirements-tools.txt`.
- A newer matplotlib could draw slightly different images; the pin keeps them reproducible.
