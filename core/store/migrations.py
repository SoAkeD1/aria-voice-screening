"""Schema migrations for stored records.

Every record carries `schema_version`. When a record's shape changes:
1. bump SCHEMA_VERSION in core/models.py, and
2. add a function here that upgrades a raw record dict from the old version by one step.

Records are upgraded when they are read, so old files keep working. The Postgres store will use
SQL migrations for the same purpose.
"""

from collections.abc import Callable
from typing import Any

from core.models import SCHEMA_VERSION

RawRecord = dict[str, Any]

# MIGRATIONS[(collection, from_version)] -> function returning the record at from_version + 1.
# Version 1 is the first schema, so there are no steps yet.
MIGRATIONS: dict[tuple[str, int], Callable[[RawRecord], RawRecord]] = {}


class MigrationMissing(RuntimeError):
    pass


def migrate_record(collection: str, data: RawRecord) -> RawRecord:
    version = data.get("schema_version", 1)
    while version < SCHEMA_VERSION:
        step = MIGRATIONS.get((collection, version))
        if step is None:
            raise MigrationMissing(f"no migration for {collection} from v{version}")
        data = step(dict(data))
        version += 1
        data["schema_version"] = version
    return data
