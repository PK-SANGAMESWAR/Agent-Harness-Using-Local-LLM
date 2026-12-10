"""ShopLite: a small server-rendered shop used as a system under test with seeded bugs."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from sut.shoplite import store

HERE = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=HERE / "templates")


def create_app(db_path: Path, profile: str = "none") -> FastAPI:
    """Build the app on a freshly seeded database. `profile` is the BUG_PROFILE."""
    app = FastAPI(title="ShopLite", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.db_path = Path(db_path)
    app.state.profile = profile
    app.add_middleware(SessionMiddleware, secret_key="shoplite-local-only", same_site="lax")
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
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
        return templates.TemplateResponse(request, "home.html", {})

    return app
