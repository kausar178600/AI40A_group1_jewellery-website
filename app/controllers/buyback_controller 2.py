"""Gold & silver buyback policy and indicative valuation blueprint and controller (Sprint 4)."""

from __future__ import annotations

from flask import Blueprint, request

from app.controllers.base_controller import BaseController
from app.models.buyback_model import BuybackModel
from app.models.catalogue_model import MetalRateModel

buyback_bp = Blueprint("buyback", __name__)


class BuybackController(BaseController):
    """Presents JewelNest's buyback policy and an indicative/demonstrative buyback estimator."""

    def view_policy(self):
        model = BuybackModel(self.db)
        policy = model.get_published_policy()
        rates = MetalRateModel(self.db).list_all_with_purity()

        estimate = None
        selected_rate = (request.args.get("rate_code") or "").strip()
        weight_raw = (request.args.get("weight") or "").strip()
        if selected_rate and weight_raw:
            try:
                weight = float(weight_raw)
                if weight > 0:
                    estimate = model.estimate_indicative_buyback(selected_rate, weight)
            except ValueError:
                self.flash_error("Enter a valid positive weight in grams.")

        return self.render(
            "buyback.html",
            policy=policy,
            rates=rates,
            estimate=estimate,
            selected_rate=selected_rate,
            weight_raw=weight_raw,
        )


_controller = BuybackController()


@buyback_bp.route("/buyback", methods=["GET"])
def view_policy():
    return _controller.view_policy()
