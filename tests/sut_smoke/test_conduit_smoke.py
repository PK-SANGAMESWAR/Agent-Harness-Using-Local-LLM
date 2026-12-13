"""Hand-written smoke journey against the running Conduit container (sut-up --sut conduit)."""

import os
import urllib.request

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.sut

BASE = os.environ.get("CONDUIT_URL", "http://127.0.0.1:8200")


@pytest.fixture
def conduit(page: Page):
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


def test_sign_in_read_favorite_comment_publish_sign_out(conduit: Page):
    conduit.goto(BASE)
    expect(conduit.get_by_role("heading", name="conduit").first).to_be_visible()

    conduit.get_by_role("link", name="Sign in").click()
    conduit.get_by_label("Email").fill("alice@conduit.test")
    conduit.get_by_label("Password").fill("alice-conduit-1")
    conduit.get_by_role("button", name="Sign in").click()
    expect(conduit.get_by_role("link", name="Settings")).to_be_visible()

    conduit.get_by_role("heading", name="Testing HTMX apps").click()
    expect(conduit.get_by_role("heading", name="Testing HTMX apps")).to_be_visible()

    favorite = conduit.get_by_role("button", name="Favorite Post").first
    expect(favorite).to_contain_text("(1)")
    favorite.click()
    expect(conduit.get_by_role("button", name="Favorite Post").first).to_contain_text("(2)")

    conduit.get_by_label("Comment", exact=True).fill("Thanks, this helped.")
    conduit.get_by_role("button", name="Post Comment").click()
    expect(conduit.get_by_text("Thanks, this helped.")).to_be_visible()

    conduit.get_by_role("link", name="New Article").click()
    conduit.get_by_label("Title").fill("Smoke test article")
    conduit.get_by_label("Summary").fill("Written by the smoke test.")
    conduit.get_by_label("Article body").fill("Plain **markdown** body.")
    conduit.get_by_label("Tags").fill("smoke")
    conduit.get_by_role("button", name="Publish Article").click()
    expect(conduit.get_by_role("heading", name="Smoke test article")).to_be_visible()
    expect(conduit.get_by_role("link", name="Edit Article").first).to_be_visible()

    conduit.get_by_role("link", name="Sign Out").click()
    expect(conduit.get_by_role("link", name="Sign in")).to_be_visible()
