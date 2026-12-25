"""Pytest suite for Sprint 2 Product Details, Purity, Price Breakdown & Images (US-08..US-11)."""

from __future__ import annotations

import io

from tests.conftest import extract_csrf, login_via_post


def test_us08_us09_product_detail_and_purity_guide(client):
    resp = client.get("/product/classic-solitaire-diamond-ring")
    assert resp.status_code == 200
    assert b"Classic Solitaire Diamond Ring" in resp.data
    assert b"JN-RG-101" in resp.data
    assert b"22K (916 Hallmarked)" in resp.data
    assert b"4.85 g" in resp.data
    assert b"Natural Solitaire Diamond" in resp.data
    assert b"In Stock" in resp.data
    assert b"360" in resp.data

    # Pure metal product without gemstones handles null non-metal gracefully
    silver_resp = client.get("/product/sterling-infinity-band")
    assert silver_resp.status_code == 200
    assert b"no gemstones or non-metal components" in silver_resp.data

    # Dedicated purity guide page
    guide_resp = client.get("/purity-guide")
    assert guide_resp.status_code == 200
    assert b"24K" in guide_resp.data
    assert b"22K" in guide_resp.data
    assert b"18K" in guide_resp.data
    assert b"925 SILVER" in guide_resp.data
    assert b"indicative / demonstrative" in guide_resp.data


def test_us10_price_breakdown_shows_rates_separated_metrics_and_indicative_notice(client):
    resp = client.get("/product/1/price-breakdown")
    assert resp.status_code == 200
    assert b"Indicative Rates Last Updated" in resp.data
    assert b"Purity / Fineness" in resp.data
    assert b"Net Metal Weight" in resp.data
    assert b"Base Metal Value" in resp.data
    assert b"Making Charges" in resp.data
    assert b"Hallmarking" in resp.data
    assert b"Total INDICATIVE Price" in resp.data
    assert b"Authorised JewelNest staff must confirm the final binding price" in resp.data


def test_us11_product_images_zoom_360_and_safe_upload_permissions(client, db):
    # Customer cannot upload product images -> 403
    acct = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    cust_csrf = extract_csrf(acct.data)
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64

    forbid_resp = client.post(
        "/products/1/images/upload",
        data={
            "csrf_token": cust_csrf,
            "caption": "Customer Attempt",
            "view_type": "gallery",
            "image": (io.BytesIO(png_bytes), "ring.png"),
        },
        content_type="multipart/form-data",
    )
    assert forbid_resp.status_code == 403

    # Log out customer, log in as admin
    client.post("/logout", data={"csrf_token": cust_csrf})
    admin_acct = login_via_post(client, "admin@jewelnest.local", "Admin@2026!")
    admin_csrf = extract_csrf(admin_acct.data)

    # Disallowed extension rejected (400)
    bad_ext = client.post(
        "/products/1/images/upload",
        data={
            "csrf_token": admin_csrf,
            "caption": "Bad File",
            "view_type": "gallery",
            "image": (io.BytesIO(b"hello"), "malicious.txt"),
        },
        content_type="multipart/form-data",
    )
    assert bad_ext.status_code == 400

    # Fake PNG magic bytes rejected (400)
    bad_magic = client.post(
        "/products/1/images/upload",
        data={
            "csrf_token": admin_csrf,
            "caption": "Fake PNG",
            "view_type": "gallery",
            "image": (io.BytesIO(b"not-really-a-png"), "fake.png"),
        },
        content_type="multipart/form-data",
    )
    assert bad_magic.status_code == 400

    # Valid PNG upload succeeds and renames file safely
    ok_upload = client.post(
        "/products/1/images/upload",
        data={
            "csrf_token": admin_csrf,
            "caption": "Macro Clasp Photo",
            "view_type": "gallery",
            "image": (io.BytesIO(png_bytes), "../../evil_name.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert ok_upload.status_code == 200
    assert b"Product image uploaded safely." in ok_upload.data
    row = db.query_one(
        "SELECT image_url FROM product_images WHERE product_id = 1 AND caption = %s",
        ("Macro Clasp Photo",),
    )
    assert row is not None
    assert "evil_name" not in row["image_url"]
    assert row["image_url"].startswith("/static/uploads/products/1/prod_1_")


def test_custom_error_pages_render_without_tracebacks(client):
    not_found = client.get("/missing-jewellery-page")
    assert not_found.status_code == 404
    assert b"Error 404" in not_found.data
    assert b"Traceback" not in not_found.data

    # Non-existent product returns styled 404
    prod_404 = client.get("/product/999999")
    assert prod_404.status_code == 404
    assert b"Error 404" in prod_404.data
