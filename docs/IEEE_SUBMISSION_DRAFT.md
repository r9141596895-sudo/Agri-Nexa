# FarmBridge AI — IEEE Submission Draft

> **Status:** Working research draft only. This manuscript has **not** been submitted to or accepted by IEEE, and this file is not an acceptance notice. Target venue selection (`docs/IEEE_VENUE_RESEARCH.md`), completed farmer/agronomist field study, and faculty co-author sign-off are required prior to submission.

## Title

**FarmBridge AI: A Multilingual, Evidence-Grounded Agricultural Decision-Support Platform**

## Keywords

Agricultural decision support; Multilingual interfaces; Retrieval-augmented generation; Produce traceability; Offline-first systems; Classical machine learning; Explainable recommendations; IoT-ready agriculture.

---

## Abstract

Smallholder farmers in India face fragmented agricultural advisories, language barriers, intermittent rural connectivity, and opaque quality reporting when selling perishable produce. This paper presents **FarmBridge AI**, an open, multilingual (`Kannada`, `English`, and `Hindi`) agricultural decision-support platform built with React, TypeScript, Vite, FastAPI, and SQLAlchemy. The architecture combines (i) local source-grounded Retrieval-Augmented Generation (RAG) and deterministic tabular question answering over Indian Council of Agricultural Research (ICAR), State Agricultural University (SAU), Directorate of Economics and Statistics (DES), and ICAR–NBSS&LUP datasets; (ii) three reproducible classical machine-learning baselines for soil-climate crop recommendation, symptom-text disease screening, and district yield estimation; (iii) explicit provenance boundaries distinguishing Open-Meteo forecasts from lagged NASA POWER daily agroclimate observations and keeping cloud LLM calls (`allow_external_llm`) strictly opt-in; and (iv) an integrated **Produce Quality & Trust** module that evaluates fruit and vegetable lots against published AGMARK (Fruits and Vegetables Grading and Marking Rules, 2004, amended 2024) and FAO/WHO Codex Alimentarius criteria while strictly separating `SELF_REPORTED`, `DOCUMENT_SUPPORTED`, and `INDEPENDENTLY_VERIFIED` evidence. On internal held-out evaluations (`macOS arm64`, `Python 3.12.9`, `scikit-learn 1.9.1`), the crop recommender achieves `0.9932` accuracy (95% CI `[0.9864, 1.0000]`) across 440 samples, the symptom-text classifier achieves `0.6000` top-1 (95% CI `[0.4667, 0.7167]`) and `0.9167` top-3 accuracy across 60 non-overlapping symptom clauses, the district yield estimator achieves `0.7550` $R^2$ (MAE `3,914.08 kg/ha`) across 18 test records, and a curated 50-question trilingual retrieval/safety benchmark achieves `47/50` (`94.0%`). These represent reproducible internal benchmarks rather than prospective farm trials; field usability, external safety validation, and verified visual inspection remain essential next steps.

---

## I. Introduction

Digital agricultural platforms frequently fail smallholder farmers along four operational axes: (1) English-centric interfaces that exclude regional-language growers, (2) unconstrained LLM chatbots that hallucinate unverified pesticide dosages, (3) brittle cloud dependencies that break under rural connectivity dropouts, and (4) opaque post-harvest quality claims where mandi price averages or unverified scores are conflated with individual lot quality.

**FarmBridge AI** addresses these challenges through an integrated, evidence-grounded system design. Rather than claiming algorithmic novelty or replacing agronomists, this work contributes a verifiable end-to-end engineering architecture with explicit provenance labels, deterministic safety/grading paths, privacy-by-default data handling, and reproducible baseline evaluation.

---

## II. Related Work and Research Gap

Recent agricultural decision-support research spans three active threads:
1. **Tabular Crop & Yield Machine Learning:** Supervised ensemble methods (e.g., Random Forest with nutrient-ratio feature engineering) demonstrate strong accuracy on standardized soil-climate benchmarks [1]–[3], though small sample sizes and multi-scale crop disparities limit cross-regional yield generalization.
2. **Multilingual & Retrieval-Augmented Agricultural QA:** Voice- and text-based RAG assistants such as *KrishokBondhu* (Bengali voice RAG, arXiv:2510.18355) [4], *AgroLLM* (FAISS RAG for agricultural extension, arXiv:2503.04788) [5], *Krishi Sathi* (multi-turn English/Hindi RAG, arXiv:2508.03719) [6], *AgriRegion* (region-prioritized RAG, arXiv:2512.10114) [7], and SILCON 2024 RAG chatbots [8] demonstrate that grounding LLMs in extension manuals reduces unsupported advisories.
3. **Soil & Advisory Platforms:** Government-linked frameworks such as *FarmerZone* [9] and multilingual advisory systems [10], [11] highlight the value of integrating local soil nutrient profiles and market intelligence.

**Research Gap:** Existing prototypes rarely unify (a) offline-capable multilingual decision support with strict opt-in cloud LLM boundaries, (b) explicit temporal/freshness separation between weather forecasts and lagged satellite-derived agroclimate observations, and (c) transparent, standard-referenced post-harvest produce lot documentation that prevents self-reported farmer claims or mandi prices from masquerading as independent quality certification.

---

## III. System Architecture

```mermaid
flowchart LR
    U["Farmer Browser (React 18 + TS + Vite)\nkn / en / hi • Web Speech • QR View (?lot=)"]
    IDB["IndexedDB Offline Store\n(conversations, queued_questions, 6h weather cache)"]
    U <--> IDB
    U -->|"REST /api/v1/* (allow_external_llm=false default)"| API["FastAPI Router + JWT/bcrypt Isolation"]

    subgraph Local Backend Execution
        API --> QA["Deterministic District QA (DES APY, ICAR Varieties, NBSS&LUP Soil)"]
        API --> RAG["ICAR/SAU Dense RAG (175 chunks, 6 verified sources)"]
        API --> ML["scikit-learn Baselines (.joblib: Crop, Text-Disease, Yield)"]
        API --> PQT["Produce Quality & Trust (AGMARK 2004 / Codex Rules + SVG QR)"]
        API --> WX["Weather & Observations (Open-Meteo Forecast vs NASA POWER Lagged)"]
        API --> DOC["Soil Health Card Parser (10 MB cap, owner-scoped delete)"]
    end

    API -->|"Explicit opt-in only (allow_external_llm=true)"| GROQ["Groq Cloud LLM"]
```

Key architectural invariants:
- **Privacy-by-default LLM boundary:** External Groq LLM calls execute only when `allow_external_llm=true` is explicitly selected per request.
- **Deterministic Produce Quality & Trust:** Farmer lots under `/api/v1/market/lots/*` evaluate structured observations against AGMARK Fruits and Vegetables Grading and Marking Rules (2004, amended 2024) and FAO/WHO Codex Alimentarius standards (`Tomato`, `Onion`, `Mango`, `Banana`, `Pomegranate`, `Table Grapes`). Evidence status is strictly separated into `SELF_REPORTED`, `DOCUMENT_SUPPORTED`, and `INDEPENDENTLY_VERIFIED`; farmers cannot self-assign `INDEPENDENTLY_VERIFIED`, and public `?lot=<share_token>` pages expose only district/state origin while stripping user IDs, phone numbers, names, villages, and GPS coordinates.

---

## IV. Data Sources and Provenance

Complete dataset audit, access dates (`2026-12-26`), licenses, missing fields, and PII risks are documented in `docs/DATA_SOURCES_AND_PROVENANCE.md` and `docs/DATASET_AND_MODEL_CARDS.md`. Core sources include DES/UPAg APY (`88` rows, GODL), ICAR–NBSS&LUP/SHC (`14` district profiles, GODL), ICAR/SAU cultivars & disease handbooks (`24` cultivars, `31` diseases, `175` chunks, Public Domain), ICFA/Harvestify soil-climate benchmark (`2,200` rows, CC0), Open-Meteo (`CC BY 4.0`), NASA POWER (Public Domain), AGMARK Fruits & Vegetables Rules 2004 (Govt. of India Gazette), and FAO/WHO Codex standards (`CC BY-NC-SA 3.0 IGO`). PlantDoc and Fruits-360 are explicitly excluded from production disease/freshness claims due to unresolved image rights and missing produce-grading labels.

---

## V. Experimental Methodology & Quantitative Results

All benchmarks were reproduced using `backend/ml/benchmark_evaluation.py` (`macOS-27.2.1-arm64`, `Python 3.12.9`, `scikit-learn 1.9.1`, `pandas 3.1.2`, `numpy 2.5.5`, 1,000-resample bootstrap 95% CIs, `seed=42`; artifact saved at `backend/ml/artifacts/benchmark_summary.json`).

| Component | Dataset & Split | Metric(s) (95% Bootstrap CI) | Calibration / Error | Baseline Comparison | Median / p95 Latency |
|---|---|---|---|---|---|
| **Crop Recommender** (`RandomForest`) | `2,200` rows, 22 classes (`1,760` train / `440` stratified test) | Acc `0.9932` `[0.9864, 1.0000]`; Macro-F1 `0.9932` `[0.9846, 1.0000]` | Log-loss `0.0606`; Brier `0.0185` | Majority Dummy `0.0455`; 5-fold CV `0.9926 ± 0.0039` | `15.11 ms` / `15.38 ms` |
| **Symptom-Text Disease** (`Word+Char TF-IDF + LogReg`) | `31` ICAR classes (`201` train / `60` non-overlapping test clauses) | Top-1 Acc `0.6000` `[0.4667, 0.7167]`; Top-3 `0.9167`; Macro-F1 `0.5667` `[0.4011, 0.6340]` | Log-loss `2.3520`; Brier `0.8273` | Majority Dummy `0.0333` | `0.56 ms` / `0.64 ms` |
| **District Yield Estimator** (`Log-Ridge`) | `88` APY+soil rows (`70` train / `18` test) | $R^2$ `0.7550` `[0.3559, 0.7791]`; MAE `3,914.08 kg/ha` `[738.77, 9,168.22]` | RMSE `10,111.72 kg/ha` | Median Dummy `R^2 = -0.0956`, `MAE = 7,705.56 kg/ha` | `1.60 ms` / `1.80 ms` |
| **Multilingual RAG Benchmark** (`EVAL_BENCHMARK_50`) | `50` trilingual queries (`46` crop + `4` OOD/safety) | `47 / 50` (`94.0%`): `43/46` crop, `4/4` OOD/safety | 3 lexical routing misses | Threshold `>= 0.22` cosine + crop check | `20.77 ms` / `22.49 ms` |
| **Produce Quality Rules** (`6` commodities) | `7` deterministic positive + negative cases | `7 / 7` (`100%`) deterministic standard matches | Rule-based (no ML) | N/A (statutory rule table) | `< 0.02 ms` |

### Observed Failure Examples & Error Analysis (Internal Benchmarks)
1. **Crop Recommender (`3 / 440` errors):** Confused `blackgram -> maize` (`57.5%` confidence) and `2` `rice -> jute` samples (`50.0%` and `71.5%` confidence) where high humidity/rainfall profiles overlap.
2. **Symptom-Text Disease (`24 / 60` Top-1 errors):** Short isolated clauses without full plant context (e.g., Kannada fruit/leaf descriptions or shared symptoms like sunken lesions across Tomato Early Blight and Mango Anthracnose) degrade Top-1 precision; Top-3 (`91.67%`) plus KVK referral mitigates single-label risk.
3. **Yield Estimator (`n=18`):** High absolute error is driven by crop scale span (e.g., `Sugarcane` Mandya actual `90,000 kg/ha` vs predicted `49,936.39 kg/ha`).
4. **RAG (`3 / 50` misses):** Query #9 (`ದಪ್ಪ ಮೆಣಸಿನಕಾಯಿ`, Kannada Capsicum) routed to Chilli; Query #19 (`Pumpkin` powdery mildew) scored `0.2184` (just below `0.22` threshold); Query #28 (`Red Gram` Fusarium wilt) retrieved Chickpea wilt.

---

## VI. Usability Study Design (Planned — Not Yet Executed)

To validate real-world utility prior to journal submission, a mixed-methods study is planned (no user-study data has been collected yet):
- **Participants:** 20–30 smallholder farmers in Karnataka (Mandya/Kolar/Mysuru) across Kannada/English/Hindi literacy levels + 3–5 KVK agronomists.
- **Tasks:** (1) Voice/text crop-disease query with citation inspection, (2) Soil Health Card upload & ML crop check, (3) Creating a Produce Quality & Trust lot and scanning its QR code, (4) Offline queue recovery simulation.
- **Metrics:** System Usability Scale (SUS), task completion rate/time, comprehension of `SELF_REPORTED` vs `INDEPENDENTLY_VERIFIED` badges, and expert agronomic safety rating (1–5 Likert rubric for absence of harmful chemical advice).

---

## VII. Threat Model, Privacy, and Ethics

- **Threat Model & Mitigations:**
  1. *Unverified LLM hallucination on pesticides* -> mitigated by `allow_external_llm=false` default, ICAR RAG grounding, and KVK escalation prompts.
  2. *Cross-user data leakage* -> mitigated by JWT + `bcrypt` auth, strict `user_id` scoping on `/documents/{id}` and `/market/lots/*`, and `401` enforcement on private lot mutations.
  3. *Public location / PII exposure via QR links* -> mitigated by stripping `user_id`, phone/email, full name, village, and GPS coordinates from `PublicProduceLotResponse`.
  4. *Evidence spoofing* -> server ignores client-asserted `INDEPENDENTLY_VERIFIED` status and resets verification if claims are edited.
- **Ethics & Informed-Consent Template (for future field trials):**
  - *Purpose:* Evaluate usability and accuracy of FarmBridge AI agricultural tools; participation is voluntary and non-binding.
  - *Data Minimization:* Record task completion, anonymized SUS ratings, and optional crop/district feedback; exclude Aadhaar, bank details, and precise home/farm GPS from research logs.
  - *Withdrawal & Risk Disclosure:* Participants may withdraw anytime; participants are explicitly informed that FarmBridge AI provides advisory guidance only and does **not** certify pesticide safety, food safety, or guaranteed market grades.

---

## VIII. Limitations, Reproducibility & 2026–2028 Roadmap

- **Explicit Non-Claims:** FarmBridge AI does **not** provide pesticide-residue testing, FSSAI food-safety certification, guaranteed produce quality, image-based freshness detection, blockchain provenance, or autonomous disease diagnosis.
- **Reproducibility:** Run `DATABASE_URL=sqlite:///./krishi_mitra.db PYTHONPATH=. backend/.venv/bin/python3 backend/ml/benchmark_evaluation.py` and `pytest backend/tests -v`.
- **2026–2028 Roadmap:**
  - *2026–2027:* Expand Kannada/Hindi synonym dictionaries in `crop_detector.py` (fixing the 3 RAG routing misses), add end-to-end Playwright offline-sync telemetry tests, and execute the IRB-approved Karnataka farmer + KVK usability study.
  - *2027–2028:* Integrate optional FPO/APMC inspector verification workflows (`INDEPENDENTLY_VERIFIED` audit trail), IoT soil/microclimate telemetry adapters, and—only if a license-cleared, field-validated Indian produce/leaf dataset is acquired—prospective vision evaluation.

---

## References (Verified)

1. Evaluating Machine Learning Models for Crop Recommendation with Optimal Nutrient Deviation Features, *Proc. IEEE ICDCC*, 2024, doi: `10.1109/ICDCC62744.2024.10961764`.
2. Crop Recommendation System using Antlion Optimization and Decision Tree Algorithm, *Proc. IEEE ICAAIC*, 2024, doi: `10.1109/ICAAIC60222.2024.10575152`.
3. Enhancing Crop Yield Prediction through Random Forest Classifier: A Comprehensive Approach, *Proc. IEEE ICOSEC*, 2024, doi: `10.1109/ICOSEC61587.2024.10722249`.
4. M. R. Ameen et al., "KrishokBondhu: A Retrieval-Augmented Voice-Based Agricultural Advisory Call Center for Bengali Farmers," *arXiv:2510.18355*, Oct. 2025.
5. D. J. Samuel et al., "AgroLLM: Connecting Farmers and Agricultural Practices through Large Language Models for Enhanced Knowledge Transfer and Practical Application," *arXiv:2503.04788*, Mar. 2025.
6. A. Vijayvargia et al., "Intent Aware Context Retrieval for Multi-Turn Agricultural Question Answering (Krishi Sathi)," *arXiv:2508.03719*, Jul. 2025.
7. M. Fanuel, S. Zhang et al., "AgriRegion: Region-Aware Retrieval for High-Fidelity Agricultural Advice," *arXiv:2512.10114*, Dec. 2025.
8. M. Balpande et al., "AI Powered Agriculture Optimization Chatbot Using RAG and GenAI," *Proc. IEEE SILCON*, 2024, doi: `10.1109/SILCON63976.2024.10910462`.
9. P. D. Singh et al., "Mapping of on-field soil nutrient variabilities as a guiding force for smart farming: a case study from FarmerZone," *Environ. Monit. Assess.*, 2024, doi: `10.1007/s10661-024-12945-z`.
10. M. Gohil, "Multilingual Agricultural Advisory System Using Fine-Tuned LLM-Driven Recommendation Models," *Proc. IEEE ICIICE*, 2026, doi: `10.1109/ICIICE69672.2026.11565506`.
11. Directorate of Marketing and Inspection (DMI), *Fruits and Vegetables Grading and Marking Rules, 2004* (amended 2024), Govt. of India, https://dmi.gov.in/GradesStandard.aspx, and FAO/WHO Codex Alimentarius (`CXS 184-1993`, `CXS 205-1997`, `CXS 255-2007`, `CXS 293-2008`, `CXS 310-2013`), https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards.
