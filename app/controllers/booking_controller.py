"""Wedding jewellery consultation booking blueprint and controller (Sprint 4)."""

from __future__ import annotations

from datetime import date, datetime

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.booking_model import WeddingBookingModel
from app.models.product_model import ProductModel
from app.services.security import clean_phone, login_required, role_required, validate_name, validate_phone

booking_bp = Blueprint("bookings", __name__)

STAFF_ROLES = {"admin", "manager", "shop_staff"}


class BookingController(BaseController):
    """Customer wedding consultation booking and staff scheduling decisions."""

    def _is_staff(self) -> bool:
        return (self.current_user.get("role_name") or "").lower() in STAFF_ROLES

    def list_bookings(self):
        uid = int(self.current_user["id"])
        model = WeddingBookingModel(self.db)
        bookings = model.list_all_for_staff() if self._is_staff() else model.list_for_user(uid)
        wedding_products, _ = ProductModel(self.db).search_and_filter(
            category_slugs=["wedding"], page=1, per_page=20
        )
        return self.render(
            "bookings.html",
            bookings=bookings,
            wedding_products=wedding_products,
            is_staff=self._is_staff(),
        )

    def create_booking(self):
        uid = int(self.current_user["id"])
        date_raw = (request.form.get("preferred_date") or "").strip()
        time_raw = (request.form.get("preferred_time") or "").strip()
        contact_name = (request.form.get("contact_name") or "").strip()
        contact_phone = (request.form.get("contact_phone") or "").strip()
        interests = (request.form.get("wedding_interests") or "").strip()
        notes = (request.form.get("notes") or "").strip()[:1000]
        selected_ids = ",".join(
            pid.strip() for pid in request.form.getlist("selected_products") if pid.strip().isdigit()
        )

        errors: list[str] = []
        try:
            pref_date = datetime.strptime(date_raw, "%Y-%m-%d").date()
            if pref_date < date.today():
                errors.append("Preferred consultation date cannot be in the past.")
        except ValueError:
            errors.append("Enter a valid preferred date (YYYY-MM-DD).")
            pref_date = None

        if not time_raw:
            errors.append("Select a preferred consultation time.")
        if err := validate_name(contact_name, "Contact name"):
            errors.append(err)
        if err := validate_phone(contact_phone):
            errors.append(err)

        if errors:
            for msg in errors:
                self.flash_error(msg)
            return self.redirect_to("bookings.list_bookings"), 400

        model = WeddingBookingModel(self.db)
        ref = model.generate_reference()
        booking_id = model.create(
            {
                "booking_reference": ref,
                "user_id": uid,
                "preferred_date": pref_date.isoformat(),
                "preferred_time": time_raw[:20],
                "contact_name": contact_name[:120],
                "contact_phone": clean_phone(contact_phone),
                "wedding_interests": interests[:255],
                "selected_product_ids": selected_ids[:255],
                "notes": notes,
                "status": "pending",
                "staff_note": "",
            }
        )
        self.notify_user(
            user_id=uid,
            event_type="booking_requested",
            title=f"Wedding consultation {ref} requested",
            message=f"Appointment requested for {pref_date.isoformat()} at {time_raw}. Staff will confirm shortly.",
        )
        self.log_activity(
            action="WEDDING_BOOKING_CREATED",
            details=f"Created wedding consultation booking {ref}.",
            entity_type="wedding_booking",
            entity_id=booking_id,
        )
        self.flash_success(f"Wedding consultation booking {ref} received!")
        return self.redirect_to("bookings.list_bookings")

    def staff_update_status(self, booking_reference: str):
        model = WeddingBookingModel(self.db)
        booking = model.find_by_reference(booking_reference)
        if not booking:
            abort(404)

        new_status = (request.form.get("status") or "").strip().lower()
        if new_status not in {"accepted", "rescheduled", "declined", "completed"}:
            self.flash_error("Invalid booking decision.")
            return self.redirect_to("bookings.staff_bookings"), 400

        update_fields: dict = {
            "status": new_status,
            "staff_note": (request.form.get("staff_note") or "").strip()[:1000],
            "handled_by": int(self.current_user["id"]),
        }
        new_date_raw = (request.form.get("preferred_date") or "").strip()
        new_time_raw = (request.form.get("preferred_time") or "").strip()
        if new_status == "rescheduled" and new_date_raw:
            try:
                dt = datetime.strptime(new_date_raw, "%Y-%m-%d").date()
                update_fields["preferred_date"] = dt.isoformat()
            except ValueError:
                self.flash_error("Invalid rescheduled date.")
                return self.redirect_to("bookings.staff_bookings"), 400
            if new_time_raw:
                update_fields["preferred_time"] = new_time_raw[:20]

        model.update(int(booking["id"]), update_fields)
        self.notify_user(
            user_id=int(booking["user_id"]),
            event_type="booking_updated",
            title=f"Consultation {booking_reference} {new_status}",
            message=f"Your wedding consultation {booking_reference} has been {new_status}.",
        )
        self.log_activity(
            action="WEDDING_BOOKING_UPDATED",
            details=f"Updated wedding booking {booking_reference} to {new_status}.",
            entity_type="wedding_booking",
            entity_id=int(booking["id"]),
        )
        self.flash_success(f"Booking {booking_reference} updated to {new_status}.")
        return self.redirect_to("bookings.staff_bookings")


_controller = BookingController()


@booking_bp.route("/bookings", methods=["GET"])
@login_required
def list_bookings():
    return _controller.list_bookings()


@booking_bp.route("/bookings/create", methods=["POST"])
@login_required
def create_booking():
    return _controller.create_booking()


@booking_bp.route("/staff/bookings", methods=["GET"])
@login_required
@role_required("admin", "manager", "shop_staff")
def staff_bookings():
    return _controller.list_bookings()


@booking_bp.route("/staff/bookings/<booking_reference>/status", methods=["POST"])
@login_required
@role_required("admin", "manager", "shop_staff")
def staff_update_status(booking_reference: str):
    return _controller.staff_update_status(booking_reference)
