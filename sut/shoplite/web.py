"""Request helpers shared by ShopLite routes: db path, session user, flashes, rendering."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from sut.shoplite import store

HERE = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=HERE / "templates")
templates.env.filters["money"] = lambda cents: f"${cents / 100:,.2f}"


class LoginRequired(Exception):
    def __init__(self, next_path: str) -> None:
        self.next_path = next_path


def db_path(request: Request) -> Path:
    return request.app.state.db_path


def current_user(request: Request) -> dict[str, Any] | None:
    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    with store.connect(db_path(request)) as conn:
        row = conn.execute(
            "SELECT id, email, name, is_admin FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    return dict(row) if row else None


def require_user(request: Request) -> dict[str, Any]:
    user = current_user(request)
    if user is None:
        raise LoginRequired(request.url.path)
    return user


def login_redirect(exc: LoginRequired) -> RedirectResponse:
    return RedirectResponse(f"/login?next={quote(exc.next_path)}", status_code=303)


def flash(request: Request, message: str, kind: str = "ok") -> None:
    request.session.setdefault("flashes", []).append([kind, message])


def redirect(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=303)


def safe_next(target: str | None) -> str:
    """Only same-site paths: '/x' is fine, '//evil' and 'https://evil' are not."""
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return "/"


def render(request: Request, template: str, status_code: int = 200, **ctx: Any):
    flashes = request.session.pop("flashes", [])
    context = {"user": current_user(request), "flashes": flashes, **ctx}
    return templates.TemplateResponse(request, template, context, status_code=status_code)
