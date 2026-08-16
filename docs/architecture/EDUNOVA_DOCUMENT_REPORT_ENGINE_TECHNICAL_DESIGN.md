# EDUNOVA — DOCUMENT & REPORT ENGINE — TECHNICAL DESIGN (APPENDIX / RECOMMENDED ARCHITECTURE)

**Status:** TECHNICAL DESIGN — PROPOSED (appendix to `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN.md`) · NOT IMPLEMENTED
**Date:** 2026-08-16 · Baseline: HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0)
**Recommended stack (recommendation only — ratification required):**

```
Template:      HTML/CSS (Jinja2-class, strict autoescape) — tenant-configurable, versioned
PDF:           WeasyPrint-class (in-process, CSS Paged Media; A4/portrait/landscape, headers/footers/PN, RTL/Arabic via CSS + Unicode fonts)
Print:         Browser print (preview → window.print / PDF viewer) — manual only, no server printer coupling
Excel:         openpyxl-class structured exporter (typed rows/columns, dates/currency, no formula injection)
Storage:       DocumentStorage abstraction — local filesystem adapter on a Docker volume first; S3-compatible adapter later; keys {tenant}/{type}/{yyyy}/{mm}/{doc_id}.{ext}; SHA-256 + MIME + size metadata in Postgres; immutable for official documents
Background:    Synchronous-first (threadpool); Redis/queue only beyond future thresholds — not in the initial path
Verification:  Optional (Q10): opaque high-entropy token (hashed), minimal-info public endpoint, rate limited, revoke-aware
Preview:       Same template + same typed data source; never persisted, never issued; PREVIEW watermark
```

**Architecture overview (proposed):**
```
Domain (Academic/Enrollment/Group/Attendance/Finance/Completion-future)
   │  authorized, tenant-scoped typed retrieval (domain-owned query services)
   ▼
Document & Report Engine
   ├── DocumentDefinition (category: REPORT | OPERATIONAL_FORM | OFFICIAL_DOCUMENT)
   ├── Template → TemplateVersion → TemplateDefinition (HTML body + data-binding manifest + assets)
   ├── Typed Data Sources + validated parameters (Q15)
   ├── Renderers (HTML→PDF · HTML preview · Excel exporter)
   └── Output adapters (download / preview / print / immutable storage for official documents)
```
- **Engine owns no domain logic** (BR-FIN-035 preserved; Attendance authoritative; academic domains authoritative).
- **Certificate** = achievement-context polymorphic record (Level/Course/Workshop/Training) + snapshot + lifecycle (Draft→Issued→Revoked/Reissued) — never Level-only.
- **Receipt** = idempotent, Finance-owned data, auto-generated on confirmation, manual print, retryable without payment rollback.
- **Attendance sheet** = operational input form from the enrolled-roster typed source — not the attendance database.

**Implementation phases (PROPOSED):** T0 foundations → T1 template+rendering → T2 reports/forms → T3 official documents (receipts/sheets) → T4 certificates → T5 QR verification. Each requires its own authorization.

**Security:** typed data sources only (no raw SQL/arbitrary code); tenant-keyed storage; permission families (template.manage, certificate.issue/view, document.generate, report.*) future; audit required for official-document events; assets by controlled reference (no paths); logs redacted.

**Rejected options:** FastReport (external .NET service, commercial) · JasperReports (JVM, AGPL) · ReportLab as primary template path (code-driven, no designer) · HTML→Excel · server printer integration.

**This appendix is a technical recommendation — it does not authorize implementation.**
