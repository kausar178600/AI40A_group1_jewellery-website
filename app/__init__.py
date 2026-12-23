"""Flask application factory for JewelNest (Agile Sprints 1–5)."""

from __future__ import annotations

import logging
from pathlib import Path

from flask import Flask, g, render_template, request, session
from flask_wtf.csrf import CSRFError, CSRFProtect

from app.controllers.auth_controller import auth_bp
from app.controllers.booking_controller import booking_bp
from app.controllers.buyback_controller import buyback_bp
from app.controllers.cart_controller import cart_bp
from app.controllers.catalogue_controller import catalogue_bp
from app.controllers.cms_controller import cms_bp
from app.controllers.comparison_controller import comparison_bp
from app.controllers.custom_design_controller import custom_design_bp
from app.controllers.dashboard_controller import dashboard_bp
from app.controllers.delivery_controller import delivery_bp
from app.controllers.helpdesk_controller import helpdesk_bp
from app.controllers.inventory_controller import inventory_bp
from app.controllers.manufacturing_controller import manufacturing_bp
from app.controllers.negotiation_controller import negotiation_bp
from app.controllers.notifications_controller import notifications_bp
from app.controllers.order_controller import order_bp
from app.controllers.product_management_controller import staff_products_bp
from app.controllers.profile_controller import profile_bp
from app.controllers.reports_controller import reports_bp
from app.controllers.return_exchange_controller import returns_bp
from app.controllers.review_controller import reviews_bp
from app.controllers.staff_admin_controller import staff_admin_bp
from app.controllers.wishlist_controller import wishlist_bp
from app.models.cart_model import CartModel
from app.models.cms_model import CmsModel
from app.models.comparison_model import ComparisonModel
from app.models.notification_model import NotificationModel
from app.models.user_model import UserModel
from app.models.wishlist_model import WishlistModel
from app.services.database import Database
from config import get_config

csrf = CSRFProtect()


def _configure_logging(app: Flask) -> None:
    level = logging.DEBUG if app.config.get("DEBUG") else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def create_app(config_name: str | None = None, init_db: bool = True) -> Flask:
    """Create and configure the JewelNest Flask application."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    cfg_cls = get_config(config_name)
    app.config.from_object(cfg_cls)
    if cfg_cls.__name__ == "ProductionConfig" and not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY environment variable must be set in production.")

    _configure_logging(app)
    csrf.init_app(app)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db = Database(
        host=app.config["DB_HOST"],
        port=int(app.config["DB_PORT"]),
        user=app.config["DB_USER"],
        password=app.config["DB_PASSWORD"],
        database=app.config["DB_NAME"],
        charset=app.config["DB_CHARSET"],
    )
    app.extensions["db"] = db

    if init_db:
        db.ensure_schema()

    @app.before_request
    def load_logged_in_user() -> None:
        g.current_user = None
        user_id = session.get("user_id")
        if user_id:
            user = UserModel(db).find_with_role(int(user_id))
            if user and user.get("is_active"):
                g.current_user = user
            else:
                session.clear()

    @app.context_processor
    def inject_global_template_vars() -> dict:
        user = getattr(g, "current_user", None)
        uid = int(user["id"]) if user else None
        skey = session.get("visitor_key", "")
        unread_count = NotificationModel(db).count_unread(uid) if uid else 0
        wishlist_count = WishlistModel(db).count_for_user(uid) if uid else 0
        cart_count = CartModel(db).count_units(uid, skey) if (uid or skey) else 0
        compare_count = len(ComparisonModel(db).get_product_ids(uid, skey)) if (uid or skey) else 0
        active_banners = CmsModel(db).list_active_for_public("banner")
        active_notices = CmsModel(db).list_active_for_public("notice")
        return {
            "current_user": user,
            "unread_notification_count": unread_count,
            "wishlist_count": wishlist_count,
            "cart_count": cart_count,
            "compare_count": compare_count,
            "active_banners": active_banners,
            "active_notices": active_notices,
            "app_name": app.config.get("APP_NAME", "JewelNest"),
        }

    # Sprint 1 & 2 Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(catalogue_bp)

    # Sprint 3 Blueprints
    app.register_blueprint(wishlist_bp)
    app.register_blueprint(comparison_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(negotiation_bp)
    app.register_blueprint(custom_design_bp)

    # Sprint 4 Blueprints
    app.register_blueprint(booking_bp)
    app.register_blueprint(manufacturing_bp)
    app.register_blueprint(delivery_bp)
    app.register_blueprint(returns_bp)
    app.register_blueprint(buyback_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(helpdesk_bp)

    # Sprint 5 Blueprints
    app.register_blueprint(staff_products_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(staff_admin_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(cms_bp)

    # Custom error pages (no stack traces shown to users)
    @app.errorhandler(403)
    def handle_403(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def handle_404(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def handle_413(error):
        return render_template(
            "errors/403.html",
            error_title="File Too Large",
            error_message="The uploaded file exceeds the maximum allowed size limit.",
        ), 413

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        app.logger.warning("CSRF validation failed on %s: %s", request.path, error.description)
        return render_template(
            "errors/403.html",
            error_title="Security Verification Failed",
            error_message="Your form session expired or the CSRF token was invalid. Please refresh and try again.",
        ), 400

    @app.errorhandler(500)
    def handle_500(error):
        app.logger.exception("Unhandled server error on %s", request.path)
        return render_template("errors/500.html"), 500

    return app
