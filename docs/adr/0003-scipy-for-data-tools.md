# 0003: SciPy for offline data-preparation tools

- **Status:** Accepted
- **Date:** 2026-11-04
- **Decision in PROGRESS.md:** B-3 (M2 worksheet §9)
- **Decided by:** Troy

## Context

The NMC OCV data (Fernando et al. 2023, CC BY 4.0) is stored as MATLAB v5 `.mat` files. The
standard library cannot read them. Troy asked for the extraction script to live in the repo so the
OCV table can be reproduced, if the licences allow it.

## Decision

- **SciPy** (BSD-3-Clause), with its dependency NumPy, is used **only** by scripts in `tools/`, to
  prepare input data.
- Both are pinned in a separate `requirements-tools.txt`. They are **not** in
  `requirements-dev.txt`, and they are not needed by the simulation, its tests or CI.
- The simulation reads only the derived CSV (`data/ocv/`), using the standard library.
- **Licences:**
  - the derived data stays CC BY 4.0, with attribution in `data/ocv/ATTRIBUTION.md`;
  - the raw `.mat` files are never committed;
  - the extraction script is this project's own code.

## Alternatives considered

- **A hand-written MAT v5 parser:** possible, but error-prone, and more code to check than the
  data itself.
- **Keeping the script outside the repo:** no dependency, but the CSV could not be reproduced from
  the repo. Troy chose reproducibility.
- **Adding SciPy to the dev requirements:** it would make every CI run install SciPy for no test
  benefit.

## Consequences

- Re-running the extraction needs `pip install -r requirements-tools.txt` and network access (or a
  local copy of the ZIP). The SHA-256 is checked before parsing.
- The runtime stays standard-library only.
- `tools/` is linted by ruff but not type-checked by mypy, because SciPy ships no type stubs.
