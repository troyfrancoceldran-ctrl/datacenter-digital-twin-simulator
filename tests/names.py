"""Names used by tests, taken from code so tests never retype them (INVARIANTS rule 2)."""

import config

RACK_TAGS: tuple[str, ...] = tuple(r[0] for r in config.RACKS)
RACK_BRANCH: dict[str, str] = {r[0]: r[1] for r in config.RACKS}
RACK_TIER: dict[str, str] = {r[0]: r[2] for r in config.RACKS}
RACK_SERVERS: dict[str, int] = {r[0]: r[3] for r in config.RACKS}
