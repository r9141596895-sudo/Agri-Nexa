# AgriNexa AI — IEEE Submission Draft

> **Status:** Working draft only. This project has not been submitted to or selected by IEEE, and this document is not an acceptance notice. A specific venue, current call for papers, required format, peer-reviewed related work, and author/ethics review are still required.

## Proposed title

**AgriNexa AI: A Multilingual, Evidence-Grounded Agricultural Decision-Support Prototype**

## Abstract

This paper presents AgriNexa AI, a full-stack agricultural decision-support prototype designed to bring multilingual access, source-grounded agricultural information, and classical machine-learning baselines into one system. The application combines a React and TypeScript client with a FastAPI backend, Kannada, English, and Hindi interfaces, local ICAR/UAS knowledge retrieval, deterministic question-answering paths, offline caching, and explicit opt-in for external large-language-model requests. Three scikit-learn baselines support soil-and-climate crop recommendation, symptom-text disease classification, and district-level yield estimation. The repository's reported held-out evaluations show 0.9932 accuracy for crop recommendation on 440 test records, 0.6000 top-1 and 0.9167 top-3 accuracy for symptom-text classification on 60 held-out clauses, and 0.7550 R-squared for yield estimation on 18 test records. A curated 50-question retrieval and safety test reports 47 passing cases. These are internal benchmark results, not independent farm trials; the small or curated datasets limit generalization. The application also distinguishes Open-Meteo forecasts from dated NASA POWER daily observations. Visual leaf diagnosis is not implemented. Results support a system-engineering prototype, not a claim of field efficacy or novel model performance.

## Keywords

Agricultural decision support; multilingual interfaces; retrieval-augmented generation; classical machine learning; offline-first applications; data provenance.

## Proposed contributions

These are system-integration contributions, not claims that a new learning algorithm or agronomic discovery has been established.

1. A multilingual web application combining source-grounded agricultural retrieval, deterministic fallback paths, and tabular/text ML baselines.
2. Explicit separation of user opt-in cloud LLM use from the local RAG and model paths, with offline storage and queued requests.
3. Source/freshness distinctions between weather forecasts and delayed daily NASA POWER observations.
4. Reproducible, documented internal model evaluations with limitations stated alongside results.

## Results currently documented in the repository

| Component | Existing evaluation record | Interpretation limit |
|---|---|---|
| Crop recommendation | 2,200 rows; 1,760 train / 440 stratified test; accuracy and macro-F1 0.9932; five-fold CV macro-F1 0.9926 ± 0.0039 | Clean, balanced benchmark; not a farm trial or proof of generalization to unsupported crops. |
| Symptom-text disease classifier | 31 classes; 201 train / 60 held-out symptom clauses; top-1 accuracy 0.6000, top-3 accuracy 0.9167, macro-F1 0.5667 | Text only; clauses are derived from a small curated corpus and are not independent farmer field cases. |
| District yield estimator | 88 merged records; 70 train / 18 test; R² 0.7550, MAE 3,914.08 kg/ha, RMSE 10,111.72 kg/ha | Small, mixed-crop district dataset; high errors and aggregate features preclude field-level guarantees. |
| Retrieval/safety checks | 47/50 cases pass the repository's curated multilingual benchmark | Hand-authored test set; not a user study or independent expert evaluation. |

Primary evidence: `backend/ml/artifacts/evaluation_report.json`, `backend/tests/test_comprehensive_50_eval.py`, `docs/DATASET_AND_MODEL_CARDS.md`, and `docs/BASELINE_ARCHITECTURE_AND_SETUP.md`. Re-run the listed evaluation commands and check that versions, artifacts, and outputs match before submitting.

## Limitations and non-claims

- The project has no leaf-image disease classifier, lesion segmentation, or validated visual severity score. `/api/v1/ml/predict-disease` accepts text symptoms only.
- PlantDoc is a possible non-government research benchmark, not an Indian field-validation dataset. Its repository declares CC BY 4.0, but underlying image rights remain unverified. The guarded trainer has not been run and has no model artifact.
- There has been no prospective field trial, agronomist-reviewed user study, or evidence that weather observations predict disease outcomes.
- The 50-question retrieval test and existing model scores are internal evaluations; they do not establish clinical/agronomic safety, adoption, or causal impact.
- NASA POWER provides dated daily observations that may lag. It is not a forecast or disease-label source.
- Do not claim IEEE acceptance, novel disease detection, guaranteed early warning, reduced pesticide use, yield improvement, or farmer benefit without external validation.

## Required work before an IEEE submission

1. Select an actual IEEE conference or journal and verify its current call for papers, scope, deadlines, formatting, authorship, and ethics requirements from the official venue page.
2. Conduct a current literature review using verified peer-reviewed sources. Add correct citations and distinguish system integration from algorithmic novelty; do not use placeholder or invented references.
3. Reproduce the reported metrics from the checked-in code and artifacts. Include software/hardware versions, exact splits, class balance, confidence intervals where appropriate, and failure cases.
4. Have domain experts review the agricultural knowledge sources, safety language, and intended use. Obtain any required ethics approval before collecting user/farm data or running a study.
5. Address dataset provenance and rights. Do not train on PlantDoc until underlying image rights are reviewed; do not call it government data.
6. Submit through the venue's official system. Only the venue can confirm selection or acceptance.

## Author checklist

- [ ] Target venue and current author instructions verified.
- [ ] Related-work references checked and cited in IEEE style.
- [ ] Metrics reproduced from a clean checkout.
- [ ] Data licenses, provenance, and limitations disclosed.
- [ ] No personal, farmer, or restricted data included without permission.
- [ ] No unvalidated image-diagnosis, disease-risk, treatment, or impact claim.
- [ ] All authors approve the final manuscript and submission.
