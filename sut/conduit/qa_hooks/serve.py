"""Container entrypoint: migrate, seed the demo data, serve over ASGI.

Settings come from the environment: BUG_PROFILE, CONDUIT_DB, HOST, PORT.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any


def settings_from_env(env: Mapping[str, str]) -> dict[str, Any]:
    return {"host": env.get("HOST", "127.0.0.1"), "port": int(env.get("PORT", "8000"))}


def main() -> None:
    import django
    import uvicorn
    from django.core.management import call_command

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "realworld.settings")
    django.setup()
    call_command("migrate", verbosity=0)
    from realworld.asgi import application

    from qa_hooks.seed import reset_demo

    reset_demo()
    s = settings_from_env(os.environ)
    uvicorn.run(application, host=s["host"], port=s["port"], log_level="warning")


if __name__ == "__main__":
    main()
