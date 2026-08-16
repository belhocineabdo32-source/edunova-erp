# EDUNOVA ADR-045 — TECHNICAL DESIGN — GENERIC DOCUMENT & REPORT ENGINE

**Status:** TECHNICAL DESIGN — PROPOSED · NOT IMPLEMENTED
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Governing:** ADR-045 RATIFIED (architecture direction; Q1–Q17 DECIDED) · ADR-044 (Q12 historical preservation) · ADR-021/031/034 (freezes) · BR-FIN-035
**Companion:** `verification/EDUNOVA_ADR_045_TECHNICAL_DESIGN_REPORT.md` (evidence/audit) · `docs/architecture/EDUNOVA_DOCUMENT_REPORT_ENGINE_TECHNICAL_DESIGN.md` (recommended-stack appendix)
**Mode:** DESIGN ONLY — no implementation, no dependencies, no migrations, no application changes

---

## A. Scope
Transform the ratified ADR-045 decisions (Q1–Q17) into a concrete technical design precise enough that a future Implementation Authorization Act can reference it without reopening business decisions. Answers HOW, not WHEN/WHETHER. Every recommendation is **TECHNICAL RECOMMENDATION — NOT a ratified decision and NOT implementation authorization.**

## B. Current Architecture Baseline (verified at HEAD)
- **Backend:** FastAPI 0.141.1 + SQLAlchemy 2.0.51 (psycopg3, Postgres 17 via Docker) + pydantic v2 + python-jose + pwdlib/argon2 + alembic. Layered: `domains/` (aggregates, events, repositories contracts) → `application/` (commands/handlers/DTOs/queries) → `infrastructure/persistence/` (core tables, tenant-scoped repos) → `api/v1/` routers (permission-gated via `require_permission`, tenant from JWT via `get_current_tenant`). ConcurrencyToken versioning on aggregates; tenant = school 1:1 (ADR-027); tenant-scoped repositories refuse unscoped writes (ADR-028 §9).
- **Settings:** `app/core/config.py` — pydantic-settings BaseSettings (APP_NAME, DEBUG, JWT_ISSUER/AUDIENCE, CORS_ORIGINS, DATABASE_URL, TEST_DATABASE_URL).
- **File handling:** NONE — no UploadFile/FileResponse/StreamingResponse/BytesIO anywhere in `app/` (verified).
- **Background processing:** NONE — no celery/redis client/BackgroundTasks; only a comment seam in the identity permission-provider (Redis/in-memory cache possible later).
- **Frontend:** React 18 + react-router 6 + Vite 5 + vitest + playwright (dev only). No print/export code (verified). API client: single `ApiClient` with `resolvePath` (business routes root-mounted; identity under `/api/v1`).
- **Infrastructure:** docker-compose: `postgres:17` + backend only; named volume `edunova_pgdata`; **no Redis, no nginx, no object storage**. Dev on Windows; production assumed Linux.
- **Dependencies:** requirements.txt has NO PDF/Excel/template/report/storage library (verified).

## C. Current Capability Matrix (verified)
| Capability | Current Backend | Current Frontend | Current Infra | Reuse Candidate | Gap |
|---|---|---|---|---|---|
| PDF generation | NONE | NONE | — | — | MISSING |
| Excel generation | NONE | NONE | — | — | MISSING |
| Browser print | NONE (no print code) | NONE (no window.print) | — | browser print API (free) | MISSING |
| File storage / object storage | NONE | NONE | Docker named volume only | volume + abstraction | MISSING |
| Template rendering / HTML templating | NONE | React/JSX (not a doc template engine) | — | Jinja2-class (new dep) | MISSING |
| Report/document generation | NONE (0 endpoints) | NONE | — | — | MISSING |
| Background jobs | NONE | — | no Redis | sync-first; Redis later | MISSING |
| File downloads | NONE | NONE | — | FastAPI FileResponse | MISSING |
| Authentication | JWT (identity API) | AuthContext | — | EXISTING | — |
| RBAC | runtime roles + per-domain codes (64) | permission-gated nav/actions | — | EXISTING (hosts future families) | future families |
| Tenant isolation | tenant-scoped repos (ADR-028 §9) | backend-authoritative | — | EXISTING | — |
| Audit logging | domain events (in-memory publisher) | — | — | event pattern (no persistence) | MISSING (persisted audit) |
| Versioning | ConcurrencyToken on aggregates | — | — | pattern reusable | template/definition versioning MISSING |

## D. Technology Evaluation (Q17 — performed now as analysis; NOT a ratification)
| Criterion | A. HTML/CSS→PDF (WeasyPrint-class) | B. FastReport | C. JasperReports | D. ReportLab | E. Browser-native print |
|---|---|---|---|---|---|
| Python/FastAPI fit | excellent (in-process lib) | poor (.NET service) | medium (Java service) | excellent | n/a (client) |
| Template designer | HTML/CSS (any editor) | rich designer | Jaspersoft Studio | none (code) | browser devtools |
| HTML/CSS support | full (CSS paged media) | partial | partial | none | full |
| PDF quality | good (A4/landscape/headers/footers/PN) | excellent | excellent | excellent | via print dialog |
| Arabic/French/RTL | yes (Unicode fonts + direction CSS) | yes | yes | manual shaping work | yes |
| Tables/images | yes | yes | yes | manual | yes |
| Excel | separate (openpyxl) | yes | yes | limited | no |
| Preview | HTML in browser | yes | yes | PDF only | native |
| Docker/Linux | yes | heavy | heavy (JVM) | yes | Chromium class (heavier) |
| Windows dev | yes | yes | yes | yes | yes |
| Licensing | BSD-3 (WeasyPrint) | commercial | AGPL/commercial | BSD/commercial | free |
| Tenant safety | in-process, no external service | external trust boundary | external | in-process | client-side |
| Complexity | low–medium | high | high | medium | low |

**Evaluation outcome:** for the current FastAPI + React + Docker stack, **HTML/CSS → PDF (WeasyPrint-class) + browser-print preview + openpyxl for Excel** is the most stack-coherent architecture; FastReport is rejected (external .NET service, commercial licensing, poor Python fit); JasperReports rejected (JVM service, AGPL); ReportLab rejected as the PRIMARY template path (no designer, code-driven — unsuitable for tenant-configurable templates, though acceptable as a fallback for fixed-format outputs); browser print alone insufficient (no server-side PDF/Excel). **This is a TECHNICAL RECOMMENDATION — no library is ratified; Q17 remains GOVERNANCE-REQUIRED until a separate technical review ratifies the stack.**

## E. Recommended Stack (RECOMMENDED — not implemented)
- **Template technology:** HTML/CSS templates (Jinja2-class rendering of HTML fragments with strict autoescaping; full HTML/CSS for paged media) — tenant-configurable, human-editable, no designer lock-in.
- **PDF renderer:** WeasyPrint-class in-process renderer (CSS Paged Media: `@page` size/orientation/margins, headers/footers/page numbers via counters, RTL via CSS direction + Unicode fonts). Fallback consideration: Chromium-class renderer if fidelity requirements grow (heavier ops cost — decision point for Technical Review).
- **Print strategy:** browser print — preview renders the SAME template as HTML/PDF; user prints via `window.print()` / PDF viewer print. **No server-side printer integration** (no coupling to physical printers).
- **Excel strategy:** structured exporter via openpyxl-class library (typed column/row/header/date/currency formatting; multi-sheet where justified; no formulas unless later justified). Separate from PDF path — HTML→Excel is NOT used.
- **Storage strategy:** storage abstraction (interface) with a local-filesystem adapter backed by a Docker volume (production-viable for the current deployment) + a future S3-compatible adapter; immutable object keys `{tenant_id}/{document_type}/{yyyy}/{mm}/{document_id}.{ext}`; metadata (checksum SHA-256, MIME, size, created_at, immutable flag) in Postgres. **Postgres bytea rejected** (bloat, backup weight, no streaming).
- **Background processing:** synchronous-first; no Redis initially. Redis/queue only if/when batch/async generation thresholds are hit (see §AD) — a future infra decision, not in this design's implementation path.
- **Verification (Q10, optional):** opaque high-entropy verification token (`secrets.token_urlsafe(32)`), stored hashed; optional QR; public endpoint returns MINIMAL info (name, document type, issued date, status) — no DOB/address/phone; revoked status honored; rate limiting; tenant-scoped. Details remain OPEN per Q10.

## F. Template Architecture
Proposed conceptual model (future schema; NOT implemented):
```
Tenant (school) → DocumentType → Template → TemplateVersion → TemplateDefinition
```
- **DocumentType:** typed catalog entry (REPORT / OPERATIONAL_FORM / OFFICIAL_DOCUMENT per Q1 distinction; e.g., student_list, attendance_sheet, payment_receipt, certificate, attestation). Types are the seam between engine and business semantics — never merged into one business object.
- **Template:** tenant-owned (Q2), code-unique per tenant, active/inactive boolean (repository lifecycle convention), audit fields (created_by/updated_by — supports Q3 authorization), zero or more TemplateVersions.
- **TemplateVersion:** immutable body once published; draft/published status; effective_from optional (ADR-044 Q11 pattern); created_by; supersedes previous version. Rollback = new version pointing to a prior body (never mutation).
- **TemplateDefinition:** the actual content — HTML body (or Excel definition), data-binding manifest (§H), output capabilities (pdf/print/excel per Q16), asset references (§AC), localization variants (optional per §AB).
- **Why versioning is needed:** Q11/Q14 — issued documents reference the exact version used; V2 changes must never alter V1-issued documents.

## G. Template Versioning (distinguish three things — explicit)
1. **Template Version** — configuration entity (V1, V2, V3…); referenced by issue time.
2. **Historical Snapshot** (Q11) — captured context/data at issuance, stored on the issued document instance (§U).
3. **Rendered Immutable Document** (Q14) — the final rendered file stored immutably (§V).
Certificate X issued under V1: future V2/V3 template changes cannot change X because X stores its template-version reference + snapshot + rendered file. These three are NOT the same thing and are NOT interchangeable.

## H. Template Data Binding (safe by construction)
- **No arbitrary Python execution, no arbitrary SQL, no unrestricted filesystem access** (Q15 + threat model §AK).
- Typed binding: each TemplateVersion declares an **Allowed Data Schema** (JSON Schema–style): fields with names/types/formats. A **Field Binding** maps template placeholders (`{{student.full_name}}`) to typed values.
- Engine renders ONLY from the bound typed payload produced by an authorized Data Source (§I) — templates never query.
- Formatting: per-field (date, currency, number, null-handling, localized formats), conditional sections (`{% if %}`, with no arbitrary expressions beyond the declared schema), repeated collections (tables/rows), images via controlled asset references only (§AC).
- Validation: template compile/validation on save (draft) — malformed bindings rejected before publish.

## I. Typed Data Sources (Q15 — predefined/typed/tenant-scoped)
- `DataSourceDefinition` catalog (future): each entry declares the typed result schema, allowed parameters, tenant scope, authorization requirement, and the **domain-owned retrieval service** it calls.
- **Domain owns data retrieval semantics:** e.g., Finance owns `get_payment_receipt_data(payment_id)`; Attendance/Enrollment own sheet roster retrieval; Completion (future) owns certificate context. The engine orchestrates authorized retrieval and never computes domain values (no payment totals, no eligibility).
- Prohibited: raw SQL, arbitrary ORM queries, arbitrary Python, direct table access from the engine.
- Candidate sources (future catalog): Students, Groups, Enrollments, Attendance, Payments/Finance, Academic configuration (program/curriculum/level/scope), School configuration (identity/branding), Completion (future), Employees (future HR).

## J. Parameters (typed/validated/authorized/tenant-scoped)
- Per-template typed parameter set (Student/Group/Level/Program/Curriculum/Subject IDs, Date From/To, Payment ID, etc.) — declared in the DataSourceDefinition.
- Validation by type + reference existence (same-tenant, using existing repository patterns); authorization per permission (Q3/Q4 families); NO arbitrary query expressions. MAS example values (Group=EN-M3/7, Period=September) are school data, not engine rules.

## K. Rendering Pipeline (proposed)
```
Request → Authorization (Q3/Q4 families + domain permissions)
       → Parameter validation → Data Source resolution (tenant-scoped)
       → Typed payload binding → Template Version resolution (effective at T)
       → Render (HTML→PDF / HTML preview / Excel exporter)
       → Output adapter → Storage (official only) / Download / Preview / Print
```
- **Synchronous** by default: small/medium outputs (reports, receipts, sheets, single certificates) render in-request (FastAPI runs render in threadpool — CPU-bound libs).
- **Asynchronous (future):** only for large exports/batches (thresholds §AD) via a future queue — no background infra in the initial implementation.

## L. Preview
- Renders the SAME template version and SAME data source as final output (fidelity), but: **never persists, never issues, no document instance, no official semantics**. Preview response flagged `preview=true`; Certificate/Receipt previews carry a visible "PREVIEW — NOT OFFICIAL" watermark rendered from the template's preview mode (template-level, not a separate engine rule). Preview must NOT accidentally create a Certificate/Receipt/Official Document (no issuance side effects).

## M. Print (Q16)
- **Recommended: browser print.** Preview (HTML or PDF) → user triggers print (`window.print()` or the PDF viewer's print). Manual-only (Q12: receipt printing is a user action, never forced).
- Server printer integration (CUPS/IPP/OS APIs) explicitly NOT recommended — no physical-printer coupling unless a future requirement mandates it (then evaluated separately).

## N. PDF
- Requirements: A4 default + configurable page size/orientation (template `@page`), margins, headers/footers, page numbers (CSS counters), tables, images/logos, Arabic/French, RTL (`direction: rtl` + Unicode fonts), font embedding.
- Risks (documented): font availability for Arabic shaping (bundled fonts needed — licensing per font), complex table pagination (CSS paged media limitations — mitigate with repeatable headers via `thead`), WeasyPrint performance on very large documents (threadpool + size limits), Windows-dev vs Linux-prod font rendering differences (embed fonts in templates).
- No implementation in this Act.

## O. Excel
- Structured exporter (openpyxl-class, permissive MIT license): typed rows/columns, header styling, date/currency formats, optional multi-sheet; formulas only if later justified (not default — safer).
- Separate pipeline from PDF (do NOT render HTML→Excel). Tenant-safe: data comes only from typed sources; cell values typed; no formula injection from user data (write values as strings/numbers, never raw `=...` from data).

## P. Document Categories (Q1 — distinct business semantics)
| Aspect | REPORT | OPERATIONAL_FORM | OFFICIAL_DOCUMENT |
|---|---|---|---|
| Examples | student list, payment report | attendance sheet, intake form | receipt, certificate, attestation |
| Lifecycle | regenerate on demand | generate per use | Draft → Issued → Revoked/Reissued (Q8) |
| Storage (Q14) | not automatically stored (retention policy future) | optional (historical sheets if required) | **immutable final copy** |
| Issuance semantics | none | none (input form) | **official event** (snapshot Q11) |
| Permissions | report.* (future) | document.generate / form-specific | certificate.issue/view (Q4), receipt generation |
| Historical preservation | n/a (regenerable) | as required | snapshot + immutable rendered file |
Implementation: a `DocumentDefinition` with a `category` discriminant is the proposed seam (do not assume final shape); the categories remain distinct business concepts with distinct data sources, permissions, storage and lifecycle.

## Q. Certificate Architecture (Q4–Q11)
- **Certificate ≠ Level-only** (Q7). Proposed concept set: **Achievement Context** (academic level completion, course completion, workshop completion, training completion — polymorphic reference: `context_type` + `context_id`, never a hard FK to levels), **Credential/Certificate instance** (the issued record), **Attestation** (variant with the same machinery).
- Certificate instance fields (future): tenant, achievement context, student identity snapshot, school identity, template version ref, snapshot payload (Q11), lifecycle state (Q8), issue date, certificate number (optional Q9), verification token (optional Q10), signatory snapshot, rendered document ref (Q14).
- No Level FK — a workshop certificate carries only course/workshop context.

## R. Completion Policy (Q5 — school-configurable)
- Future `CompletionPolicy` per tenant: ordered/AND-OR conditions referencing authorized components (required scopes/units, attendance requirements, assessment requirements, minimum result, administrative approval). **No universal rule** — policies are data, versioned + effective-dated (Q11 pattern).
- Where it lives: a future **Completion** bounded context (evaluator) — NOT inside the Document Engine (which consumes completion results). Evaluator runs against academic/attendance/assessment data through their domain services. Exact schema = future design (OPEN list in ADR-045 §10 preserved).

## S. Certificate Eligibility (Q6/Q7)
- Eligibility = configuration: per Level (Q6) a boolean/rule set (school chooses; L1/L2 eligible, L3 not — conceptual); per Course/Workshop/Training (Q7) independent eligibility. Represented as school-configuration data referencing academic or course entities — never hard-coded; never implicit "all levels eligible".

## T. Certificate Lifecycle (Q8)
- States: **Draft → Issued → Revoked / Reissued**. **Reissued is an ACTION creating a new Issued instance** referencing the original (reissue chain) — not a state mutation of the original. Original remains immutable and visible. Issued records never silently edited (any correction = revoke/reissue flow). Authorization per Q4 capability; audit trail per §AA.

## U. Historical Snapshot (Q11 — minimum capture)
Minimum snapshot on the issued instance: student identity data represented in the document · academic/course/workshop context · completion context · school identity · template version (id + content hash) · rendered content metadata · signatory snapshot · issue date · certificate number if enabled · verification state if enabled. **Do not copy unrelated personal data** (snapshot only what the document represents).
- Minimum snapshot ≠ rendered final document: the snapshot is the structured context; the rendered file (Q14) is the visual document; both stored, both immutable.

## V. Immutable Storage (Q14)
- Storage abstraction (`DocumentStorage` interface): `store(tenant_id, document_type, document_id, content, mime) -> object_key + sha256`; `retrieve(tenant_id, document_id)`; delete policy: **immutable records are never overwritten/deleted** (retention + deletion policy = future governance).
- Object key: `{tenant_id}/{document_type}/{yyyy}/{mm}/{document_id}.{ext}` — tenant-isolated by construction.
- Metadata table (Postgres): document_id (PK), tenant_id, category, type, template_version_id, object_key, sha256, mime, size, created_at, immutable=True, checksum verified on read.
- Evaluation: local filesystem (Docker volume — works now) vs S3-compatible (adapter later) vs bytea (rejected). Recommendation: abstraction + filesystem adapter first; S3 adapter when deployment requires.

## W. Payment Receipt (Q12)
- Flow: Payment confirmed (Finance) → **Finance-owned receipt data** (`get_payment_receipt_data`) → Engine generates → immutable copy stored (Q14) → **manual print**.
- **Idempotency:** receipt generation keyed by payment_id + template_version; a unique receipt identity per payment (one official receipt per payment; re-print reuses the stored immutable copy — never regenerates a different document).
- **Transaction boundary (critical):** rendering failure must NOT roll back a committed payment. Payment commit → document-generation workflow (retryable, idempotency key) — generation failures logged + surfaced for retry; Finance state untouched. BR-FIN-035 preserved (engine represents, never owns).

## X. Attendance Sheet (Q13)
- Flow: Group → **typed Attendance Sheet data source** (enrollment/group domain service: current enrolled students, ordered by enrollment join date then name — ordering rule proposed, school-adjustable) → template → printable sheet.
- Sheet shows: school identity, subject, program, curriculum, level, group, teacher, student list, configurable session/date columns (school layout — never universal counts). New/withdrawn students handled by the roster source (current enrolled set; withdrawn excluded; the sheet is a snapshot at generation time). Historical sheet generation: on-demand regeneration allowed (regenerable category) or stored copy if required (future policy).
- Paper sheet ≠ attendance database (Q13 ratified) — no write-back semantics in the engine.

## Y. QR / Verification (Q10 — optional, design only)
- If enabled: issuance creates an opaque high-entropy token (hashed at rest); QR encodes a verification URL + token; public endpoint returns minimal info (name as printed, document type, issue date, status issued/revoked) with rate limiting + tenant isolation + no auth required (or optional — OPEN). Revoked certificates return status revoked. No student personal data beyond the printed name; no DOB/address/phone.

## Z. RBAC (Q3/Q4 — candidate permissions, NOT created)
Candidate independent capability families (future ratification required): `template.manage` (Q3) · `certificate.issue` / `certificate.view` (Q4) · `document.generate` (forms/receipts) · `report.view` / `report.generate`. They remain separate capabilities (Template Manager ≠ Certificate Issuer). Hosting: existing runtime custom roles + tenant-scoped assignments (identity API) — School Owner → School Admin/Custom Roles delegation preserved. **No permission created, no role changed.**

## AA. Audit Logging (classification)
- **Required:** template created/published/retired · certificate issued/revoked/reissued · receipt generated · official document downloaded (immutable copies) · verification performed (optionally, privacy-aware).
- **Recommended:** report generated (type, params, tenant) · template previewed.
- **Not required:** ordinary report downloads.
- Implementation note: current domain-event pattern has no persistence — a future persisted audit log is required for official documents; classify as dependency of the engine (no implementation).

## AB. Localization
- Engine-level capability, not hard-coded languages: template-localized variants (per template version, keyed by locale), date/number/currency formatting via typed bindings, RTL/LTR via CSS direction, fonts per template (bundled, licensed). Arabic/French/English are school data — the engine never hard-codes them.

## AC. Assets / Signatures / Stamps / Logos
- Controlled asset references only (asset id → stored asset) — **no arbitrary filesystem paths** (path-traversal protection).
- Assets belong to **School/Tenant** (logo, stamp) and **Template/TemplateVersion** (static art) — the issued SNAPSHOT copies rendered references (signatory name/title snapshot per §U).
- Uploads (future): validated MIME + size + content checks; stored via the storage abstraction; never served with user-controlled paths.

## AD. Performance
- Synchronous thresholds (proposed): individual reports/receipts/sheets/certificates < ~5s render budget — synchronous in-request (threadpool). Large student lists: cap rows per export (e.g., paginated Excel > threshold → async later). Certificate batches: per-batch generation loop synchronous for small batches; queue when > threshold (future Redis). No background infra in initial implementation.

## AE. Failure / Retry Model
- Idempotency keys: receipt generation (payment_id), certificate issuance (achievement context + template version), document generation requests (client-supplied or deterministic key).
- Failure classes: invalid template (rejected at publish — never at render), missing data (typed-source NOT_FOUND surfaced), renderer failure (logged; retryable — no payment rollback), storage failure (retryable; document marked pending), Excel/PDF failure (isolated per output adapter), duplicate request (idempotency key → returns existing document instance). Payment receipt generation retryable without creating duplicate financial transactions (Finance untouched — BR-FIN-035).

## AF. Observability
- Log/metrics: generation duration, output size, failures, retries, document type, tenant, renderer, (queue latency later). **No sensitive student/financial data in logs** (params logged by reference only, values redacted).

## AG. API Design (proposed surface — NOT implemented)
| Category | Endpoint (proposed) | Purpose | Auth (future) |
|---|---|---|---|
| Templates | `GET/POST /templates` · `GET/PUT/DELETE /templates/{id}` | template CRUD | template.manage |
| Template versions | `POST /templates/{id}/versions` · `POST .../publish` · `GET .../versions/{v}` | versioning | template.manage |
| Reports | `POST /reports/{type}/generate` · `GET /reports/{type}/preview` | typed report generation | report.generate |
| Documents/Forms | `POST /documents/{type}/generate` | operational forms | document.generate |
| Official | `POST /documents/{type}/issue` (receipts/certificates) · `GET /documents/{id}` | issuance + immutable retrieval | certificate.issue / per-type |
| Exports | `GET /exports/{id}.xlsx` / `.pdf` (content-negotiated) | output download | per category |
| Verification | `GET /verify/{token}` (optional) | Q10 minimal verification | optional |
All endpoints tenant-scoped, permission-gated, errors per existing mapping (400/403/404/409), typed parameters only.

## AH. Frontend Design (proposed UI — NOT implemented)
- **Template Management** (template.manage): list/edit/preview/draft-publish per template version.
- **Report Center** (report.view/generate): typed parameter forms per report type → preview → print/download.
- **Document Preview** (shared): same-template preview with PREVIEW watermark; print via browser.
- **Certificate Issuance** (certificate.issue/view): eligibility-driven issue flow; issue/revoke/reissue with history.
- **Receipt/Sheet actions**: post-confirm receipt preview + manual print button (Q12); group → attendance sheet preview + print (Q13).
- Follows existing React patterns (screens, forms, permission gates, `api` client) — no new framework.

## AI. Migration Strategy (future, conceptual — no migrations written)
Future domains/tables (per implementation authorization, each with its own migration): templates, template_versions, document_definitions, document_instances (metadata), certificates/credentials, completion_policies, data_source definitions, audit_log, stored_assets. Each follows the additive-migration conventions (tenant_id/version columns, data-preserving backfills). No migration is written in this Act.

## AJ. Dependency Graph (dependency ≠ implementation order)
```
Document Engine
   ├── Template/Definition (self)
   ├── Data Source contracts ← Academic (program/curriculum/level/scope/subject), Enrollment, Group, Attendance, Finance, School config, Completion (future), Employees (future)
   ├── Storage abstraction (self) + Docker volume
   ├── Renderers (PDF/Excel — new deps, ratified later)
   ├── RBAC (existing identity; future permission families)
   ├── Audit log (future persisted)
   └── Verification (optional, self)
Implementation order is NOT this graph — phases in §AN.

## AK. Security Threat Model (with mitigations)
| Threat | Mitigation |
|---|---|
| Cross-tenant report/document access | tenant-scoped data sources + storage keys + repos; tenant from JWT; 403 probes (existing patterns) |
| Unauthorized certificate issuance | certificate.issue capability (Q4) + audit |
| Template injection (server-side) | strict autoescape; no arbitrary Python; sandboxed binding expressions; template compile validation |
| SQL injection via filters | typed parameters only; no raw SQL from engine; domain-owned queries |
| Path traversal (assets) | asset-id references; no user paths; MIME/size validation |
| Malicious uploaded assets | content checks, size caps, storage outside webroot, content-disposition downloads |
| Public QR enumeration | high-entropy tokens (hashed), rate limiting, minimal info, revoke support |
| Document leakage | immutable copies tenant-keyed; download permission-gated |
| Financial data exposure | typed Finance source exposes receipt fields only; logs redacted |
| Unauthorized template modification | template.manage (Q3) + audit |

## AL. Licensing
- **WeasyPrint-class (BSD-3)**: permissive; dependency tree (pydyf, tinyhtml5, cssselect2…) mostly BSD/MIT — clean for commercial SaaS.
- **openpyxl (MIT)**: permissive.
- **Jinja2 (BSD-3)**: permissive.
- **FastReport**: commercial (proprietary) — rejected (cost + licensing + .NET service).
- **JasperReports**: AGPL (copyleft) or commercial — rejected for copyleft risk.
- **ReportLab (BSD/commercial dual)**: permissive for open source; commercial license needed for some features — fallback only.
- **Chromium-class (Playwright — already a dev dep)**: open source (BSD/MIT) but heavy runtime — decision point if adopted for rendering.
- Fonts for Arabic/French: must be licensed (e.g., bundled OFL fonts — Noto) — license note required in implementation.

## AM. Open Technical Questions (explicitly unresolved — future design/ratification)
Exact template definition schema · exact data-source catalog + authorization model details · completion policy schema + evaluator · snapshot JSON schema · reissue semantics · numbering format · QR payload + public endpoint details · storage backend choice (filesystem vs S3) · renderer final choice (WeasyPrint vs Chromium class) · performance thresholds exact values · audit-log persistence design · localization variant model · asset upload flow · Excel formula policy · batch/queue thresholds · exact permission names. **These must not be silently answered by implementation.**

## AN. Recommended Implementation Phases (PROPOSED — dependency graph ≠ authorization)
- **T0 — Technical foundations:** storage abstraction, audit log, settings, document-instance metadata (requires: storage backend decision).
- **T1 — Template + Rendering Engine:** templates/versions/definitions, HTML→PDF renderer, preview, binding validation (requires: renderer ratification Q17).
- **T2 — Reports / Operational Forms:** typed data sources (students/groups/enrollments), parameters, Excel exporter, Report Center UI.
- **T3 — Official Documents core:** document instances, immutable storage, receipts (Finance source), attendance sheets (Enrollment/Group source).
- **T4 — Certificates:** achievement contexts, completion policy + evaluator (Completion BC), eligibility, lifecycle, snapshot, issuance UI.
- **T5 — QR/Verification (optional):** tokens, endpoint, rate limiting.
Each phase requires its own ratified schema/API decisions + explicit Implementation Authorization Act. Phases T0–T5 are proposals, not authorization.

## AO. Explicit Non-Implementation
No backend/frontend/database/migrations/models/APIs/permissions/roles/dependencies/Docker/Redis/Postgres/storage/certificates/reports/templates/receipts/attendance/books/assessment/payroll changes. Documentation only.

## AP. Final Status

# ADR-045: RATIFIED · Q1–Q17: DECIDED / RATIFIED DIRECTION
# TECHNICAL DESIGN: COMPLETE — PROPOSED
# TECHNOLOGY SELECTION: RECOMMENDED — NOT IMPLEMENTED (Q17: ratification still required)

**Engine: NOT IMPLEMENTED** (Reports / Operational Forms / Attendance Sheet / Payment Receipt Engine / Certificates / Attestations / Templates / PDF / Print / Excel / QR Verification / Document Storage / Payroll Documents)
**Academic Configuration: Q1–Q3 IMPLEMENTED · Subject/Program Management: IMPLEMENTED — FRONTEND UX**
**ADR-031: PRESERVED · ADR-034: PRESERVED · BR-FIN-035: PRESERVED · Tenant Isolation: PRESERVED**
**NO APPLICATION CHANGES**

**STOP.** Do NOT implement the recommended architecture. Do NOT install dependencies. Do NOT create migrations. Do NOT start any implementation phase. Wait for a separate explicit Implementation Authorization Act.
