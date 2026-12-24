"""Website content, banner, notice, and policy management blueprint and controller (Sprint 5)."""

from __future__ import annotations

from datetime import datetime

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.cms_model import CmsModel
from app.services.security import login_required, role_required

cms_bp = Blueprint("cms", __name__)

ALLOWED_TYPES = {"banner", "notice", "policy"}
ALLOWED_STATUSES = {"draft", "published", "archived"}


class CmsController(BaseController):
    """Administrator CRUD and publication control for banners, notices, and policies."""

    def manage_content(self):
        contents = CmsModel(self.db).list_all_for_admin()
        return self.render("cms.html", contents=contents)

    def save_content(self):
        content_id_raw = (request.form.get("content_id") or "").strip()
        content_type = (request.form.get("content_type") or "").strip().lower()
        title = (request.form.get("title") or "").strip()
        body = (request.form.get("body") or "").strip()
        promo_link = (request.form.get("promo_link") or "").strip()[:255] or None
        image_url = (request.form.get("image_url") or "").strip()[:500] or None
        status = (request.form.get("status") or "draft").strip().lower()
        start_raw = (request.form.get("start_date") or "").strip() or None
        end_raw = (request.form.get("end_date") or "").strip() or None
        effective_raw = (request.form.get("effective_date") or "").strip() or None

        if content_type not in ALLOWED_TYPES or status not in ALLOWED_STATUSES:
            self.flash_error("Invalid content type or publication status.")
            return self.redirect_to("cms.manage_content"), 400
        if len(title) < 3 or len(title) > 180 or len(body) < 5:
            self.flash_error("Title (3-180 chars) and body content are required.")
            return self.redirect_to("cms.manage_content"), 400

        for d_val in (start_raw, end_raw, effective_raw):
            if d_val:
                try:
                    datetime.strptime(d_val, "%Y-%m-%d")
                except ValueError:
                    self.flash_error("Dates must use YYYY-MM-DD format.")
                    return self.redirect_to("cms.manage_content"), 400

        model = CmsModel(self.db)
        uid = int(self.current_user["id"])

        if content_id_raw and content_id_raw.isdigit():
            cid = int(content_id_raw)
            existing = model.find_by_id(cid)
            if not existing:
                abort(404)
            model.update(
                cid,
                {
                    "content_type": content_type,
                    "title": title,
                    "body": body,
                    "image_url": image_url,
                    "promo_link": promo_link,
                    "status": status,
                    "start_date": start_raw,
                    "end_date": end_raw,
                    "effective_date": effective_raw,
                    "updated_by": uid,
                },
            )
            self.log_activity(
                action="CMS_CONTENT_UPDATED",
                details=f"Updated {content_type} '{title}' (status={status}).",
                entity_type="website_content",
                entity_id=cid,
            )
            self.flash_success(f"Updated '{title}'.")
        else:
            slug = model.unique_slug(title)
            cid = model.create(
                {
                    "slug": slug,
                    "content_type": content_type,
                    "title": title,
                    "body": body,
                    "image_url": image_url,
                    "promo_link": promo_link,
                    "status": status,
                    "start_date": start_raw,
                    "end_date": end_raw,
                    "effective_date": effective_raw,
                    "updated_by": uid,
                }
            )
            self.log_activity(
                action="CMS_CONTENT_CREATED",
                details=f"Created {content_type} '{title}' (status={status}).",
                entity_type="website_content",
                entity_id=cid,
            )
            self.flash_success(f"Created '{title}'.")

        return self.redirect_to("cms.manage_content")

    def set_status(self, content_id: int):
        model = CmsModel(self.db)
        existing = model.find_by_id(content_id)
        if not existing:
            abort(404)

        status = (request.form.get("status") or "").strip().lower()
        if status not in ALLOWED_STATUSES:
            self.flash_error("Invalid status.")
            return self.redirect_to("cms.manage_content"), 400

        model.update(content_id, {"status": status, "updated_by": int(self.current_user["id"])})
        self.log_activity(
            action="CMS_STATUS_CHANGED",
            details=f"Changed '{existing['title']}' status to {status}.",
            entity_type="website_content",
            entity_id=content_id,
        )
        self.flash_success(f"'{existing['title']}' marked {status}.")
        return self.redirect_to("cms.manage_content")


_controller = CmsController()


@cms_bp.route("/admin/content", methods=["GET"])
@login_required
@role_required("admin")
def manage_content():
    return _controller.manage_content()


@cms_bp.route("/admin/content/save", methods=["POST"])
@login_required
@role_required("admin")
def save_content():
    return _controller.save_content()


@cms_bp.route("/admin/content/<int:content_id>/status", methods=["POST"])
@login_required
@role_required("admin")
def set_status(content_id: int):
    return _controller.set_status(content_id)
