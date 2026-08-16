# EDUNOVA ADR-045 PHASE 0 — GOVERNANCE DECISIONS Q1–Q17 RATIFICATION REPORT

**Act:** Documentation / governance synchronization only (School/Board decisions Q1–Q17 recorded; ADR-045 ratified as architecture direction)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0
**Status:** ADR-045 RATIFIED (direction) · Q1–Q17 DECIDED / RATIFIED DIRECTION · IMPLEMENTATION NOT AUTHORIZED · ZERO APPLICATION CHANGES

---

## A. Ratification Scope
Records the explicitly provided School/Board decisions for the 17 ADR-045 governance questions and synchronizes the authoritative governance documentation. **No implementation, no technical design, no rendering-library selection, no models/APIs/migrations/permissions/frontend/storage/templates/reports/certificates/receipts/printing infrastructure.** Q1–Q17 moved OPEN/PROPOSED → DECIDED / RATIFIED DIRECTION. ARCHITECTURE RATIFIED ≠ IMPLEMENTATION AUTHORIZED.

## B. Baseline HEAD
`f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0, immutable). No tag/release/migration/schema changes. Test baselines unchanged: frontend 115 (16 files) · backend 2,633 — no application tests touched.

## C. Q1–Q17 Decision Table

| ID | Decision (ratified direction) | Status |
|---|---|---|
| Q1 | Reports, Operational Forms, Official Documents share ONE technical engine; Report ≠ Operational Form ≠ Official Document (distinct business concepts) | DECIDED (not implemented) |
| Q2 | Templates configurable at School/Tenant level (supported types; illustrative only) | DECIDED (not implemented) |
| Q3 | Template management via independent RBAC delegable through School Admin / Custom Roles; distinct from issuance/finance/payroll | DECIDED (not implemented) |
| Q4 | Certificate/Attestation issuance via independent RBAC via Custom Roles; Issuer ≠ Template Manager | DECIDED (not implemented) |
| Q5 | Level Completion = School-configurable Completion Policy; NO universal completion rule | DECIDED (schema future) |
| Q6 | School determines certificate-eligible Levels; not automatic | DECIDED (not implemented) |
| Q7 | Course/Workshop/Training completion can issue Certificates independently of Academic Level | DECIDED (not implemented) |
| Q8 | Lifecycle Draft → Issued → Revoked/Reissued; issued docs never silently altered; reissue traceable | DECIDED (semantics future) |
| Q9 | Certificate numbering OPTIONAL per school; internal system id ≠ school certificate number | DECIDED (not implemented) |
| Q10 | QR/Online verification OPTIONAL per school; data/privacy/URL/payload/revoked/auth details OPEN | DECIDED (details OPEN) |
| Q11 | Full historical snapshot of context, data, and template at issuance (ADR-044 Q12) | DECIDED (schema future) |
| Q12 | Receipt auto-generated after confirmation; printing MANUAL (never forced); Finance authoritative (BR-FIN-035) | DECIDED (not implemented) |
| Q13 | Paper-first attendance configurable (Digital-first/Paper-first); sheet ≠ authoritative Attendance database | DECIDED (not implemented) |
| Q14 | Official final documents stored as IMMUTABLE final copy; ordinary reports not automatically stored | DECIDED (backend future) |
| Q15 | Predefined/typed/tenant-scoped data sources; NO unrestricted SQL; safe by construction | DECIDED (not implemented) |
| Q16 | Outputs: Preview / Print / PDF / Excel; per-type support determined by future technical design | DECIDED (not implemented) |
| Q17 | **Technology selection DEFERRED** to a separate Technical Design phase; no library ratified | DECIDED — TECHNOLOGY DEFERRED |

## D. Source-of-Truth Evidence
ADR-045 (governance analysis; §7 historical open questions; §9 decisions) · `governance/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE.md` (analysis + §30 decision register) · `verification/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE_REPORT.md` (evidence) · explicit School/Board decisions in this Act (recorded verbatim, not reinterpreted) · ADR_INDEX · Master Matrix §12 · Master Scenarios §11 · UX Blueprint §15.

## E. ADR-044 Relationship
ADR-044 preserved: Q1–Q3 IMPLEMENTED; Q4–Q17 RATIFIED/DECIDED with implementation authorization determined separately. ADR-045 Q11 explicitly aligns with ADR-044 Q12 (past events retain the configuration context that gave them meaning). ADR-031/034 historical texts preserved (byte-identical; no rewrite). BR-FIN-035 preserved.

## F. Domain Ownership Boundaries
The Document & Report Engine owns NO domain logic: Academic Configuration, Enrollment, Group, Attendance, Finance, Payment, Assessment, Books, Payroll remain authoritative in their domains. Finance remains authoritative for financial transactions (BR-FIN-035 — the engine represents the payment, it does not own amount/pricing/discounts/financial state). Attendance remains authoritative for electronic attendance (the paper sheet is an input form). Academic domains remain authoritative for academic configuration.

## G. Historical Preservation Decisions
Q11: full immutable snapshot of context/data/template at certificate issuance — future configuration changes (level name, curriculum, program, template, branding, signatory) must not alter old certificates. Q14: official final documents stored as immutable final copies (Certificates, Attestations, Payment Receipts). Q11 (context snapshot) and Q14 (rendered immutable document) are DISTINCT protections. Exact snapshot/storage schemas remain future design work.

## H. Security Decision
Q15: predefined/typed/tenant-scoped data sources; administrators never get unrestricted SQL or arbitrary database-query access; safe by construction; tenant isolation mandatory. Q10 (if verification is ever enabled): public data exposure, verification URL, QR payload, privacy, revoked-certificate behavior, auth/no-auth verification remain OPEN until technical/governance design. No cross-tenant document exposure permitted.

## I. Output Decision
Q16: the engine must support Preview, Print, PDF, Excel/Spreadsheet; per-type support (Student List: all four; Attendance Sheet/Receipt/Certificate: Preview/Print/PDF — examples, not final restrictions) determined by future technical design. No rendering implemented.

## J. Technology Deferral
Q17: NO rendering/report technology selected during governance ratification — FastReport, JasperReports, ReportLab, HTML/CSS→PDF, browser print, and any other library are NOT ratified by this decision. The previous technical comparison remains architectural analysis only. Future Technical Design must evaluate options against FastAPI/Python compatibility, frontend architecture, PDF/print/Excel, templates, dynamic data, tenant safety, security, maintainability, licensing, and operational complexity.

## K. Open Implementation/Design Questions (explicitly unresolved)
Completion Policy exact schema · Certificate snapshot exact schema · Certificate reissue semantics · Certificate numbering format · public verification data/privacy · QR payload · template versioning mechanics · template selection rules · template fallback/default behavior · official document storage backend · report retention policy · data-source catalog · data-source authorization model details · output implementation details · technical rendering technology · printer integration · document storage architecture · performance/scaling · localization · signatures · stamps · public verification endpoint · exact RBAC permission names · certificate eligibility configuration UX. **These must not be silently answered by implementation.**

## L. Non-Implementation Verification
NO models/tables/migrations/APIs/services/repositories/certificate-domain/report-domain/document-domain/template-domain/rendering-engine/PDF-engine/Excel-engine/print-integration/QR-verification/document-storage/new-permissions/new-roles/frontend/dependencies. Application test counts unchanged (frontend 115 · backend 2,633). Database/migrations/dependencies/RBAC/seed data unchanged.

## M. Changed Files (documentation only)
`docs/architecture/adr/ADR-045-generic-document-report-engine.md` (RATIFIED + §9–§13) · `ADR_INDEX.md` (row + closing) · `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` (§12) · `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` (§11) · `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` (§15) · `governance/EDUNOVA_GENERIC_DOCUMENT_REPORT_ENGINE_GOVERNANCE.md` (§30 register) · `PROJECT_STATUS.yaml` · `HANDOFF.md` · `CHANGELOG.md` · this report.

## N. Git Audit
HEAD unchanged (`f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff`). Changed files = documentation/governance only. **Zero application source files modified** (verified: no backend/app, backend/tests, frontend/src, alembic, requirements changes attributable to this act). No secrets; no manual DB edits; temp scripts removed.

## O. Final Status

# ADR-045: RATIFIED (ARCHITECTURE DIRECTION ONLY)

**Q1–Q17: DECIDED / RATIFIED DIRECTION**
**Generic Document & Report Engine: ARCHITECTURE RATIFIED**
**Implementation: NOT AUTHORIZED · Technical Design: REQUIRED BEFORE IMPLEMENTATION**
**Reports: NOT IMPLEMENTED · Operational Forms: NOT IMPLEMENTED · Attendance Sheet: NOT IMPLEMENTED · Payment Receipt Engine: NOT IMPLEMENTED · Certificates: NOT IMPLEMENTED · Attestations: NOT IMPLEMENTED · Templates: NOT IMPLEMENTED · PDF/Print Engine: NOT IMPLEMENTED · Excel Export: NOT IMPLEMENTED · QR Verification: NOT IMPLEMENTED · Document Storage: NOT IMPLEMENTED · Payroll Documents: NOT IMPLEMENTED**
**Books: NOT IMPLEMENTED · Assessment Configuration: NOT IMPLEMENTED**
**Academic Configuration: Q1–Q3 IMPLEMENTED · Subject Management: IMPLEMENTED — FRONTEND UX · Program Management: IMPLEMENTED — FRONTEND UX**
**ADR-031: PRESERVED · ADR-034: PRESERVED · BR-FIN-035: PRESERVED · Tenant Isolation: PRESERVED**
**NO APPLICATION CHANGES**

**STOP.** Do NOT begin Technical Design automatically. Do NOT begin implementation automatically. Wait for a separate explicit authorization for the next phase.
