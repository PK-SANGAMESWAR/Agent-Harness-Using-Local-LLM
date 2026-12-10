import pytest

pytestmark = pytest.mark.browser


def test_chromium_finds_element_by_role(page):
    from playwright.sync_api import expect

    page.set_content("<main><h1>QA-Swarm</h1><button>Run tests</button></main>")
    expect(page.get_by_role("heading", name="QA-Swarm")).to_be_visible()
    expect(page.get_by_role("button", name="Run tests")).to_be_enabled()
