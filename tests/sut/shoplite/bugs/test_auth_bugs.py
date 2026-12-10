"""Verifying tests for auth-area toggles: each check passes on `none` and catches its bug."""

import pytest

from ..conftest import login


def both_ways(bug_id: str):
    return pytest.mark.parametrize(("profile", "correct"), [("none", True), (bug_id, False)])


@both_ways("b01")
def test_b01_session_ends_on_logout(make_client, profile, correct):
    client = make_client(profile)
    login(client)
    client.post("/logout")
    r = client.get("/orders", follow_redirects=False)
    assert (r.status_code == 303 and r.headers["location"].startswith("/login")) is correct


@both_ways("b02")
def test_b02_register_rejects_email_without_domain_suffix(make_client, profile, correct):
    data = {"name": "Dan", "email": "dan@shoplite", "password": "dan-pass-1"}
    r = make_client(profile).post("/register", data=data)
    assert ("valid email" in r.text) is correct


@both_ways("b03")
def test_b03_non_ascii_login_is_handled(make_client, profile, correct):
    client = make_client(profile, raise_errors=False)
    r = login(client, email="zoë@shoplite.test", password="whatever-1")
    assert (r.status_code == 401 and "Invalid email or password" in r.text) is correct


@both_ways("b04")
def test_b04_login_returns_to_requested_page(make_client, profile, correct):
    client = make_client(profile)
    form = client.get("/orders")  # redirected to the login form, carrying next
    assert form.url.path == "/login"
    r = client.post(
        f"/login?{form.url.query.decode()}",
        data={"email": "alice@shoplite.test", "password": "alice-pass"},
    )
    assert (r.url.path == "/orders") is correct


@both_ways("b05")
def test_b05_register_rejects_seven_char_password(make_client, profile, correct):
    data = {"name": "Dan", "email": "dan@shoplite.test", "password": "1234567"}
    r = make_client(profile).post("/register", data=data)
    assert ("at least 8 characters" in r.text) is correct
