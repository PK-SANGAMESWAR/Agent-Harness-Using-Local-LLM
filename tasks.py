"""Task runner (replaces `make` on Windows). Usage: uv run tasks.py <command> [extra args]."""

from __future__ import annotations

import os
import subprocess
import sys

PY = sys.executable
PYTEST = [PY, "-m", "pytest", "-q"]
COMPOSE = ["docker", "compose", "-f", "sut/docker-compose.yml"]

# name -> (compose service, env var carrying its BUG_PROFILE, health URL)
SUTS = {
    "shoplite": ("shoplite", "BUG_PROFILE", "http://127.0.0.1:8100/health"),
    "conduit": ("conduit", "CONDUIT_BUG_PROFILE", "http://127.0.0.1:8200/health"),
}
DEFAULT_SUT = "shoplite"


def sut_up_steps(sut: str) -> list[list[str]]:
    """Build and start one SUT, then wait for its /health."""
    service, _var, health = SUTS[sut]
    return [
        [*COMPOSE, "up", "-d", "--build", "--force-recreate", service],
        [PY, "scripts/wait_http.py", health, "90"],
    ]


# A step is an argv list; a string names another command (composite).
COMMANDS: dict[str, list[list[str] | str]] = {
    "init": [["uv", "sync"], [PY, "scripts/init_db.py"]],
    "test": [[*PYTEST, "-m", "not browser and not live and not sut"]],
    "test-browser": [[*PYTEST, "-m", "browser"]],
    "test-live": [[*PYTEST, "-m", "live"]],
    "lint": [[PY, "-m", "ruff", "check", "."], [PY, "-m", "ruff", "format", "--check", "."]],
    "check": ["test", "lint"],
    "sut-up": sut_up_steps(DEFAULT_SUT),  # `--sut` picks another app in main()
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

# Commands whose `--profile <name>` and `--sut <name>` options pick the app and its BUG_PROFILE.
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


def _take(rest: list[str], flag: str, default: str) -> str:
    if flag not in rest:
        return default
    i = rest.index(flag)
    if i + 1 >= len(rest):
        raise SystemExit(f"{flag} needs a value")
    value = rest[i + 1]
    del rest[i : i + 2]
    return value


def sut_name(args: list[str]) -> str:
    """The value of `--sut <name>` (default shoplite); validated against SUTS."""
    name = _take(list(args), "--sut", DEFAULT_SUT)
    if name not in SUTS:
        raise SystemExit(f"unknown sut {name!r}; choose from: {', '.join(SUTS)}")
    return name


def sut_env(args: list[str]) -> tuple[dict[str, str], list[str]]:
    """Split `--profile` and `--sut` out of args; return (env additions, remaining args)."""
    rest = list(args)
    sut = sut_name(rest)
    _take(rest, "--sut", DEFAULT_SUT)
    profile = _take(rest, "--profile", "none")
    return {SUTS[sut][1]: profile}, rest


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    name, extra = argv[0], argv[1:]
    steps = None
    if name in SUT_COMMANDS:
        steps = sut_up_steps(sut_name(extra))
        env, extra = sut_env(extra)
        os.environ.update(env)
        print(" ".join(f"{k}={v}" for k, v in env.items()), flush=True)
    for step in steps or plan(name, extra or None):
        print("$", " ".join(step), flush=True)
        code = subprocess.call(step)
        is_pytest = step[1:3] == ["-m", "pytest"]
        if code and not (is_pytest and code == NO_TESTS_COLLECTED):
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
