"""Customer profile and delivery address blueprint and controller (US-05)."""

from __future__ import annotations

from datetime import date, datetime

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.activity_log_model import ActivityLogModel
from app.models.address_model import AddressModel
from app.models.user_model import UserModel
from app.services.security import (
    clean_phone,
    login_required,
    validate_name,
    validate_phone,
)

profile_bp = Blueprint("profile", __name__)

ALLOWED_ADDRESS_TYPES = {"Home", "Office", "Other"}


class ProfileController(BaseController):
    """Manages customer profile fields and customer-owned delivery addresses."""

    def _validate_address_form(self) -> tuple[dict, dict[str, str]]:
        address_type = (request.form.get("address_type") or "").strip()
        receiver_name = (request.form.get("receiver_name") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        province = (request.form.get("province") or "").strip()
        city = (request.form.get("city") or "").strip()
        street = (request.form.get("street") or "").strip()
        house_details = (request.form.get("house_details") or "").strip()
        is_default = request.form.get("is_default") in {"1", "true", "on", "yes"}

        errors: dict[str, str] = {}
        if address_type not in ALLOWED_ADDRESS_TYPES:
            errors["address_type"] = "Select an address type (Home, Office, or Other)."
        if err := validate_name(receiver_name, "Receiver name"):
            errors["receiver_name"] = err
        if err := validate_phone(phone):
            errors["phone"] = err
        if len(province) < 2 or len(province) > 80:
            errors["province"] = "Enter a valid province (2 to 80 characters)."
        if len(city) < 2 or len(city) > 80:
            errors["city"] = "Enter a valid city (2 to 80 characters)."
        if len(street) < 2 or len(street) > 160:
            errors["street"] = "Enter a valid area or street (2 to 160 characters)."
        if len(house_details) > 255:
            errors["house_details"] = "House details must be 255 characters or fewer."

        cleaned = {
            "address_type": address_type,
            "receiver_name": receiver_name,
            "phone": clean_phone(phone),
            "province": province,
            "city": city,
            "street": street,
            "house_details": house_details,
            "is_default": is_default,
        }
        return cleaned, errors

    def view_profile(self, status_code: int = 200, profile_errors: dict | None = None, address_errors: dict | None = None):
        user = UserModel(self.db).find_with_role(self.current_user["id"])
        addresses = AddressModel(self.db).list_for_user(self.current_user["id"])
        activities = ActivityLogModel(self.db).list_for_user(self.current_user["id"], limit=15)
        return self.render(
            "profilemanagment.html",
            status_code=status_code,
            profile_user=user,
            addresses=addresses,
            activities=activities,
            profile_errors=profile_errors or {},
            address_errors=address_errors or {},
        )

    def update_profile(self):
        full_name = (request.form.get("full_name") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        dob_raw = (request.form.get("date_of_birth") or "").strip()

        errors: dict[str, str] = {}
        if err := validate_name(full_name, "Full name"):
            errors["full_name"] = err
        if err := validate_phone(phone):
            errors["phone"] = err

        parsed_dob: str | None = None
        if dob_raw:
            try:
                dob_val = datetime.strptime(dob_raw, "%Y-%m-%d").date()
                if dob_val >= date.today():
                    errors["date_of_birth"] = "Date of birth must be in the past."
                else:
                    parsed_dob = dob_val.isoformat()
            except ValueError:
                errors["date_of_birth"] = "Enter a valid date of birth (YYYY-MM-DD)."

        if errors:
            for msg in errors.values():
                self.flash_error(msg)
            return self.view_profile(status_code=400, profile_errors=errors)

        uid = self.current_user["id"]
        # Explicitly update only permitted fields (never email, role_id, or password_hash)
        UserModel(self.db).update(
            uid,
            {
                "full_name": full_name,
                "phone": clean_phone(phone),
                "date_of_birth": parsed_dob,
            },
        )
        self.notify_user(
            user_id=uid,
            event_type="profile_updated",
            title="Profile updated",
            message="Your personal profile details were updated.",
        )
        self.log_activity(
            action="PROFILE_UPDATED",
            details="Customer updated personal profile details.",
            user_id=uid,
            entity_type="user",
            entity_id=uid,
        )
        self.flash_success("Profile updated successfully.")
        return self.redirect_to("profile.profile")

    def add_address(self):
        cleaned, errors = self._validate_address_form()
        if errors:
            for msg in errors.values():
                self.flash_error(msg)
            return self.view_profile(status_code=400, address_errors=errors)

        uid = self.current_user["id"]
        addr_id = AddressModel(self.db).create_for_user(uid, cleaned)
        self.notify_user(
            user_id=uid,
            event_type="address_added",
            title="Delivery address added",
            message=f"Added a new {cleaned['address_type']} delivery address in {cleaned['city']}.",
        )
        self.log_activity(
            action="ADDRESS_ADDED",
            details=f"Added {cleaned['address_type']} delivery address ({cleaned['city']}).",
            user_id=uid,
            entity_type="address",
            entity_id=addr_id,
        )
        self.flash_success("Delivery address saved.")
        return self.redirect_to("profile.profile")

    def edit_address(self, address_id: int):
        addr_model = AddressModel(self.db)
        existing = addr_model.find_by_id(address_id)
        if not existing:
            abort(404)
        if int(existing["user_id"]) != int(self.current_user["id"]):
            abort(403)

        cleaned, errors = self._validate_address_form()
        if errors:
            for msg in errors.values():
                self.flash_error(msg)
            return self.view_profile(status_code=400, address_errors=errors)

        uid = self.current_user["id"]
        addr_model.update_owned(address_id, uid, cleaned)
        self.notify_user(
            user_id=uid,
            event_type="address_updated",
            title="Delivery address updated",
            message=f"Updated your {cleaned['address_type']} delivery address in {cleaned['city']}.",
        )
        self.log_activity(
            action="ADDRESS_UPDATED",
            details=f"Updated {cleaned['address_type']} delivery address (#{address_id}).",
            user_id=uid,
            entity_type="address",
            entity_id=address_id,
        )
        self.flash_success("Delivery address updated.")
        return self.redirect_to("profile.profile")

    def delete_address(self, address_id: int):
        addr_model = AddressModel(self.db)
        existing = addr_model.find_by_id(address_id)
        if not existing:
            abort(404)
        if int(existing["user_id"]) != int(self.current_user["id"]):
            abort(403)

        uid = self.current_user["id"]
        addr_model.delete_owned(address_id, uid)
        self.notify_user(
            user_id=uid,
            event_type="address_deleted",
            title="Delivery address removed",
            message=f"Removed your {existing['address_type']} delivery address in {existing['city']}.",
        )
        self.log_activity(
            action="ADDRESS_DELETED",
            details=f"Removed {existing['address_type']} delivery address (#{address_id}).",
            user_id=uid,
            entity_type="address",
            entity_id=address_id,
        )
        self.flash_success("Delivery address deleted.")
        return self.redirect_to("profile.profile")


_controller = ProfileController()


@profile_bp.route("/account", methods=["GET"])
@login_required
def account():
    return _controller.view_profile()


@profile_bp.route("/profile", methods=["GET"])
@login_required
def profile():
    return _controller.view_profile()


@profile_bp.route("/profile/update", methods=["POST"])
@login_required
def update_profile():
    return _controller.update_profile()


@profile_bp.route("/addresses/add", methods=["POST"])
@login_required
def add_address():
    return _controller.add_address()


@profile_bp.route("/addresses/<int:address_id>/edit", methods=["POST"])
@login_required
def edit_address(address_id: int):
    return _controller.edit_address(address_id)


@profile_bp.route("/addresses/<int:address_id>/delete", methods=["POST"])
@login_required
def delete_address(address_id: int):
    return _controller.delete_address(address_id)
