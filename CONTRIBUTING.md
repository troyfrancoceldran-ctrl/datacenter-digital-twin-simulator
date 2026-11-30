# Contributing

Thanks for your interest. This is a software simulation and a student portfolio project, released
under the [MIT licence](LICENSE). Issues, ideas, bug reports and pull requests are welcome.

## How to propose a change

1. **Open an issue first** for anything bigger than a typo, so we can agree on the idea.
2. **Fork** the repo and make a branch named for the change, for example `fix/battery-floor`.
3. **Set up and check:**
   ```
   python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
   .venv/bin/pytest
   .venv/bin/ruff check . && .venv/bin/ruff format --check .
   node --test web/lib.test.cjs
   ```
4. **Open a pull request** against `main` and fill in the checklist. Troy reviews every PR; CI must
   pass before it can be merged.

## The project's rules (please keep them)

- **It is a simulation.** Results, charts and text must say so. No claims about real equipment,
  real-time guarantees or energy savings unless measured inside this repo across several seeds.
- **No invented numbers.** Every constant in `config.py` cites a source or is tagged
  `# ASSUMPTION:` with a reason, and every assumption is listed in the README.
- **Results must reproduce** with one command, with the script and raw output under `results/`.
- **Physics stays pure:** `engine.step(dt_s)` reads no clock, sleeps and prints nothing.
- **Standard library only** for the simulation; a new dependency needs a discussion first.
- **Four files are Troy's own work** (`assets/ups_dispatch.py`, `estimation/ekf.py`,
  `model/thermal.py`, `control/cooling.py`). Suggestions for them are welcome as issues or review
  comments; Troy makes those edits himself.

## Reviews

- Reviews focus on correctness, the rules above and readability.
- Be kind and specific; point at the line and say why.
- If you used AI tools, say so in the PR description, as this project does in its README.
