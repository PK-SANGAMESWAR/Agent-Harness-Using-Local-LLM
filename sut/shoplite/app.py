"""ShopLite: a small server-rendered shop used as a system under test with seeded bugs."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from sut.shoplite import bugs, store
from sut.shoplite.routes import admin, auth, cart, catalogue, checkout, profile
from sut.shoplite.web import HERE, LoginRequired, login_redirect, render

ROUTE_MODULES = (auth, catalogue, cart, checkout, profile, admin)


def create_app(db_path: Path, profile: str = "none", payment_delay_s: float = 0.0) -> FastAPI:
    """Build the app on a freshly seeded database. `profile` is the BUG_PROFILE."""
    app = FastAPI(title="ShopLite", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.db_path = Path(db_path)
    app.state.profile = profile
    app.state.payment_delay_s = payment_delay_s
    app.state.bugs = bugs.ActiveBugs(bugs.parse_profile(profile))
    app.add_middleware(SessionMiddleware, secret_key="shoplite-local-only", same_site="lax")
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    app.add_exception_handler(LoginRequired, lambda _req, exc: login_redirect(exc))
    app.add_exception_handler(StarletteHTTPException, http_error)
    store.reset(app.state.db_path)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/__sut/reset")
    def sut_reset() -> dict[str, str]:
        store.reset(app.state.db_path)
        return {"status": "reset"}

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request):
        return render(request, "home.html")

    for module in ROUTE_MODULES:
        app.include_router(module.router)
    return app


async def http_error(request: Request, exc: StarletteHTTPException):
    page = {403: "forbidden.html", 404: "not_found.html"}.get(exc.status_code)
    if page:
        return render(request, page, status_code=exc.status_code)
    return await http_exception_handler(request, exc)
