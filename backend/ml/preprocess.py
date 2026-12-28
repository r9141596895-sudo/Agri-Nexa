"""
Data Cleaning & Preprocessing Module for Raita Mitra AI/ML Pipeline.
Handles missing values, duplicate records, outlier/range validation, and dataset merging.
"""

import os
import json
import logging
from typing import Dict, Any, Tuple
import pandas as pd
import numpy as np

logger = logging.getLogger("krishi_mitra.ml.preprocess")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML_DATA_DIR = os.path.join(BASE_DIR, "data", "ml_datasets")
CROP_STATS_CSV = os.path.join(BASE_DIR, "data", "crop_stats", "district_crop_production_statistics.csv")
SOIL_PROFILES_CSV = os.path.join(BASE_DIR, "data", "soil_profiles", "icar_nbsslup_soil_health_profiles.csv")
KNOWLEDGE_DOCS_DIR = os.path.join(BASE_DIR, "data", "knowledge_docs")


def load_and_clean_crop_recommendation_data() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Loads crop_recommendation.csv, cleans missing/duplicate/invalid records,
    and returns the cleaned DataFrame along with a transparent cleaning audit report.
    """
    raw_path = os.path.join(ML_DATA_DIR, "crop_recommendation.csv")
    if not os.path.exists(raw_path):
        raise FileNotFoundError(f"Dataset not found at {raw_path}. Run backend/ml/download_datasets.py first.")

    df = pd.read_csv(raw_path)
    initial_rows = len(df)

    # Normalize column names & string labels
    df.columns = [c.strip() for c in df.columns]
    if "label" not in df.columns:
        raise ValueError("Expected 'label' column in crop_recommendation.csv")

    df["label"] = df["label"].astype(str).str.strip().str.lower()

    # Coerce numeric columns
    num_cols = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    missing_before = int(df[num_cols + ["label"]].isna().sum().sum())

    # Drop rows with missing target label; impute numeric missing values with class median if any
    df = df.dropna(subset=["label"])
    for col in num_cols:
        if df[col].isna().any():
            df[col] = df.groupby("label")[col].transform(lambda s: s.fillna(s.median()))
            df[col] = df[col].fillna(df[col].median())

    # Remove duplicate rows
    duplicates_removed = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)

    # Validate physical / agronomic bounds
    valid_mask = (
        (df["N"] >= 0) & (df["N"] <= 300) &
        (df["P"] >= 0) & (df["P"] <= 300) &
        (df["K"] >= 0) & (df["K"] <= 350) &
        (df["temperature"] >= -5) & (df["temperature"] <= 55) &
        (df["humidity"] >= 0) & (df["humidity"] <= 100) &
        (df["ph"] >= 0) & (df["ph"] <= 14) &
        (df["rainfall"] >= 0) & (df["rainfall"] <= 5000)
    )
    invalid_removed = int((~valid_mask).sum())
    df = df[valid_mask].reset_index(drop=True)

    # Save cleaned copy for reproducibility (skip silently on read-only serverless FS)
    cleaned_path = os.path.join(ML_DATA_DIR, "cleaned_crop_recommendation.csv")
    try:
        df.to_csv(cleaned_path, index=False)
    except OSError:
        pass

    report = {
        "dataset": "crop_recommendation.csv",
        "initial_rows": initial_rows,
        "missing_values_handled": missing_before,
        "duplicates_removed": duplicates_removed,
        "invalid_outliers_removed": invalid_removed,
        "final_clean_rows": len(df),
        "num_classes": int(df["label"].nunique()),
        "classes": sorted(df["label"].unique().tolist()),
    }
    return df, report


def load_and_clean_yield_dataset() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Merges official DES/UPAg district crop production statistics with ICAR-NBSS&LUP
    soil health profiles to build a clean tabular dataset for crop yield estimation.
    """
    if not os.path.exists(CROP_STATS_CSV) or not os.path.exists(SOIL_PROFILES_CSV):
        raise FileNotFoundError("Official crop_stats or soil_profiles CSV is missing.")

    apy_df = pd.read_csv(CROP_STATS_CSV)
    soil_df = pd.read_csv(SOIL_PROFILES_CSV)

    initial_rows = len(apy_df)
    apy_df = apy_df.dropna(subset=["district", "crop_name", "yield_kg_per_ha"]).drop_duplicates()

    # Clean numeric fields
    for col in ["cultivated_area_ha", "production_tonnes", "yield_kg_per_ha"]:
        apy_df[col] = pd.to_numeric(apy_df[col], errors="coerce")
    apy_df = apy_df[(apy_df["yield_kg_per_ha"] > 0) & (apy_df["cultivated_area_ha"] > 0)].copy()

    # Compute district soil midpoint features
    soil_df["soil_ph_mid"] = (
        pd.to_numeric(soil_df["soil_ph_min"], errors="coerce") +
        pd.to_numeric(soil_df["soil_ph_max"], errors="coerce")
    ) / 2.0
    soil_cols = [
        "district",
        "soil_ph_mid",
        "organic_carbon_pct",
        "available_nitrogen_kg_ha",
        "available_phosphorus_kg_ha",
        "available_potassium_kg_ha",
        "electrical_conductivity_ds_m",
    ]
    soil_clean = soil_df[soil_cols].drop_duplicates(subset=["district"]).copy()

    merged = apy_df.merge(soil_clean, on="district", how="left")

    # Impute soil features for districts without soil profile match using state/global medians
    for col in soil_cols[1:]:
        merged[col] = pd.to_numeric(merged[col], errors="coerce")
        merged[col] = merged[col].fillna(merged[col].median())

    # Normalize crop group and season
    merged["crop_name_clean"] = merged["crop_name"].astype(str).str.strip()
    merged["crop_category_clean"] = merged["crop_category"].astype(str).str.strip()
    merged["season_clean"] = merged["season"].astype(str).str.strip()

    report = {
        "dataset": "district_crop_production_statistics + icar_nbsslup_soil_health_profiles",
        "initial_apy_rows": initial_rows,
        "final_merged_rows": len(merged),
        "unique_districts": int(merged["district"].nunique()),
        "unique_crops": int(merged["crop_name_clean"].nunique()),
    }
    return merged, report


def load_disease_records() -> list:
    """
    Loads and deduplicates all ICAR verified disease records across vegetables,
    field crops, and fruit crops.
    """
    json_files = [
        "icar_iihr_vegetable_diseases_comprehensive.json",
        "icar_field_crops_diseases_comprehensive.json",
        "icar_fruit_crops_diseases_comprehensive.json",
    ]
    records = []
    seen_keys = set()
    for fname in json_files:
        fpath = os.path.join(KNOWLEDGE_DOCS_DIR, fname)
        if not os.path.exists(fpath):
            continue
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        for item in data:
            key = (item.get("crop", "").lower(), item.get("disease_name", "").lower())
            if key not in seen_keys and item.get("symptoms"):
                seen_keys.add(key)
                records.append(item)
    return records
