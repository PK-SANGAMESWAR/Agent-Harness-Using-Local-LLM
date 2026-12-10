import re

import pytest

from sut.shoplite import store

from .conftest import login


def money(cents: int) -> str:
    return f"${cents / 100:,.2f}"


def total_of(html: str) -> str:
    match = re.search(r'<td class="total"[^>]*>([^<]+)</td>', html)
    assert match, "no cart total on page"
    return match.group(1)


def price(pid: int) -> int:
    return store.SEED_PRODUCTS[pid - 1][2]


def stock(pid: int) -> int:
    return store.SEED_PRODUCTS[pid - 1][3]


@pytest.fixture
def alice(shop_client):
    login(shop_client)
    return shop_client


def add(client, pid: int, qty: int = 1):
    return client.post("/cart/add", data={"product_id": pid, "quantity": qty})


def test_cart_requires_login(shop_client):
    r = shop_client.get("/cart", follow_redirects=False)
    assert r.headers["location"] == "/login?next=/cart"


def test_product_page_has_labelled_add_to_cart_form(shop_client):
    html = shop_client.get("/products/1").text
    assert 'action="/cart/add"' in html and 'for="quantity"' in html


def test_empty_cart_message(alice):
    assert "Your cart is empty" in alice.get("/cart").text


def test_add_shows_line_and_total(alice):
    html = add(alice, 1).text
    assert store.SEED_PRODUCTS[0][0] in html
    assert total_of(html) == money(price(1))


def test_adding_same_product_merges_quantity(alice):
    add(alice, 2)
    html = add(alice, 2).text
    assert 'value="2"' in html
    assert total_of(html) == money(2 * price(2))


def test_total_is_sum_of_lines(alice):
    add(alice, 1)
    add(alice, 3)
    html = alice.post("/cart/update", data={"product_id": 3, "quantity": 3}).text
    assert total_of(html) == money(price(1) + 3 * price(3))


def test_update_to_zero_removes_line(alice):
    add(alice, 1)
    html = alice.post("/cart/update", data={"product_id": 1, "quantity": 0}).text
    assert "Your cart is empty" in html


def test_remove_line(alice):
    add(alice, 1)
    add(alice, 2)
    html = alice.post("/cart/remove", data={"product_id": 1}).text
    assert store.SEED_PRODUCTS[0][0] not in html.split("<main>")[1]
    assert store.SEED_PRODUCTS[1][0] in html


def test_cannot_exceed_stock(alice):
    html = add(alice, 1, stock(1) + 1).text
    assert f"Only {stock(1)} in stock" in html
    assert "Your cart is empty" in alice.get("/cart").text


@pytest.mark.parametrize("qty", [0, -2])
def test_add_rejects_non_positive_quantity(alice, qty):
    html = add(alice, 1, qty).text
    assert "Quantity must be at least 1" in html


def test_add_unknown_product_is_404(alice):
    assert add(alice, 999).status_code == 404


def test_nav_count_is_total_quantity(alice):
    add(alice, 1, 2)
    add(alice, 2, 1)
    assert "Cart (3)" in alice.get("/").text


def test_carts_are_per_user(make_client):
    client = make_client()
    login(client)
    add(client, 1)
    client.post("/logout")
    login(client, "bob@shoplite.test", "bob-pass")
    assert "Your cart is empty" in client.get("/cart").text
