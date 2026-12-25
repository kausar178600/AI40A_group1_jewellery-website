"""Pytest suite for Sprint 3: Wishlist, Comparison, Cart, Orders, Negotiations, Custom Design."""

from __future__ import annotations

import io
from werkzeug.security import generate_password_hash

from app.models.user_model import RoleModel, UserModel
from tests.conftest import extract_csrf, login_via_post


def _create_second_customer(db) -> int:
    role = RoleModel(db).find_by_name("customer")
    return UserModel(db).create_customer(
        full_name="Priya Shrestha",
        email="priya.s3@example.com",
        phone="9840009911",
        password_hash=generate_password_hash("Priya@2026!"),
        role_id=role["id"],
    )


def test_sprint3_wishlist_add_unavailable_label_and_remove(client):
    assert client.get("/wishlist", follow_redirects=False).status_code == 302

    acct = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    csrf = extract_csrf(acct.data)

    # Seeded wishlist already has product 1 and out-of-stock product 6
    wl = client.get("/wishlist")
    assert wl.status_code == 200
    assert b"Unavailable" in wl.data

    # Add product 2
    add_resp = client.post(
        "/wishlist/add/2",
        data={"csrf_token": csrf},
        follow_redirects=True,
    )
    assert add_resp.status_code == 200
    assert b"Royal Kundan Bridal Ring" in add_resp.data

    # Remove product 2
    rem_resp = client.post(
        "/wishlist/remove/2",
        data={"csrf_token": extract_csrf(add_resp.data)},
        follow_redirects=True,
    )
    assert rem_resp.status_code == 200
    assert b"Removed piece from your wishlist." in rem_resp.data


def test_sprint3_comparison_requires_two_handles_missing_and_removes(client, db):
    page = client.get("/compare")
    assert page.status_code == 200
    product_page = client.get("/product/classic-solitaire-diamond-ring")
    assert product_page.status_code == 200
    csrf = extract_csrf(product_page.data)

    # Add 1st item -> prompts for at least 2
    r1 = client.post("/compare/add/1", data={"csrf_token": csrf}, follow_redirects=True)
    assert r1.status_code == 200
    assert b"minimum 2 required" in r1.data

    # Set purity_label empty on product 4 in test DB to verify missing-attribute handling
    db.execute("UPDATE products SET purity_label = '' WHERE id = 4")
    r2 = client.post("/compare/add/4", data={"csrf_token": extract_csrf(r1.data)}, follow_redirects=True)
    assert r2.status_code == 200
    assert b"Classic Solitaire Diamond Ring" in r2.data
    assert b"Information unavailable" in r2.data

    # Remove item drops back below 2
    rem = client.post("/compare/remove/4", data={"csrf_token": extract_csrf(r2.data)}, follow_redirects=True)
    assert rem.status_code == 200
    assert b"minimum 2 required" in rem.data


def test_sprint3_cart_stock_checks_and_order_request_submission(client, db):
    acct = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    csrf = extract_csrf(acct.data)

    # Out-of-stock product (id=6) cannot be added to cart
    bad_add = client.post("/cart/add/6", data={"csrf_token": csrf}, follow_redirects=True)
    assert bad_add.status_code == 200
    assert b"out of stock" in bad_add.data.lower()

    # Add in-stock product (id=2) and submit order request
    ok_add = client.post("/cart/add/2", data={"csrf_token": extract_csrf(bad_add.data)}, follow_redirects=True)
    assert ok_add.status_code == 200
    assert b"Shopping Cart" in ok_add.data

    sub = client.post(
        "/orders/submit",
        data={"csrf_token": extract_csrf(ok_add.data), "customer_notes": "Ring size US 7"},
        follow_redirects=True,
    )
    assert sub.status_code == 200
    assert b"ORD-" in sub.data
    assert b"Pending" in sub.data

    # Other customer cannot view Sumit's order -> 403
    _create_second_customer(db)
    client.post("/logout", data={"csrf_token": extract_csrf(sub.data)})
    login_via_post(client, "priya.s3@example.com", "Priya@2026!")
    assert client.get("/orders/ORD-100001").status_code == 403


def test_sprint3_negotiation_chat_and_staff_reply(client, db):
    acct = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    csrf = extract_csrf(acct.data)

    start = client.post(
        "/negotiations/start",
        data={
            "csrf_token": csrf,
            "subject": "Offer on Royal Kundan Ring",
            "proposed_price_npr": "98000",
            "product_id": "2",
            "message": "Can we finalise at NPR 98,000?",
        },
        follow_redirects=True,
    )
    assert start.status_code == 200
    assert b"Offer on Royal Kundan Ring" in start.data
    assert b"98,000" in start.data

    # Other customer blocked from Sumit's thread (#1)
    _create_second_customer(db)
    client.post("/logout", data={"csrf_token": extract_csrf(start.data)})
    login_via_post(client, "priya.s3@example.com", "Priya@2026!")
    assert client.get("/negotiations/1").status_code == 403

    # Shop staff can reply and accept/counter
    client.post("/logout", data={"csrf_token": extract_csrf(client.get("/negotiations").data)})
    staff = login_via_post(client, "shop@jewelnest.local", "Staff@2026!")
    reply = client.post(
        "/negotiations/1/message",
        data={
            "csrf_token": extract_csrf(staff.data),
            "offer_status": "accepted",
            "proposed_price_npr": "96500",
            "message": "Offer accepted at NPR 96,500.",
        },
        follow_redirects=True,
    )
    assert reply.status_code == 200
    assert b"ACCEPTED" in reply.data


def test_sprint3_custom_design_submit_staff_quote_and_customer_approval(client, db):
    acct = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    csrf = extract_csrf(acct.data)
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64

    sub = client.post(
        "/custom-design/submit",
        data={
            "csrf_token": csrf,
            "jewellery_type": "Necklace",
            "metal_type": "Yellow Gold",
            "purity_code": "22K",
            "target_size": "18 in",
            "design_preferences": "Traditional lotus pendant with filigree border.",
            "reference_image": (io.BytesIO(png_bytes), "sketch.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert sub.status_code == 200
    assert b"CUSDES-" in sub.data

    # Staff reviews & quotes seeded CUSDES-100001 -> Sumit approves
    client.post("/logout", data={"csrf_token": extract_csrf(sub.data)})
    staff = login_via_post(client, "shop@jewelnest.local", "Staff@2026!")
    rev = client.post(
        "/staff/custom-design/CUSDES-100001/review",
        data={
            "csrf_token": extract_csrf(staff.data),
            "status": "quoted",
            "estimated_quote_npr": "91000",
            "feasibility_note": "Ready to craft in 12 days.",
        },
        follow_redirects=True,
    )
    assert rev.status_code == 200
    assert b"91,000" in rev.data

    client.post("/logout", data={"csrf_token": extract_csrf(rev.data)})
    cust = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    dec = client.post(
        "/custom-design/CUSDES-100001/decision",
        data={
            "csrf_token": extract_csrf(cust.data),
            "decision": "approved",
            "customer_decision_note": "Approved, please proceed.",
        },
        follow_redirects=True,
    )
    assert dec.status_code == 200
    assert b"APPROVED" in dec.data
