import pytest

from sut.shoplite import store

from .conftest import login

ADDRESS = {
    "full_name": "Alice Archer",
    "address": "1 High St",
    "city": "Leeds",
    "postcode": "LS1 4AB",
}


def money(cents: int) -> str:
    return f"${cents / 100:,.2f}"


@pytest.fixture
def alice(shop_client):
    login(shop_client)
    return shop_client


def fill_cart(client, items=((1, 2), (5, 1))):
    for pid, qty in items:
        client.post("/cart/add", data={"product_id": pid, "quantity": qty})
    return sum(store.SEED_PRODUCTS[pid - 1][2] * qty for pid, qty in items)


def count(client, sql: str, *args) -> int:
    with store.connect(client.app.state.db_path) as conn:
        return conn.execute(sql, args).fetchone()[0]


def test_checkout_requires_login(shop_client):
    r = shop_client.get("/checkout", follow_redirects=False)
    assert r.headers["location"] == "/login?next=/checkout"


def test_empty_cart_sends_back_to_cart(alice):
    r = alice.get("/checkout")
    assert r.url.path == "/cart" and "Your cart is empty" in r.text


def test_checkout_form_shows_summary_and_labelled_fields(alice):
    total = fill_cart(alice)
    html = alice.get("/checkout").text
    assert money(total) in html
    for field in ADDRESS:
        assert f'for="{field}"' in html


def test_place_order_confirms_and_clears_cart(alice):
    total = fill_cart(alice)
    stock_before = store.SEED_PRODUCTS[0][3]
    r = alice.post("/checkout", data=ADDRESS)
    assert r.url.path == "/orders/1"
    assert "Your order #1 has been placed" in r.text
    assert money(total) in r.text
    assert count(alice, "SELECT COUNT(*) FROM cart_items") == 0
    assert count(alice, "SELECT stock FROM products WHERE id = 1") == stock_before - 2
    assert count(alice, "SELECT total_cents FROM orders WHERE id = 1") == total


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("full_name", "", "Full name is required"),
        ("address", "  ", "Address is required"),
        ("city", "", "City is required"),
        ("postcode", "", "Enter a valid postcode"),
        ("postcode", "!!", "Enter a valid postcode"),
    ],
)
def test_invalid_address_is_rejected_and_values_kept(alice, field, value, error):
    fill_cart(alice)
    r = alice.post("/checkout", data=ADDRESS | {field: value})
    assert r.status_code == 422 and error in r.text
    kept = next(k for k in ADDRESS if k != field)
    assert f'value="{ADDRESS[kept]}"' in r.text
    assert count(alice, "SELECT COUNT(*) FROM orders") == 0


def test_stock_is_rechecked_at_checkout(alice):
    fill_cart(alice, ((1, 2),))
    with store.connect(alice.app.state.db_path) as conn:
        conn.execute("UPDATE products SET stock = 1 WHERE id = 1")
    r = alice.post("/checkout", data=ADDRESS)
    assert r.status_code == 409 and "no longer has enough stock" in r.text
    assert count(alice, "SELECT COUNT(*) FROM orders") == 0


def test_order_history_lists_orders(alice):
    fill_cart(alice)
    alice.post("/checkout", data=ADDRESS)
    html = alice.get("/orders").text
    assert 'href="/orders/1"' in html


def test_order_detail_lists_lines(alice):
    fill_cart(alice)
    html = alice.post("/checkout", data=ADDRESS).text
    assert store.SEED_PRODUCTS[0][0] in html and store.SEED_PRODUCTS[4][0] in html


def test_orders_are_private(make_client):
    client = make_client()
    login(client)
    fill_cart(client)
    client.post("/checkout", data=ADDRESS)
    client.post("/logout")
    login(client, "bob@shoplite.test", "bob-pass")
    assert client.get("/orders/1").status_code == 404
    assert 'href="/orders/1"' not in client.get("/orders").text
