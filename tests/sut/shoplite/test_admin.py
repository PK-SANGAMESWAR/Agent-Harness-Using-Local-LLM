import pytest

from sut.shoplite import store

from .conftest import login

NEW = {"name": "Garden Bench", "category": "garden", "price": "149.50", "stock": "4",
       "description": "Two-seat oak bench."}  # fmt: skip


@pytest.fixture
def admin(shop_client):
    login(shop_client, "admin@shoplite.test", "admin-pass")
    return shop_client


def test_admin_requires_login(shop_client):
    r = shop_client.get("/admin/products", follow_redirects=False)
    assert r.headers["location"] == "/login?next=/admin/products"


def test_admin_forbidden_for_customers(shop_client):
    login(shop_client)
    r = shop_client.get("/admin/products")
    assert r.status_code == 403 and "Admins only" in r.text
    assert shop_client.post("/admin/products/1/delete").status_code == 403


def test_admin_link_only_for_admins(shop_client):
    login(shop_client)
    assert 'href="/admin/products"' not in shop_client.get("/").text
    shop_client.post("/logout")
    login(shop_client, "admin@shoplite.test", "admin-pass")
    assert 'href="/admin/products"' in shop_client.get("/").text


def test_admin_lists_every_product(admin):
    html = admin.get("/admin/products").text
    assert html.count('class="admin-row"') == len(store.SEED_PRODUCTS)


def test_create_product(admin):
    r = admin.post("/admin/products/new", data=NEW)
    assert r.url.path == "/admin/products" and "Garden Bench" in r.text
    html = admin.get("/search?q=bench").text
    assert "Garden Bench" in html and "$149.50" in html


@pytest.mark.parametrize(
    ("fields", "error"),
    [
        ({"name": " "}, "Name is required"),
        ({"category": "toys"}, "Choose a category"),
        ({"price": "abc"}, "Price must be a positive amount"),
        ({"price": "0"}, "Price must be a positive amount"),
        ({"price": "-3"}, "Price must be a positive amount"),
        ({"stock": "-1"}, "Stock must be a whole number of 0 or more"),
        ({"stock": "2.5"}, "Stock must be a whole number of 0 or more"),
    ],
)
def test_create_rejects_bad_input(admin, fields, error):
    r = admin.post("/admin/products/new", data=NEW | fields)
    assert r.status_code == 422 and error in r.text
    with store.connect(admin.app.state.db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == len(
            store.SEED_PRODUCTS
        )


def test_edit_form_is_prefilled(admin):
    name = store.SEED_PRODUCTS[0][0]
    assert f'value="{name}"' in admin.get("/admin/products/1/edit").text


def test_edit_product_persists(admin):
    admin.post("/admin/products/1/edit", data=NEW | {"name": "Renamed Guide", "price": "9.99"})
    html = admin.get("/products/1").text
    assert "<h1>Renamed Guide</h1>" in html and "$9.99" in html


def test_delete_product(admin):
    admin.post("/admin/products/2/delete")
    assert admin.get("/products/2").status_code == 404


def test_edit_unknown_product_is_404(admin):
    assert admin.get("/admin/products/999/edit").status_code == 404
