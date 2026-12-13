from pathlib import Path

from sut.shoplite.serve import settings_from_env


def test_defaults_are_bug_free_on_port_8000():
    s = settings_from_env({})
    assert s == {"profile": "none", "db_path": Path("data/shoplite.db"), "port": 8000,
                 "host": "127.0.0.1"}  # fmt: skip


def test_env_overrides():
    env = {"BUG_PROFILE": "v1", "SHOP_DB": "/data/s.db", "PORT": "9000", "HOST": "0.0.0.0"}
    s = settings_from_env(env)
    assert s == {"profile": "v1", "db_path": Path("/data/s.db"), "port": 9000, "host": "0.0.0.0"}


def test_layout_declares_inline_favicon(shop_client):
    # Browsers fetch /favicon.ico otherwise; that 404 would be a false bug on a clean app.
    assert 'rel="icon" href="data:,"' in shop_client.get("/").text
