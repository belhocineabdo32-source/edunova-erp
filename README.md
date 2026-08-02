# EduNova ERP

[![CI](https://github.com/belhocineabdo32-source/edunova-blueprint/actions/workflows/ci.yml/badge.svg)](https://github.com/belhocineabdo32-source/edunova-blueprint/actions/workflows/ci.yml)
[![Docs](https://github.com/belhocineabdo32-source/edunova-blueprint/actions/workflows/docs.yml/badge.svg)](https://github.com/belhocineabdo32-source/edunova-blueprint/actions/workflows/docs.yml)
[![Release](https://github.com/belhocineabdo32-source/edunova-blueprint/actions/workflows/release.yml/badge.svg)](https://github.com/belhocineabdo32-source/edunova-blueprint/actions/workflows/release.yml)

Enterprise school management system with Domain-Driven Design architecture.

## Core Domain — CERTIFIED v1.0.1 (Frozen)

| BC | Status |
|---|---|
| Program | REFERENCE DOMAIN CERTIFIED |
| Admission | FULLY IMPLEMENTED |
| Group | FULLY IMPLEMENTED |
| Enrollment | FULLY IMPLEMENTED |
| Assessment | CERTIFIED |
| Teaching | CERTIFIED |
| Attendance | CERTIFIED |
| Finance | CERTIFIED v1.0 |

Per ADR-021, the Core Domain is frozen. Development occurs around, not inside, the 8 BCs.

## Quick Start

```bash
git clone https://github.com/belhocineabdo32-source/edunova-blueprint.git
cd edunova-erp/backend
pip install -r requirements.txt
pytest tests/ -q
```

## Branching

- **Current:** GitHub Flow (`main` + `feature/*` + `hotfix/*`)
- **Future:** Git Flow (see `docs/git/BRANCHING_STRATEGY.md`)

## Contributing

See `docs/git/CONTRIBUTING.md` and `.github/PULL_REQUEST_TEMPLATE.md`.

## Architecture

- **Language:** Python 3.14
- **Framework:** FastAPI
- **ORM:** SQLAlchemy 2.0
- **Pattern:** DDD with 8 Bounded Contexts
- **Communication:** Event-driven (domain events)
- **Tests:** 693+ domain tests, 0 quality violations

## Key Documents

| Document | Location |
|---|---|
| Architecture Guide | `backend/spec/01-architecture/ARCHITECTURE.md` |
| Domain Event Catalog | `governance/DOMAIN_EVENT_CATALOG.md` |
| Traceability Index | `TRACEABILITY_INDEX.md` |
| ADR Index | `ADR_INDEX.md` |
| Project Status | `PROJECT_STATUS.yaml` |
| Release Notes | `release/CORE_DOMAIN_v1.0.1_RELEASE_NOTES.md` |
