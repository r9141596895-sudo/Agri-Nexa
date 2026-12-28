# ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI (FarmBridge AI) — Quick Start & Operations Guide

Welcome to **ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI** (**FarmBridge AI**), a multilingual agricultural decision-support platform built with FastAPI, scikit-learn, ICAR/DES/AGMARK/Codex datasets, and React + TypeScript.

Title for research & evaluation: **FarmBridge AI: A Multilingual, Evidence-Grounded Agricultural Decision-Support Platform**.

---

## 1. One-Click Start & Stop (MacBook)

### Start the Application
1. Double-click **`START.command`** in Finder (or run `./START.command` in Terminal).
2. `START.command` will automatically:
   - Load environment variables from `.env` (creating `.env` from `.env.example` if missing)
   - Verify Python 3.12+ virtual environment (`backend/.venv`) and install missing backend packages
   - Verify pre-trained ML models in `backend/ml/artifacts/` (training once only if missing)
   - Verify Node.js & frontend `node_modules`
   - Prevent duplicate server instances on ports `8000` and `5173`
   - Start the FastAPI AI/ML backend (`http://127.0.0.1:8000`) and wait until `/api/v1/health` reports healthy
   - Start the React/Vite frontend (`http://localhost:5173`) and automatically open it in your default browser

### Stop the Application
- Double-click **`STOP.command`** in Finder (or run `./STOP.command` in Terminal), OR press `Ctrl+C` in the `START.command` terminal window.
- `STOP.command` terminates only FarmBridge AI's backend/frontend processes and safely releases ports `8000` and `5173` without affecting unrelated apps.

---

## 2. Environment Setup & API Keys

Inspect `.env` (created from `.env.example`):

- **Works Out of the Box (No API Key Required)**:
  - All 3 trained scikit-learn ML models (Crop Recommender, ICAR Disease Symptom Classifier, District Yield Regressor)
  - Multilingual RAG knowledge base (ICAR / UAS Bangalore & Dharwad)
  - Open-Meteo current conditions and forecasts; optional OpenWeatherMap current conditions; NASA POWER recent daily agroclimate observations
  - District APY statistics, ICAR cultivar catalog, NBSS&LUP soil profiles, Profitability Calculator, Govt Scheme Eligibility Engine, Crop Calendar, and Soil Health Card Document Analyzer
- **Optional Keys in `.env`**:
  - `GROQ_API_KEY`: Enables live Groq LLM conversational reasoning (`llama-3.3-70b-versatile`) on top of the verified RAG context. Leave blank to use verified RAG + deterministic QA mode.
  - `WEATHER_API_KEY`: Optional OpenWeatherMap API key, used only if the Open-Meteo forecast is unavailable. It supplies current conditions, not a forecast.
- NASA POWER daily data is fetched only when the user selects **Load NASA POWER data** in the expanded weather panel; the selected coordinates are sent to NASA POWER. It is near-real-time daily agrometeorology and may lag; it is not a live sensor reading or forecast. If live providers fail, the app reports weather as unavailable instead of inventing current values.

---

## 3. AI/ML Models & Datasets

- **Datasets (`backend/data/`)**:
  - `backend/data/ml_datasets/crop_recommendation.csv` (2,200 labeled soil/climate observations across 22 crops)
  - `backend/data/ml_datasets/fertilizer_reference.csv` (crop nutrient reference targets)
  - `backend/data/crop_stats/district_crop_production_statistics.csv` (GoI DES/UPAg APY statistics)
  - `backend/data/soil_profiles/icar_nbsslup_soil_health_profiles.csv` (ICAR-NBSS&LUP & SHC soil benchmarks)
  - `backend/data/knowledge_docs/` (ICAR-IIHR/IIRR/IIMR/NRCP disease handbooks)
  - See `backend/data/ml_datasets/DATASET_SOURCES.md` for full source links and licenses.
- **Re-training / Evaluating Models Manually**:
  ```bash
  ./backend/.venv/bin/python backend/ml/train_models.py
  ```
  Trained `.joblib` artifacts and `evaluation_report.json` are saved to `backend/ml/artifacts/` so the website loads them instantly on startup without retraining.

---

## 4. Troubleshooting

1. **macOS says `"START.command" cannot be opened because it is from an unidentified developer`**:
   - Right-click `START.command` → click **Open** → click **Open** again, OR run:
     ```bash
     xattr -d com.apple.quarantine START.command STOP.command
     chmod +x START.command STOP.command
     ```
2. **Port `8000` or `5173` already in use**:
   - Double-click `STOP.command` first to clear any previous FarmBridge AI processes, or check what is using the port with `lsof -i :8000` / `lsof -i :5173`.
3. **Check server logs**:
   - Backend log: `.logs/backend.log`
   - Frontend log: `.logs/frontend.log`
4. **Run automated test suite**:
   ```bash
   ./backend/.venv/bin/python -m pytest backend/tests -v
   ```

## 5. IEEE & Internship Portfolio Drafts

- `docs/IEEE_SUBMISSION_DRAFT.md` contains a paper-preparation draft, documented internal results, limitations, and a venue/reproducibility checklist; citations and target-venue requirements still need completion. It is not an IEEE acceptance or selection notice.
- `docs/INTERNSHIP_APPLICATION_DRAFT.md` contains evidence-based resume bullets and an editable email template. Replace placeholders with your real details; it is not an internship offer.
- `agents/farmbridge-agent/` contains an optional standalone TypeScript agent scaffold built with the Vercel AI SDK (`ToolLoopAgent` + Vercel AI Gateway) targeting FarmBridge AI's read-only API endpoints (`npm install` and `AI_GATEWAY_API_KEY` required locally).

---

## 6. Neon Serverless PostgreSQL & Unified Vercel Deployment

- **Neon PostgreSQL Schema & Migrations**:
  - Declarative PostgreSQL schema: `backend/app/db/neon_schema.sql` (25 tables + composite query indexes).
  - Non-destructive startup migrations (`ensure_schema_migrations`) and SQLite-to-Neon migration script:
    ```bash
    ./backend/.venv/bin/python -m backend.app.db.migrate_sqlite_to_neon --target "$DATABASE_URL"
    ```
  - Serverless pooling: on Vercel (`VERCEL=1`), `backend/app/core/database.py` automatically uses `NullPool` with SSL (`sslmode=require`) and a 10-second connect timeout suitable for Neon's pooler endpoint.
- **Unified Vercel Services Deployment**:
  - `vercel.json` builds both `frontend/` (Vite SPA) and `backend/` (FastAPI via `backend/main.py`) in one Vercel project, routing `/api/(.*)` to the backend and `/(.*)` to the frontend.
  - Required/recommended Vercel Environment Variables:
    - `DATABASE_URL` (or `NEON_DATABASE_URL`): Pooled Neon PostgreSQL connection string (`?sslmode=require`)
    - `SECRET_KEY`: Random hex secret (`openssl rand -hex 32`) for JWT authentication
    - `VITE_BACKEND_URL`: Leave blank (`""`) on unified Vercel deployment so requests target same-origin `/api/v1`
    - `VERCEL_SUPPORT_LARGE_FUNCTIONS`: `1` (allows Python ML scientific packages within the Vercel Functions limit)
    - `GROQ_API_KEY` *(optional)*: Live Groq LLM responses (`llama-3.3-70b-versatile`)
    - `MARKET_DATA_API_KEY` *(optional)*: Data.gov.in AGMARKNET live mandi price refresh API key
    - `WEATHER_API_KEY` *(optional)*: Fallback OpenWeatherMap current conditions key
