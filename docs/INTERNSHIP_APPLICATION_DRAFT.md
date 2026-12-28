# FarmBridge AI — Internship Application Draft

> **Use as a project portfolio aid, not as an internship offer or a claim of IEEE selection.** Replace every bracketed field with true personal information. Only retain technical claims you can explain and demonstrate from the repository.

## Project summary

**FarmBridge AI** is a trilingual (`kn` / `en` / `hi`) agricultural decision-support prototype built with React, TypeScript, FastAPI, SQLAlchemy, and scikit-learn. It combines source-grounded ICAR/UAS retrieval, deterministic fallback behavior, offline caching, opt-in external LLM requests, tabular/text ML baselines, and weather data with explicit source and freshness distinctions.

## Resume bullets

- Built a full-stack agricultural decision-support prototype with a React/TypeScript frontend and FastAPI backend, supporting Kannada, English, Hindi, browser speech, and offline request/cache behavior.
- Implemented source-grounded agricultural retrieval and deterministic QA; the repository's curated 50-question multilingual retrieval/safety benchmark reports 47/50 passing cases.
- Trained and evaluated scikit-learn baselines on documented splits: crop recommendation (22 classes, 0.9932 held-out accuracy), text-symptom disease classification (31 classes, 0.6000 top-1 / 0.9167 top-3), and district yield estimation (R² 0.7550 on 18 held-out records).
- Added explicit privacy and provenance boundaries: cloud LLM requests require opt-in; Open-Meteo forecasts are distinguished from delayed NASA POWER daily observations.

**Metric caveat:** These are repository-reported internal evaluations, not independent field validation. Be ready to explain the small/curated datasets and limitations; do not describe the text classifier as photo diagnosis or imply farmer outcomes.

## Short application email template

**Subject:** Application — [Internship role] — [Your Name]

Dear [Hiring Manager / Recruiter Name],

I am [Your Name], a [degree and year] student at [institution], applying for the [exact internship title] role. I have built FarmBridge AI, a multilingual agricultural decision-support prototype combining a FastAPI backend, React/TypeScript frontend, source-grounded retrieval, and evaluated scikit-learn baselines.

The project has documented internal benchmark results, including [choose one or two relevant metrics and state their dataset/split limitations]. I would be glad to discuss the engineering decisions, evaluation design, and remaining validation work. My resume is attached, and the project is available at [public repository or portfolio URL]. A short demo is available at [demo URL or recording].

Thank you for your consideration.

Sincerely,

[Your Name]

[Email] · [Phone, optional] · [Portfolio/GitHub/LinkedIn]

## Before applying

1. Replace placeholders and verify that the role is open on the employer's official careers page.
2. Add your actual education, experience, skills, availability, and contact details; none are inferred or included here.
3. Confirm that repository links are public and contain no secrets, private data, or restricted datasets.
4. Be prepared to demo the working application and explain model limitations, data provenance, privacy choices, and what remains unimplemented.
5. Do not say the project was selected by IEEE unless you have an official selection notice. Do not say an internship is offered until an employer issues an offer.
