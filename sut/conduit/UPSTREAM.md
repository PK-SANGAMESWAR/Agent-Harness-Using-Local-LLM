# Upstream

| | |
|---|---|
| Repository | https://github.com/danjac/realworld |
| Commit | `1498a120fe5c60a8e576388105cee4629ab1342f` (2022-02-06, "Check email endpoint") |
| License | MIT (from the repository's own `LICENSE` file, kept here unchanged) |
| Imported | 2026-12-11, files copied in directly with `git archive` (no submodule) |

The first commit that adds this directory is byte-identical to upstream at that commit. Every later change is listed below and visible in git history.

## Local changes

Each change is the smallest edit that makes the app usable as a local test target.

### Runtime (0.20b)

1. **Dependencies** (`requirements.txt`): Django 4.0.1 → 5.2 LTS, plus current django-htmx, django-widget-tweaks, django-taggit and markdown. The upstream pins don't install on Python 3.12 (widget-tweaks 1.4.12 needs `pkg_resources`), and Django 4.0 and 4.2 are past end of life. Upstream's 33 tests pass unchanged.
2. **Settings** (`realworld/settings.py`): `DEBUG` is off unless `CONDUIT_DEBUG=1`, so error pages never show code. Local `ALLOWED_HOSTS`, database path from `CONDUIT_DB`, secret key from `CONDUIT_SECRET_KEY` (upstream value as default), `STATICFILES_DIRS`, and the `qa_hooks` app.
3. **Local assets** (`templates/base.html`, `static/`): htmx 1.6.1 and Alpine 3.7.1 are bundled under `static/vendor/` instead of loaded from unpkg. Their SRI hashes match upstream's `integrity` attributes, and their licence files sit beside them. Upstream's hosted theme (`demo.productionready.io/main.css`, now a 404), Ionicons and Google Fonts are replaced by `static/conduit.css`. Also added `lang="en"`, a viewport meta tag and an inline favicon, so the clean app makes no failing requests.
4. **Static serving** (`realworld/urls.py`): `/static/` is served by Django with `DEBUG` off.
5. **Hooks** (new `qa_hooks/`): `GET /health`, `POST /__sut/reset` (unlinked), and a deterministic seed (3 users, 6 articles, comments, follows, favourites) with fixed timestamps.

### Clean baseline matches the RealWorld spec (0.20c)

Without these fixes, agents would correctly report real bugs that aren't in the ground truth, and they'd score as false positives.

6. **Stored XSS** (`realworld/articles/models.py`): `as_markdown` passed `safe_mode="escape"`, which Markdown 3.0 removed, so raw HTML in article bodies reached the page (true with upstream's own Markdown 3.3.6 too). The content is now HTML-escaped before Markdown runs. Side effect: raw-HTML tricks such as `>` blockquotes are shown literally.
7. **Your Feed** (`realworld/articles/views.py`): showed your own articles. It now shows articles by authors you follow, as the spec intends.
8. **Favorited Articles tab** (`realworld/accounts/views.py`): showed the profile owner's articles that anyone had favourited. It now shows the articles the profile owner favourited (spec: "author's favorited articles").
9. **One-way following** (`realworld/accounts/models.py`): the model declared `followers` as a symmetrical self-relation, so following someone made them "follow" you back. The model now says `symmetrical=False, related_name="following"`, which is what migration 0002 already declares, so no migration is needed.
10. **Clean-baseline gaps closed** so agents don't report unseeded bugs: every form field has an `aria-label` (upstream relied on placeholders only); the article page renders Edit/Delete controls for the author (upstream computes `is_author` but never uses it); sign-up enforces the password rules it displays (`validate_password`).
11. **Seeded bugs c01-c10** (`qa_hooks/bugs.py`, `qa_hooks/profiles.yaml`): branches on `bug_on("cNN")` in `articles/views.py`, `comments/views.py`, `comments/forms.py`, `accounts/forms.py` and `qa_hooks/templatetags/qa_flags.py`. Templates only see neutral flags, never ids. Ground truth lives in `eval_bugs`.
12. **Container** (`Dockerfile`, `coverage.ini`, `qa_hooks/serve.py`, compose service `conduit` on 127.0.0.1:8200): migrate, `reset_demo()`, then uvicorn on `realworld.asgi`. Coverage data goes to `data/coverage` and combines with ShopLite's through `[tool.coverage.paths]`.
