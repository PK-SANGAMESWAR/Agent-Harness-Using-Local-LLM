"""Verifying tests for profile, admin, a11y, visual and performance toggles."""

import time

import pytest

from ..conftest import login
from .html_checks import unlabelled_fields

ALICE = {"name": "Alice Archer", "email": "alice@shoplite.test"}
NEW_PRODUCT = {"name": "Bench", "category": "garden", "price": "10", "description": ""}


def both_ways(bug_id: str):
    return pytest.mark.parametrize(("profile", "correct"), [("none", True), (bug_id, False)])


def alice(make_client, profile, **kw):
    client = make_client(profile, **kw)
    login(client)
    return client


@both_ways("b24")
def test_b24_profile_name_change_is_saved(make_client, profile, correct):
    client = alice(make_client, profile)
    client.post("/profile", data=ALICE | {"name": "Alice Ash"})
    assert ("Alice Ash" in client.get("/").text) is correct


@both_ways("b25")
def test_b25_password_change_checks_current(make_client, profile, correct):
    client = alice(make_client, profile)
    data = {"current": "wrong-pass", "new": "fresh-pass-1", "confirm": "fresh-pass-1"}
    r = client.post("/profile/password", data=data)
    assert ("Current password is incorrect" in r.text) is correct


@both_ways("b26")
def test_b26_admin_is_for_admins_only(make_client, profile, correct):
    client = alice(make_client, profile)
    hidden = 'href="/admin/products"' not in client.get("/").text
    forbidden = client.get("/admin/products").status_code == 403
    assert (hidden and forbidden) is correct


@both_ways("b27")
def test_b27_admin_rejects_negative_stock(make_client, profile, correct):
    client = make_client(profile)
    login(client, "admin@shoplite.test", "admin-pass")
    r = client.post("/admin/products/new", data=NEW_PRODUCT | {"stock": "-5"})
    assert ("Stock must be a whole number of 0 or more" in r.text) is correct


@both_ways("b28")
def test_b28_register_fields_are_labelled(make_client, profile, correct):
    html = make_client(profile).get("/register").text
    assert (unlabelled_fields(html) == []) is correct


@pytest.mark.browser
@both_ways("b29")
def test_b29_mobile_header_does_not_cover_heading(shop_server, page, profile, correct):
    page.set_viewport_size({"width": 375, "height": 740})
    page.goto(f"{shop_server(profile)}/products")
    header = page.locator("header.site-header").bounding_box()
    heading = page.get_by_role("heading", level=1).bounding_box()
    overlaps = header["y"] + header["height"] > heading["y"]
    assert (not overlaps) is correct


@both_ways("b30")
def test_b30_product_page_answers_within_3s(make_client, profile, correct):
    client = make_client(profile)
    start = time.perf_counter()
    client.get("/products/2")
    assert (time.perf_counter() - start < 3.0) is correct
