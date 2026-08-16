# EDUNOVA ADR-045 — TECHNICAL DESIGN REPORT (EVIDENCE-BASED VERIFICATION)

**Act:** Technical Design / architecture analysis only — NO implementation
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Companion:** `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN.md` (full design A–AP) · `docs/architecture/EDUNOVA_DOCUMENT_REPORT_ENGINE_TECHNICAL_DESIGN.md` (appendix)
**Status:** TECHNICAL DESIGN COMPLETE — PROPOSED · RECOMMENDATION ONLY · NOT IMPLEMENTED · NO APPLICATION CHANGES

---

## 1. Repository Audit (verified at HEAD — not assumed)
- **HEAD:** `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff`; branch `chore/tech-003-repository-hygiene`; working tree contains prior authorized acts only.
- **Backend:** FastAPI 0.141.1 · SQLAlchemy 2.0.51 · psycopg 3 · pydantic v2.13 · python-jose · pwdlib[argon2] · alembic. Layered domains/application/infrastructure/api with tenant-scoped repositories (ADR-028 §9), permission-gated routers, ConcurrencyToken versioning.
- **File handling:** verified NONE — no `UploadFile`/`FileResponse`/`StreamingResponse`/`BytesIO`/`open(` in `app/` (grep).
- **Background processing:** verified NONE — no celery/redis client/BackgroundTasks (only a permission-provider caching seam comment).
- **Frontend:** React 18 + react-router 6 + Vite 5; `ApiClient` with `resolvePath`; no `window.print`/print/export code (grep). Playwright present as a dev dependency only.
- **Infra:** docker-compose = `postgres:17` + backend; named volume `edunova_pgdata`; NO Redis, nginx, or object storage.
- **Dependencies:** requirements.txt contains NO PDF/Excel/template/report/storage library (verified line-by-line).
- **Settings:** pydantic-settings BaseSettings (APP_NAME, DEBUG, JWT_ISSUER/AUDIENCE, CORS_ORIGINS, DATABASE_URL, TEST_DATABASE_URL) — no storage/report settings exist.

## 2. Capability Matrix Verification
See Technical Design §C (verified matrix). All "NONE" cells verified by grep at HEAD. Reuse candidates confirmed: JWT auth + runtime RBAC (identity API), tenant-scoped repository pattern, aggregate versioning pattern, Docker named volume, FastAPI FileResponse (unused but available), domain-event pattern (in-memory only — persisted audit is a gap).

## 3. Technology Evaluation Summary
Full comparison in Technical Design §D (§D matrix). Outcome: **HTML/CSS → PDF (WeasyPrint-class) + browser print + openpyxl-class Excel** recommended; FastReport rejected (external .NET service, commercial, poor Python fit); JasperReports rejected (JVM + AGPL); ReportLab rejected as primary template path (code-driven, no designer); browser print alone insufficient (no server PDF/Excel). **Recommendation ≠ ratification — Q17 requires a separate technical review to ratify the stack.**

## 4. Design Compliance vs Ratified Q1–Q17
| Q | Design coverage (Technical Design section) |
|---|---|
| Q1 | §C capability gap + §F DocumentType + §P categories (distinct semantics, one engine) |
| Q2 | §F Template architecture (tenant-owned) |
| Q3 | §Z RBAC (template.manage family) |
| Q4 | §Z RBAC (certificate.issue/view family) |
| Q5 | §R Completion Policy (school-configurable, no universal rule) |
| Q6 | §S Certificate eligibility (school-chosen per Level) |
| Q7 | §Q Certificate architecture (achievement contexts, no Level FK) |
| Q8 | §T Lifecycle Draft→Issued→Revoked/Reissued (reissue = action, not mutation) |
| Q9 | §U snapshot field (certificate number optional) |
| Q10 | §Y QR/verification (optional, minimal info, OPEN details) |
| Q11 | §U Historical snapshot (minimum capture; distinct from rendered doc) |
| Q12 | §W Receipt (auto-generate, manual print, Finance authoritative, idempotent, no payment rollback) |
| Q13 | §X Attendance sheet (typed roster source, sheet ≠ attendance DB) |
| Q14 | §V Immutable storage (abstraction, tenant keys, checksums) |
| Q15 | §I Typed data sources (domain-owned retrieval, no raw SQL) |
| Q16 | §E/§M/§N/§O outputs (Preview/Print/PDF/Excel) |
| Q17 | §D/§E Technology evaluation + recommendation (deferred ratification preserved) |

## 5. Security / Threat Model
Full 10-threat matrix in Technical Design §AK with mitigations (cross-tenant access, unauthorized issuance, template injection, SQL injection, path traversal, asset uploads, QR enumeration, leakage, financial exposure, template modification). Data sources safe by construction (Q15); storage tenant-keyed; verification minimal-info.

## 6. Licensing Analysis
Technical Design §AL: recommended stack permissive (WeasyPrint BSD-3, openpyxl MIT, Jinja2 BSD-3); rejected options commercial (FastReport) or copyleft (JasperReports AGPL); font licensing note (OFL fonts) for Arabic/French/RTL.

## 7. Open Technical Questions
Technical Design §AM (22 items) — explicitly unresolved, must not be silently answered by implementation (template schema, data-source catalog, completion-policy schema, snapshot schema, reissue semantics, numbering, QR details, storage backend, renderer final choice, thresholds, audit design, localization model, asset flow, Excel formula policy, queue thresholds, permission names).

## 8. Implementation Phasing (proposed only)
Technical Design §AN (T0 foundations → T1 template+rendering → T2 reports/forms → T3 official documents/receipts/sheets → T4 certificates → T5 QR). Each phase requires its own ratification + Implementation Authorization Act. **No phase is authorized.**

## 9. Git Audit
HEAD unchanged. Changed files this Act: `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN.md` (new), `verification/EDUNOVA_ADR_045_TECHNICAL_DESIGN_REPORT.md` (new), `docs/architecture/EDUNOVA_DOCUMENT_REPORT_ENGINE_TECHNICAL_DESIGN.md` (new), PROJECT_STATUS/HANDOFF/CHANGELOG (append-only). **Zero application source files modified** (verified: no backend/app, backend/tests, frontend/src, alembic, requirements, docker-compose changes). No secrets; temp scripts removed.

## 10. Final Status

# TECHNICAL DESIGN: COMPLETE — PROPOSED
# TECHNOLOGY SELECTION: RECOMMENDED — NOT IMPLEMENTED (ratification pending)
# ENGINE + ALL CAPABILITIES: NOT IMPLEMENTED
# ADR-045: RATIFIED · Q1–Q17: DECIDED / RATIFIED DIRECTION
# NO APPLICATION CHANGES

**STOP.** Do not implement the recommended architecture. Do not install dependencies. Do not create migrations. Do not start any implementation phase. Wait for a separate explicit Implementation Authorization Act.
