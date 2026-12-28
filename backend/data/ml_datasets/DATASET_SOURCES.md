# Dataset Sources & Licensing Information

This project integrates real-world public agricultural datasets from verified government and open-data sources:

## 1. Crop Recommendation Soil & Climate Dataset (`crop_recommendation.csv`)
- **Records**: 2,200 labeled agronomic observations across 22 crop classes (`rice`, `maize`, `chickpea`, `kidneybeans`, `pigeonpeas`, `mothbeans`, `mungbean`, `blackgram`, `lentil`, `pomegranate`, `banana`, `mango`, `grapes`, `watermelon`, `muskmelon`, `apple`, `orange`, `papaya`, `coconut`, `cotton`, `jute`, `coffee`).
- **Features**: Nitrogen (`N`), Phosphorus (`P`), Potassium (`K`), Temperature (`°C`), Relative Humidity (`%`), Soil `pH`, Rainfall (`mm`).
- **Origin & Source**: Compiled from Indian Chamber of Food and Agriculture (ICFA) / ICAR soil & rainfall benchmarks; public mirror at https://raw.githubusercontent.com/Gladiator07/Harvestify/master/Data-processed/crop_recommendation.csv (also distributed on Kaggle: `atharvaingle/crop-recommendation-dataset`).
- **License**: CC0: Public Domain / Open Research Dataset.

## 2. Crop Nutrient Reference Dataset (`fertilizer_reference.csv`)
- **Records**: 22 crop-level NPK, pH, and soil moisture reference targets.
- **Source**: https://raw.githubusercontent.com/Gladiator07/Harvestify/master/Data-processed/fertilizer.csv
- **License**: MIT / Open Educational Dataset.

## 3. District Crop Production Statistics (`backend/data/crop_stats/district_crop_production_statistics.csv`)
- **Records**: 88 district-crop-season Area, Production, and Yield (APY) observations across Karnataka and key Indian agricultural states.
- **Source**: Directorate of Economics & Statistics (DES), Ministry of Agriculture & Farmers Welfare, Govt. of India / Unified Portal for Agricultural Statistics (UPAg) — https://data.desagri.gov.in/website/crops-apy-report-web
- **License**: Government Open Data License – India (GODL).

## 4. District Soil Profiles (`backend/data/soil_profiles/icar_nbsslup_soil_health_profiles.csv`)
- **Records**: 14 district benchmark soil resource and Soil Health Card (SHC) nutrient profiles.
- **Source**: ICAR–NBSS&LUP BHOOMI Geoportal (https://www.bhoomigeoportal-nbsslup.in/) & Soil Health Card Portal (https://soilhealth.dac.gov.in/).
- **License**: Government Open Data License – India (GODL).

## 5. Crop Varieties & ICAR Disease Datasets (`backend/data/crop_varieties/`, `backend/data/knowledge_docs/`)
- **Records**: 24 officially released cultivars and 31 verified crop disease records across vegetables, field crops, and fruits.
- **Source**: ICAR Institutes (IIHR, IIRR, IIMR, IIPR, IIOR), UAS Bangalore, UAS Dharwad, and PPVFRA — https://icar.gov.in/
- **License**: Public Domain / ICAR Extension Publications.

## 6. NASA POWER Daily Agroclimate Observations (fetched on demand)
- **Source**: NASA POWER Daily API — https://power.larc.nasa.gov/docs/services/api/temporal/daily/
- **Access**: `/api/v1/weather/nasa-power`; the weather panel requests the selected farm coordinates only after the user expands the details.
- **Variables**: Daily mean/minimum/maximum temperature, corrected precipitation, relative humidity, and wind speed.
- **Freshness and use**: NASA POWER daily data is near-real-time and may lag by one or more days. The UI shows the last observed date and delay. These values are not live sensor readings, forecasts, or disease labels, and are not used to train the disease classifier.

## 7. Leaf-image disease dataset status
- A search of the Government of India's AIKosh dataset portal for “plant disease” returned no matching leaf-image dataset during this implementation: https://aikosh.indiaai.gov.in/home/datasets/all?query=plant%20disease
- The public PlantDoc repository is a possible non-government research alternative: https://github.com/pratikkayal/PlantDoc-Dataset. Its README describes 2,598 cropped classification images across 13 plant species and up to 17 disease classes. The pinned repository snapshot `5467f6012d78d1c446145d5f582da6096f852ae8` lists 2,579 image files totaling approximately 997 MB and includes a CC-BY-4.0 license. The dataset is internet-collected; the repository license does not independently verify underlying image rights.
- PlantDoc images are internet-collected and are not an Indian field-validation set for Karnataka crops. A separate Hugging Face processed object-detection copy lists 2,324 records, a 5.3 GB download, and about 30.7 GB expanded dataset size: https://huggingface.co/datasets/susnato/plant_disease_detection_processed. Do not confuse this processed variant with the original classification repository.
- `backend/ml/train_plantdoc_baseline.py` provides an optional, reproducible research-only trainer using the repository's train/test split. It refuses to train unless the operator explicitly confirms a review of the license and underlying image rights. A download attempt was stopped before the archive completed; no dataset is retained and no image model was trained. The existing text symptom classifier must not be presented as photo diagnosis. Independent local-field validation and suitable unknown/non-leaf data are still required before shipping image screening.

## 8. Produce Quality & Trust Standards (`backend/app/services/produce_quality_service.py`)
- **AGMARK / DMI Fruits and Vegetables Grading and Marking Rules, 2004** (G.S.R. 220, 2004-06-26; amended through G.S.R. 480(E), 2024): https://dmi.gov.in/GradesStandard.aspx (Government of India Statutory Gazette Rules).
- **FAO/WHO Codex Alimentarius Fresh Fruits & Vegetables Standards** (`CXS 184-1993` Mangoes, `CXS 205-1997` Bananas, `CXS 255-2007` Table Grapes, `CXS 293-2008` Tomatoes, `CXS 310-2013` Pomegranates): https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards (© FAO and WHO, `CC BY-NC-SA 3.0 IGO`).
- **Constraints & Evaluation Requirements**: No produce-freshness image model is trained (neither Fruits-360 nor PlantDoc provides valid freshness/grading labels). Produce lot grades are rule-based and indicative; farmer-submitted lots are labeled `SELF_REPORTED` (or `DOCUMENT_SUPPORTED` if linked to an uploaded document) and are never labeled `INDEPENDENTLY_VERIFIED` without verifiable independent inspection metadata. AGMARKNET prices remain context only. See `docs/DATA_SOURCES_AND_PROVENANCE.md` for full audit metadata.
