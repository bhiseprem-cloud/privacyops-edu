# PrivacyOps Edu

An evidence-grounded DPDP compliance-engineering platform for educational institutions.

**Project type:** Final-year B.Tech. Computer Engineering capstone project  
**Development status:** Week 1 — Discovery

## Project Overview

PrivacyOps Edu aims to help educational institutions organize their personal-data processing activities, manage privacy notices and consent records, and assess potential compliance gaps against applicable provisions of India's Digital Personal Data Protection (DPDP) framework.

The platform is designed to provide traceable, reproducible assessments using a versioned rules engine.

## Planned Features

- Personal-data processing inventory
- Versioned privacy notices and consent-event history
- Simulated Data Principal rights portal
- Deterministic, versioned DPDP rules engine
- Evidence-linked assessment findings
- Optional AI-assisted extraction of facts from privacy notices
- Human review of AI-proposed facts
- Research comparing manual, rules-only, and hybrid assessments

## Technology Stack

- **Backend:** Python and FastAPI
- **Frontend:** React and TypeScript
- **Database:** PostgreSQL
- **Database tools:** SQLAlchemy and Alembic
- **Infrastructure:** Docker and Docker Compose
- **Version control:** Git and GitHub
- **Testing and CI:** To be configured

## Repository Structure

- `backend/` — API, application services, data models, and tests
- `frontend/` — User interface
- `rules/` — Version-controlled rules catalogue
- `research/` — Research corpus, annotation guidelines, scripts, and results
- `docs/legal/` — Legal register and authoritative source records
- `docs/architecture/` — Architecture documentation
- `docs/adr/` — Architecture Decision Records
- `docs/threat-model/` — Security threat model
- `docs/test-plan/` — Test plans
- `docs/research/` — Research documentation
- `infra/` — Infrastructure and deployment configuration
- `.github/workflows/` — GitHub Actions workflows

## Research Objective

The research component will compare manual assessment, rules-only assessment, and a hybrid approach using a labelled synthetic corpus.

Evaluation metrics and the experimental protocol will be defined before examining system results.

## Data and Privacy

All development and demonstration data will be synthetic.

Do not commit credentials, API keys, passwords, private keys, or other secrets to this repository.

## Disclaimer

PrivacyOps Edu is intended as a compliance-assistance and educational research tool. It does not provide legal advice, legal certification, or a guarantee of compliance.

Legal requirements, commencement dates, and applicability conditions must be verified against authoritative sources before being implemented in the rules engine.