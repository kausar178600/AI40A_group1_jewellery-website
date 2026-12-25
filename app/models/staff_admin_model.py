"""Staff account & role administration model (Sprint 5)."""

from __future__ import annotations

from typing import Any

from app.models.user_model import RoleModel, UserModel

STAFF_ROLE_NAMES = ("admin", "manager", "shop_staff", "inventory_staff", "workshop_staff")


class StaffAdminModel(UserModel):
    """Administrator queries for managing staff accounts and roles."""

    def list_staff_accounts(self) -> list[dict[str, Any]]:
        placeholders = ", ".join(["%s"] * len(STAFF_ROLE_NAMES))
        sql = (
            "SELECT u.id, u.customer_code, u.full_name, u.email, u.phone, u.is_active, "
            "u.created_at, r.id AS role_id, r.name AS role_name "
            "FROM users u "
            "JOIN roles r ON r.id = u.role_id "
            f"WHERE r.name IN ({placeholders}) "
            "ORDER BY u.id ASC"
        )
        return self.db.query_all(sql, STAFF_ROLE_NAMES)

    def list_staff_roles(self) -> list[dict[str, Any]]:
        placeholders = ", ".join(["%s"] * len(STAFF_ROLE_NAMES))
        sql = f"SELECT * FROM roles WHERE name IN ({placeholders}) ORDER BY id ASC"
        return self.db.query_all(sql, STAFF_ROLE_NAMES)

    def staff_summary_counts(self) -> dict[str, int]:
        rows = self.list_staff_accounts()
        return {
            "total": len(rows),
            "managers": sum(1 for r in rows if r["role_name"] == "manager"),
            "shop_staff": sum(1 for r in rows if r["role_name"] == "shop_staff"),
            "inventory_staff": sum(1 for r in rows if r["role_name"] == "inventory_staff"),
            "workshop_staff": sum(1 for r in rows if r["role_name"] == "workshop_staff"),
            "admins": sum(1 for r in rows if r["role_name"] == "admin"),
        }

    def create_staff_account(
        self,
        full_name: str,
        email: str,
        phone: str,
        password_hash: str,
        role_name: str,
        is_active: bool = True,
    ) -> int:
        role = RoleModel(self.db).find_by_name(role_name)
        if not role:
            raise ValueError(f"Unknown role: {role_name}")
        prefix_map = {
            "admin": "ADM",
            "manager": "MGR",
            "shop_staff": "SHP",
            "inventory_staff": "INV",
            "workshop_staff": "WRK",
        }
        code = self.generate_unique_customer_code(prefix_map.get(role_name, "STF"))
        return self.create(
            {
                "customer_code": code,
                "role_id": int(role["id"]),
                "full_name": full_name.strip(),
                "email": email.strip().lower(),
                "phone": phone.strip(),
                "password_hash": password_hash,
                "is_email_verified": 1,
                "is_active": 1 if is_active else 0,
            }
        )
