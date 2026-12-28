# ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI (FarmBridge AI) — IEEE-Style Technical Case Study Outline & Portfolio Summary

> **Integrity Statement:** Every metric, architecture detail, dataset count, and file path below reflects repository evidence. Visual leaf-disease modeling remains **future/blocked work**: no suitable, rights-cleared official Indian government leaf-image dataset is verified, and the possible PlantDoc alternative has unresolved underlying image rights. Its guarded research trainer has not been run. This outline does not imply or promise IEEE selection, publication acceptance, or internship offers. See `IEEE_SUBMISSION_DRAFT.md` and `INTERNSHIP_APPLICATION_DRAFT.md` for editable preparation materials.

---

## 1. IEEE-Style Technical Report Outline (Verified Baseline System)

### I. Problem Statement & Motivation
Smallholder farmers frequently face fragmented agricultural tools, connectivity constraints in rural districts, English-only advisory interfaces, and unverified LLM responses on high-stakes topics such as chemical crop protection. **FarmBridge AI** addresses these gaps in a unified multilingual (`kn`, `en`, `hi`) full-stack system combining:
1. Local ICAR/UAS-grounded Retrieval-Augmented Generation (RAG) and deterministic agricultural QA,
2. Classical tabular/textual ML models with persistent `.joblib` artifacts,
3. Privacy-first controls (explicit opt-in for external LLM sharing, local fallback without network keys, user-isolated document deletion), and
4. IndexedDB offline caching/queueing and browser speech assistance.

### II. Knowledge & Data Grounding (Verified Repository Sources)
*(Note: Formal external literature survey — e.g., peer-reviewed citations from IEEE Xplore / Agris / ICAR journals — must be verified independently before manuscript submission; only live system sources present in `backend/data/ml_datasets/DATASET_SOURCES.md` are listed here.)*
- **DES / UPAg (Govt. of India, GODL):** 88 district-crop-season APY rows across 20 districts and 33 crops.
- **ICAR–NBSS&LUP & Soil Health Card Portal (GODL):** 14 district benchmark soil profiles.
- **ICAR / UAS Bangalore / UAS Dharwad / PPVFRA Extension Records (Public Domain):** 24 crop cultivars, 6 indexed document sources (`175` chunks), and `31` crop disease entries across field, vegetable, and fruit crops.
- **Soil-Climate Crop Benchmark (CC0 / Open Research):** `2,200` balanced rows across `22` crops.

### III. System Architecture & Privacy Design
- **Frontend (`frontend/src/`):** React 18 + TypeScript + Vite SPA with trilingual `translations.ts`, Web Speech API (`SpeechRecognition` / `speechSynthesis`) in `ChatView.tsx`, explicit opt-in toggles (`allow_external_llm = false` default) in `ChatView.tsx` and `DocumentView.tsx`, and `idb`-backed offline storage (`frontend/src/offline/indexedDB.ts`).
- **Backend (`backend/app/`):** FastAPI service with JWT + `bcrypt` auth, SQLite/SQLAlchemy (`24` ORM tables in `models.py`), `REPO_ROOT`-anchored configuration (`backend/app/core/config.py`) preventing CWD path drift, max-size-checked document uploads (`10 MB` cap), owner-scoped `DELETE /api/v1/documents/{doc_id}`, an Open-Meteo forecast with optional OpenWeatherMap current-conditions fallback, and a separate NASA POWER near-real-time daily observations endpoint.

### IV. Baseline Modeling Methods & Verified Results

| Subsystem | Method / Representation | Dataset & Split | Measured Quality (Held-Out) | Median Inference Latency (`arm64`) |
| --- | --- | --- | --- | --- |
| Crop Recommendation (`/ml/predict-crop`) | `RandomForest` (200 trees) + engineered N/P/K/moisture features | 2,200 rows, 22 classes; 1,760 train / 440 stratified test | Acc `0.9932`, Macro-F1 `0.9932` (5-fold CV `0.9926 ± 0.0039`) | `15.71 ms` (`34.63 ms` warmup) |
| Symptom Disease NLP (`/ml/predict-disease`) | Word (1–2) + Char-wb (3–5) TF-IDF + balanced `LogisticRegression` | 31 ICAR disease classes; 201 train / 60 non-overlapping test clauses | Top-1 Acc `0.6000`, Top-3 Acc `0.9167`, Macro-F1 `0.5667` | `0.61 ms` (`3.11 ms` warmup) |
| District Yield Estimation (`/ml/predict-yield`) | Log-target `Ridge(alpha=1.0)` + OneHot + imputed district soil features | 88 APY + soil rows; 70 train / 18 test | R² `0.7550`, MAE `3,914.08 kg/ha`, RMSE `10,111.72 kg/ha` | `1.77 ms` (`8.35 ms` warmup) |
| Multilingual ICAR RAG (`test_comprehensive_50_eval.py`) | Crop-aware routing + `KnowledgeChunk` cosine similarity | 50-question trilingual (`en`/`kn`/`hi`) benchmark (46 crop + 4 OOD/safety checks) | **`47 / 50 (94.0%)`** passing benchmark criteria | Verified in `1.35s` test suite |
| Structured District QA (`test_12_questions.py`) | Deterministic DB QA across APY, cultivars, and NBSS&LUP soil tables | 12 section-G verification queries | **`12 / 12`** verified with source URLs | Verified offline |

### V. Known Limitations & Explicit Non-Claims
1. **No Visual Leaf-Photo Model Yet:** `/ml/predict-disease` processes written symptoms only; adding an image classifier requires an authorized, field-representative leaf-disease dataset with verified license and split hygiene by site/plant.
2. **Symptom Classifier Generalization:** `0.60` Top-1 / `0.5667` Macro-F1 on short unseen clauses shows lexical sensitivity on 31 small classes; Top-3 candidates (`0.9167`) and RAG citation retrieval remain safer than single-label assertions.
3. **Yield Estimator Scale Variance:** High MAE (`3,914.08 kg/ha`) reflects training across crops spanning sugarcane (`>80 t/ha`) to pulses (`<1.5 t/ha`) with only `88` aggregate district rows.
4. **OCR Dependency:** Raster document uploads (`.png`/`.jpg`) require a local `tesseract` binary; absent `tesseract`, `/documents/upload` explicitly returns `OCR_ENGINE_UNAVAILABLE` rather than synthesizing text.
5. **Client Geocoding:** `ProfileView.tsx` and `MapLocationPicker.tsx` issue browser-side OpenStreetMap Nominatim lookups only when triggered by map/location actions.

---

## 2. Portfolio & Resume Summary Bullets (Strictly Verified Facts)

Use only statements backed by implemented code and measured tests:
- Built **FarmBridge AI**, a full-stack multilingual (`kn`, `en`, `hi`) agricultural assistant using **FastAPI, SQLAlchemy, React 18, TypeScript, and Vite**, supporting offline IndexedDB caching/queueing and browser SpeechRecognition/speechSynthesis.
- Trained, cross-validated, and served three persistent **scikit-learn** baselines (`RandomForest` crop recommender: `99.32%` held-out accuracy across 22 classes; Word+Char TF-IDF `LogisticRegression` ICAR symptom classifier: `60.0%` Top-1 / `91.67%` Top-3 accuracy across 31 classes; log-target `Ridge` district yield estimator: `0.755` test R²) with measured `0.61–15.71 ms` median single-request CPU inference latency.
- Implemented a grounded ICAR/UAS agricultural RAG and deterministic QA layer achieving **`47/50 (94.0%)`** on a trilingual 50-question retrieval/safety benchmark and **`12/12`** on district APY/variety/soil verification queries.
- Enforced privacy-by-default API and UI controls requiring explicit user opt-in (`allow_external_llm=false` default) before calling Groq Cloud LLM, owner-scoped upload deletion (`DELETE /api/v1/documents/{doc_id}`), `10 MB` upload caps, and CWD-independent repo-root path resolution verified via **pytest**.
