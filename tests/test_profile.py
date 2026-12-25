"""Pytest suite for Sprint 1 Profile & Delivery Addresses (US-05)."""

from __future__ import annotations

from werkzeug.security import generate_password_hash

from app.models.address_model import AddressModel
from app.models.user_model import RoleModel, UserModel
from tests.conftest import extract_csrf, login_via_post


def test_us05_profile_update_valid_and_invalid(client, db):
    acct = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    csrf = extract_csrf(acct.data)

    # Valid update (email cannot be changed by user)
    resp = client.post(
        "/profile/update",
        data={
            "csrf_token": csrf,
            "full_name": "Sumit Kumar Mandal",
            "phone": "9801112233",
            "date_of_birth": "2001-06-20",
            "email": "hacked@evil.com",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Profile updated successfully." in resp.data

    user = UserModel(db).find_by_email("sumit@jewelnest.local")
    assert user is not None
    assert user["full_name"] == "Sumit Kumar Mandal"
    assert user["phone"] == "9801112233"

    # Invalid phone rejected
    bad_resp = client.post(
        "/profile/update",
        data={
            "csrf_token": extract_csrf(resp.data),
            "full_name": "Sumit Kumar Mandal",
            "phone": "123",
            "date_of_birth": "2099-01-01",
        },
    )
    assert bad_resp.status_code == 400


def test_us05_address_crud_and_ownership_protection(client, db):
    # Create a second customer in test DB
    role = RoleModel(db).find_by_name("customer")
    other_id = UserModel(db).create_customer(
        full_name="Priya Shrestha",
        email="priya@example.com",
        phone="9840001122",
        password_hash=generate_password_hash("Priya@2026!"),
        role_id=role["id"],
    )
    other_addr_id = AddressModel(db).create_for_user(
        other_id,
        {
            "address_type": "Home",
            "receiver_name": "Priya Shrestha",
            "phone": "9840001122",
            "province": "Gandaki",
            "city": "Pokhara",
            "street": "Lakeside",
            "house_details": "House 12",
            "is_default": True,
        },
    )

    # Log in as Sumit
    acct = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    csrf = extract_csrf(acct.data)

    # Add address
    add_resp = client.post(
        "/addresses/add",
        data={
            "csrf_token": csrf,
            "address_type": "Other",
            "receiver_name": "Sumit Mandal",
            "phone": "9800005555",
            "province": "Koshi",
            "city": "Biratnagar",
            "street": "Main Road",
            "house_details": "Floor 2",
            "is_default": "1",
        },
        follow_redirects=True,
    )
    assert add_resp.status_code == 200
    assert b"Biratnagar" in add_resp.data

    sumit = UserModel(db).find_by_email("sumit@jewelnest.local")
    sumit_addrs = AddressModel(db).list_for_user(sumit["id"])
    created_addr = next(a for a in sumit_addrs if a["city"] == "Biratnagar")

    # Edit own address
    edit_resp = client.post(
        f"/addresses/{created_addr['id']}/edit",
        data={
            "csrf_token": extract_csrf(add_resp.data),
            "address_type": "Office",
            "receiver_name": "Sumit Mandal",
            "phone": "9800005555",
            "province": "Koshi",
            "city": "Dharan",
            "street": "Bhanu Chowk",
            "house_details": "Block B",
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert b"Dharan" in edit_resp.data

    # Permission case: cannot edit or delete Priya's address -> 403
    csrf_now = extract_csrf(edit_resp.data)
    forbid_edit = client.post(
        f"/addresses/{other_addr_id}/edit",
        data={
            "csrf_token": csrf_now,
            "address_type": "Home",
            "receiver_name": "Attacker",
            "phone": "9800009999",
            "province": "Bagmati",
            "city": "Kathmandu",
            "street": "Thamel",
            "house_details": "",
        },
    )
    assert forbid_edit.status_code == 403

    forbid_del = client.post(
        f"/addresses/{other_addr_id}/delete",
        data={"csrf_token": csrf_now},
    )
    assert forbid_del.status_code == 403
    assert AddressModel(db).find_by_id(other_addr_id) is not None

    # Delete own address succeeds
    del_resp = client.post(
        f"/addresses/{created_addr['id']}/delete",
        data={"csrf_token": csrf_now},
        follow_redirects=True,
    )
    assert del_resp.status_code == 200
    assert AddressModel(db).find_by_id(created_addr["id"]) is None
