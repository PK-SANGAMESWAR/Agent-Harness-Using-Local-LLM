"""Rendered ShopLite pages and headers never expose a bug id, even with the bugs switched on."""

from sut.shoplite import bugs

from ..leaks import crawl, leak_pattern
from .conftest import login


def _quiet_ids() -> str:
    """Every bug except the performance ones, which only add sleeps."""
    return ",".join(b.id for b in bugs.BUGS.values() if b.category != "performance")


def _fetcher(client):
    def fetch(path):
        r = client.get(path, follow_redirects=True)
        return r.status_code, r.headers, r.text

    return fetch


def test_anonymous_and_customer_pages_do_not_leak(make_client):
    pattern = leak_pattern(bugs.BUGS)
    anon = make_client(_quiet_ids(), raise_errors=False)
    visited, leaks = crawl(_fetcher(anon), pattern, ["/", "/login", "/register", "/missing-page"])
    assert leaks == [] and len(visited) >= 4

    customer = make_client(_quiet_ids(), raise_errors=False)
    login(customer)
    visited, leaks = crawl(_fetcher(customer), pattern, ["/", "/cart", "/orders", "/profile"])
    assert leaks == [] and len(visited) >= 8


def test_admin_pages_do_not_leak(make_client):
    admin = make_client(_quiet_ids(), raise_errors=False)
    login(admin, "admin@shoplite.test", "admin-pass")
    visited, leaks = crawl(
        _fetcher(admin), leak_pattern(bugs.BUGS), ["/admin", "/admin/orders", "/admin/products"]
    )
    assert leaks == [] and len(visited) >= 2


def test_error_pages_do_not_leak(make_client):
    pattern = leak_pattern(bugs.BUGS)
    client = make_client(_quiet_ids(), raise_errors=False)
    for path in ("/admin", "/orders/9999", "/product/9999"):
        r = client.get(path, follow_redirects=True)
        assert not pattern.search(r.text) and not any(
            pattern.search(f"{k}: {v}") for k, v in r.headers.items()
        ), path
