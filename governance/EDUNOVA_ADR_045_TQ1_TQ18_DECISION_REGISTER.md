# EDUNOVA ADR-045 — TQ1–TQ18 TECHNICAL DECISION REGISTER

**Status:** DECIDED — TECHNICAL REVIEW (design decisions only; NOT implementation)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0)
**Companion:** `verification/EDUNOVA_ADR_045_TQ1_TQ18_CONSISTENCY_REPORT.md` (consistency verification — 18/18 PASS)
**Source:** ADR-045 ratified (Q1–Q17) · `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN.md` §AM decomposition

| TQ | Decision | ADR-045 Q | Status |
|---|---|---|---|
| TQ1 | Schema-driven TemplateDefinition (HTML/body, allowed data schema, field bindings, output capabilities, asset references, localization variants) | Q1/Q2/Q3/Q16 | DECIDED (design) |
| TQ2 | Central typed data-source catalog — predefined, typed, tenant-scoped, permission-aware; domain services own retrieval; engine never runs raw SQL/ORM/Python | Q15 | DECIDED (design) |
| TQ3 | Completion Policy schema + evaluator in the Completion BC; no universal rule | Q5 | DECIDED (design) |
| TQ4 | Full structured historical snapshot (≠ Template Version ≠ Rendered Immutable Document; not a DB copy) | Q11 | DECIDED (design) |
| TQ5 | Reissue = new record; original preserved and revoked/superseded; replacement references original; no destructive replacement | Q8 | DECIDED (design) |
| TQ6 | Independent numbering sequence per document type (CERT-/REC-/ATT-…); exact format/reset implementation-level | Q9 | DECIDED (format OPEN at impl level) |
| TQ7 | Opaque high-entropy verification token; QR exposes no internal identifiers; server-side verification | Q10 | DECIDED (payload details impl-level) |
| TQ8 | Storage key = tenant/year/document_type/document_id; key ≠ authoritative identity; metadata authoritative | Q14 | DECIDED (backend choice open) |
| TQ9 | Category-based retention: official = long-term no auto-delete; reports/forms = configurable | Q1/Q14 | DECIDED (design) |
| TQ10 | Rendering = HTML/CSS → strict Jinja2-class → WeasyPrint-class PDF; browser print manual | Q16/Q17 | DECIDED (technical review) |
| TQ11 | Structured Excel exporter (NOT HTML→Excel); separate path; openpyxl-class | Q16 | DECIDED (design) |
| TQ12 | Synchronous-first; background at thresholds; no infra just for the engine | Q16 | DECIDED (design) |
| TQ13 | Administrative/sensitive audit (template/certificate/document/verification events); performance → observability; no sensitive payloads in technical logs | Q3/Q4 | DECIDED (design) |
| TQ14 | Template + localization variants; generic (Arabic/French/English not hard-coded); bilingual possible | Q2 | DECIDED (design) |
| TQ15 | Tenant asset library + controlled references; no arbitrary filesystem paths; asset versions compatible with historical documents | Q2/Q12 | DECIDED (design) |
| TQ16 | Controlled/schema-defined Excel formulas only; no unrestricted formula language | Q16 | DECIDED (design) |
| TQ17 | Multi-factor thresholds + benchmarking (record count, document count, render size, Excel rows, estimated time); exact numbers calibrated later | Q16 | DECIDED (numbers OPEN) |
| TQ18 | Fine-grained business capability permissions (template/certificate/document/report families) — design only, NOT created | Q3/Q4 | DECIDED (design) |

**Consistency:** 18/18 PASS vs ADR-045 Q1–Q17, ADR-044 Q10–Q12, BR-FIN-035, tenant isolation, RBAC, repository architecture, and the existing Technical Design — no conflicts, no governance-required rows.

**Open by design (implementation-level):** TQ6 numbering formats/reset · TQ7 QR payload/endpoint details · TQ8 storage backend (filesystem vs S3) · TQ17 exact threshold numbers (benchmark-calibrated). These must not be silently answered by implementation.

**Status: DECIDED / TECHNICAL REVIEW COMPLETE — no implementation authorized.**
