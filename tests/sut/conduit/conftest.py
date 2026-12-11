"""Django harness for Conduit: one migrated, seeded database per session; each test rolls back."""

import os
import sys
from pathlib import Path

import pytest

CONDUIT = Path(__file__).resolve().parents[3] / "sut" / "conduit"


@pytest.fixture(scope="session")
def conduit_db(tmp_path_factory):
    sys.path.insert(0, str(CONDUIT))
    db = tmp_path_factory.mktemp("conduit") / "conduit.sqlite3"
    os.environ["CONDUIT_DB"] = str(db)
    os.environ["DJANGO_SETTINGS_MODULE"] = "realworld.settings"
    import django
    from django.core.management import call_command

    django.setup()
    call_command("migrate", verbosity=0)
    from qa_hooks.seed import reset_demo

    reset_demo()
    return db


@pytest.fixture
def make_conduit(conduit_db):
    """Return a factory: make_conduit(profile="none", raise_errors=True) -> Django test Client."""
    from django.db import transaction
    from django.test import Client, override_settings

    atomic = transaction.atomic()
    atomic.__enter__()
    overrides = []

    def make(profile: str = "none", raise_errors: bool = True) -> Client:
        override = override_settings(BUG_PROFILE=profile)
        override.enable()
        overrides.append(override)
        return Client(raise_request_exception=raise_errors)

    yield make
    for override in reversed(overrides):
        override.disable()
    transaction.set_rollback(True)
    atomic.__exit__(None, None, None)


@pytest.fixture
def conduit(make_conduit):
    return make_conduit()


def sign_in(client, email: str = "alice@conduit.test", password: str = "alice-conduit-1"):
    return client.post("/login/", {"username": email, "password": password}, follow=True)
