"""Verifying tests for article, feed, favorite and performance toggles."""

import time

from ..conftest import sign_in
from .support import article, both_ways, user


def _titles(html: str) -> set[str]:
    from qa_hooks.seed import SEED_ARTICLES

    return {a["title"] for a in SEED_ARTICLES if f"<h1>{a['title']}</h1>" in html}


@both_ways("c03")
def test_c03_tag_filter_narrows_the_list(make_conduit, profile, correct):
    html = make_conduit(profile).get("/?tag=python").content.decode()
    assert (_titles(html) == {"Python packaging today", "Small models, big tests"}) is correct


@both_ways("c04")
def test_c04_editing_an_article_keeps_tag_changes(make_conduit, profile, correct):
    client = make_conduit(profile)
    sign_in(client)
    mine = article("Writing good bug reports")
    r = client.post(
        f"/article/edit/{mine.id}/",
        {
            "title": mine.title,
            "summary": mine.summary,
            "content": mine.content,
            "tags": "testing newtag",
        },
    )
    mine.refresh_from_db()
    assert r.status_code == 200 and mine.title == "Writing good bug reports"
    assert ("newtag" in {t.name for t in mine.tags.all()}) is correct


@both_ways("c06")
def test_c06_favorite_count_updates_in_the_response(make_conduit, profile, correct):
    client = make_conduit(profile)
    sign_in(client)  # alice has not favorited bob's second article
    target = article("Django signals considered")
    before = target.favorites.count()
    html = client.post(f"/article/favorite/{target.id}/", HTTP_HX_REQUEST="true").content.decode()
    assert (f"({before + 1})" in html) is correct


@both_ways("c07")
def test_c07_your_feed_shows_followed_authors_not_own_articles(make_conduit, profile, correct):
    client = make_conduit(profile)
    sign_in(client)  # alice follows bob
    assert user("alice") in user("bob").followers.all()  # seed precondition
    shown = _titles(client.get("/?own").content.decode())
    assert (shown == {"Testing HTMX apps", "Django signals considered"}) is correct


@both_ways("c09")
def test_c09_home_page_responds_quickly(make_conduit, profile, correct):
    client = make_conduit(profile)
    start = time.perf_counter()
    assert client.get("/").status_code == 200
    assert ((time.perf_counter() - start) < 2.0) is correct
