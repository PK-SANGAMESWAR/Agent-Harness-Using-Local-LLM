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

BUGS: dict[str, Bug] = bug_registry(
    Bug(id="c01", category="auth", steps_to_reach=3,
        description="Any signed-in user sees Edit Article on someone else's article and can save changes to it."),
    Bug(id="c02", category="validation", steps_to_reach=2,
        description="Sign-up accepts passwords the listed rules forbid (too short, all digits, too common)."),
    Bug(id="c03", category="functional", steps_to_reach=1,
        description="Clicking a Popular Tag still lists every article instead of only those with the tag."),
    Bug(id="c04", category="persistence", steps_to_reach=4,
        description="Editing an article saves the text but silently drops any tag changes."),
    Bug(id="c05", category="error_handling", steps_to_reach=3,
        description="Posting a comment containing an emoji or other non-Latin-1 character fails with a server error."),
    Bug(id="c06", category="ui_state", steps_to_reach=2, needs_browser=True,
        description="After clicking Favorite the counter shows the old number until the page is reloaded."),
    Bug(id="c07", category="functional", steps_to_reach=2,
        description="Your Feed lists the signed-in user's own articles instead of those of the authors they follow."),
    Bug(id="c08", category="auth", steps_to_reach=3,
        description="Every comment shows a delete icon, and deleting someone else's comment succeeds."),
    Bug(id="c09", category="performance", steps_to_reach=1,
        description="The home page takes over three seconds to respond."),
    Bug(id="c10", category="a11y", steps_to_reach=1, needs_browser=True,
        description="The comment box has no accessible name for screen readers."),
)  # fmt: skip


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
