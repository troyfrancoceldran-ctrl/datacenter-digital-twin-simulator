"""INVARIANTS class A: structure, purity and the composition root."""

import ast
import importlib
import inspect
from pathlib import Path

import pytest

import scenarios
import schema
from assets.base_asset import Load, PowerSource, PowerStorage
from tests.names import RACK_TAGS

ROOT = Path(__file__).resolve().parent.parent
PHYSICS_FILES = sorted(
    [ROOT / "engine.py", ROOT / "bus.py", ROOT / "schema.py"]
    + [p for d in ("assets", "model", "control") for p in (ROOT / d).glob("*.py")]
)
BANNED_IMPORTS = {"time", "datetime"}


def _purity_violations(path: Path) -> list[str]:
    out: list[str] = []
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            out += [a.name for a in node.names if a.name.split(".")[0] in BANNED_IMPORTS]
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in BANNED_IMPORTS:
                out.append(node.module)
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "print"
        ):
            out.append(f"print() at line {node.lineno}")
    return out


@pytest.mark.parametrize("path", PHYSICS_FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_a3_physics_reads_no_clock_and_does_not_print(path: Path) -> None:
    assert _purity_violations(path) == []


@pytest.mark.parametrize("cls", [PowerSource, PowerStorage, Load])
def test_a1_base_classes_cannot_be_instantiated(cls: type) -> None:
    with pytest.raises(TypeError):
        cls()


def test_a1_storage_members_are_real_properties() -> None:
    for name in ("state_of_charge", "max_discharge_power_w", "max_charge_power_w"):
        assert isinstance(inspect.getattr_static(PowerStorage, name), property), name


def test_a2_max_discharge_power_is_declared_in_base() -> None:
    assert "max_discharge_power_w" in PowerStorage.__abstractmethods__


def _asset_classes() -> set[str]:
    """Classes defined in assets/ modules other than the interface module (base_asset)."""
    names: set[str] = set()
    for path in (ROOT / "assets").glob("*.py"):
        if path.stem in ("__init__", "base_asset"):
            continue
        mod = importlib.import_module(f"assets.{path.stem}")
        names |= {
            n
            for n, obj in vars(mod).items()
            if inspect.isclass(obj) and obj.__module__ == mod.__name__
        }
    return names


def test_a5_only_scenarios_constructs_asset_classes() -> None:
    concrete = _asset_classes()
    assert concrete, "expected concrete asset classes"
    skip_dirs = {"tests", "Jarvis", ".venv", "tools"}
    offenders: list[str] = []
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT)
        if rel.parts[0] in skip_dirs or rel == Path("scenarios.py"):
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call):
                fn = node.func
                name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", None)
                if name in concrete:
                    offenders.append(f"{rel}:{node.lineno} constructs {name}")
    assert offenders == []


def test_a7_scenario_uses_sld_tags() -> None:
    sc = scenarios.build_m3_grid_only()
    assert sc.grid.name == schema.SLD_GRID
    assert sc.floor_pdu.name == schema.SLD_FLOOR_PDU
    assert sc.floor_pdu.transformer.name == schema.SLD_TRANSFORMER
    assert tuple(r.name for r in sc.racks) == RACK_TAGS
