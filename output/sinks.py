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
    def __init__(self, path: str | Path, flush_each: bool = False) -> None:
        """``flush_each``: write every line to disk at once, so the file survives the process
        being stopped mid-run (the live server's logs); off for fast offline runs."""
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._f = self.path.open("w", encoding="utf-8")
        self._flush_each = flush_each

    def write(self, record: dict[str, Any]) -> None:
        line = json.dumps(record, allow_nan=False)
        self._f.write(line + "\n")
        if self._flush_each:
            self._f.flush()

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
