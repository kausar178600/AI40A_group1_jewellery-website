"""Customer delivery address model with strict ownership checks."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class AddressModel(BaseModel):
    """Data access for customer delivery addresses."""

    table_name = "addresses"
    allowed_columns = frozenset(
        {
            "user_id",
            "address_type",
            "receiver_name",
            "phone",
            "province",
            "city",
            "street",
            "house_details",
            "is_default",
        }
    )

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        """List all delivery addresses belonging to a user, default first."""
        sql = (
            "SELECT * FROM addresses WHERE user_id = %s "
            "ORDER BY is_default DESC, updated_at DESC, id DESC"
        )
        return self.db.query_all(sql, (user_id,))

    def find_owned(self, address_id: int, user_id: int) -> dict[str, Any] | None:
        """Fetch an address only if it belongs to the given user."""
        sql = "SELECT * FROM addresses WHERE id = %s AND user_id = %s LIMIT 1"
        return self.db.query_one(sql, (address_id, user_id))

    def clear_default_for_user(self, user_id: int) -> int:
        sql = "UPDATE addresses SET is_default = 0 WHERE user_id = %s"
        return self.db.execute(sql, (user_id,))

    def create_for_user(self, user_id: int, data: dict[str, Any]) -> int:
        """Create a new address for user_id, clearing prior defaults if requested."""
        if data.get("is_default"):
            self.clear_default_for_user(user_id)
        payload = {**data, "user_id": user_id, "is_default": 1 if data.get("is_default") else 0}
        return self.create(payload)

    def update_owned(self, address_id: int, user_id: int, data: dict[str, Any]) -> bool:
        """Update an address only if owned by user_id."""
        existing = self.find_owned(address_id, user_id)
        if not existing:
            return False
        if data.get("is_default"):
            self.clear_default_for_user(user_id)
        payload = {**data, "is_default": 1 if data.get("is_default") else 0}
        self.update(address_id, payload)
        return True

    def delete_owned(self, address_id: int, user_id: int) -> bool:
        """Delete an address only if owned by user_id."""
        sql = "DELETE FROM addresses WHERE id = %s AND user_id = %s"
        affected = self.db.execute(sql, (address_id, user_id))
        return affected > 0
