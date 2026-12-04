import logging
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from backend.app.models.models import NearbyService

logger = logging.getLogger("krishi_mitra.nearby")

class NearbyAgriculturalServices:
    """
    Verified Agricultural Directory for KVKs, Soil Testing Labs,
    Raitha Samparka Kendras, and APMC Mandis across Karnataka.
    """

    def search_services(
        self,
        db: Session,
        district: Optional[str] = None,
        service_type: Optional[str] = None
    ) -> List[dict]:
        query = db.query(NearbyService)

        if district and district.strip() and district.lower() != "all":
            query = query.filter(NearbyService.district.ilike(f"%{district.strip()}%"))

        if service_type and service_type.strip() and service_type.lower() != "all":
            query = query.filter(NearbyService.service_type.ilike(f"%{service_type.strip()}%"))

        results = query.all()
        return [
            {
                "id": r.id,
                "name": r.name,
                "service_type": r.service_type,
                "district": r.district,
                "state": r.state,
                "address": r.address,
                "pin_code": r.pin_code,
                "phone": r.phone,
                "verified": r.verified,
                "latitude": r.latitude,
                "longitude": r.longitude
            }
            for r in results
        ]

nearby_service = NearbyAgriculturalServices()
