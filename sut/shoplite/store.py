"""ShopLite's own SQLite store: schema, deterministic seed, and reset."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
DROP TABLE IF EXISTS order_lines;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS cart_items;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS users;
CREATE TABLE users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  password_hash TEXT NOT NULL, is_admin INTEGER NOT NULL DEFAULT 0);
CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
  price_cents INTEGER NOT NULL, stock INTEGER NOT NULL, description TEXT NOT NULL);
CREATE TABLE cart_items(user_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
  quantity INTEGER NOT NULL, PRIMARY KEY(user_id, product_id));
CREATE TABLE orders(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, total_cents INTEGER NOT NULL,
  full_name TEXT NOT NULL, address TEXT NOT NULL, city TEXT NOT NULL, postcode TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE order_lines(order_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
  name TEXT NOT NULL, price_cents INTEGER NOT NULL, quantity INTEGER NOT NULL);
"""

# (email, name, password, is_admin)
SEED_USERS = [
    ("alice@shoplite.test", "Alice Archer", "alice-pass", False),
    ("bob@shoplite.test", "Bob Baker", "bob-pass", False),
    ("admin@shoplite.test", "Ada Admin", "admin-pass", True),
]

_CATALOGUE = {
    "books": ["Field Guide to Birds", "Learning SQL", "The Quiet Garden", "Bread Basics",
              "Night Sky Atlas", "Pocket Poetry"],
    "electronics": ["USB-C Cable", "Wireless Mouse", "Desk Lamp", "Bluetooth Speaker",
                    "Phone Stand", "Power Bank"],
    "kitchen": ["Chef Knife", "Cast Iron Pan", "Pour-over Kettle", "Spice Rack",
                "Bamboo Board", "Salad Spinner"],
    "garden": ["Watering Can", "Pruning Shears", "Seed Starter Kit", "Garden Gloves",
               "Bird Feeder", "Hose Nozzle"],
}  # fmt: skip

# (name, category, price_cents, stock, description): prices and stock are deterministic.
SEED_PRODUCTS = [
    (
        name,
        cat,
        499 + 250 * i + 1000 * c,
        3 + (i * 7 + c * 5) % 20,
        f"{name}, from our {cat} range.",
    )
    for c, (cat, names) in enumerate(_CATALOGUE.items())
    for i, name in enumerate(names)
]


def hash_password(password: str, salt: str | None = None) -> str:
    """Return 'salt$digest'. Seed users pass a fixed salt so the seed stays deterministic."""
    salt = salt or secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 50_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    salt, _, _digest = stored.partition("$")
    return hmac.compare_digest(hash_password(password, salt), stored)


@contextmanager
def connect(path: Path) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def reset(path: Path) -> None:
    """Drop everything and restore the deterministic seed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as conn:
        conn.executescript(SCHEMA)
        conn.executemany(
            "INSERT INTO users(email, name, password_hash, is_admin) VALUES (?, ?, ?, ?)",
            [
                (e, n, hash_password(p, f"seed-{i}"), int(a))
                for i, (e, n, p, a) in enumerate(SEED_USERS)
            ],
        )
        conn.executemany(
            "INSERT INTO products(name, category, price_cents, stock, description)"
            " VALUES (?, ?, ?, ?, ?)",
            SEED_PRODUCTS,
        )


def list_all_products(path: Path) -> list[tuple]:
    with connect(path) as conn:
        return [tuple(r) for r in conn.execute("SELECT * FROM products ORDER BY id")]
