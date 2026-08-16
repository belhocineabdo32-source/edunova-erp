# EDUNOVA ADR-045 — T2 IMPLEMENTATION COMPLETION REPORT

**Act:** Implementation authorization — **PHASE T2 ONLY** (Reports + Operational Forms + Structured Excel)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Status:** T2 IMPLEMENTED · T2 TESTS PASS · ACCEPTANCE GATES PASS · T3–T7 NOT AUTHORIZED · Finance UNCHANGED

---

## 1. Initial Git State
HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0). Baselines verified by running suites: backend **2,764 passed + 4 skipped** (post-T1) · frontend **123 passed (17 files)** · ruff clean · migration chain green.

## 2. Final Git State
HEAD unchanged. Every changed file audited and classified **T2-authorized** (see §4). No unauthorized scope expansion; throwaway PG DB + Docker container used and cleaned; no secrets.

## 3. T2 Implementation Summary
- **Typed Data Sources (TQ2/§6):** five built-in read-only tenant-scoped sources via the T0 catalog + registry: `enrollment.student_roster`, `academic.group_list`, `academic.level_list`, `finance.payment_list` (read-only payments listing — Finance source files untouched), `attendance.roster_sheet`. Each declares typed parameters + result schema; retrieval uses ONLY existing tenant-scoped domain repositories / tenant-scoped table reads — **no raw SQL, no arbitrary ORM/Python**.
- **Report/Form configurations (§7/§8):** `report_definitions` table with category discriminant (`report` | `operational_form` — DISTINCT surfaces per Q1); each references a published Template version + a data source + optional default parameters + optional structured Excel schema.
- **Typed parameters (§9):** validated against the source declaration before retrieval (unknown/wrong-type/missing/unsupported rejected).
- **Run pipeline (§10):** parameters → typed payload (validated against result schema) → T1 sandbox template render → HTML / PDF / XLSX. **Excel is NOT HTML→Excel** — structured exporter only.
- **Structured Excel exporter (TQ11/§11):** openpyxl-class; workbook/sheets/columns/rows/headers/types/dates/currency-widths/multi-sheet; **controlled formulas (TQ16/§12):** whitelisted aggregates (SUM/AVERAGE/COUNT/MIN/MAX) over declared numeric fields only — arbitrary formula language rejected.
- **Attendance sheet boundary (§15):** generic OPERATIONAL_FORM capability only — the roster source returns enrolled students; **no attendance records written, no Attendance database/domain touched** (workflow = generate → preview → print → paper → later staff entry — data entry NOT implemented).
- **Finance boundary (§16/BR-FIN-035):** `finance.payment_list` is a derived read-only view; **no balance calculation, no mutation, no transaction creation** (zero Finance source-file diff).
- **RBAC (§13):** +9 codes — `report.view/create/update/generate/export` + `operational_form.view/create/update/generate` (matrix 69→78; super_admin + School Admin; Teacher 6). **No certificate/document/qr permissions; no new roles.**
- **API (§24):** `/reports` + `/operational-forms` (list/create/get/update) + `/{id}/preview|pdf|excel` — tenant-scoped, permission-gated, 403 probes.
- **Frontend (§14):** Reports and Operational Forms as distinct labeled surfaces: list + form (references published template/version + data source + params + excel schema) + runner (parameters → Preview HTML / Open PDF / Export Excel / manual Print). Nav items added.

## 4. Reports Implemented (configurable; examples demonstrated in tests)
Group List (academic.group_list) · Levels List (academic.level_list) · Student Roster (enrollment.student_roster) · Payment List (finance.payment_list). All generic — no MAS layouts, no hard-coded school data.

## 5. Operational Forms Implemented
Generic OPERATIONAL_FORM surface + the attendance-sheet roster source (classified OPERATIONAL_FORM; paper input only — never attendance authority).

## 6. Data Sources Added
Five built-ins (see §3) with per-tenant idempotent catalog provisioning (`provision_builtin_sources`) + in-process registry resolution (`get_registry`/`resolve_data_source`).

## 7. Parameters
Typed per-source parameter definitions (str/int/date/list; required flags); validated before retrieval; default parameters on the configuration merged with run-time parameters; unknown/wrong-type/missing rejected with 400.

## 8. Excel Exporter
`build_xlsx` (openpyxl 3.1.5, MIT + et-xmlfile 2.0.0 pinned in requirements with documentation comment): real XLSX (zip container), headers/rows/types/dates (datetime round-trip), widths, multi-sheet (`sheets`), generic column fallback from result schema, controlled formulas.

## 9. Controlled Formulas
Schema-declared `FUNCTION(field)` only; whitelist SUM/AVERAGE/COUNT/MIN/MAX; field must be declared + numeric; malformed/unknown-function/non-numeric/unknown-field formulas rejected; **no arbitrary formula language; no formula injection from data** (values written typed, never interpreted).

## 10. APIs
`GET/POST /reports` · `GET/PUT /reports/{id}` · `POST /reports/{id}/preview|pdf|excel` · same for `/operational-forms`. Tenant-scoped + permission-gated (report.*/operational_form.*) + cross-tenant 403 probes + typed-error mapping (400/403/404/409/503).

## 11. Frontend
Reports + Operational Forms distinct lists (`ConfigList`), config form (`ConfigForm`: data source/template/version/defaults/excel schema with client JSON validation), runner (`ConfigRunner`: params → preview/pdf/excel/print). Routes `/reports*`, `/operational-forms*`; nav items. No Certificate/Receipt/Official-Document/QR UI.

## 12. Permissions
Created (explicitly authorized T2 families): report.view/create/update/generate/export + operational_form.view/create/update/generate → canonical matrix 69→78. Seed idempotent (78/78/6 · 162 assignments). No certificate/document/qr families; no role changes.

## 13. Database / Migrations
One additive migration `h1c6e7f9b2d4`: `report_definitions` (tenant_id, category, code, uq per tenant+category, data_source_code, template_id/version, default_parameters, excel_schema, is_active, audit, version). No official-document/certificate/receipt/QR/completion tables. Downgrade drops it.

## 14. Dependencies
openpyxl==3.1.5 + et-xmlfile==2.0.0 (MIT; verified install/license/security; pure-Python; no Docker/OS implications). No other additions. No Dockerfile change.

## 15. Tests
Backend: Excel exporter (11) · data sources (8) · report/form lifecycle + run pipeline (9) · reports/operational-forms API (11) · auth sweep (+2 endpoints/permissions) · seed counts (69→78). Frontend: `T2Reports.test.tsx` (7: distinct surfaces, create payload without tenant_id, parameter JSON validation, preview/print/pdf/excel actions, operational-form run).

## 16. Full Test Counts
| Suite | Before | After |
|---|---|---|
| Backend | 2,764 passed + 4 skipped | **2,808 passed + 4 skipped** |
| Frontend | 123 passed (17 files) | **130 passed (18 files)** |
| ruff (app) | clean | **clean** |
| Migration chain (sqlite) | green | green |
| **Docker Linux (document_engine suite)** | — | **67/67 PASSED** (incl. PDF + Excel in production runtime) |

## 17. PDF Verification
T1 pipeline reused; Docker Linux run covers HTML+PDF modules (25/25 in that set; 67/67 for the whole document_engine application suite). Windows dev: PDF skips without GTK (documented; validated in Docker).

## 18. Excel Verification
Real XLSX verified: zip magic, headers, row values + types, date round-trip, widths, multi-sheet, controlled formula cell (=SUM over the field's column), formula rejections (unknown function/field/non-numeric/malformed), no injection from data. PG smoke: excel endpoint returns a valid XLSX (PK magic).

## 19. Tenant-Isolation Verification
Configurations tenant-scoped (cross-tenant get/run → 403 probe; tenant B list empty); data sources provisioned per tenant + tenant-scoped retrieval; payments listing filtered by tenant; cross-tenant run → NOT_FOUND; template-version references validated same-tenant.

## 20. Security Verification
Typed parameter validation (no injection); no SQL surface in the engine (sources use domain repos only); sandboxed template rendering (SSTI prevented — T1 tests); controlled formulas only; no arbitrary Python; asset/template sandbox unchanged; no sensitive payloads in logs.

## 21. Finance Safeguard Verification
`finance.payment_list` = derived read-only view; no balance computation, no mutation, no transaction creation; **zero Finance source-file diff**; BR-FIN-035 preserved. Payment rows never written by any T2 path.

## 22. Performance Measurements (§29 — no thresholds decided)
| Fixture | HTML render | XLSX generation | Output size |
|---|---|---|---|
| 50 rows | 1.39 ms/op | 49.17 ms/op | 5.9 KB |
| 500 rows | 4.15 ms/op | 29.47 ms/op | 14.2 KB |
| 50 rows (PDF, Docker Linux) | — | 148.3 ms/op | 6.6 KB |

Synchronous-first (TQ12); no background infrastructure introduced; calibration is future benchmark work (TQ17).

## 23. Explicit Proof T3–T7 Were NOT Implemented
No official-document lifecycle/immutable storage/snapshot/audit records · no certificates/completion policies · no receipt generation (zero Finance diff) · **no Attendance database/domain/data-entry changes** (the roster source is read-only; no attendance writes anywhere) · no QR/verification · no openpyxl-beyond-Excel usage · frontend has no Certificate/Receipt/Official-Document/QR UI.

## 24. Known Limitations
- Template allowed-schema must cover the source payload shape (strict schema contract — sources expose their schema via the catalog).
- Excel formulas: aggregate functions only (per TQ16) — no per-cell custom formulas.
- Date parameters parse as ISO strings via JSON (validated).
- Attendance sheet layout is school-configured via the template (no built-in MAS layout).

## 25. Future-Phase Dependencies
T3: official-document lifecycle + immutable storage + audit (T0/T1/T2 primitives ready) · T4: Completion BC + certificates · T5: Finance receipt data service · T6: attendance data-entry workflow (NOT implemented in T2 by design) · T7: tokens + public endpoint. Each requires its own authorization.

## 26. Rollback Plan
Revert T2 commits → `alembic downgrade g9b5d6e8f1a3` (drops report_definitions; additive-only, no data loss) → remove the 9 report/form permission codes from the seed (idempotent convergence) → optional dependency removal. No pre-existing data affected.

## 27. Final Acceptance Matrix
| Gate | Result |
|---|---|
| Reports work | PASS |
| Operational Forms work (distinct) | PASS |
| Typed sources work | PASS |
| Typed parameters work | PASS |
| PDF works | PASS (Docker Linux) |
| Preview works | PASS |
| Browser Print works | PASS (manual) |
| Structured Excel works | PASS |
| Controlled formulas work | PASS |
| Tenant isolation | PASS |
| Permissions | PASS |
| Security tests | PASS |
| Finance unchanged | PASS (zero diff) |
| No Official Document lifecycle | PASS |
| No Certificates / Receipts / QR | PASS |
| No Attendance database/data-entry | PASS |
| Existing regression green | PASS (backend 2,808 / frontend 130) |

# ADR-045: RATIFIED · TECHNICAL DESIGN: RATIFIED · TQ1–TQ18: RATIFIED TECHNICAL DIRECTION
# T0: IMPLEMENTED / ACCEPTED · T1: IMPLEMENTED / ACCEPTED · T2: IMPLEMENTED / TESTED / ACCEPTANCE GATES PASS
# T3–T7: NOT AUTHORIZED · FINANCE: UNCHANGED · ADR-044: PRESERVED · BR-FIN-035: PRESERVED · TENANT ISOLATION: PRESERVED

**STOP.** Do NOT automatically continue to T3. A separate explicit Implementation Authorization Act is required.
