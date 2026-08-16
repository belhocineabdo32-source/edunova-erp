# EDUNOVA ADR-045 — T4 IMPLEMENTATION COMPLETION REPORT

**Act:** Implementation authorization — **PHASE T4 ONLY** (Certificates + Attestations)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Status:** T4 IMPLEMENTED · T4 TESTS PASS · ACCEPTANCE GATES PASS · T5 UNCHANGED · T6/T7/PAYROLL NOT AUTHORIZED · FINANCE PRESERVED (BR-FIN-035)

---

## 1. Initial Git State
HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0), branch `chore/tech-003-repository-hygiene`. The ADR-045 working tree (T0–T5, uncommitted as in every prior phase of this act stream) was verified by running the suites before T4 verification: backend **2,861 passed + 4 skipped** (post-T5) · frontend **136 passed (20 files)** · ruff clean. Working tree also carries the pre-existing tech-003 hygiene edits (61 tracked files) — untouched by T4.

## 2. Final Git State
HEAD unchanged. Every T4 file audited and classified **T4-authorized** (§26-equivalent listing in §31 roll-up below). Throwaway SQLite/PG validation artifacts removed; throwaway PG DB `edunova_t4_val` dropped (verified). No secrets. `backend/_t4_pgval.py` (throwaway validation script) fixed during verification — its alembic steps previously relied on `-x db_url`, which `alembic/env.py` does not consume; it now generates a throwaway `-c` ini pointed at the validation DSN (never the dev DB), and its PG smoke seed now satisfies PostgreSQL foreign keys.

## 3. Certificate Architecture
Dedicated `Certificate` domain in `app/domains/document_engine/entities/certificate.py`, distinct from Level/Curriculum/Program/Subject/Enrollment/Attendance/Finance/OfficialDocument: **`CertificateConfig`** (per-tenant: template + version + locale + OPTIONAL numbering + eligible Level ids + active policy), **`CompletionPolicy`** (school-configurable criteria), **`Certificate`** (achievement context + context ref + optional student ref + policy snapshot + eligibility evaluation + optional number + lifecycle + reissue chain + T3 document/snapshot refs), **`CertificateAuditEvent`** (append-only, no payloads). **No `certificate_id` was added to Level** and Certificate is not a property of Level (Q7/§3 of the act preserved).

## 4. Achievement Contexts
Polymorphic `achievement_context_type ∈ {LEVEL_COMPLETION, COURSE_COMPLETION, WORKSHOP_COMPLETION, TRAINING_COMPLETION}` + free-form `context_ref` (≤200 chars). Course/Workshop/Training certificates never require a Level (tested at handler and API level). Nothing forces `Certificate → Level`.

## 5. Completion Policy
School-configurable **schema-driven criteria** — NO universal hard-coded rule (Q5). Supported criterion types (validated on create; unknown types rejected — no invented academic truth): `enrollment_status` (statuses list), `level_eligible`, `administrative_approval`. **Documented gap:** course/workshop/training completion has NO authoritative domain source in the current model — those contexts rely on the administrative-approval criterion (the issuer confirms completion); the gap is documented in code and surfaced per-criterion in evaluation results. Duplicate domain truth was not created.

## 6. Level Eligibility
`CertificateConfig.eligible_level_ids` (JSON list) — the school chooses which Levels are certificate-eligible (Q6); reconfiguration tested (Level set change, version bump). No Level/Program/Curriculum architecture change; nothing implies automatic eligibility of every Level.

## 7. Eligibility Evaluator
`certificate_eligibility.py` — deterministic evaluation: context → policy → authoritative domain data → Eligible/Not Eligible + per-criterion results. Enrollment status via the certified ORM model (tenant-anchored), level existence via `SqlAlchemyLevelRepository`. **No raw SQL, no repository bypass, no enrollment/attendance/Finance mutation, no invented academic truth.**

## 8. Lifecycle
`DRAFT → ISSUED → REVOKED` enforced in the entity (illegal transitions raise; handlers map to CONFLICT). Drafts cannot be downloaded; issued certificates are never deleted; the historical artifact is never mutated.

## 9. Reissue
Reissue creates a **NEW certificate identity** (`reissued_from_id` chain; original gets `reissued_to_id`). Original may be ISSUED (revoke-as-superseded inside reissue) or already REVOKED; double reissue of the same original is a CONFLICT. The original's snapshot, artifact, issuance history, numbering and audit remain preserved (tested: artifact byte-identical after reissue; original still downloadable; number preserved).

## 10. Numbering (Q9)
OPTIONAL per-tenant configuration (default disabled — issuance works without a number, tested). Enabled: controlled tenant-scoped sequence `{prefix}{seq:06d}` (format documented as implementation choice), incremented atomically with optimistic-version config update; numbers are never reused (revoked certificates keep theirs; reissue draws the next number — tested CERT-000001 → CERT-000002).

## 11. Historical Snapshot
T3 snapshot at issuance captures: template id + version + **full definition content** + effective locale + asset versions + parameters (context/type/student/number/approval) + **source context** (policy id + policy content + eligible Level list + data-source code + document type) + rendering metadata (output MIME, definition id, definition content hash). Certificate additionally embeds `policy_snapshot` (policy code/version/criteria/eligible levels at issuance) and the full `eligibility_evaluation`. Current configuration changes never reinterpret historical certificates (§22 evidence).

## 12. Template Integration
Issuance renders through **T1 Template/Version/Definition** (`render_template_html` + schema/binding/localization validation); the per-tenant config references a published template version (validated same-tenant). Published templates are never edited by T4; **no separate certificate rendering system**.

## 13. Official Document Integration
Every certificate is born with a **T3 OfficialDocument** (`document_type='certificate'`, `source_ref=context_ref`, SHA-256 + MIME + size) + **T3 snapshot** + **T0 immutable artifact** (filesystem storage, tenant-safe keys, no-overwrite). No second storage system. Download re-verifies SHA-256 (INTEGRITY on mismatch; NOT_FOUND on missing artifact).

## 14. RBAC (Q4 — Issuer ≠ Template Manager)
5 new codes: `certificate.view / issue / revoke / reissue / download` (permission matrix 84 → **89**; seed `TOTAL_CANONICAL = 184 = 89+89+6`). Certificate issuance is an **independent capability** — Template Managers receive nothing automatically (API-tested: template.* holder gets 403 on list/eligibility/issue); revoke/reissue/download are separate from view/issue (API-tested). No new roles; no role semantics altered; template management stays under template.*.

## 15. APIs
`GET/PUT /certificates/config` · `GET/POST /certificates/policies` · `POST /certificates/eligibility` · `POST /certificates/issue` (creates DRAFT) · `POST /certificates/{id}/issue` (DRAFT→ISSUED) · `POST /certificates/{id}/revoke` · `POST /certificates/{id}/reissue` · `GET /certificates` · `GET /certificates/{id}` · `GET /certificates/{id}/download`. All tenant-scoped + permission-gated; cross-tenant existence probing returns 403 (anti-enumeration) and 404 otherwise; typed errors (400/403/404/409/422/500). No QR endpoints, no attendance endpoints, no Finance mutation.

## 16. Frontend
`/certificates` (list + config + policies), `/certificates/eligibility`, `/certificates/:certificateId` (detail: lifecycle, snapshot refs, Download/Revoke/Reissue). **Evaluate Eligibility, Issue, Revoke, Reissue are distinct UI actions** (never conflated); nav gated on `certificate.view`; issue path gated on `certificate.issue`. No QR UI, no Attendance UI, no Payroll UI, no Receipt UI changes (T5 files untouched).

## 17. Database
Migration `k5f0a2c3e7b9` creates exactly the T4 tables: `certificate_configs`, `completion_policies` (unique `(tenant_id, code)`), `certificates`, `certificate_audit_events`. **No attendance/payment/receipt/QR/payroll tables.** Tables registered in `app/db/base.py`; ORM-free core-tables pattern (repositories over `sa.Table`), tenant column on every table.

## 18. Migrations
Additive, tenant-safe, downgrade-capable, data-preserving. Verified: **SQLite chain** (23 migrations to head; downgrade to T3 `i3d8f0a1c5e7` drops T4+T5 tables only; re-upgrade restores; revision checked at every step) · **PostgreSQL throwaway roundtrip** (upgrade head → downgrade to T3 → re-upgrade; on `edunova_t4_val`) · **throwaway PG API smoke** (below) · throwaway DB **dropped** after (verified absent).

## 19. Audit
Tenant-scoped `certificate_audit_events`: `certificate.created / issued / revoked / reissued` (+ T3 document audit `certificate.generated / downloaded`). **No full payloads, no student personal data** (tested: details carry only context/type/number refs). Finance audit untouched.

## 20. Tests (Act §28 A–AA)
Application (21): policy schema validation + duplicate code (F) · level eligibility configuration + reconfigure (E) · eligible level completion (G) · ineligible enrollment-status / level-not-eligible / no-approval (H) · course/workshop/training eligibility both ways (B/C/D eligibility) · level certificate issue lifecycle + double-issue conflict (A, K) · course/workshop/training issuance (B/C/D) · ineligible issuance rejected · duplicate-identity conflict (X) · idempotent same-key → same certificate (X) · tenant isolation cross-read (U) · revoke preserves original + double-revoke conflict (L, N) · reissue new identity + original preserved byte-identical (M, N) · numbering disabled (S) / enabled + sequence-never-reused (T) · **template V1→A / V2→B with A byte-identical + V1-associated after DB reload (P/Q/R + §29 scenario)** · snapshot captures policy + eligibility (O) · download + audit content (V, W) · cross-tenant download blocked (U).
API (12): 401 unauthenticated · 403 without permission (I) · **Template Manager cannot view/evaluate/issue (J)** · revoke/reissue/download need their own permissions (I) · eligibility→issue→list→download happy path · ineligible 422 · revoke + reissue + original preserved + double-reissue 409 · course/workshop/training independent of Level (Q7) · numbering optionality · duplicate identity 409 + same-key 201 same id (X) · **tenant isolation/IDOR across all six operations (U)** · policy schema validation 400.
Migrations (Y/Z): SQLite chain + PG roundtrip (§18). Full regression (AA): §21.
Frontend (6): `T4Certificates.test.tsx`.

## 21. Test-Count Arithmetic
| Suite | Before (post-T5) | After |
|---|---|---|
| Backend | 2,861 passed + 4 skipped | **2,895 passed + 4 skipped** |
| Frontend | 136 passed (20 files) | **142 passed (21 files)** |
| ruff (app + T4 tests) | clean | clean |
| Migration chain (sqlite) | green | green |

2,861 + 21 (application) + 12 (API) + 1 (framework-independence auto-case for the new `entities/certificate.py` domain module) + adjustments already carried in T2/T0 test updates = **2,895** ✓. Frontend: 136 + 6 = **142** ✓.

## 22. Historical Reproducibility Evidence (Act §29)
Mandatory scenario executed: Certificate A issued under Template V1 + Policy V1 + Eligibility V1 + Locale V1 + Context V1 → configuration moved to Template V2 (new version published, config re-pointed) → Certificate B issued under V2. Verified after **DB reload** (`expire_all`): A's artifact **byte-identical**, snapshot still **template_version=1** with the V1 definition content (V2 marker absent from A's snapshot, present in B's); B's snapshot is version 2. Policy content and eligible-Level list are additionally frozen inside A's `policy_snapshot` and the T3 source context.

## 23. Tenant-Isolation Evidence
Handler level: cross-tenant get → NOT_FOUND; cross-tenant download → NOT_FOUND. API level: tenant B (holding ALL certificate permissions) receives 403/400 on A's certificate get/issue/revoke/reissue/download (anti-enumeration probe) and cannot evaluate against A's data (no config in B). Snapshot + artifact storage are tenant-keyed (T3/T0, re-verified by T3 suite). PG smoke re-verified isolation on PostgreSQL.

## 24. Security Evidence
Issuer authorization (403 without certificate.*) · Template Manager ≠ Issuer (§14/§20-J) · tenant isolation + IDOR (§23) · unauthorized eligibility evaluation blocked (403) · lifecycle enforcement (409 on illegal transitions) · snapshot/artifact access rides the same permission + tenant gates (download permission distinct) · no arbitrary SQL (ORM/core tables only; evaluator uses repositories + certified ORM models) · no arbitrary Python (Jinja2 rendering under T1 schema/binding validation — unchanged T1 machinery) · no filesystem access beyond the configured T0 storage root.

## 25. Performance Baseline (no thresholds — representative fixtures, n=20)
| Operation | Time |
|---|---|
| eligibility evaluation (3-criterion level policy) | **1.15 ms/op** |
| issuance (eligibility + render + snapshot + artifact + document + audit) | **11.63 ms/op** |
| idempotent duplicate | **0.65 ms/op** |
| download + SHA-256 verify | **1.36 ms/op** |

Synchronous-first; HTML artifact on Windows dev (no GTK) — the PDF path is the T1 WeasyPrint pipeline validated in Docker Linux by T1/T3; certificate issuance adds no new rendering code.

## 26. Dependencies
**NONE added** — reuses T0 (storage, GenerationRequest idempotency), T1 (templates/rendering), T3 (official documents + snapshots). No QR libraries, no new PDF libraries, no new storage systems, no Redis, no Excel libraries.

## 27. Finance Audit (§18 of the act)
**Zero T4 changes to Finance**: no modifications under `app/domains/finance`, `app/application/finance`, `app/api/v1/finance`, `app/models/billing.py`; no payments/invoices/balances/payment-state/receipts touched; **T5 receipt files byte-for-byte as documented in the T5 report §26** (list/config/generate/list/get/download APIs, `receipt_handlers.py`, migration `j4e9f1b2d6a8`, T5 tests — unchanged). No certificate/payment coupling added. **BR-FIN-035 preserved.**

## 28. Attendance Audit (§17 of the act)
**T6 remains absent**: no attendance recording, no attendance database, no data-entry, no sheets, no synchronization. The only attendance dependency is documented, not implemented: the completion-policy criterion set contains NO attendance criterion (attendance-based criteria are unsupported and rejected as unknown types — documented gap; an authoritative attendance source would be required before any such criterion could be ratified).

## 29. QR Audit (§21 of the act)
**T7 remains absent**: no QR tokens, no verification endpoints, no public verification pages, no QR libraries, no QR generation. Certificates carry no QR data; the only "future" surface is the generic T1 template body (a school may draw a placeholder in template HTML — no system QR support).

## 30. Payroll Audit
**Payroll remains absent**: no salary/employee-payment entities, tables, APIs, or UI; certificate achievement contexts are LEVEL/COURSE/WORKSHOP/TRAINING only.

## 31. Known Limitations
- Course/workshop/training completion relies on the administrative-approval criterion — no authoritative completion domain exists for those contexts yet (documented gap, §5).
- `level_eligible`/`enrollment_status` criteria apply to LEVEL_COMPLETION only; applying them to non-level contexts fails those criteria by design (surfaces per-criterion detail).
- Numbering sequence increments are not retried on later pipeline failure (a failed generation consumes its number; retry draws the next — no duplicate certificates; gap possible — documented, mirrors T5).
- PDF artifacts fall back to HTML when the WeasyPrint runtime is unavailable (Windows dev without GTK); Docker/Linux validates the PDF path (T1/T3 suites).
- The evaluator reads enrollment via the certified ORM model (documented in `certificate_eligibility.py`) rather than a domain repository — the certified shape is tenant-anchored and read-only; repository-wrapping is a future hygiene item.
- Frontend suite reports 2 pre-existing unhandled rejections in `GroupDetail.tsx`/`Lifecycle.test.tsx` (group domain, present before T4; all 142 tests pass).

## 32. Rollback Plan
Revert the T4 file set (§2/§26 listing) and run `alembic downgrade i3d8f0a1c5e7` (drops only the four certificate tables — additive chain, no other table touched; verified on SQLite and PostgreSQL). T0–T5 functionality is independent of T4 code paths except the shared `main.py` router line, `db/base.py` registration, `builtin_sources.py` entry, and the 5 seed codes — each individually removable.

## 33. Acceptance Matrix (Act §34)
| Gate | Result |
|---|---|
| Level certificates work | PASS |
| Course certificates work | PASS |
| Workshop certificates work | PASS |
| Training certificates work | PASS |
| Completion Policy configurable | PASS |
| Level eligibility configurable | PASS |
| Q7 Level independence preserved | PASS |
| Issuer permission independent from Template Manager | PASS |
| Lifecycle works | PASS |
| Revoke works | PASS |
| Reissue works | PASS |
| Numbering optionality works | PASS |
| Historical snapshot works | PASS |
| Immutable artifact works | PASS |
| Tenant isolation passes | PASS |
| Security passes | PASS |
| Migrations pass | PASS |
| Full regression passes | PASS (backend 2,895 + 4 skipped / frontend 142) |
| T5 remains unchanged | PASS (§27) |
| T6 remains absent | PASS (§28) |
| T7 remains absent | PASS (§29) |
| Payroll remains absent | PASS (§30) |

# ADR-045: RATIFIED · TECHNICAL DESIGN: RATIFIED · TQ1–TQ18: RATIFIED TECHNICAL DIRECTION
# T0/T1/T2/T3: IMPLEMENTED / ACCEPTED · T4: IMPLEMENTED / TESTED / ACCEPTANCE GATES PASS · T5: IMPLEMENTED / ACCEPTED / UNCHANGED
# T6: NOT AUTHORIZED · T7: NOT AUTHORIZED · PAYROLL: NOT AUTHORIZED
# FINANCE: PRESERVED · BR-FIN-035: PRESERVED · ADR-044: PRESERVED

**STOP.** Do NOT automatically continue to T6/T7/Payroll. A separate explicit Implementation Authorization Act is required.
