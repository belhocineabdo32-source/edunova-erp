# EDUNOVA ADR-045 — TECHNICAL DESIGN RATIFICATION (ANNEX)

**Status:** TECHNICAL DESIGN RATIFIED (append-only annex — historical decision text preserved)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Ratification basis (recorded — not reinterpreted):**
1. `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN.md` (A–AP)
2. `verification/EDUNOVA_ADR_045_TQ1_TQ18_CONSISTENCY_REPORT.md` (consistency PASS — 18/18)
3. `governance/EDUNOVA_ADR_045_TQ1_TQ18_DECISION_REGISTER.md` (TQ1–TQ18)

---

## 1. Ratification Statement

**ADR-045 Technical Design: RATIFIED.**
**TQ1–TQ18: RATIFIED TECHNICAL DIRECTION.**
**Consistency: PASS — 18/18.**
**Implementation: NOT AUTHORIZED.**
**Technology:** Ratified according to the TQ10/TQ11 technical direction (HTML/CSS + Jinja2-class + WeasyPrint-class rendering; structured Excel exporter) — **dependencies are NOT installed by this Act.**

This annex is append-only: it does not rewrite or delete any historical ADR-045, Technical Design, or register text.

## 2. Ratified Technical Decisions (recorded exactly — no reinterpretation, no TQ19+)

| TQ | Ratified decision |
|---|---|
| TQ1 | Schema-driven TemplateDefinition (HTML/body, allowed data schema, field bindings, output capabilities, asset references, localization variants) |
| TQ2 | Central Typed Data Source Catalog — predefined, typed, tenant-scoped, permission-aware; domain services own retrieval; engine never runs raw SQL/ORM/Python |
| TQ3 | Completion Policy Schema + Evaluator (Completion bounded context; no universal rule) |
| TQ4 | Full Structured Historical Snapshot (≠ Template Version ≠ Rendered Immutable Document; not a DB copy) |
| TQ5 | Explicit Original → Replacement relationship for Reissue (original preserved/revoked/superseded; no destructive replacement) |
| TQ6 | Independent sequence per Document Type (exact format/reset = implementation-level) |
| TQ7 | Opaque High-Entropy Verification Token (QR exposes no internal identifiers; server-side verification) |
| TQ8 | Tenant + Year + Document Type + Document ID storage key (key ≠ authoritative identity; metadata authoritative) |
| TQ9 | Category-based retention: Official Documents long-term/no auto-delete; Reports/Operational Forms configurable |
| TQ10 | HTML/CSS + Jinja2-class + WeasyPrint-class rendering architecture; browser print manual |
| TQ11 | Structured Excel Exporter (NOT HTML→Excel; separate path; openpyxl-class) |
| TQ12 | Synchronous-first + Background Processing at thresholds (no infra just for the engine) |
| TQ13 | Administrative/Sensitive Audit (template/certificate/document/verification events; performance → observability; no sensitive payloads in technical logs) |
| TQ14 | Template + Localization Variants (generic — Arabic/French/English not hard-coded; bilingual possible) |
| TQ15 | Tenant Asset Library + Controlled Asset References (no arbitrary filesystem paths; asset versions compatible with historical documents) |
| TQ16 | Controlled / Schema-defined Excel Formulas only (no unrestricted formula language) |
| TQ17 | Multi-factor Background Thresholds + Benchmarking (record count, document count, render size, Excel rows, estimated time; exact numbers calibrated later) |
| TQ18 | Fine-grained Business Capability Permissions (template/certificate/document/report families) — **DESIGN ONLY** |

## 3. Open Implementation-Level Details (intentionally open — NOT governance conflicts)

Exact numbering format · exact QR payload details beyond the opaque-token principle · final storage backend selection within the storage abstraction · exact numeric background thresholds · implementation-specific API contracts · implementation-specific database schema · implementation-specific renderer configuration. **These do not reopen ratified decisions.**

## 4. Historical Preservation (ADR-044 Q12 remains authoritative)

Explicitly preserved: **Template Version ≠ Historical Snapshot ≠ Rendered Immutable Document.** Also preserved: **Asset Version, Completion Policy Version, Template Version** — so that historical documents retain the configuration context that gave them meaning. No ratified decision causes historical records to be reinterpreted using current configuration.

## 5. Domain Ownership (preserved)

Academic → academic truth · Enrollment → enrollment truth · Group → group truth · Attendance → attendance truth · Finance → payment truth · Completion → completion policy/evaluation · **Document Engine → template resolution, authorized typed data orchestration, rendering, output, official document storage.** The Document Engine does NOT become owner of domain truth.

## 6. Finance Safeguard (BR-FIN-035 preserved)

Payment flow: Finance confirms payment → receipt generation → immutable receipt document → manual print. Rendering failure must NOT mutate or roll back an already committed financial transaction. Receipt generation must remain retryable and idempotent.

## 7. RBAC Safeguard

TQ18 is **RATIFIED AS DESIGN ONLY.** No permissions created; no roles modified; no RBAC code modified; the permission matrix is unchanged. Future implementation must separately authorize creation of the actual permissions.

## 8. Final Status

# ADR-045: RATIFIED · Q1–Q17: RATIFIED DIRECTION · TECHNICAL DESIGN: RATIFIED · TQ1–TQ18: RATIFIED TECHNICAL DIRECTION · CONSISTENCY: PASS — 18/18
# IMPLEMENTATION: NOT AUTHORIZED · APPLICATION CHANGES: NONE
# DEPENDENCIES: NOT INSTALLED · MIGRATIONS: NOT CREATED · APIS: NOT CREATED · PERMISSIONS: NOT CREATED
# ADR-044: PRESERVED · BR-FIN-035: PRESERVED · TENANT ISOLATION: PRESERVED

**STOP.** Do NOT begin implementation. Wait for a separate explicit IMPLEMENTATION AUTHORIZATION ACT.
