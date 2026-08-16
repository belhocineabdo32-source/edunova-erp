# ADR-045 — Generic Document & Report Generation Engine (RATIFIED — DIRECTION)

| | |
|---|---|
| **Status** | **PROPOSED → RATIFIED — 2026-08-16** (created PROPOSED by the Coding Agent per the governance chain; ratified as **architecture direction only** by the School/Board representative 2026-08-16 — `verification/EDUNOVA_ADR_045_PHASE0_GOVERNANCE_DECISIONS_RATIFICATION_REPORT.md`; Q1–Q17 DECIDED; **implementation NOT authorized by this ADR**) |
| **Date** | 2026-08-16 |
| **Governing** | BCMP Constitution v1.0 (FROZEN) — §12 chain (Decision Matrix → ADR → ARB → authorized implementation); ADR-021 (Core Domain Freeze); ADR-027 (tenancy = school 1:1); ADR-028 (tenant-scoped repositories); ADR-044 (Configuration-Driven Academic Model — ratified; Q12 historical preservation); Master Matrix row 251 (Reports/Analytics = new capability requiring Board authorization) |
| **Sequence** | ADR-044 (RATIFIED) → Phase 0 decisions → Phase 1 Q1–Q3 (IMPLEMENTED) → Subject/Program UX completion → ADR-045 (PROPOSED) → **ADR-045 PHASE 0 Q1–Q17 DECIDED / RATIFIED DIRECTION (2026-08-16)** |
| **Precedes** | ARB/Board review and ratification (separate governance act); then governance decisions Q1–Q17 (see §8); then a separate implementation authorization Act |
| **Type** | Governance/architecture proposal — generic, tenant-configurable Document & Report Generation capability (Reports + Operational Forms + Official Documents) |

**Mode: GOVERNANCE ONLY.** This document contains no code, no schema changes, no migrations, no tests, no API changes, no permission changes, no frontend files, no dependencies, no commits. **Nothing in this ADR authorizes implementation.**

---

## 1. Status

**RATIFIED — 2026-08-16 (architecture direction only).** Created PROPOSED by the Coding Agent per the governance sequence; the Q1–Q17 decisions were explicitly provided by the School/Board representative and recorded in §9. **Ratification covers the architecture direction ONLY — implementation is NOT authorized by this ADR and requires a separate Technical Design Act and implementation authorization.** Historical PROPOSED record: the Coding Agent does not ratify ADRs. Evidence and analysis: `governance/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE.md` + `verification/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE_REPORT.md`. MAS operational evidence (attendance sheet, payment receipts, certificates) is treated as school-specific input — never universal rules.

## 2. Context

EduNova has no report, document, template, certificate, receipt, PDF, print, or export capability (verified at HEAD: 0 endpoints/models/dependencies). MAS operational evidence demonstrates three output families: **Reports** (derived information), **Operational Forms** (printable workflow inputs — e.g., the attendance sheet), and **Official Documents** (Payment Receipts, Certificates/Attestations). ADR-044 Q12 ratifies historical preservation: past events retain the configuration context that gave them meaning (issued certificates must not silently change meaning).

## 3. Problem Statement

The school needs printable operational forms and official documents derived from authoritative domain data (attendance sheets from enrollment/group data; receipts from Finance payments; certificates from completion contexts). Without a generic capability, every document type would be built ad hoc, duplicating rendering, templating, tenant isolation, RBAC, and output handling — and risking the Document Engine becoming a second domain database.

## 4. Proposed Decision

EduNova should provide **one reusable, generic, tenant-configurable Document & Report Generation Engine** with the conceptual components **Template + Data Source + Parameters/Filters + Rendering + Output** (Preview / Print / PDF / Spreadsheet if justified), where:

1. **Reports, Operational Forms, and Official Documents share one technical engine** but remain distinct business concepts with distinct data sources, permissions, and lifecycle (Q1).
2. **The engine consumes authorized domain data only** — it owns NO domain logic: not academic configuration, enrollment, attendance, finance/pricing/payment state (BR-FIN-035 preserved), payroll, assessment, or books (Q15/Q26).
3. **Data access is safe by construction** — predefined, domain-owned, tenant-scoped typed data sources; NO unrestricted SQL; no administrator-constructed cross-tenant queries (Q15).
4. **Templates are tenant-scoped and school-configurable** (Q2) with active/inactive lifecycle; versioning and historical preservation follow ADR-044 Q12 (mechanism to be governed — Q11/Q22).
5. **Attendance sheets are operational INPUT forms**, not the Attendance database (Attendance domain remains authoritative) (Q13).
6. **Receipts represent Finance transactions**; Finance owns the transaction (Q12).
7. **Certificates support multiple achievement contexts** (Level Completion AND Course/Workshop/Training Completion) — never modeled as Certificate → Level only (Q5–Q7).
8. **Payroll documents** (payslips) are only noted as a future generic output; Payroll itself remains DEFERRED/NOT_IMPLEMENTED.
9. **Technology is NOT selected by this ADR** — Q17 remains GOVERNANCE REQUIRED (the verification report contains an architecture-level comparison only; FastReport is not ratified by mention).

## 5. Non-Decisions (explicit)

- No template schema, no certificate model, no receipt model, no numbering format, no lifecycle enum, no storage policy, no printing model, no export format list, no verification/QR model, no permission family, no technology choice is proposed as final.
- No MAS value is converted into a universal rule (attendance sheet columns, immediate receipt printing, certificate content fields are all school-configurable candidates — OPEN).
- ADR-031/034 vocabulary freezes remain untouched (no reuse of rejected assessment machinery).

## 6. Consequences (if ratified — direction only)

- **Proposed architecture:** a document/report engine layer consuming authorized domain query services; template definitions as tenant configuration; outputs via pluggable renderers/adapters.
- **Governance prerequisites:** answers to Q1–Q17 (decision register in the verification report §X), then per-surface schema/API ratifications, then implementation authorization.
- **No regression risk:** zero application changes in this Act; all existing domains unchanged.

## 7. Open Governance Questions (classified — NOT answered)

Q1 shared engine · Q2 tenant templates · Q3 template editors · Q4 certificate issuers · Q5 level-completion definition · Q6 every level certifiable · Q7 independent course/workshop certificates · Q8 certificate lifecycle · Q9 numbering · Q10 verification/QR · Q11 historical preservation mechanism · Q12 immediate receipt printing (universal vs configurable) · Q13 paper-first attendance workflow (configurable) · Q14 document storage policy · Q15 data-source security model · Q16 export formats · Q17 technology choice — statuses in the verification report §X (PROPOSED / OPEN / GOVERNANCE_REQUIRED).

## 8. Requirements for Ratification

1. ARB/Board review of this ADR (Constitution §12). 2. Ratification covers the architecture direction ONLY. 3. Governance decisions Q1–Q17. 4. Separate ratified schema/API/technology decisions per surface. 5. Separate implementation authorization Act.

**PROPOSED — 2026-08-16 (Coding Agent). Ratification PENDING — separate ARB/Board act. Nothing in this document authorizes implementation.**

## 9. Phase 0 Governance Decisions Q1–Q17 (DECIDED / RATIFIED DIRECTION — 2026-08-16)

**Supersedes §7 as the governance record: the 17 open questions are RESOLVED by the explicit School/Board decisions below.** §7 remains the historical open-state record (append-only preservation). **DECIDED ≠ IMPLEMENTED — every capability below remains NOT implemented; a separate Technical Design Act (§10) and implementation authorization are required.**

1. **Q1 — Shared technical engine: DECIDED — YES.** Reports, Operational Forms, and Official Documents share ONE generic technical generation engine. **Business distinction preserved:** Report ≠ Operational Form ≠ Official Document — they share technical infrastructure but remain distinct business concepts (no universal business object erasing the distinctions).
2. **Q2 — Tenant-configurable templates: DECIDED — YES.** Templates are configurable at School/Tenant level (Payment Receipt, Attendance Sheet, Student List, Certificate, Attestation — illustrative only). No MAS templates hard-coded.
3. **Q3 — Template management authorization: DECIDED — C.** Independent RBAC capability delegable through School Admin / Custom Roles (School Owner → School Admin/Custom Role → Template Management Permission). Distinct from Certificate Issuance, Finance Management, Payroll. No permission created.
4. **Q4 — Certificate/Attestation issuance: DECIDED — C.** Independent RBAC capability delegable through Custom Roles; Certificate Issuer ≠ Template Manager; issuance authorization separate from template management. No permission created.
5. **Q5 — Level Completion: DECIDED — C.** School-configurable Completion Policy; NO universal completion rule ("all scopes completed" / "final assessment passed" are NOT universal). Schools may define policies from authorized components (required scopes/units, attendance requirements, assessment requirements, minimum result, administrative approval — examples only). Exact policy schema = future design.
6. **Q6 — Certificate-eligible Levels: DECIDED — B.** NOT every Level automatically grants a Certificate; the School determines eligibility per Level (L1 eligible, L2 eligible, L3 not — conceptual). No hard-coded behavior.
7. **Q7 — Course/Workshop/Training certificates: DECIDED — A.** Completion of Course/Workshop/Training can officially issue a Certificate independently of an Academic Level. Supported contexts: Academic Level Completion, Course Completion, Workshop Completion, Training Completion. Certificate ≠ Level-only capability. No Course/Workshop domain implemented.
8. **Q8 — Certificate lifecycle: DECIDED — C.** Draft → Issued → Revoked/Reissued. Issued certificates must not be silently edited in a way that changes historical meaning; Reissue must preserve historical traceability (exact semantics = future technical design). No certificate states/models created.
9. **Q9 — Certificate numbering: DECIDED — B.** Numbering OPTIONAL; each school decides whether it uses a visible certificate number. Internal system identifier ≠ School Certificate Number (internal identifier = implementation concern). No numbering infrastructure.
10. **Q10 — QR/Online verification: DECIDED — B.** OPTIONAL at School/Tenant level (enable/disable). If enabled in a future implementation: public data exposure, verification URL, QR payload, privacy, revoked-certificate behavior, auth/no-auth verification remain OPEN until technical/governance design. Not implemented.
11. **Q11 — Historical certificate preservation: DECIDED — A.** Every issued Certificate/Attestation preserves a COMPLETE historical snapshot of the context, data, and template at issuance (Level name, Curriculum, Program, Template, branding, signatory changes must not alter old certificates). Aligns with ADR-044 Q12. Exact snapshot schema = future design.
12. **Q12 — Payment receipt generation/printing: DECIDED — C.** After Payment confirmation: receipt generated automatically; the USER manually chooses Print (printing NOT forced). Confirm Payment → Receipt generated → Preview/Print/other output. **Finance remains authoritative** for payment/amount/pricing/discounts/financial state; the Document Engine represents the payment, it does not own the financial transaction. **BR-FIN-035 preserved.**
13. **Q13 — Paper-first attendance: DECIDED — A.** Configurable at School/Tenant level (Digital-first / Paper-first modes). MAS: Group → Generate Attendance Sheet → Print → paper marking → later transcription. **Paper Attendance Sheet ≠ Authoritative Attendance Database** (the electronic Attendance domain remains authoritative after transcription). Paper column/session counts must NOT become a universal rule.
14. **Q14 — Official document storage: DECIDED — A.** Official final documents are stored as an IMMUTABLE final copy when formally generated/issued (Certificates, Attestations, Payment Receipts, other designated by future governance). Q14 does NOT require every ordinary Report to be stored permanently (report retention = future design). **Q11 (historical context snapshot) and Q14 (final rendered immutable document) are distinct protections.** No storage implemented.
15. **Q15 — Report data-source security: DECIDED — A.** PREDEFINED / TYPED / TENANT-SCOPED data sources; administrators must NOT get unrestricted SQL or arbitrary database-query access (Report → Authorized Typed Data Source → Tenant Scope → Parameters/Filters → Template → Output). Safe by construction; tenant isolation mandatory. No data sources implemented.
16. **Q16 — Output formats: DECIDED — A.** The engine must support Preview, Print, PDF, Excel/Spreadsheet. Future technical design determines per-type support (Student List: Preview/Print/PDF/Excel; Attendance Sheet: Preview/Print/PDF; Payment Receipt: Preview/Print/PDF; Certificate: Preview/Print/PDF — examples, not final restrictions). No rendering implemented.
17. **Q17 — Technology selection: DECIDED — C — TECHNOLOGY DEFERRED.** Rendering/report technology NOT selected during governance ratification; deferred to a separate Technical Design phase before implementation. FastReport / JasperReports / ReportLab / HTML-CSS→PDF / browser print / any other library are NOT ratified by this decision. The previous technical comparison remains architectural analysis, not authorization.

## 10. Open Items (explicitly NOT resolved by Q1–Q17 — future design questions)

Completion Policy exact schema · Certificate snapshot exact schema · Certificate reissue semantics · Certificate numbering format · public verification data/privacy · QR payload · template versioning mechanics · template selection rules · template fallback/default behavior · official document storage backend · report retention policy · data-source catalog · data-source authorization model details · output implementation details · technical rendering technology · printer integration · document storage architecture · performance/scaling · localization · signatures · stamps · public verification endpoint · exact RBAC permission names · certificate eligibility configuration UX.

## 11. School-Configurable (non-universal) Concepts

Templates · Completion Policy · Certificate eligibility · Certificate numbering · QR/Online Verification · Paper-first Attendance. **MAS operational examples must NOT become universal enums or mandatory behavior.**

## 12. Domain Ownership Boundaries

The Document & Report Engine consumes authorized data from Academic Configuration, Enrollment, Group, Attendance, Finance, Assessment, Books, Payroll — it owns NONE of them. Finance remains authoritative for financial transactions (BR-FIN-035). Attendance remains authoritative for electronic attendance. Academic domains remain authoritative for academic configuration.

## 13. Implementation Gate

**This ADR does NOT authorize implementation.** No models/tables/migrations/APIs/services/repositories/certificate-domain/report-domain/document-domain/template-domain/rendering-engine/PDF-engine/Excel-engine/print-integration/QR-verification/document-storage/new-permissions/new-roles/frontend/dependencies. **Before implementation, a separate Technical Design Act is required** (rendering technology, template technology, PDF renderer, Excel generation, print strategy, storage strategy, immutable-document strategy, snapshot architecture, data-source architecture, security, tenant isolation, performance, versioning, verification architecture). The Technical Design Act is NOT an implementation authorization.

**RATIFIED — 2026-08-16 (architecture direction only; Q1–Q17 DECIDED).** Implementation requires: Technical Design Act → ratified schema/API decisions → separate implementation authorization Act.

