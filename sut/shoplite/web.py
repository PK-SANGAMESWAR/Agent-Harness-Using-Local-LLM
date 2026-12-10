"""Request helpers shared by ShopLite routes: db path, session user, flashes, rendering."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from sut.shoplite import store
from sut.shoplite.bugs import active_bugs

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


def cart_count(request: Request, user: dict[str, Any] | None) -> int:
    if user is None:
        return 0
    if active_bugs(request).on("b17") and "cart_count" in request.session:
        return request.session["cart_count"]
    with store.connect(db_path(request)) as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM cart_items WHERE user_id = ?", (user["id"],)
        ).fetchone()
    return row[0]


def return_path(request: Request) -> str:
    """Where to go after logging in: this page for GETs, the referring page for form posts."""
    if request.method == "GET":
        query = request.url.query
        return request.url.path + (f"?{query}" if query else "")
    ref = urlsplit(request.headers.get("referer", ""))
    if ref.netloc == request.url.netloc and ref.path:
        return ref.path + (f"?{ref.query}" if ref.query else "")
    return "/"


def require_user(request: Request) -> dict[str, Any]:
    user = current_user(request)
    if user is None:
        raise LoginRequired(return_path(request))
    return user


def require_admin(request: Request) -> dict[str, Any]:
    user = require_user(request)
    if not user["is_admin"] and not active_bugs(request).on("b26"):
        raise HTTPException(status_code=403)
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
    user = current_user(request)
    bug = active_bugs(request)
    context = {
        "user": user,
        "cart_count": cart_count(request, user),
        "flashes": flashes,
        "admin_link_for_all": bug.on("b26"),
        "fixed_header": bug.on("b29"),
        **ctx,
    }
    return templates.TemplateResponse(request, template, context, status_code=status_code)
