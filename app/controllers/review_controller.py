"""Customer reviews and moderation blueprint and controller (Sprint 4)."""

from __future__ import annotations

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.order_model import OrderItemModel
from app.models.review_model import ReviewModel
from app.services.security import login_required, role_required

reviews_bp = Blueprint("reviews", __name__)

STAFF_ROLES = {"admin", "manager", "shop_staff"}


class ReviewController(BaseController):
    """Eligible-purchase product reviews, edit support, and staff moderation."""

    def _is_staff(self) -> bool:
        return (self.current_user.get("role_name") or "").lower() in STAFF_ROLES

    def list_reviews(self):
        uid = int(self.current_user["id"])
        model = ReviewModel(self.db)
        eligible = model.list_eligible_purchases(uid)
        moderation_queue = model.list_all_for_moderation() if self._is_staff() else []
        return self.render(
            "reviews.html",
            eligible_purchases=eligible,
            moderation_queue=moderation_queue,
            is_staff=self._is_staff(),
        )

    def submit_or_edit_review(self):
        uid = int(self.current_user["id"])
        order_item_id_raw = (request.form.get("order_item_id") or "").strip()
        rating_raw = (request.form.get("rating") or "").strip()
        comment = (request.form.get("comment") or "").strip()[:1500]

        if not order_item_id_raw.isdigit():
            self.flash_error("Invalid purchased item selected.")
            return self.redirect_to("reviews.list_reviews"), 400
        try:
            rating = int(rating_raw)
            if rating < 1 or rating > 5:
                raise ValueError
        except ValueError:
            self.flash_error("Rating must be a whole number from 1 to 5.")
            return self.redirect_to("reviews.list_reviews"), 400

        order_item_id = int(order_item_id_raw)
        item_row = OrderItemModel(self.db).find_by_id(order_item_id)
        if not item_row:
            abort(404)

        owned = OrderItemModel(self.db).find_owned_item(order_item_id, uid)
        if not owned:
            abort(403)
        if owned["order_status"] not in {"delivered", "confirmed", "ready", "dispatched"}:
            self.flash_error("Only confirmed or delivered purchases are eligible for a review.")
            return self.redirect_to("reviews.list_reviews"), 400

        model = ReviewModel(self.db)
        existing = model.find_by_user_order_item(uid, order_item_id)
        if existing:
            model.update(
                int(existing["id"]),
                {
                    "rating": rating,
                    "comment": comment,
                    "moderation_status": "pending",
                    "moderated_by": None,
                },
            )
            self.log_activity(
                action="REVIEW_UPDATED",
                details=f"Updated review for {owned['product_name']} ({rating}/5).",
                entity_type="review",
                entity_id=int(existing["id"]),
            )
            self.flash_success("Your review was updated and submitted for moderation.")
        else:
            rev_id = model.create(
                {
                    "user_id": uid,
                    "product_id": int(owned["product_id"]),
                    "order_item_id": order_item_id,
                    "rating": rating,
                    "comment": comment,
                    "moderation_status": "pending",
                }
            )
            self.log_activity(
                action="REVIEW_SUBMITTED",
                details=f"Submitted review for {owned['product_name']} ({rating}/5).",
                entity_type="review",
                entity_id=rev_id,
            )
            self.flash_success("Thank you! Your review has been submitted for moderation.")

        return self.redirect_to("reviews.list_reviews")

    def moderate_review(self, review_id: int):
        model = ReviewModel(self.db)
        review = model.find_by_id(review_id)
        if not review:
            abort(404)

        decision = (request.form.get("moderation_status") or "").strip().lower()
        if decision not in {"approved", "rejected"}:
            self.flash_error("Invalid moderation decision.")
            return self.redirect_to("reviews.staff_reviews"), 400

        model.update(
            review_id,
            {
                "moderation_status": decision,
                "moderated_by": int(self.current_user["id"]),
            },
        )
        self.notify_user(
            user_id=int(review["user_id"]),
            event_type="review_moderated",
            title="Review moderation update",
            message=f"Your product review has been {decision}.",
        )
        self.log_activity(
            action="REVIEW_MODERATED",
            details=f"Marked review #{review_id} as {decision}.",
            entity_type="review",
            entity_id=review_id,
        )
        self.flash_success(f"Review #{review_id} {decision}.")
        return self.redirect_to("reviews.staff_reviews")


_controller = ReviewController()


@reviews_bp.route("/reviews", methods=["GET"])
@login_required
def list_reviews():
    return _controller.list_reviews()


@reviews_bp.route("/reviews/submit", methods=["POST"])
@login_required
def submit_or_edit_review():
    return _controller.submit_or_edit_review()


@reviews_bp.route("/staff/reviews", methods=["GET"])
@login_required
@role_required("admin", "manager", "shop_staff")
def staff_reviews():
    return _controller.list_reviews()


@reviews_bp.route("/staff/reviews/<int:review_id>/moderate", methods=["POST"])
@login_required
@role_required("admin", "manager", "shop_staff")
def moderate_review(review_id: int):
    return _controller.moderate_review(review_id)
