# EDUNOVA ADR-045 — TECHNICAL DESIGN CONSISTENCY VERIFICATION — TQ1–TQ18

**Act:** Verification / documentation only — no implementation
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Source:** `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN.md` (A–AP) · `verification/EDUNOVA_ADR_045_TECHNICAL_DESIGN_REPORT.md` · ADR-045 (ratified; Q1–Q17) · ADR-044 (ratified; Q1–Q17 incl. Q10–Q12) · BR-FIN-035 (Master Matrix §5) · existing tenant isolation (ADR-027/028 §9) · identity RBAC architecture
**Status:** TQ1–TQ18 DECIDED / TECHNICAL REVIEW COMPLETE · CONSISTENCY: **PASS** (18/18) · NO APPLICATION CHANGES

---

## 1. Scope
Verify the 18 technical decisions (TQ1–TQ18) agreed during the Technical Design review for internal consistency, compatibility with ADR-045 Q1–Q17, ADR-044 (esp. Q10–Q12), BR-FIN-035, tenant isolation, RBAC, the repository architecture, and the existing Technical Design. **No implementation.**

## 2. TQ ↔ §AM Decomposition Note
The Technical Design's §AM lists **16 open topic groups** (template definition schema, data-source catalog + authorization details, completion-policy schema + evaluator, snapshot schema, reissue semantics, numbering format, QR payload/endpoint details, storage backend, renderer choice, performance thresholds, audit-log persistence, localization variant model, asset upload flow, Excel formula policy, batch/queue thresholds, exact permission names). **TQ1–TQ18 are the technical review's decomposition of these §AM topics plus two clarifying splits** (TQ13 separates business audit from observability; TQ17 specifies multi-factor threshold calibration). No TQ19+ is invented; all 18 map to §AM content (see §11 delta).

## 3. TQ Decision Summary (authoritative — recorded, not reinterpreted)
TQ1 Schema-driven TemplateDefinition (HTML/body, allowed data schema, field bindings, output capabilities, asset references, localization variants) · TQ2 Central typed data-source catalog (predefined/typed/tenant-scoped/permission-aware; domain services own retrieval; no raw SQL/ORM/Python) · TQ3 Completion Policy schema + evaluator in the Completion BC (no universal rule) · TQ4 Full structured historical snapshot (≠ Template Version ≠ Rendered Immutable Document; not a DB copy) · TQ5 Explicit original→replacement relationship on reissue (original preserved/revoked/superseded; replacement references original; no destructive replacement) · TQ6 Independent numbering sequence per document type (CERT-/REC-/ATT-…; exact format implementation-level) · TQ7 Opaque high-entropy verification token (QR exposes no internal identifiers; server-side verification) · TQ8 Storage key = tenant/year/document_type/document_id (key ≠ authoritative identity; metadata authoritative) · TQ9 Category-based retention (official = long-term, no auto-delete; reports/forms = configurable) · TQ10 Rendering = HTML/CSS → strict Jinja2-class → WeasyPrint-class PDF; browser print manual · TQ11 Structured Excel exporter (NOT HTML→Excel; separate path; openpyxl-class) · TQ12 Synchronous-first; background at thresholds (no infra just for the engine) · TQ13 Administrative/sensitive audit (template/certificate/document/verification events; performance data → observability, not business audit; no sensitive payloads in technical logs) · TQ14 Template + localization variants (generic; Arabic/French/English not hard-coded; bilingual possible) · TQ15 Tenant asset library + controlled references (no arbitrary paths; asset versions compatible with historical documents) · TQ16 Controlled/schema-defined Excel formulas only (no unrestricted formula language) · TQ17 Multi-factor thresholds + benchmarking (record count, document count, render size, Excel rows, estimated time; exact numbers calibrated later) · TQ18 Fine-grained business capability permissions (template/certificate/document/report families; design decisions only — NOT created).

## 4. Consistency Matrix (TQ vs ADR-045 / ADR-044 / boundaries / security)

| TQ | Decision | ADR-045 Q affected | ADR-044 Q affected | Domain boundary | Security impact | Contradiction? | Status |
|---|---|---|---|---|---|---|---|
| TQ1 | Schema-driven TemplateDefinition | Q1/Q2/Q3/Q16 | Q12 (config context) | Engine owns template representation only | Binding schema prevents template injection | none | PASS |
| TQ2 | Typed data-source catalog | Q15 | Q12 | Domain services own retrieval; engine orchestrates | No raw SQL/ORM/Python; tenant-scoped | none | PASS |
| TQ3 | Completion Policy schema + evaluator | Q5 | Q12 | Completion BC owns policy/evaluation | Policy is data; no universal rule | none | PASS |
| TQ4 | Full structured snapshot | Q11 | Q12 | Snapshot on the issued document; engine stores context | Minimal capture; no unrelated PII | none | PASS |
| TQ5 | Original→replacement reissue | Q8 | Q12 | Certificate BC (engine-facilitated) | Non-destructive; audit trail | none | PASS |
| TQ6 | Per-type numbering sequence | Q9 | — | Engine/document metadata | No format ratifies; impl-level | none | PASS |
| TQ7 | Opaque high-entropy token | Q10 | — | Engine/verification surface | No internal IDs in QR; server-side | none | PASS |
| TQ8 | tenant/year/type/doc_id keys | Q14 | — | Storage abstraction | Tenant-isolated keys | none | PASS |
| TQ9 | Category-based retention | Q1/Q14 | — | Storage policy per category | Official docs immutable | none | PASS |
| TQ10 | HTML/CSS → Jinja2-class → WeasyPrint-class | Q16/Q17 | — | Engine rendering | In-process; no external service | none | PASS |
| TQ11 | Structured Excel exporter | Q16 | — | Engine output adapter | No formula injection (values typed) | none | PASS |
| TQ12 | Sync-first + thresholds | Q16 | — | Engine execution model | No new infra | none | PASS |
| TQ13 | Admin/sensitive audit vs observability | Q3/Q4 | — | Audit log (future) | No sensitive payloads in logs | none | PASS |
| TQ14 | Template + localization variants | Q2 | — | Engine template layer | Generic locale keys | none | PASS |
| TQ15 | Tenant asset library + controlled refs | Q2 | Q12 (asset version compat) | Engine/template assets | No arbitrary paths; upload validation | none | PASS |
| TQ16 | Schema-defined Excel formulas | Q16 | — | Engine exporter | No unrestricted formula language | none | PASS |
| TQ17 | Multi-factor thresholds + benchmarking | Q16 | — | Engine execution model | Calibrated; not arbitrary | none | PASS |
| TQ18 | Fine-grained capability permissions | Q3/Q4 | — | RBAC (identity hosts families) | Least-privilege design; not created | none | PASS |

**Result: 18/18 PASS. No CONFLICT. No OPEN rows requiring governance** (TQ7/TQ17 leave implementation-level detail OPEN by design — matching ADR-045 Q10 and §AM; these are EXPLICITLY deferred details, not unresolved conflicts).

## 5. ADR-044 Compatibility (Q10/Q11/Q12 — explicit)
- **Template Version (TQ1/TQ10):** issued documents reference the exact template version used — consistent with ADR-044 Q10/Q11 pattern (version preserved once used; substantive change → new version). No TQ makes current configuration reinterpret historical documents.
- **Completion Policy Version (TQ3):** policy is schema-driven + versioned/effective-dated (design §R) — consistent with ADR-044 Q11 (user-controlled Effective From) and Q12.
- **Asset Version (TQ15):** asset historical versions must remain compatible with historical official documents — explicitly consistent with Q12.
- **Historical Snapshot (TQ4) vs Rendered Immutable Document (TQ14 storage):** both preserved and distinct — consistent with Q12 ("past events retain the configuration context that gave them meaning").
- **No TQ decision causes historical records to be reinterpreted using current configuration.** PASS.

## 6. BR-FIN-035 / Finance Compatibility (explicit)
Flow verified: Payment → Finance confirms (authoritative) → receipt generation (Q12) → immutable receipt (Q14). TQ decisions confirm the engine: **does not own payment state** (TQ2 — Finance owns `get_payment_receipt_data`; engine consumes typed result) · **does not calculate authoritative financial balances** (domain retrieval semantics) · **does not mutate Finance records** (no write path) · **does not roll back a committed payment on rendering failure** (design §W transaction boundary — retryable generation) · **supports retryable receipt generation** (idempotency key on payment_id + template version) · **prevents duplicate financial transactions** (receipt identity per payment; Finance untouched). **BR-FIN-035 PRESERVED — PASS.**

## 7. Tenant Isolation (sweep per TQ)
Data Sources (TQ2: tenant-scoped catalog + services) · Templates/TemplateVersions (TQ1: tenant-owned) · Assets (TQ15: tenant library) · Snapshots (TQ4: tenant-bound issued records) · Documents (TQ8: tenant-keyed storage + tenant-scoped metadata; key ≠ identity — metadata authoritative) · Certificates (TQ5/TQ6: tenant-scoped records + per-tenant sequences) · Verification tokens (TQ7: tenant-scoped, hashed) · Reports/Excel (TQ11: typed tenant-scoped sources only). No TQ introduces a cross-tenant reference. **Tenant isolation PRESERVED — PASS.**

## 8. Security Consistency (threat sweep)
TQ1 (binding schema, no arbitrary Python — autoescape) · TQ2 (no raw SQL/ORM) · TQ15 (no arbitrary filesystem paths; controlled asset references) · TQ7 (opaque tokens — no predictable QR, no internal IDs) · TQ16 (no unrestricted Excel formula language — prevents formula injection) · TQ18 (least-privilege permission design; template execution cannot escalate — templates are data + bindings only) · TQ13 (no sensitive payloads in technical logs). No privilege escalation, no unauthorized issuance path introduced (Q4 capability remains separate). **PASS.**

## 9. Architectural Ownership
Academic/Enrollment/Group/Attendance/Finance own their meaning (unchanged domains). Completion owns policy/evaluation (TQ3). The Document Engine owns only: template resolution, typed data orchestration, rendering, output, official-document storage (TQ1/TQ2/TQ10/TQ11/TQ14/TQ15). **The engine does not become owner of domain truth — PASS.**

## 10. Conflict Rule
No TQ decision conflicts with any ratified ADR decision (matrix §4: 18/18 PASS). No CONFLICT — GOVERNANCE REQUIRED rows were needed. Ratified ADR text was not reinterpreted.

## 11. Technical Design Delta (§AM vs TQ1–TQ18)
| TQ | §AM topic | Relation |
|---|---|---|
| TQ1 | template definition schema | DECIDED (B — schema-driven) |
| TQ2 | data-source catalog + authorization details | DECIDED (B — central typed catalog) |
| TQ3 | completion policy schema + evaluator | DECIDED (B) |
| TQ4 | snapshot JSON schema | DECIDED (B — full structured) |
| TQ5 | reissue semantics | DECIDED (B — original→replacement) |
| TQ6 | numbering format | DECIDED (B — per-type sequences; exact format impl-level) |
| TQ7 | QR payload + endpoint details | DECIDED (B — opaque token; details impl-level) |
| TQ8 | storage backend | CLARIFIED (C — key structure; backend choice remains) |
| TQ9 | retention policy | CLARIFIED (C — category-based) |
| TQ10 | renderer final choice | DECIDED (A — HTML/CSS+Jinja2-class+WeasyPrint-class) |
| TQ11 | Excel exporter | CLARIFIED (B — structured; openpyxl-class) |
| TQ12 | batch/queue thresholds | CLARIFIED (B — sync-first) |
| TQ13 | audit-log persistence design | CLARIFIED (B — admin/sensitive events; observability separate) |
| TQ14 | localization variant model | DECIDED (B — template variants, generic) |
| TQ15 | asset upload flow | CLARIFIED (B — tenant library, controlled refs) |
| TQ16 | Excel formula policy | DECIDED (B — schema-defined only) |
| TQ17 | performance thresholds | CLARIFIED (B — multi-factor + benchmarking) |
| TQ18 | exact permission names | DECIDED (B — fine-grained families; NOT created) |
Classification: already covered = 4 · clarified = 7 · newly constrained = 7 · potentially contradictory = 0 · still open (by design) = implementation-level details (TQ6/TQ7 formats, TQ8 backend, TQ17 numbers). **Required amendment to the Technical Design (description only — NOT executed):** add a §AN+ annex or update §AM to record the TQ1–TQ18 decisions (statuses: DECIDED/CLARIFIED), mark TQ10 as the technical-review rendering decision, and annotate the four impl-level-open items. Historical text remains untouched.

## 12. Git Audit
HEAD unchanged (`f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff`). Changed files this Act: this report, optionally `governance/EDUNOVA_ADR_045_TQ1_TQ18_DECISION_REGISTER.md` (new, repository convention supports registers — mirroring the ADR-044 Phase-0 register pattern), and append-only state records. **Zero application files modified** (verified). No secrets; temp scripts removed.

## 13. Final Status

# TQ1–TQ18: DECIDED / TECHNICAL REVIEW COMPLETE
# CONSISTENCY: PASS (18/18)
# ADR-045: PRESERVED · ADR-044: PRESERVED · BR-FIN-035: PRESERVED · TENANT ISOLATION: PRESERVED
# APPLICATION: NO CHANGES · IMPLEMENTATION: NOT AUTHORIZED
# DEPENDENCIES: NOT INSTALLED · MIGRATIONS: NOT CREATED · APIS: NOT CREATED · PERMISSIONS: NOT CREATED

**STOP.** Do not implement anything. Do not install anything. Do not create migrations/models/APIs/permissions. Do not modify frontend/backend code. Wait for a separate explicit Implementation Authorization Act.
