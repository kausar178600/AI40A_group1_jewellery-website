"""Administrator staff account & role management blueprint and controller (Sprint 5)."""

from __future__ import annotations

from flask import Blueprint, abort, request
from werkzeug.security import generate_password_hash

from app.controllers.base_controller import BaseController
from app.models.activity_log_model import ActivityLogModel
from app.models.staff_admin_model import STAFF_ROLE_NAMES, StaffAdminModel
from app.models.user_model import RoleModel
from app.services.security import (
    clean_phone,
    login_required,
    normalize_email,
    role_required,
    validate_email,
    validate_name,
    validate_password_strength,
    validate_phone,
)

staff_admin_bp = Blueprint("staff_admin", __name__)


class StaffAdminController(BaseController):
    """Administrator CRUD, role assignment, and activation/deactivation for staff accounts."""

    def manage_staff(self, status_code: int = 200):
        model = StaffAdminModel(self.db)
        staff_list = model.list_staff_accounts()
        counts = model.staff_summary_counts()
        roles = model.list_staff_roles()
        logs = ActivityLogModel(self.db).list_recent(limit=15)
        return self.render(
            "adminstrator.html",
            status_code=status_code,
            staff_list=staff_list,
            counts=counts,
            staff_roles=roles,
            activity_logs=logs,
        )

    def save_staff(self):
        staff_id_raw = (request.form.get("staff_id") or "").strip()
        full_name = (request.form.get("full_name") or "").strip()
        email = normalize_email(request.form.get("email") or "")
        phone = (request.form.get("phone") or "9800000000").strip()
        password = request.form.get("password") or ""
        role_name = (request.form.get("role_name") or "").strip().lower()
        is_active = (request.form.get("status") or "Active").strip().lower() == "active"

        errors: list[str] = []
        if err := validate_name(full_name, "Staff name"):
            errors.append(err)
        if err := validate_email(email):
            errors.append(err)
        if err := validate_phone(phone):
            errors.append(err)
        if role_name not in STAFF_ROLE_NAMES:
            errors.append("Select a valid staff role.")

        model = StaffAdminModel(self.db)
        existing_email = model.find_by_email(email)

        if not staff_id_raw:
            pw_errs = validate_password_strength(password)
            if pw_errs:
                errors.append(pw_errs[0])
            if existing_email:
                errors.append("An account with this email already exists.")
        else:
            if not staff_id_raw.isdigit():
                errors.append("Invalid staff account ID.")
            elif existing_email and int(existing_email["id"]) != int(staff_id_raw):
                errors.append("Another account already uses that email address.")
            if password:
                pw_errs = validate_password_strength(password)
                if pw_errs:
                    errors.append(pw_errs[0])

        if errors:
            for msg in errors:
                self.flash_error(msg)
            return self.manage_staff(status_code=400)

        if not staff_id_raw:
            new_id = model.create_staff_account(
                full_name=full_name,
                email=email,
                phone=clean_phone(phone),
                password_hash=generate_password_hash(password),
                role_name=role_name,
                is_active=is_active,
            )
            self.log_activity(
                action="STAFF_ACCOUNT_CREATED",
                details=f"Created staff account {full_name} ({email}) with role '{role_name}'.",
                entity_type="user",
                entity_id=new_id,
            )
            self.flash_success(f"Staff account for {full_name} created.")
        else:
            sid = int(staff_id_raw)
            target = model.find_with_role(sid)
            if not target:
                abort(404)
            role = RoleModel(self.db).find_by_name(role_name)
            update_data = {
                "full_name": full_name,
                "email": email,
                "phone": clean_phone(phone),
                "role_id": int(role["id"]),
                "is_active": 1 if is_active else 0,
            }
            if password:
                update_data["password_hash"] = generate_password_hash(password)
            model.update(sid, update_data)
            self.log_activity(
                action="STAFF_ACCOUNT_UPDATED",
                details=(
                    f"Updated {full_name}: role {target['role_name']} -> {role_name}, "
                    f"active={is_active}."
                ),
                entity_type="user",
                entity_id=sid,
            )
            self.flash_success(f"Staff account {full_name} updated.")

        return self.redirect_to("staff_admin.manage_staff")

    def toggle_active(self, user_id: int):
        model = StaffAdminModel(self.db)
        target = model.find_with_role(user_id)
        if not target:
            abort(404)
        if int(target["id"]) == int(self.current_user["id"]):
            self.flash_error("You cannot deactivate your own currently signed-in administrator account.")
            return self.redirect_to("staff_admin.manage_staff"), 400

        new_active = not bool(target.get("is_active"))
        model.update(user_id, {"is_active": 1 if new_active else 0})
        state_str = "reactivated" if new_active else "deactivated"
        self.log_activity(
            action="STAFF_ACCOUNT_REACTIVATED" if new_active else "STAFF_ACCOUNT_DEACTIVATED",
            details=f"Administrator {state_str} staff account {target['email']}.",
            entity_type="user",
            entity_id=user_id,
        )
        self.flash_success(f"Staff account {target['full_name']} {state_str}.")
        return self.redirect_to("staff_admin.manage_staff")


_controller = StaffAdminController()


@staff_admin_bp.route("/admin/staff", methods=["GET"])
@login_required
@role_required("admin")
def manage_staff():
    return _controller.manage_staff()


@staff_admin_bp.route("/admin/staff/save", methods=["POST"])
@login_required
@role_required("admin")
def save_staff():
    return _controller.save_staff()


@staff_admin_bp.route("/admin/staff/<int:user_id>/toggle", methods=["POST"])
@login_required
@role_required("admin")
def toggle_active(user_id: int):
    return _controller.toggle_active(user_id)
