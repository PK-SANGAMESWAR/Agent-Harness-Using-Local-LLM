import sys

import pytest

import tasks


def test_every_documented_command_has_a_plan():
    for name in ["init", "test", "test-browser", "test-live", "lint", "check"]:
        assert tasks.plan(name), name


def test_check_is_test_then_lint():
    assert tasks.plan("check") == tasks.plan("test") + tasks.plan("lint")


def test_unit_suite_excludes_browser_and_live():
    (argv,) = tasks.plan("test")
    assert argv[:3] == [sys.executable, "-m", "pytest"]
    assert "not browser and not live and not sut" in argv


def test_unknown_command_is_rejected():
    with pytest.raises(SystemExit):
        tasks.plan("deploy")


def test_extra_args_pass_through_to_last_step():
    steps = tasks.plan("test", ["-k", "tasks"])
    assert steps[-1][-2:] == ["-k", "tasks"]


def test_sut_up_builds_starts_and_waits_for_health():
    steps = tasks.plan("sut-up")
    assert steps[0][:2] == ["docker", "compose"] and "up" in steps[0]
    assert steps[-1][1] == "scripts/wait_http.py"


def test_sut_profile_option_becomes_bug_profile_env():
    assert tasks.sut_env(["--profile", "v1"]) == ({"BUG_PROFILE": "v1"}, [])
    assert tasks.sut_env([]) == ({"BUG_PROFILE": "none"}, [])


def test_sut_option_selects_service_profile_variable_and_health_url():
    assert tasks.sut_name(["--sut", "conduit"]) == "conduit"
    assert tasks.sut_name([]) == "shoplite"
    assert tasks.sut_env(["--sut", "conduit", "--profile", "v1"]) == (
        {"CONDUIT_BUG_PROFILE": "v1"},
        [],
    )
    steps = tasks.sut_up_steps("conduit")
    assert steps[0][-1] == "conduit" and "up" in steps[0]
    assert steps[1][1:3] == ["scripts/wait_http.py", "http://127.0.0.1:8200/health"]


def test_unknown_sut_is_rejected():
    with pytest.raises(SystemExit):
        tasks.sut_name(["--sut", "nope"])
