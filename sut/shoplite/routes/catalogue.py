"""Product list with pagination and category filter, product detail, search."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from sut.shoplite import store
from sut.shoplite.web import db_path, render

router = APIRouter()

PAGE_SIZE = 10


def parse_page(raw: str | None) -> int:
    try:
        return max(1, int(raw or 1))
    except ValueError:
        return 1


@router.get("/products")
def product_list(request: Request, page: str | None = None, category: str | None = None):
    number = parse_page(page)
    where, args = ("WHERE category = ?", [category]) if category else ("", [])
    with store.connect(db_path(request)) as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM products {where}", args).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM products {where} ORDER BY id LIMIT ? OFFSET ?",
            [*args, PAGE_SIZE, (number - 1) * PAGE_SIZE],
        ).fetchall()
        categories = [r[0] for r in conn.execute("SELECT DISTINCT category FROM products")]
    pages = max(1, -(-total // PAGE_SIZE))
    if number > pages:
        raise HTTPException(status_code=404)
    return render(
        request,
        "products.html",
        products=rows,
        page=number,
        pages=pages,
        category=category,
        categories=categories,
    )


@router.get("/products/{product_id}")
def product_detail(request: Request, product_id: int):
    with store.connect(db_path(request)) as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404)
    return render(request, "product.html", product=row)


@router.get("/search")
def search(request: Request, q: str = ""):
    term = q.strip()
    rows = []
    if term:
        like = f"%{term.lower()}%"
        with store.connect(db_path(request)) as conn:
            rows = conn.execute(
                "SELECT * FROM products WHERE lower(name) LIKE ? OR lower(category) LIKE ?"
                " ORDER BY id",
                (like, like),
            ).fetchall()
    return render(request, "search.html", products=rows, q=term)
