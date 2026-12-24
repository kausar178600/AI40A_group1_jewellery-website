"""Shop staff product management blueprint and controller (Sprint 5)."""

from __future__ import annotations

from decimal import Decimal

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.catalogue_model import CategoryModel, CollectionModel, MetalPurityModel, MetalRateModel
from app.models.product_management_model import ProductManagementModel
from app.models.product_model import ProductImageModel
from app.services.security import login_required, role_required

staff_products_bp = Blueprint("staff_products", __name__)


class ProductManagementController(BaseController):
    """Shop staff CRUD and archival for jewellery products."""

    def list_products(self):
        model = ProductManagementModel(self.db)
        products = model.list_all_for_staff()
        categories = CategoryModel(self.db).list_active_with_counts()
        collections = CollectionModel(self.db).list_active_with_counts()
        purities = MetalPurityModel(self.db).list_all_ordered()
        return self.render(
            "staff_products.html",
            products=products,
            categories=categories,
            collections=collections,
            purities=purities,
            edit_product=None,
        )

    def _parse_and_validate_form(self, exclude_id: int | None = None) -> tuple[dict, list[int], list[str]]:
        sku = (request.form.get("sku") or "").strip().upper()
        name = (request.form.get("name") or "").strip()
        material = (request.form.get("material") or "").strip()
        metal_type = (request.form.get("metal_type") or "").strip()
        description = (request.form.get("description") or "").strip()
        primary_cat_raw = (request.form.get("primary_category_id") or "").strip()
        collection_raw = (request.form.get("collection_id") or "").strip()
        purity_raw = (request.form.get("purity_id") or "").strip()
        net_w_raw = (request.form.get("net_weight_grams") or "0").strip()
        making_type = (request.form.get("making_charge_type") or "percentage").strip()
        making_val_raw = (request.form.get("making_charge_value") or "12").strip()
        stone_raw = (request.form.get("stone_charge_npr") or "0").strip()
        hallmark_raw = (request.form.get("hallmark_fee_npr") or "350").strip()
        stock_raw = (request.form.get("stock_quantity") or "0").strip()
        sizes = (request.form.get("sizes_or_dimensions") or "").strip()
        gem_type = (request.form.get("gemstone_type") or "").strip() or None
        gem_details = (request.form.get("gemstone_details") or "").strip() or None

        errors: list[str] = []
        if not sku or len(sku) > 40:
            errors.append("SKU is required (max 40 characters).")
        if len(name) < 3 or len(name) > 160:
            errors.append("Product name must be 3 to 160 characters.")
        if not material:
            errors.append("Material is required.")
        if not metal_type:
            errors.append("Metal type is required.")
        if len(description) < 10:
            errors.append("Product description must be at least 10 characters.")
        if not primary_cat_raw.isdigit():
            errors.append("Select a primary category.")
        if making_type not in {"percentage", "flat"}:
            errors.append("Invalid making charge type.")

        try:
            net_weight = round(float(net_w_raw), 2)
            making_val = round(float(making_val_raw), 2)
            stone_charge = round(float(stone_raw), 2)
            hallmark_fee = round(float(hallmark_raw), 2)
            stock_qty = int(stock_raw)
            if net_weight <= 0 or making_val < 0 or stone_charge < 0 or hallmark_fee < 0 or stock_qty < 0:
                raise ValueError
        except ValueError:
            errors.append("Weights, charges, and stock must be valid non-negative numbers (weight > 0).")
            net_weight = making_val = stone_charge = hallmark_fee = 0.0
            stock_qty = 0

        existing_sku = ProductManagementModel(self.db).find_by_field("sku", sku)
        if existing_sku and (exclude_id is None or int(existing_sku["id"]) != exclude_id):
            errors.append(f"SKU '{sku}' already exists.")

        if errors:
            return {}, [], errors

        purity_id = int(purity_raw) if purity_raw.isdigit() else None
        purity_label = material
        rate_per_gram = Decimal("0.00")
        if purity_id:
            pur = MetalPurityModel(self.db).find_by_id(purity_id)
            if pur:
                purity_label = f"{pur['code'].replace('_', ' ')} ({int(pur['fineness_per_thousand'])})"
            rate_row = MetalRateModel(self.db).find_by_purity_id(purity_id)
            if rate_row:
                rate_per_gram = Decimal(str(rate_row["rate_per_gram_npr"]))

        model = ProductManagementModel(self.db)
        breakdown = model.compute_price_breakdown(
            {
                "net_weight_grams": net_weight,
                "rate_per_gram_npr": rate_per_gram,
                "making_charge_type": making_type,
                "making_charge_value": making_val,
                "stone_charge_npr": stone_charge,
                "hallmark_fee_npr": hallmark_fee,
                "tax_percent": Decimal("0.13"),
                "purity_label": purity_label,
            }
        )

        primary_cat_id = int(primary_cat_raw)
        cat_ids = [int(c) for c in request.form.getlist("category_ids") if c.isdigit()]
        if primary_cat_id not in cat_ids:
            cat_ids.append(primary_cat_id)

        payload = {
            "sku": sku,
            "slug": model.unique_slug(name, exclude_id=exclude_id),
            "name": name,
            "collection_id": int(collection_raw) if collection_raw.isdigit() else None,
            "primary_category_id": primary_cat_id,
            "material": material,
            "metal_type": metal_type,
            "purity_id": purity_id,
            "purity_label": purity_label,
            "net_weight_grams": net_weight,
            "gross_weight_grams": net_weight,
            "size_label": "Sizes / Dimensions",
            "sizes_or_dimensions": sizes,
            "gemstone_type": gem_type,
            "gemstone_details": gem_details,
            "making_charge_type": making_type,
            "making_charge_value": making_val,
            "making_charge_note": (
                f"{making_val:.0f}% of Base Metal Value" if making_type == "percentage" else "Flat Crafting Charge"
            ),
            "stone_charge_npr": stone_charge,
            "hallmark_fee_npr": hallmark_fee,
            "tax_percent": 0.13,
            "indicative_price_npr": breakdown["total_indicative"],
            "stock_quantity": stock_qty,
            "availability_status": "In Stock" if stock_qty > 0 else "Out of Stock",
            "description": description,
            "is_active": 1,
        }
        return payload, cat_ids, []

    def create_product(self):
        payload, cat_ids, errors = self._parse_and_validate_form()
        if errors:
            for err in errors:
                self.flash_error(err)
            return self.redirect_to("staff_products.list_products"), 400

        model = ProductManagementModel(self.db)
        pid = model.create(payload)
        model.sync_categories(pid, cat_ids)
        # Seed default gallery SVG so product card renders cleanly immediately
        ProductImageModel(self.db).create(
            {
                "product_id": pid,
                "image_url": "/static/images/products/ring_gold_front.svg",
                "caption": "Front View",
                "view_type": "gallery",
                "is_primary": 1,
                "sort_order": 1,
            }
        )
        self.log_activity(
            action="PRODUCT_CREATED",
            details=f"Created product {payload['sku']} ({payload['name']}).",
            entity_type="product",
            entity_id=pid,
        )
        self.flash_success(f"Product {payload['name']} ({payload['sku']}) published.")
        return self.redirect_to("staff_products.list_products")

    def edit_product(self, product_id: int):
        model = ProductManagementModel(self.db)
        existing = model.find_by_id(product_id)
        if not existing:
            abort(404)

        if request.method == "GET":
            return self.render(
                "staff_products.html",
                products=model.list_all_for_staff(),
                categories=CategoryModel(self.db).list_active_with_counts(),
                collections=CollectionModel(self.db).list_active_with_counts(),
                purities=MetalPurityModel(self.db).list_all_ordered(),
                edit_product=existing,
            )

        payload, cat_ids, errors = self._parse_and_validate_form(exclude_id=product_id)
        if errors:
            for err in errors:
                self.flash_error(err)
            return self.redirect_to("staff_products.edit_product", product_id=product_id), 400

        model.update(product_id, payload)
        model.sync_categories(product_id, cat_ids)
        self.log_activity(
            action="PRODUCT_UPDATED",
            details=f"Updated product {payload['sku']} ({payload['name']}).",
            entity_type="product",
            entity_id=product_id,
        )
        self.flash_success(f"Product {payload['name']} updated.")
        return self.redirect_to("staff_products.list_products")

    def toggle_archive(self, product_id: int):
        model = ProductManagementModel(self.db)
        existing = model.find_by_id(product_id)
        if not existing:
            abort(404)

        new_active = not bool(existing.get("is_active"))
        model.archive_or_restore(product_id, new_active)
        action_word = "restored" if new_active else "archived"
        self.log_activity(
            action="PRODUCT_ARCHIVED" if not new_active else "PRODUCT_RESTORED",
            details=f"{action_word.title()} product {existing['sku']}.",
            entity_type="product",
            entity_id=product_id,
        )
        self.flash_success(f"Product {existing['name']} {action_word}.")
        return self.redirect_to("staff_products.list_products")


_controller = ProductManagementController()


@staff_products_bp.route("/staff/products", methods=["GET"])
@login_required
@role_required("admin", "manager", "shop_staff")
def list_products():
    return _controller.list_products()


@staff_products_bp.route("/staff/products/create", methods=["POST"])
@login_required
@role_required("admin", "manager", "shop_staff")
def create_product():
    return _controller.create_product()


@staff_products_bp.route("/staff/products/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin", "manager", "shop_staff")
def edit_product(product_id: int):
    return _controller.edit_product(product_id)


@staff_products_bp.route("/staff/products/<int:product_id>/archive", methods=["POST"])
@login_required
@role_required("admin", "manager", "shop_staff")
def toggle_archive(product_id: int):
    return _controller.toggle_archive(product_id)
