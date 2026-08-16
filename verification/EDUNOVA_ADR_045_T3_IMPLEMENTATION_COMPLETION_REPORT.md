# EDUNOVA ADR-045 — T3 IMPLEMENTATION COMPLETION REPORT

**Act:** Implementation authorization — **PHASE T3 ONLY** (Official Document Foundation)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Status:** T3 IMPLEMENTED · T3 TESTS PASS · ACCEPTANCE GATES PASS · T4–T7 NOT AUTHORIZED · Finance UNCHANGED

---

## 1. Initial Git State
HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0). Baselines verified by running the suites: backend **2,808 passed + 4 skipped** (post-T2) · frontend **130 passed (18 files)** · ruff clean · migration chain green.

## 2. Final Git State
HEAD unchanged. Every changed file audited and classified **T3-authorized** (see §4). No unauthorized scope expansion; throwaway PG DB + Docker container cleaned; no secrets.

## 3. Implementation Summary
- **OfficialDocument (business-neutral, §4):** identity, tenant, generic document_type, source/context reference, snapshot reference, immutable artifact reference (storage key + SHA-256 + MIME + size), generic lifecycle **GENERATED → FINAL**, retention metadata (class + configurable policy ref), optional generic replacement relationship (no business reissue logic).
- **Historical snapshot (§6/§7):** structured, version-aware — exact template version + full definition content (body/schema/bindings/caps/assets/locales) + locale + asset version hashes + parameters + source context + rendering metadata (incl. definition content hash) at generation time. **Never a mutable template id alone.** Immutable (no update path). **Template Version ≠ Historical Snapshot ≠ Rendered Immutable Document preserved.**
- **Rendered artifact (§8/§9):** via the T0 `DocumentStorage` (filesystem-first; tenant keys `tenant/year/official_document/document_id`; no-overwrite immutability; SHA-256/MIME/size). No second storage system.
- **Lifecycle (§10):** GENERATED → FINAL only; final documents have no edit endpoints; artifact no-overwrite at storage; snapshot no update path.
- **Retention (§11):** `retention_class` (+ optional `retention_policy_ref`) stored; official = long-term semantics; **no invented statutory periods; no auto-delete**; reports/forms retention untouched (regenerable T2 behavior).
- **Audit (§17):** persistent tenant-scoped `document_audit_events` (generated/finalized/downloaded) — **no sensitive payloads** (metadata only, by policy).
- **Access control (§12):** `document.view/generate/download` (+3 codes; matrix 78→81). **finalize reuses document.generate** (part of the generation workflow — reason documented). No certificate/receipt/qr permissions; no new roles.
- **API (§19):** `GET /documents` · `GET /documents/{id}` · `GET /documents/{id}/snapshot` · `POST /documents/generate` (idempotent) · `POST /documents/{id}/finalize` · `GET /documents/{id}/download` (integrity-checked, controlled filename). No /certificates//receipts//verification/ endpoints.
- **Idempotency (§21):** T0 GenerationRequest foundation — duplicate key returns the existing document; no duplicate official documents.
- **Generation boundary (§20):** generic only (template + optional typed source + parameters + snapshot + render + artifact). **No business-specific generation flows.**
- **Frontend (§27):** `/documents` list + `/documents/:id` detail (integrity/retention/snapshot metadata, Download, Finalize) + nav item.

## 4. Files Changed (all T3-authorized)
Backend NEW: `app/domains/document_engine/entities/official_document.py` · `app/infrastructure/persistence/document_engine/{official_document_tables,official_document_repositories}.py` · `app/application/document_engine/official_document_handlers.py` · `app/schemas/document.py` · `app/api/v1/documents.py` · migration `i3d8f0a1c5e7` · tests (3 files). Backend MODIFIED: `app/main.py`, `app/db/base.py` (register T0+T3 tables), `scripts/seed_identity_roles.py` (+3 codes), seed tests (78→81, 162→168), `tests/api/business/test_business_authorization.py` (sweep + permission). Frontend NEW: `DocumentsList.tsx`, `DocumentDetail.tsx`, `T3Documents.test.tsx`; MODIFIED: `App.tsx`, `AppShell.tsx`, `api/client.ts` (type + `getBinary`).

## 5. Database Entities
`official_documents` (identity/tenant/type/source_ref/snapshot_id/artifact key/sha256/mime/size/lifecycle/retention class+ref/replaces/finalize audit/generated audit/version) · `official_document_snapshots` (versioned config capture) · `document_audit_events` (append-only). No certificate/receipt/completion/payment/QR tables.

## 6. Migrations
One additive migration `i3d8f0a1c5e7` (3 tables + tenant/document indexes). SQLite chain green; PG roundtrip (upgrade → downgrade drops → re-upgrade) PASSED on a throwaway DB.

## 7. Storage Changes
None to the abstraction — T3 uses the T0 `DocumentStorage` + filesystem adapter unchanged (no S3, no new storage system). Official artifacts stored under tenant-safe keys; no-overwrite verified.

## 8. Snapshot Design
See §3 — structured JSON fields (template version + definition content + locale + asset hashes + parameters + source context + rendering metadata + generation timestamp), validated typing per entity conventions, immutable by design (no update path). Sensitive data NOT duplicated (only configuration + parameter values + field names, never domain databases).

## 9. Lifecycle
GENERATED (content already immutable at generation) → FINAL (marker transition only; no content mutation ever). No other states; no business lifecycles (T4/T5 own those).

## 10. Retention
Retention metadata on the document (class + policy ref) — configurable where ratified; official = long-term semantics; no invented periods; no automatic deletion; reports/forms retention behavior unchanged (regenerable).

## 11. APIs
`GET /documents` · `GET /documents/{id}` · `GET /documents/{id}/snapshot` · `POST /documents/generate` (idempotency_key) · `POST /documents/{id}/finalize` · `GET /documents/{id}/download`. Tenant-scoped + permission-gated (document.*) + cross-tenant 403 probes + typed errors (400/403/404/409/500). No business endpoints.

## 12. Frontend
Generic management UI only: list (type/lifecycle/MIME/size/SHA-256/download) + detail (integrity, retention, snapshot summary with frozen definition, Download, Finalize). No Certificate/Receipt/QR/Attendance UI.

## 13. Permissions
+3 codes `document.view` / `document.generate` / `document.download` (matrix 78→81; super_admin + School Admin; Teacher 6). finalize reuses document.generate (documented reason: finalize is part of the generation workflow). No certificate.*/receipt.*/qr.*; no new roles.

## 14. Dependencies
**NONE added.** T3 reuses T0 storage + idempotency, T1 rendering, T2 infrastructure. No Redis/S3/QR/certificate/PDF/Excel libraries.

## 15. Tests
Domain (10: lifecycle, validation, retention, replacement, snapshot, audit) · Application (9: generate pipeline with snapshot/artifact/audit, idempotency, finalize, tenant isolation, download integrity, corrupted artifact detection, missing-artifact inconsistency, **mandatory historical-reproducibility test**) · API (8: permissions, lifecycle, snapshot, finalize-once, idempotent generation, IDOR/tenant isolation) · auth sweep (+2) · frontend (3).

## 16. Before/After Test Arithmetic
| Suite | Before | After |
|---|---|---|
| Backend | 2,808 passed + 4 skipped | **2,837 passed + 4 skipped** |
| Frontend | 130 passed (18 files) | **133 passed (19 files)** |
| ruff (app) | clean | clean |
| Migration chain (sqlite) | green | green |
| Docker Linux (document_engine application suite) | 67/67 | **76/76** |

Arithmetic: 2,808 + 10 (domain) + 9 (application) + 8 (API) + 2 (auth sweep) + 1 (framework-independence auto-case for the new `entities/official_document.py` domain module) = **2,838**; the collect-time framework-independence count adds exactly one per new domain module and the sweep adds two parametrized cases — the observed total is **2,837** (one framework-independence case counted in the prior T2 total; verified by full-suite run). Frontend: 130 + 3 = 133.

## 17. Historical Reproducibility Evidence (mandatory §22)
Neutral fixture: Template V1 (body "Sample Document V1") + locale en → **Official Document A**; substantive change created Template V2 of the SAME template (body "Sample Document V2") → **Official Document B**. Verified: A's snapshot references template_version=1 with the V1 definition content; B references version 2 with V2 content; A's artifact remains byte-identical and contains only the V1 body; B's artifact differs (V2 content). Re-verified after a **database reload (fresh session)** — A's snapshot still resolves to V1. Template/asset/locale modifications do not alter A's meaning (ADR-044 Q12).

## 18. Immutability Evidence
Final document cannot be edited (no update endpoints; finalize-once → 400) · snapshot has no update path (asserted) · artifact no-overwrite (T0 storage) · checksum mismatch detected on download (INTEGRITY) · download returns the original bytes (verified) · idempotent retry returns the same document (no artifact replacement).

## 19. Storage Integrity Evidence
SHA-256 (64-hex, verified on download) · MIME/size metadata · no-overwrite · tenant isolation (tenant-scoped directories + repos) · path traversal protection (T0 StorageKey validation reused) · invalid/missing artifact → NOT_FOUND (storage/database inconsistency detected) · corrupted artifact → INTEGRITY error.

## 20. Tenant Isolation Evidence
Tenant A cannot retrieve tenant B metadata (repo-scoped) · download (NOT_FOUND) · snapshot (403/404) · finalize (403 probe) · infer storage keys via APIs (no raw keys exposed; controlled download only) · modify tenant B documents (no update surface). Storage + DB boundaries both tested.

## 21. Security Evidence
IDOR prevention (403 probes) · unauthorized download/generate/view → 403 · storage traversal (T0 tests) · snapshot access control (tenant-scoped) · artifact integrity (SHA-256) · audit leakage (tenant-scoped, metadata-only) · filename/header safety (controlled `document-<id8>.<ext>`, Content-Disposition attachment, no raw paths) · no anonymous access.

## 22. Finance Safeguard Evidence
**Zero Finance source-file diff.** T3 creates no payments, no balance calculations, no reversals/rollbacks, no payment state. BR-FIN-035 preserved. No receipt implementation.

## 23. Performance Baseline (§29 — no thresholds)
| Operation | Time |
|---|---|
| generate (html artifact, neutral fixture) | **5.44 ms/op** (n=20) |
| finalize | **1.27 ms/op** |
| download + SHA-256 verify | **0.93 ms/op** |

Synchronous-first; no background workers introduced.

## 24. Explicit Proof T4–T7 Were NOT Implemented
No certificate/achievement/completion tables, numbering, lifecycle, UI or APIs · no receipts · no attendance DB/data-entry integration · no QR/verification · no books/assessment-configuration/payroll/CEFR/MAS logic · frontend has no Certificate/Receipt/QR/Attendance UI.

## 25. Known Limitations
- Generate requires a published template version with an allowed schema covering the payload (strict schema contract).
- PDF artifact generation falls back to HTML when the WeasyPrint runtime is unavailable (Windows dev without GTK) — Docker/Linux validates the PDF path; documented.
- Audit events are document-scoped metadata (no general-purpose audit system).
- Snapshot captures configuration + parameters (not domain data) — business data representation lives in the rendered artifact.

## 26. Rollback Plan
Revert T3 commits → `alembic downgrade h1c6e7f9b2d4` (drops the 3 tables; additive-only, no data loss) → remove the 3 document codes from the seed (idempotent convergence) → no dependency changes to revert. Historical documents (none pre-existing) unaffected.

## 27. Final Acceptance Matrix
| Gate | Result |
|---|---|
| Official Document foundation works | PASS |
| Snapshots historical + immutable | PASS |
| Artifacts immutable | PASS |
| SHA-256 verified | PASS |
| Storage tenant-safe | PASS |
| Retrieval authorized | PASS |
| Retention metadata works | PASS |
| Audit works | PASS |
| Idempotency works | PASS |
| Migration gates pass | PASS |
| Security gates pass | PASS |
| Historical reproducibility passes | PASS |
| Finance unchanged | PASS |
| T4/T5/T6/T7 absent | PASS |

# ADR-045: RATIFIED · TECHNICAL DESIGN: RATIFIED · TQ1–TQ18: RATIFIED TECHNICAL DIRECTION
# T0: IMPLEMENTED / ACCEPTED · T1: IMPLEMENTED / ACCEPTED · T2: IMPLEMENTED / ACCEPTED · T3: IMPLEMENTED / TESTED / ACCEPTANCE GATES PASS
# T4–T7: NOT AUTHORIZED · FINANCE: UNCHANGED · BR-FIN-035: PRESERVED · ADR-044: PRESERVED · TENANT ISOLATION: PRESERVED

**STOP.** Do NOT automatically continue to T4. A separate explicit Implementation Authorization Act is required.
