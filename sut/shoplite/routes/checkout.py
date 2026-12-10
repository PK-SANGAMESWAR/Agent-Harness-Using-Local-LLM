"""Checkout (address form, place order) and order history."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, Form, HTTPException, Request

from sut.shoplite import store
from sut.shoplite.routes.cart import load_cart
from sut.shoplite.web import db_path, flash, redirect, render, require_user

router = APIRouter()

POSTCODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 -]{2,9}$")
FIELDS = ("full_name", "address", "city", "postcode")


def validate_address(form: dict[str, str]) -> list[str]:
    errors = []
    for field, label in (("full_name", "Full name"), ("address", "Address"), ("city", "City")):
        if not form[field].strip():
            errors.append(f"{label} is required.")
    if not POSTCODE_RE.match(form["postcode"].strip()):
        errors.append("Enter a valid postcode.")
    return errors


@router.get("/checkout")
def checkout_form(request: Request, user=Depends(require_user)):
    with store.connect(db_path(request)) as conn:
        lines, total = load_cart(conn, user["id"])
    if not lines:
        return redirect("/cart")
    return render(request, "checkout.html", lines=lines, total=total, form={}, errors=[])


@router.post("/checkout")
def place_order(
    request: Request,
    full_name: str = Form(""),
    address: str = Form(""),
    city: str = Form(""),
    postcode: str = Form(""),
    user=Depends(require_user),
):
    form = {"full_name": full_name, "address": address, "city": city, "postcode": postcode}
    with store.connect(db_path(request)) as conn:
        lines, total = load_cart(conn, user["id"])
        if not lines:
            return redirect("/cart")
        errors, status = validate_address(form), 422
        short = [line.name for line in lines if line.quantity > line.stock]
        if not errors and short:
            errors = [f"{name} no longer has enough stock." for name in short]
            status = 409
        if errors:
            ctx = {"lines": lines, "total": total, "form": form, "errors": errors}
            return render(request, "checkout.html", status_code=status, **ctx)
        order_id = conn.execute(
            "INSERT INTO orders(user_id, total_cents, full_name, address, city, postcode)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], total, *(form[f].strip() for f in FIELDS)),
        ).lastrowid
        for line in lines:
            conn.execute(
                "INSERT INTO order_lines(order_id, product_id, name, price_cents, quantity)"
                " VALUES (?, ?, ?, ?, ?)",
                (order_id, line.product_id, line.name, line.price_cents, line.quantity),
            )
            conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (line.quantity, line.product_id),
            )
        conn.execute("DELETE FROM cart_items WHERE user_id = ?", (user["id"],))
    flash(request, f"Thank you! Your order #{order_id} has been placed.")
    return redirect(f"/orders/{order_id}")


@router.get("/orders")
def order_history(request: Request, user=Depends(require_user)):
    with store.connect(db_path(request)) as conn:
        orders = conn.execute(
            "SELECT id, total_cents, created_at FROM orders WHERE user_id = ? ORDER BY id DESC",
            (user["id"],),
        ).fetchall()
    return render(request, "orders.html", orders=orders)


@router.get("/orders/{order_id}")
def order_detail(request: Request, order_id: int, user=Depends(require_user)):
    with store.connect(db_path(request)) as conn:
        order = conn.execute(
            "SELECT * FROM orders WHERE id = ? AND user_id = ?", (order_id, user["id"])
        ).fetchone()
        if order is None:
            raise HTTPException(status_code=404)
        lines = conn.execute("SELECT * FROM order_lines WHERE order_id = ?", (order_id,)).fetchall()
    return render(request, "order.html", order=order, lines=lines)
