"""Fill eval_bugs (ground truth) from the ShopLite bug registry and its v1/v2 profiles."""

from __future__ import annotations

import sys
from collections.abc import Iterable, Mapping
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db import DEFAULT_DB, connect, init_db  # noqa: E402
from sut.shoplite.bugs import BUGS, Bug, load_profiles  # noqa: E402


def seed_eval_bugs(
    db: Path,
    registry: Mapping[str, Bug] = BUGS,
    profiles: Mapping[str, Iterable[str]] | None = None,
    sut: str = "shoplite",
) -> int:
    """Replace this SUT's ground-truth rows; return how many were written."""
    profiles = load_profiles() if profiles is None else profiles
    rows = [
        (sut, version, bug_id, registry[bug_id].category, registry[bug_id].description)
        for version, ids in profiles.items()
        for bug_id in ids
    ]
    with connect(db) as conn:
        conn.execute("DELETE FROM eval_bugs WHERE sut = ?", (sut,))
        conn.executemany("INSERT INTO eval_bugs VALUES (?, ?, ?, ?, ?)", rows)
    return len(rows)


if __name__ == "__main__":
    init_db(DEFAULT_DB)
    print(f"eval_bugs: {seed_eval_bugs(DEFAULT_DB)} rows for {len(BUGS)} bugs")
