# Architecture History — EduNova ERP

| | |
|---|---|
| **Status** | OFFICIAL |
| **Version** | 1.0 |
| **Last Updated** | 2026-08-06 |
| **Authority** | Architecture Board (ARB) · ADR_INDEX · BCMP Constitution · PROJECT_STATUS · CHANGELOG · HANDOFF |

---

## Purpose

This document records the architectural evolution of EduNova ERP.

Unlike ADRs — which capture individual decisions at a moment in time — this
document captures the historical evolution of the platform: the phases, the
milestones, the engineering practice that grew out of them, and the lessons
that changed the way we work.

It is the **official historical record** of the architecture.

This document is **append-only**. Past entries are never modified. Corrections
to a past entry are appended as a dated note, never in place.

---

# Timeline

## Phase 0 — Foundation

**Date:** 2026-07-26

### Milestones

- Project created; git repository hardened (GIT-001, 2026-07-29)
- **DDD adopted** — aggregates, domain events, repositories as first-class surface
- **Clean Architecture adopted** — domain → application → infrastructure layering with explicit dependency rules
- **Modular Monolith chosen** — one deployable, bounded contexts in code
- First aggregate: **Program** — ratified as the "Golden Reference" (PROGRAM_AGGREGATE_INTEGRITY_REVIEW, `GOLDEN_AGGREGATE_GUIDELINES.md`), with the full lifecycle (DRAFT/ACTIVE/ARCHIVED), Level/BookPackage/AssessmentPlan sub-entities, 7 domain events, 47 domain tests

### Major Decisions

- The *first* implementation is the contract — Program set the aggregate
  integrity bar every later BC was measured against
- Value objects + identifiers + events are the backbone of every aggregate

### Related ADRs

- Pre-index era (0700-series engineering SOPs) — the process precedent for
  `GOLDEN_AGGREGATE_GUIDELINES.md`

### Lessons Learned

- An aggregate that is designed *before* SaaS infrastructure is written gives
  the whole platform a ratable reference (later amortized by every BCMP cycle)

---

## Phase 1 — Core Domain

**Date:** 2026-07-26 → 2026-07-29

### Milestones

- **Shared Kernel introduced** — `Shared Kernel` package with the 8 frozen
  components (AggregateRoot, DomainEvent, ICurrentUser, IIdGenerator,
  IReadRepository, Guard, Identifier, ConcurrencyToken)
- **Core Domain completed** — 8 bounded contexts built and integrated
  (Program, Level/Program, Group, Enrollment, Finance(Billing), Identity,
  Assessment, Attendance)
- **First Certified BC** — Program BC certified as the reference domain
  (9.85 / 10.0, REFERENCE DOMAIN CERTIFIED)
- **CORE-001 / CORE-001A**: Core Domain release certification — 8 audit notes
  resolved → Core Domain **CERTIFIED v1.0.1** (2026-07-29)
- **ADR-021 — Core Domain Freeze Policy**: Core Domain frozen; all future
  development happens *around* the certified 8 BCs, never inside

### Major ADRs

- ADR-020 — Cross-BC Ownership Conflict Resolution (C1–C10; Ledger/… splits)
- ADR-021 — Core Domain Freeze Policy
- ADR-023 — Repository First Development (GOV-003): *inspect before implement*
- ADR-024 — Strongly Typed Identifier Strategy (generic `Identifier[T]`)

### Lessons Learned

- **Certify then freeze** — once the Core Domain reaches v1.0.1 CERTIFIED, it
  stops changing; this is what makes the later BCMP possible (BCMP never edits
  the frozen certified contexts)
- **Repository First** — auditing the real repository before implementing
  became a company rule (GOV-003), and every evasion of it later produced a
  STOP GATE

### Architecture Impact

- StronglyTypedId (SK-003) piloted on Enrollment → all 17 concrete Id types
- The freeze gives later cycles a stable, testable surface (the certified
  baseline the BCMP defends)

---

## Phase 2 — Finance

**Date:** 2026-07-29 (v1 certification, legacy surface) → 2026-08-04/05 (modernization)

### Milestones

- **Finance Discovery** (BCMP-008) — the finance that reaches the
  pre-program surface was a layered island: `BillingAccount`,
  `PaymentRequest`, `LedgerEntry`, `CashSession`, `FinancialDiscount`,
  `Refund`, `CreditTransfer` DTO surface (from the earliest Finance core)
- **Architecture Review** — FIN-007 Finance BC certification audit: all 12
  audits PASSED, legacy Finance **CERTIFIED v1.0** (2026-07-29 — as part of
  the Core Domain release)
- **Fin-007 heritage**: the pre-BCMP Finance was certified as a *design-level*
  BC — but the design surface (ledger, cash sessions, payment requests,
  refunds, discounts) had **zero production artifacts** (no tables, no
  runtime wiring — a tuple of the "billing router has model issues" era)
- **ADR-035 / BCMP-008 (2026-08-04)**: Finance = **Accounts Receivable** —
  a single evidence-backed BC on the 3 live tables
  `financial_contracts`/`invoices`/`payments`; the ledger/cash-session/refund
  machinery was **REJECTED** (C9 + ADR-022-N4: refunds DEFERRED to v1.1)
- **Invoice retired from the invented catalog** — the invented ledger-era
  invoice/payment-request flow was replaced by the production contract →
  invoice → payment chain (invoice tables live; the island surface retired)
  → Finance **CERTIFIED under BCMP-008** (2026-08-05, after BCMP-008R +
  BCMP-008A corrective + BCMP-008AR focus)

### Key ADRs

- ADR-035 — Finance Domain Modernization Strategy (Approved → FROZEN 2026-08-04)

### Major Risks

- "Legacy billing has model issues": the legacy billing router was unmounted —
  the island was DDD-shaped but had no connection to the real data model
- Rejected vocabulary: cash session / ledger / accounting / payment requests /
  credit transfers / discounts — a permanent Freeze List in the modern BC

### Lessons Learned

- **Ledger SSoT was invented** — the one dynamics novel the repo never
  validated got rejected at evidence review; *live PG is the only oracle*
- **The 9 fictional identifiers** (`BillingAccountId`, `CashSessionId`,
  `PaymentRequestId`, …) were evicted from the shared kernel — vocabulary
  freezes exist because of exact-this

---

## Phase 3 — Identity Platform

**Date:** 2026-07-31 → 2026-08-01

### Milestones

- **Identity Bounded Context** (ADR-026): User, Role, RoleAssignment, Session,
  Credential, Authentication, Authorization — Identity owns identity only
- **Universal Person** — cross-tenant identity anchored by `person_id`
  (User is a global principal; RBAC per tenant)
- **Guardian model** — guardian fields shaped to the real
  `students.guardian_name/guardian_phone` columns (later the Admission BC
  embedded them as VOs — `Person`/`Guardian` entities REJECTED at BCMP-006)
- **RBAC** — roles tenant-scoped; PermissionCode catalog global
- **Authorization Engine** (ID-007) — effective permissions resolved per
  (user, active tenant); `ICurrentUser` (SK-004) carries the ambient context
- **Tenant Strategy** (ADR-027): Tenant = School (1:1); `tenant_id` mirrors on
  every business table — this is what every later modernized BC reuses
- Identity Platform archived as a certified context and the BC-modernization
  *donor* of the "tenant-by-construction" R4 ratchet

### Key ADRs (as registered)

- ADR-026 — Identity Bounded Context
- ADR-027 — Identity Tenant Strategy (Option B: membership via RoleAssignment)
- ADR-025 — Shared Kernel API Freeze (the 8 components frozen at v1.1)

### Lessons Learned

- Identity is the *only* context that another context may depend on (no cycles)
- The identity kernel (frozen shared components + ICurrentUser) became the
  no-cost supply of tenant context for every follow-on cycle

---

## Phase 4 — BC Modernization Program

**Date:** 2026-08-02 → 2026-08-06

### Milestones

- **BCMP created** — ADR-028 Business Context Modernization Strategy
  (hybrid Option D, strangler pattern, additive-only schema, BCMP-001…008 roadmap)
- **BCMP Constitution v1.0** — FROZEN 2026-08-06 (`docs/governance/BCMP_CONSTITUTION.md`)
- **BC-009..011** — the first three *consecutive* cycles certified with **zero
  findings**: BCMP-009 Subjects (2026-08-05), BCMP-010 Students (2026-08-06),
  BCMP-011 Academic Years (2026-08-06)

| Cycle | Context | Certified | Notes |
|---|---|---|---|
| BCMP-001 | Teaching (B greenfield) | 2026-08-02 | descoped from Enrollment by Amendment A1 |
| BCMP-002 | Enrollment (B+C) | 2026-08-02 | ADR-029 extension |
| BCMP-003 | Group (B+C) | 2026-08-02 | island retirement |
| BCMP-004 | Program (B) | 2026-08-02 | 10 legacy endpoints re-routed |
| BCMP-005 | Attendance (B+C) | 2026-08-03 | island retirement |
| BCMP-006 | Admission (B greenfield) | 2026-08-04 | new tables from zero |
| BCMP-007 | Assessment (B greenfield) | 2026-08-04 | 007R→007A→007AR→007B→007BR chain |
| BCMP-008 | Finance (B greenfield) | 2026-08-05 | ledger/cash-session REJECTED |
| BCMP-009 | Subjects | 2026-08-05 | 0 findings / 4 INFO |
| BCMP-010 | Students | 2026-08-06 | 0 findings / 4 INFO |
| BCMP-011 | Academic Years | 2026-08-06 | 0 findings / 3 INFO |

### Program governance

- BCMP Execution Standard ratified (2026-08-02; superseded by the Constitution)
- BCMP Program Checkpoints PC-001 (2026-08-04) and PC-002 (2026-08-05) —
  certified-state captures (12/12 contexts re-executed)
- BCMP Constitution v1.0 — the process itself is now FROZEN (2026-08-06):
  the pipeline (Discovery → ADR → Implementation → Independent Certification →
  Stage-7 two-commit → Freeze) is the official reference for every future cycle

### Lessons Learned

- **Never implement before Discovery** (BCMP-001/003/004/005/006/007 all STOP-GATE:
  the islands were built on fictional schema — the live PG is the only source)
- **Everything the reviewer doesn't re-run is a rumor** — certification is
  independent-ready
- **Renaming and vocabulary matter** — vocabulary freezes are enforced with
  live probes (0 of the rejected concepts may exist)

---

## Phase 5 — Platform Stabilization

**Status:** RESERVED.

This phase is deliberately NOT started. It exists as a placeholder for the
post-BCMP production hardening (deployment, seeding closure, runtime ops,
performance) once the BCMP roadmap completes. **No implementation plans
are recorded for this phase yet.**

---

# Architecture Milestones

Chronological (non-exhaustive; authoritative list = `PROJECT_STATUS.yaml` + `CHANGELOG.md`):

| Date | Milestone |
|---|---|
| 2026-07-26 | Program aggregate — Golden Reference; DDD/Clean/Modular chosen |
| 2026-07-29 | Core Domain **CERTIFIED v1.0.1** (8 BCs); ADR-021 freeze |
| 2026-07-29 | Finance BC legacy **CERTIFIED v1.0** (FIN-007 audit) |
| 2026-07-30 | Shared Kernel SK-001 (DomainEventDispatcher) certified |
| 2026-07-30 | ADR-023 Repository First · ADR-024 Strongly Typed Identifiers |
| 2026-07-31 | ADR-026 Identity Bounded Context approved |
| 2026-07-31 | Shared Kernel v1.1 certified + API freeze (ADR-025) |
| 2026-08-01 | ADR-027 Identity Tenant Strategy (Tenant = School) |
| 2026-08-02 | ADR-028 BCMP strategy · Execution Standard ratified |
| 2026-08-02 | BCMP-001..004 (Teaching/Enrollment/Group/Program) certified |
| 2026-08-03 | BCMP-005 Attendance · BCMP-006 Admission certified |
| 2026-08-04 | BCMP-007 Assessment certified · ADR-035 Finance approved |
| 2026-08-04 | BCMP-PC-001 checkpoint |
| 2026-08-05 | BCMP-008 Finance certified · BCMP-009 Subjects certified |
| 2026-08-05 | ADR-036/037 (Subjects/Students) approved · BCMP-PC-002 |
| 2026-08-06 | BCMP-010 Students certified · BCMP-011 Academic Years certified |
| 2026-08-06 | **BCMP Constitution v1.0 — FROZEN** |

---

# Engineering Evolution

How the engineering process evolved:

1. **ADR process introduced** (2026-07-29) — every architecture decision
   recorded; index maintained (ADR-INDEX)
2. **Decision Matrix introduced** — alternatives + oracle + verdict per ADR
   (seen in ADR-024/…/038 R-ratification style)
3. **Repository-first development** (GOV-003 / ADR-023, 07-30) — audit before
   implementation
4. **Independent certification introduced** — the phases READ-ONLY review
   re-runs everything; findings must be fixed in a corrective cycle
5. **Focused/Corrective chain** — 002A/002AR, 004A/004AR, 005A/005AR,
   007A/007AR/007B/007BR, 008A, 009R — certification only restores on PASS
6. **Stage-7 two-commit certification** — `feat(bcmp-0XX)` + `docs(bcmp-0XX)`
   hash-record (pattern established at BCMP-009)
7. **BCMP Constitution frozen** (2026-08-06) — the process itself is a
   frozen reference (v1.0; change policy: Decision Matrix → ADR → ARB)

---

# Statistics

| Metric | Value (as of 2026-08-06) |
|---|---|
| **Certified BCs** | 12 certified contexts — 11 modernized (Teaching, Enrollment, Group, Program, Attendance, Admission, Assessment, Finance, Subjects, Students, Academic Years) + Identity |
| **Reference Domain** | Program v1.0.0 **CERTIFIED** (9.85/10.0) |
| **Approved ADRs** | 14 (ADR-025 … ADR-038) — all APPROVED/FROZEN; index maintained |
| **Shared Kernel** | v1.1 **frozen** (8 public components; SK-003A/003B/001 lineage) |
| **BCMP** | Constitution **v1.0 FROZEN** (pipeline fixed) |
| **Total Tests** | **2,296 passed / 0 failed** (BCMP-011 gate; baseline 2,187 at BCMP-010) |
| **Static gates** | ruff clean · mypy `app/` 596 files · compileall/configure_mappers OK |
| **OpenAPI** | 85 paths / 115 methods |
| **Alembic** | single head `f6b1a2c3d4e5` gated chain; head == current |
| **Live PostgreSQL** | 34 tables / 11 enums (additive-only, unchanged since PC-001) |
| **Platform status** | PHASE 3 — CORE_FROZEN |

*Note: 2,296 is the certification of the latest cycle (BCMP-011); test-count
lineage per certified gates: 2,204 (BCMP-008 era, head b5f9d3e7c1a2) → 2,097
(BCMP-009, head d7a1b2c3e4f5) → 2,187 (BCMP-010, head e4f8a1b2c9d6) → 2,296
(BCMP-011, head f6b1a2c3d4e5).*

---

# Lessons Learned

Append-only. Each entry records Date · Problem · Decision · Outcome.

1. **(2026-07-26)** — *First-class artifacts*.
   **Problem:** aggregates acted inconsistently.
   **Decision:** formalized `GOLDEN_AGGREGATE_GUIDELINES.md` and integrity review.
   **Outcome:** every later BC inherits a consistent aggregate spine.

2. **(2026-07-29)** — *Inventory before freeze*.
   **Problem:** implicit boundary choices across 8 BCs (C-1..C-10 in ADR-020).
   **Decision:** explicit ADR-020 conflict log + Core Domain frozen at v1.0.1.
   **Outcome:** platform freeze enabled the later bounded-context surgery.

3. **(2026-08-02)** — *Discovery is the moment of truth*.
   **Problem:** BCMP-001/002/003/004/005/006/007 all STOP-GATED when Discovery
   measured islands against the live PG (fictional tables, no tenant).
   **Decision:** ADR-028 (hybrid per-BC strategy); each BC re-anchored to its
   live catalog; islands rejected.
   **Outcome:** 11 cycles ran, 11 without a canceled sprint; 3 consecutive
   zero-finding certifications at the end.

4. **(2026-08-04)** — *A review that cannot re-run a gate is not a review*.
   **Problem:** the 007 series showed estimates-OpenAPI drift (estimate vs
   empirical counts).
   **Decision:** certification reviews must re-execute the gate (roundtrip,
   smoke, OpenAPI measure) with Evidence IDs — never settle for a claim.
   **Outcome:** BC-010/011 claims all independently verified; estimates
   published at ADR-time are ALWAYS reconciled at implementation.

5. **(2026-08-06)** — *Process freeze = product*.
   **Problem:** each cycle added micro-process (stage-7, INFO numbering,
   append-only governance rows).
   **Decision:** BCMP Constitution v1.0 — the pipeline is frozen and
   normative; future changes via (DecisionMatrix + ADR + Board).
   **Outcome:** BCMP-012 (Classes) will run entirely by the constitution.

---

# Future Milestones

**RESERVED — no implementation plans.**

Only officially approved roadmap items appear here (approvals from ADR-028
roadmap + PC-002):

- **BCMP-012 Phase 0 Discovery** — Classes BC (leaf context, ranked last per
  ADR-028 §1; Academic Years modernized; the frozen academic-year reader is
  retained for the legacy class_service until then)
- **Deployment closure** — idempotent seed re-run (INFO-1 seed-family
  supersedure: academic_years.delete / students.delete / subjects.delete
  removed), per BCMP-PC-001 seeding practice
- **ADR_INDEX correction note** for ADR-038 §11 (batch-mode caption vs
  native op.add_column — functional parity verified; recommended at stage-7)
- Deferred-by-rating (v1.1): refunds (ADR-035 C9 / ADR-022-N4), GroupPriceSet
  (ADR-030 R-7), teaching advisor future work (TECH-002 current-user stack)

---

# References

- `ADR_INDEX.md` (14 APPROVED ADRs; ADR-020…038 registrations)
- `docs/governance/BCMP_CONSTITUTION.md` (v1.0 FROZEN — the modern, frozen process contract)
- `docs/governance/BCMP_EXECUTION_STANDARD.md` (pre-constitution operational draft)
- `PROJECT_STATUS.yaml` (authoritative chronology + stats)
- `CHANGELOG.md` (per-sprint detail 1.0.0 → 10.54.0)
- `HANDOFF.md` (phase state summaries)
- `docs/architecture/adr/ADR-028-business-context-modernization-strategy.md` (the 8-BC roadmap)
- `docs/architecture/adr/ADR-035/036/037/038-*` (recent frozen ADRs)

---

*Append-only — no past entry may be changed. Corrections are appended.*