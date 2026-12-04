import logging
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from backend.app.models.models import MarketObservation
from backend.app.schemas.schemas import MarketObservationItem

logger = logging.getLogger("krishi_mitra.market")

class MarketDataService:
    """
    Agricultural Market Price Integration Service.
    Retrieves and queries real mandi observations (AGMARKNET & Karnataka APMC).
    """

    def query_prices(
        self,
        db: Session,
        commodity: Optional[str] = None,
        district: Optional[str] = None,
        state: Optional[str] = "Karnataka",
        limit: int = 50
    ) -> List[MarketObservationItem]:
        query = db.query(MarketObservation)

        if commodity and commodity.strip():
            c_term = f"%{commodity.strip()}%"
            query = query.filter(
                or_(
                    MarketObservation.commodity_name.ilike(c_term),
                    MarketObservation.commodity_name_kn.ilike(c_term)
                )
            )

        if district and district.strip() and district.lower() != "all":
            query = query.filter(MarketObservation.district.ilike(f"%{district.strip()}%"))

        if state and state.strip() and state.lower() != "all":
            query = query.filter(MarketObservation.state.ilike(f"%{state.strip()}%"))

        records = query.order_by(MarketObservation.observation_date.desc()).limit(limit).all()
        return [MarketObservationItem.from_orm(r) for r in records]

    def get_commodity_summary(
        self,
        db: Session,
        commodity: str
    ) -> dict:
        records = (
            db.query(MarketObservation)
            .filter(MarketObservation.commodity_name.ilike(f"%{commodity}%"))
            .all()
        )
        if not records:
            return {
                "commodity": commodity,
                "found": False,
                "message": f"No active market observations found for '{commodity}'. Prices are never fabricated."
            }

        prices = [r.modal_price for r in records]
        min_p = min(prices)
        max_p = max(prices)
        avg_modal = sum(prices) / len(prices)

        return {
            "commodity": commodity,
            "found": True,
            "markets_reporting": len(records),
            "min_modal_price": min_p,
            "max_modal_price": max_p,
            "average_modal_price": round(avg_modal, 2),
            "unit": records[0].price_unit,
            "latest_date": max(r.observation_date for r in records),
            "source": records[0].source
        }

market_service = MarketDataService()
