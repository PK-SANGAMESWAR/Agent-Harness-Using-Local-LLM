"""Task runner (replaces `make` on Windows). Usage: uv run tasks.py <command> [extra args]."""

from __future__ import annotations

import os
import subprocess
import sys

PY = sys.executable
PYTEST = [PY, "-m", "pytest", "-q"]
COMPOSE = ["docker", "compose", "-f", "sut/docker-compose.yml"]
SHOPLITE_URL = "http://127.0.0.1:8100"

# A step is an argv list; a string names another command (composite).
COMMANDS: dict[str, list[list[str] | str]] = {
    "init": [["uv", "sync"], [PY, "scripts/init_db.py"]],
    "test": [[*PYTEST, "-m", "not browser and not live and not sut"]],
    "test-browser": [[*PYTEST, "-m", "browser"]],
    "test-live": [[*PYTEST, "-m", "live"]],
    "lint": [[PY, "-m", "ruff", "check", "."], [PY, "-m", "ruff", "format", "--check", "."]],
    "check": ["test", "lint"],
    "sut-up": [
        [*COMPOSE, "up", "-d", "--build", "--force-recreate"],
        [PY, "scripts/wait_http.py", f"{SHOPLITE_URL}/health", "90"],
    ],
    "sut-down": [[*COMPOSE, "down"]],
    "sut-coverage": [
        [*COMPOSE, "stop"],
        [
            PY,
            "-m",
            "coverage",
            "combine",
            "--keep",
            "--data-file=data/coverage/.coverage",
            "data/coverage",
        ],
        [PY, "-m", "coverage", "report", "--data-file=data/coverage/.coverage"],
    ],
    "test-sut": [[*PYTEST, "-m", "sut"]],
}

# Commands whose `--profile <name>` option sets BUG_PROFILE for docker compose.
SUT_COMMANDS = {"sut-up"}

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


def sut_env(args: list[str]) -> tuple[dict[str, str], list[str]]:
    """Split `--profile <name>` out of args; return (env additions, remaining args)."""
    rest, profile = list(args), "none"
    if "--profile" in rest:
        i = rest.index("--profile")
        profile = rest[i + 1]
        del rest[i : i + 2]
    return {"BUG_PROFILE": profile}, rest


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    name, extra = argv[0], argv[1:]
    if name in SUT_COMMANDS:
        env, extra = sut_env(extra)
        os.environ.update(env)
        print(f"BUG_PROFILE={env['BUG_PROFILE']}", flush=True)
    for step in plan(name, extra or None):
        print("$", " ".join(step), flush=True)
        code = subprocess.call(step)
        is_pytest = step[1:3] == ["-m", "pytest"]
        if code and not (is_pytest and code == NO_TESTS_COLLECTED):
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
