import pytest
from fastapi import APIRouter, Depends

from sut.shoplite.web import require_user

from .conftest import login


def test_login_form_has_labelled_fields(shop_client):
    html = shop_client.get("/login").text
    assert 'for="email"' in html and 'for="password"' in html


def test_valid_login_redirects_and_shows_user(shop_client):
    r = login(shop_client)
    assert r.status_code == 200 and r.url.path == "/"
    assert "Alice Archer" in r.text
    assert 'action="/logout"' in r.text


def test_wrong_password_shows_error_and_stays_logged_out(shop_client):
    r = login(shop_client, password="nope")
    assert "Invalid email or password" in r.text
    assert 'action="/logout"' not in shop_client.get("/").text


def test_login_honours_local_next_only(shop_client):
    r = shop_client.post(
        "/login?next=/products",
        data={"email": "alice@shoplite.test", "password": "alice-pass"},
        follow_redirects=False,
    )
    assert r.headers["location"] == "/products"
    shop_client.post("/logout")
    r = shop_client.post(
        "/login?next=https://evil.test/",
        data={"email": "alice@shoplite.test", "password": "alice-pass"},
        follow_redirects=False,
    )
    assert r.headers["location"] == "/"


def test_logout_ends_session(shop_client):
    login(shop_client)
    r = shop_client.post("/logout")
    assert r.url.path == "/"
    assert 'action="/logout"' not in r.text


def test_register_creates_account_and_logs_in(shop_client):
    r = shop_client.post(
        "/register",
        data={"name": "Cara Cole", "email": "cara@shoplite.test", "password": "cara-pass-1"},
    )
    assert "Cara Cole" in r.text
    shop_client.post("/logout")
    assert "Cara Cole" in login(shop_client, "cara@shoplite.test", "cara-pass-1").text


@pytest.mark.parametrize(
    ("fields", "error"),
    [
        ({"email": "alice@shoplite.test"}, "already registered"),
        ({"email": "not-an-email"}, "valid email"),
        ({"password": "short"}, "at least 8 characters"),
        ({"name": "   "}, "Name is required"),
    ],
)
def test_register_rejects_bad_input(shop_client, fields, error):
    data = {"name": "Dan", "email": "dan@shoplite.test", "password": "dan-pass-1"} | fields
    r = shop_client.post("/register", data=data)
    assert error in r.text
    assert 'action="/logout"' not in r.text


def test_require_user_redirects_to_login_with_next(shop_client):
    router = APIRouter()

    @router.get("/members-only")
    def members_only(user=Depends(require_user)):
        return {"email": user["email"]}

    shop_client.app.include_router(router)
    r = shop_client.get("/members-only", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/login?next=/members-only"
    login(shop_client)
    assert shop_client.get("/members-only").json() == {"email": "alice@shoplite.test"}


def test_form_post_when_logged_out_returns_to_referring_page(shop_client):
    r = shop_client.post(
        "/cart/add",
        data={"product_id": 1, "quantity": 1},
        headers={"referer": "http://testserver/products/1"},
        follow_redirects=False,
    )
    assert r.headers["location"] == "/login?next=/products/1"


def test_form_post_without_referer_returns_home(shop_client):
    r = shop_client.post("/cart/add", data={"product_id": 1}, follow_redirects=False)
    assert r.headers["location"] == "/login?next=/"


def test_get_redirect_keeps_query_string(shop_client):
    r = shop_client.get("/orders?page=2", follow_redirects=False)
    assert r.headers["location"] == "/login?next=/orders%3Fpage%3D2"
