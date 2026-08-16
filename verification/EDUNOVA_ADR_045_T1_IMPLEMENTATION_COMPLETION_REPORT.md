# EDUNOVA ADR-045 — T1 IMPLEMENTATION COMPLETION REPORT

**Act:** Implementation authorization — **PHASE T1 ONLY** (Template + Rendering Engine)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Status:** T1 IMPLEMENTED · T1 TESTS PASS · ACCEPTANCE GATES PASS · T2–T7 NOT AUTHORIZED · Finance UNCHANGED

---

## 1. Initial Git State
HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0). Baselines verified by running the suites: backend **2,709 passed** (post-T0, reconciled) · frontend **115 passed (16 files)**. Dependencies present at start: NONE of the T1 rendering stack (verified).

## 2. Final Git State
HEAD unchanged (`f0793947`). Changed files audited — every change classified **T1-authorized** (see §4). No unauthorized scope expansion; throwaway PG DB + Docker container used and cleaned up; no secrets.

## 3. T1 Implementation Summary
- **Template domain (TQ1):** `Template` (tenant-owned, code unique per tenant, active flag) → `TemplateVersion` (DRAFT → PUBLISHED → RETIRED; **published versions immutable — no in-place edit; substantive change = new version** per ADR-044 Q10–Q12) → `TemplateDefinition` (schema-driven: body_html, allowed_schema, typed bindings, output capabilities, asset refs, localization variants — validated on every DRAFT save, frozen at publish).
- **Rendering (TQ10):** Jinja2 `SandboxedEnvironment` (autoescape + StrictUndefined + no extensions/globals/loader) → safe HTML; WeasyPrint-class HTML→PDF (CSS Paged Media). Context = `data` (validated payload), `bindings`, `locale` ONLY — no config/ORM/session/filesystem/network primitives.
- **Typed integration (TQ2):** renderer validates payloads against the declared allowed schema via the T0 typed-binding foundation; binding paths must resolve INSIDE the schema; unknown fields/type mismatches/malformed bindings rejected. **No DB/SQL/ORM access in the renderer.**
- **Preview:** same sandboxed pipeline; rendering-only — never issues/persists a business document. **Browser print:** manual only (window.print / PDF viewer) — no printer integration.
- **Localization (TQ14):** per-template variants {locale: direction ltr/rtl, labels, default} — generic locale keys (Arabic/French/English not hard-coded); bilingual layouts possible via variants + labels.
- **Assets (TQ15):** `TenantAssetResolver` — controlled asset references (validated IDs only, tenant-scoped directories, path-traversal rejected, cross-tenant rejected); minimum T1 contract for the future Asset Library.
- **Security (T1 §16):** SSTI/code-execution/filesystem/network prevention verified by tests (dunder access, MRO/globals, template `import`, `open()`, config access, XSS escaping).
- **RBAC (TQ18 minimum, explicitly authorized):** `template.view/create/update/publish/retire` (5 codes) added to the canonical matrix (69 codes; super_admin + School Admin; Teacher unchanged). **certificate.*/document.*/report.* NOT created.**
- **API:** `/templates` CRUD + versions lifecycle (create/list/get/update-draft/publish/retire) + preview (HTML) + pdf — all tenant-scoped, permission-gated, cross-tenant 403 probes.
- **Frontend:** Templates list/form, Versions screen (publish/retire/preview actions), Version form (JSON textareas with client validation), Preview screen (locale + payload → rendered HTML + manual Print + Open PDF). Nav item "Templates".

## 4. Files Changed (all T1-authorized)
- Backend NEW: `app/domains/document_engine/entities/{template,template_version}.py` · `app/application/document_engine/{template_dtos,template_handlers}.py` · `app/application/document_engine/rendering/{__init__,html_renderer,pdf_renderer,assets}.py` · `app/infrastructure/persistence/document_engine/{template_tables,template_repositories}.py` · `app/schemas/template.py` · `app/api/v1/templates.py` · migration `g9b5d6e8f1a3` · tests (5 files).
- Backend MODIFIED: `requirements.txt` (pinned T1 deps) · `app/main.py` (router) · `scripts/seed_identity_roles.py` (+5 codes) · `app/db/base.py` (register template tables) · `tests/api/business/test_business_authorization.py` (sweep + permission) · seed count tests (64→69, 134→144).
- Frontend NEW: `TemplatesList/TemplateForm/TemplateVersionsList/TemplateVersionForm/TemplatePreview` + `Templates.test.tsx`. MODIFIED: `App.tsx`, `AppShell.tsx`, `api/client.ts` (types + `postBinary`).
- Documentation: this report + state docs.

## 5. Database Changes
One additive migration (`g9b5d6e8f1a3`): `templates`, `template_versions`, `template_definitions` (+ indexes, uq_template_code_per_tenant, uq_template_version_number, uq_template_definition_version). No certificate/receipt/report/official-document tables.

## 6. Migrations
Upgrade/downgrade/re-upgrade verified on sqlite chain + live PG throwaway (tables + constraints present → dropped on downgrade → restored). No data loss; additive only.

## 7. Dependencies
| Package | Version | License | Reason | Runtime implications |
|---|---|---|---|---|
| Jinja2 | 3.1.6 | BSD-3 | strict sandboxed HTML templating (TQ10) | pure-Python; no system deps |
| WeasyPrint | 69.0 | BSD-3 | HTML/CSS→PDF (TQ10) | **Linux/Docker needs pango/pangoft2/harfbuzz/cairo/fontconfig/gdk-pixbuf (+fonts)**; **Windows dev needs GTK/Pango runtime** — documented; PDF acceptance validated in a throwaway Linux container |
| Transitives (pydyf 0.12.1, cffi 2.1.0, tinycss2 1.5.1, cssselect2 0.9.0, Pyphen 0.18.1, fonttools 4.63.0, Brotli 1.2.0, zopfli 0.4.3) | — | BSD/MIT | WeasyPrint deps | pure-Python |
All pinned in requirements.txt with runtime documentation comments. **No Dockerfile modification** (the production runtime note is documented; the repo Dockerfile change remains a future deployment decision — not performed, per T1 §11).

## 8. APIs
`GET/POST /templates` · `GET/PUT /templates/{id}` · `POST/GET /templates/{id}/versions` · `GET/PUT /templates/{id}/versions/{n}` · `POST .../publish` · `POST .../retire` · `POST .../preview` (HTML) · `POST .../pdf` (application/pdf). All tenant-scoped + permission-gated + 403 probes. No report/certificate/receipt/attendance/QR endpoints.

## 9. Permissions
Created (explicitly authorized minimum): `template.view` `template.create` `template.update` `template.publish` `template.retire` — canonical matrix 64→69 (super_admin + School Admin; Teacher 6 unchanged). **No certificate/document/report permissions; no role changes; no School Admin semantics changed.**

## 10. Frontend Changes
Generic Template Management + Preview only (routes `/templates*`, nav item). No Reports/Certificates/Receipts/Attendance/QR UI. Print is a manual browser action.

## 11. Tests Added
Backend: template domain (14) · rendering + sandbox security + assets + preview semantics (27) · PDF (4 — skip on Windows without GTK; pass in Linux/Docker) · templates API (13) · authorization sweep (+2) · framework-independence auto-cases (+5 for new domain modules) · seed counts updated. Frontend: `Templates.test.tsx` (8).

## 12. Full Test Counts
| Suite | Before | After |
|---|---|---|
| Backend | 2,709 passed | **2,764 passed + 4 skipped** (PDF skips on Windows — Docker Linux run: **25/25 PASSED** for rendering+PDF modules) |
| Frontend | 115 passed (16 files) | **123 passed (17 files)** |
| ruff (app) | clean | **clean** |
| Migration chain (sqlite) | green | green |

## 13. Migration Verification
SQLite chain green. PG throwaway: upgrade → 3 T1 tables + 3 unique constraints → downgrade drops → re-upgrade → **full API lifecycle smoke PASSED** (create template → draft version → publish → published-edit 409 → preview HTML → retire). Throwaway DB dropped (FORCE cleanup).

## 14. Rendering Verification
- HTML: neutral fixtures (Sample Document / Sample Name / Sample Date — no MAS/business content) with tables, long text, Unicode, RTL (Arabic sample), LTR, bilingual variants, page-break CSS.
- PDF (Linux/Docker): A4 PDF magic bytes, reproducibility (byte-equal for identical input), structural validity (%%EOF/startxref), RTL render, 50-row table fixture.
- PDF runtime unavailability returns a clear 503 error (no crash).

## 15. Security Verification
SSTI blocked (dunder/MRO/globals/import/open/config) · XSS escaped · no filesystem/network primitives in the sandbox context · binding/schema strictness (unknown fields, type mismatches, paths outside schema rejected) · asset path traversal + cross-tenant rejected · no raw SQL anywhere in the renderer.

## 16. Tenant-Isolation Verification
Templates/versions/definitions tenant-scoped; cross-tenant template/version access → 403 (probe pattern); tenant B list excludes tenant A; cross-tenant publish/retire/edit → 403; assets tenant-scoped with cross-tenant rejection.

## 17. Historical Preservation Verification
Published version immutability enforced (update → 409; retire preserves the record; new substantive change → new version number). The definition row is frozen at publish — a future T3 snapshot can reference version + definition id + effective_from (the T1 model does NOT rely on a mutable template id alone).

## 18. Performance Baseline (TQ17 inputs — no thresholds decided)
- HTML render: **1.39 ms/op** (50-row table fixture, 100 runs, Windows dev).
- PDF render: **148.3 ms/op** (50-row table fixture, 20 runs, Linux/Docker; avg 6.6 KB output).
No background jobs introduced (synchronous-first, TQ12).

## 19. Explicit Proof T2–T7 Were NOT Implemented
- No Excel code/deps (openpyxl absent from requirements — verified) · no report/form generation endpoints or business data sources · no official-document lifecycle/storage/audit tables · no certificates/completion policies · no receipt generation (Finance untouched — zero diff on finance files) · no attendance sheets · no QR/verification. Frontend has no Reports/Certificates/Receipts/Attendance/QR UI. T2–T7 not started.

## 20. Known Limitations
- Windows dev: PDF requires the GTK/Pango runtime (documented; validated in Docker Linux).
- Renderer context is fixed (data/bindings/locale) — richer expressions are deliberately excluded (sandbox).
- Asset persistence/upload (Asset Library) is not implemented — only the T1 resolution contract.
- No template search/filter beyond the list view.

## 21. Future-Phase Dependencies
T2 needs: business typed data sources + openpyxl-class + report permissions · T3: official-document storage/audit/snapshots (T0/T1 primitives ready) · T4: Completion BC + certificate tables/permissions · T5: Finance receipt data service · T6: roster source · T7: tokens + public endpoint. Each requires its own authorization.

## 22. Rollback Plan
Revert T1 commits → `alembic downgrade f8a3c4d2e9b1` (drops the three tables; additive-only) → remove the 5 template permission codes from the seed → re-run seed (idempotent convergence prunes them) → dependency removal optional (pinned only). No data loss (T1 tables contain no pre-existing data).

## 23. Final Acceptance Matrix
| Gate | Result |
|---|---|
| Template domain works | PASS |
| Versioning works | PASS |
| Published versions immutable | PASS (409 on edit) |
| Typed bindings work | PASS |
| Safe rendering (HTML) | PASS |
| PDF works | PASS (Linux/Docker 25/25) |
| Preview works + never issues | PASS |
| Browser print (manual) | PASS (frontend Print button) |
| Localization works | PASS (RTL/LTR/default/bilingual) |
| Controlled assets work | PASS (tenant-scoped, traversal/cross-tenant rejected) |
| Tenant isolation | PASS |
| Security tests | PASS |
| Migrations | PASS |
| Existing regression | PASS (backend 2,764 + frontend 123) |
| No business documents | PASS (none implemented) |
| No Finance changes | PASS (zero Finance diff) |
| No T2–T7 code | PASS (verified §19) |

# ADR-045: RATIFIED · TECHNICAL DESIGN: RATIFIED · TQ1–TQ18: RATIFIED TECHNICAL DIRECTION
# T0: IMPLEMENTED / ACCEPTED · T1: IMPLEMENTED / TESTED / ACCEPTANCE GATES PASS
# T2–T7: NOT AUTHORIZED · FINANCE: UNCHANGED · ADR-044: PRESERVED · BR-FIN-035: PRESERVED · TENANT ISOLATION: PRESERVED

**STOP.** Do NOT automatically continue to T2. A separate explicit Implementation Authorization Act is required.
