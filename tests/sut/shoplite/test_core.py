from sut.shoplite import store


def test_health_is_ok(shop_client):
    r = shop_client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_home_renders_layout_with_navigation(shop_client):
    r = shop_client.get("/")
    assert r.status_code == 200
    html = r.text
    assert "<title>ShopLite" in html
    for link in ['href="/products"', 'href="/cart"', 'href="/login"']:
        assert link in html


def test_reset_restores_seed(shop_client):
    app_db = shop_client.app.state.db_path
    with store.connect(app_db) as conn:
        conn.execute("DELETE FROM products")
    shop_client.post("/__sut/reset")
    with store.connect(app_db) as conn:
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    assert count == len(store.SEED_PRODUCTS)


def test_reset_is_not_linked_from_pages(shop_client):
    assert "__sut" not in shop_client.get("/").text


def test_seed_is_deterministic(make_client, tmp_path):
    a = store.list_all_products(make_client("none").app.state.db_path)
    store.reset(tmp_path / "other.db")
    assert a == store.list_all_products(tmp_path / "other.db")


def test_stylesheet_linked_from_layout_is_served(shop_client):
    r = shop_client.get("/static/shop.css")
    assert r.status_code == 200
    assert "text/css" in r.headers["content-type"]
