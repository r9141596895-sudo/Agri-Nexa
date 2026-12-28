# ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI (FarmBridge AI) — Baseline Architecture, Privacy Controls & Setup Guide

## 1. System Architecture & Privacy Data-Flow

**FarmBridge AI** pairs a trilingual React + TypeScript + Vite web application (`kn`, `en`, `hi`) with a FastAPI + SQLAlchemy backend and pre-trained scikit-learn pipelines. External cloud LLM usage (Groq) requires explicit per-request opt-in (`allow_external_llm: true`); by default (`false`), chat and document parsing execute locally against the ICAR/UAS RAG index, trained ML artifacts, and deterministic calculators.

```mermaid
flowchart LR
    U["Farmer Browser UI\n(React + Vite, kn/en/hi\nWeb SpeechRecognition / TTS)"]
    IDB["IndexedDB Offline Store\n(conversations, queued_questions,\ncached_cache: weather/profile/crops/schemes/market/plans)"]

    U <-->|"Offline cache & queue\n(frontend/src/offline/indexedDB.ts)"| IDB
    U -->|"REST /api/v1/*\n(allow_external_llm=false default)"| API["FastAPI Router\n(backend/app/api/v1/router.py)"]

    subgraph Local Backend Execution (Default)
        API -->|"Structured APY/SHC/Variety QA"| QA["Agricultural QA Service\n(SQLite DB: krishi_mitra.db)"]
        API -->|"Crop-aware dense retrieval"| RAG["Knowledge RAG\n(BAAI/bge-small-en-v1.5 / local embeddings\n175 chunks across 6 sources)"]
        API -->|"/ml/predict-crop, /ml/predict-disease (text), /ml/predict-yield"| ML["MLInferenceService\n(.joblib artifacts in backend/ml/artifacts)"]
        API -->|"/documents/upload, DELETE /documents/{id}"| DOC["DocumentOCRService\n(PDF/TXT/CSV/JSON + Pillow image verify\noptional local Tesseract OCR; 10 MB cap)"]
        API -->|"/weather"| WX["WeatherService\n(Open-Meteo forecast -> optional\nOpenWeatherMap current conditions)"]
        API -->|"/weather/nasa-power"| POWER["NASA POWER Daily API\n(near-real-time observations;\nnot a forecast)"]
    end

    API -->|"Only if allow_external_llm=true\n& GROQ_API_KEY configured\n(No direct PII sent)"| GROQ["Groq Cloud API\n(llama-3.3-70b-versatile)"]
    API -.->|"Blocked Pending Verified\nGovt Leaf-Image Dataset"| VISION["Leaf-Image Vision / Severity\n(NOT IMPLEMENTED)"]
```

### Route & Modality Boundaries (Preserved)
- `/api/v1/ml/predict-disease` (`MLDiseasePredictRequest(symptoms, crop, language)`) is strictly a **symptom-text classifier** trained on ICAR disease handbooks.
- `/api/v1/documents/upload` and `DELETE /api/v1/documents/{doc_id}` handle **agricultural documents** (e.g., Soil Health Cards, PDF/TXT/CSV/JSON, or raster images checked with Pillow and local `tesseract` if installed) — never plant-leaf photo diagnosis.
- `/api/v1/weather` returns a live Open-Meteo current reading + 3-day forecast, or current-only OpenWeatherMap data if configured and needed. When neither provider responds, it explicitly returns `unavailable` instead of fabricating weather. Frontend IndexedDB caching (`latest_weather_v2_*`) expires after 6 hours and labels cached data as non-live.
- `/api/v1/weather/nasa-power` fetches on-demand near-real-time daily observations from the official NASA POWER Daily Point API ([docs](https://power.larc.nasa.gov/docs/services/api/temporal/daily/), community `AG`, parameters `T2M`, `T2M_MAX`, `T2M_MIN`, `PRECTOTCORR`, `RH2M`, `WS2M`). Fill values (`-999`) are excluded, `WS2M` is converted from `m/s` to `km/h` (`× 3.6`), and `observed_through` plus `data_lag_days` are shown explicitly. NASA POWER observations are not live readings, not forecasts, and not used to train disease models or trigger weather-only pesticide advice.
- Leaf-image classification, lesion segmentation/severity, disease-specific weather risk, and vision edge quantization are **not implemented**. Image-model work requires a legally usable, task-appropriate labeled dataset; a licensed research alternative may support only a clearly labeled benchmark, not a claim of Indian field validation. See [DATASET_REQUIREMENTS.md](file:///Users/rajatngouda/Desktop/untitled%20folder/antigravity-package/DATASET_REQUIREMENTS.md).
- `/api/v1/market/quality-standards`, `/api/v1/market/lots/*` implement the **Produce Quality & Trust** feature using deterministic, rule-based criteria traceable to published **AGMARK Fruits and Vegetables Grading and Marking Rules, 2004** (amended 2024) and **FAO/WHO Codex Alimentarius** standards (without AI freshness scoring, Fruits-360, or PlantDoc). Farmer claims are labeled `SELF_REPORTED` (or `DOCUMENT_SUPPORTED` when backed by an owned `UploadedDocument`) and never marked `INDEPENDENTLY_VERIFIED` without verifiable independent inspection metadata. Shareable public lot pages (`/market/lots/public/{share_token}`) expose only district/state-level approximate origin and omit private farmer details and exact coordinates.

---

## 2. Reproducible Setup & Operations

### Prerequisites
- Python `3.12+` (verified workspace environment: `Python 3.12.9`, `scikit-learn 1.9.1`, `fastapi 0.165.0` on macOS `Darwin arm64`)
- Node.js & npm (verified Vite `v6.4.5` + TypeScript `5.7.2`)
- Optional system `tesseract` binary (only needed for raster PNG/JPG Soil Health Card OCR; missing `tesseract` returns explicit `OCR_ENGINE_UNAVAILABLE` status without fabricating text)

### Environment Configuration
1. Copy `.env.example` to `.env`:
   - Works out of the box with no API keys (local RAG, deterministic QA, 3 trained `.joblib` models, Open-Meteo forecast, and on-demand NASA POWER daily observations).
   - Optional: `GROQ_API_KEY` (only invoked when users explicitly opt in via the UI toggle or `allow_external_llm: true`), `WEATHER_API_KEY` (optional OpenWeatherMap key).
2. Config paths in `backend/app/core/config.py` (`KNOWLEDGE_STORAGE_PATH`, `ML_ARTIFACTS_PATH`, `UPLOADS_PATH`, `DATABASE_URL`) resolve relative paths against `REPO_ROOT`, making backend execution and testing working-directory independent.

### One-Click Start / Stop (macOS)
- Start: double-click `START.command` or run `./START.command` from repo root (`http://127.0.0.1:8000` backend, `http://localhost:5173` frontend).
- Stop: double-click `STOP.command` or run `./STOP.command`.

---

## 3. Demo Walkthrough (Implemented Baseline Only)
1. **Multilingual Voice/Text RAG Chat**: Switch between `kn` / `en` / `hi`, submit a crop or district query with `Local RAG Only` active (default), inspect grounded citations (e.g., ICAR / UASB / DES), and optionally test browser `SpeechRecognition` / `speechSynthesis` in Speech Mode.
2. **Tabular & Symptom-Text ML**:
   - Query `/api/v1/ml/predict-crop` with soil N/P/K, pH, temperature, humidity, rainfall.
   - Query `/api/v1/ml/predict-disease` with written disease symptom descriptions (text-only).
   - Query `/api/v1/ml/predict-yield` with crop, district, season, and farm area.
3. **Soil Health Card Document Parsing & Deletion**: Upload a text Soil Health Card (`uploads/mandya_shc.txt` or `.pdf/.txt/.csv/.json`) in `DocumentView`, keep external Groq summarization unchecked (offline default), inspect parsed N/P/K/pH and recommended crops, and verify deletion removes both DB metadata and disk file.

---

## 4. Verification & Test Commands

Run from repository root (`/Users/rajatngouda/Desktop/agyKLS`):

```bash
# 1. Full backend test suite (including privacy, CWD-path, auth, ML, RAG, 50-question eval, schemes, profitability)
PYTHONPATH=. backend/.venv/bin/pytest backend/tests -v

# 2. 12-capability structured agricultural QA verification
PYTHONPATH=. backend/.venv/bin/python -m backend.test_12_questions

# 3. Retrain and re-evaluate the 3 baseline tabular/text ML models
PYTHONPATH=. backend/.venv/bin/python backend/ml/train_models.py

# 4. Frontend TypeScript check and Vite production bundle
cd frontend && npm run build
```
