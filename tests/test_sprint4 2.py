"""Pytest suite for Sprint 4: Bookings, Manufacturing, Delivery, Returns, Buyback, Reviews, Helpdesk."""

from __future__ import annotations

from datetime import date, timedelta
from werkzeug.security import generate_password_hash

from app.models.user_model import RoleModel, UserModel
from tests.conftest import extract_csrf, login_via_post


def _create_second_customer(db) -> int:
    role = RoleModel(db).find_by_name("customer")
    return UserModel(db).create_customer(
        full_name="Anil Gurung",
        email="anil.s4@example.com",
        phone="9840008877",
        password_hash=generate_password_hash("Anil@2026!"),
        role_id=role["id"],
    )


def test_sprint4_wedding_booking_create_past_date_rejected_and_staff_decision(client):
    acct = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    csrf = extract_csrf(acct.data)

    # Past date rejected
    past = (date.today() - timedelta(days=2)).isoformat()
    bad = client.post(
        "/bookings/create",
        data={
            "csrf_token": csrf,
            "preferred_date": past,
            "preferred_time": "11:00",
            "contact_name": "Sumit Mandal",
            "contact_phone": "9800000000",
        },
    )
    assert bad.status_code == 400

    # Future date accepted
    future = (date.today() + timedelta(days=10)).isoformat()
    ok = client.post(
        "/bookings/create",
        data={
            "csrf_token": csrf,
            "preferred_date": future,
            "preferred_time": "14:00",
            "contact_name": "Sumit Mandal",
            "contact_phone": "9800000000",
            "wedding_interests": "Bridal Gold Set",
            "selected_products": ["1", "9"],
        },
        follow_redirects=True,
    )
    assert ok.status_code == 200
    assert b"BKG-" in ok.data

    # Staff accepts seeded BKG-100001
    client.post("/logout", data={"csrf_token": extract_csrf(ok.data)})
    staff = login_via_post(client, "shop@jewelnest.local", "Staff@2026!")
    upd = client.post(
        "/staff/bookings/BKG-100001/status",
        data={
            "csrf_token": extract_csrf(staff.data),
            "status": "rescheduled",
            "preferred_date": future,
            "preferred_time": "15:30",
            "staff_note": "Moved to afternoon bridal suite.",
        },
        follow_redirects=True,
    )
    assert upd.status_code == 200
    assert b"RESCHEDULED" in upd.data


def test_sprint4_manufacturing_milestones_and_delivery_tracking_permissions(client, db):
    # Customer cannot record workshop milestones -> 403
    cust = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    cust_csrf = extract_csrf(cust.data)
    assert client.post(
        "/staff/manufacturing/milestone",
        data={"csrf_token": cust_csrf, "target_type": "order", "target_id": "2", "milestone_stage": "Casting", "status": "in_progress"},
    ).status_code == 403

    # Workshop staff records milestone
    client.post("/logout", data={"csrf_token": cust_csrf})
    wrk = login_via_post(client, "workshop@jewelnest.local", "Workshop@2026!")
    ms = client.post(
        "/staff/manufacturing/milestone",
        data={
            "csrf_token": extract_csrf(wrk.data),
            "target_type": "order",
            "target_id": "2",
            "milestone_stage": "Kundan Hand Setting",
            "status": "in_progress",
            "note": "Setting central polki stone.",
        },
        follow_redirects=True,
    )
    assert ms.status_code == 200
    assert b"Kundan Hand Setting" in ms.data

    # Workshop/shop staff updates delivery tracking
    deliv = client.post(
        "/staff/delivery/ORD-100002/update",
        data={
            "csrf_token": extract_csrf(ms.data),
            "fulfilment_mode": "collection",
            "status": "ready_for_collection",
            "tracking_reference": "JN-COL-9001",
            "collection_instructions": "Ready at New Road Desk 1.",
        },
        follow_redirects=True,
    )
    assert deliv.status_code == 200
    assert b"Ready For Collection" in deliv.data

    # Another customer cannot view Sumit's order tracking -> 403
    _create_second_customer(db)
    client.post("/logout", data={"csrf_token": extract_csrf(deliv.data)})
    login_via_post(client, "anil.s4@example.com", "Anil@2026!")
    assert client.get("/delivery/ORD-100002").status_code == 403


def test_sprint4_return_exchange_buyback_reviews_and_helpdesk(client, db):
    # Buyback policy page accessible publicly with effective date + estimator
    bb = client.get("/buyback?rate_code=gold-22k&weight=10")
    assert bb.status_code == 200
    assert b"Physical Inspection Disclaimer" in bb.data
    assert b"Indicative Buyback Value" in bb.data

    # Sumit submits exchange request on delivered order item #1
    cust = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    csrf = extract_csrf(cust.data)
    ret = client.post(
        "/returns/submit",
        data={
            "csrf_token": csrf,
            "order_item_id": "1",
            "request_type": "exchange",
            "reason": "Need size US 8 instead of US 7",
            "supporting_details": "Unworn with original tag.",
        },
        follow_redirects=True,
    )
    assert ret.status_code == 200
    assert b"RET-" in ret.data

    # Sumit edits existing review for order_item_id=1 (prevents duplicate)
    rev = client.post(
        "/reviews/submit",
        data={
            "csrf_token": extract_csrf(ret.data),
            "order_item_id": "1",
            "rating": "4",
            "comment": "Updated review after wearing for a week.",
        },
        follow_redirects=True,
    )
    assert rev.status_code == 200
    assert b"Your review was updated" in rev.data

    # Sumit opens a helpdesk ticket
    hlp = client.post(
        "/helpdesk/submit",
        data={
            "csrf_token": extract_csrf(rev.data),
            "request_type": "Sizing & Repair",
            "order_reference": "ORD-100001",
            "subject": "Ring sizing check",
            "description": "Can I bring my ring this Friday for resizing?",
        },
        follow_redirects=True,
    )
    assert hlp.status_code == 200
    assert b"HLP-" in hlp.data

    # Another customer cannot submit review/return for Sumit's order_item_id=1 or view HLP-100001 -> 403
    _create_second_customer(db)
    client.post("/logout", data={"csrf_token": extract_csrf(hlp.data)})
    other = login_via_post(client, "anil.s4@example.com", "Anil@2026!")
    other_csrf = extract_csrf(other.data)
    assert client.post(
        "/reviews/submit",
        data={"csrf_token": other_csrf, "order_item_id": "1", "rating": "1", "comment": "Fake"},
    ).status_code == 403
    assert client.post(
        "/returns/submit",
        data={"csrf_token": other_csrf, "order_item_id": "1", "request_type": "return", "reason": "Unauthorized"},
    ).status_code == 403
    assert client.get("/helpdesk/HLP-100001").status_code == 403
