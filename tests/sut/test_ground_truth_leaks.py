"""Rule 3: agents never see eval ground truth. Static half: no served file names a bug id.

The rendered-page half lives next to each SUT's fixtures (shoplite/test_leaks.py,
conduit/test_leaks.py) and uses the same helpers from `leaks.py`.
"""

from pathlib import Path

from scripts.seed_eval_bugs import SUTS

from .leaks import file_leaks, leak_pattern

SUT_ROOT = Path(__file__).resolve().parents[2] / "sut"


def test_no_bug_id_in_templates_or_static_of_any_sut():
    for name, (registry, _profiles) in SUTS().items():
        assert file_leaks(SUT_ROOT / name, registry) == [], name


def test_scanner_catches_a_planted_leak(tmp_path):
    (tmp_path / "templates").mkdir()
    (tmp_path / "templates" / "x.html").write_text("<p class='b07'>hi</p>", encoding="utf-8")
    assert len(file_leaks(tmp_path, ["b07", "b08"])) == 1
    assert file_leaks(tmp_path, ["b09"]) == []
    assert leak_pattern(["c01"]).search("X-Bug: c01")
