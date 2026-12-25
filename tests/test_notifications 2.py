"""Pytest suite for Sprint 1 Notifications (US-24)."""

from __future__ import annotations

from werkzeug.security import generate_password_hash

from app.models.notification_model import NotificationModel
from app.models.user_model import RoleModel, UserModel
from tests.conftest import extract_csrf, login_via_post


def test_us24_notifications_generated_listed_marked_read_and_isolated(client, db):
    # Create a second user with a private notification
    role = RoleModel(db).find_by_name("customer")
    other_id = UserModel(db).create_customer(
        full_name="Sita Lama",
        email="sita.lama@example.com",
        phone="9851002233",
        password_hash=generate_password_hash("Sita@2026!"),
        role_id=role["id"],
    )
    other_notif_id = NotificationModel(db).create_notification(
        user_id=other_id,
        event_type="profile_updated",
        title="Private Sita Notification",
        message="Only Sita should see this.",
    )

    # Log in as Sumit and update profile -> generates new unread notification
    acct = login_via_post(client, "sumit@jewelnest.local", "Nest@2026!")
    csrf = extract_csrf(acct.data)
    client.post(
        "/profile/update",
        data={
            "csrf_token": csrf,
            "full_name": "Sumit Mandal",
            "phone": "9800000002",
        },
        follow_redirects=True,
    )

    notif_page = client.get("/notifications")
    assert notif_page.status_code == 200
    assert b"Profile updated" in notif_page.data
    assert b"Private Sita Notification" not in notif_page.data

    sumit = UserModel(db).find_by_email("sumit@jewelnest.local")
    unread_before = NotificationModel(db).count_unread(sumit["id"])
    assert unread_before >= 1

    # Permission check: Sumit cannot mark Sita's notification read
    csrf_notif = extract_csrf(notif_page.data)
    forbid_resp = client.post(
        f"/notifications/{other_notif_id}/read",
        data={"csrf_token": csrf_notif},
    )
    assert forbid_resp.status_code == 403

    # Mark all read reduces unread count to 0
    mark_all_resp = client.post(
        "/notifications/read-all",
        data={"csrf_token": csrf_notif},
        follow_redirects=True,
    )
    assert mark_all_resp.status_code == 200
    assert NotificationModel(db).count_unread(sumit["id"]) == 0


def test_us24_notifications_requires_login(client):
    resp = client.get("/notifications", follow_redirects=False)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]
