"""Catalogue, search/filter/sort, product detail, purity, pricing & image upload controller."""

from __future__ import annotations

import math
from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, request, url_for

from app.controllers.base_controller import BaseController
from app.models.catalogue_model import (
    CategoryModel,
    CollectionModel,
    MetalPurityModel,
    MetalRateModel,
)
from app.models.product_model import PriceComponentModel, ProductImageModel, ProductModel
from app.models.review_model import ReviewModel
from app.services.security import login_required, role_required
from app.services.upload_service import UploadService

catalogue_bp = Blueprint("catalogue", __name__)


def _parse_float(value: str | None) -> float | None:
    if value is None or not value.strip():
        return None
    try:
        num = float(value.strip())
        return num if num >= 0 else None
    except ValueError:
        return None


def _parse_int(value: str | None, default: int = 1) -> int:
    if value is None or not value.strip():
        return default
    try:
        parsed = int(value.strip())
        return parsed if parsed >= 1 else default
    except ValueError:
        return default


class CatalogueController(BaseController):
    """Handles Sprint 2 jewellery discovery, details, purity, pricing, and safe image uploads."""

    def browse(self, category_slug: str = "all"):
        cat_slug = (request.args.get("category") or category_slug or "all").strip().lower()
        collection_slug = (request.args.get("collection") or "all").strip().lower()
        material = (request.args.get("material") or "all").strip()
        availability = (request.args.get("availability") or "all").strip()
        max_price_raw = request.args.get("max_price") or ""
        max_price = _parse_float(max_price_raw)
        keyword = (request.args.get("q") or "").strip()
        page = _parse_int(request.args.get("page"), 1)
        per_page = int(current_app.config.get("PRODUCTS_PER_PAGE", 9))

        cat_model = CategoryModel(self.db)
        col_model = CollectionModel(self.db)
        prod_model = ProductModel(self.db)

        categories = cat_model.list_active_with_counts()
        collections = col_model.list_active_with_counts()
        filter_options = prod_model.list_filter_options()

        active_category = None
        if cat_slug != "all":
            active_category = cat_model.find_by_slug(cat_slug)
            if not active_category:
                abort(404)

        active_collection = None
        if collection_slug != "all":
            active_collection = col_model.find_by_slug(collection_slug)
            if not active_collection:
                abort(404)

        products, total = prod_model.search_and_filter(
            keyword=keyword,
            category_slugs=[cat_slug] if cat_slug != "all" else [],
            collection_slug=collection_slug,
            materials=[material] if material != "all" else [],
            max_price=max_price,
            availability=availability if availability != "all" else "",
            sort="default",
            page=page,
            per_page=per_page,
        )

        total_pages = max(1, math.ceil(total / per_page))
        heading = (
            active_category["name"]
            if active_category
            else (active_collection["name"] if active_collection else "All Jewellery")
        )

        return self.render(
            "browse.html",
            categories=categories,
            collections=collections,
            filter_options=filter_options,
            products=products,
            total_count=total,
            page=page,
            total_pages=total_pages,
            current_heading=heading,
            active_category_slug=cat_slug,
            active_collection_slug=collection_slug,
            selected_material=material,
            selected_availability=availability,
            max_price_raw=max_price_raw,
            search_query=keyword,
        )

    def search(self):
        keyword = (request.args.get("q") or "").strip()
        selected_materials = [m.strip() for m in request.args.getlist("material") if m.strip()]
        selected_categories = [c.strip().lower() for c in request.args.getlist("category") if c.strip()]
        selected_purities = [p.strip().upper() for p in request.args.getlist("purity") if p.strip()]
        min_price_raw = (request.args.get("min_price") or "").strip()
        max_price_raw = (request.args.get("max_price") or "").strip()
        min_price = _parse_float(min_price_raw)
        max_price = _parse_float(max_price_raw)
        available_only = request.args.get("available_only") in {"1", "true", "on", "yes"}
        sort = (request.args.get("sort") or "default").strip().lower()
        if sort not in {"default", "low", "high", "newest"}:
            sort = "default"
        page = _parse_int(request.args.get("page"), 1)
        per_page = int(current_app.config.get("PRODUCTS_PER_PAGE", 9))

        prod_model = ProductModel(self.db)
        categories = CategoryModel(self.db).list_active_with_counts()
        purities = MetalPurityModel(self.db).list_all_ordered()

        products, total = prod_model.search_and_filter(
            keyword=keyword,
            category_slugs=selected_categories,
            materials=selected_materials,
            purities=selected_purities,
            min_price=min_price,
            max_price=max_price,
            availability="In Stock" if available_only else "",
            sort=sort,
            page=page,
            per_page=per_page,
        )
        total_pages = max(1, math.ceil(total / per_page))

        # Build removable filter chips with clean query URLs
        active_chips = self._build_active_filter_chips(
            keyword=keyword,
            materials=selected_materials,
            categories=selected_categories,
            purities=selected_purities,
            min_price_raw=min_price_raw,
            max_price_raw=max_price_raw,
            available_only=available_only,
            sort=sort,
        )

        return self.render(
            "searchandfiltring.html",
            products=products,
            total_count=total,
            page=page,
            total_pages=total_pages,
            categories=categories,
            purities=purities,
            keyword=keyword,
            selected_materials=selected_materials,
            selected_categories=selected_categories,
            selected_purities=selected_purities,
            min_price_raw=min_price_raw,
            max_price_raw=max_price_raw,
            available_only=available_only,
            sort=sort,
            active_chips=active_chips,
        )

    def _build_active_filter_chips(
        self,
        keyword: str,
        materials: list[str],
        categories: list[str],
        purities: list[str],
        min_price_raw: str,
        max_price_raw: str,
        available_only: bool,
        sort: str,
    ) -> list[dict[str, str]]:
        def _url_without(remove_key: str, remove_val: str | None = None) -> str:
            pairs: list[tuple[str, str]] = []
            if keyword and remove_key != "q":
                pairs.append(("q", keyword))
            for m in materials:
                if not (remove_key == "material" and m == remove_val):
                    pairs.append(("material", m))
            for c in categories:
                if not (remove_key == "category" and c == remove_val):
                    pairs.append(("category", c))
            for p in purities:
                if not (remove_key == "purity" and p == remove_val):
                    pairs.append(("purity", p))
            if min_price_raw and remove_key != "min_price":
                pairs.append(("min_price", min_price_raw))
            if max_price_raw and remove_key != "max_price":
                pairs.append(("max_price", max_price_raw))
            if available_only and remove_key != "available_only":
                pairs.append(("available_only", "1"))
            if sort and sort != "default":
                pairs.append(("sort", sort))
            qs = urlencode(pairs)
            base = url_for("catalogue.search")
            return f"{base}?{qs}" if qs else base

        chips: list[dict[str, str]] = []
        if keyword:
            chips.append({"label": f"Search: {keyword}", "remove_url": _url_without("q")})
        for m in materials:
            chips.append({"label": f"Material: {m}", "remove_url": _url_without("material", m)})
        for c in categories:
            chips.append({"label": f"Category: {c.title()}", "remove_url": _url_without("category", c)})
        for p in purities:
            chips.append({"label": f"Purity: {p.replace('_', ' ')}", "remove_url": _url_without("purity", p)})
        if min_price_raw:
            chips.append({"label": f"Min: NPR {min_price_raw}", "remove_url": _url_without("min_price")})
        if max_price_raw:
            chips.append({"label": f"Max: NPR {max_price_raw}", "remove_url": _url_without("max_price")})
        if available_only:
            chips.append({"label": "In Stock Only", "remove_url": _url_without("available_only")})
        return chips

    def product_detail(self, identifier: str, status_code: int = 200):
        prod_model = ProductModel(self.db)
        product = prod_model.find_detail(identifier)
        if not product:
            abort(404)

        images = ProductImageModel(self.db).list_for_product(int(product["id"]))
        breakdown = prod_model.compute_price_breakdown(product)
        reviews = ReviewModel(self.db).list_approved_for_product(int(product["id"]))
        sizes_list = [
            s.strip() for s in (product.get("sizes_or_dimensions") or "").split(",") if s.strip()
        ]
        switcher_products = prod_model.list_featured(limit=6)

        return self.render(
            "productdetails.html",
            status_code=status_code,
            product=product,
            gallery_images=images["gallery"],
            frames_360=images["frames_360"],
            breakdown=breakdown,
            reviews=reviews,
            sizes_list=sizes_list,
            switcher_products=switcher_products,
        )

    def rates_and_pricing(self, product_id: int | None = None):
        prod_model = ProductModel(self.db)
        rate_model = MetalRateModel(self.db)

        rates = rate_model.list_all_with_purity()
        latest_updated = rate_model.latest_updated_timestamp()
        switcher_products = prod_model.list_featured(limit=8)

        selected_id = product_id or _parse_int(request.args.get("product_id"), 0)
        product = None
        if selected_id:
            product = prod_model.find_detail(selected_id)
            if not product:
                abort(404)
        elif switcher_products:
            product = prod_model.find_detail(int(switcher_products[0]["id"]))

        if not product:
            abort(404)

        breakdown = prod_model.compute_price_breakdown(product)
        stored_components = PriceComponentModel(self.db).list_for_product(int(product["id"]))

        return self.render(
            "weightandpricebreakdown.html",
            rates=rates,
            latest_updated=latest_updated,
            switcher_products=switcher_products,
            product=product,
            breakdown=breakdown,
            stored_components=stored_components,
        )

    def purity_guide(self):
        purities = MetalPurityModel(self.db).list_all_ordered()
        rates = MetalRateModel(self.db).list_all_with_purity()
        latest_updated = MetalRateModel(self.db).latest_updated_timestamp()
        return self.render(
            "purity_guide.html",
            purities=purities,
            rates=rates,
            latest_updated=latest_updated,
        )

    def upload_product_image(self, product_id: int):
        prod_model = ProductModel(self.db)
        product = prod_model.find_detail(product_id)
        if not product:
            abort(404)

        file_obj = request.files.get("image")
        caption = (request.form.get("caption") or "Product Photo").strip()[:120]
        view_type = (request.form.get("view_type") or "gallery").strip()
        if view_type not in {"gallery", "360_frame"}:
            view_type = "gallery"

        uploader = UploadService(
            upload_dir=current_app.config["UPLOAD_FOLDER"],
            allowed_extensions=current_app.config["ALLOWED_IMAGE_EXTENSIONS"],
            max_bytes=int(current_app.config["MAX_CONTENT_LENGTH"]),
        )
        try:
            image_url = uploader.save_product_image(file_obj, product_id)
        except ValueError as exc:
            self.flash_error(str(exc))
            return self.product_detail(product["slug"], status_code=400)

        img_model = ProductImageModel(self.db)
        existing = img_model.list_for_product(product_id)
        next_order = len(existing["gallery"] if view_type == "gallery" else existing["frames_360"]) + 1
        img_id = img_model.create(
            {
                "product_id": product_id,
                "image_url": image_url,
                "caption": caption,
                "view_type": view_type,
                "is_primary": 0,
                "sort_order": next_order,
            }
        )
        self.log_activity(
            action="PRODUCT_IMAGE_UPLOADED",
            details=f"Uploaded {view_type} image for product {product['sku']}.",
            entity_type="product_image",
            entity_id=img_id,
        )
        self.flash_success("Product image uploaded safely.")
        return self.redirect_to("catalogue.product_detail", identifier=product["slug"])


_controller = CatalogueController()


@catalogue_bp.route("/", methods=["GET"])
@catalogue_bp.route("/browse", methods=["GET"])
def browse():
    return _controller.browse()


@catalogue_bp.route("/category/<slug>", methods=["GET"])
def browse_category(slug: str):
    return _controller.browse(category_slug=slug)


@catalogue_bp.route("/search", methods=["GET"])
def search():
    return _controller.search()


@catalogue_bp.route("/product/<identifier>", methods=["GET"])
def product_detail(identifier: str):
    return _controller.product_detail(identifier)


@catalogue_bp.route("/rates-and-pricing", methods=["GET"])
def rates_and_pricing():
    return _controller.rates_and_pricing()


@catalogue_bp.route("/product/<int:product_id>/price-breakdown", methods=["GET"])
def product_price_breakdown(product_id: int):
    return _controller.rates_and_pricing(product_id=product_id)


@catalogue_bp.route("/purity-guide", methods=["GET"])
def purity_guide():
    return _controller.purity_guide()


@catalogue_bp.route("/products/<int:product_id>/images/upload", methods=["POST"])
@login_required
@role_required("admin", "shop_staff", "inventory_staff")
def upload_product_image(product_id: int):
    return _controller.upload_product_image(product_id)
