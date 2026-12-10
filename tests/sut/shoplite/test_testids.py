"""About half the pages carry data-testid on key elements, so locator quality varies (PLAN 0)."""

from .conftest import login

ADDRESS = {"full_name": "A A", "address": "1 St", "city": "Leeds", "postcode": "LS1 4AB"}

WITH_TESTIDS = {"/products", "/products/1", "/cart", "/checkout", "/login", "/orders/1",
                "/admin/products"}  # fmt: skip
WITHOUT_TESTIDS = {"/", "/search?q=lamp", "/register", "/orders", "/profile",
                   "/admin/products/new"}  # fmt: skip


def page_html(make_client) -> dict[str, str]:
    anon, alice, admin = make_client(), make_client(), make_client()
    login(alice)
    alice.post("/cart/add", data={"product_id": 1, "quantity": 1})
    pages = {p: anon.get(p).text for p in ("/", "/products", "/products/1", "/search?q=lamp",
                                           "/login", "/register")}  # fmt: skip
    pages["/cart"] = alice.get("/cart").text
    pages["/checkout"] = alice.get("/checkout").text
    alice.post("/checkout", data=ADDRESS)
    for p in ("/orders", "/orders/1", "/profile"):
        pages[p] = alice.get(p).text
    login(admin, "admin@shoplite.test", "admin-pass")
    for p in ("/admin/products", "/admin/products/new"):
        pages[p] = admin.get(p).text
    return pages


def test_testids_on_about_half_the_pages(make_client):
    pages = page_html(make_client)
    assert set(pages) == WITH_TESTIDS | WITHOUT_TESTIDS
    has = {p for p, html in pages.items() if "data-testid=" in html.split("<main>")[1]}
    assert has == WITH_TESTIDS
    assert 0.4 <= len(has) / len(pages) <= 0.6


def test_key_elements_have_testids(make_client):
    pages = page_html(make_client)
    expected = {
        "/products": ['data-testid="product-card"', 'data-testid="next-page"'],
        "/products/1": ['data-testid="add-to-cart"', 'data-testid="quantity"'],
        "/cart": ['data-testid="cart-line"', 'data-testid="cart-total"'],
        "/checkout": ['data-testid="postcode"', 'data-testid="place-order"'],
        "/login": ['data-testid="login-email"', 'data-testid="login-submit"'],
        "/orders/1": ['data-testid="order-total"'],
        "/admin/products": ['data-testid="admin-row"'],
    }
    for path, ids in expected.items():
        for testid in ids:
            assert testid in pages[path], (path, testid)
