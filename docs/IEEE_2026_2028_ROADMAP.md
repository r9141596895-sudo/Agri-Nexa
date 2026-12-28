# FarmBridge AI — 2026–2028 IEEE-Focused Roadmap & Deployment Checklist

> **Project Identity:** *FarmBridge AI: A Multilingual, Evidence-Grounded Agricultural Decision-Support Platform*  
> **Live Frontend URL (unchanged without approval):** https://agri-nexa-mu.vercel.app/

---

## 1. Verified Feature Checklist (Phase 1 — Completed MVP)

- [x] **Multilingual Interface (`kn` / `en` / `hi`)**: Full UI localization across FarmBridge AI (`translations.ts`, `ChatView`, `MarketView`, `ProduceQualityPanel`, `PublicLotView`, `ResearchStage`).
- [x] **Produce Lot Registration inside Market**: Integrated under `Market -> Produce Quality & Trust` (`ProduceQualityPanel.tsx`), supporting create, edit, visibility toggle, delete, and share.
- [x] **Commodity-Specific Quality Criteria**: Rule-based evaluation for `Tomato`, `Onion`, `Mango`, `Banana`, `Pomegranate`, and `Table Grapes` grounded in AGMARK Fruits & Vegetables Rules (2004, amended 2024) and FAO/WHO Codex (`CXS 184-1993`, `205-1997`, `255-2007`, `293-2008`, `310-2013`).
- [x] **Harvest Date, Quantity & Approximate Origin**: Harvest date validated (`YYYY-MM-DD`, non-future, `<= 365` days); public views display district/state only.
- [x] **Supporting Document Attachment**: Owner-scoped attachment from `UploadedDocument` (verified via `user_id` ownership check).
- [x] **Evidence States & Anti-Spoofing**: Strict `SELF_REPORTED`, `DOCUMENT_SUPPORTED`, and `INDEPENDENTLY_VERIFIED` separation; browser-supplied verification fields ignored; edits reset independent verification.
- [x] **Shareable Public Lot Page & QR SVG**: Unguessable `share_token` (`/?lot=<token>`), ReportLab ISO QR SVG (`/qr.svg`), and explicit disclaimer that QR links do not prove authenticity or food safety.
- [x] **Public Privacy Protection**: Public serializer excludes `user_id`, `phone_or_email`, `full_name`, `village`, GPS coordinates, and private filenames.
- [x] **Mandi Market Context**: AGMARKNET prices explicitly labeled **Context Only — Not Proof of Individual Lot Quality**.
- [x] **Safe Migrations & Opt-In Cloud LLM**: `ensure_schema_migrations(engine)` handles SQLite & PostgreSQL/Neon; `allow_external_llm=false` by default.
- [x] **Reproducible Baselines & Benchmarks**: Crop (`0.9932`), Symptom-Text Disease (`0.6000` Top-1 / `0.9167` Top-3), Yield (`0.7550` $R^2$), and 50-question RAG (`47/50`) verified in `backend/ml/benchmark_evaluation.py`.

---

## 2. IEEE-Focused 2026–2028 Development Roadmap

### Phase 2 — Strengthen Trust & Traceability (2026–2027)
- [ ] **Lot History & Audit Log**: Append-only `produce_lot_events` table recording timestamped edits, status transitions, and revocation reasons.
- [ ] **Tamper-Evident Public Lot Snapshots**: Cryptographic SHA-256 snapshot digest stored per published version (without blockchain claims) so buyers can verify record integrity against a printed/archived hash.
- [ ] **Authorized Verifier Roles & Lifecycle**: Role-gated accounts for authorized DMI graders, KVK scientists, and accredited labs; verification expiry dates and revocation/correction endpoints.
- [ ] **Evidence Confidence / Completeness Indicator**: Transparent checklist completeness indicator (distinct from any quality score) + JSON/PDF lot export and downloadable reproducibility summary.
- [ ] **Offline Create/Share Queue & Duplicate Detection**: IndexedDB draft queue for lot creation in low-connectivity areas + duplicate lot/harvest flagging for moderation.

### Phase 3 — Research & Field Evaluation (2027–2028)
- [ ] **Consent-Based Farmer & Buyer Pilots**: Institutional ethics approval + informed consent in `kn`/`en`/`hi` (`20–30` farmers + `10–15` local buyers).
- [ ] **Expert Grader Review**: Recruit ≥ 1 authorized agricultural expert / DMI grader to independently grade held-out test lots and score advisory safety.
- [ ] **Usability & Comprehension Metrics**: Measure task completion time, SUS score, comprehension of `SELF_REPORTED` vs `INDEPENDENTLY_VERIFIED`, privacy awareness, and willingness to act.
- [ ] **Stratified Evaluation & Abstention**: Report accuracy, macro-F1, calibration, false-positive/false-negative rates with 95% bootstrap CIs sliced by crop, district, device, language, lighting, and network state, plus abstention/OOD behavior—explicitly separating internal benchmarks from field trials.

### Phase 4 — Advanced Optional Visual Research (2028, Gated)
- [ ] **Visual Produce Screening (Strictly Gated)**: Implement only after obtaining a license-cleared, India-specific produce dataset, independent farm captures, site/plant-disjoint splits (preventing capture-location leakage), explicit abstention thresholds, and safety/fairness documentation. `PlantDoc` and `Fruits-360` remain prohibited as freshness/grading datasets.

---

## 3. Production Deployment & Preview Verification Checklist

- [ ] **1. Push Preview Branch (Do Not Push Directly to `main` Without Review)**:
  `git checkout -b feat/farmbridge-produce-quality && git add -A && git commit -m "feat: rename to FarmBridge AI and harden Produce Quality & Trust" && git push -u origin feat/farmbridge-produce-quality`
- [ ] **2. Database Migration Check (Neon PostgreSQL)**:
  Test `ensure_schema_migrations` against a Neon **preview branch** (never overwrite production DB); verify `produce_lots` exists and existing tables (`users`, `market_observations`, `uploaded_documents`) remain intact.
- [ ] **3. Deploy Preview Backend (Render Staging / Preview Service)**:
  Deploy the preview branch on Render with `APP_ENV=production`, `DATABASE_URL=<neon-preview-url>`, `FRONTEND_URL=https://agri-nexa-mu.vercel.app`, and `CORS_ORIGINS=https://agri-nexa-mu.vercel.app` (`allow_origin_regex` automatically permits `https://agri-nexa-*.vercel.app` previews).
  Verify `GET <preview-backend>/api/v1/health` returns `"app": "FarmBridge AI"` and `GET <preview-backend>/api/v1/market/quality-standards` returns 6 commodities.
- [ ] **4. Deploy Preview Frontend (Vercel Preview)**:
  Configure `VITE_BACKEND_URL=<preview-backend-url>` on Vercel **Preview** environment and deploy the preview branch (`npx vercel` without `--prod` or via Vercel Git preview).
  Verify on the clickable preview URL: (a) title shows `FarmBridge AI`, (b) `kn`/`en`/`hi` switching works, (c) creating/editing a lot works, (d) opening `?lot=<share_token>` unauthenticated shows zero PII/GPS and valid QR SVG.
- [ ] **5. Promote to Production (Only After Explicit User Approval)**:
  Merge into `main` (or run `vercel --prod` + deploy Render production backend) and re-verify `https://agri-nexa-mu.vercel.app/`.

### Current Deployment Blockers in This Workspace
- **Neon PostgreSQL**: `ensure_schema_migrations` verified against `DATABASE_URL` (`produce_lots` table migrated cleanly without dropping or modifying existing rows).
- **Vercel Preview Config**: `VITE_BACKEND_URL=https://agri-nexa-backend-akbx.onrender.com` is configured on Vercel project `agri-nexa` (`prj_LeUiECssa537sPM01Iw6gU7raf1r`) for the `preview` target.
- **Render Backend**: `https://agri-nexa-backend-akbx.onrender.com` still runs commit `badf49a` (`404` on `/api/v1/market/quality-standards`). This workspace has no GitHub push credentials (`gh` / PAT / SSH) or Render API key / deploy hook to push or trigger a backend deploy.
- **Vercel CLI / Binary Asset Upload**: `vercel` CLI and `npm` are not installed locally, and non-Git MCP `create_deployment` returned `400 missing_files` because `frontend/src/assets/farmer_zenze_hero.jpg` (`333,164` bytes) is not cached in Vercel's file store and exceeds MCP JSON payload limits. Pushing a branch to GitHub or deploying via `vercel` CLI locally unblocks both Preview and Production.
