"""Task runner (replaces `make` on Windows). Usage: uv run tasks.py <command> [extra args]."""

from __future__ import annotations

import subprocess
import sys

PY = sys.executable
PYTEST = [PY, "-m", "pytest", "-q"]

# A step is an argv list; a string names another command (composite).
COMMANDS: dict[str, list[list[str] | str]] = {
    "init": [["uv", "sync"], [PY, "scripts/init_db.py"]],
    "test": [[*PYTEST, "-m", "not browser and not live"]],
    "test-browser": [[*PYTEST, "-m", "browser"]],
    "test-live": [[*PYTEST, "-m", "live"]],
    "lint": [[PY, "-m", "ruff", "check", "."], [PY, "-m", "ruff", "format", "--check", "."]],
    "check": ["test", "lint"],
}

# pytest exits 5 when a marker selects no tests; that's not a failure here.
NO_TESTS_COLLECTED = 5


def plan(name: str, extra: list[str] | None = None) -> list[list[str]]:
    """Expand a command into the argv steps it runs; extra args go to the last step."""
    if name not in COMMANDS:
        raise SystemExit(f"unknown command {name!r}; choose from: {', '.join(COMMANDS)}")
    steps: list[list[str]] = []
    for step in COMMANDS[name]:
        steps.extend(plan(step) if isinstance(step, str) else [list(step)])
    if extra:
        steps[-1] = steps[-1] + extra
    return steps


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    for step in plan(argv[0], argv[1:]):
        print("$", " ".join(step), flush=True)
        code = subprocess.call(step)
        is_pytest = step[1:3] == ["-m", "pytest"]
        if code and not (is_pytest and code == NO_TESTS_COLLECTED):
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
