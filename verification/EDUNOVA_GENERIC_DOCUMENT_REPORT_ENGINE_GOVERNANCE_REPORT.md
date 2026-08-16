# EDUNOVA GENERIC DOCUMENT & REPORT ENGINE — GOVERNANCE REPORT (EVIDENCE-BASED)

**Act:** Governance / architecture analysis only — NO application changes
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0
**Companion:** `governance/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE.md` · `docs/architecture/adr/ADR-045-generic-document-report-engine.md` (PROPOSED — PENDING RATIFICATION)
**Classification vocabulary:** EXISTING · IMPLEMENTED · RATIFIED · PROPOSED · OPEN · GOVERNANCE_REQUIRED · DEFERRED · NOT_IMPLEMENTED

---

## A. Mission
Determine whether EduNova should provide one reusable, generic, tenant-configurable Document & Report Generation capability (Reports + Operational Forms + Official Documents), generically designed — NOT around MAS. Analysis only; no implementation.

## B. Current Repository Baseline
HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0). Backend 2,633 tests; frontend 115 tests (16 files); typecheck/build clean. Working tree contains the prior authorized acts (Phase 1, UX completion, governance docs).

## C. Source-of-Truth Documents
ADR-044 (§9/§11/§12) · Phase-0 Decision Register (Part B) · Master Matrix (rows 16, 251; §J Teacher Compensation; §4) · ADR-031/034 (frozen) · ADR-036 (Subjects) · current source (verified below) · MAS operational evidence (user-provided: attendance sheet, three consecutive payment receipts, two certificate contexts) — treated as school-specific input, never universal rules.

## D. Existing Reports Capability — NOT_IMPLEMENTED (verified)
- Zero report/statistics/export endpoints in `app/api/v1/` (grep: only "reporting source" comments in teachers.py — false positives).
- Zero report models/tables/DTOs/permissions.
- Master Matrix row 251: "New capability genuinely required (Board authorization): Reports (0 endpoints), Analytics, Notifications, Dashboard KPIs (ADR-043 shell), any new permission/role/BCMP."
- Classification: **NOT_IMPLEMENTED** (unchanged since the previous audit — verified, not assumed).

## E. Existing Document Capability — NOT_IMPLEMENTED (verified)
- grep across `backend/app` for document/template/certificate/receipt/pdf/print: only false positives (teacher "reporting source" comments; assessment `__init__` REJECTED-vocabulary list mentioning "certificate"; identity policies) and the Finance payment model.
- `requirements.txt`: **no reportlab/fastreport/jasper/weasy/pdf dependency**.
- No document/template/certificate/receipt/storage model, API, permission, or migration.
- Classification: **NOT_IMPLEMENTED**.

## F. Attendance Evidence
- Attendance domain (ADR-032 sessions; attendance_records; Attendance Actor RBAC) = authoritative electronic record. IMPLEMENTED.
- Paper attendance sheet: NO printable-sheet capability exists. NOT_IMPLEMENTED.
- MAS paper-first workflow (paper input → later transcription) is school-specific operational evidence. The sheet must derive students from authoritative enrollment/group data, must NOT become the Attendance database, and the MAS column count must NOT become a universal rule. Classification: workflow OPEN (Q13); sheet NOT_IMPLEMENTED.

## G. Payment Receipt Evidence
- Finance (ADR-035/040): `Payment` model verified — id, school_id, tenant_id, invoice_id, amount (Numeric(12,2)), method, reference, paid_at, status, version; contract/invoice/refund relationships exist; tenant-scoped; frontend payment flow exists (InvoiceDetail/Finance screens).
- Receipt generation/printing: **NOT_IMPLEMENTED** — no receipt model/endpoint/engine.
- MAS workflow (record → confirm → generate → print immediately; three consecutive receipts = three separate receipts) is operational evidence, not a universal rule (Q12 OPEN).
- Boundary: Finance owns the transaction (amount/pricing/state — BR-FIN-035); a future Document Engine only renders the receipt. RATIFIED boundary direction.

## H. Certificate Evidence
- No certificate/attestation capability. NOT_IMPLEMENTED (assessment rejected vocabulary includes "certificate").
- MAS evidence: two contexts — Academic Level Completion (Student → Program/Curriculum/Level → completion) and Standalone Course/Workshop ("Salés classiques" — NO Level/Curriculum/Scope). Certificate MUST NOT be modeled as Certificate → Level only.
- Level completion itself is a cross-domain invariant without an achievement surface today. OPEN/GOVERNANCE_REQUIRED.

## I. Report / Form / Document Distinction
Three conceptual categories (Report = derived information; Operational Form = printable workflow input; Official Document = official event/achievement representation). **Determination: PROPOSED — one shared technical engine (template+data+render+output) with distinct business concepts, data sources, permissions, lifecycles.** Governance question Q1.

## J. Proposed Generic Architecture (PROPOSED — not ratified)
```
Domain (Academic/Enrollment/Attendance/Finance/…) 
    ↓ authorized query/event
Document & Report Engine
    ├── Template (tenant-scoped, active/inactive, versioned later)
    ├── Data Source (predefined, domain-owned, typed, tenant-scoped)
    ├── Parameters / Filters (per template, validated)
    ├── Rendering (engine)
    └── Output (Preview / Print / PDF / Spreadsheet if justified)
```
Minimum architecture = documented template + typed data source + renderer + output adapter. Engine consumes authorized data only — NOT a second domain database; owns no domain logic.

## K. Template Model (classification)
Tenant ownership/isolation: RATIFIED direction (ADR-027 tenant scoping) · active/inactive: PROPOSED (boolean-lifecycle convention) · versioning: PROPOSED/GOVERNANCE_REQUIRED · effective dating: OPEN · historical preservation: RATIFIED principle (Q12) / mechanism OPEN · localization: OPEN (schools.language exists) · page size/orientation/branding/logo/header-footer/signatures/fields/conditional sections/tables/calculations/filters: PROPOSED/OPEN per template type — **no schema invented**.

## L. Data-Source Model (security-first)
**GOVERNANCE REQUIRED (Q15).** PROPOSED: predefined domain-owned typed data sources (Students, Groups, Enrollments, Attendance, Payments/Finance, Academic configuration, Employees-future) via domain-validated query services with tenant scoping — NO unrestricted SQL, NO administrator-constructed cross-tenant queries. Typed datasets + controlled query definitions PROPOSED; exact mechanism OPEN.

## M. Parameter / Filter Model
Per-template parameters (Student/Group/Subject/Program/Curriculum/Level/Scope/date ranges/periods) — NOT universal hard-coded report fields. MAS examples are school-specific values. PROPOSED/OPEN.

## N. Attendance Sheet Model
Generate sheet: select Group → students derived from authoritative enrollment/group data (no retyping) → rows → configurable session/date columns → print → paper recording → transcription. Sheet ≠ Attendance DB. Session columns PROPOSED template-configurable; date columns PROPOSED dynamic; absent/new/transferred handling OPEN; historical sheet preservation OPEN. NOT_IMPLEMENTED.

## O. Payment Receipt Model
Receipt = Document Engine output representing the Finance transaction. Engine does NOT own amount/pricing/discounts/contracts/group pricing/payment state (Finance/domain responsibilities — BR-FIN-035 preserved). Receipt immutability OPEN (Q22). MAS immediate-print: OPEN (Q12). NOT_IMPLEMENTED.

## P. Certificate / Attestation Model
PROPOSED: Achievement/Completion Context (candidate contexts: Level Completion, Course Completion, Workshop Completion, Training Completion) — supports both academic and standalone contexts without forcing Level. Context-specific template fields (Level cert: program+curriculum+level; Workshop cert: course/workshop only). Content fields (student identity, dates, school identity, signatory, stamp) NOT all mandatory. Lifecycle (Draft/Issued/Reissued/Voided/Revoked examples only): OPEN. Numbering/QR/verification URL: OPEN (Q9/Q10). NOT_IMPLEMENTED.

## Q. Historical Preservation
RATIFIED principle (ADR-044 Q12): past events retain the configuration context that gave them meaning. Issued certificates must not silently change meaning after configuration changes. PROPOSED mechanisms (immutable fields/snapshot/versioned template reference/versioned achievement context): **GOVERNANCE REQUIRED — mechanism OPEN.** Config versioning ≠ generated-document immutability (distinct concerns — Q22).

## R. Document Storage
Certificates/receipts (immutable, official) vs student lists/attendance reports (regenerable): different policies likely. On-demand vs permanent vs temporary vs by-reference vs regeneration-from-context: **GOVERNANCE REQUIRED / OPEN (Q14)**. NOT_IMPLEMENTED.

## S. Printing
Browser print / server PDF / printer integration / auto-after-transaction / manual: OPEN (Q12/Q24). MAS "automatic print" classified at most as UI/document-action behavior — NOT a domain workflow, no printer integration assumed. NOT_IMPLEMENTED.

## T. Export
Print/PDF/Excel/Preview: **OPEN / GOVERNANCE REQUIRED (Q16)** — no engine assumed.

## U. RBAC
Existing runtime custom roles (POST /api/v1/roles, tenant-scoped assignments) are reusable hosts for future permission families. Candidate families (report.*, document.*, template.manage, certificate.issue/view, receipt generation): **GOVERNANCE REQUIRED — no permissions created.** Existing patterns: per-domain codes in `OPERATIONAL_CANONICAL_CODES`.

## V. Security / Tenant Isolation
All generated data must be tenant-scoped (ADR-027/028 §9 reusable). Sensitive financial/student/employee data gating, template access, generated-file storage, public verification URLs: analyzed — **no unrestricted report queries, no cross-tenant document exposure**. Security architecture PROPOSED/OPEN.

## W. Technology Options (architecture-level comparison; NO install; NO final selection)
| Option | Advantages | Disadvantages | Python/FastAPI fit | Designer | PDF | Print | Excel | Dynamic data | Tenant safety | Licensing | Complexity |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FastReport | rich designer, mature | .NET-oriented; weak native Python story | poor (external service) | excellent | yes | yes | yes | yes | external trust boundary | commercial | high (separate service) |
| JasperReports | industry standard, strong PDF | Java toolchain; XML designer | medium (Java subprocess/service) | good (Jaspersoft Studio) | excellent | yes | yes | yes | external service | dual (AGPL/commercial) | high |
| ReportLab | native Python, precise PDF | no visual designer; code-driven | excellent | none (code) | excellent | yes | limited | yes | in-process | BSD/commercial | medium |
| HTML/CSS → PDF (WeasyPrint/Playwright) | web-native templates, CSS skills reuse | heavy deps/rendering engine | good | browser devtools | good | yes | no (via CSV/Excel lib) | yes | in-process/browser | BSD/MIT (WeasyPrint) / open-source (Playwright) | medium |
| Browser print (print CSS) | zero backend, instant preview | no server-side PDF; inconsistent | trivial | browser | via print dialog | excellent | no | yes | client-side | free | low |

**Technical recommendation (NOT a ratified decision):** for the current FastAPI + React stack, HTML/CSS → PDF (e.g., WeasyPrint-class) with browser-print preview is the most stack-coherent candidate (web-native templates, in-process tenant scoping); FastReport is a poor Python fit (external .NET service, commercial licensing) and is NOT ratified by mention. **Q17 remains GOVERNANCE REQUIRED — recommendation ≠ authorization.**

## X. Governance Decision Register (17 questions)
| Q | Question | Status |
|---|---|---|
| Q1 | Shared engine for Reports/Forms/Official Documents? | PROPOSED (one engine, distinct concepts) |
| Q2 | Templates tenant-configurable? | PROPOSED (RATIFIED direction: tenant-scoped data) |
| Q3 | Who creates/edits templates? | GOVERNANCE_REQUIRED |
| Q4 | Who issues Certificates? | GOVERNANCE_REQUIRED |
| Q5 | What constitutes Level Completion? | OPEN (cross-domain invariant; no surface) |
| Q6 | Every completed Level certifiable? | OPEN |
| Q7 | Course/Workshop certificates independently? | PROPOSED (evidence supports) — GOVERNANCE REQUIRED |
| Q8 | Certificate lifecycle? | OPEN (examples only; no enums) |
| Q9 | Certificate numbering? | OPEN (no format invented) |
| Q10 | Verification/QR? | OPEN (security implications) |
| Q11 | Historical certificate preservation? | RATIFIED principle (Q12); mechanism OPEN |
| Q12 | Receipt immediate print universal/configurable? | OPEN (MAS-specific evidence) |
| Q13 | Attendance paper-first workflow configurable? | OPEN (MAS-specific evidence) |
| Q14 | Document storage policy? | GOVERNANCE_REQUIRED / OPEN |
| Q15 | Report data-source security model? | GOVERNANCE_REQUIRED |
| Q16 | Export formats? | OPEN |
| Q17 | Technology choice? | GOVERNANCE REQUIRED (technical recommendation only) |

## Y. Dependencies
No new dependencies introduced. Future implementation would depend on: ratified ADR-045 · governance answers Q1–Q17 · defined data-source contracts per domain · tenant-scoped repository patterns (EXISTING) · identity RBAC (EXISTING) · template-storage decision · technology ratification. No BCMP exists for this capability — new-capability Board authorization required (matrix row 251 pattern).

## Z. Non-Implementation List
Report/document/template/certificate/receipt/attendance-sheet models+APIs · PDF/print/QR/storage · new permissions/roles · migrations · frontend · dependencies · Payroll · Books · Assessment Configuration. **Domains unchanged:** Subject/Program/Curriculum/Level/Scope/Enrollment/Group/Attendance/Finance/Assessment/Books/RBAC/Employee.

## AA. Recommended Next Act (NOT executed)
1. **ADR-045 ratification** (PROPOSED → ARB/Board) — the architecture direction only.
2. **Governance decisions Q1–Q17** (decision register review) — Q1/Q2/Q7/Q15/Q17 first (foundational).
3. Only then a **separate implementation authorization Act** (documented scope, per the repository's ADR → authorization → implementation chain).

## AB. Final Status

# EDUNOVA GENERIC DOCUMENT & REPORT ENGINE — GOVERNANCE ANALYSIS = COMPLETE

**Architecture: PROPOSED / GOVERNANCE REQUIRED · Implementation: NOT AUTHORIZED**
**Reports: NOT IMPLEMENTED · Operational Forms: NOT IMPLEMENTED · Certificates: NOT IMPLEMENTED · Attestations: NOT IMPLEMENTED · Payment Receipt Engine: NOT IMPLEMENTED · Attendance Printable Sheet: NOT IMPLEMENTED · Document Templates: NOT IMPLEMENTED · PDF/Print Engine: NOT IMPLEMENTED · QR Verification: NOT IMPLEMENTED · Document Storage: NOT IMPLEMENTED · Payroll Documents: NOT IMPLEMENTED**
**Books: NOT IMPLEMENTED · Assessment Configuration: NOT IMPLEMENTED**
**ADR-044: PRESERVED · Q1–Q3: IMPLEMENTED · Q4–Q17: RATIFIED/DECIDED — IMPLEMENTATION NOT AUTHORIZED UNLESS SEPARATELY AUTHORIZED**

**STOP.** No implementation. Wait for explicit governance review and ratification before any Document/Report Engine implementation Act.
