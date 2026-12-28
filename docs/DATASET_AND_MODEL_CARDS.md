# ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI (FarmBridge AI) — Baseline Dataset & Model Cards

> **Scope & Blocker Notice:** This document covers **only** the datasets and baseline scikit-learn models currently implemented and verified in the repository. **Leaf-image disease classification, lesion segmentation/severity, and vision edge quantization are NOT implemented.** A guarded PlantDoc research trainer exists, but its underlying image rights have not been verified and it has not been run; no visual-model artifact exists.

---

## Part A — Verified Datasets in Repository

### 1. Crop Soil & Climate Dataset (`crop_recommendation.csv`)
- **Files**: `backend/data/ml_datasets/crop_recommendation.csv`, `backend/data/ml_datasets/cleaned_crop_recommendation.csv`, `backend/data/ml_datasets/DATASET_SOURCES.md`
- **Source & Provenance**: Documented in `DATASET_SOURCES.md` as compiled from ICFA/ICAR soil and rainfall benchmarks (public mirror at Harvestify GitHub / Kaggle `atharvaingle/crop-recommendation-dataset`).
- **License**: CC0 (Public Domain / Open Research Dataset).
- **Records & Schema**: `2,200` initial and `2,200` final clean rows (`0` missing values handled, `0` duplicates removed, `0` invalid outliers removed by `load_and_clean_crop_recommendation_data()`); `22` balanced crop classes (`100` rows per class).
- **Features**: `N`, `P`, `K`, `temperature`, `humidity`, `ph`, `rainfall` (`+ label`).
- **Privacy**: Aggregate crop-level agronomic observations; contains no PII.

### 2. District Crop Production Statistics (`district_crop_production_statistics.csv`)
- **File**: `backend/data/crop_stats/district_crop_production_statistics.csv`
- **Source & License**: Directorate of Economics & Statistics (DES), MoA&FW, Govt. of India / UPAg — Government Open Data License – India (GODL).
- **Records**: `88` district-crop-season APY rows across `20` districts and `33` crops (seeded into `DistrictCropStatistic`, verified `88` DB rows).

### 3. District Benchmark Soil Profiles (`icar_nbsslup_soil_health_profiles.csv`)
- **File**: `backend/data/soil_profiles/icar_nbsslup_soil_health_profiles.csv`
- **Source & License**: ICAR–NBSS&LUP BHOOMI Geoportal & Soil Health Card Portal — GODL.
- **Records**: `14` district soil nutrient and pH profiles (verified `14` DB rows in `DistrictSoilProfile`).

### 4. Released Crop Varieties & ICAR Knowledge Base (`icar_sau_crop_varieties.csv`, `backend/data/knowledge_docs/`)
- **Files**:
  - `backend/data/crop_varieties/icar_sau_crop_varieties.csv` (`24` cultivar rows in `CropVarietyInfo`)
  - `backend/data/knowledge_docs/icar_field_crops_diseases_comprehensive.json`
  - `backend/data/knowledge_docs/icar_fruit_crops_diseases_comprehensive.json`
  - `backend/data/knowledge_docs/icar_iihr_vegetable_diseases_comprehensive.json`
  - `backend/data/knowledge_docs/karnataka_crops_disease_handbook_icar_pop.txt`
  - `backend/data/knowledge_docs/uasb_ragi_package_of_practices.txt`
- **Source & License**: ICAR Institutes (IIHR, IIRR, IIMR, IIPR, IIOR), UAS Bangalore, UAS Dharwad, PPVFRA — Public Domain / ICAR Extension Publications.
- **Indexed State**: `6` `KnowledgeDocumentSource` records chunked into `175` `KnowledgeChunk` records; `31` curated disease entries used for symptom-text NLP classification; `19` supported `Crop` records in SQLite (`krishi_mitra.db`).

### 5. Nutrient Reference Dataset (`fertilizer_reference.csv`)
- **File**: `backend/data/ml_datasets/fertilizer_reference.csv` (`22` crop target rows; Harvestify public mirror, MIT license).

### 6. Produce Quality & Grading Standards (`backend/app/services/produce_quality_service.py`)
- **Sources & Licenses**:
  - **DMI / AGMARK Fruits and Vegetables Grading and Marking Rules, 2004** (notified under Agricultural Produce (Grading and Marking) Act, 1937 vide G.S.R. 220 dated `2004-06-26`, amended through G.S.R. 480(E) in `2024`): `https://dmi.gov.in/GradesStandard.aspx` — Government of India Statutory Gazette Rules.
  - **FAO/WHO Codex Alimentarius Fresh Fruits & Vegetables Standards**: `https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards` (`CXS 293-2008` Tomatoes, `CXS 184-1993` Mangoes, `CXS 205-1997` Bananas, `CXS 255-2007` Table Grapes, `CXS 310-2013` Pomegranates) — © FAO and WHO (`CC BY-NC-SA 3.0 IGO`).
- **Scope & Limitations**:
  - Covers `Tomato`, `Onion` (Schedule XIX), `Mango`, `Banana`, `Pomegranate` (Schedule V), and `Table Grapes` (Schedule II).
  - Grading tiers (`Extra Class`, `Class I`, `Class II`, `Below Minimum Standard`) are computed deterministically from farmer-recorded criteria observations—never via an unexplained AI quality score.
  - AGMARKNET / APMC prices (`MarketObservation`), crop statistics, and soil profiles are presented as **context only**, never as proof of individual lot quality.
  - No produce freshness image classifier is trained or deployed (Fruits-360 and PlantDoc do not provide the required freshness/quality labels, and no verified government produce-freshness image dataset is available).
  - Independent physical inspection, pesticide-residue testing, and food-safety certification remain outside the system unless an authorized verification workflow records verifiable inspector credentials.
  - See `docs/DATA_SOURCES_AND_PROVENANCE.md` for full source provenance and `backend/ml/artifacts/benchmark_summary.json` for bootstrap confidence intervals, calibration metrics, dummy baselines, and latency percentiles.

---

## Part B — Baseline Model Cards (Verified Artifacts)

Measured runtime environment: macOS `Darwin arm64`, `Python 3.12.9`, `scikit-learn 1.9.1`, `fastapi 0.165.0`. Combined artifact startup load time (`crop_recommender.joblib` + `disease_classifier.joblib` + `yield_estimator.joblib` + `evaluation_report.json`): **`243.72 ms`**. Source metrics from `backend/ml/artifacts/evaluation_report.json`.

### Model Card 1: Tabular Crop Recommender (`crop_recommender.joblib`)
- **Task & Endpoint**: 22-class soil/climate crop classification (`POST /api/v1/ml/predict-crop`; also invoked locally after Soil Health Card NPK/pH extraction).
- **Selected Algorithm & Artifact Size**: `RandomForestClassifier` (`6.5 MB` saved joblib artifact) selected over candidates via 5-fold stratified CV on `train_samples = 1,760` (held-out stratified 80/20 split, `test_samples = 440`, `random_state = 42`):
  - `RandomForest`: CV macro-F1 `0.9926 ± 0.0039` (**selected**)
  - `ExtraTrees`: CV macro-F1 `0.9909 ± 0.0056`
  - `HistGradientBoosting`: CV macro-F1 `0.9875 ± 0.0034`
  - `LogisticRegression`: CV macro-F1 `0.9742 ± 0.0052`
- **Held-Out Test Metrics (`n = 440`, `20` per class)**:
  - Accuracy: **`0.9932`** | Macro Precision: **`0.9937`** | Macro Recall: **`0.9932`** | Macro F1: **`0.9932`**
  - Per-class F1: `1.0000` for 18 of 22 classes; lower F1 observed on `rice` (`0.9474`, 2 samples confused with `jute`), `jute` (`0.9524`), `blackgram` (`0.9744`), and `maize` (`0.9756`).
- **Measured Inference Latency** (in-process `time.perf_counter()`): `34.63 ms` warm-up, **`15.71 ms`** median across 24 subsequent single-request calls.
- **Limitations**: Clean benchmark dataset (`2,200` rows, `22` crops) does not include Karnataka specialty crops such as finger millet (`ragi`) or dragon fruit; recommendations use general soil/climate ranges rather than soil micronutrient deficiency profiles or market prices.

### Model Card 2: ICAR Symptom-Text Disease Classifier (`disease_classifier.joblib`)
- **Task & Endpoint**: 31-class **text-symptom** classification (`POST /api/v1/ml/predict-disease`). **Not a computer vision or photo classifier.**
- **Pipeline & Artifact Size**: `FeatureUnion` of Word TF-IDF (`ngram_range=(1, 2)`) + Character TF-IDF (`char_wb`, `ngram_range=(3, 5)`) → `LogisticRegression(class_weight="balanced")` (`4.8 MB` artifact).
- **Split Strategy (`train_models.py`)**: Non-overlapping symptom clause views generated per ICAR disease record (`train_clause_samples = 201`, held-out `test_clause_samples = 60` across `31` classes). Production artifact then refits on all verified clause views.
- **Held-Out Test Metrics (`n = 60` unseen symptom clauses)**:
  - Top-1 Accuracy: **`0.6000`** | Top-3 Accuracy: **`0.9167`**
  - Macro Precision: **`0.6048`** | Macro Recall: **`0.6129`** | Macro F1: **`0.5667`**
- **Measured Inference Latency**: `3.11 ms` warm-up, **`0.61 ms`** median across 24 subsequent calls.
- **Limitations & Failure Modes**:
  - Small curated handbook corpus (`201` train clauses across `31` diseases) gives modest Top-1 accuracy (`0.60`) and relies on lexical/subword overlap; short or ambiguous farmer phrasing is better handled via Top-3 matches plus explicit KVK escalation.
  - Refit on combined views before deployment means production weights cannot detect visual-only cues or unseen diseases outside the 31 ICAR classes.

### Model Card 3: District Crop Yield Estimator (`yield_estimator.joblib`)
- **Task & Endpoint**: Tabular district-crop yield regression (`kg/ha`) (`POST /api/v1/ml/predict-yield`).
- **Selected Algorithm & Artifact Size**: `TransformedTargetRegressor` (log1p/expm1 target transform) with `Ridge(alpha=1.0)` over one-hot categorical (`crop_name_clean`, `crop_category_clean`, `season_clean`, `district`) + imputed/scaled district soil covariates (`9.3 KB` artifact).
- **Split & CV Comparison (`final_merged_rows = 88`, `train = 70`, `test = 18`)**:
  - `RidgeRegressor`: 5-fold CV R² **`0.5215`** (**selected**)
  - `RandomForestRegressor`: 5-fold CV R² `0.3974`
- **Held-Out Test Metrics (`n = 18`)**:
  - Test R²: **`0.7550`** | MAE: **`3,914.08 kg/ha`** | RMSE: **`10,111.72 kg/ha`**
- **Measured Inference Latency**: `8.35 ms` warm-up, **`1.77 ms`** median across 24 subsequent calls.
- **Limitations**: High MAE/RMSE driven by multi-order yield scale span across horticultural/sugarcane vs. pulse crops and small sample size (`88` aggregate rows); outputs are district historical benchmarks, not field-level agronomic guarantees.

---

## Part C — Blocked Scope (Not Implemented)

| Planned Extension | Current Status | Explicit Blocker |
| --- | --- | --- |
| Leaf-photo disease candidate classifier | **Blocked** | No verified, license-cleared official Indian government leaf-image dataset has been supplied or verified. PlantDoc is a non-government candidate with unresolved underlying image rights; the guarded baseline trainer has not been run. |
| Lesion segmentation & severity estimation | **Blocked** | Depends on validated leaf-image pipeline + pixel/lesion ground truth (Grad-CAM cannot substitute for lesion area). |
| Disease-specific weather & leaf-wetness risk | **Blocked** | Requires prospective or time-aligned disease-outcome labels paired with meteorological data and domain-validated thresholds. |
| Leaf-vision robustness & edge quantization | **Blocked** | Requires trained baseline vision model and independent field test split before profiling or INT8/FP16 conversion. |
