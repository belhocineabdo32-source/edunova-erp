# EDUNOVA ADR-045 — IMPLEMENTATION AUTHORIZATION PROPOSAL (PRE-IMPLEMENTATION PLANNING)

**Status:** PROPOSAL ONLY — implementation NOT authorized
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Authoritative sources:** ADR-044 (ratified) · ADR-045 (ratified; Q1–Q17) · Technical Design (ratified) · Technical Design Ratification (annex) · TQ1–TQ18 Decision Register (ratified) · TQ1–TQ18 Consistency Report (PASS 18/18)
**Companion:** `verification/EDUNOVA_ADR_045_IMPLEMENTATION_PROPOSAL_REPORT.md`
**Hard rule:** NO implementation — no backend/frontend/database/migration/API/permission/dependency/Docker/Redis/storage/template/certificate/receipt/report/attendance-sheet changes.

---

## 1. Repository Audit (verified at HEAD — not assumed)
- **Backend:** FastAPI 0.141.1 · SQLAlchemy 2.0.51 (psycopg3, Postgres 17) · pydantic v2 · python-jose · pwdlib[argon2] · alembic. Layered domains/application/infrastructure/api; tenant-scoped repositories (ADR-028 §9); permission-gated routers; ConcurrencyToken versioning; identity RBAC (runtime roles, 64-code canonical matrix, custom roles via POST /api/v1/roles).
- **Frontend:** React 18 + react-router 6 + Vite 5; 55 routes; `ApiClient` (resolvePath: business routes root, identity under /api/v1); permission-gated nav/actions; established screen/form/table patterns.
- **Infrastructure:** docker-compose = postgres:17 + backend; named volume `edunova_pgdata`; **no Redis, no nginx, no object storage**; Dockerfile has **no pango/cairo system packages** (required for the PDF renderer class — see §22).
- **Dependencies:** requirements.txt has NO Jinja2-class/PDF/Excel/storage library (verified). No celery/redis.
- **Audit:** only the `AuditInfo` value object (created_by/updated_by on aggregates) — **no persisted business audit log** (engine phases T3+ introduce one as a dependency).
- **File handling:** none (no UploadFile/FileResponse/BytesIO). **Background processing:** none.

## 2. Authoritative Sources & Preservation
All ratified decisions are preserved and NOT reopened: ADR-044 Q1–Q17 (esp. Q10–Q12) · ADR-045 Q1–Q17 · TQ1–TQ18. Implementation details still open BY DESIGN (TQ6 numbering formats, TQ7 QR payload, TQ8 storage backend, TQ17 threshold numbers, API contracts, DB schema, renderer configuration) are marked **IMPLEMENTATION-LEVEL OPEN** — they are not governance decisions and are not silently resolved by this proposal.

## 3. Domain Impact Summary
| Domain | Impact |
|---|---|
| Academic/Enrollment/Group/Attendance/Finance/Assessment/Books/Payroll | **Consumed only** — zero ownership change (BR-FIN-035, attendance authority, academic authority preserved) |
| Identity/RBAC | Hosts future permission families (TQ18 design — NOT created by any phase without separate authorization per family) |
| New: Document & Report Engine BC | Templates, template versions/definitions, data-source catalog, document instances/metadata, storage, rendering, exports, assets, verification |
| New: Completion BC (T4) | Completion policies + evaluator (school-configurable, no universal rule) |

## 4. Proposed Phases — Validation of the Candidate T0–T7
The candidate phases were validated against the repository dependency graph (Technical Design §AJ/§AN):
- **T0–T7 kept as proposed** (structure matches the dependency graph).
- **Two clarifications:** (a) **T6 (Attendance Sheets) depends on T1+T2 only, not T3** — the sheet is an OPERATIONAL_FORM (regenerable category, no immutable storage required); it may execute in parallel with T3. (b) **T5 (Receipts) requires T3 first** (immutable official-document storage + snapshot) — Finance integration is additive and consumes the Finance payment-confirmation event/query only.
- Every phase below lists: dependencies · models · migrations · services/repositories · APIs · permissions · frontend · tests.

## 5. Phase T0 — Engine Foundations
- **In scope:** document engine package structure (`app/domains/document_engine/…` per repository conventions); storage abstraction (interface + filesystem adapter on a Docker volume); document metadata model; data-source catalog definitions; typed-binding primitives; rendering/export/asset/localization abstraction interfaces; idempotency primitives (deterministic generation keys); audit integration seam.
- **Dependencies:** none new (abstraction-only). **Models:** `document_definitions` (catalog), `document_metadata` (id/tenant/type/key/sha256/mime/size/immutable flags) — future. **Migrations:** metadata + catalog tables (additive, data-preserving). **Services/repos:** storage adapter, metadata repository (tenant-scoped). **APIs:** none (or minimal internal). **Permissions:** none. **Tests:** storage round-trip, tenant key isolation, idempotency-key primitives.

## 6. Phase T1 — Template + Rendering Engine
- **In scope (TQ1/TQ10/TQ14/TQ15/TQ16):** `templates` (tenant-owned, active/inactive), `template_versions` (draft/published, effective_from optional), `template_definitions` (HTML body + allowed-data-schema + field bindings + output capabilities + asset references + localization variants); strict Jinja2-class rendering with autoescape; WeasyPrint-class PDF (CSS Paged Media: A4/orientation/margins/headers/footers/page numbers/RTL/Arabic via Unicode fonts); browser preview (same template/data, PREVIEW watermark, never persisted); browser print (manual); template validation at publish (compile + binding schema check); tenant asset library + controlled references (TQ15); localization variants (generic locale keys — TQ14).
- **Preserved:** Template Version ≠ Historical Snapshot ≠ Rendered Document (ADR-044 Q12).
- **Dependencies:** Jinja2-class (BSD-3), WeasyPrint-class (BSD-3) + system packages (pango/cairo/gdk-pixbuf — Dockerfile change; Windows-dev caveat §22). **Models:** templates, template_versions, template_definitions, assets, asset_versions. **Migrations:** yes (additive). **APIs:** templates CRUD + versions publish/preview. **Permissions:** template.view/create/update/publish/retire (TQ18 — created only under separate authorization). **Frontend:** Template Management (list/edit/versioning/preview) + Asset Library. **Tests:** rendering golden tests, RTL sample, validation rejects, preview-never-persists.

## 7. Phase T2 — Reports + Operational Forms
- **In scope (TQ2):** central typed data-source catalog; first sources: Students, Groups, Enrollments (domain-owned retrieval services); typed parameters (IDs/date ranges — validated, tenant-scoped); outputs: PDF/print/preview/Excel (TQ11 via structured exporter); Report Center UI. Financial reports deferred to a later authorized source (Finance source added when authorized).
- **Models:** data-source catalog rows (definition metadata only). **Migrations:** catalog table. **APIs:** report generation/preview endpoints (per §19). **Permissions:** report.view/generate/export (TQ18 — separate authorization). **Frontend:** Report Center (parameter forms → preview → print/download). **Tests:** typed-source contract tests, parameter validation, tenant scoping, Excel export golden test.

## 8. Phase T3 — Official Document Foundation
- **In scope (TQ4/TQ8/TQ9/TQ13):** OFFICIAL_DOCUMENT lifecycle base; immutable final storage (SHA-256 verified, MIME/size, immutable metadata); historical snapshot structure (structured context — not a DB copy); template/asset/localization version references at issue time; persisted business audit (TQ13 required events); download permission-gated; category-based retention (official = long-term/no auto-delete; reports/forms = configurable policy row).
- **Models:** document_instances, document_snapshots, audit_events (new persisted log). **Migrations:** yes (additive). **APIs:** document instance retrieval/download. **Permissions:** document.view/generate/download (TQ18 — separate authorization). **Frontend:** Document Preview (shared) + audit view. **Tests:** immutability (overwrite rejected), checksum verification, snapshot isolation (config change after issue does not alter snapshot), audit completeness.

## 9. Phase T4 — Certificates / Attestations
- **In scope (TQ3/TQ5/TQ6 + Q4–Q11):** **Completion BC** — completion_policies (schema-driven, versioned, effective-dated, school-configurable — no universal rule) + completion evaluator (evaluates configured policy against academic/attendance/assessment data via their domain services); achievement contexts (academic level completion, course/workshop/training completion — polymorphic, **no Level FK**); certificate/attestation records (draft → issued → revoked/reissued; reissue = new record referencing original — TQ5); school-chosen level eligibility (Q6); optional per-type numbering sequences (TQ6 — format impl-level open); full historical snapshot (Q11); immutable rendered document (Q14); issuance UI + history.
- **Models:** completion_policies + versions, achievement_contexts, certificates/attestations, numbering_sequences. **Migrations:** yes (additive, Completion BC + certificate tables). **APIs:** certificate issue/revoke/reissue/view/list. **Permissions:** certificate.view/issue/revoke/reissue (TQ18 — separate authorization). **Frontend:** Certificate Issuance (eligibility-driven) + Certificate History. **Tests:** policy evaluation (no universal rule), eligibility matrix, reissue chain integrity, snapshot immutability, tenant isolation.

## 10. Phase T5 — Payment Receipts
- **In scope (Q12, BR-FIN-035):** Finance-owned receipt data service (`get_payment_receipt_data(payment_id)` — Finance BC owns retrieval); receipt generation triggered by payment confirmation (event/query); immutable receipt stored (T3); **manual print only**; idempotent (receipt identity = payment_id + template version); retryable generation workflow; **rendering failure never mutates/rolls back a committed payment**; no duplicate financial transactions.
- **Models:** receipt instances (via document_instances + receipt-type metadata). **Migrations:** none beyond T3 (or minor). **APIs:** receipt generation/retrieval. **Permissions:** document.generate/download (TQ18). **Frontend:** post-confirm receipt preview + manual print button (existing Finance screens gain an action). **Tests:** idempotent re-generation returns same instance, payment untouched on render failure, retry path, manual-print-only UX.

## 11. Phase T6 — Attendance Operational Forms
- **In scope (Q13):** typed roster data source (Group → current enrolled students, ordered by enrollment join date then name — school-adjustable); sheet layout: school identity, subject, program, curriculum, level, group, teacher, configurable session/date columns (never universal counts); preview + print; regenerable (retention configurable). **Sheet ≠ attendance database** — no write-back semantics.
- **Depends on T1+T2 only (parallel with T3 allowed).** **Models:** none beyond T2 (layout via template). **Migrations:** none. **APIs:** sheet generation/preview. **Permissions:** document.generate (TQ18). **Frontend:** Group → Attendance Sheet action. **Tests:** roster correctness (new/withdrawn students), layout configurability, print-only output, no attendance writes.

## 12. Phase T7 — QR Verification (optional)
- **In scope (Q10/TQ7):** opaque high-entropy tokens (`secrets.token_urlsafe(32)`-class, hashed at rest); optional QR; public minimal-info endpoint (name as printed, document type, issue date, status); revoked/reissued handling; rate limiting; tenant-scoped; privacy (no DOB/address/phone); audit (verification performed). **Payload/URL details: IMPLEMENTATION-LEVEL OPEN.**
- **Models:** verification tokens. **Migrations:** minor. **APIs:** GET /verify/{token}. **Permissions:** none (public by design) — rate-limited. **Frontend:** verification page (optional). **Tests:** token non-guessability, revoked status, rate limit, minimal payload, tenant isolation.

## 13. Excel (TQ11/TQ16)
Typed data → Excel schema → structured exporter (openpyxl-class, MIT) → XLSX. Columns/rows/headers/formatting/dates/currency/multi-sheet where justified; **controlled schema-defined formulas only** (no arbitrary user formulas; values written as typed strings/numbers — no formula injection). Separate from the PDF path (HTML→Excel is NOT used). **openpyxl NOT installed by this proposal.**

## 14. Storage (TQ8/TQ9)
Storage abstraction → filesystem adapter on a Docker volume initially → S3-compatible adapter later. Object keys `tenant/year/document_type/document_id`; **metadata authoritative** (key ≠ identity); SHA-256 checksum verified on read; MIME/size/created_at/immutable metadata; retention per category (official long-term; reports/forms configurable). Backend choice (filesystem vs S3) = IMPLEMENTATION-LEVEL OPEN (TQ8).

## 15. Background Processing (TQ12/TQ17)
Synchronous-first; background only above multi-factor thresholds (record count, document count, estimated render size, Excel row count, estimated processing time). **No arbitrary numbers now** — thresholds calibrated by benchmarking during T2/T3 implementation validation. **No Redis installed.**

## 16. RBAC (TQ18 — design only)
Future permission families (each created ONLY under separate authorization, added to the canonical matrix per convention):
- Template: `template.view` `template.create` `template.update` `template.publish` `template.retire`
- Certificate: `certificate.view` `certificate.issue` `certificate.revoke` `certificate.reissue`
- Document: `document.view` `document.generate` `document.download`
- Report: `report.view` `report.generate` `report.export`
Hosted by existing runtime custom roles (School Admin/Custom Roles delegation preserved). **No permission created, no role modified, matrix unchanged.**

## 17. Frontend Plan (per phase)
| Feature | Route (proposed) | Permission (future) | Phase |
|---|---|---|---|
| Template Management + versions + preview | `/config/templates` … | template.view/update/publish | T1 |
| Asset Library | `/config/assets` | template.update | T1 |
| Report Center (params → preview → print/download) | `/reports` … | report.view/generate/export | T2 |
| Document Preview (shared) | `/documents/:id/preview` | document.view | T3 |
| Certificate Issuance + History | `/certificates` … | certificate.view/issue/revoke/reissue | T4 |
| Receipt preview + manual print | `/finance/invoices/:id` action | document.generate | T5 |
| Attendance Sheet action | `/groups/:id` action | document.generate | T6 |
| Verification page (optional) | `/verify/:token` | public (rate-limited) | T7 |
All follow existing React patterns (screens, forms, permission gates, ApiClient); no new framework.

## 18. API Plan (proposed surface — NOT created)
| Group | Method + Path (proposed) | Purpose | Permission (future) | Idempotency | Audit |
|---|---|---|---|---|---|
| Templates | GET/POST /templates · GET/PUT/DELETE /templates/{id} | template CRUD | template.* | create: code-unique | created/published/retired |
| Template versions | POST /templates/{id}/versions · POST …/publish · GET …/versions/{v} | versioning | template.publish | publish: version id | published |
| Reports | POST /reports/{type}/generate · GET /reports/{type}/preview | typed generation/preview | report.generate | generation key | recommended |
| Documents | POST /documents/{type}/generate · GET /documents/{id} · GET /documents/{id}/download | forms + official instances | document.generate/view/download | generation key | generated/downloaded |
| Certificates | POST /certificates/issue · POST /certificates/{id}/revoke · POST /certificates/{id}/reissue · GET /certificates… | issuance lifecycle | certificate.* | issue key (context+template) | issued/revoked/reissued |
| Receipts | POST /receipts/generate (payment_id) · GET /receipts/{id} | receipt generation/retrieval | document.generate/view | payment_id+template | generated/downloaded |
| Attendance forms | POST /attendance-sheets/generate (group_id) · GET /attendance-sheets/{id} | sheet generation | document.generate | group+date key | recommended |
| Exports | GET /exports/{id}.xlsx/.pdf | output download | per category | — | per category |
| Verification | GET /verify/{token} | minimal public verification | public | token | verification performed |
| Assets | GET/POST /assets · GET/POST /assets/{id}/versions | asset library | template.update | — | recommended |
| Data sources | GET /data-sources (catalog) | discoverable typed sources | report.view | — | — |
All endpoints: tenant-scoped (JWT), permission-gated, typed parameters, errors per existing mapping (400/403/404/409), tenant from `get_current_tenant`.

## 19. Database Plan (future entities — NOT created)
| Entity | Ownership | Tenant | Lifecycle | Relationships | Historical requirements |
|---|---|---|---|---|---|
| templates | Engine | yes | active/inactive | 1→N versions | versioned (Q12) |
| template_versions | Engine | yes | draft/published | → definition | immutable once published |
| template_definitions | Engine | yes | versioned | body+schema+bindings+assets+locales | referenced by snapshots |
| data_source catalog | Engine | yes (definitions may be per-tenant or shared+tenant-overridable — impl-level) | active/inactive | → typed services | — |
| document_instances | Engine | yes | category lifecycle | → template version, storage metadata | immutable official |
| document_snapshots | Engine | yes | immutable | → instance | full context at issue (Q11) |
| storage metadata | Engine | yes | immutable | → instance | checksum/MIME/size |
| assets + asset_versions | Tenant | yes | versioned | → template refs | versions compatible with historical docs (TQ15) |
| certificates/attestations | Engine/Completion | yes | Draft→Issued→Revoked/Reissued | → achievement context, snapshot, template, numbering | original→replacement (TQ5) |
| completion_policies + versions | Completion | yes | active/effective-dated | → academic/attendance/assessment refs | versioned (Q12) |
| numbering_sequences | Engine | yes | per type | → issued docs | per-type independent (TQ6) |
| verification_tokens | Engine | yes | issued/revoked | → certificate | hashed at rest |
| audit_events | Engine (shared) | yes | append-only | → actor, tenant, entity | required events (TQ13) |

## 20. Migration Plan (per phase — no migrations written)
| Phase | Migration | Why | Dependencies | Preservation/Rollback |
|---|---|---|---|---|
| T0 | metadata + catalog tables | engine foundation | — | additive; downgrade drops new tables only |
| T1 | templates/versions/definitions/assets | template system | T0 | additive; version data preserved |
| T2 | data-source catalog rows (seed) | typed sources | T0 | idempotent seed |
| T3 | document_instances/snapshots/audit_events | official docs + audit | T0–T2 | additive; immutability enforced at app+DB |
| T4 | completion policies/contexts/certificates/sequences | certificates | T3 | additive; reissue chain preserved on downgrade |
| T5 | (none beyond T3) | receipts | T3 | — |
| T6 | (none beyond T2) | sheets | T2 | — |
| T7 | verification tokens | QR | T4 | additive; tokens revoked on downgrade |
All migrations follow the additive conventions (tenant_id/version columns, data-preserving backfills, PG + sqlite batch paths).

## 21. Dependency Plan (NOT installed)
| Dependency | Purpose | License | Runtime | Docker | Windows dev | Linux prod | Security |
|---|---|---|---|---|---|---|---|
| Jinja2-class | strict HTML templating | BSD-3 | in-process | pure-Python | fine | fine | autoescape; no arbitrary execution |
| WeasyPrint-class | HTML/CSS→PDF | BSD-3 | in-process (Pango) | needs pango/cairo/gdk-pixbuf system packages (Dockerfile change) | needs GTK/Pango runtime (caveat: prefer Docker for PDF dev) | standard apt packages | no external service; sandboxed rendering |
| openpyxl-class | structured XLSX | MIT | in-process | fine | fine | fine | typed values; controlled formulas only |
Fonts: bundled OFL fonts (e.g., Noto) for Arabic/French/RTL — licensing noted. No dependency installed by this proposal; the Dockerfile system-package change is part of the future T1 implementation authorization.

## 22. Implementation Order (dependency graph — not authorization)
```
T0 Foundations (storage abstraction → document metadata → catalog → typed bindings → idempotency)
  ↓
T1 Template + Rendering (templates/versions/definitions → Jinja2-class → WeasyPrint-class → preview/print → assets → localization)
  ↓
T2 Reports + Operational Forms (typed data sources → parameters → PDF/print/Excel outputs → Report Center)
  ├──→ T3 Official Document Foundation (immutable storage → snapshots → audit → download/retention)
  │        ├──→ T5 Payment Receipts (Finance source → idempotent generation → manual print)
  │        └──→ T4 Certificates (Completion BC → eligibility → lifecycle → numbering → snapshot → issuance UI)
  │                 └──→ T7 QR Verification (tokens → endpoint → rate limiting)
  └──→ T6 Attendance Sheets (roster source → configurable layout) — parallel with T3 (depends on T1+T2 only)
```
T6 may run in parallel with T3 (dependency clarification §4). Phases are proposals only.

## 23. Testing / Gates Plan (per phase)
Per-phase: backend unit (domain/app), API integration (tenant isolation, permissions, errors), migration chain (sqlite + PG roundtrip on throwaway DB), frontend component tests (screens/forms/permission gates), typecheck + ruff + build. Full-suite regression after each phase (current baselines: backend 2,633 · frontend 115). Golden tests for rendering (PDF/Excel), immutability (overwrite rejected), snapshot isolation (config change post-issue), idempotency (re-generation same instance), receipt payment-safety (render failure → payment untouched). Benchmarking for TQ17 thresholds during T2/T3.

## 24. Rollback Strategy
Per-phase: additive migrations with downgrades; feature-flagged endpoints; no destructive data changes; official-document immutability never weakened on downgrade (records preserved); Finance integration additive (no Finance schema change); rollback = revert the phase's commits + downgrade its migrations (throwaway-DB validation before each phase).

## 25. Acceptance Criteria (per phase, summarized)
T0: storage round-trip + tenant key isolation + idempotency primitives pass. T1: template CRUD/versioning; preview never persists; PDF golden tests (A4/RTL/Arabic); validation rejects malformed bindings. T2: typed sources only (no SQL surface); parameter validation; Excel golden; tenant isolation. T3: immutable storage (overwrite rejected); snapshot isolation test; audit events recorded. T4: policy evaluation (no universal rule); eligibility matrix; reissue chain; snapshot immutability. T5: idempotent receipt; payment untouched on failure; manual print only. T6: roster correctness; no attendance writes. T7: token non-guessability; revoked handling; rate limiting.

## 26. Explicit Exclusions
No changes to: Academic (Subject/Program/Curriculum/Level/Scope), Enrollment, Group, Attendance, Finance, Assessment, Books, Payroll, existing RBAC matrix/roles, tenant isolation, JWT, Docker services (except the future T1 system-package addition), Postgres, Redis (not introduced). No public verification endpoint before T7 authorization. No permission created by any phase without separate authorization.

## 27. Open Implementation-Level Items
TQ6 numbering formats · TQ7 QR payload/URL · TQ8 storage backend (filesystem vs S3) · TQ17 exact thresholds (benchmark-calibrated) · API contracts · DB schema · renderer configuration. **IMPLEMENTATION-LEVEL OPEN — not reopened governance.**

## 28. Final Status

# IMPLEMENTATION AUTHORIZATION PROPOSAL = COMPLETE (PROPOSAL ONLY)
# ADR-045: RATIFIED · Q1–Q17: RATIFIED DIRECTION · TECHNICAL DESIGN + TQ1–TQ18: RATIFIED
# IMPLEMENTATION: NOT AUTHORIZED — THIS ACT AUTHORIZES NOTHING
# APPLICATION: NO CHANGES · DEPENDENCIES: NOT INSTALLED · MIGRATIONS: NOT CREATED · APIS: NOT CREATED · PERMISSIONS: NOT CREATED
# ADR-044: PRESERVED · BR-FIN-035: PRESERVED · TENANT ISOLATION: PRESERVED

**STOP.** This proposal requires a separate explicit IMPLEMENTATION AUTHORIZATION ACT per phase before any implementation.
