# Changelog

All notable changes to this simulation are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). Commit messages follow
[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).

## [Unreleased]

## [1.0.0] - 2026-11-30

First complete version of the software simulation. Every result below reproduces with one command
(see the README).

### Added
- Power path: utility, online UPS (Eaton 93PS-based losses) with a synthetic LG MJ1 Li-ion pack
  (two-branch OCV from Fernando et al. 2023), Troy's UPS dispatch, floor PDU with a delta-wye
  transformer, six racks of Dell R6715 servers (SPECpower curve) on 208 V line-to-line (M3, M5).
- Soft real-time paced runner with lateness and overrun reporting (M4).
- Battery monitor model and Troy's one-state EKF for state of charge (M5b).
- Tier load shedding with hysteresis and dwell, acting on the estimate (M5c).
- CRAH cooling unit with outage coast-down; Troy's two-node room thermal model (M6).
- Troy's cooling setpoint controller (M7).
- Run metrics with simulated PUE, and README figures (M8; matplotlib for figures only, ADR 0004).
- Replay web page on GitHub Pages with the lunar theme, dark mode, an advanced single-line
  diagram in IEC 60617 style with animated breakers, and an About section (W1).
- Live local page with what-if controls, a timing panel and exact replay from the command log (W2).
- Ideal SVC at the utility point (idles with the UPS, which already draws at power factor 1.00).
- MIT licence, NOTICE, CONTRIBUTING and a pull request checklist.

### Fixed
- Live logs are flushed line by line, so a stopped server's session still replays exactly.
- `p_shed_w` is always written as a float.


### Added
- `config.py` (M2): all decided constants, each tagged SOURCE, ASSUMPTION or DERIVED,
  with tests that enforce the tags and the README assumption list.
- Repo scaffold (M0): `pyproject.toml`, pinned dev tools in `requirements-dev.txt`, empty
  packages (`assets`, `model`, `control`, `runtime`, `output`), a scaffold test, a GitHub Actions
  CI workflow, and decision records in `docs/adr/`.
- Decision log and milestones in `PROGRESS.md`; reference list in `docs/REFERENCES.md`;
  architecture extract of the lunar microgrid sim in `docs/ARCHITECTURE_EXTRACT.md`.
