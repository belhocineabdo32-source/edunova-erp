# EDUNOVA ADR-045 — T0 IMPLEMENTATION COMPLETION REPORT

**Act:** Implementation authorization — **PHASE T0 ONLY** (Generic Document Engine Foundations)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Status:** T0 IMPLEMENTED · T0 TESTS PASS · T0 ACCEPTANCE GATES PASS · T1–T7 NOT AUTHORIZED · Finance/RBAC UNCHANGED

---

## 1. Initial Git State
HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene` · working tree contained prior authorized acts only. Test baselines verified by running the actual suites: **backend 2,633 passed · frontend 115 passed (16 files)**.

## 2. Implemented T0 Components (authorized scope only)
- **A. Storage Abstraction** — `DocumentStorage` contract (`store/retrieve/exists`, tenant scope, immutable final-artifact semantics, SHA-256/MIME/size metadata) + `FilesystemDocumentStorage` adapter (Docker-volume-first). Storage keys follow the ratified structure `tenant/year/document_type/document_id`; keys are validated by the `StorageKey` value object (no separators, no `..` traversal, no absolute paths); **S3/cloud NOT implemented**; overwrite of an existing artifact is refused (`ArtifactAlreadyExistsError`).
- **B. Document Metadata Foundation** — `DocumentMetadata` aggregate + `document_metadata` table (id, tenant_id, document_type ∈ report/operational_form/official_document, storage_key UNIQUE, sha256, mime, size, immutable, audit columns, version ConcurrencyToken). Metadata is the authoritative identity — the storage key is not. **No certificate/receipt/report business fields.**
- **C. Typed Data Source Catalog Foundation** — `DataSourceDefinition` aggregate + `document_data_sources` table (tenant-scoped, code unique per tenant, allowed result schema JSON, typed parameters JSON, required capability (informational), retrieval reference). **Safety by construction (Q15): no sql/query/expression/exec fields exist — a domain test asserts this.** Retrieval is only via the in-process `DataSourceRegistry` of code-registered typed services. **No business data sources implemented.**
- **D. Typed Binding Foundation** — dependency-free `parse_allowed_schema` / `validate_payload` (allowed data schema: typed scalars + nested dict/list, required/nullable/max_length, extra fields rejected with precise field paths). **No Jinja2/HTML/PDF/Excel/renderer.**
- **E. Idempotency Foundation** — `GenerationRequest` aggregate + `document_generation_requests` table (tenant-scoped, idempotency key unique per tenant, PENDING/COMPLETED/FAILED lifecycle, safe retry FAILED→PENDING, duplicate detection: PENDING→conflict, COMPLETED→returns stored result). Handlers: Begin/Complete/Fail. **No receipt/certificate business logic; no payment state touched.**
- **F. Supporting infrastructure** — internal application handlers (`StoreDocumentHandler`, `RegisterDataSourceHandler`, generation handlers) + `DataSourceRegistry`; **NO public business APIs, NO frontend, NO new business permissions.**

## 3. Files Changed (all T0-authorized)
- NEW backend/app/domains/document_engine/: `__init__.py`, `identifiers.py`, `exceptions.py`, `repositories.py`, `entities/{__init__,document_metadata,data_source_definition,generation_request}.py`, `value_objects/{__init__,storage_key,hashes}.py`, `storage/{__init__,document_storage}.py`, `typing/binding.py`
- NEW backend/app/application/document_engine/: `registry.py`, `dtos.py`, `handlers.py`
- NEW backend/app/infrastructure/persistence/document_engine/: 3 tables + `repositories.py` + `__init__.py`
- NEW backend/app/infrastructure/storage/: `filesystem_document_storage.py`, `__init__.py`
- MODIFIED: `backend/app/core/config.py` (one setting: `DOCUMENT_STORAGE_PATH` — storage base path, env-overridable, no new dependency)
- NEW migration: `backend/alembic/versions/f8a3c4d2e9b1_adr045_t0_document_engine_foundations.py`
- NEW tests: `tests/domains/document_engine/test_t0_domain.py`, `test_t0_binding.py` · `tests/infrastructure/document_engine/{conftest,test_t0_storage,test_t0_repositories}.py` · `tests/application/document_engine/test_t0_handlers.py`
- Documentation: this report + state docs (append-only).
- **Classified:** all changed files are T0-authorized. Zero UNAUTHORIZED changes.

## 4. Database Changes
One additive migration creating exactly three foundation tables (`document_metadata`, `document_data_sources`, `document_generation_requests`) with indexes and unique constraints (uq_document_metadata_storage_key · uq_document_data_source_code_per_tenant · uq_generation_request_key_per_tenant). **No certificate/completion/receipt/report/attendance/QR/template/asset tables.** Downgrade drops exactly the three tables + indexes.

## 5. Dependencies Added
**NONE.** No WeasyPrint/Jinja2/openpyxl/Redis/S3 SDK. The only change is the config setting; the filesystem adapter uses stdlib (hashlib/pathlib/os).

## 6. Tests Added
**62 explicitly-authored T0 tests** (5 test files): storage (roundtrip, missing→None, immutability no-overwrite, tenant isolation by directory, tenant-scope mismatch rejected, path traversal rejected + nothing written outside base) · metadata (create/validate, tenant isolation, unscoped-write refusal) · catalog (schema/parameter validation, no-sql-surface assertion, lifecycle, per-tenant uniqueness, tenant isolation) · binding (valid, unknown field, type mismatch, required, nullability, nested validation, max_length, schema parsing) · idempotency (first PENDING, PENDING duplicate conflict, COMPLETED duplicate returns result, FAILED retry, cross-tenant isolation, illegal transitions) · handlers (store+metadata, duplicate CONFLICT, tenant-key mismatch, registration duplicate, invalid schema, registry resolution).

**Plus 14 auto-parametrized cases of the PRE-EXISTING `tests/domains/shared/test_framework_independence.py`** (unmodified): that test parametrizes over every `app/domains/**/*.py` module at collection time; the 14 new `document_engine` domain modules each add one parametrized case (all 14 pass the no-forbidden-framework-imports gate). **These are not new test files and no existing test was modified.**

**Test-count arithmetic (reconciled):** 2,633 (baseline) + 62 (new T0 tests) + 14 (new parametrized cases of the existing framework-independence test) = **2,709** ✓

## 7. Existing Tests Before/After
| Suite | Before | After |
|---|---|---|
| Backend | 2,633 passed | **2,709 passed** (0 failed) — increase 76 = **62 new T0 tests + 14 auto-parametrized cases** of the pre-existing `test_framework_independence.py` (see §6) |
| Frontend | 115 passed (16 files) | **115 passed (16 files)** (unchanged — zero frontend changes) |
| ruff (app) | clean | **clean** (3 auto-fixed unused imports in new code) |
| Migration chain (sqlite) | green | **green** (head now includes f8a3c4d2e9b1) |

## 8. Tenant Isolation Verification
- Storage: tenant-scoped directories; cross-tenant key access refused (ValueError); Tenant A/B artifacts independent.
- Metadata/catalog/idempotency repositories: tenant-scoped; unscoped writes refused; cross-tenant lookups return None; per-tenant unique constraints verified (same source code / same idempotency key usable in different tenants).
- Tests demonstrate Tenant A cannot access Tenant B's T0 resources (repositories + storage + handlers).

## 9. Security Verification
No raw SQL/ORM/Python execution surface (catalog has no query fields — asserted by test); path traversal rejected at the StorageKey value object + storage adapter; no arbitrary filesystem paths (base path from settings only); no new permissions/roles; no secrets (validation scripts used only the local test database and were deleted); logs contain no sensitive data.

## 10. Migration Verification
SQLite chain: `test_identity_migration` (upgrade head → downgrade → upgrade) green. **Live PG roundtrip on a throwaway DB (created, validated, dropped):** upgrade head → 3 tables + 3 unique constraints present → downgrade one step → tables dropped → re-upgrade → handler smoke (store artifact → metadata → duplicate CONFLICT → begin/complete idempotency → duplicate detection returns stored result → artifact bytes retrieved) **PASSED**.

## 11. Idempotency Verification
First request PENDING · duplicate while PENDING → CONFLICT (in-flight protection) · COMPLETED duplicate → returns the stored result reference (duplicate=True) · FAILED → safe retry (new PENDING attempt, previous result cleared) · per-tenant uniqueness (same key independent across tenants) · cross-tenant completion → NOT_FOUND. Verified in unit + application + live PG smoke tests.

## 12. Explicit Proof T1–T7 Were NOT Implemented
- No template/version/definition models, no Jinja2/WeasyPrint/openpyxl dependencies (requirements.txt unchanged), no rendering/preview/print/Excel code, no asset/localization modules (T1).
- No report/form generation endpoints, no business data sources registered anywhere (T2).
- No official-document lifecycle/retention/audit-log tables (T3).
- No certificate/completion-policy/eligibility/numbering tables (T4).
- No receipt generation logic; Finance untouched (`payments`/contracts/invoices code diff = zero) (T5).
- No attendance-sheet code (T6). No verification tokens/QR (T7).
- Frontend: zero files changed (T0 authorized no frontend).

## 13. Final Git Audit
Changed files audited — every change classified **T0-authorized** (see §3). No application behavior outside T0 changed; BR-FIN-035 preserved (no payment mutation/rollback/creation); RBAC business permission matrix unchanged; tenant isolation preserved; v2.0.0 tag untouched; throwaway PG DB dropped; temporary validation scripts removed; no secrets.

## 14. Known Limitations
- Filesystem adapter is single-process oriented (no locking beyond O_EXCL) — fine for the Docker-volume-first deployment; S3 adapter deferred (TQ8).
- Catalog stores definitions only; retrieval services are registered in code (per TQ2) — no dynamic service loading.
- Idempotency is per-tenant-per-key; cross-operation key reuse is prevented by unique constraint per tenant.
- Storage metadata has no update path (by design — records are final once stored).
- **Test-count note for future phases:** `tests/domains/shared/test_framework_independence.py` parametrizes over every `app/domains/**/*.py` module at collection time — every future domain module adds one test case automatically (this is expected, not a regression).

## 15. Future-Phase Dependencies (documented, not implemented)
T1 needs: template/version/definition entities + Jinja2-class/WeasyPrint-class dependencies (+ Dockerfile pango/cairo packages) + template permission family (separate authorization). T2 needs: business typed sources + report permissions + openpyxl-class. T3 needs: audit log + snapshot structure + retention policy. T4 needs: Completion BC + certificate tables + certificate permissions. T5: Finance-owned receipt data service (additive). T6: roster source (Enrollment/Group). T7: token table + public endpoint. **Each phase requires its own explicit Implementation Authorization Act.**

## 16. Final Status

# ADR-045: RATIFIED · TECHNICAL DESIGN: RATIFIED · TQ1–TQ18: RATIFIED TECHNICAL DIRECTION
# T0: IMPLEMENTED · T0: TESTS PASS · T0: ACCEPTANCE GATES PASS
# T1–T7: NOT AUTHORIZED
# APPLICATION: T0 CHANGES ONLY · FINANCE: UNCHANGED · RBAC: BUSINESS PERMISSIONS UNCHANGED
# TENANT ISOLATION: PRESERVED · ADR-044: PRESERVED · BR-FIN-035: PRESERVED

**STOP.** Do NOT continue to T1. A separate explicit authorization is required for every subsequent phase.
