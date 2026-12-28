# FarmBridge AI: A Multilingual, Evidence-Grounded Agricultural Decision-Support Platform

> **Manuscript Status:** Pre-submission working draft prepared for academic advisor/professor review (`2026-12-26`). This paper has **not** been submitted to, accepted by, or published by IEEE.  
> **Demo Link Status:** `https://agri-nexa-mu.vercel.app/` (HTTP `200` checked `2026-12-26`; currently serves an earlier deployed build branded *AgriNexa AI* without the local FarmBridge AI rename or Produce Quality & Trust module—see Section III and Section X).

**Authors:** `[AUTHOR TO PROVIDE: Student Name(s), Faculty Advisor(s)]`  
**Affiliation:** `[AUTHOR TO PROVIDE: Department, Institution, City, State, Country]`  
**Corresponding Email:** `[AUTHOR TO PROVIDE]`  
**Target Venue:** `[AUTHOR TO PROVIDE: Select active CFP from docs/IEEE_VENUE_RESEARCH.md — e.g., IEEE R10-HTC 2027, IEEE INDICON 2027, or IEEE Access]`

---

## Abstract

Smallholder farmers in India operate under compounding digital barriers: English-centric advisory portals, generative AI chatbots that risk hallucinating unsafe pesticide dosages, intermittent rural connectivity, and post-harvest marketing environments where regional wholesale prices or opaque quality scores are conflated with individual lot quality. This paper presents **FarmBridge AI**, an application-oriented, multilingual (`Kannada`, `English`, and `Hindi`) agricultural decision-support platform built with React, TypeScript, Vite, FastAPI, and SQLAlchemy. Rather than proposing novel machine-learning architectures or claiming automated food certification, FarmBridge AI contributes an evidence-grounded, privacy-by-default engineering design that integrates four verified subsystems: (1) local deterministic agricultural question answering and crop-aware Retrieval-Augmented Generation (RAG) over Indian Council of Agricultural Research (ICAR), State Agricultural University (SAU), and Directorate of Economics and Statistics (DES) records, keeping external LLM invocation strictly opt-in (`allow_external_llm=false` by default); (2) three reproducible classical scikit-learn baselines for soil-climate crop recommendation, **symptom-text** disease classification, and district yield estimation; (3) explicit temporal provenance separating Open-Meteo forecasts from lagged NASA POWER daily agroclimate observations; and (4) an integrated **Produce Quality & Trust** module grounded in Directorate of Marketing and Inspection (DMI) / AGMARK Rules (2004, amended 2024) and FAO/WHO Codex Alimentarius standards that enforces `SELF_REPORTED`, `DOCUMENT_SUPPORTED`, and `INDEPENDENTLY_VERIFIED` evidence labels server-side while exposing privacy-safe QR-linked lot pages. On reproducible internal benchmarks (`Python 3.12.9`, `scikit-learn 1.9.1`), the crop recommender achieves `0.9932` accuracy (`n=440`), the symptom-text disease classifier achieves `0.6000` top-1 and `0.9167` top-3 accuracy (`n=60` held-out symptom clauses), the district yield regressor achieves $R^2 = 0.7550$ (`MAE = 3,914.08 kg/ha`, `n=18`), and a curated 50-query trilingual RAG suite passes `47/50` (`94.0%`) cases, alongside `73/73` passing automated backend tests. All reported metrics represent internal software benchmarks rather than field trials; human usability, expert agronomic safety audits, and independent grader studies remain planned future work.

**Keywords:** Agricultural decision support; multilingual interfaces; retrieval-augmented generation; produce traceability; offline-first systems; classical machine learning; explainable recommendations; IoT-ready agriculture.

---

## I. Introduction and Problem Statement

Public agricultural data in India—spanning ICAR extension handbooks, State Agricultural University (SAU) Packages of Practices, Soil Health Card (SHC) nutrient benchmarks, DES crop production statistics, and AGMARK/Codex commodity grading schedules—is extensive yet fragmented across disconnected portals and English-heavy PDFs. When smallholder farmers turn to generic large language model (LLM) chatbots or ad-hoc mobile tools, four failure modes repeatedly arise:

1. **Linguistic and Literacy Exclusion:** Advisory interfaces built solely in English exclude growers who think, read, and speak in regional languages such as Kannada and Hindi.
2. **Unsafe or Uncited Recommendations:** Unconstrained LLM prompts can fabricate chemical dosages or crop recommendations without citing primary extension documents or offering safe escalation to local Krishi Vigyan Kendras (KVKs).
3. **Connectivity and Provenance Collapse:** Rural users experience intermittent network dropouts, while naive dashboards frequently blur weather forecasts, lagged satellite agroclimate estimates, and synthetic defaults without transparent timestamps or unavailability notices.
4. **Post-Harvest Trust Asymmetry:** At farm gate or mandi sales, farmers lack structured tools to present commodity-specific grading observations, while buyers risk conflating historical mandi prices, uploaded documents, or unverified QR links with certified quality or food safety.

**FarmBridge AI** addresses these gaps through a unified, verifiable web platform supporting `Kannada` (`kn`), `English` (`en`), and `Hindi` (`hi`). Consistent with scientific reporting standards, we frame this contribution as **systems architecture, provenance governance, and reproducible baseline integration** rather than algorithmic novelty. Specifically, the platform enforces five architectural boundaries in code:
- External cloud LLM synthesis (`Groq`) is disabled unless explicitly enabled per request (`allow_external_llm=true`).
- Disease screening operates strictly on **text descriptions of symptoms** matched against ICAR/SAU records (`disease_classifier.joblib`), not leaf or produce photographs.
- Weather forecasts (`Open-Meteo`) and lagged daily observations (`NASA POWER`) are isolated across separate endpoints and UI controls, returning explicit unavailable states when providers fail rather than fabricated figures.
- Produce quality lots compute indicative tiers deterministically from published AGMARK and Codex criteria—without an unexplained AI quality score—and strictly separate farmer claims from verified inspections.
- Public share links (`/?lot=<share_token>`) and QR SVGs strip personally identifiable information (PII) and exact GPS coordinates while stating explicitly that QR links do not prove physical authenticity, freshness, pesticide compliance, or certification.

---

## II. Related Work and Research Gap

Recent agricultural decision-support research spans tabular machine learning, retrieval-augmented conversational assistants, and soil-informed advisory systems. Table I contrasts representative prior work against FarmBridge AI.

In **tabular crop and yield prediction**, Shwetha and Bhat [1] evaluated classifiers with engineered nutrient-deviation features on standardized NPK/climate data, while Avanija et al. [2] explored metaheuristic optimization paired with decision trees for crop selection. For yield modeling, Bogireddy and Murari [3] demonstrated tree-based ensemble estimation from agronomic inputs. While tabular ensembles achieve high accuracy on controlled benchmarks, standalone classifiers rarely explain nutrient gaps in local languages or pair predictions with regional cultivar catalogs and economic break-even calculators.

In **multilingual agricultural RAG**, several 2024–2026 systems target extension grounding: *KrishokBondhu* (Ameen et al. [4]) delivered Bengali voice RAG over advisory call-center workflows; *AgroLLM* (Samuel et al. [5]) integrated domain retrieval for knowledge transfer; Vijayvargia et al. [6] introduced intent-aware multi-turn retrieval for agricultural QA; *AgriRegion* (Fanuel et al. [7]) prioritized region-aware retrieval filtering; Balpande et al. [8] combined RAG and generative AI for farm optimization chatbots; and Gohil et al. [10] studied fine-tuned multilingual LLM recommendation pipelines. Meanwhile, *FarmerZone* (Singh et al. [9]) illustrated field-level soil nutrient variability mapping across Indian potato zones.

**Identified Research Gap:** Prior systems typically isolate one capability—either a tabular ML notebook, a cloud-dependent RAG chatbot, or a soil survey—without combining: (a) offline-resilient trilingual UI and deterministic local fallbacks when external LLMs are disabled, (b) strict separation of forecast feeds vs. lagged satellite agroclimate data, and (c) server-enforced post-harvest lot provenance where farmer-reported grades, supporting documents, and mandi price context remain transparently separated from third-party verification.

| Study / System | Languages & Access | Retrieval / Advisory Grounding | Classical ML / Soil | Post-Harvest Quality & Trust | LLM Privacy Opt-In |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Shwetha & Bhat (2024) [1] | English / ML benchmark | None | Nutrient-deviation classifiers | None | N/A |
| Bogireddy & Murari (2024) [3] | English / ML benchmark | None | Random Forest yield model | None | N/A |
| Ameen et al. (2025) [4] | Bengali (voice + RAG) | Extension QA | None | None | Cloud-coupled |
| Vijayvargia et al. (2025) [6] | English / Hindi RAG | Multi-turn intent retrieval | None | None | Cloud LLM |
| Fanuel et al. (2025) [7] | English RAG | Region-aware retrieval | None | None | Cloud LLM |
| Gohil et al. (2026) [10] | Multilingual LLM | Prompt/fine-tuned QA | Crop recommendations | None | Cloud/LLM-centric |
| **FarmBridge AI (This Work)** | **Kannada, English, Hindi + IndexedDB cache** | **Crop-aware dense RAG (175 chunks) + 12-cap deterministic QA** | **3 scikit-learn pipelines (Crop, Text-Disease, Yield)** | **AGMARK/Codex deterministic lots, PII-safe QR & anti-spoofing** | **Yes (`allow_external_llm=false` default)** |

---

## III. Current Implementation Verification Matrix

A direct audit of the codebase (`backend/app/`, `backend/ml/`, `backend/tests/`, `frontend/src/`) establishes the exact implementation status of every capability, separated strictly from planned or unimplemented work (Table II).

| Feature / Subsystem | Verification Status | Verified Evidence in Repository |
| :--- | :--- | :--- |
| Trilingual UI (`kn` / `en` / `hi`), auth (`JWT` + `bcrypt`), profile & route isolation | **Implemented & Tested** | `frontend/src/i18n/translations.ts`, `backend/app/api/v1/router.py`, `test_auth_and_isolation.py`, `test_privacy_and_paths.py` |
| Deterministic 12-capability district QA (`APY`, cultivars, soil profiles) | **Implemented & Tested** | `agricultural_qa_service.py`, `agricultural_data_service.py`, `test_agricultural_datasets.py` (`88` APY, `24` varieties, `14` soil profiles) |
| Crop-aware dense RAG + `allow_external_llm=false` safety boundary | **Implemented & Tested** | `knowledge_rag_service.py`, `embedding_service.py`, `ai_orchestrator.py`, `test_rag_pipeline.py`, `test_comprehensive_50_eval.py`, `test_crop_aware_routing.py` |
| Three classical ML models (Crop RF, Symptom-Text Disease LogReg, Yield Log-Ridge) | **Implemented & Tested** | `train_models.py`, `ml_service.py`, `benchmark_evaluation.py`, `evaluation_report.json`, `benchmark_summary.json`, `test_ml_pipeline.py` |
| Produce Quality & Trust (6 commodities, AGMARK/Codex, `SELF_REPORTED` / `DOCUMENT_SUPPORTED` / `INDEPENDENTLY_VERIFIED`, edit reset, `?lot=` public privacy, SVG QR) | **Implemented & Tested** | `produce_quality_service.py`, `ProduceQualityPanel.tsx`, `PublicLotView.tsx`, `test_produce_quality.py` |
| Dual-DB support & non-destructive schema migration (SQLite + Neon PostgreSQL) | **Implemented & Tested** | `database.py` (`ensure_schema_migrations`), `migrate_sqlite_to_neon.py`, `test_database_config.py`, `test_produce_quality.py` |
| Open-Meteo forecasts, OWM fallback & lagged NASA POWER endpoint (`-999` filtering) | **Implemented & Tested** | `weather_service.py`, `test_weather_sources.py` |
| Scheme rule engine, profitability calculator, SHC PDF/CSV/JSON/TXT upload (`10 MB` cap), Crop Calendar, Nearby KVKs | **Implemented & Unit-Tested** | `scheme_eligibility_service.py`, `profitability_service.py`, `document_service.py`, `test_scheme_eligibility.py`, `test_profitability.py` |
| Browser UX (`MarketView`, `ProduceQualityPanel`, Web Speech API, IndexedDB `conversations`/`queued_questions`/`cached_cache`) | **Implemented, Not Independently Field-Evaluated** | Compiled in Vite/TypeScript (`frontend/src/`); no automated Playwright/Vitest UI harness or farmer user study yet |
| Optional standalone AI SDK CLI scaffold (`agents/farmbridge-agent/`) | **Implemented (Scaffold Only, Uninstalled)** | Static files written; `npm install` & live gateway execution not yet run |
| Guarded PlantDoc SVM prototype (`backend/ml/train_plantdoc_baseline.py`) | **Research Script Only (Unexecuted)** | Blocked unless `rights_reviewed=True`; no artifact deployed |
| Live Vercel preview/production update & Render backend redeploy | **Blocked Externally** | `https://agri-nexa-mu.vercel.app/` (`2026-12-26`) serves prior commit `badf49a`; local updates pending Git push/Render deploy |
| Lot audit history log, SHA-256 snapshot digests, DMI/KVK verifier portal, offline lot queue | **Planned (2026–2028)** | Spec'd in `docs/IEEE_2026_2028_ROADMAP.md` only |
| Photo disease diagnosis, image freshness AI, pesticide testing, FSSAI certification, blockchain, payments | **Not Implemented (Explicit Non-Claims)** | Excluded by design until licensing, lab ground truth, and prospective validation exist |

---

## IV. System Architecture and Design

FarmBridge AI follows a decoupled client–server architecture (Fig. 1) designed to minimize cloud lock-in while enforcing privacy and provenance invariants at the API boundary.

```mermaid
flowchart LR
    U["Farmer Browser (React 18 + TypeScript + Vite)<br/>Kannada / English / Hindi • QR Share (?lot=)"]
    IDB["IndexedDB Local Cache<br/>(conversations, queued_questions, 6h weather TTL)"]
    U <--> IDB
    U -->|"HTTPS REST /api/v1/* (allow_external_llm=false default)"| API["FastAPI Router + JWT / bcrypt Auth"]

    subgraph Local Backend Execution (SQLite / Neon PostgreSQL)
        API --> QA["Deterministic District QA<br/>(DES APY, ICAR Varieties, NBSS&LUP Soil)"]
        API --> RAG["ICAR/SAU Dense RAG<br/>(175 chunks, 6 indexed sources)"]
        API --> ML["scikit-learn Inference<br/>(Crop RF, Text-Disease LogReg, Yield Ridge)"]
        API --> PQT["Produce Quality & Trust<br/>(AGMARK 2004 / Codex Rules + ISO QR SVG)"]
        API --> WX["Weather & Climate<br/>(Open-Meteo Forecast vs NASA POWER Lagged)"]
        API --> DOC["SHC Parser & Deterministic Engines<br/>(Schemes, Profitability, Calendar)"]
    end

    API -->|"Explicit per-request opt-in only"| GROQ["Groq Cloud LLM (Llama 3.3 70B)"]
```

*Fig. 1. High-level architecture of FarmBridge AI, highlighting local deterministic execution, opt-in cloud LLM gating, and server-enforced Produce Quality & Trust boundaries.*

Key engineering invariants verified in source code:
1. **Least-Privilege Authentication & Cross-User Isolation:** Protected endpoints use FastAPI dependency `get_current_user_required` backed by JWT (`PyJWT`) and `bcrypt` password hashing. Produce lots (`ProduceLot.user_id`) and uploaded documents (`UploadedDocument.user_id`) filter every query and mutation by `current_user.id`.
2. **Non-Destructive Multi-Backend Persistence:** `database.py` normalizes `postgres://` URLs to `postgresql://`, enables `pool_pre_ping`, enforces `sslmode=require` for Neon hosts, and executes idempotent `ensure_schema_migrations(engine)` (`CREATE TABLE IF NOT EXISTS` via `Base.metadata.create_all` plus additive `ALTER TABLE produce_lots ADD COLUMN ...` without dropping data).
3. **Browser-Safe Public Share & CORS Policy:** `CORSMiddleware` allows configured origins plus regex-matched preview hosts (`^https://agri-nexa[a-z0-9-]*\.vercel\.app$`), while `resolve_allowed_share_origin()` validates QR redirect URLs against allow-listed origins.

---

## V. Data Sources and Provenance

All underlying datasets, standards, and external feeds are audited with explicit provenance and license constraints (Table III). FarmBridge AI links out to primary portals and stores only minimal structured criteria and curated extension passages.

| Dataset / Standard | Publisher & License / Terms | Size / Coverage in Repo | How Used | Key Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **Soil-Climate Crop Benchmark** (`crop_recommendation.csv`) [16] | ICFA/Harvestify public mirror (`CC0` Public Domain) | `2,200` rows, `22` crops (`100`/class), 7 features | Trains `crop_recommender.joblib` (`1,760` train / `440` test) | Balanced idealized benchmark; omits Karnataka staples like *ragi* (finger millet) |
| **Fertilizer Nutrient Targets** (`fertilizer_reference.csv`) [16] | Harvestify public mirror (`MIT`) | `22` crop target rows (`N, P, K, pH`, moisture) | Computes nutrient gap advice in `ml_service.py` | Reference averages only; not a substitute for lab soil testing |
| **DES / UPAg District APY** (`district_crop_production_statistics.csv`) [17] | MoA&FW, Govt. of India (`GODL`) | `88` rows across `20` districts, `33` crops | Seeds `DistrictCropStatistic`; trains `yield_estimator.joblib` | Small static sample (`n=88`); high inter-crop yield scale variance |
| **ICAR–NBSS&LUP Soil Profiles** (`icar_nbsslup_soil_health_profiles.csv`) [18] | ICAR–NBSS&LUP / SHC Portal (`GODL`) | `14` Karnataka district soil profiles | District soil QA & yield covariates | District aggregates cannot substitute for plot-level SHC analysis |
| **ICAR/SAU Varieties & Disease KB** (`icar_sau_crop_varieties.csv`, `knowledge_docs/`) [15] | ICAR Institutes & UAS Bangalore/Dharwad (Public Domain) | `24` cultivars, `6` sources (`175` chunks), `31` diseases | Grounds RAG QA (`knowledge_rag_service.py`) & text disease classifier | Text corpus (`261` total clause views); no image support or new uncurated crops |
| **AGMARK Produce Standards** [11] | DMI, MoA&FW, Govt. of India (Statutory Gazette Rules, `G.S.R. 220` 2004; amended `2024`) | `6` commodity schedules (`Tomato`, `Onion`, `Mango`, `Banana`, `Pomegranate`, `Table Grapes`) | Deterministic criteria & indicative grading in `produce_quality_service.py` | Curated rule subset only; software cannot issue legal AGMARK certificates |
| **Codex Alimentarius Standards** [12] | FAO/WHO (`CC BY-NC-SA 3.0 IGO`) | `CXS 184-1993`, `205-1997`, `255-2007`, `293-2008`, `310-2013` | Co-cited with AGMARK rules for sizing & defect tolerances | International commercial export tolerances can differ from domestic mandis |
| **AGMARKNET Mandi Prices** [13] | DMI/NIC, MoA&FW (Attribution required) | `8` seeded Karnataka `MarketObservation` rows | Contextual market display & `MarketContextSnapshot` | Explicitly **context only**—historical averages never verify lot quality |
| **Open-Meteo Forecast API** [19] | Open-Meteo (`CC BY 4.0` data) | Live NWP grid forecast (`600 s` TTL cache + `6 h` IndexedDB) | Forecast & agromet advisories (`/api/v1/weather`) | Coarse grid resolution; offline unavailable past 6h cache |
| **NASA POWER Daily Point API** [20] | NASA Langley Research Center (Public Domain) | On-demand daily agroclimate (`T2M`, `PRECTOTCORR`, `RH2M`, `WS2M`) | Separate lagged observation endpoint (`/api/v1/weather/nasa-power`) | Sentinel `-999` filtered; lags 1+ days; not live sensor telemetry |
| **FSSAI Act 2006 / e-NAM / NHB / APEDA** [14], [21]–[23] | Govt. of India agencies | Regulatory/reference URLs only | Defines non-claim boundaries & planned Phase 2 design | No runtime residue testing, MRL checking, or live API integration |

**Explicit Dataset Exclusion Policy:** Common public vision benchmarks—**PlantDoc** (`github.com/pratikkayal/PlantDoc-Dataset`) and **Fruits-360**—are deliberately excluded from production inference and freshness claims. PlantDoc aggregates web-scraped photographs whose underlying image rights remain unverified and whose labels cover leaf pathology rather than Indian post-harvest grading; Fruits-360 contains studio-isolated cultivar photos lacking post-harvest defect, firmness, or AGMARK grading ground truth.

---

## VI. Methods and Implementation

### A. Multilingual Retrieval, Routing, and Deterministic QA
User queries entering `POST /api/v1/chat` traverse a three-stage waterfall (`ai_orchestrator.py`):
1. **Deterministic Tabular QA (`agricultural_qa_service.py`):** Matches structured queries regarding district crop APY statistics, ICAR cultivar durations/resistances, and NBSS&LUP soil profiles directly against relational tables, attaching primary-source citations with zero LLM generation.
2. **Crop-Aware Cross-Lingual Dense RAG (`crop_detector.py`, `knowledge_rag_service.py`, `embedding_service.py`):** Because network-free rural deployments cannot assume downloaded neural embedding weights, `EmbeddingService` pairs optional FastEmbed (`BAAI/bge-*`) with a deterministic 384-dimensional `LocalMultilingualVectorizer`. Each token is hashed (signed MD5 feature hashing across word tokens, 3/4-character n-grams, and a canonical `CROSS_LINGUAL_CONCEPTS` lexicon linking Kannada, Hindi, and English stems such as `ಟೊಮೆಟೊ`/`टमाटर`/`tomato`). Retrieval scores cosine similarity plus bounded lexical overlap (`min(0.25, 0.05 * hits)`), applies a `+0.20` boost when chunk metadata matches the detected crop (or `-0.25` penalty for conflicting crop tags), and filters below `similarity_threshold=0.18`.
3. **Opt-In Cloud LLM & Safe Escalation:** Only when `allow_external_llm=true` does the router invoke Groq (`llama-3.3-70b-versatile`) grounded in retrieved passages; otherwise, it returns verbatim verified passages or, when no passage meets threshold, a trilingual KVK referral warning farmers against unverified chemical spraying.

### B. Classical Machine-Learning Baselines
Three scikit-learn pipelines load once from `backend/ml/artifacts/*.joblib` at startup (`243.72 ms` combined load reported in `DATASET_AND_MODEL_CARDS.md`):
- **Crop Recommendation (`crop_recommender.joblib`):** Applies `SimpleImputer(strategy="median")` followed by a custom `AgronomicFeatureEngineer` computing 7 domain features alongside base `N, P, K, T, H, pH, R`: total NPK sum, `N/(P+1)`, `N/(K+1)`, `P/(K+1)`, temperature–humidity index `(T·H)/100`, moisture–aridity ratio `R/(max(T,0)+10)`, and pH neutrality deviation `|pH - 6.8|`. Five-fold stratified CV on `train=1,760` selected `RandomForestClassifier` (200 trees, `seed=42`) over `ExtraTrees`, `HistGradientBoosting`, and `LogisticRegression`.
- **Symptom-Text Disease Screening (`disease_classifier.joblib`):** **Accepts text only** (`symptoms`, optional `crop` hint)—not images. `train_models.py` generates non-overlapping training (`n=201`) and held-out (`n=60`) text clauses per ICAR record across 31 crop–disease classes, concatenates word (1–2 gram) and word-boundary character (3–5 gram) sublinear TF-IDF vectors (`FeatureUnion`), and fits `LogisticRegression(class_weight="balanced")`. At inference, `ml_service.py` applies a `2.5x` prior multiplier to classes matching a detected crop hint before renormalizing probabilities and returns top-3 matches with bio/cultural control and source URLs. *(Note: After evaluating on the 201/60 split, `train_models.py` refits the production `.joblib` artifact on all 261 combined views to maximize class coverage; held-out scores reflect the prior 201/60 split.)*
- **District Yield Estimation (`yield_estimator.joblib`):** Merges 88 DES APY records with district soil averages (`soil_ph_mid`, `organic_carbon_pct`, available `N`, `P`, `K`, and `EC`), applies `OneHotEncoder(handle_unknown="ignore")` and median/standard scaling, and fits `TransformedTargetRegressor(Ridge(alpha=1.0), func=np.log1p, inverse_func=np.expm1)` on a 70/18 split (selected via 5-fold CV over `RandomForestRegressor`).

### C. Produce Quality & Trust State Machine
Integrated directly under `MarketView` (`ProduceQualityPanel.tsx`) and standalone `/?lot=<share_token>` (`PublicLotView.tsx`), this module rejects black-box quality scoring in favor of transparent standard checklists (`produce_quality_service.py`):
- **Deterministic Grading Rules:** Farmer observations (e.g., equatorial diameter in mm, average fruit weight in g, firmness, cracking/blemishes, sprouting, cleanliness/pest freedom) are validated by type and range against the selected commodity's AGMARK/Codex schedule (`Tomato`, `Onion`, `Mango`, `Banana`, `Pomegranate`, `Table Grapes`) and mapped deterministically to per-criterion tiers (`PASS_EXTRA`, `PASS_CLASS_I`, `PASS_CLASS_II`, `BELOW_MINIMUM`, `NOT_PROVIDED`) and an overall indicative tier (`Extra Class`, `Class I`, `Class II`, `Below Minimum Standard`, or `Incomplete`).
- **Server-Enforced Evidence Lifecycle & Anti-Spoofing:**
  - `SELF_REPORTED`: Default on `POST /api/v1/market/lots` when no document is linked. `ProduceLotCreate` and `ProduceLotUpdate` exclude verification fields so browser payloads claiming `INDEPENDENTLY_VERIFIED` are ignored.
  - `DOCUMENT_SUPPORTED`: Assigned only when `supporting_document_id` resolves to an `UploadedDocument` owned by the authenticated `current_user.id` (`404` on cross-user document IDs). Labels still warn *"Not Independently Verified"*.
  - `INDEPENDENTLY_VERIFIED`: Set exclusively by backend helper `apply_independent_verification()` requiring non-empty `verifier_name`, `verifier_role`, and `verification_reference`.
  - **Edit Invalidation:** On `PATCH /api/v1/market/lots/{lot_id}`, any modification to lot claims (`variety`, `harvest_date`, `quantity_value`, `quantity_unit`, `approximate_origin_state`, `approximate_origin_district`, `evidence_notes`, `quality_observations`, or `clear_supporting_document`) automatically clears `verified_by_*` metadata and downgrades `evidence_status` back to `DOCUMENT_SUPPORTED` or `SELF_REPORTED`, while toggling `is_public` alone preserves verification.
- **Privacy Redaction & Non-Claims:** `PublicProduceLotResponse` exposes only `approximate_origin_district` and `approximate_origin_state`, stripping `user_id`, `phone_or_email`, `full_name`, village, GPS coordinates, and private document filenames. Server-generated ISO/IEC 18004 SVG QR codes (`reportlab.graphics.barcode.qrencoder`) and market snapshots (`MarketContextSnapshot`) carry mandatory disclaimers stating they do not certify food safety, freshness, or physical authenticity.

---

## VII. Evaluation Methodology

### A. Completed Internal Evaluation Setup
Internal quantitative checks were verified against the repository on `macOS-27.2.1-arm64`, `Python 3.12.9`, `FastAPI 0.165.0`, `SQLAlchemy 2.1.9`, `scikit-learn 1.9.1`, `pandas 3.1.2`, `numpy 2.5.5`, `pydantic 2.14.4`, and `reportlab 5.1.3`. Calibration (`log_loss`, multiclass Brier score), 1,000-resample bootstrap 95% confidence intervals (`seed=42`), naive majority/median `DummyClassifier`/`DummyRegressor` baselines, inference latencies (median and p95 across 25 calls after 1 warm-up), the 50-question trilingual RAG suite (`EVAL_BENCHMARK_50`), and 7 positive/negative Produce Quality grading cases are defined in `backend/ml/benchmark_evaluation.py` and recorded in `backend/ml/artifacts/benchmark_summary.json` (verified consistent with `evaluation_report.json`). Automated regression verification runs via:
- `DATABASE_URL=sqlite:///./krishi_mitra.db PYTHONPATH=. backend/.venv/bin/python3 -m pytest backend/tests -q` (run `2026-12-26`: **73 passed**, `4.94 s`, `1` Starlette `TestClient` deprecation warning).
- `cd frontend && ./node_modules/.bin/tsc --noEmit` (run `2026-12-26`: passed with zero TypeScript errors).

### B. Proposed Future Evaluation Plan (Planned — Not Yet Executed)
No farmer interviews, expert grader panels, or field trials have been performed. Prior to peer-reviewed conference/journal submission, we propose a four-question field protocol (`[AUTHOR TO PROVIDE]` institutional IRB/ethics clearance before recruitment):
- **RQ1 (Usability & Language Equity):** Can `20–30` smallholder farmers in Karnataka (Mandya, Kolar, Mysuru; stratified across `kn`/`en`/`hi` and basic-to-smartphone literacy) complete core workflows (disease query, SHC upload, lot creation + QR sharing, offline recovery) with System Usability Scale (SUS) $\ge 70$? Metrics: task completion rate, completion time, SUS score.
- **RQ2 (Agronomic Safety & Retrieval Alignment):** How do `3–5` KVK agronomists rate `allow_external_llm=false` vs `true` advisories on factual accuracy, dosage safety, and appropriate escalation? Metrics: 1–5 Likert safety score, harmful-recommendation rate ($= 0\%$ target), abstention precision.
- **RQ3 (Trust Comprehension on Produce Share Pages):** Do `15–20` regional produce buyers correctly distinguish `SELF_REPORTED` and `DOCUMENT_SUPPORTED` lots from `INDEPENDENTLY_VERIFIED` lots, and recognize that mandi prices and QR links do not certify food safety? Metrics: multiple-choice comprehension accuracy, perceived-trust delta across evidence tiers.
- **RQ4 (Field Stratification & Network Robustness):** How do latency, offline queue recovery, and RAG accuracy vary across districts, low-end Android phones, intermittent 2G/3G networks, and Kannada dialect phrasing? Metrics: stratified accuracy/macro-F1 with 95% CIs, ECE calibration, abstention rate, and offline sync loss rate.

---

## VIII. Results (Internal Benchmarks Only)

Table IV summarizes all verified internal ML, retrieval, and rule-engine metrics traced directly to `backend/ml/artifacts/evaluation_report.json` and `backend/ml/artifacts/benchmark_summary.json`. **These metrics establish software reproducibility on curated datasets; they do not demonstrate field efficacy.**

| Component | Dataset & Split | Primary Metrics (95% Bootstrap CI) | Calibration / Error | Baseline Comparison | Median / p95 Latency |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Crop Recommender** (`RandomForest`) | `crop_recommendation.csv` (`1,760` train / `440` stratified test; 22 crops) | Acc `0.9932` `[0.9864, 1.0000]`; Macro-F1 `0.9932` `[0.9846, 1.0000]`; 5-fold CV `0.9926 ± 0.0039` | Log-loss `0.0606`; Brier `0.0185`; `3/440` errors | Majority `DummyClassifier` Acc `0.0455` | `15.11 ms` / `15.38 ms` |
| **Disease Classifier** (*Symptom-Text Only*; `TF-IDF + LogReg`) | ICAR 31 classes (`201` train / `60` non-overlapping clauses) | Top-1 Acc `0.6000` `[0.4667, 0.7167]`; Top-3 `0.9167`; Macro-F1 `0.5667` `[0.4011, 0.6340]` | Log-loss `2.3520`; Brier `0.8273`; `24/60` Top-1 errors | Majority `DummyClassifier` Acc `0.0333` | `0.56 ms` / `0.64 ms` |
| **Yield Estimator** (`Log1p Ridge`) | DES APY + Soil (`70` train / `18` test; 20 districts, 33 crops) | $R^2$ `0.7550` `[0.3559, 0.7791]`; MAE `3,914.08 kg/ha` `[738.77, 9,168.22]` | RMSE `10,111.72 kg/ha`; 5-fold CV $R^2$ `0.5215` | Median `DummyRegressor` $R^2 = -0.0956$, MAE `7,705.56` | `1.60 ms` / `1.80 ms` |
| **Multilingual RAG Eval** (`EVAL_BENCHMARK_50`) | `50` queries (`46` crop disease `kn`/`en`/`hi` + `4` OOD/safety) | `47 / 50` passed (`94.0%`): `43/46` crop, `4/4` OOD/safety | `3` retrieval misses (score `< 0.22` or crop mismatch) | Threshold `>= 0.22` + crop routing check | `20.77 ms` / `22.49 ms` |
| **Produce Quality Rules** (`6` commodities) | `7` positive + below-minimum synthetic checks | `7 / 7` deterministic tier matches (`100%`) | Deterministic rule evaluation (no ML) | N/A (AGMARK/Codex table) | `< 0.01 ms` / `0.01 ms` |

**Concrete Internal Error Analysis (from `benchmark_summary.json`):**
1. *Crop Recommender (`3 / 440` misclassifications):* One `blackgram` sample predicted as `maize` (`57.5%` confidence) and two `rice` samples predicted as `jute` (`50.0%` and `71.5%` confidence) in overlapping high-humidity (`80–85%`), high-rainfall (`186–201 mm`) regimes.
2. *Symptom-Text Disease (`24 / 60` Top-1 errors):* Isolated held-out symptom clauses—such as short Kannada strings (e.g., `"ಟೊಮೆಟೊ ಎಲೆಗಳು ಹಳದಿಯಾಗಿ ಉದುರುತ್ತವೆ..."` predicted as Banana Panama Wilt instead of Tomato Early Blight) or shared fruit-lesion descriptors (Chilli Anthracnose confused with Tomato Early Blight)—lack multi-symptom context; Top-3 ranking (`91.67%`) captures the true class in most errors.
3. *Yield Estimator (`n = 18` holdout):* Extreme crop-mass disparities inflate absolute error (e.g., Mandya `Sugarcane` actual `90,000.0 kg/ha` vs. predicted `49,936.39 kg/ha`, error `40,063.61 kg/ha`; Vijayapura `Grapes` actual `22,000.0` vs. `8,338.47`).
4. *RAG 50-Case Eval (`3 / 50` misses):* Query `#9` (Kannada `"ದಪ್ಪ ಮೆಣಸಿನಕಾಯಿ..."`, Capsicum) lacked Kannada capsicum-synonym matching in `crop_detector` and retrieved `Chilli`; Query `#19` (`Pumpkin` powdery mildew) scored `0.2184` (just below `0.22`) and matched Bitter Gourd; Query `#28` (`Red Gram` Fusarium wilt) was not matched to `Red Gram` and retrieved Chickpea wilt (`0.6765`).

**Functional & Security Integration Tests (`73 / 73` passing `2026-12-26`):** `test_produce_quality.py` (8 tests) verifies `401` auth rejection, cross-user lot & document isolation (`404`), client `evidence_status="INDEPENDENTLY_VERIFIED"` spoofing rejection, edit-triggered verification reset vs `is_public` preservation, PII/GPS/filename omission on public pages, valid ISO SVG QR XML generation, SQLite-to-target schema migration + PostgreSQL DDL compilation, trilingual translation coverage, and Vercel preview CORS regex matching. Remaining suites (`test_comprehensive_50_eval.py`, `test_crop_aware_routing.py`, `test_privacy_and_paths.py`, `test_weather_sources.py`, `test_database_config.py`, `test_ml_pipeline.py`, `test_rag_pipeline.py`, `test_auth_and_isolation.py`, `test_agricultural_datasets.py`) verify core platform invariants.

---

## IX. Discussion

Our implementation and internal evaluation highlight three lessons relevant to agricultural AI deployments:
1. **Transparency Outweighs Complex Opacity for Produce Lots:** Replacing an uncalibrated visual or ML "freshness score" with deterministic, clause-linked AGMARK/Codex checklists makes every indicative tier auditable by both farmer and buyer. More critically, enforcing evidence transitions (`SELF_REPORTED` vs `DOCUMENT_SUPPORTED` vs `INDEPENDENTLY_VERIFIED`) and resetting verification on edits directly addresses post-harvest spoofing without requiring speculative blockchain overhead.
2. **Modest Text-Only Disease Precision Requires Decision Support, Not Autonomy:** Top-1 accuracy of `60.0%` on short unseen symptom clauses confirms that classical symptom-text models must never act as autonomous diagnostic or chemical-prescribing agents. Presenting Top-3 differential matches alongside ICAR/SAU cultural controls and explicit KVK escalation keeps decision authority with growers and local extension staff.
3. **Regional Benchmarks Mask Local Agronomic Complexity:** While `0.9932` crop accuracy looks promising on `crop_recommendation.csv`, the benchmark excludes Karnataka staples like `ragi` and assumes clean laboratory NPK inputs. Bridging software readiness to real-world impact requires the planned Phase 3 field study.

---

## X. Limitations, Privacy, Ethics, and Threats to Validity

### A. System Limitations and Explicit Non-Claims
FarmBridge AI currently **does not** provide: (1) photo-based disease diagnosis or image-based produce freshness grading; (2) pesticide-residue, heavy-metal, or microbial testing; (3) FSSAI food-safety or statutory AGMARK Packer certification; (4) cryptographic proof of physical lot authenticity via QR codes; (5) verified third-party inspector portals (`apply_independent_verification` exists in backend logic without an exposed verifier UI/role system); (6) offline produce-lot creation/sync; or (7) payments, ordering, or logistics. Furthermore, as of `2026-12-26`, the public Vercel demo URL (`https://agri-nexa-mu.vercel.app/`) and Render backend (`https://agri-nexa-backend-akbx.onrender.com`) still host the pre-rename `badf49a` release (`AgriNexa AI`, returning `404` on `/api/v1/market/quality-standards`), pending user Git push / Render deployment.

### B. Privacy, Threat Model, and Ethics
- **LLM Data Leakage:** Disabled by default (`allow_external_llm=false`); external Groq calls occur only upon explicit user toggle.
- **Public Traceability PII Exposure:** `PublicProduceLotResponse` strips `user_id`, contact identifiers, private names, village names, coordinates, and supporting document filenames, restricting public origin to district and state.
- **Planned Human-Subjects Ethics:** Future field studies (`Section VII-B`) require institutional ethics/IRB review, trilingual informed consent (`kn`/`en`/`hi`) explaining advisory-only boundaries, voluntary withdrawal, and exclusion of Aadhaar/financial data or precise home GPS from research datasets.

### C. Threats to Validity
- **Internal Validity:** The disease classifier uses rule-generated non-overlapping clause splits (`201/60`) rather than field-collected farmer transcripts, and the production `.joblib` artifact refits on all 261 views; yield evaluation relies on an `n=18` holdout with a wide 95% $R^2$ CI (`[0.3559, 0.7791]`).
- **Construct Validity:** Automated RAG pass rate (`47/50`) measures crop-topic retrieval above `0.22` similarity, not clinical diagnostic utility or farmer comprehension.
- **External Validity:** Static APY (`88` rows), `MarketObservation` (`8` rows), and `crop_recommendation.csv` (`22` crops) do not represent seasonal variance across all Indian agroclimatic zones, and live usability on low-bandwidth smartphones remains unmeasured.

---

## XI. Conclusion and Future Work

FarmBridge AI demonstrates an end-to-end, multilingual (`Kannada`, `English`, `Hindi`) agricultural decision-support platform unifying deterministic district QA, crop-aware dense RAG with opt-in LLM boundaries, three reproducible classical ML baselines, provenance-separated weather feeds, and an AGMARK/Codex-referenced **Produce Quality & Trust** workflow. Across verified internal suites (`73/73` backend tests, `tsc --noEmit`, `benchmark_summary.json`), the architecture enforces privacy, user isolation, and anti-spoofing guarantees while transparently exposing model error bounds (`60.0%` disease text top-1, `0.7550` yield $R^2$, `47/50` RAG pass rate).

In accordance with the 2026–2028 roadmap (`docs/IEEE_2026_2028_ROADMAP.md`), planned future work covers: (1) expanding `crop_detector.py` regional Kannada/Hindi lexicons (resolving the Capsicum/Red Gram/Pumpkin misses), adding SHA-256 lot-snapshot digests, append-only edit logs, offline lot queueing, and role-gated DMI/KVK verifier workflows; (2) executing the IRB-approved Karnataka farmer, buyer, and agronomist usability and comprehension study; and (3) considering visual disease or post-harvest grading models **only** after securing rights-cleared, India-specific field datasets with prospective validation.

---

## References

[1] G. N. Shwetha and G. J. Bhat, "Evaluating Machine Learning Models for Crop Recommendation with Optimal Nutrient Deviation Features," in *Proc. 2024 First International Conference on Data, Computation and Communication (ICDCC)*, 2024, doi: `10.1109/ICDCC62744.2024.10961764`.

[2] J. Avanija, K. Ambati, L. Naraganti, S. S. Derangula, and T. Nashina, "Crop Recommendation System using Antlion Optimization and Decision Tree Algorithm," in *Proc. 2024 3rd International Conference on Applied Artificial Intelligence and Computing (ICAAIC)*, 2024, doi: `10.1109/ICAAIC60222.2024.10575152`.

[3] S. R. Bogireddy and H. Murari, "Enhancing Crop Yield Prediction through Random Forest Classifier: A Comprehensive Approach," in *Proc. 2024 5th International Conference on Smart Electronics and Communication (ICOSEC)*, 2024, doi: `10.1109/ICOSEC61587.2024.10722249`.

[4] M. R. Ameen, A. Islam, F. Aktar, and M. S. Rafat, "KrishokBondhu: A Retrieval-Augmented Voice-Based Agricultural Advisory Call Center for Bengali Farmers," *arXiv preprint arXiv:2510.18355*, Oct. 2025. Available: https://arxiv.org/abs/2510.18355

[5] D. J. Samuel, I. Skarga-Bandurova, D. Sikolia, and M. Awais, "AgroLLM: Connecting Farmers and Agricultural Practices through Large Language Models for Enhanced Knowledge Transfer and Practical Application," *arXiv preprint arXiv:2503.04788*, Feb. 2025. Available: https://arxiv.org/abs/2503.04788

[6] A. Vijayvargia, A. Nagpal, K. Pundalik, A. Savarkar, S. Gautam, P. Singh, R. Saluja, and G. Ramakrishnan, "Intent Aware Context Retrieval for Multi-Turn Agricultural Question Answering," *arXiv preprint arXiv:2508.03719*, Jul. 2025. Available: https://arxiv.org/abs/2508.03719

[7] M. Fanuel, M. N. Mahmoud, C. C. Marshal, V. Lakhotia, B. Dari, K. Roy, and S. Zhang, "AgriRegion: Region-Aware Retrieval for High-Fidelity Agricultural Advice," *arXiv preprint arXiv:2512.10114*, Dec. 2025. Available: https://arxiv.org/abs/2512.10114

[8] M. Balpande, K. Mahajan, J. Bhandarkar, G. Borse, and S. Badjate, "AI Powered Agriculture Optimization Chatbot Using RAG and GenAI," in *Proc. 2024 IEEE Silchar Subsection Conference (SILCON 2024)*, 2024, doi: `10.1109/SILCON63976.2024.10910462`.

[9] P. D. Singh, J. Sharma, P. Kumar, S. Srinivasan, and S. K. Masakapalli, "Mapping of on-field soil nutrient variabilities as a guiding force for smart farming: a case study from FarmerZone sentinel-1 from three potato agroecological zones of India," *Environmental Monitoring and Assessment*, 2024, doi: `10.1007/s10661-024-12945-z`.

[10] M. Gohil, J. Patel, R. Datt, R. Gupta, and S. Tanwar, "Multilingual Agricultural Advisory System Using Fine-Tuned LLM-Driven Recommendation Models," in *Proc. 2026 International Conference on Integrated Intelligence and Cognitive Engineering (ICIICE)*, 2026, doi: `10.1109/ICIICE69672.2026.11565506`.

[11] Directorate of Marketing and Inspection (DMI), Ministry of Agriculture & Farmers Welfare, Govt. of India, *Fruits and Vegetables Grading and Marking Rules, 2004* (G.S.R. 220, 2004-06-26; amended through G.S.R. 480(E), 2024). Available: https://dmi.gov.in/GradesStandard.aspx (accessed Dec. 26, 2026).

[12] FAO/WHO Codex Alimentarius Commission, *Codex Standards for Fresh Fruits and Vegetables* (`CXS 184-1993`, `CXS 205-1997`, `CXS 255-2007`, `CXS 293-2008`, `CXS 310-2013`). Available: https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards (accessed Dec. 26, 2026).

[13] Directorate of Marketing and Inspection (DMI) and National Informatics Centre (NIC), *AGMARKNET Agricultural Marketing Information System Portal*. Available: https://agmarknet.gov.in/ (accessed Dec. 26, 2026).

[14] Food Safety and Standards Authority of India (FSSAI), *Food Safety and Standards Act, 2006 and Regulations*. Available: https://fssai.gov.in/ (accessed Dec. 26, 2026).

[15] Indian Council of Agricultural Research (ICAR), *ICAR Institutes and State Agricultural University Extension Publications*. Available: https://icar.gov.in/ (accessed Dec. 26, 2026).

[16] ICFA / Harvestify Benchmark Dataset (`crop_recommendation.csv`, CC0; `fertilizer_reference.csv`, MIT). Local repository path: `backend/data/ml_datasets/DATASET_SOURCES.md`.

[17] Ministry of Agriculture & Farmers Welfare, Govt. of India, *Unified Portal for Agricultural Statistics (UPAg) and DES APY Estimates*. Available: https://upag.gov.in/ (accessed Dec. 26, 2026).

[18] Department of Agriculture & Farmers Welfare, Govt. of India, *Soil Health Card Portal*. Available: https://soilhealth.dac.gov.in/ (accessed Dec. 26, 2026).

[19] Open-Meteo, *Open-Meteo Free Weather Forecast API (`CC BY 4.0`)*. Available: https://open-meteo.com/ (accessed Dec. 26, 2026).

[20] NASA Langley Research Center, *NASA POWER Project — Agroclimatology Daily Observations*. Available: https://power.larc.nasa.gov/ (accessed Dec. 26, 2026).

[21] Small Farmers' Agribusiness Consortium (SFAC), MoA&FW, *National Agriculture Market (e-NAM)*. Available: https://enam.gov.in/ (accessed Dec. 26, 2026).

[22] National Horticulture Board (NHB), MoA&FW, *NHB Horticulture Portal*. Available: https://nhb.gov.in/ (accessed Dec. 26, 2026).

[23] Agricultural and Processed Food Products Export Development Authority (APEDA), *APEDA Standards and Traceability Portals*. Available: https://apeda.gov.in/ (accessed Dec. 26, 2026).

---

## Source-Verification Table

| Source / Reference | URL / DOI | What It Supports in Paper | Verification Status (`2026-12-26`) |
| :--- | :--- | :--- | :--- |
| Shwetha & Bhat (2024) `[1]` | `10.1109/ICDCC62744.2024.10961764` | Nutrient-deviation crop ML comparison | Verified via Crossref API |
| Avanija et al. (2024) `[2]` | `10.1109/ICAAIC60222.2024.10575152` | Crop recommendation optimization comparison | Verified via Crossref API |
| Bogireddy & Murari (2024) `[3]` | `10.1109/ICOSEC61587.2024.10722249` | RF yield estimation comparison | Verified via Crossref API |
| Ameen et al. (2025) `[4]` | `https://arxiv.org/abs/2510.18355` | Bengali voice agricultural RAG comparison | Verified via arXiv API (`2510.18355v2`) |
| Samuel et al. (2025) `[5]` | `https://arxiv.org/abs/2503.04788` | Domain LLM agricultural RAG comparison | Verified via arXiv API (`2503.04788v1`) |
| Vijayvargia et al. (2025) `[6]` | `https://arxiv.org/abs/2508.03719` | Multi-turn intent-aware agri QA comparison | Verified via arXiv API (`2508.03719v1`) |
| Fanuel et al. (2025) `[7]` | `https://arxiv.org/abs/2512.10114` | Region-aware agricultural RAG comparison | Verified via arXiv API (`2512.10114v1`) |
| Balpande et al. (2024) `[8]` | `10.1109/SILCON63976.2024.10910462` | Agricultural RAG/GenAI chatbot comparison | Verified via Crossref API |
| Singh et al. (2024) `[9]` | `10.1007/s10661-024-12945-z` | Indian field soil nutrient variability context | Verified via Crossref API |
| Gohil et al. (2026) `[10]` | `10.1109/ICIICE69672.2026.11565506` | Multilingual LLM advisory comparison | Verified via Crossref API |
| DMI / AGMARK `[11]` | `https://dmi.gov.in/` & `/GradesStandard.aspx` | 6 produce grading schedules (`produce_quality_service.py`) | HTTP `200` verified live |
| FAO/WHO Codex `[12]` | `https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards` | `CXS 184/205/255/293/310` & `CC BY-NC-SA 3.0 IGO` | HTTP `200` verified live |
| AGMARKNET, e-NAM, SHC, UPAg, NHB, APEDA, ICAR, FSSAI, NASA POWER, Open-Meteo `[13]–[23]` | Official `.gov.in`, `.nasa.gov`, `.com` URLs above | Datasets, weather feeds, traceability design & non-claims | HTTP `200` verified live on all 11 portals |
| Demo URL | `https://agri-nexa-mu.vercel.app/` | Current demo deployment status disclosure | HTTP `200` verified live (serves earlier `badf49a` build) |

---

## Author Pre-Submission Checklist

- [ ] **`[AUTHOR TO PROVIDE]` Identity & Metadata:** Add student author(s), faculty supervisor(s), institution/department names, email addresses, and funding acknowledgments.
- [ ] **Missing Empirical Field Evidence:** Execute the proposed Phase 3 study (`Section VII-B`: `20–30` farmers, `15–20` buyers, `3–5` KVK agronomists) before submitting to a journal (`IEEE Access`) or full-paper conference track requiring user validation.
- [ ] **Institutional Ethics / IRB Approval:** Obtain formal IRB/ethics clearance and finalize the localized (`kn`/`en`/`hi`) informed consent form prior to any farmer/buyer testing.
- [ ] **Deployment Synchronization:** Push local FarmBridge AI commits to GitHub / Render / Vercel so `https://agri-nexa-mu.vercel.app/` matches the manuscript before public reviewer inspection (or anonymize links if submitting to a double-blind conference).
- [ ] **Venue Selection & IEEE Formatting:** Pick one active CFP from `docs/IEEE_VENUE_RESEARCH.md` (verify double-blind vs single-blind rules, page limit—typically 4–6 pages for IEEE conferences via `IEEEtran.cls` or <20 pages for `IEEE Access` via `ieeeaccess.cls`), convert Markdown/Mermaid architecture figure to vector PDF/EPS, and run iThenticate/CrossCheck similarity check prior to upload.
