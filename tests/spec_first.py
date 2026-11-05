"""Spec-first helper (INVARIANTS rule 5): a missing implementation of Troy's files is SKIP."""

from collections.abc import Callable
from typing import Any

import pytest


def needs[T](fn: Callable[..., T], *args: Any, **kwargs: Any) -> T:
    """Call fn; if it raises NotImplementedError, skip the calling test."""
    try:
        return fn(*args, **kwargs)
    except NotImplementedError:
        pytest.skip(f"not implemented yet (Troy): {fn.__module__}.{fn.__qualname__}")
