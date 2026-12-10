import pytest
from fastapi.testclient import TestClient

from sut.shoplite.app import create_app


@pytest.fixture
def make_client(tmp_path):
    """Build a ShopLite client for a BUG_PROFILE (default: no bugs) on a fresh database."""

    def build(profile: str = "none", raise_errors: bool = True) -> TestClient:
        app = create_app(db_path=tmp_path / f"shop-{profile}.db", profile=profile)
        return TestClient(app, raise_server_exceptions=raise_errors)

    return build


@pytest.fixture
def shop_client(make_client) -> TestClient:
    return make_client()


def login(client: TestClient, email: str = "alice@shoplite.test", password: str = "alice-pass"):
    return client.post("/login", data={"email": email, "password": password})


@pytest.fixture
def shop_server(tmp_path):
    """Start ShopLite on a free local port for a BUG_PROFILE; yields the base URL."""
    import socket
    import threading
    import time

    import uvicorn

    servers = []

    def start(profile: str = "none", **app_kw) -> str:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        app = create_app(db_path=tmp_path / f"live-{profile}.db", profile=profile, **app_kw)
        server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="warning"))
        threading.Thread(target=server.run, daemon=True).start()
        deadline = time.monotonic() + 10
        while not server.started:
            if time.monotonic() > deadline:
                raise RuntimeError("ShopLite did not start")
            time.sleep(0.05)
        servers.append(server)
        return f"http://127.0.0.1:{port}"

    yield start
    for server in servers:
        server.should_exit = True
