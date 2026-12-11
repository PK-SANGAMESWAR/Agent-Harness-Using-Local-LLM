"""Conduit seeded bugs: eval ground truth. Never expose ids or this registry to agents.

Code sites branch on `bug_on("cNN")`; the correct path is the default. The active set comes
from settings.BUG_PROFILE (env BUG_PROFILE). Generic machinery: `sut/toggles.py`.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from django.conf import settings

from sut import toggles
from sut.toggles import Bug, bug_registry

PROFILES_PATH = Path(__file__).resolve().parent / "profiles.yaml"

# Filled one toggle at a time (add-bug-toggle skill).
BUGS: dict[str, Bug] = bug_registry()


def load_profiles(path: Path = PROFILES_PATH) -> dict[str, list[str]]:
    return toggles.load_profiles(path)


@lru_cache(maxsize=16)
def _active(profile: str) -> toggles.ActiveBugs:
    return toggles.ActiveBugs(toggles.parse_profile(profile, BUGS, load_profiles()), BUGS)


def check_profile(profile: str) -> None:
    """Raise ValueError for unknown ids, so a bad BUG_PROFILE fails at startup."""
    _active(profile)


def bug_on(bug_id: str) -> bool:
    return _active(getattr(settings, "BUG_PROFILE", "none")).on(bug_id)
