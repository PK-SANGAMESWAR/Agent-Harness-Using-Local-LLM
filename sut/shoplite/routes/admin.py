"""Admin-only product CRUD."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, Depends, Form, HTTPException, Request

from sut.shoplite import store
from sut.shoplite.bugs import active_bugs
from sut.shoplite.web import db_path, flash, redirect, render, require_admin

router = APIRouter(prefix="/admin/products", dependencies=[Depends(require_admin)])

CATEGORIES = ("books", "electronics", "kitchen", "garden")


def parse_product(
    form: dict[str, str], allow_negative_stock: bool = False
) -> tuple[tuple | None, list[str]]:
    """Validate the form; return (name, category, price_cents, stock, description) or errors."""
    errors = []
    name = form["name"].strip()
    if not name:
        errors.append("Name is required.")
    if form["category"] not in CATEGORIES:
        errors.append("Choose a category.")
    try:
        price = Decimal(form["price"].strip())
        if not price.is_finite() or price <= 0:
            raise InvalidOperation
        price_cents = int((price * 100).to_integral_value())
    except InvalidOperation:
        errors.append("Price must be a positive amount.")
    stock_raw = form["stock"].strip()
    digits = stock_raw.removeprefix("-") if allow_negative_stock else stock_raw
    if not digits.isdigit():
        errors.append("Stock must be a whole number of 0 or more.")
    if errors:
        return None, errors
    return (name, form["category"], price_cents, int(stock_raw), form["description"].strip()), []


def _form(name="", category="", price="", stock="", description="") -> dict[str, str]:
    return {"name": name, "category": category, "price": price, "stock": stock,
            "description": description}  # fmt: skip


def _render_form(request: Request, form: dict, action: str, errors=(), status_code: int = 200):
    return render(
        request,
        "admin_form.html",
        status_code=status_code,
        form=form,
        action=action,
        categories=CATEGORIES,
        errors=errors,
    )


@router.get("")
def admin_products(request: Request):
    with store.connect(db_path(request)) as conn:
        products = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
    return render(request, "admin_products.html", products=products)


@router.get("/new")
def new_product_form(request: Request):
    return _render_form(request, _form(), "/admin/products/new")


@router.post("/new")
def create_product(
    request: Request,
    name: str = Form(""),
    category: str = Form(""),
    price: str = Form(""),
    stock: str = Form(""),
    description: str = Form(""),
):
    form = _form(name, category, price, stock, description)
    values, errors = parse_product(form, active_bugs(request).on("b27"))
    if errors:
        return _render_form(request, form, "/admin/products/new", errors, 422)
    with store.connect(db_path(request)) as conn:
        conn.execute(
            "INSERT INTO products(name, category, price_cents, stock, description)"
            " VALUES (?, ?, ?, ?, ?)",
            values,
        )
    flash(request, f"Created {values[0]}.")
    return redirect("/admin/products")


def _get(request: Request, product_id: int):
    with store.connect(db_path(request)) as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404)
    return row


@router.get("/{product_id}/edit")
def edit_product_form(request: Request, product_id: int):
    p = _get(request, product_id)
    form = _form(p["name"], p["category"], f"{p['price_cents'] / 100:.2f}", str(p["stock"]),
                 p["description"])  # fmt: skip
    return _render_form(request, form, f"/admin/products/{product_id}/edit")


@router.post("/{product_id}/edit")
def edit_product(
    request: Request,
    product_id: int,
    name: str = Form(""),
    category: str = Form(""),
    price: str = Form(""),
    stock: str = Form(""),
    description: str = Form(""),
):
    _get(request, product_id)
    form = _form(name, category, price, stock, description)
    values, errors = parse_product(form, active_bugs(request).on("b27"))
    if errors:
        return _render_form(request, form, f"/admin/products/{product_id}/edit", errors, 422)
    with store.connect(db_path(request)) as conn:
        conn.execute(
            "UPDATE products SET name = ?, category = ?, price_cents = ?, stock = ?,"
            " description = ? WHERE id = ?",
            (*values, product_id),
        )
    flash(request, f"Saved {values[0]}.")
    return redirect("/admin/products")


@router.post("/{product_id}/delete")
def delete_product(request: Request, product_id: int):
    p = _get(request, product_id)
    with store.connect(db_path(request)) as conn:
        conn.execute("DELETE FROM cart_items WHERE product_id = ?", (product_id,))
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    flash(request, f"Deleted {p['name']}.")
    return redirect("/admin/products")
