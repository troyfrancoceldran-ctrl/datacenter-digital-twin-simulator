# 0001: Dev toolchain and repo conventions

- **Status:** Accepted
- **Date:** 2026-11-04
- **Decision in PROGRESS.md:** D13 (supersedes D10)
- **Decided by:** Troy

## Context

This is a public portfolio project. Troy asked for professional-level software practice. CLAUDE.md
asks for the standard library where possible and for approval before any dependency is added.

## Decision

- **Runtime:** standard library only. The simulation has no runtime dependencies.
- **Dev only:** `pytest`, `pytest-cov`, `ruff` (lint and format), `mypy`. They are pinned to exact
  versions in `requirements-dev.txt` so local runs and CI use the same tools.
- **Configuration:** all tool settings live in `pyproject.toml`.
- **Conventions:** Conventional Commits, `CHANGELOG.md` in Keep a Changelog format, decision records
  in `docs/adr/`.
- **CI:** a GitHub Actions workflow runs lint, format check, type check and tests. It runs only when
  Troy pushes, because Claude Code never pushes.
- **Python:** 3.12 and newer. CI tests 3.12 and 3.14; local development uses 3.14.

## Alternatives considered

- **stdlib plus pytest only (D10):** fewer tools, but no lint, type or coverage checks. Superseded.
- **Version ranges instead of exact pins:** less upkeep, but CI could change behaviour without a
  commit. Exact pins were chosen; upgrades are explicit commits.
- **`mypy --strict`:** stricter, but it also checks Troy's hand-written files
  (`model/thermal.py`, `control/cooling.py`, `assets/ups_dispatch.py`). The chosen settings
  require type annotations on every function without full strict mode. Troy can tighten this later.

## Consequences

- Each pinned version must be bumped by hand in its own commit.
- Any further dependency, including matplotlib at M8, needs Troy's approval and a new ADR.
- CI results are visible only after Troy pushes.
