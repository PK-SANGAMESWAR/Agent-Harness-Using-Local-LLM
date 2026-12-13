"""Per-user cart: add, update quantity, remove, totals."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from fastapi import APIRouter, Depends, Form, HTTPException, Request

from sut.shoplite import store
from sut.shoplite.bugs import active_bugs
from sut.shoplite.web import db_path, flash, redirect, render, require_user

router = APIRouter()

SAVE_QTY = "UPDATE cart_items SET quantity = ? WHERE user_id = ? AND product_id = ?"


@dataclass(frozen=True)
class Line:
    product_id: int
    name: str
    price_cents: int
    quantity: int
    stock: int

    @property
    def subtotal_cents(self) -> int:
        return self.price_cents * self.quantity


def load_cart(
    conn: sqlite3.Connection, user_id: int, unit_total: bool = False
) -> tuple[list[Line], int]:
    rows = conn.execute(
        "SELECT p.id, p.name, p.price_cents, c.quantity, p.stock FROM cart_items c"
        " JOIN products p ON p.id = c.product_id WHERE c.user_id = ? ORDER BY p.id",
        (user_id,),
    ).fetchall()
    lines = [Line(*r) for r in rows]
    if unit_total:
        return lines, sum(line.price_cents for line in lines)
    return lines, sum(line.subtotal_cents for line in lines)


def _product(conn: sqlite3.Connection, product_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404)
    return row


@router.get("/cart")
def view_cart(request: Request, user=Depends(require_user)):
    with store.connect(db_path(request)) as conn:
        lines, total = load_cart(conn, user["id"], unit_total=active_bugs(request).on("b12"))
    return render(request, "cart.html", lines=lines, total=total)


@router.post("/cart/add")
def add_to_cart(
    request: Request,
    product_id: int = Form(...),
    quantity: int = Form(1),
    user=Depends(require_user),
):
    with store.connect(db_path(request)) as conn:
        product = _product(conn, product_id)
        held = conn.execute(
            "SELECT quantity FROM cart_items WHERE user_id = ? AND product_id = ?",
            (user["id"], product_id),
        ).fetchone()
        wanted = quantity + (held[0] if held else 0)
        if quantity < 1:
            flash(request, "Quantity must be at least 1.", "error")
            return redirect(f"/products/{product_id}")
        if wanted > product["stock"]:
            flash(request, f"Only {product['stock']} in stock.", "error")
            return redirect(f"/products/{product_id}")
        conn.execute(
            "INSERT INTO cart_items(user_id, product_id, quantity) VALUES (?, ?, ?)"
            " ON CONFLICT(user_id, product_id) DO UPDATE SET quantity = excluded.quantity",
            (user["id"], product_id, wanted),
        )
        if active_bugs(request).on("b17"):
            request.session["cart_count"] = conn.execute(
                "SELECT SUM(quantity) FROM cart_items WHERE user_id = ?", (user["id"],)
            ).fetchone()[0]
    flash(request, f"Added {product['name']} to your cart.")
    return redirect("/cart")


@router.post("/cart/update")
def update_cart(
    request: Request,
    product_id: int = Form(...),
    quantity: int = Form(...),
    user=Depends(require_user),
):
    bug = active_bugs(request)
    key = (user["id"], product_id)
    with store.connect(db_path(request)) as conn:
        product = _product(conn, product_id)
        if bug.on("b16"):
            # Pre-flight write, undone below: overflows on very large quantities.
            conn.execute("SAVEPOINT qty")
            conn.execute(SAVE_QTY, (quantity, *key))
            conn.execute("ROLLBACK TO qty")
        if quantity <= 0:
            conn.execute("DELETE FROM cart_items WHERE user_id = ? AND product_id = ?", key)
        elif quantity > product["stock"] and not bug.on("b14"):
            flash(request, f"Only {product['stock']} in stock.", "error")
        elif quantity >= 10 and bug.on("b13"):
            pass
        else:
            conn.execute(SAVE_QTY, (quantity, *key))
    return redirect("/cart")


@router.post("/cart/remove")
def remove_from_cart(request: Request, product_id: int = Form(...), user=Depends(require_user)):
    with store.connect(db_path(request)) as conn:
        if active_bugs(request).on("b15"):
            conn.execute("DELETE FROM cart_items WHERE user_id = ?", (user["id"],))
        else:
            conn.execute(
                "DELETE FROM cart_items WHERE user_id = ? AND product_id = ?",
                (user["id"], product_id),
            )
    return redirect("/cart")
