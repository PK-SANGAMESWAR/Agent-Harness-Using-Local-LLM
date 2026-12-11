import re
from pathlib import Path

import pytest

from db import connect, init_db
from scripts.seed_eval_bugs import seed_eval_bugs
from sut.shoplite import bugs
from sut.shoplite.app import create_app
from sut.shoplite.bugs import Bug, parse_profile

FAKE = {
    "b01": Bug(id="b01", category="auth", description="x", steps_to_reach=1),
    "b02": Bug(id="b02", category="visual", description="y", steps_to_reach=2, needs_browser=True),
}
PROFILES = {"v1": ["b01"], "v2": ["b01", "b02"]}


@pytest.mark.parametrize("raw", ["", "none", " NONE "])
def test_none_means_no_bugs(raw):
    assert parse_profile(raw, FAKE, PROFILES) == frozenset()


def test_comma_list_with_spaces():
    assert parse_profile(" b01 , b02 ", FAKE, PROFILES) == {"b01", "b02"}


def test_named_profile_and_all():
    assert parse_profile("v1", FAKE, PROFILES) == {"b01"}
    assert parse_profile("all", FAKE, PROFILES) == {"b01", "b02"}


def test_unknown_id_is_rejected_by_name():
    with pytest.raises(ValueError, match="b99"):
        parse_profile("b01,b99", FAKE, PROFILES)


def test_active_bugs_guard_against_typos():
    active = bugs.ActiveBugs(frozenset({"b01"}), FAKE)
    assert active.on("b01") and not active.on("b02")
    with pytest.raises(KeyError):
        active.on("b1")


def test_app_rejects_unknown_profile(tmp_path):
    with pytest.raises(ValueError):
        create_app(tmp_path / "shop.db", profile="b999")


def test_repo_profiles_reference_registered_bugs_and_cover_all():
    profiles = bugs.load_profiles()
    listed = {b for ids in profiles.values() for b in ids}
    assert listed <= set(bugs.BUGS), listed - set(bugs.BUGS)
    assert set(bugs.BUGS) <= listed, "every bug belongs to v1 or v2"


def test_registry_ids_match_keys_and_format():
    for key, bug in bugs.BUGS.items():
        assert key == bug.id and re.fullmatch(r"b\d\d", key)


def test_seed_eval_bugs_writes_one_row_per_membership(tmp_path):
    db = tmp_path / "qa.db"
    init_db(db)
    seed_eval_bugs(db, FAKE, PROFILES)
    seed_eval_bugs(db, FAKE, PROFILES)  # idempotent
    with connect(db) as conn:
        rows = conn.execute(
            "SELECT version, bug_id, category FROM eval_bugs ORDER BY version, bug_id"
        ).fetchall()
    assert rows == [("v1", "b01", "auth"), ("v2", "b01", "auth"), ("v2", "b02", "visual")]


def test_no_bug_ids_in_served_files():
    root = Path(bugs.__file__).parent
    for path in [*root.glob("templates/*"), *root.glob("static/*")]:
        assert not re.search(r"\bb\d\d\b", path.read_text(encoding="utf-8")), path


def test_bug_set_meets_coverage_rules():
    assert len(bugs.BUGS) == 30
    assert {b.category for b in bugs.BUGS.values()} == set(bugs.Category.__args__)
    assert sum(b.steps_to_reach >= 3 for b in bugs.BUGS.values()) >= 5
    profiles = bugs.load_profiles()
    assert set(profiles["v1"]) & set(profiles["v2"]), "v2 carries some v1 bugs over"
    assert set(profiles["v1"]) - set(profiles["v2"]), "v2 fixes some v1 bugs"


def test_every_bug_has_a_verifying_test():
    tests_dir = Path(__file__).parent / "bugs"
    source = "".join(p.read_text(encoding="utf-8") for p in tests_dir.glob("test_*.py"))
    missing = [b for b in bugs.BUGS if f'both_ways("{b}")' not in source]
    assert missing == []


def test_seed_all_writes_ground_truth_for_every_sut(tmp_path):
    from scripts.seed_eval_bugs import SUTS, seed_all

    db = tmp_path / "qa.db"
    init_db(db)
    counts = seed_all(db)
    assert set(counts) == {"shoplite", "conduit"}
    for sut, (_registry, profiles) in SUTS().items():
        assert counts[sut] == sum(len(ids) for ids in profiles.values())
    with connect(db) as conn:
        suts = {r[0] for r in conn.execute("SELECT DISTINCT sut FROM eval_bugs")}
    assert suts == {s for s, n in counts.items() if n}
