# Changelog

All notable changes to this simulation are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). Commit messages follow
[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).

## [Unreleased]

### Added
- `config.py` (M2, first part): decided constants, each tagged SOURCE, ASSUMPTION or DERIVED,
  with tests that enforce the tags and the README assumption list.
- Repo scaffold (M0): `pyproject.toml`, pinned dev tools in `requirements-dev.txt`, empty
  packages (`assets`, `model`, `control`, `runtime`, `output`), a scaffold test, a GitHub Actions
  CI workflow, and decision records in `docs/adr/`.
- Decision log and milestones in `PROGRESS.md`; reference list in `docs/REFERENCES.md`;
  architecture extract of the lunar microgrid sim in `docs/ARCHITECTURE_EXTRACT.md`.
