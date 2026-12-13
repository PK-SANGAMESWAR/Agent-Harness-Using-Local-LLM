from db import connect, init_db

ARCHITECTURE_TABLES = {
    "runs", "states", "transitions", "test_plans", "tests", "test_results", "failures",
    "heals", "bugs", "candidates", "llm_calls", "tool_calls", "approvals",
    "eval_bugs", "eval_results",
}  # fmt: skip


def _tables(path) -> set[str]:
    with connect(path) as conn:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {r[0] for r in rows}


def test_creates_every_architecture_table(tmp_path):
    db = tmp_path / "qa.db"
    init_db(db)
    assert ARCHITECTURE_TABLES <= _tables(db)


def test_connections_use_wal(tmp_path):
    db = tmp_path / "qa.db"
    init_db(db)
    with connect(db) as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_rerun_is_idempotent_and_keeps_data(tmp_path):
    db = tmp_path / "qa.db"
    init_db(db)
    with connect(db) as conn:
        conn.execute("INSERT INTO runs(id, status) VALUES ('r1', 'done')")
    init_db(db)
    with connect(db) as conn:
        assert conn.execute("SELECT status FROM runs WHERE id='r1'").fetchone()[0] == "done"


def test_test_plan_source_is_constrained(tmp_path):
    import sqlite3

    import pytest

    db = tmp_path / "qa.db"
    init_db(db)
    with pytest.raises(sqlite3.IntegrityError), connect(db) as conn:
        conn.execute("INSERT INTO test_plans VALUES ('r1', 1, '{}', 'guess')")


def test_creates_parent_directory(tmp_path):
    db = tmp_path / "nested" / "qa.db"
    init_db(db)
    assert db.exists()
