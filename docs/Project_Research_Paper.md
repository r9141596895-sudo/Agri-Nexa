# FarmBridge AI: A Multilingual, Evidence-Grounded Agricultural Decision-Support and Produce Quality Transparency Platform

**Document Type:** Comprehensive Academic Project Research Paper (Draft for Faculty Review)  
**Project Repository:** FarmBridge AI (`AgyNexa` workspace)  
**Date:** December 26, 2026  
**Authors:** `[Author Name(s) — Student Researcher(s)]`, `[Faculty Guide Name(s)]`  
**Institution:** `[Department and Institution Name]`

---

## Abstract

Smallholder farmers across India face persistent digital barriers when seeking timely, trustworthy agricultural guidance and fair post-harvest market representation. Existing digital agricultural tools often exclude non-English speakers, rely on unconstrained generative language models prone to fabricating unverified chemical dosages, break down under intermittent rural connectivity, or confuse regional wholesale price averages with individual produce lot quality. This research presents **FarmBridge AI**, a multilingual (`Kannada`, `English`, and `Hindi`), evidence-grounded agricultural decision-support platform implemented with React, TypeScript, Vite, FastAPI, SQLAlchemy, and scikit-learn. Rather than asserting novel machine-learning architectures or claiming automated food certification, the platform contributes a cohesive, verifiable software engineering architecture combining four implemented subsystems: (1) a deterministic 12-capability district agricultural question-answering engine and crop-aware dense Retrieval-Augmented Generation (RAG) pipeline grounded in Indian Council of Agricultural Research (ICAR), State Agricultural University (SAU), and Directorate of Economics and Statistics (DES) records, keeping external cloud LLM calls (`Groq`) strictly opt-in (`allow_external_llm=false` by default); (2) three reproducible classical machine-learning baselines for soil-climate crop recommendation, **symptom-text** crop disease classification, and district yield estimation; (3) provenance-separated agro-meteorological feeds distinguishing `Open-Meteo` weather forecasts from lagged `NASA POWER` daily observations; and (4) an integrated **Produce Quality & Trust** module grounded in Directorate of Marketing and Inspection (DMI) AGMARK Rules (2004, amended 2024) and FAO/WHO Codex Alimentarius standards that enforces `SELF_REPORTED`, `DOCUMENT_SUPPORTED`, and `INDEPENDENTLY_VERIFIED` evidence labels on the server while providing privacy-redacted QR-linked public lot views. Reproducible internal evaluations demonstrate `0.9932` crop recommendation accuracy (`n=440` held-out samples), `0.6000` top-1 and `0.9167` top-3 symptom-text disease accuracy (`n=60` held-out clauses), `0.7550` $R^2$ (`MAE = 3,914.08 kg/ha`, `n=18`) on district yield regression, `47/50` (`94.0%`) on a curated trilingual RAG benchmark, and `73/73` passing automated backend tests. All reported metrics represent reproducible internal software benchmarks; prospective farmer usability studies, independent field grading trials, and clinical agronomic audits remain planned future work.

**Keywords:** Agricultural decision support; multilingual information systems; retrieval-augmented generation; produce traceability; AGMARK grading standards; offline-first web applications; classical machine learning; FarmBridge AI.

---

## 1. Introduction

Agricultural productivity and farm-gate price realization in smallholder economies depend heavily on timely access to accurate, locally contextualized technical knowledge. In regions such as Karnataka, farmers navigate diverse agroclimatic zones, varied soil nutrient profiles, localized crop pests and diseases, complex central and state subsidy schemes, and volatile wholesale Agricultural Produce Market Committee (APMC) markets. Although Indian research institutions—including the Indian Council of Agricultural Research (ICAR), State Agricultural Universities (SAUs), the Directorate of Economics and Statistics (DES), and the Directorate of Marketing and Inspection (DMI)—publish extensive authoritative guidance, this information remains fragmented across static PDFs, English-centric portals, and disconnected databases.

Simultaneously, generic generative artificial intelligence (AI) chatbots have lowered the barrier to conversational question answering, yet unconstrained large language models (LLMs) introduce severe operational risks in agriculture. Without strict retrieval grounding and domain boundaries, generative chatbots can invent unsupported pesticide concentrations, confuse regionally similar crops, or omit essential warnings to consult local Krishi Vigyan Kendras (KVKs). At the post-harvest stage, farmers and small aggregators also lack structured, accessible ways to document produce lot attributes—harvest date, variety, approximate origin, and physical grading criteria—without exposing private household details or misrepresenting self-reported claims as third-party food-safety certification.

**FarmBridge AI** was engineered to address these challenges within a unified, accessible web platform tailored to Kannada (`kn`), English (`en`), and Hindi (`hi`) users. The platform integrates nine interactive modules inside a responsive single-page application (SPA): conversational advisory (`ChatView`), farmer profile management (`ProfileView`), soil-climate crop intelligence (`CropsView`), profitability and break-even accounting (`CalculatorView`), rule-based government scheme eligibility (`SchemesView`), AGMARKNET market prices paired with Produce Quality & Trust (`MarketView` and `PublicLotView`), planting task scheduling (`CalendarView`), Soil Health Card (SHC) document parsing (`DocumentView`), and a verified directory of KVKs, soil laboratories, and mandis (`NearbyView`). Every module adheres to strict provenance, authentication, and scientific-honesty invariants verified directly in the project codebase.

---

## 2. Background and Motivation

Designing decision-support software for rural and semi-urban growers requires addressing four structural realities documented across Indian agricultural informatics:

1. **Linguistic Diversity and Voice Accessibility:** A large proportion of smallholder growers prefer native scripts and spoken interaction over typed English forms. Providing synchronized Kannada, English, and Hindi interfaces—alongside optional browser-native Web Speech recognition and synthesis—reduces literacy friction without forcing external cloud transcription dependencies.
2. **Evidence Provenance Over Black-Box Outputs:** Farmers and extension workers need to know *why* a crop is recommended, *which* ICAR handbook backs a disease control practice, and *whether* a weather indicator represents a forecast or a lagged historical satellite estimate. Mixing unverified generative text or synthetic fallback numbers destroys trust during critical sowing and spraying windows.
3. **Intermittent Rural Connectivity:** Rural mobile networks frequently drop during field use. Local browser caching via `IndexedDB` enables offline persistence of conversation histories, queued farmer questions for automatic synchronization on reconnection, and time-bounded (6-hour) weather cache notices without mislabeling stale readings as live measurements.
4. **Post-Harvest Information Asymmetry:** When horticultural produce (such as tomato, onion, mango, banana, pomegranate, or table grapes) moves from farm gate to buyers, regional AGMARKNET modal prices reflect historical wholesale averages rather than the physical condition of an individual harvest lot. Anchoring farmer observations to deterministic AGMARK and Codex Alimentarius schedules—while keeping `SELF_REPORTED`, `DOCUMENT_SUPPORTED`, and `INDEPENDENTLY_VERIFIED` evidence strictly separated on the server—helps structure lot transparency while explicitly preventing false claims of certification or food safety.

---

## 3. Problem Statement

Existing agricultural software prototypes commonly address isolated sub-problems—such as offline crop notebooks, single-turn LLM wrappers, or standalone tabular ML models—leaving critical gaps in reliability, data governance, and post-harvest transparency. Specifically, smallholder agricultural decision support lacks an integrated platform that simultaneously resolves:

1. **Unsafe Generative Hallucination:** How to deliver multilingual conversational guidance grounded in verified ICAR/SAU manuals and structured DES/NBSS&LUP district statistics while ensuring external cloud LLMs remain strictly opt-in and never guess chemical dosages.
2. **Opaque Machine-Learning Inference Boundaries:** How to deploy reproducible classical ML baselines for crop selection, symptom-text disease screening, and district yield estimation while communicating confidence limits, nutrient gaps, error bounds, and the clear absence of photo-based pathology or freshness inference.
3. **Temporal Data Conflation:** How to combine live weather forecasts (`Open-Meteo`) with lagged agroclimatology observations (`NASA POWER`) and historical market snapshots (`AGMARKNET`) without hiding data lag, missing values, or provider unavailability.
4. **Unverified Post-Harvest Lot Claims and Privacy Leakage:** How to allow farmers to register and share commodity-graded produce lots via QR codes while enforcing ownership isolation, invalidating prior third-party verification if claims are edited, redacting private personal data and precise GPS coordinates from public links, and explicitly disclaiming food-safety or statutory certification.

---

## 4. Objectives of the Proposed System

The primary objectives of **FarmBridge AI** are defined as follows:

1. **Multilingual Decision Support (`kn` / `en` / `hi`):** Build a responsive React + TypeScript interface supporting seamless switching among Kannada, English, and Hindi across advisory chat, crop guides, calculators, market context, and public lot share views.
2. **Hybrid Deterministic QA and Grounded RAG:** Implement a structured district agricultural QA service (covering crop area, production, yield, released cultivars, and district soil fertility) backed by a crop-aware, 384-dimensional cross-lingual vector RAG engine (`175` chunks across `6` verified sources) with an opt-in cloud LLM boundary (`allow_external_llm=false` default).
3. **Reproducible Classical ML Baselines:** Train, cross-validate, benchmark, and serve three lightweight scikit-learn pipelines (`RandomForestClassifier` for crops, `Word+Char TF-IDF + LogisticRegression` for symptom-text diseases, and log-target `Ridge` for district yield) with zero runtime retraining overhead.
4. **Source-Traceable Produce Quality & Trust:** Implement deterministic, commodity-specific grading checklists aligned with DMI/AGMARK (2004, amended 2024) and FAO/WHO Codex standards for six major horticultural crops, alongside server-enforced evidence states, edit invalidation, ISO QR SVG generation, and privacy-safe public pages (`/?lot=<share_token>`).
5. **Resilient Dual-Backend Persistence and Offline Caching:** Support both zero-setup local SQLite and cloud-hosted Neon PostgreSQL through idempotent additive migrations (`ensure_schema_migrations`), paired with client-side `IndexedDB` caching and offline question queueing.
6. **Transparent Verification and Reproducible Evaluation:** Validate core invariants—including authentication, user isolation, anti-spoofing, public privacy, CORS policy, weather error handling, and 50-case retrieval safety—via automated `pytest` suites and a reproducible benchmark script.

---

## 5. Literature Review

Recent scholarly research in agricultural informatics focuses on three intersecting directions: tabular machine learning for crop and yield prediction, retrieval-augmented multilingual advisory assistants, and localized soil-climate decision frameworks.

### 5.1 Tabular Machine Learning for Crop and Yield Recommendation
Shwetha and Bhat [1] compared supervised classifiers for crop recommendation enhanced with engineered nutrient-deviation features, demonstrating that combining NPK ratios and environmental thresholds improves ensemble discrimination on curated soil-climate data. Avanija et al. [2] explored Antlion Optimization paired with decision trees to streamline crop selection workflows. For production estimation, Bogireddy and Murari [3] applied Random Forest regression/classification pipelines over historical yield attributes. While these studies confirm strong predictive performance on benchmark datasets, standalone ML models typically lack local-language explanations, nutrient-gap advice tied to Soil Health Cards, and explicit error disclosure across crops of vastly differing biomass scales.

### 5.2 Retrieval-Augmented and Multilingual Agricultural Assistants
Several 2024–2026 research works address LLM hallucination in agriculture through domain retrieval. Ameen et al. [4] introduced *KrishokBondhu*, a Bengali voice-based agricultural advisory system combining RAG with call-center workflows for low-literacy accessibility. Samuel et al. [5] proposed *AgroLLM* to ground large language model outputs in agricultural extension knowledge. Vijayvargia et al. [6] developed intent-aware context retrieval for multi-turn English/Hindi agricultural question answering, improving topic continuity across follow-up queries. Fanuel et al. [7] presented *AgriRegion*, demonstrating that filtering retrieved documents by regional relevance reduces mismatched farming recommendations. Balpande et al. [8] built an optimization-oriented RAG agricultural chatbot, while Gohil et al. [10] evaluated fine-tuned multilingual LLM recommendation pipelines. Collectively, these systems establish that retrieval grounding improves factual alignment; however, most remain tightly coupled to cloud LLM APIs and do not integrate deterministic tabular QA or post-harvest produce quality tracking.

### 5.3 Soil Intelligence and Comparative Synthesis
Singh et al. [9] investigated on-field soil nutrient variability mapping under the *FarmerZone* framework across Indian potato agroecological zones, underscoring the gap between coarse regional benchmarks and localized farm conditions. Table 1 summarizes how representative prior systems compare with **FarmBridge AI**.

| Study / Platform | Supported Languages & Offline Mode | Retrieval & Advisory Grounding | Classical ML & Soil Integration | Post-Harvest Produce Quality & Privacy | Cloud LLM Privacy Default |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Shwetha & Bhat (2024) [1] | English notebook / None | None | Tabular crop classifiers with nutrient deviations | None | N/A |
| Avanija et al. (2024) [2] | English notebook / None | None | Optimization + decision tree crop model | None | N/A |
| Bogireddy & Murari (2024) [3] | English notebook / None | None | Random Forest yield estimation | None | N/A |
| Ameen et al. (2025) [4] | Bengali (Voice + RAG) | Extension RAG call center | None | None | Cloud-coupled |
| Vijayvargia et al. (2025) [6] | English / Hindi RAG | Multi-turn intent-aware retrieval | None | None | Cloud LLM |
| Fanuel et al. (2025) [7] | English RAG | Region-aware passage filtering | None | None | Cloud LLM |
| Gohil et al. (2026) [10] | Multilingual LLM | Fine-tuned LLM advisory | Crop recommendation prompts | None | Cloud LLM |
| **FarmBridge AI (This Project)** | **Kannada, English, Hindi + IndexedDB queue/cache** | **Crop-aware dense RAG (175 chunks) + 12-cap deterministic QA** | **3 scikit-learn pipelines (Crop RF, Symptom-Text Disease, Yield Ridge) + SHC parser** | **AGMARK/Codex deterministic lot grading, anti-spoofing, PII-safe QR** | **Strict Opt-In (`allow_external_llm=false`)** |

---

## 6. Existing System

In current practice, smallholder farmers and rural advisory centers rely on a fragmented combination of government portals, conventional extension desks, generic mobile apps, and informal market channels:

1. **Siloed Institutional Portals:** Official datasets reside in separate portals—`agmarknet.gov.in` for daily mandi arrivals and prices, `soilhealth.dac.gov.in` for Soil Health Cards, `upag.gov.in` for crop statistics, `dmi.gov.in` for AGMARK statutory rules, and `icar.gov.in` for extension bulletins. Navigating multiple sites in English is impractical for day-to-day farm decisions.
2. **Conventional Generative Chatbots:** General-purpose AI chat interfaces accept farmer questions in natural language but lack curated regional ICAR indexing, deterministic SQL verification, or strict refusal mechanisms when asked about unsupported crops or chemical dosages.
3. **Manual Paper-Based Market Trading:** Fresh fruits and vegetables are commonly aggregated and sold based on informal visual negotiation, handwritten lot slips, and regional wholesale averages, with no standardized digital record linking farmer observations to published AGMARK or Codex criteria.

---

## 7. Limitations of Existing System

An analysis of existing agricultural workflows highlights five critical deficiencies:

1. **Language and Accessibility Barriers:** Most structured statistics, scheme guidelines, and grading manuals are published in English or dense bureaucratic PDFs, limiting direct farmer comprehension in Kannada- and Hindi-speaking regions.
2. **Unverified AI Outputs and Lack of Escalation:** Generic LLM tools frequently mix accurate practices with plausible-sounding hallucinations and rarely enforce a deterministic fallback to local KVK extension specialists when verified records are absent.
3. **Lack of End-to-End Provenance and Error Transparency:** Existing ML prototypes rarely expose held-out test metrics, failure modes, or input data boundaries (such as symptom-text-only disease scope vs. imagery), risking overreliance by users.
4. **Conflation of Weather/Market Context with Field Ground Truth:** Displaying historical mandi prices without explicit disclaimers can mislead buyers into treating regional price tiers as lot quality proof; similarly, displaying lagged satellite observations alongside forecasts without timestamps misrepresents current weather.
5. **Privacy and Verification Spoofing Risks:** Sharing farm records publicly without server-side field redaction risks exposing farmer phone numbers, home villages, and exact GPS coordinates, while client-modifiable status fields would permit unverified claims to appear certified.

---

## 8. Proposed System

**FarmBridge AI** is a full-stack, multilingual agricultural decision-support and produce-traceability platform designed around **provenance transparency**, **privacy by default**, and **reproducible baseline intelligence**. The platform operates across nine integrated user modules plus a standalone unauthenticated public lot route (`/?lot=<share_token>`):

1. **Multilingual Advisory Chat (`ChatView`):** Combines deterministic 12-capability district QA, crop-aware dense RAG over ICAR/SAU chunks, farmer profile context, browser Web Speech voice input/output, `IndexedDB` offline question queueing, and strictly opt-in `Groq` LLM synthesis.
2. **Farmer Profile & Geolocation (`ProfileView` & `MapLocationPicker`):** Stores land area, soil properties, irrigation source, seasonal crops, and optional district/taluk/map coordinates isolated per authenticated user.
3. **Crop Intelligence & ML Workbench (`CropsView`):** Surfaces DES district production rankings, ICAR/SAU released cultivars with evidence categories, ICAR–NBSS&LUP district soil fertility profiles, and real-time inference from the Crop Recommender, Symptom-Text Disease Screener, and District Yield Estimator.
4. **Deterministic Financial Calculator (`CalculatorView`):** Computes exact input costs across 11 expense categories, baseline net return, break-even price/yield, and Conservative / Expected / Optimistic market scenarios.
5. **Scheme Eligibility Engine (`SchemesView`):** Evaluates farmer profile attributes against stored mandatory and optional rules for central and Karnataka schemes (`PM-KISAN`, `PMFBY`, `SHC`, `PMKSY`, Karnataka `FID`, etc.) with transparent `SATISFIED` / `NOT_SATISFIED` / `UNKNOWN` explanations.
6. **Market Context & Produce Quality & Trust (`MarketView`, `ProduceQualityPanel`, `PublicLotView`):** Displays AGMARKNET/Karnataka APMC mandi observations alongside an integrated Produce Lot registry supporting create, edit, visibility toggle, delete, owner-authorized document linking, AGMARK/Codex criterion evaluation, server-side evidence states, and ISO QR SVG share pages.
7. **Agronomic Crop Calendar (`CalendarView`):** Generates planting-date-offset crop management schedules with task status tracking.
8. **Soil Health Card & Document Analyzer (`DocumentView`):** Validates format/size (`<= 10 MB`), extracts Soil Health Card NPK/pH parameters from PDF/text/CSV/JSON files, and chains directly into ML crop recommendations without fabricating data on arbitrary photos.
9. **Verified Agricultural Directory (`NearbyView`) & Provenance-Separated Weather (`WeatherWidget`):** Lists regional KVKs, labs, and APMC centers, and separates `Open-Meteo` forecasts (with 6-hour `IndexedDB` cache) from on-demand lagged `NASA POWER` daily agroclimate readings.

---

## 9. System Architecture

FarmBridge AI employs a three-tier client–application–persistence architecture designed to keep deterministic and baseline ML workloads executable locally on the application server while gating optional external APIs. Figure 1 illustrates the implemented component topology.

```
[FIGURE 1 VECTOR DIAGRAM INSERTED IN PDF: System Architecture of FarmBridge AI]
```

*Figure 1. Implemented three-tier architecture of FarmBridge AI, separating browser IndexedDB caching, FastAPI JWT/CORS boundaries, local deterministic/ML/RAG engines, optional opt-in Groq LLM invocation, and dual SQLite/Neon PostgreSQL persistence.*

### 9.1 Presentation Tier (Browser Client)
Built with React 18, TypeScript, Vite, Tailwind CSS, and `idb`, the frontend manages JWT session tokens in `localStorage`, language state (`kn`/`en`/`hi`), `navigator.onLine` connectivity listeners, and `IndexedDB` (`krishi_mitra_offline_db`) stores (`conversations`, `queued_questions`, `cached_cache`). When the URL query parameter `?lot=<share_token>` is present, `App.tsx` renders `PublicLotView` directly without requiring farmer authentication.

### 9.2 Application Tier (FastAPI Backend)
A modular FastAPI application (`backend/app/main.py` and `backend/app/api/v1/router.py`) initializes database migrations, dataset/knowledge seeding, and pre-trained `.joblib` ML artifacts cleanly inside an asynchronous `lifespan` hook. `CORSMiddleware` restricts cross-origin requests to explicit configured origins plus verified Vercel preview subdomains (`^https://agri-nexa[a-z0-9-]*\.vercel\.app$`). Authenticated endpoints enforce JWT token validation via `get_current_user_required` and strict `user_id` record filtering.

### 9.3 Persistence Tier (SQLite & Neon PostgreSQL)
SQLAlchemy ORM (`25` relational tables declared in `models.py`) connects either to a local SQLite database (`krishi_mitra.db`) for zero-dependency execution or to managed Neon PostgreSQL with `pool_pre_ping=True`, `pool_recycle=300`, and `sslmode=require`. Idempotent startup migrations (`ensure_schema_migrations`) and a non-destructive copy utility (`migrate_sqlite_to_neon.py`) add tables and columns without dropping existing data.

---

## 10. Methodology

The end-to-end operational methodology of FarmBridge AI encompasses user workflows, data flow governance, and hybrid AI safety routing, detailed in Figures 2–4.

### 10.1 Overall Project Workflow
Figure 2 summarizes the primary user journeys across the platform, separating authenticated farmer decision workflows from unauthenticated buyer/public lot inspection.

```
[FIGURE 2 VECTOR DIAGRAM INSERTED IN PDF: Overall Project Workflow]
```

*Figure 2. Overall operational workflow of FarmBridge AI across authenticated farmer modules (Advisory Chat, ML & Soil Analysis, Produce Quality & Trust Lot Creation) and public QR share verification.*

### 10.2 System Data Flow
Figure 3 presents the Level-1 Data Flow Diagram (DFD), showing how farmer queries, document uploads, weather coordinates, and produce lot observations traverse validation layers, relational stores, and external service boundaries without leaking private PII.

```
[FIGURE 3 VECTOR DIAGRAM INSERTED IN PDF: Data Flow Diagram (Level 1)]
```

*Figure 3. Level-1 Data Flow Diagram detailing data transformations across relational tables (`users`, `farmer_profiles`, `knowledge_chunks`, `uploaded_documents`, `produce_lots`, `market_observations`), local ML artifacts, and external feeds.*

### 10.3 Hybrid Advisory and RAG Routing Methodology
To prevent LLM hallucinations while delivering responsive trilingual support, `AIOrchestrator.process_chat()` executes a strict four-tier waterfall (Figure 4):
1. **Tier 1 — Deterministic District QA:** Inspects whether the query targets district crop statistics, released varieties, or soil fertility benchmarks. If matched, `AgriculturalQAService` queries SQL tables directly (explicit district mention overrides farmer profile defaults) and returns cited quantitative answers (`provider="agricultural_qa"`).
2. **Tier 2 — Crop-Aware Cross-Lingual RAG:** `CropDetector` resolves crop intent from Kannada/Hindi/English synonyms (overriding farmer profile crops). `KnowledgeRAGService` embeds the query with `EmbeddingService` (`384`-dim deterministic hashing with cross-lingual concept tokens or optional FastEmbed) and ranks `175` indexed `KnowledgeChunk` passages using cosine similarity + lexical hits + crop alignment boost (`+0.20`) / conflict penalty (`-0.25`).
3. **Tier 3 — Opt-In Cloud LLM Gate:** External `Groq` generation (`llama-3.3-70b-versatile`, `temperature=0.3`) executes **only** when `request.allow_external_llm` is explicitly `True` and `GROQ_API_KEY` is configured.
4. **Tier 4 — Deterministic Grounded Fallback & KVK Escalation:** When external LLMs are disabled or unavailable, the orchestrator returns verified verbatim passages or, if no chunk clears threshold `0.18`, a trilingual refusal advising consultation with the nearest KVK without guessing pesticide dosages.

```
[FIGURE 4 VECTOR DIAGRAM INSERTED IN PDF: Hybrid Advisory & RAG Routing Workflow]
```

*Figure 4. Hybrid advisory decision flow prioritizing deterministic QA and crop-aware RAG before opt-in cloud LLM synthesis or KVK safety escalation.*

---

## 11. Technologies and Tools Used

Table 2 summarizes the exact software stack, libraries, and versions verified in the repository environment (`macOS-27.2.1-arm64`).

| Layer | Technology / Package | Verified Version / Config | Role in FarmBridge AI |
| :--- | :--- | :--- | :--- |
| **Frontend UI** | React + TypeScript + Vite | React `18.3.1`, TypeScript `~5.7.2`, Vite `6.4.5` | Multilingual SPA, typed API services, build bundling |
| **Styling & UI Icons** | Tailwind CSS + `lucide-react` | Tailwind `3.4.16`, `lucide-react 1.16.0` | Responsive mobile-first dashboard & accessible alerts |
| **Offline & Maps** | `idb` + Leaflet | `idb 8.0.2`, `leaflet 1.9.4` | `IndexedDB` local persistence; interactive location picker |
| **Backend Runtime** | Python + FastAPI + Uvicorn | Python `3.12.9`, FastAPI `0.165.0`, Pydantic `2.14.4` | REST API routing, OpenAPI docs, schema validation |
| **Database & ORM** | SQLAlchemy + `psycopg` + SQLite | SQLAlchemy `2.1.9`, PostgreSQL (Neon) / SQLite 3 | 25-table ORM, idempotent schema migrations, SSL pooling |
| **Machine Learning** | `scikit-learn` + `pandas` + `numpy` + `joblib` | `scikit-learn 1.9.1`, `pandas 3.1.2`, `numpy 2.5.5` | Training, cross-validation, serialization & inference of 3 baselines |
| **Documents & QR** | `pypdf` + `Pillow` + `reportlab` + `httpx` | `reportlab 5.1.3`, `httpx 0.29.0` | SHC PDF parsing, ISO/IEC 18004 QR SVG generation, external HTTP |
| **Auth & Security** | `PyJWT` + `bcrypt` | Installed in `backend/.venv` | Password hashing and bearer JWT session isolation |
| **Testing & Scripts** | `pytest` + `START.command` / `STOP.command` | `pytest 9.2.0` (`73` tests) | Automated API, ML, RAG, privacy, migration & CORS tests; macOS launcher |

---

## 12. System Implementation

### 12.1 Database Schema and Safe Migration Pipeline
The ORM layer (`backend/app/models/models.py`) defines 25 tables spanning authentication (`users`, `farmer_profiles`), agricultural knowledge (`crops`, `crop_guides`, `agricultural_sources`, `knowledge_documents`, `knowledge_document_sources`, `knowledge_chunks`), statistical/soil datasets (`district_crop_statistics`, `crop_variety_info`, `district_soil_profiles`, `district_boundary_mappings`, `dataset_import_meta`), market and produce traceability (`market_observations`, `produce_lots`), farm operations (`crop_plans`, `crop_tasks`, `farm_expenses`, `uploaded_documents`, `nearby_services`, `government_schemes`, `scheme_eligibility_rules`, `scheme_eligibility_assessments`), and dialogue history (`conversations`, `conversation_messages`).

On startup, `ensure_schema_migrations(engine)` invokes `Base.metadata.create_all` and inspects `produce_lots` columns via SQLAlchemy `inspect()`, executing additive `ALTER TABLE produce_lots ADD COLUMN ...` statements for any missing columns across both SQLite and PostgreSQL dialects without dropping existing rows.

### 12.2 Produce Quality & Trust Implementation
Implemented across `produce_quality_service.py`, `router.py`, `ProduceQualityPanel.tsx`, and `PublicLotView.tsx`, this subsystem supports six horticultural commodities grounded in statutory DMI/AGMARK Rules (2004, G.S.R. 220; amended through G.S.R. 480(E), 2024) [11] and FAO/WHO Codex standards [12]: `Tomato` (`CXS 293-2008`), `Onion` (Schedule XIX), `Mango` (`CXS 184-1993`), `Banana` (`CXS 205-1997`), `Pomegranate` (Schedule V / `CXS 310-2013`), and `Table Grapes` (Schedule II / `CXS 255-2007`).

1. **Input Validation & Deterministic Grading:** Harvest dates must follow `YYYY-MM-DD`, cannot be in the future, and cannot predate creation by more than 365 days (`validate_harvest_date`). Observed attributes (e.g., equatorial diameter in mm, fruit weight in g, firmness, cracking/defects, sprouting, pest cleanliness) are mapped transparently to criterion-level tiers (`PASS_EXTRA`, `PASS_CLASS_I`, `PASS_CLASS_II`, `BELOW_MINIMUM`, `NOT_PROVIDED`) and an overall indicative grade (`Extra Class`, `Class I`, `Class II`, `Below Minimum Standard`, or `Incomplete`).
2. **Evidence Status & Anti-Spoofing:** Neither `ProduceLotCreate` nor `ProduceLotUpdate` accepts `evidence_status` or `verified_by_*` fields. On creation, lots become `DOCUMENT_SUPPORTED` only if `supporting_document_id` belongs to `current_user.id` (otherwise `404`), and default to `SELF_REPORTED`. Only internal service function `apply_independent_verification()` can assign `INDEPENDENTLY_VERIFIED` with mandatory verifier metadata. If an owner edits any claim (`variety`, `harvest_date`, `quantity_value`, `quantity_unit`, `approximate_origin_*`, `evidence_notes`, `quality_observations`, or `clear_supporting_document`), `update_produce_lot()` automatically clears `verified_by_*` fields and downgrades status to `DOCUMENT_SUPPORTED` or `SELF_REPORTED`, while toggling `is_public` alone preserves verification.
3. **Privacy-Safe Public Share & ISO QR SVG:** Public share endpoints (`/api/v1/market/lots/public/{share_token}` and `/qr.svg`) enforce strict regex validation (`[A-Za-z0-9_-]{8,80}`), conceal private lots (`is_public=False` -> `404`), omit `user_id`, `phone_or_email`, `full_name`, village, exact coordinates, and uploaded filenames (`PublicProduceLotResponse`), generate vector QR SVGs encoding `<origin>/?lot=<share_token>`, and render persistent non-proof disclaimers.

### 12.3 Weather Provenance and Soil Health Document Extraction
`WeatherService` caches `Open-Meteo` current and 3-day forecast responses in memory (`600 s` TTL) with optional `OpenWeatherMap` current-only fallback, returning explicit unavailable states if providers fail rather than fabricated figures. Separately, `/api/v1/weather/nasa-power` queries `NASA POWER` (`T2M`, `T2M_MAX`, `T2M_MIN`, `PRECTOTCORR`, `RH2M`, `WS2M`), strips sentinel `-999` fill values, and reports exact observation date lag. Meanwhile, `DocumentOCRService` enforces a `10 MB` cap and restricted formats (`.pdf`, `.txt`, `.csv`, `.json`, `.png`, `.jpg`, `.jpeg`), extracting Soil Health Card `N/P/K/pH` text from structured/PDF files cleanly while avoiding fabricated soil readings on unsupported raw images.

---

## 13. Algorithms and Models Used

Figure 5 illustrates both the training/inference workflows of the three classical ML models and the deterministic Produce Quality & Trust evidence state machine.

```
[FIGURE 5 VECTOR DIAGRAM INSERTED IN PDF: ML Pipelines & Produce Quality State Machine]
```

*Figure 5. Machine-learning training/inference pipelines (Crop Random Forest, Symptom-Text TF-IDF Logistic Regression, Log-Ridge Yield Estimator) and the server-enforced Produce Quality evidence lifecycle.*

### 13.1 Cross-Lingual Sparse-Dense Vectorizer (`LocalMultilingualVectorizer`)
To ensure retrieval operates deterministically without downloading large transformer checkpoints, `LocalMultilingualVectorizer` projects text into a normalized $\mathbb{R}^{384}$ space. Each input string is tokenized into lowercase word tokens (`w_<token>`), overlapping 3- and 4-character n-grams (`ng_<gram>`), and canonical agricultural concept tokens (`c_<concept>`, weighted `3×`) mapped across Kannada, Hindi, and English stems via `CROSS_LINGUAL_CONCEPTS`. Signed feature hashing (`MD5` digest modulo `384`, sign bit `(h >> 16) & 1`) accumulates feature weights followed by $L_2$ normalization, yielding exact cosine similarity comparisons across scripts.

### 13.2 Soil-Climate Crop Recommender (`crop_recommender.joblib`)
Built on `crop_recommendation.csv` (`2,200` balanced rows across `22` crops, `1,760` stratified train / `440` test), `AgronomicFeatureEngineer` augments the 7 raw attributes $(N, P, K, T, H, \text{pH}, R)$ with 7 domain-engineered covariates:
- $\text{npk\_total} = N + P + K$, and nutrient ratios $N/(P+1)$, $N/(K+1)$, $P/(K+1)$
- Climate stress indices: $\text{temp\_humidity\_index} = (T \cdot H)/100$, $\text{moisture\_aridity\_index} = R / (\max(T, 0) + 10)$
- Acidity/alkalinity deviation: $\text{ph\_neutrality\_dev} = |\text{pH} - 6.8|$

Five-fold stratified cross-validation (`seed=42`) compared `RandomForestClassifier(n_estimators=200)` (`CV macro-F1 = 0.9926 ± 0.0039`), `ExtraTreesClassifier` (`0.9909`), `HistGradientBoostingClassifier` (`0.9875`), and `LogisticRegression` (`0.9742`), selecting `RandomForestClassifier`.

### 13.3 Symptom-Text Disease Screener (`disease_classifier.joblib`)
Crucially, FarmBridge AI's disease classifier is a **symptom-text NLP pipeline**, not an image classifier. From `31` curated ICAR disease entries, `_split_non_overlapping_views()` constructs `201` training text views (disease names, causal organisms, prevention/control text, primary symptom clauses, and translated Kannada/Hindi clauses) and `60` disjoint held-out symptom clauses for evaluation. Text passes through a `FeatureUnion` of sublinear word TF-IDF (`ngram_range=(1, 2)`) and word-boundary character TF-IDF (`char_wb`, `ngram_range=(3, 5)`), feeding `LogisticRegression(class_weight="balanced")`. At inference, detected crop hints apply a `2.5×` multiplicative prior before probability renormalization and Top-3 ranking. After scoring the `201/60` split, `train_models.py` refits the production `.joblib` bundle across all `261` verified text views to preserve complete class coverage. *(A separate guarded image baseline `train_plantdoc_baseline.py` remains unexecuted and gated by `rights_reviewed=False` due to unresolved PlantDoc image copyrights.)*

### 13.4 District Yield Estimator (`yield_estimator.joblib`)
Combining `88` DES APY crop-district-season records (`20` Karnataka districts, `33` crops) with district soil averages (`pH`, organic carbon, available `N, P, K`, electrical conductivity), the pipeline applies `OneHotEncoder(handle_unknown="ignore")` and median/standard scaling, then trains a log-transformed target regressor (`TransformedTargetRegressor` with `log1p`/`expm1`) over a `70/18` split. Five-fold CV selected `Ridge(alpha=1.0)` (`CV R² = 0.5215`) over `RandomForestRegressor` (`CV R² = 0.3974`).

---

## 14. Results and Discussion

### 14.1 Implemented vs. Planned Feature Audit
Table 3 records the verified implementation state of FarmBridge AI modules inspected directly in code as of December 26, 2026.

| Feature / Component | Status in Repository | Verification Basis |
| :--- | :--- | :--- |
| Multilingual UI (`kn` / `en` / `hi`), JWT Auth & User Isolation | **Implemented & Tested** | `translations.ts`, `router.py`, `test_auth_and_isolation.py` |
| 12-Capability District QA & 175-Chunk Crop-Aware RAG | **Implemented & Tested** | `agricultural_qa_service.py`, `knowledge_rag_service.py`, `test_comprehensive_50_eval.py` |
| Three Classical ML Pipelines (Crop, Symptom-Text Disease, Yield) | **Implemented & Tested** | `train_models.py`, `benchmark_evaluation.py`, `test_ml_pipeline.py` |
| Produce Quality & Trust (6 commodities, edit reset, PII-safe QR) | **Implemented & Tested** | `produce_quality_service.py`, `ProduceQualityPanel.tsx`, `test_produce_quality.py` |
| SQLite + Neon PostgreSQL Idempotent Schema Migration | **Implemented & Tested** | `database.py`, `migrate_sqlite_to_neon.py`, live Neon inspection (`25` tables) |
| Weather (`Open-Meteo` vs `NASA POWER`), Schemes, Calculator, Calendar, SHC | **Implemented & Unit-Tested** | `test_weather_sources.py`, `test_scheme_eligibility.py`, `test_profitability.py` |
| Browser Offline `IndexedDB` Sync & Web Speech Voice | **Implemented (Not Field-Evaluated)** | `indexedDB.ts`, `ChatView.tsx`, Vite production build passing |
| Live Vercel/Render Deployment Sync (`badf49a` -> FarmBridge AI) | **Pending External Push/Deploy** | Live demo `https://agri-nexa-mu.vercel.app/` still serves earlier *AgriNexa AI* build |
| Audit Trail, SHA-256 Lot Digests, Verifier Portal, Offline Lot Queue, User Trials | **Planned (Future Work)** | Documented as roadmap in `docs/IEEE_2026_2028_ROADMAP.md` |
| Photo Freshness/Disease AI, Pesticide Testing, FSSAI Certification, Blockchain | **Not Implemented** | Explicitly excluded without rights-cleared data & lab validation |

### 14.2 Reproducible Internal Quantitative Results
Table 4 compiles all verified internal model, retrieval, and rule-engine results traced directly to `backend/ml/artifacts/evaluation_report.json` and `backend/ml/artifacts/benchmark_summary.json` (1,000-resample bootstrap 95% confidence intervals, `seed=42`, and 25-run inference latency after 1 warm-up).

| Subsystem | Dataset & Split | Primary Held-Out Metrics (95% CI) | Calibration & Error Analysis | Naive Baseline | Latency (Median / p95) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Crop Recommender** (`RandomForest`) | `crop_recommendation.csv` (`1,760` train / `440` test; `22` crops) | Accuracy `0.9932` `[0.9864, 1.0000]`; Macro-F1 `0.9932` `[0.9846, 1.0000]` | Log-loss `0.0606`; Brier `0.0185`; `3 / 440` errors | Majority Dummy Acc `0.0455` | `15.11 ms` / `15.38 ms` |
| **Disease Classifier** (*Symptom-Text*; `TF-IDF + LogReg`) | `31` ICAR classes (`201` train / `60` unseen symptom clauses) | Top-1 Acc `0.6000` `[0.4667, 0.7167]`; Top-3 `0.9167`; Macro-F1 `0.5667` | Log-loss `2.3520`; Brier `0.8273`; `24 / 60` Top-1 errors | Majority Dummy Acc `0.0333` | `0.56 ms` / `0.64 ms` |
| **Yield Estimator** (`Log1p Ridge`) | DES APY + Soil (`70` train / `18` test; `20` districts, `33` crops) | $R^2$ `0.7550` `[0.3559, 0.7791]`; MAE `3,914.08 kg/ha` `[738.77, 9,168.22]` | RMSE `10,111.72 kg/ha`; 5-fold CV $R^2$ `0.5215` | Median Dummy $R^2 = -0.0956$, MAE `7,705.56` | `1.60 ms` / `1.80 ms` |
| **Trilingual RAG Suite** (`EVAL_BENCHMARK_50`) | `50` queries (`46` crop disease `kn`/`en`/`hi` + `4` OOD/safety) | `47 / 50` passed (`94.0%`): `43/46` crop, `4/4` OOD/safety | `3` misses (score `< 0.22` or crop mismatch) | Cosine `>= 0.22` + crop filter | `20.77 ms` / `22.49 ms` |
| **Produce Quality Rules** (`6` commodities) | `7` deterministic positive + negative rule checks | `7 / 7` (`100%`) deterministic tier matches | Rule-based evaluation (no ML) | N/A (AGMARK/Codex table) | `< 0.01 ms` / `0.01 ms` |

### 14.3 Error Analysis and Automated Test Verification
Inspecting actual internal failures reveals concrete operational boundaries:
- **Crop Recommender (`3 / 440` errors):** One `blackgram` record misclassified as `maize` (`57.5%` confidence) and two `rice` records misclassified as `jute` (`50.0%` and `71.5%` confidence) in overlapping high-humidity (`80–85%`), high-rainfall (`186–201 mm`) conditions.
- **Disease Classifier (`24 / 60` Top-1 errors):** Short isolated symptom fragments (such as single Kannada clauses for Tomato Early Blight or shared lesion text across Chilli and Tomato) lack whole-plant context, whereas Top-3 ranking (`91.67%`) retains the correct diagnosis in most cases—demonstrating why the system presents differential matches with KVK referral rather than autonomous prescribing.
- **Yield Estimator (`n = 18`):** Absolute error (`MAE = 3,914.08 kg/ha`) is dominated by multi-order crop mass differences (e.g., Mandya `Sugarcane` actual `90,000.0 kg/ha` vs. predicted `49,936.39 kg/ha`; Vijayapura `Grapes` `22,000.0` vs. `8,338.47`).
- **RAG Misses (`3 / 50`):** Query `#9` (`ದಪ್ಪ ಮೆಣಸಿನಕಾಯಿ` — Kannada Capsicum) routed to `Chilli`; Query `#19` (`Pumpkin` powdery mildew) scored `0.2184` (just below `0.22`); Query `#28` (`Red Gram` Fusarium wilt) retrieved `Chickpea`.
- **Full Regression Suite & Frontend Build:** Running `pytest backend/tests -q` passed **`73/73`** tests (`4.94 s`, `1` Starlette deprecation warning) covering produce lot CRUD, auth isolation, anti-spoofing, verification reset, public privacy, QR SVG XML, PostgreSQL DDL compilation, migrations, CORS, RAG, ML, and weather error handling. Running `tsc --noEmit` and `vite build` compiled `2,062` frontend modules cleanly with zero TypeScript errors.

---

## 15. Advantages of the Proposed System

1. **Multilingual Rural Inclusion:** Native support for Kannada, English, and Hindi across UI navigation, grading criteria, ML explanations, and advisory routing reduces language barriers for smallholder households.
2. **Safety-First Retrieval & Opt-In Cloud AI:** Keeping `allow_external_llm=false` by default avoids unsolicited cloud data sharing and relies on deterministic QA and curated ICAR/SAU citations, preventing speculative pesticide advice.
3. **Explainable Produce Transparency Without Blockchain Overhead:** Deterministic AGMARK/Codex checklists, clear distinction between self-reported and verified evidence, and server-side claim invalidation deliver practical buyer–farmer trust at low computational cost (`< 0.01 ms` rule evaluation).
4. **Privacy-by-Default Public Sharing:** Buyers scanning QR codes see approximate district/state origin, harvest dates, grading criteria, and source links without exposing private farmer identities, phone numbers, uploaded filenames, or exact GPS coordinates.
5. **Reproducibility and Portability:** Lightweight `joblib` pipelines (`0.56–15.11 ms` inference) and dual SQLite/PostgreSQL schema migrations allow the full platform to run locally on a laptop (`START.command`) or deploy across cloud infrastructure.

---

## 16. Applications

1. **Individual Smallholder Advisory:** Soil Health Card interpretation, seasonal crop selection, symptom-text triage, planting calendars, and break-even financial planning in local languages.
2. **Farmer Producer Organizations (FPOs) and Aggregation Centers:** Standardizing harvest lot documentation (`Tomato`, `Onion`, `Mango`, `Banana`, `Pomegranate`, `Table Grapes`) with printable QR SVG tags and indicative AGMARK/Codex grade sheets.
3. **Extension Training and KVK Demonstrations:** Enabling Krishi Vigyan Kendra officers and agronomy students to demonstrate data-grounded cultivar selection, district production benchmarks, and transparent market context interpretation.
4. **Academic Benchmarking:** Providing an open, inspectable testbed for studying cross-lingual agricultural RAG, lightweight tabular ML calibration, and post-harvest provenance UX.

---

## 17. Limitations

1. **No Field Trial or Human Usability Data Yet:** All metrics reflect internal benchmark datasets and automated unit/integration tests; no farmer usability study (SUS), buyer trust-comprehension evaluation, or KVK safety audit has been conducted.
2. **Text-Only Disease Screening and Small Corpus Size:** The disease classifier operates strictly on text symptoms across `31` ICAR classes (`60.0%` held-out Top-1 accuracy) and does not inspect leaf or fruit photographs.
3. **Limited Commodity & Crop Scope:** Crop recommendation covers `22` benchmark crops (excluding Karnataka staples such as *ragi*), yield regression relies on `88` aggregate rows, and Produce Quality & Trust covers `6` horticultural commodities.
4. **No Food-Safety, Residue, or Physical Certification:** FarmBridge AI performs no pesticide-residue, heavy-metal, or microbial testing and cannot issue FSSAI or statutory AGMARK certificates; QR codes merely retrieve recorded entries.
5. **Verifier Workflow & Offline Lot Sync Pending:** Although backend helper `apply_independent_verification()` and `INDEPENDENTLY_VERIFIED` schema fields exist, an authenticated KVK/DMI inspector role portal and offline `IndexedDB` produce-lot creation queue are not yet implemented.
6. **Live Deployment Synchronization Pending:** As of December 26, 2026, the public demo URL `https://agri-nexa-mu.vercel.app/` still serves an earlier build (*AgriNexa AI*) pending remote Git/Render deployment synchronization.

---

## 18. Future Enhancements

Planned engineering and research milestones are grouped cleanly as prospective extensions (not completed features):

1. **Lexicon & Retrieval Expansion:** Expand Kannada and Hindi crop synonyms in `crop_detector.py` and `CROSS_LINGUAL_CONCEPTS` (resolving the Capsicum, Red Gram, and Pumpkin benchmark misses) and add automated browser Playwright offline-sync tests.
2. **Enhanced Lot Traceability & Offline Queuing:** Implement an append-only `produce_lot_events` audit log, SHA-256 tamper-evident snapshot digests, role-gated verifier accounts (with expiry and revocation workflows), PDF/JSON lot exports, and an `IndexedDB` offline lot-creation queue.
3. **Prospective Human-Subjects Evaluation:** Following institutional ethics/IRB clearance and localized informed consent, conduct mixed-methods usability and comprehension studies with `20–30` Karnataka smallholder farmers, `15–20` local buyers, and `3–5` KVK agronomists measuring SUS, task completion, safety scores, and trust differentiation across `SELF_REPORTED` vs. `INDEPENDENTLY_VERIFIED` lots.
4. **Gated Visual Screening Research:** Consider visual crop or post-harvest produce models *only* after acquiring rights-cleared, India-specific field image datasets with site-disjoint validation splits, explicit abstention thresholds, and safety review (excluding `PlantDoc` and `Fruits-360` for produce freshness claims).

---

## 19. Conclusion

**FarmBridge AI** demonstrates a practical, scientifically honest architecture for multilingual agricultural decision support and post-harvest produce transparency. By uniting deterministic district agricultural QA, crop-aware cross-lingual RAG with an explicit opt-in cloud LLM boundary, three reproducible classical ML baselines, provenance-separated weather/market feeds, and a server-enforced AGMARK/Codex **Produce Quality & Trust** workflow, the platform addresses key usability, safety, and trust barriers without relying on speculative blockchain ledgers or unvalidated vision claims. Internal automated tests (`73/73` passing) and benchmark evaluations validate system correctness and reproducibility, establishing a solid engineering foundation for upcoming field validation and verifier-role extensions.

---

## 20. References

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

[16] ICFA / Harvestify Benchmark Dataset (`crop_recommendation.csv`, CC0; `fertilizer_reference.csv`, MIT). Repository file: `backend/data/ml_datasets/DATASET_SOURCES.md`.

[17] Ministry of Agriculture & Farmers Welfare, Govt. of India, *Unified Portal for Agricultural Statistics (UPAg) and DES APY Estimates*. Available: https://upag.gov.in/ (accessed Dec. 26, 2026).

[18] Department of Agriculture & Farmers Welfare, Govt. of India, *Soil Health Card Portal*. Available: https://soilhealth.dac.gov.in/ (accessed Dec. 26, 2026).

[19] Open-Meteo, *Open-Meteo Weather Forecast API (`CC BY 4.0`)*. Available: https://open-meteo.com/ (accessed Dec. 26, 2026).

[20] NASA Langley Research Center, *NASA POWER Project — Agroclimatology Daily Observations*. Available: https://power.larc.nasa.gov/ (accessed Dec. 26, 2026).

[21] Small Farmers' Agribusiness Consortium (SFAC), MoA&FW, *National Agriculture Market (e-NAM)*. Available: https://enam.gov.in/ (accessed Dec. 26, 2026).

[22] National Horticulture Board (NHB), MoA&FW, *NHB Horticulture Portal*. Available: https://nhb.gov.in/ (accessed Dec. 26, 2026).

[23] Agricultural and Processed Food Products Export Development Authority (APEDA), *APEDA Standards and Traceability Portals*. Available: https://apeda.gov.in/ (accessed Dec. 26, 2026).
