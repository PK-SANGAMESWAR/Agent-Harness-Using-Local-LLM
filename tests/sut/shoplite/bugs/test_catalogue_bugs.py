"""Verifying tests for catalogue and search toggles."""

import time

import pytest

from sut.shoplite import store

from .html_checks import unlabelled_fields


def both_ways(bug_id: str):
    return pytest.mark.parametrize(("profile", "correct"), [("none", True), (bug_id, False)])


@both_ways("b06")
def test_b06_pages_show_every_product_once(make_client, profile, correct):
    client = make_client(profile)
    seen = []
    for page in (1, 2, 3):
        html = client.get(f"/products?page={page}").text
        seen += [p[0] for p in store.SEED_PRODUCTS if f">{p[0]}<" in html]
    assert (sorted(seen) == sorted(p[0] for p in store.SEED_PRODUCTS)) is correct


@both_ways("b07")
def test_b07_search_ignores_case(make_client, profile, correct):
    html = make_client(profile).get("/search?q=LAMP").text
    assert ("Desk Lamp" in html) is correct


@both_ways("b08")
def test_b08_search_with_apostrophe(make_client, profile, correct):
    r = make_client(profile, raise_errors=False).get("/search?q=o'clock")
    assert (r.status_code == 200 and "No products match" in r.text) is correct


@both_ways("b09")
def test_b09_search_answers_within_3s(make_client, profile, correct):
    client = make_client(profile)
    start = time.perf_counter()
    client.get("/search?q=kettle")
    assert (time.perf_counter() - start < 3.0) is correct


@both_ways("b10")
def test_b10_product_form_fields_are_labelled(make_client, profile, correct):
    html = make_client(profile).get("/products/1").text
    assert (unlabelled_fields(html) == []) is correct


@pytest.mark.browser
@both_ways("b11")
def test_b11_add_to_cart_stays_enabled_for_valid_quantity(shop_server, page, profile, correct):
    page.goto(f"{shop_server(profile)}/products/1")
    page.get_by_label("Quantity").fill("2")
    assert page.get_by_role("button", name="Add to cart").is_enabled() is correct
