"""Shared toggle core used by every SUT."""

import pytest

from sut.toggles import ActiveBugs, Bug, bug_registry, parse_profile

REG = bug_registry(
    Bug(id="c01", category="auth", description="x", steps_to_reach=1),
    Bug(id="c02", category="a11y", description="y", steps_to_reach=3, needs_browser=True),
)
PROFILES = {"v1": ["c01"]}


def test_registry_is_keyed_by_id():
    assert list(REG) == ["c01", "c02"]


def test_registry_rejects_duplicate_ids():
    with pytest.raises(ValueError, match="c01"):
        bug_registry(REG["c01"], REG["c01"])


def test_parse_named_listed_all_and_none():
    assert parse_profile("v1", REG, PROFILES) == {"c01"}
    assert parse_profile("c01, c02", REG, PROFILES) == {"c01", "c02"}
    assert parse_profile("all", REG, PROFILES) == {"c01", "c02"}
    assert parse_profile("none", REG, PROFILES) == frozenset()


def test_ids_of_another_sut_are_unknown():
    with pytest.raises(ValueError, match="b01"):
        parse_profile("b01", REG, PROFILES)


def test_active_bugs_guard_typos():
    active = ActiveBugs(frozenset({"c02"}), REG)
    assert active.on("c02") and not active.on("c01")
    with pytest.raises(KeyError):
        active.on("c2")
