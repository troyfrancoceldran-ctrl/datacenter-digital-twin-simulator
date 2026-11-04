"""Scaffold check: every package imports. Replaced by real spec tests from M1 on."""

import importlib

import pytest

PACKAGES = ["assets", "model", "control", "runtime", "output"]


@pytest.mark.parametrize("name", PACKAGES)
def test_package_imports(name: str) -> None:
    assert importlib.import_module(name) is not None
