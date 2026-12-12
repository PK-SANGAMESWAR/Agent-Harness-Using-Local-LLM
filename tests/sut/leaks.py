"""Shared checks that no seeded-bug identifier reaches anything an agent can read."""

import re
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

TEXT_SUFFIXES = {".html", ".css", ".js", ".txt", ".svg", ".json", ".md"}
LEAK_WORDS = ("BUG_PROFILE", "eval_bugs")
LINK = re.compile(r"""(?:href|action|hx-get|src)=["'](/[^"'#]*)""")


def leak_pattern(ids: Iterable[str]) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(sorted(ids)) + r")\b|" + "|".join(LEAK_WORDS))


def served_files(root: Path) -> list[Path]:
    """Templates and static assets, minus vendored third-party bundles."""
    found = []
    for sub in ("templates", "static"):
        for p in (root / sub).rglob("*"):
            if p.is_file() and p.suffix in TEXT_SUFFIXES and "vendor" not in p.parts:
                found.append(p)
    return found


def file_leaks(root: Path, ids: Iterable[str]) -> list[str]:
    pattern = leak_pattern(ids)
    return [
        str(p)
        for p in served_files(root)
        if pattern.search(p.read_text(encoding="utf-8", errors="ignore"))
    ]


def response_leaks(
    path: str, status: int, headers: Mapping[str, str], body: str, pattern: re.Pattern
) -> list[str]:
    leaks = []
    for name, value in headers.items():
        if pattern.search(name) or pattern.search(value):
            leaks.append(f"{path} header {name}")
    if pattern.search(body):
        leaks.append(f"{path} body ({status})")
    return leaks


def crawl(
    fetch: Callable[[str], tuple[int, Mapping[str, str], str]],
    pattern: re.Pattern,
    start: Iterable[str],
    limit: int = 80,
    skip: tuple[str, ...] = ("/logout", "/__sut", "/static/", "/admin/"),
) -> tuple[list[str], list[str]]:
    """Breadth-first GET over same-origin links. Returns (visited paths, leaks)."""
    queue, seen, leaks = list(start), set(), []
    while queue and len(seen) < limit:
        path = queue.pop(0)
        if path in seen or any(path.startswith(s) for s in skip):
            continue
        seen.add(path)
        status, headers, body = fetch(path)
        leaks += response_leaks(path, status, headers, body, pattern)
        queue += [m for m in LINK.findall(body) if m not in seen]
    return sorted(seen), leaks
