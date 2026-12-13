import re
import subprocess
import sys

from .conftest import CONDUIT


def test_health(conduit):
    r = conduit.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_debug_is_off_so_errors_never_show_code(conduit_db):
    from django.conf import settings

    assert settings.DEBUG is False


def test_seed_is_deterministic(conduit):
    from qa_hooks.seed import SEED_ARTICLES, SEED_USERS
    from realworld.accounts.models import User
    from realworld.articles.models import Article

    assert User.objects.count() == len(SEED_USERS)
    titles = list(Article.objects.order_by("id").values_list("title", flat=True))
    assert titles == [a["title"] for a in SEED_ARTICLES]


def test_reset_restores_seed(conduit):
    from qa_hooks.seed import SEED_ARTICLES
    from realworld.articles.models import Article

    Article.objects.all().delete()
    assert conduit.post("/__sut/reset").status_code == 200
    first = Article.objects.order_by("id").first()
    assert Article.objects.count() == len(SEED_ARTICLES) and first.id == 1


def test_seed_users_can_sign_in(conduit):
    from .conftest import sign_in

    assert "Sign Out" in sign_in(conduit).content.decode()


def test_pages_load_no_assets_from_other_origins(conduit):
    html = conduit.get("/").content.decode()
    assets = re.findall(r'<(?:script|link)[^>]+(?:src|href)="([^"]+)"', html)
    assert assets, "expected local assets"
    assert [a for a in assets if a.startswith(("http:", "https:", "//"))] == []


def test_vendored_assets_are_served(conduit):
    html = conduit.get("/").content.decode()
    for asset in re.findall(r'<(?:script|link)[^>]+(?:src|href)="(/static/[^"]+)"', html):
        assert conduit.get(asset).status_code == 200, asset


def test_upstream_test_suite_still_passes(tmp_path):
    result = subprocess.run(
        [sys.executable, "manage.py", "test", "--noinput", "-v", "1"],
        cwd=CONDUIT,
        env={
            **__import__("os").environ,
            "CONDUIT_DB": str(tmp_path / "t.sqlite3"),
            "DJANGO_SETTINGS_MODULE": "realworld.settings",
        },
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stderr[-2000:]
