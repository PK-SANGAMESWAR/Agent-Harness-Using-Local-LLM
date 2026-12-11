"""Deterministic demo data. `reset_demo()` wipes app data and restores it, ids starting at 1."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from django.contrib.sessions.models import Session
from django.db import connection, transaction

SEED_USERS = [
    {"email": "alice@conduit.test", "name": "Alice Archer", "password": "alice-conduit-1",
     "bio": "Test engineer. Writes about bugs."},
    {"email": "bob@conduit.test", "name": "Bob Baker", "password": "bob-conduit-1",
     "bio": "Backend developer."},
    {"email": "carol@conduit.test", "name": "Carol Cole", "password": "carol-conduit-1",
     "bio": ""},
]  # fmt: skip

SEED_ARTICLES = [
    {"author": "bob", "title": "Testing HTMX apps", "tags": ["htmx", "testing"],
     "summary": "What to assert when the server sends HTML.",
     "content": "Server-rendered fragments are easy to test.\n\n## Why\n\nNo client state."},
    {"author": "bob", "title": "Django signals considered", "tags": ["django"],
     "summary": "When signals help and when they hide logic.",
     "content": "Signals decouple apps, but make control flow harder to follow."},
    {"author": "carol", "title": "A week with Alpine", "tags": ["alpine", "htmx"],
     "summary": "Small reactive islands on server pages.",
     "content": "Alpine pairs well with htmx for menus and toggles."},
    {"author": "alice", "title": "Writing good bug reports", "tags": ["testing"],
     "summary": "Steps, expected, actual, evidence.",
     "content": "A bug report is a reproduction recipe. Keep it **short**."},
    {"author": "carol", "title": "Python packaging today", "tags": ["python"],
     "summary": "uv, lockfiles and reproducible installs.",
     "content": "Lock everything, then upgrade on purpose."},
    {"author": "alice", "title": "Small models, big tests", "tags": ["testing", "python"],
     "summary": "Letting local LLMs write end-to-end tests.",
     "content": "Constrain the output and check it in code."},
]  # fmt: skip

# (article index, author, text)
SEED_COMMENTS = [
    (0, "alice", "Great write-up, thanks!"),
    (0, "carol", "How do you test the swaps?"),
    (3, "bob", "Evidence is the part people skip."),
]
SEED_FOLLOWS = [("alice", "bob"), ("carol", "alice")]  # (follower, followed)
SEED_FAVORITES = [("alice", 2), ("carol", 0), ("bob", 3)]  # (user, article index)

BASE_TIME = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)


def _short(email: str) -> str:
    return email.split("@")[0]


@transaction.atomic
def reset_demo() -> None:
    from realworld.accounts.models import User
    from realworld.articles.models import Article
    from realworld.comments.models import Comment
    from taggit.models import Tag, TaggedItem

    for model in (Comment, Article, TaggedItem, Tag, User, Session):
        model.objects.all().delete()
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM sqlite_sequence")

    users = {}
    for u in SEED_USERS:
        users[_short(u["email"])] = User.objects.create_user(
            u["email"], password=u["password"], name=u["name"], bio=u["bio"]
        )
    articles = []
    for i, a in enumerate(SEED_ARTICLES):
        article = Article.objects.create(
            author=users[a["author"]], title=a["title"], summary=a["summary"], content=a["content"]
        )
        article.tags.set(a["tags"])
        Article.objects.filter(pk=article.pk).update(created=BASE_TIME + timedelta(days=i))
        articles.append(article)
    for i, (index, author, text) in enumerate(SEED_COMMENTS):
        comment = Comment.objects.create(
            article=articles[index], author=users[author], content=text
        )
        Comment.objects.filter(pk=comment.pk).update(
            created=BASE_TIME + timedelta(days=10, hours=i)
        )
    for follower, followed in SEED_FOLLOWS:
        users[followed].followers.add(users[follower])
    for user, index in SEED_FAVORITES:
        articles[index].favorites.add(users[user])
