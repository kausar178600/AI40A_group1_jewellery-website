"""Pytest suite for Sprint 5: Product Mgmt, Inventory, Staff Admin, Dashboard, Reports, CMS."""

from __future__ import annotations

from datetime import date, timedelta

from tests.conftest import extract_csrf, login_via_post


def test_sprint5_product_and_inventory_management_and_role_blocks(client, db):
    # Customer blocked from staff product & inventory tools -> 403
    cust = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    cust_csrf = extract_csrf(cust.data)
    assert client.get("/staff/products").status_code == 403
    assert client.get("/staff/inventory").status_code == 403
    client.post("/logout", data={"csrf_token": cust_csrf})

    # Shop staff creates a new product
    shop = login_via_post(client, "shop@jewelnest.local", "Staff@2026!")
    prod_resp = client.post(
        "/staff/products/create",
        data={
            "csrf_token": extract_csrf(shop.data),
            "sku": "JN-NEW-999",
            "name": "Himalayan Gold Pendant",
            "material": "22K Gold",
            "metal_type": "Yellow Gold",
            "primary_category_id": "4",
            "collection_id": "3",
            "purity_id": "2",
            "net_weight_grams": "6.50",
            "making_charge_type": "percentage",
            "making_charge_value": "12",
            "stone_charge_npr": "0",
            "hallmark_fee_npr": "350",
            "stock_quantity": "4",
            "description": "Hand-engraved 22K gold pendant crafted in Kathmandu.",
        },
        follow_redirects=True,
    )
    assert prod_resp.status_code == 200
    assert b"Himalayan Gold Pendant" in prod_resp.data

    # Shop staff blocked from inventory-only route -> 403
    assert client.get("/staff/inventory").status_code == 403
    client.post("/logout", data={"csrf_token": extract_csrf(prod_resp.data)})

    # Inventory staff updates stock to 0 -> product becomes Out of Stock
    inv = login_via_post(client, "inventory@jewelnest.local", "Inventory@2026!")
    inv_page = client.get("/staff/inventory")
    assert inv_page.status_code == 200
    upd = client.post(
        "/staff/inventory/1/update",
        data={
            "csrf_token": extract_csrf(inv_page.data),
            "stock_quantity": "0",
            "low_stock_threshold": "3",
            "reason": "Showroom reservation hold",
        },
        follow_redirects=True,
    )
    assert upd.status_code == 200
    assert b"Out of Stock" in upd.data
    row = db.query_one("SELECT availability_status FROM products WHERE id = 1")
    assert row["availability_status"] == "Out of Stock"


def test_sprint5_staff_admin_create_deactivate_blocks_login(client):
    # Manager blocked from /admin/staff -> 403
    mgr = login_via_post(client, "manager@jewelnest.local", "Manager@2026!")
    assert client.get("/admin/staff").status_code == 403
    client.post("/logout", data={"csrf_token": extract_csrf(mgr.data)})

    # Admin creates a new shop_staff user
    adm = login_via_post(client, "admin@jewelnest.local", "Admin@2026!")
    staff_page = client.get("/admin/staff")
    assert staff_page.status_code == 200
    created = client.post(
        "/admin/staff/save",
        data={
            "csrf_token": extract_csrf(staff_page.data),
            "full_name": "Kausar Ansari",
            "email": "kausar.staff@jewelnest.local",
            "phone": "9860001122",
            "password": "StaffUser@2026!",
            "role_name": "shop_staff",
            "status": "Active",
        },
        follow_redirects=True,
    )
    assert created.status_code == 200
    assert b"Kausar Ansari" in created.data

    # Admin deactivates shop_staff (id=4) -> cannot sign in
    toggled = client.post(
        "/admin/staff/4/toggle",
        data={"csrf_token": extract_csrf(created.data)},
        follow_redirects=True,
    )
    assert toggled.status_code == 200
    assert b"deactivated" in toggled.data

    client.post("/logout", data={"csrf_token": extract_csrf(toggled.data)})
    csrf_login = extract_csrf(client.get("/login").data)
    blocked = client.post(
        "/login",
        data={"csrf_token": csrf_login, "email": "shop@jewelnest.local", "password": "Staff@2026!"},
    )
    assert blocked.status_code == 401


def test_sprint5_dashboard_reports_csv_and_cms_publication(client):
    # Customer blocked from dashboard, reports, cms -> 403
    cust = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    assert client.get("/admin/dashboard").status_code == 403
    assert client.get("/admin/reports").status_code == 403
    assert client.get("/admin/content").status_code == 403
    client.post("/logout", data={"csrf_token": extract_csrf(cust.data)})

    # Manager accesses dashboard & reports + CSV export
    mgr = login_via_post(client, "manager@jewelnest.local", "Manager@2026!")
    dash = client.get("/admin/dashboard")
    assert dash.status_code == 200
    assert b"Management Dashboard" in dash.data
    assert b"ORD-" not in dash.data  # summary counts only

    rep = client.get("/admin/reports")
    assert rep.status_code == 200
    assert b"ORD-100001" in rep.data

    csv_resp = client.get("/admin/reports/export.csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type
    assert b"ORD-100001" in csv_resp.data

    # Manager blocked from /admin/content (admin-only)
    assert client.get("/admin/content").status_code == 403
    client.post("/logout", data={"csrf_token": extract_csrf(dash.data)})

    # Admin publishes a banner and verifies it appears on /browse
    adm = login_via_post(client, "admin@jewelnest.local", "Admin@2026!")
    cms_page = client.get("/admin/content")
    assert cms_page.status_code == 200
    today = date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=5)).isoformat()
    saved = client.post(
        "/admin/content/save",
        data={
            "csrf_token": extract_csrf(cms_page.data),
            "content_type": "banner",
            "status": "published",
            "title": "Teej Gold Festival Showcase",
            "promo_link": "/category/gold",
            "start_date": today,
            "end_date": tomorrow,
            "body": "Special 22K gold collection highlight.",
        },
        follow_redirects=True,
    )
    assert saved.status_code == 200
    browse = client.get("/browse")
    assert b"Teej Gold Festival Showcase" in browse.data
