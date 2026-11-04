"""Every constant in config.py carries a provenance tag (CLAUDE.md honesty rule 1).

Rule, written before config.py (M2 plan, 2026-11-04):
- every top-level assignment has a comment block directly above it with SOURCE:, ASSUMPTION:
or DERIVED:;
- a DERIVED constant introduces no new number (only names of other constants);
- a SOURCE names where it comes from (R#n, SZ#n, a URL, a CFR section or a data file);
- every ASSUMPTION is listed by name in README.md.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.py"
README = ROOT / "README.md"
TAGS = ("SOURCE:", "ASSUMPTION:", "DERIVED:")
LOCATOR = re.compile(
    r"R#\d+|SZ#\d+|https?://|CFR|BIPM|NIST|Trane|Galaxy VS|MJ1 specification|data/|result 2025"
)


def _constants() -> list[tuple[str, ast.stmt, str]]:
    """(name, node, comment block above it) for each top-level assignment."""
    lines = CONFIG.read_text().splitlines()
    out: list[tuple[str, ast.stmt, str]] = []
    for node in ast.parse(CONFIG.read_text()).body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        else:
            continue
        block: list[str] = []
        i = node.lineno - 2  # 0-based index of the line above
        while i >= 0 and lines[i].lstrip().startswith("#"):
            block.insert(0, lines[i].strip().lstrip("#").strip())
            i -= 1
        out.append((name, node, " ".join(block)))
    return out


def _tag(comment: str) -> str | None:
    found = [t for t in TAGS if t in comment]
    return found[0] if len(found) == 1 else None


def _numeric_literals(node: ast.stmt) -> list[object]:
    return [
        n.value
        for n in ast.walk(node)
        if isinstance(n, ast.Constant)
        and isinstance(n.value, int | float)
        and not isinstance(n.value, bool)
    ]


def test_config_has_constants() -> None:
    assert len(_constants()) > 0


def test_every_constant_has_exactly_one_tag() -> None:
    missing = [name for name, _, c in _constants() if _tag(c) is None]
    assert missing == [], f"no single SOURCE:/ASSUMPTION:/DERIVED: tag above: {missing}"


def test_derived_constants_add_no_number() -> None:
    bad = [
        name for name, node, c in _constants() if _tag(c) == "DERIVED:" and _numeric_literals(node)
    ]
    assert bad == [], f"DERIVED constants must not contain new numbers: {bad}"


def test_sources_name_a_locator() -> None:
    bad = [name for name, _, c in _constants() if _tag(c) == "SOURCE:" and not LOCATOR.search(c)]
    assert bad == [], f"SOURCE tag without a reference id, URL or locator: {bad}"


def test_assumptions_give_a_reason() -> None:
    bad = []
    for name, _, c in _constants():
        if _tag(c) == "ASSUMPTION:":
            reason = c.split("ASSUMPTION:", 1)[1].split()
            if len(reason) < 5:
                bad.append(name)
    assert bad == [], f"ASSUMPTION without a one-line reason: {bad}"


def test_every_assumption_listed_in_readme() -> None:
    readme = README.read_text()
    missing = [
        name for name, _, c in _constants() if _tag(c) == "ASSUMPTION:" and name not in readme
    ]
    assert missing == [], f"ASSUMPTION constants missing from README.md: {missing}"
