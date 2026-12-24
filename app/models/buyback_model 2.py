"""Gold & silver buyback policy and indicative valuation model (Sprint 4)."""

from __future__ import annotations

from typing import Any

from app.models.catalogue_model import MetalRateModel
from app.services.database import Database


class BuybackModel:
    """Retrieves active buyback policy and calculates demonstrative buyback estimates."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def get_published_policy(self) -> dict[str, Any] | None:
        sql = (
            "SELECT * FROM website_contents "
            "WHERE slug = 'buyback-policy' AND status = 'published' LIMIT 1"
        )
        return self.db.query_one(sql)

    def estimate_indicative_buyback(
        self, rate_code: str, net_weight_grams: float, deduction_percent: float = 2.0
    ) -> dict[str, Any] | None:
        rates = MetalRateModel(self.db).list_all_with_purity()
        rate = next((r for r in rates if r["rate_code"] == rate_code), None)
        if not rate or net_weight_grams <= 0:
            return None
        rate_per_gram = float(rate["rate_per_gram_npr"])
        gross_value = round(net_weight_grams * rate_per_gram, 2)
        deduction_amt = round(gross_value * (deduction_percent / 100.0), 2)
        estimated_payout = round(gross_value - deduction_amt, 2)
        return {
            "rate_label": rate["label"],
            "rate_per_gram": rate_per_gram,
            "net_weight_grams": net_weight_grams,
            "gross_value_npr": gross_value,
            "deduction_percent": deduction_percent,
            "deduction_npr": deduction_amt,
            "estimated_payout_npr": estimated_payout,
            "last_updated_at": rate["last_updated_at"],
        }
