"""Hand-written smoke journey against the running ShopLite container (tasks.py sut-up)."""

import os
import urllib.request

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.sut

BASE = os.environ.get("SHOPLITE_URL", "http://127.0.0.1:8100")


@pytest.fixture
def shop(page: Page):
    urllib.request.urlopen(urllib.request.Request(f"{BASE}/__sut/reset", method="POST"))
    problems: list[str] = []
    page.on("console", lambda m: m.type == "error" and problems.append(f"console: {m.text}"))
    page.on("pageerror", lambda e: problems.append(f"pageerror: {e}"))
    page.on("requestfailed", lambda r: problems.append(f"failed: {r.url}"))
    page.on(
        "response",
        lambda r: r.status >= 400 and problems.append(f"{r.status}: {r.request.method} {r.url}"),
    )
    yield page
    assert problems == [], problems


def test_browse_buy_and_logout(shop: Page):
    shop.goto(BASE)
    expect(shop.get_by_role("heading", name="Welcome to ShopLite")).to_be_visible()

    shop.get_by_role("searchbox", name="Search products").fill("lamp")
    shop.get_by_role("button", name="Search").click()
    shop.get_by_role("link", name="Desk Lamp").click()
    expect(shop.get_by_role("heading", name="Desk Lamp")).to_be_visible()

    shop.get_by_role("button", name="Add to cart").click()  # logged out -> login
    shop.get_by_label("Email").fill("alice@shoplite.test")
    shop.get_by_label("Password").fill("alice-pass")
    shop.get_by_role("button", name="Log in").click()
    expect(shop.get_by_role("heading", name="Desk Lamp")).to_be_visible()  # back where we were

    shop.get_by_label("Quantity").fill("2")
    shop.get_by_role("button", name="Add to cart").click()
    expect(shop.get_by_role("heading", name="Your cart")).to_be_visible()
    expect(shop.get_by_test_id("cart-line")).to_have_count(1)
    expect(shop.get_by_role("link", name="Cart (2)")).to_be_visible()

    shop.get_by_role("link", name="Proceed to checkout").click()
    shop.get_by_label("Full name").fill("Alice Archer")
    shop.get_by_label("Address", exact=True).fill("1 High St")
    shop.get_by_label("City").fill("Leeds")
    shop.get_by_label("Postcode").fill("LS1 4AB")
    shop.get_by_role("button", name="Place order").click()
    expect(shop.get_by_text("Your order #1 has been placed")).to_be_visible()

    shop.get_by_role("navigation", name="Main").get_by_role("link", name="Orders").click()
    expect(shop.get_by_role("link", name="Order #1")).to_be_visible()

    shop.get_by_role("button", name="Log out").click()
    expect(shop.get_by_role("link", name="Log in")).to_be_visible()
