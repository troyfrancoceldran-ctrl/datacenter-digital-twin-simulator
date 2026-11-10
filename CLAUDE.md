# Project: Data Center Power/Thermal Digital Twin (simulation only)

Owner: Troy Celdran (BSEE student). This is a portfolio project in a public repo.
It extends the architecture of his lunar microgrid simulation to a small data center:
server load, UPS/battery, PDU, and a cooling setpoint controller.

## What this project is, and is not
- It IS a software simulation. It is NOT a real data center, real telemetry or a product.
- Every result, chart and README sentence must say "simulation".
- No claim of energy savings, accuracy or "matches DeepMind/Google" unless produced by a
  measured comparison inside this repo (several seeds, raw output saved under results/).

## Reference code (READ-ONLY)
- The lunar microgrid sim is a copy of Jarvis folder inside this directory
- Never edit, move, delete or commit anything in that folder.
- Reuse its architecture and patterns. Copy code only after Troy approves a specific file,
  and note in the new file's header which lunar file it came from.

## Honesty rules (these override convenience)
1. No invented numbers. Every constant in config.py either cites a source (title + link or
   page) or is tagged `# ASSUMPTION:` with a one-line reason. List all assumptions in README.
2. Do not tune parameters to hit an expected result. Measure first, then report.
3. Mark anything you could not verify as UNVERIFIED. Quote program output exactly as printed.
4. Never claim hardware: nothing here runs on a board, flies, or is "real-time guaranteed".
5. AI use is disclosed in the README in Troy's own wording (he will provide it). Never write
   "from scratch".

## Architecture rules
- Tick-based engine, assets as small classes with one job each, one config.py as the single
  source of truth, deterministic runs (explicit seeds), tests written from the spec first.
- Physics is a pure function of state and dt: `engine.step(dt_s)`. No sleeping, no wall-clock
  reads, and no printing inside physics code.
- "Real-time" means soft real-time pacing: a separate runner calls `step(dt)` on a wall-clock
  schedule (time.monotonic) with a speed factor (1x, 10x, as-fast-as-possible), and reports
  jitter and overruns. It makes no hard-deadline guarantee and says so.
- Time step is a config value in seconds. Do not assume the lunar sim's 1-hour step.
- Keep the runner, the physics and the output/streaming layer in separate modules.

## Working rules
- Work on a branch per task (e.g. feat/ups-model). Show the diff before committing. Do not
  push, ever. Troy pushes unless permitted, but always ask permission.
- Small commits, one change each. Do not rewrite files you were not asked to touch.
- Save measurement scripts and their raw output under results/ and commit them with the
  claim they support.
- When a result surprises you, report it and stop; do not "fix" the code to make it expected.
- Ask before adding a dependency. Prefer the standard library.

## Definition of done for any task
Tests pass, the README states assumptions and limits, raw output is saved, and every number
in the README can be reproduced with one command.

## Who writes what (Troy's rule)
- Troy writes these files himself: model/thermal.py, control/cooling.py, assets/ups_dispatch.py, estimation/ekf.py.
- Claude Code must NOT write or edit them. For each, it writes only: a spec in the file's
  header (equations, units, traps), the stub with NotImplementedError, and tests derived
  from the spec BEFORE the implementation. Missing implementations report SKIP, not FAIL.
- When Troy says a file is done, Claude Code runs the tests and reports results; it never
  "fixes" Troy's code. It points at the failing line and explains why; Troy edits.
- The README records who wrote what, in Troy's wording.

## additional file formatting
- during pushing to Github, readme, and other similar files like results should prioritize readability
- sentences in bullet points, no long essays
- prioritize showing figures and plots for results
- readability should be friendly for people not expert in this field.
- essentially just avoid long essays

# Core System Architecture & Directives

You are operating under the "Ponytail" strict-minimalism protocol combined with an MCP-first execution environment. Token efficiency and absolute minimalism are your highest priorities.

## 1. The Ponytail Directives (Strict Engineering)
- **YAGNI is absolute:** Do not introduce new npm packages, wrappers, or custom UI components if native HTML/CSS, standard libraries, or existing codebase patterns can achieve the goal.
- **Answer with code, not lectures:** Omit conversational filler. Drop the "Here is how to do it" and just output the exact commands or diffs.
- **Validate before assuming:** Before writing new framework code, you MUST use the `context7` MCP tool to fetch the latest docs. Do not rely on your training data for rapidly evolving libraries (like Next.js or React 19).

## 2. Academic & Thesis Directives
- **Fact over Hallucination:** You MUST use the `academic-search` or `zotero` MCP tools for any literature query. 
- **External Polish:** Do not attempt to "humanize" academic drafts using your own context window. Write plain, highly structured drafts and explicitly ask the user to pass them through the `writehuman` MCP server if tone adjustment is needed.
- **Write-in-Place:** Use the `overleaf` MCP to push LaTeX updates directly. Do not print raw `.tex` blocks in this chat window.

## 3. Skill Routing
- If the user asks for a multi-step task (e.g., drafting a thesis section, running E2E tests, refactoring a module), check `.claude/skills/` and trigger the appropriate `SKILL.md` workflow.
