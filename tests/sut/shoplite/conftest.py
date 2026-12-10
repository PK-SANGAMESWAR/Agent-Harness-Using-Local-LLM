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
