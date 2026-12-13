import re

import pytest


def test_registry_ids_match_keys_and_format(conduit_db):
    from qa_hooks import bugs

    for key, bug in bugs.BUGS.items():
        assert key == bug.id and re.fullmatch(r"c\d\d", key)


def test_profiles_reference_registered_bugs_and_cover_all(conduit_db):
    from qa_hooks import bugs

    profiles = bugs.load_profiles()
    listed = {b for ids in profiles.values() for b in ids}
    assert listed <= set(bugs.BUGS) and set(bugs.BUGS) <= listed


def test_unknown_profile_is_rejected(conduit_db):
    from qa_hooks import bugs

    with pytest.raises(ValueError, match="c99"):
        bugs.check_profile("c99")


def test_bug_on_rejects_unregistered_ids(conduit):
    from qa_hooks.bugs import bug_on

    with pytest.raises(KeyError):
        bug_on("c99")


def test_settings_carry_bug_profile_from_env(conduit_db):
    from django.conf import settings

    assert settings.BUG_PROFILE == "none"


def test_bug_set_meets_coverage_rules(conduit_db):
    from qa_hooks import bugs

    assert len(bugs.BUGS) == 10
    assert sum(b.steps_to_reach >= 3 for b in bugs.BUGS.values()) >= 3
    assert any(b.needs_browser for b in bugs.BUGS.values())


def test_every_bug_has_a_verifying_test(conduit_db):
    from pathlib import Path

    from qa_hooks import bugs

    source = "".join(
        p.read_text(encoding="utf-8") for p in (Path(__file__).parent / "bugs").glob("test_*.py")
    )
    assert [b for b in bugs.BUGS if f'both_ways("{b}")' not in source] == []
