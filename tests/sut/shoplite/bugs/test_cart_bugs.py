"""Verifying tests for cart toggles (all need 3+ steps: product, add, cart)."""

import re

import pytest

from sut.shoplite import store

from ..conftest import login

STOCK_3, STOCK_17 = 1, 3  # product ids by seeded stock level


def both_ways(bug_id: str):
    return pytest.mark.parametrize(("profile", "correct"), [("none", True), (bug_id, False)])


def alice(make_client, profile, **kw):
    client = make_client(profile, **kw)
    login(client)
    return client


def add(client, pid, qty=1):
    return client.post("/cart/add", data={"product_id": pid, "quantity": qty})


def update(client, pid, qty):
    return client.post("/cart/update", data={"product_id": pid, "quantity": qty})


def qty_in_cart(client, pid) -> int | None:
    m = re.search(rf'id="qty-{pid}"[^>]*value="(\d+)"', client.get("/cart").text)
    return int(m.group(1)) if m else None


def test_seed_stock_levels_assumed_here():
    assert store.SEED_PRODUCTS[STOCK_3 - 1][3] == 3
    assert store.SEED_PRODUCTS[STOCK_17 - 1][3] == 17


@both_ways("b12")
def test_b12_total_counts_quantities(make_client, profile, correct):
    client = alice(make_client, profile)
    html = add(client, STOCK_17, 2).text
    expected = f"${2 * store.SEED_PRODUCTS[STOCK_17 - 1][2] / 100:,.2f}"
    assert (f'data-testid="cart-total">{expected}<' in html) is correct


@both_ways("b13")
def test_b13_quantity_of_ten_or_more_is_saved(make_client, profile, correct):
    client = alice(make_client, profile)
    add(client, STOCK_17)
    update(client, STOCK_17, 12)
    assert (qty_in_cart(client, STOCK_17) == 12) is correct


@both_ways("b14")
def test_b14_update_respects_stock(make_client, profile, correct):
    client = alice(make_client, profile)
    add(client, STOCK_3)
    update(client, STOCK_3, 5)
    assert (qty_in_cart(client, STOCK_3) == 1) is correct


@both_ways("b15")
def test_b15_remove_only_removes_that_line(make_client, profile, correct):
    client = alice(make_client, profile)
    add(client, 1)
    add(client, 2)
    client.post("/cart/remove", data={"product_id": 1})
    assert (qty_in_cart(client, 2) == 1) is correct


@both_ways("b16")
def test_b16_huge_quantity_is_handled(make_client, profile, correct):
    client = alice(make_client, profile, raise_errors=False)
    add(client, STOCK_17)
    r = update(client, STOCK_17, 10**20)
    assert (r.status_code == 200 and "Only 17 in stock" in r.text) is correct


@both_ways("b17")
def test_b17_nav_count_follows_removals(make_client, profile, correct):
    client = alice(make_client, profile)
    add(client, 1)
    add(client, 2)
    html = client.post("/cart/remove", data={"product_id": 1}).text
    assert ("Cart (1)" in html) is correct
