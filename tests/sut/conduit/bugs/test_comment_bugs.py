"""Verifying tests for comment toggles."""

from ..conftest import sign_in
from .support import article, both_ways


@both_ways("c05")
def test_c05_comment_with_emoji_is_saved(make_conduit, profile, correct):
    from realworld.comments.models import Comment

    client = make_conduit(profile, raise_errors=False)
    sign_in(client)
    target = article("Testing HTMX apps")
    r = client.post(f"/comments/add/{target.id}/", {"content": "Love it 🎉"})
    saved = Comment.objects.filter(article=target, content="Love it 🎉").exists()
    assert (r.status_code == 200 and saved) is correct


@both_ways("c08")
def test_c08_only_the_author_can_delete_a_comment(make_conduit, profile, correct):
    from realworld.comments.models import Comment

    client = make_conduit(profile)
    sign_in(client)  # alice; the comment on her article 'Writing good bug reports' is bob's
    theirs = Comment.objects.get(content="Evidence is the part people skip.")
    page = client.get(article("Writing good bug reports").get_absolute_url()).content.decode()
    shows_trash = f"/comments/delete/{theirs.id}/" in page
    r = client.delete(f"/comments/delete/{theirs.id}/")
    still_there = Comment.objects.filter(pk=theirs.id).exists()
    assert (not shows_trash and r.status_code == 404 and still_there) is correct
