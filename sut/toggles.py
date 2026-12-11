"""Seeded-bug toggles shared by every system under test. Eval ground truth: never agent-visible.

Each SUT keeps its own registry (`BUGS`) and `profiles.yaml`; code sites branch on
`<active>.on("<id>")`, with the correct behaviour as the default path.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

Category = Literal[
    "functional", "validation", "persistence", "error_handling", "ui_state",
    "race", "auth", "a11y", "visual", "performance",
]  # fmt: skip


class Bug(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    category: Category
    description: str  # user-visible symptom, one sentence
    steps_to_reach: int  # UI steps from a logged-in start
    needs_browser: bool = False


def bug_registry(*items: Bug) -> dict[str, Bug]:
    registry: dict[str, Bug] = {}
    for bug in items:
        if bug.id in registry:
            raise ValueError(f"duplicate bug id {bug.id}")
        registry[bug.id] = bug
    return registry


def load_profiles(path: Path) -> dict[str, list[str]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {name: list(ids or []) for name, ids in data.items()}


def parse_profile(
    raw: str, registry: Mapping[str, Bug], profiles: Mapping[str, Iterable[str]]
) -> frozenset[str]:
    """`none` | `all` | a named profile (v1, v2) | comma-separated ids. Unknown ids raise."""
    text = raw.strip().lower()
    if text in ("", "none"):
        return frozenset()
    if text == "all":
        return frozenset(registry)
    ids = profiles[text] if text in profiles else [p.strip() for p in text.split(",")]
    unknown = sorted(set(ids) - set(registry))
    if unknown:
        raise ValueError(f"unknown bug ids in BUG_PROFILE: {', '.join(unknown)}")
    return frozenset(ids)


class ActiveBugs:
    def __init__(self, active: frozenset[str], registry: Mapping[str, Bug]) -> None:
        self._active = active
        self._registry = registry

    def on(self, bug_id: str) -> bool:
        if bug_id not in self._registry:
            raise KeyError(f"unregistered bug id {bug_id!r}")
        return bug_id in self._active
