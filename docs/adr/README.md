# Architecture decision records

The short decision table in `PROGRESS.md` (D1, D2, ...) is the index of every decision.
A decision gets a full record here only when its reasons, alternatives or consequences need more
than one table row. Each record names the PROGRESS.md decision it expands.

- Copy `0000-template.md` to `NNNN-short-title.md`, using the next free number.
- Status is one of: Proposed, Accepted, Superseded by NNNN.
- Records are never deleted. A changed decision gets a new record that supersedes the old one.

| ADR | Title | Decision | Status |
|---|---|---|---|
| [0001](0001-dev-toolchain.md) | Dev toolchain and repo conventions | D13 | Accepted |
| [0002](0002-web-charts-uplot.md) | uPlot for web time-series charts | D23 | Accepted |
| [0003](0003-scipy-for-data-tools.md) | SciPy for offline data-preparation tools | B-3 | Accepted |
| [0004](0004-matplotlib-for-result-figures.md) | matplotlib for result figures | D10, D13 | Accepted |
