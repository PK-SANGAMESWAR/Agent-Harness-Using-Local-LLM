"""The clean app (no bugs) must match the RealWorld spec, or agents would find unseeded bugs."""

from .conftest import sign_in


def users():
    from realworld.accounts.models import User

    return {u.email.split("@")[0]: u for u in User.objects.all()}


def titles(html: str) -> set[str]:
    from qa_hooks.seed import SEED_ARTICLES

    return {a["title"] for a in SEED_ARTICLES if f"<h1>{a['title']}</h1>" in html}


def test_article_body_escapes_raw_html_but_renders_markdown(conduit):
    from realworld.articles.models import Article

    article = Article.objects.get(pk=4)
    article.content = "Hi <script>alert(1)</script> and **bold**"
    article.save()
    html = conduit.get(article.get_absolute_url()).content.decode()
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html and "<strong>bold</strong>" in html


def test_your_feed_lists_followed_authors_only(conduit):
    sign_in(conduit)  # alice follows bob
    html = conduit.get("/?own").content.decode()
    assert titles(html) == {"Testing HTMX apps", "Django signals considered"}


def test_favorited_tab_lists_what_the_profile_owner_favorited(conduit):
    alice = users()["alice"]  # alice favorited "A week with Alpine" (carol's)
    html = conduit.get(f"/profile/{alice.id}/?favorites").content.decode()
    assert titles(html) == {"A week with Alpine"}


def test_profile_lists_own_articles(conduit):
    alice = users()["alice"]
    html = conduit.get(f"/profile/{alice.id}/").content.decode()
    assert titles(html) == {"Writing good bug reports", "Small models, big tests"}


def test_following_is_one_way(conduit):
    u = users()  # carol follows alice; alice does not follow carol
    assert u["carol"] in u["alice"].followers.all()
    assert u["alice"] not in u["carol"].followers.all()
