"""Verifying tests for checkout toggles (multi-step: product, add, cart, checkout, submit)."""

import re
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from sut.shoplite import store

from ..conftest import login

ADDRESS = {
    "full_name": "Alice Archer",
    "address": "1 High St",
    "city": "Leeds",
    "postcode": "LS1 4AB",
}


def both_ways(bug_id: str):
    return pytest.mark.parametrize(("profile", "correct"), [("none", True), (bug_id, False)])


def shopper(make_client, profile, who=("alice@shoplite.test", "alice-pass"), **kw):
    client = make_client(profile, **kw)
    login(client, *who)
    client.post("/cart/add", data={"product_id": 3, "quantity": 2})
    return client


@both_ways("b18")
def test_b18_postcode_needs_three_characters(make_client, profile, correct):
    r = shopper(make_client, profile).post("/checkout", data=ADDRESS | {"postcode": "X"})
    assert ("Enter a valid postcode" in r.text) is correct


@both_ways("b19")
def test_b19_double_submit_places_one_order(shop_server, profile, correct):
    base = shop_server(profile, payment_delay_s=0.25)
    with httpx.Client(base_url=base) as c:
        c.post("/login", data={"email": "alice@shoplite.test", "password": "alice-pass"})
        c.post("/cart/add", data={"product_id": 3, "quantity": 1})
        cookies = dict(c.cookies)

    def submit(_):
        with httpx.Client(base_url=base, cookies=cookies) as c:
            return c.post("/checkout", data=ADDRESS).status_code

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(submit, range(2)))
    with httpx.Client(base_url=base, cookies=cookies) as c:
        orders = set(re.findall(r'href="/orders/(\d+)"', c.get("/orders").text))
    assert (len(orders) == 1) is correct


@both_ways("b20")
def test_b20_order_reduces_stock(make_client, profile, correct):
    client = shopper(make_client, profile)
    client.post("/checkout", data=ADDRESS)
    stock = store.SEED_PRODUCTS[2][3]
    assert (f"{stock - 2} in stock" in client.get("/products/3").text) is correct


@both_ways("b21")
def test_b21_emoji_in_name_is_accepted(make_client, profile, correct):
    client = shopper(make_client, profile, raise_errors=False)
    r = client.post("/checkout", data=ADDRESS | {"full_name": "Zoë 🚀 Archer"})
    assert (r.status_code == 200 and r.url.path.startswith("/orders/")) is correct


@both_ways("b22")
def test_b22_order_history_is_private(make_client, profile, correct):
    client = shopper(make_client, profile, who=("bob@shoplite.test", "bob-pass"))
    client.post("/checkout", data=ADDRESS | {"full_name": "Bob Baker"})
    client.post("/logout")
    login(client)
    assert ('href="/orders/1"' not in client.get("/orders").text) is correct


@both_ways("b23")
def test_b23_checkout_keeps_values_after_error(make_client, profile, correct):
    r = shopper(make_client, profile).post("/checkout", data=ADDRESS | {"postcode": ""})
    assert ('value="1 High St"' in r.text) is correct
