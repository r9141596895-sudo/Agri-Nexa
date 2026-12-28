# FarmBridge AI — Professor Review Checklist & Presentation Outline

> **Purpose:** Concise faculty/advisor review packet for **FarmBridge AI: A Multilingual, Evidence-Grounded Agricultural Decision-Support Platform**.

---

## 10-Slide Presentation Outline

1. **Title & Problem Statement**: *FarmBridge AI* — bridging language (`kn`/`en`/`hi`), connectivity, and provenance gaps for Indian smallholder farmers.
2. **Research Gap & Design Principles**: Why generic LLM chatbots, unverified image classifiers, and ungrounded mandi averages fail farmers; privacy-by-default & provenance-first architecture.
3. **End-to-End Architecture**: React/TypeScript/IndexedDB client ↔ FastAPI/SQLAlchemy/SQLite+Neon backend ↔ ICAR RAG, deterministic QA, ML baselines, Produce Quality & Trust, Open-Meteo vs NASA POWER.
4. **Data Sources & Governance**: Audit of 13 official/open sources (DES, ICAR-NBSS&LUP, ICAR/SAU, AGMARK/DMI, Codex, NASA POWER, Open-Meteo) and explicit exclusion of PlantDoc/Fruits-360 for field/freshness claims.
5. **Multilingual RAG & Deterministic District QA**: `175` ICAR/SAU chunks, crop-aware routing, `allow_external_llm=false` default, `47/50 (94.0%)` retrieval/safety benchmark & `12/12` district QA.
6. **Classical ML Baselines & Reproducible Metrics**: Held-out accuracy/macro-F1/$R^2$ with 95% bootstrap CIs, calibration (log-loss/Brier), dummy baselines, latency (`0.56–15.11 ms`), and concrete error examples.
7. **Produce Quality & Trust (New Feature)**: AGMARK 2004 / Codex criteria for 6 fruits & vegetables, deterministic indicative tier, strict `SELF_REPORTED` / `DOCUMENT_SUPPORTED` / `INDEPENDENTLY_VERIFIED` separation, privacy-preserving `?lot=` page & SVG QR.
8. **Threat Model, Privacy & Ethics**: JWT/user isolation, no public PII/GPS on share pages, anti-spoofing rules, informed-consent plan.
9. **Planned Usability & Field Validation (2027)**: 20–30 farmer SUS/comprehension pilot + KVK agronomist safety audit (not yet executed).
10. **2026–2028 IEEE Roadmap & Target Venues**: Shortlist from `docs/IEEE_VENUE_RESEARCH.md` (R10-HTC / WiSPNET / INDICON conference track → IEEE Access journal track).

---

## Pre-Submission Professor Verification Checklist

- [ ] **Naming & Scope Check**: Confirm **FarmBridge AI** branding across UI, API, and docs; verify no overstated claims (no pesticide testing, no autonomous vision diagnosis, no blockchain, no guaranteed quality).
- [ ] **Reproduce Metrics Live**: Run `DATABASE_URL=sqlite:///./krishi_mitra.db PYTHONPATH=. backend/.venv/bin/python3 backend/ml/benchmark_evaluation.py` and confirm outputs match `docs/IEEE_SUBMISSION_DRAFT.md`.
- [ ] **Inspect Test Suite**: Run `pytest` on `test_produce_quality.py`, `test_ml_pipeline.py`, `test_comprehensive_50_eval.py`, `test_auth_and_isolation.py`, `test_privacy_and_paths.py`, `test_database_config.py`.
- [ ] **Live Feature Demo**: Walk through `Market -> Produce Quality & Trust` locally (`http://localhost:5173`), create a lot, inspect criterion breakdown, toggle visibility, and open `?lot=<share_token>` in an incognito window to verify zero PII/GPS leakage.
- [ ] **IRB / Ethics Approval**: Obtain institutional ethics clearance before recruiting farmers/KVKs for the usability study.
- [ ] **Target Venue Confirmation**: Select one active 2027 IEEE conference CFP from `docs/IEEE_VENUE_RESEARCH.md`, verify current deadline & double-blind rules on the official portal, and format in official IEEE LaTeX template.
