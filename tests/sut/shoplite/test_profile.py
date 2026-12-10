import pytest

from .conftest import login

PROFILE = {"name": "Alice Archer", "email": "alice@shoplite.test"}


@pytest.fixture
def alice(shop_client):
    login(shop_client)
    return shop_client


def test_profile_requires_login(shop_client):
    r = shop_client.get("/profile", follow_redirects=False)
    assert r.headers["location"] == "/login?next=/profile"


def test_profile_form_is_prefilled(alice):
    html = alice.get("/profile").text
    assert 'value="Alice Archer"' in html and 'value="alice@shoplite.test"' in html


def test_name_change_persists(alice):
    alice.post("/profile", data=PROFILE | {"name": "Alice Ash"})
    assert "Alice Ash" in alice.get("/").text


def test_email_change_keeps_password_working(alice):
    alice.post("/profile", data=PROFILE | {"email": "ali@shoplite.test"})
    alice.post("/logout")
    r = login(alice, "ali@shoplite.test", "alice-pass")
    assert 'action="/logout"' in r.text


@pytest.mark.parametrize(
    ("fields", "error"),
    [
        ({"name": ""}, "Name is required"),
        ({"email": "nope"}, "valid email"),
        ({"email": "bob@shoplite.test"}, "already registered"),
    ],
)
def test_profile_rejects_bad_input(alice, fields, error):
    r = alice.post("/profile", data=PROFILE | fields)
    assert r.status_code == 422 and error in r.text
    assert "Alice Archer" in alice.get("/").text


def change_password(client, current="alice-pass", new="fresh-pass-1", confirm=None):
    data = {"current": current, "new": new, "confirm": new if confirm is None else confirm}
    return client.post("/profile/password", data=data)


def test_password_change_takes_effect(alice):
    assert "Password changed" in change_password(alice).text
    alice.post("/logout")
    assert "Invalid email or password" in login(alice).text
    assert 'action="/logout"' in login(alice, password="fresh-pass-1").text


@pytest.mark.parametrize(
    ("kwargs", "error"),
    [
        ({"current": "wrong-pass"}, "Current password is incorrect"),
        ({"confirm": "different-1"}, "Passwords do not match"),
        ({"new": "short"}, "at least 8 characters"),
    ],
)
def test_password_change_rejects_bad_input(alice, kwargs, error):
    r = change_password(alice, **kwargs)
    assert r.status_code == 422 and error in r.text
    alice.post("/logout")
    assert 'action="/logout"' in login(alice).text
