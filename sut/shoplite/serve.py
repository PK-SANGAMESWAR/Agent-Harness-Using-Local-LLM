"""Run ShopLite from environment settings: BUG_PROFILE, SHOP_DB, HOST, PORT."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any


def settings_from_env(env: Mapping[str, str]) -> dict[str, Any]:
    return {
        "profile": env.get("BUG_PROFILE", "none"),
        "db_path": Path(env.get("SHOP_DB", "data/shoplite.db")),
        "port": int(env.get("PORT", "8000")),
        "host": env.get("HOST", "127.0.0.1"),
    }


def main() -> None:
    import uvicorn

    from sut.shoplite.app import create_app

    s = settings_from_env(os.environ)
    app = create_app(db_path=s["db_path"], profile=s["profile"])
    uvicorn.run(app, host=s["host"], port=s["port"], log_level="warning")


if __name__ == "__main__":
    main()
