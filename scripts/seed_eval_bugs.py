"""Fill eval_bugs (ground truth) from every SUT's bug registry and profiles."""

from __future__ import annotations

import sys
from collections.abc import Iterable, Mapping
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(ROOT / "sut" / "conduit"))

from db import DEFAULT_DB, connect, init_db  # noqa: E402
from sut.toggles import Bug  # noqa: E402


def SUTS() -> dict[str, tuple[Mapping[str, Bug], dict[str, list[str]]]]:  # noqa: N802
    """sut name -> (registry, profiles)."""
    from qa_hooks import bugs as conduit

    from sut.shoplite import bugs as shoplite

    return {
        "shoplite": (shoplite.BUGS, shoplite.load_profiles()),
        "conduit": (conduit.BUGS, conduit.load_profiles()),
    }


def seed_eval_bugs(
    db: Path,
    registry: Mapping[str, Bug],
    profiles: Mapping[str, Iterable[str]],
    sut: str = "shoplite",
) -> int:
    """Replace this SUT's ground-truth rows; return how many were written."""
    rows = [
        (sut, version, bug_id, registry[bug_id].category, registry[bug_id].description)
        for version, ids in profiles.items()
        for bug_id in ids
    ]
    with connect(db) as conn:
        conn.execute("DELETE FROM eval_bugs WHERE sut = ?", (sut,))
        conn.executemany("INSERT INTO eval_bugs VALUES (?, ?, ?, ?, ?)", rows)
    return len(rows)


def seed_all(db: Path) -> dict[str, int]:
    return {sut: seed_eval_bugs(db, reg, prof, sut) for sut, (reg, prof) in SUTS().items()}


if __name__ == "__main__":
    init_db(DEFAULT_DB)
    for sut, count in seed_all(DEFAULT_DB).items():
        print(f"eval_bugs[{sut}]: {count} rows")
