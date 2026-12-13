import re
from pathlib import Path

CONDUIT = Path(__file__).resolve().parents[3] / "sut" / "conduit"
COMMIT = "1498a120fe5c60a8e576388105cee4629ab1342f"


def test_upstream_license_is_kept():
    text = (CONDUIT / "LICENSE").read_text(encoding="utf-8")
    assert text.startswith("MIT License") and "Dan Jacob" in text


def test_pinned_commit_recorded_in_notice_and_upstream():
    for name in ("NOTICE", "UPSTREAM.md"):
        assert COMMIT in (CONDUIT / name).read_text(encoding="utf-8"), name
    upstream = (CONDUIT / "UPSTREAM.md").read_text(encoding="utf-8")
    assert re.search(r"## Local changes", upstream)
