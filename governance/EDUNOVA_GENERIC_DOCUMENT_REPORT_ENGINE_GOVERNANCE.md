# EDUNOVA — GENERIC DOCUMENT & REPORT GENERATION ENGINE — GOVERNANCE ANALYSIS

**Status:** GOVERNANCE ANALYSIS COMPLETE — **Q1–Q17 DECIDED / RATIFIED DIRECTION (2026-08-16)** · IMPLEMENTATION NOT AUTHORIZED
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0
**Source companion:** `verification/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE_REPORT.md` (evidence + full analysis) · `docs/architecture/adr/ADR-045-generic-document-report-engine.md` (PROPOSED — PENDING RATIFICATION, not ratified by the Coding Agent)

---

## 1. Mission
Determine whether EduNova should provide ONE reusable, generic, tenant-configurable Document & Report Generation capability covering Reports, Operational Forms, and Official Documents — designed generically (NOT around MAS). This document records the analysis; the companion verification report carries the source evidence and the full decision register.

## 2. Business Evidence (MAS = school-specific operational input, NOT universal rules)
- **Attendance Sheet** — printed operational INPUT form (school identity, subject, level, group, teacher, student list, session/date columns). Reception records on paper, later transcribes into EduNova. **The paper sheet is NOT the Attendance database** — EduNova's Attendance domain remains the authoritative electronic record. The MAS session-column count is NOT a universal rule.
- **Payment Receipt** — MAS evidence: money received → recorded → confirmed → receipt printed immediately. The evidence shows three consecutive receipts (NOT one receipt for three siblings). Immediate print = MAS operational evidence; whether it becomes a universal rule is OPEN (see Q12).
- **Certificate / Attestation** — at least two contexts: (A) academic level completion (Student → Program/Curriculum/Level → completion → certificate); (B) standalone course/workshop/training completion (e.g., "Salés classiques" workshop) with NO Level/Curriculum/Scope. **Certificate MUST NOT be modeled simply as Certificate → Level.**

## 3. Current EduNova Evidence (verified at HEAD)
| Capability | Evidence | Classification |
|---|---|---|
| Reports / Analytics | 0 report/statistics/export endpoints; matrix row 251: Board-authorization-required new capability | NOT_IMPLEMENTED |
| Document/PDF/print/export/templates/storage | no models/APIs/dependencies (requirements.txt: none) | NOT_IMPLEMENTED |
| Certificates / Attestations | absent (assessment `__init__` lists "certificate" in REJECTED vocabulary) | NOT_IMPLEMENTED |
| Payment receipt engine | absent; Finance domain owns Payment (id, invoice_id, amount, method, reference, paid_at, tenant_id, version) | NOT_IMPLEMENTED (Finance exists) |
| Attendance | Attendance domain + sessions API are the authoritative electronic record; no printable-sheet capability | IMPLEMENTED (attendance); sheet NOT_IMPLEMENTED |
| Level completion | cross-domain invariant; not implemented as an achievement event surface | PARTIAL/NOT_IMPLEMENTED |
| Payroll / compensation documents | "No payroll" boundary reviews; HR/Personnel future BC | NOT_IMPLEMENTED |
| RBAC / tenant isolation | runtime custom roles; tenant-scoped repositories (ADR-028 §9) | IMPLEMENTED (reusable) |

## 4. Required Conceptual Distinction (do not collapse into "Reports")
- **A. REPORT** — presents information derived from existing data (Student List, Group List, Attendance Report, Payment Report, Financial Summary, Enrollment List).
- **B. OPERATIONAL FORM** — printable document used during an operational workflow (Attendance Sheet, Registration/Intake forms).
- **C. OFFICIAL DOCUMENT** — represents an official business event/achievement (Payment Receipt, Certificate, Attestation, Payslip, Completion Document).
- **Determination:** these may SHARE one technical engine (template + data + render + output) while remaining DISTINCT business concepts with distinct data sources, permissions, and lifecycle. **PROPOSED** — the shared-engine decision is governance question Q1.

## 5. Core Architectural Question
Proposed conceptual components: **Template + Data Source + Parameters/Filters + Rendering + Output** (Preview, Print, PDF, Spreadsheet if justified). NOT all components are necessarily required — the minimum architecture (a documented-template + typed-data + renderer + output adapter) is PROPOSED. The engine consumes authorized domain data only — it must NOT become a second domain database, and must NOT own pricing/payment-state/academic/enrollment logic (domain ownership preserved).

## 6. Template Model (classification)
| Requirement | Classification |
|---|---|
| Tenant ownership + tenant isolation | RATIFIED direction (all tenant data tenant-scoped; ADR-027) |
| Active/inactive | PROPOSED (existing boolean-lifecycle convention) |
| Template versioning | PROPOSED / GOVERNANCE_REQUIRED (Q22: distinguish config versioning from generated-document immutability) |
| Effective dating | OPEN (ADR-044 Q11 pattern could extend; not decided) |
| Historical preservation | RATIFIED principle (ADR-044 Q12) — mechanism OPEN |
| Localization | OPEN (school `language` field exists on schools) |
| Page size / orientation / branding / logo / header/footer / signatures / fields / conditional sections / tables / calculations / filters | PROPOSED/OPEN per template type — no schema invented |

## 7. Report Data Sources (security-first)
**GOVERNANCE REQUIRED:** a school administrator must NOT construct arbitrary (cross-tenant) SQL. PROPOSED mechanism: **predefined, domain-owned typed data sources** (Students/Groups/Enrollments/Attendance/Payments/Finance/Academic configuration/Employees-when-they-exist) exposed as domain-validated query services with tenant scoping — NOT unrestricted query access. Typed datasets + controlled query definitions (parameters bound, filters validated) are PROPOSED; the exact mechanism is OPEN.

## 8. Parameter / Filter Model
Report-specific parameters (Student, Group, Subject, Program, Curriculum, Level, Scope, date ranges, payment/attendance periods) are defined per template/report definition — NOT hard-coded universal report fields. The MAS examples (Group=EN-M3/7, Period=September) are school-specific values, not universal rules. Classification: PROPOSED / OPEN.

## 9. Attendance Sheet
Conceptual capability: generate printable sheet (select Group → derive current enrolled students from authoritative enrollment/group data → rows → configurable session/date columns → print → paper recording → later transcription). The sheet must NOT become the Attendance database; staff must not retype the student list. Open items: session-column configurability (PROPOSED template-configurable), dynamic date columns (PROPOSED), absent/new/transferred-student handling (OPEN), historical printed-sheet preservation (OPEN — see Q22). The MAS paper-first workflow = school-specific operational evidence; universality OPEN (Q13).

## 10. Payment Receipt
- Finance owns the financial transaction (Payment: amount/method/reference/paid_at/status; contract/invoice/refund relationships exist).
- **The Document Engine generates the document representing the transaction — it must NOT own payment amount calculation, pricing, discounts, contracts, group pricing, or payment state** (domain ownership preserved — same principle as BR-FIN-035).
- MAS workflow (confirm → generate → immediate print) classified: **MAS-specific operational evidence**; universal/configurable → OPEN (Q12).

## 11. Certificate / Attestation
Support two achievement contexts conceptually: Academic Level Completion and Course/Workshop/Training Completion (no forced Level path). The concept of **Achievement / Completion Context** is PROPOSED (candidate contexts: Level Completion, Course Completion, Workshop Completion, Training Completion). Whether a generic achievement/completion domain is required → **GOVERNANCE REQUIRED / OPEN** (level completion itself is a cross-domain invariant without a surface today).

## 12. Certificate Historical Integrity (ADR-044 Q12)
An issued certificate must remain historically meaningful after later configuration changes (level renamed, curriculum/program/template changed). PROPOSED mechanisms (NOT implemented): immutable fields / snapshot / versioned template reference / versioned achievement context. Classification: **RATIFIED principle (Q12); mechanism GOVERNANCE_REQUIRED/OPEN.** Config versioning ≠ generated-document immutability — they are distinct concerns.

## 13. Certificate Content
Template-driven, context-specific fields — NOT all mandatory: Level Certificate (program + curriculum + level + student identity + dates + school identity + signatory); Workshop Certificate (course/workshop only, no curriculum/level). MAS content examples are school-specific, not universal mandatory fields.

## 14. Certificate Numbering
Certificate/attestation/serial numbers, issue sequence, verification code, QR, public verification URL: **ALL OPEN** — no numbering format invented; no public verification URL model proposed without governance (security implications).

## 15. Certificate Lifecycle
Candidate states (Draft/Issued/Reissued/Voided/Revoked) are examples ONLY — no universal enums. Minimum lifecycle: **OPEN / GOVERNANCE REQUIRED** (issue + history preservation are the minimum candidates).

## 16. Signatory
Who authorizes official documents (School Owner/Admin/Director/authorized admin): **OPEN**. Employee/Worker ≠ User Account preserved (Q16 of Phase-0): if a signatory requires a User Account, that must be justified. Signatory info as current-user reference vs immutable historical name/title vs configurable school setting vs template data: **OPEN**.

## 17. Payslips / Employee Documents
Payroll is DEFERRED/NOT_IMPLEMENTED (boundary reviews: "No payroll"; HR/Personnel BC future). The future Document Engine could technically render payslip/compensation-statement/payroll-report outputs from HR/Personnel data when that domain exists — **this Act does NOT implement or ratify Payroll**; it only notes the engine's generic output capability.

## 18. Report Exports
Print / PDF / Excel / Preview: output requirements are **OPEN / GOVERNANCE REQUIRED** (Q16) — no third-party engine assumed.

## 19. FastReport / Technology Choice
The user mentioned FastReport — **NOT ratified by mention alone.** Architecture-level options compared in the verification report §W (FastReport, JasperReports, ReportLab, HTML/CSS→PDF, browser print, other Python-compatible engines) across: Python/FastAPI fit, template designer, PDF/print/Excel, dynamic data, tenant safety, licensing, operational complexity. **Recommendation: technical only — clearly NOT a ratified decision** (Q17 remains GOVERNANCE REQUIRED).

## 20. Security
Tenant isolation (all generated data tenant-scoped), RBAC gating, sensitive financial/student/employee data, template access, generated-file storage, public verification URLs — all analyzed; **no unrestricted report queries, no cross-tenant document exposure**. Classification: security architecture PROPOSED/OPEN; existing tenant + RBAC mechanisms reusable.

## 21. RBAC
Candidate permission families (report.view/generate, document.generate, template.manage, certificate.issue/view, receipt generation): **GOVERNANCE REQUIRED** — no new permissions created. Existing runtime custom roles (identity API) could host future families once ratified.

## 22. Versioning / Historical Documents
Distinguish: **configuration versioning** (templates/report definitions) vs **generated-document immutability** (issued certificates, receipts). Receipt immutability and attendance-sheet historical preservation: OPEN. Classification: PROPOSED/OPEN — no mechanism implemented.

## 23. Document Storage
Candidates: on-demand generation only vs permanent storage vs temporary vs by-reference vs regeneration from historical context. Certificates/receipts/payslips (immutable, official) differ from student lists/attendance reports (regenerable). Policy: **GOVERNANCE REQUIRED / OPEN (Q14)** — no storage implemented.

## 24. Printing Model
Browser print vs server-side PDF vs printer integration vs automatic print after transaction vs manual print: **OPEN / GOVERNANCE REQUIRED (Q12/Q24)**. "Automatic print" (MAS receipt) is classified as UI/document-action behavior at most — NOT a domain workflow; no printer integration assumed.

## 25. Governance Questions (Decision Register — 17 questions)
See verification report §X for the full register. Summary statuses:
Q1 shared engine → **PROPOSED** · Q2 tenant-configurable templates → **PROPOSED (RATIFIED direction — tenant-scoped)** · Q3 template create/edit → **GOVERNANCE_REQUIRED** · Q4 certificate issuers → **GOVERNANCE_REQUIRED** · Q5 level-completion definition → **OPEN (cross-domain invariant)** · Q6 every completed level certifiable → **OPEN** · Q7 course/workshop certificates independently → **PROPOSED (evidence supports; governance required)** · Q8 certificate lifecycle → **OPEN** · Q9 numbering → **OPEN** · Q10 verification/QR → **OPEN** · Q11 historical preservation → **RATIFIED principle / mechanism OPEN** · Q12 immediate print universal/configurable → **OPEN (MAS-specific evidence)** · Q13 paper-first attendance configurable → **OPEN (MAS-specific evidence)** · Q14 storage policy → **OPEN** · Q15 data-source security model → **GOVERNANCE REQUIRED** · Q16 export formats → **OPEN** · Q17 technology → **GOVERNANCE REQUIRED (recommendation technical only)**

## 26. Domain Boundary (Do Not Confuse)
Document Engine consumes authorized data from Academic configuration, Enrollment, Attendance, Finance, Payroll(future), Assessment, Books — it owns NONE of them. Conceptually: Domain → Business Event/Query → Document/Report Engine → Template → Output. The engine is not a second domain database; Finance keeps pricing/payment state (BR-FIN-035 preserved); Attendance stays authoritative (paper sheet is an input form).

## 27–28. Do-Not-Implement / Domains Unchanged
No models/APIs/templates/certificates/receipts/attendance-sheets/PDF/print/QR/storage/permissions/roles/migrations/frontend/dependencies. Subject/Program/Curriculum/Level/Scope/Enrollment/Group/Attendance/Finance/Assessment/Books/RBAC/Employee unchanged.

## 29. Status

# EDUNOVA GENERIC DOCUMENT & REPORT ENGINE — GOVERNANCE ANALYSIS = COMPLETE

**Architecture: PROPOSED / GOVERNANCE REQUIRED · Implementation: NOT AUTHORIZED**
**Reports/Operational Forms/Certificates/Attestations/Payment-Receipt Engine/Attendance Sheet/Document Templates/PDF-Print Engine/QR Verification/Document Storage/Payroll Documents: NOT IMPLEMENTED**
**Books: NOT IMPLEMENTED · Assessment Configuration: NOT IMPLEMENTED**
**ADR-044: PRESERVED · Q1–Q3: IMPLEMENTED · Q4–Q17: RATIFIED/DECIDED — IMPLEMENTATION NOT AUTHORIZED UNLESS SEPARATELY AUTHORIZED**

**STOP.** Wait for explicit governance review and ratification before any Document/Report Engine implementation Act.

## 30. Phase 0 Decision Register — Q1–Q17 (RATIFIED DIRECTION 2026-08-16)

**Supersedes the OPEN/PROPOSED statuses in §§6–25 for the questions below (historical statuses preserved). DECIDED ≠ IMPLEMENTED: no engine capability exists. Authoritative record: ADR-045 §9 + `verification/EDUNOVA_ADR_045_PHASE0_GOVERNANCE_DECISIONS_RATIFICATION_REPORT.md`.**

| ID | Question | Decision | Status |
|----|----------|----------|--------|
| Q1 | Shared technical engine? | YES — one engine; Report ≠ Operational Form ≠ Official Document remain distinct business concepts | DECIDED (not implemented) |
| Q2 | Tenant-configurable templates? | YES — school-configurable for supported types | DECIDED (not implemented) |
| Q3 | Who manages templates? | Independent RBAC capability delegable via School Admin/Custom Roles; distinct from issuance/finance/payroll | DECIDED (not implemented) |
| Q4 | Who issues certificates? | Independent RBAC capability via Custom Roles; Issuer ≠ Template Manager | DECIDED (not implemented) |
| Q5 | What constitutes Level Completion? | School-configurable Completion Policy; no universal rule | DECIDED (schema future) |
| Q6 | Every Level certifiable? | No — school chooses certificate-eligible Levels | DECIDED (not implemented) |
| Q7 | Course/Workshop/Training certificates? | YES — independent of Academic Level | DECIDED (not implemented) |
| Q8 | Certificate lifecycle? | Draft → Issued → Revoked/Reissued; issued docs never silently altered; reissue traceable | DECIDED (semantics future) |
| Q9 | Certificate numbering? | Optional per school; internal id ≠ school number | DECIDED (not implemented) |
| Q10 | QR/Online verification? | Optional per school; details (data/privacy/URL/payload/revoked behavior) OPEN | DECIDED (details OPEN) |
| Q11 | Historical certificate preservation? | Full immutable snapshot of context/data/template at issuance (ADR-044 Q12) | DECIDED (schema future) |
| Q12 | Payment receipt generation/printing? | Auto-generated after confirmation; printing manual (never forced); Finance authoritative (BR-FIN-035) | DECIDED (not implemented) |
| Q13 | Paper-first attendance? | Configurable (Digital-first/Paper-first); sheet ≠ attendance database; columns never universal | DECIDED (not implemented) |
| Q14 | Official document storage? | Immutable final copy for official documents; reports not automatically stored | DECIDED (backend future) |
| Q15 | Report data-source security? | Predefined/typed/tenant-scoped sources; NO unrestricted SQL | DECIDED (not implemented) |
| Q16 | Output formats? | Preview/Print/PDF/Excel; per-type detail future | DECIDED (not implemented) |
| Q17 | Technology selection? | **DEFERRED to Technical Design**; no library ratified | DECIDED — TECHNOLOGY DEFERRED |

- **School-configurable (non-universal):** Templates · Completion Policy · Certificate eligibility · Certificate numbering · QR/Online Verification · Paper-first Attendance. MAS examples never become universal enums/mandatory behavior.
- **Domain ownership preserved:** the engine owns NO domain logic; Finance (BR-FIN-035), Attendance, and Academic domains remain authoritative.
- **Implementation gate:** Technical Design Act (rendering/template/PDF/Excel/print/storage/snapshot/data-source/security/versioning/verification architecture) → ratified schema/API decisions → separate implementation authorization. **All engine capabilities remain NOT IMPLEMENTED.**

