"""Record sinks (SPEC §8, D7). Software simulation only.

New file. The lunar engine kept every record in a history list (simulation_engine.py); here
records stream to a sink so long runs stay out of memory (INVARIANTS G5).

JsonlSink writes one JSON object per line and refuses NaN or infinity (allow_nan=False), so a bad
value fails loudly instead of producing a file other tools cannot read.
"""

import json
from pathlib import Path
from typing import Any, Protocol


class Sink(Protocol):
    def write(self, record: dict[str, Any]) -> None: ...
    def close(self) -> None: ...


class JsonlSink:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._f = self.path.open("w", encoding="utf-8")

    def write(self, record: dict[str, Any]) -> None:
        line = json.dumps(record, allow_nan=False)
        self._f.write(line + "\n")

    def close(self) -> None:
        self._f.close()


class ListSink:
    """Keeps records in memory. For tests and short runs only."""

    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []

    def write(self, record: dict[str, Any]) -> None:
        self.records.append(record)

    def close(self) -> None:
        pass
