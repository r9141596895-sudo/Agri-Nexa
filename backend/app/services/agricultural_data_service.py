import os
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc

from backend.app.models.models import (
    DistrictCropStatistic,
    CropVarietyInfo,
    DistrictSoilProfile,
    DistrictBoundaryMapping,
    DatasetImportMeta,
)

logger = logging.getLogger("krishi_mitra.agricultural_data")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")

class AgriculturalDataService:
    """
    Authoritative ingestion and retrieval engine for:
    1. District-wise crop APY statistics (area, production, yield) from DES, UPAg, ICRISAT, data.gov.in.
    2. Crop varieties and cultivars from ICAR institutes (IIHR, IIRR, IIMR, IIPR, IIOR), SAUs, and PPVFRA.
    3. District soil profiles from ICAR-NBSS&LUP BHOOMI Geoportal and Soil Health Card Portal.
    4. Administrative boundary mappings, aliases, and historical bifurcations.
    """

    def sync_open_datasets(self, db: Session) -> Dict[str, Any]:
        """
        Idempotent database seeder: scans structured data files and inserts/updates records.
        Preserves existing data and logs audit metadata into DatasetImportMeta.
        """
        results = {
            "crop_stats_imported": 0,
            "crop_varieties_imported": 0,
            "soil_profiles_imported": 0,
            "boundary_mappings_imported": 0,
            "datasets_meta": []
        }

        # 1. Sync District Crop Statistics
        crop_stats_path = os.path.join(DATA_DIR, "crop_stats", "district_crop_production_statistics.json")
        if os.path.exists(crop_stats_path):
            with open(crop_stats_path, "r", encoding="utf-8") as f:
                stats_list = json.load(f)

            existing_stats = set(
                db.query(
                    DistrictCropStatistic.state,
                    DistrictCropStatistic.district,
                    DistrictCropStatistic.crop_name,
                    DistrictCropStatistic.season,
                    DistrictCropStatistic.reporting_year,
                ).all()
            )
            count = 0
            for item in stats_list:
                key = (
                    item["state"],
                    item["district"],
                    item["crop_name"],
                    item.get("season", "Kharif"),
                    item["reporting_year"],
                )
                if key not in existing_stats:
                    existing_stats.add(key)
                    record = DistrictCropStatistic(
                        state=item["state"],
                        district=item["district"],
                        crop_name=item["crop_name"],
                        crop_name_kn=item.get("crop_name_kn"),
                        crop_name_hi=item.get("crop_name_hi"),
                        crop_category=item.get("crop_category", "Field Crop"),
                        season=item.get("season", "Kharif"),
                        reporting_year=item["reporting_year"],
                        cultivated_area_ha=item.get("cultivated_area_ha"),
                        production_tonnes=item.get("production_tonnes"),
                        yield_kg_per_ha=item.get("yield_kg_per_ha"),
                        rank_in_district=item.get("rank_in_district", 0),
                        is_major_crop=item.get("is_major_crop", False),
                        data_type=item.get("data_type", "APY_STATISTIC"),
                        source_title=item.get("source_title", "Directorate of Economics & Statistics (DES) / UPAg"),
                        source_url=item.get("source_url", "https://data.desagri.gov.in/website/crops-apy-report-web")
                    )
                    db.add(record)
                    count += 1
            db.commit()
            results["crop_stats_imported"] = count

            # Audit record for APY
            self._record_import_meta(
                db,
                identifier="GOI-DES-UPAG-APY-2022-23",
                title="District-wise Season-wise Crop Production Statistics (APY) & SDDS",
                publishing_org="Directorate of Economics & Statistics, Ministry of Agriculture & Farmers Welfare, GoI / UPAg",
                source_url="https://data.desagri.gov.in/website/crops-apy-report-web",
                category="Crop Statistics",
                total_records=len(stats_list),
                coverage_summary="All 31 districts of Karnataka + Key agricultural districts in Maharashtra, Punjab, Tamil Nadu, Rajasthan",
                reporting_period="2020-21 to 2022-23",
                license_info="Government Open Data License - India (GODL)"
            )

        # 2. Sync Crop Varieties & Cultivars
        varieties_path = os.path.join(DATA_DIR, "crop_varieties", "icar_sau_crop_varieties.json")
        if os.path.exists(varieties_path):
            with open(varieties_path, "r", encoding="utf-8") as f:
                var_list = json.load(f)

            existing_varieties = set(
                db.query(CropVarietyInfo.crop_name, CropVarietyInfo.variety_name).all()
            )
            count = 0
            for item in var_list:
                v_key = (item["crop_name"], item["variety_name"])
                if v_key not in existing_varieties:
                    existing_varieties.add(v_key)
                    record = CropVarietyInfo(
                        crop_name=item["crop_name"],
                        crop_name_kn=item.get("crop_name_kn"),
                        variety_name=item["variety_name"],
                        state=item.get("state"),
                        district=item.get("district"),
                        agroclimatic_zone=item.get("agroclimatic_zone"),
                        season=item.get("season"),
                        irrigation_type=item.get("irrigation_type", "Irrigated / Rainfed"),
                        duration_days_min=item.get("duration_days_min"),
                        duration_days_max=item.get("duration_days_max"),
                        duration_text=item.get("duration_text"),
                        yield_potential_quintal_acre=item.get("yield_potential_quintal_acre"),
                        yield_potential_text=item.get("yield_potential_text"),
                        soil_climate_requirements=item.get("soil_climate_requirements"),
                        resistance_tolerance=item.get("resistance_tolerance"),
                        release_year=item.get("release_year"),
                        notification_year=item.get("notification_year"),
                        recommended_region=item.get("recommended_region"),
                        publishing_org=item.get("publishing_org", "ICAR / State Agricultural Universities"),
                        official_source_title=item.get("official_source_title", "ICAR & SAU Official Package of Practices"),
                        official_source_url=item.get("official_source_url", "https://icar.gov.in/"),
                        publication_year=item.get("publication_year"),
                        page_or_bulletin=item.get("page_or_bulletin"),
                        evidence_category=item.get("evidence_category", "OFFICIAL_RECOMMENDATION"),
                        notes=item.get("notes")
                    )
                    db.add(record)
                    count += 1
            db.commit()
            results["crop_varieties_imported"] = count

            self._record_import_meta(
                db,
                identifier="ICAR-SAU-PPVFRA-CULTIVARS-2023",
                title="Authoritative Crop Varieties & Cultivars Compendium",
                publishing_org="ICAR Institutes (IIHR, IIRR, IIMR, IIPR, IIOR), State Agricultural Universities (UASB, UASD, TNAU, PAU), and PPVFRA",
                source_url="https://icar.gov.in/ & https://plantauthority.gov.in/",
                category="Crop Varieties",
                total_records=len(var_list),
                coverage_summary="50+ officially released cultivars classified with 5 evidence categories",
                reporting_period="1985 to 2023",
                license_info="Public Domain / ICAR Extension Publications"
            )

        # 3. Sync District Soil Profiles
        soil_path = os.path.join(DATA_DIR, "soil_profiles", "icar_nbsslup_soil_health_profiles.json")
        if os.path.exists(soil_path):
            with open(soil_path, "r", encoding="utf-8") as f:
                soil_list = json.load(f)

            existing_soils = set(
                db.query(DistrictSoilProfile.state, DistrictSoilProfile.district).all()
            )
            count = 0
            for item in soil_list:
                s_key = (item["state"], item["district"])
                if s_key not in existing_soils:
                    existing_soils.add(s_key)
                    record = DistrictSoilProfile(
                        state=item["state"],
                        district=item["district"],
                        taluk_block=item.get("taluk_block"),
                        village=item.get("village"),
                        soil_classification=item.get("soil_classification"),
                        major_soil_group=item.get("major_soil_group"),
                        soil_texture=item.get("soil_texture"),
                        soil_depth=item.get("soil_depth"),
                        soil_ph_min=item.get("soil_ph_min"),
                        soil_ph_max=item.get("soil_ph_max"),
                        soil_ph_category=item.get("soil_ph_category"),
                        organic_carbon_pct=item.get("organic_carbon_pct"),
                        organic_carbon_category=item.get("organic_carbon_category"),
                        electrical_conductivity_ds_m=item.get("electrical_conductivity_ds_m"),
                        salinity_category=item.get("salinity_category", "Non-saline (<1.0 dS/m)"),
                        available_nitrogen_kg_ha=item.get("available_nitrogen_kg_ha"),
                        nitrogen_status=item.get("nitrogen_status"),
                        available_phosphorus_kg_ha=item.get("available_phosphorus_kg_ha"),
                        phosphorus_status=item.get("phosphorus_status"),
                        available_potassium_kg_ha=item.get("available_potassium_kg_ha"),
                        potassium_status=item.get("potassium_status"),
                        secondary_micronutrients=item.get("secondary_micronutrients", {}),
                        drainage_class=item.get("drainage_class", "Well Drained"),
                        water_holding_capacity=item.get("water_holding_capacity"),
                        erosion_status=item.get("erosion_status"),
                        land_capability_class=item.get("land_capability_class", "Class II"),
                        land_suitability=item.get("land_suitability"),
                        scale_or_resolution=item.get("scale_or_resolution"),
                        observation_period=item.get("observation_period"),
                        measurement_type=item.get("measurement_type", "SOIL_HEALTH_CARD_AGGREGATE"),
                        source_title=item.get("source_title", "ICAR-NBSS&LUP & Soil Health Card Portal"),
                        source_url=item.get("source_url", "https://soilhealth.dac.gov.in/")
                    )
                    db.add(record)
                    count += 1
            db.commit()
            results["soil_profiles_imported"] = count

            self._record_import_meta(
                db,
                identifier="ICAR-NBSSLUP-SHC-SOIL-2024",
                title="District-wise Soil Resource Database and Soil Health Card Nutrient Profiles",
                publishing_org="ICAR-National Bureau of Soil Survey & Land Use Planning (NBSS&LUP) & Soil Health Card Portal (DAC&FW)",
                source_url="https://www.bhoomigeoportal-nbsslup.in/ & https://soilhealth.dac.gov.in/",
                category="Soil Resource Database",
                total_records=len(soil_list),
                coverage_summary="Comprehensive macro/micro nutrient benchmarks, pH ranges, OC, and soil classification",
                reporting_period="2020 to 2024 (SHC Cycle II & III)",
                license_info="Open Government Data (OGDL)"
            )

        # 4. Sync District Boundaries & Bifurcation Mappings
        boundary_path = os.path.join(DATA_DIR, "boundary_mappings", "district_boundaries.json")
        if os.path.exists(boundary_path):
            with open(boundary_path, "r", encoding="utf-8") as f:
                b_list = json.load(f)

            existing_bounds = {
                r[0] for r in db.query(DistrictBoundaryMapping.canonical_district_name).all()
            }
            count = 0
            for item in b_list:
                if item["canonical_district_name"] not in existing_bounds:
                    existing_bounds.add(item["canonical_district_name"])
                    record = DistrictBoundaryMapping(
                        state_name=item["state_name"],
                        canonical_district_name=item["canonical_district_name"],
                        aliases=item.get("aliases", []),
                        historical_bifurcations=item.get("historical_bifurcations"),
                        agroclimatic_zone=item.get("agroclimatic_zone")
                    )
                    db.add(record)
                    count += 1
            db.commit()
            results["boundary_mappings_imported"] = count

        return results

    def _record_import_meta(
        self,
        db: Session,
        identifier: str,
        title: str,
        publishing_org: str,
        source_url: str,
        category: str,
        total_records: int,
        coverage_summary: str,
        reporting_period: str,
        license_info: str
    ):
        meta = db.query(DatasetImportMeta).filter(DatasetImportMeta.dataset_identifier == identifier).first()
        if not meta:
            meta = DatasetImportMeta(
                dataset_identifier=identifier,
                title=title,
                publishing_org=publishing_org,
                source_url=source_url,
                category=category,
                total_records=total_records,
                coverage_summary=coverage_summary,
                reporting_period=reporting_period,
                license_info=license_info,
                import_status="SUCCESS"
            )
            db.add(meta)
            db.commit()
        else:
            meta.total_records = total_records
            meta.imported_at = datetime.now(timezone.utc)
            db.commit()

    # -------------------------------------------------------------------------
    # QUERY METHODS
    # -------------------------------------------------------------------------

    def get_district_crop_statistics(
        self,
        db: Session,
        district: str,
        season: Optional[str] = None,
        year: Optional[str] = None
    ) -> List[DistrictCropStatistic]:
        """Returns crop production statistics for a specific district."""
        canonical = self.resolve_canonical_district(db, district)
        query = db.query(DistrictCropStatistic).filter(
            func_ilike(DistrictCropStatistic.district, canonical)
        )
        if season:
            query = query.filter(DistrictCropStatistic.season.ilike(f"%{season}%"))
        if year:
            query = query.filter(DistrictCropStatistic.reporting_year == year)

        # Order by cultivated area descending
        return query.order_by(desc(DistrictCropStatistic.cultivated_area_ha)).all()

    def get_top_crops_for_district(
        self,
        db: Session,
        district: str,
        limit: int = 6
    ) -> List[DistrictCropStatistic]:
        """Returns the top cultivated crops by area in a district."""
        canonical = self.resolve_canonical_district(db, district)
        return (
            db.query(DistrictCropStatistic)
            .filter(func_ilike(DistrictCropStatistic.district, canonical))
            .order_by(desc(DistrictCropStatistic.cultivated_area_ha))
            .limit(limit)
            .all()
        )

    def get_crop_production_and_yield(
        self,
        db: Session,
        crop_name: str,
        district: str,
        season: Optional[str] = None
    ) -> Optional[DistrictCropStatistic]:
        """Retrieves specific crop area, production, and yield for a district."""
        canonical = self.resolve_canonical_district(db, district)
        q = db.query(DistrictCropStatistic).filter(
            func_ilike(DistrictCropStatistic.district, canonical),
            func_ilike(DistrictCropStatistic.crop_name, f"%{crop_name}%")
        )
        if season:
            q = q.filter(DistrictCropStatistic.season.ilike(f"%{season}%"))
        return q.order_by(desc(DistrictCropStatistic.cultivated_area_ha)).first()

    def get_varieties_for_crop(
        self,
        db: Session,
        crop_name: Optional[str] = None,
        district: Optional[str] = None,
        evidence_category: Optional[str] = None
    ) -> List[CropVarietyInfo]:
        """Retrieves official crop varieties and cultivars."""
        query = db.query(CropVarietyInfo)
        if crop_name:
            query = query.filter(CropVarietyInfo.crop_name.ilike(f"%{crop_name}%"))
        if district:
            canonical = self.resolve_canonical_district(db, district)
            query = query.filter(
                or_(
                    CropVarietyInfo.district.ilike(f"%{canonical}%"),
                    CropVarietyInfo.recommended_region.ilike(f"%{canonical}%"),
                    CropVarietyInfo.recommended_region.ilike("%Peninsular%"),
                    CropVarietyInfo.recommended_region.ilike("%Pan-India%"),
                    CropVarietyInfo.recommended_region.ilike("%Southern%"),
                    CropVarietyInfo.recommended_region.ilike("%National%")
                )
            )
        if evidence_category:
            query = query.filter(CropVarietyInfo.evidence_category == evidence_category)

        return query.order_by(CropVarietyInfo.crop_name, CropVarietyInfo.variety_name).all()

    def get_district_soil_profile(
        self,
        db: Session,
        district: str
    ) -> Optional[DistrictSoilProfile]:
        """Returns the benchmark soil resource profile and Soil Health Card test distributions."""
        canonical = self.resolve_canonical_district(db, district)
        return (
            db.query(DistrictSoilProfile)
            .filter(func_ilike(DistrictSoilProfile.district, canonical))
            .first()
        )

    def resolve_canonical_district(self, db: Session, district: str) -> str:
        """Normalizes district name, aliases, Kannada spelling, and boundary changes."""
        if not district:
            return "Mandya"
        clean = district.strip()

        # Check in DistrictBoundaryMapping
        mappings = db.query(DistrictBoundaryMapping).all()
        for m in mappings:
            if m.canonical_district_name.lower() == clean.lower():
                return m.canonical_district_name
            if m.aliases:
                for alias in m.aliases:
                    if alias.lower() in clean.lower():
                        return m.canonical_district_name

        # Standard alias fallbacks
        alias_dict = {
            "mandya": "Mandya",
            "belgaum": "Belagavi",
            "belagavi": "Belagavi",
            "gulbarga": "Kalaburagi",
            "kalaburagi": "Kalaburagi",
            "bidar": "Bidar",
            "mysore": "Mysuru",
            "mysuru": "Mysuru",
            "tumkur": "Tumakuru",
            "tumakuru": "Tumakuru",
            "hassan": "Hassan",
            "kolar": "Kolar",
            "shimoga": "Shivamogga",
            "shivamogga": "Shivamogga",
            "udupi": "Udupi",
            "dharwad": "Dharwad",
            "pune": "Pune",
            "ludhiana": "Ludhiana",
            "thanjavur": "Thanjavur",
            "jaipur": "Jaipur",
        }
        return alias_dict.get(clean.lower(), clean.title())

    def resolve_district_from_query(self, query: str, profile_district: Optional[str] = None) -> str:
        """Extracts district mentioned explicitly in the farmer's prompt, overriding profile default."""
        q_lower = query.lower()
        district_keywords = [
            ("mandya", "Mandya"), ("ಮಂಡ್ಯ", "Mandya"),
            ("belagavi", "Belagavi"), ("belgaum", "Belagavi"), ("ಬೆಳಗಾವಿ", "Belagavi"),
            ("kalaburagi", "Kalaburagi"), ("gulbarga", "Kalaburagi"), ("ಕಲಬುರಗಿ", "Kalaburagi"),
            ("bidar", "Bidar"), ("ಬೀದರ್", "Bidar"),
            ("udupi", "Udupi"), ("ಉಡುಪಿ", "Udupi"),
            ("kolar", "Kolar"), ("ಕೋಲಾರ", "Kolar"),
            ("dharwad", "Dharwad"), ("ಧಾರವಾಡ", "Dharwad"),
            ("mysuru", "Mysuru"), ("mysore", "Mysuru"), ("ಮೈಸೂರು", "Mysuru"),
            ("hassan", "Hassan"), ("ಹಾಸನ", "Hassan"),
            ("tumakuru", "Tumakuru"), ("tumkur", "Tumakuru"), ("ತುಮಕೂರು", "Tumakuru"),
            ("shivamogga", "Shivamogga"), ("shimoga", "Shivamogga"), ("ಶಿವಮೊಗ್ಗ", "Shivamogga"),
            ("davanagere", "Davanagere"), ("davangere", "Davanagere"),
            ("ballari", "Ballari"), ("bellary", "Ballari"),
            ("vijayanagara", "Vijayanagara"), ("hospet", "Vijayanagara"),
            ("raichur", "Raichur"),
            ("vijayapura", "Vijayapura"), ("bijapur", "Vijayapura"),
            ("bagalkot", "Bagalkot"),
            ("haveri", "Haveri"),
            ("pune", "Pune"),
            ("ludhiana", "Ludhiana"),
            ("thanjavur", "Thanjavur"),
            ("jaipur", "Jaipur"),
        ]

        for word, canonical in district_keywords:
            if word in q_lower:
                return canonical

        return profile_district or "Mandya"

    def get_dataset_catalog(self, db: Session) -> List[DatasetImportMeta]:
        """Returns catalog of all registered open datasets."""
        return db.query(DatasetImportMeta).all()


def func_ilike(col, val):
    return col.ilike(val)


agricultural_data_service = AgriculturalDataService()
