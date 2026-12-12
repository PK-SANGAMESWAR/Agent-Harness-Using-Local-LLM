"""Rendered Conduit pages and headers never expose a bug id, even with the bugs switched on."""

from ..leaks import crawl, leak_pattern
from .conftest import sign_in


def _quiet_ids() -> str:
    from qa_hooks import bugs

    return ",".join(b.id for b in bugs.BUGS.values() if b.category != "performance")


def _fetcher(client):
    def fetch(path):
        r = client.get(path, follow=True)
        return r.status_code, dict(r.headers.items()), r.content.decode("utf-8", errors="ignore")

    return fetch


def test_pages_do_not_leak_with_bugs_on(make_conduit):
    from qa_hooks import bugs

    pattern = leak_pattern(bugs.BUGS)
    anon = make_conduit(_quiet_ids(), raise_errors=False)
    visited, leaks = crawl(_fetcher(anon), pattern, ["/", "/login/", "/register/", "/missing/"])
    assert leaks == [] and len(visited) >= 8

    signed = make_conduit(_quiet_ids(), raise_errors=False)
    sign_in(signed)
    visited, leaks = crawl(_fetcher(signed), pattern, ["/", "/?own", "/new/", "/settings/"])
    assert leaks == [] and len(visited) >= 12


def test_fragments_and_errors_do_not_leak(make_conduit):
    from qa_hooks import bugs

    from .bugs.support import article

    pattern = leak_pattern(bugs.BUGS)
    client = make_conduit(_quiet_ids(), raise_errors=False)
    sign_in(client)
    target = article("Django signals considered")
    responses = [
        client.post(f"/article/favorite/{target.id}/", HTTP_HX_REQUEST="true"),
        client.post(f"/comments/add/{target.id}/", {"content": "emoji 🎉"}),
        client.get("/article/edit/999/"),
        client.get("/tags-autocomplete/?tags=te"),
    ]
    for r in responses:
        assert not pattern.search(r.content.decode("utf-8", errors="ignore"))
        assert not any(pattern.search(f"{k}: {v}") for k, v in r.headers.items())
