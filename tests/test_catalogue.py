"""Pytest suite for Sprint 2 Browse, Search, Filter, Sort & Pagination (US-06, US-07)."""

from __future__ import annotations

from app.models.catalogue_model import CategoryModel


def test_us06_all_eight_categories_list_products(client):
    categories = [
        "gold",
        "silver",
        "rings",
        "necklaces",
        "earrings",
        "bracelets",
        "bangles",
        "wedding",
    ]
    for slug in categories:
        resp = client.get(f"/category/{slug}")
        assert resp.status_code == 200
        assert b"product-card" in resp.data
        assert b"availability-badge" in resp.data


def test_us06_empty_category_and_empty_collection_show_friendly_message(client, db):
    # Empty collection from seed
    col_resp = client.get("/browse?collection=limited-atelier")
    assert col_resp.status_code == 200
    assert b"No jewellery pieces found" in col_resp.data

    # Empty category created in test DB
    CategoryModel(db).create(
        {
            "slug": "anklets",
            "name": "Anklets",
            "description": "Empty test category",
            "display_order": 9,
            "is_active": 1,
        }
    )
    cat_resp = client.get("/category/anklets")
    assert cat_resp.status_code == 200
    assert b"No jewellery pieces found" in cat_resp.data


def test_us06_unknown_category_returns_404(client):
    resp = client.get("/category/nonexistent-category")
    assert resp.status_code == 404


def test_us07_search_filters_sorting_and_removable_chips(client):
    # Search by keyword
    q_resp = client.get("/search?q=Solitaire")
    assert q_resp.status_code == 200
    assert b"Classic Solitaire Diamond Ring" in q_resp.data

    # Combined filters: Silver + 925_SILVER + In Stock Only + sort low-to-high
    filt_resp = client.get(
        "/search?material=Silver&purity=925_SILVER&available_only=1&sort=low"
    )
    assert filt_resp.status_code == 200
    assert b"Sterling Infinity Band" in filt_resp.data
    assert b"Out of Stock" not in filt_resp.data
    # Active filter chips rendered with removal links
    assert b"filter-tag" in filt_resp.data
    assert b"Material: Silver" in filt_resp.data

    # Price range filter
    price_resp = client.get("/search?min_price=10000&max_price=20000")
    assert price_resp.status_code == 200

    # Sort high-to-low and newest
    assert client.get("/search?sort=high").status_code == 200
    assert client.get("/search?sort=newest").status_code == 200

    # No results state
    empty_resp = client.get("/search?q=UnicornPlatinum99999")
    assert empty_resp.status_code == 200
    assert b"No Jewellery Found" in empty_resp.data

    # Parameterised SQL safely treats SQL injection payloads as plain literal search strings
    sqli_resp = client.get("/search?q=' OR '1'='1")
    assert sqli_resp.status_code == 200
    assert b"No Jewellery Found" in sqli_resp.data


def test_us07_pagination_splits_32_products_across_pages(client):
    p1 = client.get("/search?page=1")
    p2 = client.get("/search?page=2")
    assert p1.status_code == 200
    assert p2.status_code == 200
    assert b"Showing 9 of 32 products" in p1.data
    assert b"Showing 9 of 32 products" in p2.data
    assert p1.data != p2.data
