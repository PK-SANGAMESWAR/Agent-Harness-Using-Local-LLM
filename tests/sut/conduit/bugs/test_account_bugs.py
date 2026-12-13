"""Verifying tests for auth/validation/a11y toggles: each passes on `none` and catches its bug."""

from ..conftest import sign_in
from .html_checks import unlabelled_fields
from .support import article, both_ways


@both_ways("c01")
def test_c01_only_the_author_can_edit_an_article(make_conduit, profile, correct):
    client = make_conduit(profile)
    sign_in(client)  # alice
    bobs = article("Testing HTMX apps")
    page = client.get(bobs.get_absolute_url()).content.decode()
    r = client.post(
        f"/article/edit/{bobs.id}/", {"title": "Hijacked", "summary": "", "content": ""}
    )
    bobs.refresh_from_db()
    shows_edit = "Edit Article" in page
    assert (not shows_edit and r.status_code == 404 and bobs.title != "Hijacked") is correct


@both_ways("c01")
def test_c01_authors_still_see_edit_on_their_own_article(make_conduit, profile, correct):
    client = make_conduit(profile)
    sign_in(client)
    page = client.get(article("Writing good bug reports").get_absolute_url()).content.decode()
    assert "Edit Article" in page  # holds in both profiles: guards the baseline control


@both_ways("c02")
def test_c02_signup_enforces_the_password_rules(make_conduit, profile, correct):
    from realworld.accounts.models import User

    client = make_conduit(profile)
    r = client.post("/register/", {"email": "dan@conduit.test", "name": "Dan", "password": "12345"})
    created = User.objects.filter(email="dan@conduit.test").exists()
    assert (not created and "too short" in r.content.decode()) is correct


@both_ways("c10")
def test_c10_comment_box_has_an_accessible_name(make_conduit, profile, correct):
    client = make_conduit(profile)
    sign_in(client)
    page = client.get(article("Testing HTMX apps").get_absolute_url()).content.decode()
    assert (unlabelled_fields(page) == []) is correct


def test_clean_pages_have_no_unlabelled_fields(make_conduit):
    client = make_conduit("none")
    pages = ["/login/", "/register/"]
    for path in pages:
        assert unlabelled_fields(client.get(path).content.decode()) == [], path
    sign_in(client)
    for path in ["/settings/", "/new/", f"/article/edit/{article('Small models, big tests').id}/"]:
        assert unlabelled_fields(client.get(path).content.decode()) == [], path
