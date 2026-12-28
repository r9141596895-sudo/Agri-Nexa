import logging
from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy.orm import Session
from sqlalchemy import or_
from backend.app.core.config import settings
from backend.app.models.models import MarketObservation
from backend.app.schemas.schemas import MarketObservationItem

logger = logging.getLogger("krishi_mitra.market")

DATA_GOV_AGMARKNET_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"


class MarketDataService:
    """
    Agricultural Market Price Integration Service.
    Queries persisted Neon/SQL market observations and supports optional live
    refresh from the official data.gov.in AGMARKNET API when MARKET_DATA_API_KEY is configured.
    """

    def sync_live_agmarknet(
        self,
        db: Session,
        state: str = "Karnataka",
        commodity: Optional[str] = None,
        limit: int = 25,
    ) -> Dict[str, Any]:
        api_key = (settings.MARKET_DATA_API_KEY or "").strip()
        if not api_key:
            return {
                "refreshed": False,
                "live_api_configured": False,
                "inserted_or_updated": 0,
                "message": "MARKET_DATA_API_KEY is not configured. Serving persisted AGMARKNET database records without fabricating prices.",
            }

        params: Dict[str, Any] = {
            "api-key": api_key,
            "format": "json",
            "limit": min(max(limit, 1), 100),
            "filters[state]": state,
        }
        if commodity and commodity.strip():
            params["filters[commodity]"] = commodity.strip()

        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.get(DATA_GOV_AGMARKNET_URL, params=params)
                resp.raise_for_status()
                payload = resp.json()
        except Exception as exc:
            logger.warning("AGMARKNET live API sync failed: %s", exc)
            return {
                "refreshed": False,
                "live_api_configured": True,
                "inserted_or_updated": 0,
                "message": f"AGMARKNET live fetch failed ({exc}). Serving last persisted database records.",
            }

        records = payload.get("records") or []
        saved = 0
        for rec in records:
            c_name = str(rec.get("commodity") or "").strip()
            market_center = str(rec.get("market") or "").strip()
            district = str(rec.get("district") or "").strip()
            obs_date = str(rec.get("arrival_date") or "").strip()
            try:
                min_p = float(rec.get("min_price"))
                max_p = float(rec.get("max_price"))
                modal_p = float(rec.get("modal_price"))
            except (TypeError, ValueError):
                continue
            if not (c_name and market_center and district and obs_date):
                continue

            existing = (
                db.query(MarketObservation)
                .filter(
                    MarketObservation.commodity_name == c_name,
                    MarketObservation.market_center == market_center,
                    MarketObservation.observation_date == obs_date,
                )
                .first()
            )
            if existing:
                existing.min_price = min_p
                existing.max_price = max_p
                existing.modal_price = modal_p
                existing.variety = str(rec.get("variety") or existing.variety or "Common")
                existing.source = "AGMARKNET Live API (data.gov.in)"
            else:
                db.add(
                    MarketObservation(
                        commodity_name=c_name,
                        commodity_name_kn=c_name,
                        variety=str(rec.get("variety") or "Common"),
                        market_center=market_center,
                        district=district,
                        state=str(rec.get("state") or state),
                        min_price=min_p,
                        max_price=max_p,
                        modal_price=modal_p,
                        price_unit="Rs/Quintal",
                        observation_date=obs_date,
                        source="AGMARKNET Live API (data.gov.in)",
                    )
                )
            saved += 1

        db.commit()
        return {
            "refreshed": True,
            "live_api_configured": True,
            "inserted_or_updated": saved,
            "message": f"Synchronized {saved} AGMARKNET records into database.",
        }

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
