"""Shared helpers for Conduit verifying tests."""

import pytest


def both_ways(bug_id: str):
    return pytest.mark.parametrize(("profile", "correct"), [("none", True), (bug_id, False)])


def article(title: str):
    from realworld.articles.models import Article

    return Article.objects.get(title=title)


def user(name: str):
    from realworld.accounts.models import User

    return User.objects.get(email=f"{name}@conduit.test")
