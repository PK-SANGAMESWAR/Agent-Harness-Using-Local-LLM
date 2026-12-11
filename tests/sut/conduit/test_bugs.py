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
