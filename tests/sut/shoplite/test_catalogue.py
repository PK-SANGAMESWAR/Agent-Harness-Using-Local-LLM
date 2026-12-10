import pytest

from sut.shoplite import store

PAGE_SIZE = 10
TOTAL = len(store.SEED_PRODUCTS)  # 24 -> pages of 10, 10, 4


def cards(html: str) -> int:
    return html.count('class="card product"')


def test_first_page_is_full_with_next_link_only(shop_client):
    html = shop_client.get("/products").text
    assert cards(html) == PAGE_SIZE
    assert 'rel="next"' in html and 'rel="prev"' not in html


def test_last_page_holds_the_remainder(shop_client):
    last = -(-TOTAL // PAGE_SIZE)
    html = shop_client.get(f"/products?page={last}").text
    assert cards(html) == TOTAL - PAGE_SIZE * (last - 1)
    assert 'rel="next"' not in html and 'rel="prev"' in html


def test_every_product_appears_exactly_once_across_pages(shop_client):
    names = []
    for page in (1, 2, 3):
        html = shop_client.get(f"/products?page={page}").text
        names += [p[0] for p in store.SEED_PRODUCTS if f">{p[0]}<" in html]
    assert sorted(names) == sorted(p[0] for p in store.SEED_PRODUCTS)


def test_page_past_the_end_is_404(shop_client):
    assert shop_client.get("/products?page=99").status_code == 404


@pytest.mark.parametrize("page", ["0", "-3", "abc"])
def test_bad_page_numbers_fall_back_to_first_page(shop_client, page):
    r = shop_client.get(f"/products?page={page}")
    assert r.status_code == 200 and cards(r.text) == PAGE_SIZE


def test_category_filter(shop_client):
    html = shop_client.get("/products?category=books").text
    assert cards(html) == 6
    assert "Chef Knife" not in html


def test_product_detail_shows_price_and_stock(shop_client):
    name, _cat, price, stock, _desc = store.SEED_PRODUCTS[0]
    html = shop_client.get("/products/1").text
    assert f"<h1>{name}</h1>" in html
    assert f"${price / 100:,.2f}" in html
    assert f"{stock} in stock" in html


def test_unknown_product_is_404_page(shop_client):
    r = shop_client.get("/products/999")
    assert r.status_code == 404
    assert "<title>ShopLite" in r.text


def test_search_is_case_insensitive_on_name(shop_client):
    html = shop_client.get("/search?q=LAMP").text
    assert cards(html) == 1 and "Desk Lamp" in html


def test_search_matches_category(shop_client):
    assert cards(shop_client.get("/search?q=garden").text) >= 6


def test_search_without_hits_says_so(shop_client):
    html = shop_client.get("/search?q=zebra").text
    assert cards(html) == 0 and "No products match" in html


def test_search_form_in_layout(shop_client):
    html = shop_client.get("/").text
    assert 'role="search"' in html and 'name="q"' in html
