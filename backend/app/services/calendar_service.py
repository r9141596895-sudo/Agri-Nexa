import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.models import Crop, CropPlan, CropTask
from backend.app.schemas.schemas import CropPlanCreate, CropPlanResponse

logger = logging.getLogger("krishi_mitra.calendar")

class CalendarService:
    """
    Crop Calendar and Task Scheduling Service.
    Generates agronomic milestones and timely reminders based on planting date and crop duration.
    """

    def create_crop_plan(
        self,
        db: Session,
        user_id: int,
        data: CropPlanCreate
    ) -> CropPlan:
        crop = db.query(Crop).filter(Crop.id == data.crop_id).first()
        crop_name = crop.name_en if crop else "Selected Crop"

        plan = CropPlan(
            user_id=user_id,
            crop_id=data.crop_id,
            crop_name=crop_name,
            planting_date=data.planting_date,
            total_area=data.total_area,
            area_unit=data.area_unit,
            status="ACTIVE",
            notes=data.notes
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)

        # Generate structured agronomic calendar tasks based on planting date
        plant_dt = data.planting_date
        tasks_data = [
            {
                "offset_days": -10,
                "title_en": "Soil Testing & Land Preparation",
                "title_kn": "ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮತ್ತು ಭೂಮಿ ಸಿದ್ಧತೆ",
                "desc": "Deep plowing, FYM (Farm Yard Manure) incorporation, and soil testing.",
                "priority": "HIGH",
                "rationale": "Improves soil aeration and water retention."
            },
            {
                "offset_days": 0,
                "title_en": "Seed Treatment & Sowing",
                "title_kn": "ಬೀಜೋಪಚಾರ ಮತ್ತು ಬಿತ್ತನೆ",
                "desc": "Treat seeds with Trichoderma / Rhizobium bio-fungicide and sow at recommended spacing.",
                "priority": "HIGH",
                "rationale": "Prevents seed-borne damping off and enhances root nodulation."
            },
            {
                "offset_days": 15,
                "title_en": "First Weeding & Thinning",
                "title_kn": "ಮೊದಲ ಕಳೆ ಕೀಳುವುದು ಮತ್ತು ತೆಳುಗೊಳಿಸುವಿಕೆ",
                "desc": "Manual weeding or hoeing between rows to reduce weed-crop competition.",
                "priority": "MEDIUM",
                "rationale": "Critical early crop growth stage."
            },
            {
                "offset_days": 30,
                "title_en": "Basal / Top Dressing of Fertilizer",
                "title_kn": "ಮೇಲುಗೊಬ್ಬರ ಕೊಡುವುದು",
                "desc": "Apply prescribed Nitrogen / Urea top dressing followed by light irrigation.",
                "priority": "HIGH",
                "rationale": "Supports vegetative expansion and shoot development."
            },
            {
                "offset_days": 50,
                "title_en": "Pest & Disease Scouting",
                "title_kn": "ಕೀಟ ಮತ್ತು ರೋಗ ಬಾಧೆ ಪರಿಶೀಲನೆ",
                "desc": "Inspect leaf undersides and stems for early signs of leaf miners, borers, or blast.",
                "priority": "MEDIUM",
                "rationale": "Early detection allows eco-friendly IPM intervention."
            },
            {
                "offset_days": 80,
                "title_en": "Pre-Harvest Inspection & Moisture Check",
                "title_kn": "ಕೊಯ್ಲಿಗೆ ಮುನ್ನ ತೇವಾಂಶ ಪರಿಶೀಲನೆ",
                "desc": "Monitor grain maturity and stop irrigation 10 days before harvest.",
                "priority": "HIGH",
                "rationale": "Ensures uniform ripening and prevents fungal mold."
            },
            {
                "offset_days": 95,
                "title_en": "Harvesting & Safe Sun-Drying",
                "title_kn": "ಬೆಳೆ ಕೊಯ್ಲು ಮತ್ತು ಬಿಸಿಲಿನಲ್ಲಿ ಒಣಗಿಸುವಿಕೆ",
                "desc": "Harvest during dry weather, thresh, and dry grain to safe moisture level (<12%).",
                "priority": "HIGH",
                "rationale": "Prevents post-harvest storage losses."
            }
        ]

        for t in tasks_data:
            due = plant_dt + timedelta(days=t["offset_days"])
            task = CropTask(
                crop_plan_id=plan.id,
                task_title_en=t["title_en"],
                task_title_kn=t["title_kn"],
                task_description=t["desc"],
                due_date=due,
                priority=t["priority"],
                status="PENDING",
                rationale=t["rationale"]
            )
            db.add(task)

        db.commit()
        db.refresh(plan)
        return plan

    def update_task_status(
        self,
        db: Session,
        task_id: int,
        status: str,
        user_id: Optional[int] = None,
    ) -> Optional[CropTask]:
        query = db.query(CropTask).join(CropPlan).filter(CropTask.id == task_id)
        if user_id is not None:
            query = query.filter(CropPlan.user_id == user_id)
        task = query.first()
        if not task:
            return None
        task.status = status
        if status == "COMPLETED":
            task.completed_at = datetime.now(timezone.utc)
        else:
            task.completed_at = None
        db.commit()
        db.refresh(task)
        return task

    def delete_crop_plan(
        self,
        db: Session,
        plan_id: int,
        user_id: int,
    ) -> bool:
        plan = (
            db.query(CropPlan)
            .filter(CropPlan.id == plan_id, CropPlan.user_id == user_id)
            .first()
        )
        if not plan:
            return False
        db.delete(plan)
        db.commit()
        return True

calendar_service = CalendarService()
