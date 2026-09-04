# EDUNOVA IDENTIFIER & GROUP CODE STRATEGY (GOVERNANCE PROPOSAL)

**Status:** **PROPOSED — NOT RATIFIED** (analysis/documentation only; zero application changes)
**Date:** 2026-08-17
**Baseline:** `b506d9d` (feat(frontend): add UX-03 reception workspace)
**Basis:** Identifier Strategy Discovery (read-only) + Revised Identifier Strategy Discovery (Group Code Domain Rule, read-only) — both repository-grounded; plus newly confirmed MAS business rules (USER-PROVIDED business context, not otherwise present in the repository as data).
**Historical constraint honored:** ADR-044 (RATIFIED 2026-08-15) treats MAS programmes (Beehive · Family & Friends · Édito · MAS 1–12 …) as **school configuration profiles — never universal behavior**. This proposal derives exclusively from that ratified direction plus the discovery evidence.

---

## 1. Context

EduNova's internal identity model is consistent: **every entity carries a UUID `id` (VARCHAR(36) primary key)** as its machine identity. There is **no central identifier strategy** for human-facing business references. Some entities require **employee-entered codes** (Student `student_code`, Group `code`, Teacher `employee_code`, and the academic-config codes). A few audited outputs have proper system numbering (Certificate, Receipt counters; Invoice-derived number). One **year-based domain convention** (`EnrollmentNumber`, pattern `ENR-YYYY-NNNNNN`) exists as a value object but is **not wired** into persistence, API, or UI. This proposal consolidates that state and proposes a bounded, ratifiable identifier strategy — with the Group code as the central decision.

## 2. Problem

Employees must **manually invent** business codes in several operational flows:

- Student registration requires `student_code` (no generator, no format guidance; duplicates surface as a 409 only after submit).
- Group creation requires `code` (no generator; the legacy MAS system generated it).
- Teacher creation requires `employee_code` (HR/external; semantics unclear).
- Academic config forms require curator-entered codes (Program / Curriculum / Level / Scope / Subject / Class) — these are legitimately curated, but there is no format guidance.

This creates friction, duplicate/inconsistent codes, and identifier drift between modules. The core principle this proposal upholds: **an employee should not have to invent an operational identifier when the system can derive it from structured domain attributes.**

## 3. Existing state (repository evidence)

- **Internal ID:** UUID on every aggregate (students, teachers, groups, enrollments, admissions, lessons, sessions, certificates, programs, curricula, levels, scopes, subjects, contracts, invoices, payments, documents).
- **Student:** `student_code` VARCHAR(30) NOT NULL, **unique per school** `(school_id, student_code)`; required in schema and StudentForm; **mutable** via PUT; referenced by report/roster data sources (display). **No generator.**
- **Teacher:** `employee_code` VARCHAR(30) NOT NULL; **non-unique index** (no tenant column on the legacy table — tenant via user FK); required in TeacherForm; not updatable via the certified update contract. **No generator.**
- **Group:** `code` VARCHAR(20) NOT NULL, **unique per school** `(school_id, code)`; required in GroupForm; **business-inert** (no usage in group domain events/logic). Blueprint (`GROUP_AGGREGATE_SPEC.md`) identifies Group by **UUID + Name** ("English Kids A1 Morning"); no Code field, no Segment field; name unique **within a Program**.
- **Enrollment:** internally UUID; stores denormalized `level_code`/`level_name` (display/reference, snapshot of the chosen Level). The `EnrollmentNumber` value object (`ENR-YYYY-NNNNNN`) exists but is **never instantiated / persisted / exposed** (implementation gap).
- **Admission:** **no code/number field** (UUID + names + program/level + status only).
- **Lesson/Session:** `lesson_number` (positive integer, per-group ordinal, user-provided) and UUID session id. No session code.
- **Certificate:** `certificate_number` VARCHAR(50) nullable; **optional system counter** (`CertificateConfig.next_sequence` → `{prefix}{:06d}`), protected by **optimistic version**; used in printed certificates and UI.
- **Receipt:** `ReceiptConfig.next_sequence` counter (optional numbering).
- **Invoice:** `number` = `INV-{contract_id[:8].upper()}` (derived from contract UUID, not a sequence; unique per contract).
- **Academic config:** Program code unique per **school**; Curriculum per **program**; Level per **curriculum**; Scope per **level**; Subject unique per **school**; Class unique per **school**. All curator-entered, mutable.
- **No database SEQUENCE exists anywhere.** No app-level sequence/counter factory for student/group/enrollment.

## 4. Confirmed MAS rules (evidence + user-provided context)

- **Publisher programmes = school configuration profiles, never universal** (ADR-044 ratified). Beehive, Family & Friends, Édito, MAS 1–12 appear in the repo as school profiles; Imagine appears once in an audit doc; **Les Loustics has no repo presence**; **no `EN-en2/2`-style historical group code exists in the repository**; **no historical MAS data import exists**.
- **Confirmed/newly-provided MAS operations context (USER-PROVIDED, not in repo as data):**
  - Educational segments: **Kids/Children (≈6–11, Primary)** · **Teens (≈12–16, Middle)** · **Senior/older secondary (Secondary)**.
  - **Government-school grade** (e.g., "3rd Primary") is a **separate** concept from educational segment, language level, program, and publisher target audience — **must not be collapsed** into one field.
  - **Publisher target audience** (Beehive→Kids · Family & Friends→Teen/Senior · Édito/Imagine→Adolescent/Grand Adolescent · Loustics→Children) is a **recommendation/default, NOT a restriction**. A school may configure a program for a different segment (e.g., Family & Friends for Kids) — valid; any future mismatch warning must be **non-blocking** absent a separately ratified blocking rule.
  - **Legacy group codes were system-generated** (e.g., `EN-en2/2` = EN(English) · en(Enfant/Children) · 2(group sequence) · 2(language level)); the employee did **not** construct the full code manually.

## 5. Identifier taxonomy

1. **INTERNAL IDENTITY** — UUID primary key; machine identity; immutable; invisible to users (should never be surfaced as a business reference).
2. **SYSTEM-GENERATED BUSINESS IDENTIFIER** — human-readable, searchable, immutable, unique within a defined scope; generated from structured attributes/sequence.
3. **HUMAN-DEFINED OPERATIONAL CODE** — school-meaningful, staff-entered (curated); must NOT be auto-replaced by generic numbering.
4. **EXTERNAL IDENTIFIER** — originates outside the system (payment `reference`, refund `external_reference`, possibly Teacher `employee_code`).
5. **DISPLAY LABEL** — not an identifier (group/level/program names; enrollment `level_code`/`level_name`).
6. **UNKNOWN** — semantics unclear / not evidenced.

## 6. Student strategy

- **Direction:** the Student **reference** should be system-generated so the employee does **not** invent a code.
- Candidate format `STU-YYYY-NNNNNN` — **PROPOSED, NOT RATIFIED** (the only in-repo year format is `ENR-YYYY-NNNNNN`; **no student-year convention exists → OPEN**).
- **Scope/uniqueness:** per **school (tenant)** — Tenants may each hold `STU-000001`.
- **Concurrency:** must use a **transaction-safe counter** (DB uniqueness + atomic allocation / row-lock / dedicated sequence table with retry); a naive app-only increment risks collision under concurrent reception.
- **Immutability / deletion / import:** the reference should be **immutable**; delete behavior and import mapping are **OPEN**; no import pipeline exists to validate a historical format.

## 7. Enrollment strategy

- **Reuse the existing domain convention** (`EnrollmentNumber`, `ENR-YYYY-NNNNNN`). **Do NOT invent another format.**
- **Implementation status:** the value object **exists but is not wired** (no persistence column, no generation, no API/UI exposure). Record this as an **implementation gap**, not a reason for a new format.
- **Uniqueness scope:** proposed per **school/tenant**, year-scoped (format already embeds year).
- **Concurrency/immutability:** same transaction-safe + immutable requirements; wiring decision → see Open Decisions.

## 8. Group strategy (CENTRAL DECISION)

- **Business rule (user-provided, consistent with legacy):** **the group code is system-generated** from structured attributes — the employee selects Subject · Educational Segment · Program · Level, and the **system** determines group sequence and the generated code.
- **Proposed modern format:** `SUBJECT-SEGMENT-LEVEL-GROUP_SEQUENCE` e.g., `EN-K-L2-G02` (`EN`=English · `K`=Kids · `L2`=Level 2 · `G02`=sequence 02).
- **PROPOSED — NOT RATIFIED.** Abbreviations (`K`, `T`, `L2`, `G02`) are illustrative; size/format require ratification.
- **Internal ID vs operational code must remain distinct:** the UUID stays the authoritative identity; the generated code is a human-readable reference.
- **Do not encode everything into the code:** Program, Publisher, Publisher Target Audience, Government Grade must stay **separate fields**; do **not** create `EN-3P-BH-K-L2-G02` (no evidence of such a convention).

## 9. Educational Segment model

- A first-class **Educational Segment** concept (Kids / Teens / Senior, or school-codeable) is **required** before any segment-derived code can be generated — it is **currently absent** from the domain.
- **PROPOSED:** a school-configurable enum/VO on the relevant academic records (subject/program/group), **not** a universal hard-coded set (consistent with ADR-044 "school configuration, never universal").
- Until an Educational Segment field exists and is ratified, any `SUBJECT-SEGMENT-…` generation is **not implementable**.

## 10. Publisher audience vs school segment

- **Publisher target audience = recommendation/metadata on the Program profile** (Beehive→Kids, F&F→Teen/Senior, Édito/Imagine→Adolescent, Loustics→Children).
- **School-configured Educational Segment** is the actual operational value; it may differ (F&F configured for Kids).
- **A mismatch must not block**; it may (later, separately) present a **non-blocking warning**.
- These are two distinct concepts and must not be merged.

## 11. Government grade vs language level

- **Government-school grade** (e.g., 3rd Primary) is a separate concept from: **Language Level** (first-class `levels` entity, unique per curriculum), **Educational Segment**, and **Program**. They **must not be collapsed**, and grade must **not** be encoded into the group code.

## 12. Teacher strategy

- **Do NOT automatically convert `employee_code` to a generated code.**
- Semantics are **unclear / OPEN**: HR identifier vs employee number vs operational vs external vs legacy. It is currently: required, non-unique-indexed, not updatable.
- Direction: treat as an **HM/external staff identifier**; leave as-is pending a product decision; do not invent a new Teacher code.

## 13. Academic configuration strategy (Program / Curriculum / Level / Scope / Subject / Class)

- These are **configuration identifiers**, not transactional. Keep them **curator-controlled, meaningful, stable, searchable**.
- **Do NOT convert them to sequential generated numbers.**
- Keep existing parent-scoped uniqueness (per school / per program / per curriculum / per level).
- Add only **format/hint guidance** in the UI (optionally), not auto-generation.

## 14. Certificate / Finance / Documents strategy

- **Certificate:** `certificate_number` is an **optional system counter** with differing prefix (`CERT-000001`) — **authoritative for printed documents**; keep. Concurrency uses optimistic-version guard; recommend a formal atomic-allocation/retry policy before high-concurrency issuance (proposal only).
- **Receipt:** optional `next_sequence` counter — keep (Finance-authoritative, BR-FIN-035).
- **Invoice:** derived `INV-{uuid8}` — **do not change Finance; preserve authoritative numbering; do not create a parallel numbering system.**
- **Payment / refund** `reference` / `external_reference` are external data (RT-4) — keep.
- **No Finance, no certificate/receipt/invoice changes are proposed.**

## 15. Trusted decision matrix

| Entity | Identifier | Generated? | Human-editable? | Scope | Mutability | Status |
|---|---|---|---|---|---|---|
| Student | `student_code` (→ `STU-…`) | proposed | no (target) | per school | immutable (target) | **PROPOSED / OPEN** |
| Teacher | `employee_code` | no | yes (HR) | none (non-unique idx) | no (update) | **OPEN** |
| Group | `code` (→ structured, e.g. `EN-K-L2-G02`) | **proposed (system)** | no (target) | per school | immutable (target) | **PROPOSED / OPEN** |
| Enrollment | `EnrollmentNumber` (`ENR-YYYY-NNNNNN`) | existing VO (unwired) | no | per school (proposed) | immutable | **PROPOSED (impl. gap)** |
| Admission | — (none) | — | — | — | — | **OPEN** |
| Lesson/Session | `lesson_number` / UUID | user(ordinal)/system | yes/no | per group/global | yes | **CONFIRMED (keep)** |
| Certificate | `certificate_number` | system counter (optional) | no | per-tenant config | no | **CONFIRMED (keep)** |
| Receipt | config `next_sequence` | system counter (optional) | no | per-tenant config | no | **CONFIRMED (keep)** |
| Invoice | `number` (derived) | system (derived) | no | per contract | no | **CONFIRMED (keep; Finance)** |
| Program | `code` | no | yes (config) | per school | yes | **CONFIRMED (curated)** |
| Curriculum | `code` | no | yes (config) | per program | yes | **CONFIRMED (curated)** |
| Level | `code` | no | yes (config) | per curriculum | yes | **CONFIRMED (curated)** |
| Scope | `code` | no | yes (config) | per level | yes | **CONFIRMED (curated)** |
| Subject | `code` | no | yes (config) | per school | yes | **CONFIRMED (curated)** |
| Documents | `source_ref` / UUID | n/a | n/a | tenant | no | **EXCLUDED** |
| Payment | `reference` | external | n/a | — | no | **EXCLUDED (Finance)** |

## 16. Decisions that MUST NOT be silently made

- **Student code format** (`STU-YYYY-NNNNNN`?) → OPEN, requires ratification.
- **Student sequence scope** (per school? per segment+program?) → OPEN.
- **Enrollment generation wiring** (implement the existing `ENR-…` or leave) → OPEN (implementation gap recorded).
- **Group code exact format** (`EN-K-L2-G02` vs alternative) → PROPOSED, OPEN.
- **Group sequence scope** (Subject+Segment+Level vs Subject+Program+Level vs Subject+Level vs tenant) → **no evidence; OPEN.**
- **Group code mutability** (auto-change vs immutable vs archive+new) → OPEN.
- **Educational Segment model** (field/entity, school-configurable values, codes `K/T/S` vs others) → OPEN.
- **Teacher code semantics** (HR/external/operational) → OPEN.
- **Year/reset policy** (year-in-code vs not; reset per year?) → OPEN.
- **Import behavior** (no import pipeline; legacy code mapping) → OPEN.
- **Concurrency strategy** (which transaction-safe primitive) → OPEN (must not be app-only increment).

## 17. Recommended UX consequence (PROPOSAL only)

**NEW STUDENT** — employee sees a system-supplied reference (e.g., `STU-2026-000001`), generated automatically; **no manual code entry**.

**NEW GROUP** — the employee selects **Subject** (English), **Educational Segment** (Kids), **Program** (Beehive), **Level** (Level 2); the system shows the next group sequence (02) and the generated code (`EN-K-L2-G02`); **the employee does not type the code**.

This is a UX direction only; it requires the Schema/format + Educational Segment + sequence decisions to be ratified first.

## 18. Group code alternatives (evaluated)

| Option | Format | Readability | Stability | Extensibility | Risk |
|---|---|---|---|---|---|
| A (proposed) | `EN-K-L2-G02` | high | stable (compact) | +segment+level+seq | requires Segment field; seq scope decision |
| B | `EN-L2-G02` (no segment) | high | very stable | seq per subject+level | drops segment signal |
| C | `EN-BH-L2-G02` (program in code) | med | **low (program rename/change)** | — | program changes destabilize code |
| D | `EN-3P-BH-K-L2-G02` (everything) | low | low | — | over-encoding; **rejected** (no evidence) |
| E | Keep current `En-en2/2` legacy style | med | med | — | entrenched; must be ratified if kept |

**Recommended: Option A** (`SUBJECT-SEGMENT-LEVEL-GROUP_SEQUENCE`), with the caveat that its feasibility depends on the (absent) Educational Segment model and an agreed sequence scope — both still **OPEN/PROPOSED**.

## 19. Sequence scope (recommendation + rationale)

- **Recommendation:** **Subject + Educational Segment + Level** (Option A from the brief) — e.g., `EN-K-L2-G01`, `EN-K-L2-G02`, `EN-K-L2-G03`; a separate audience (`EN Teens Level 2`) restarts its own `G01`, matching how MAS runs distinct year-groups in parallel.
- **Rationale:** aligns the sequence with the fields encoded in the code, so the code is self-describing and the sequence counter is naturally scoped to the values that create it.
- **Honesty caveat:** **there is NO repository evidence for the sequence scope** (no sequence concept exists; blueprint uniqueness is group-Name-per-Program; erp uniqueness is `code`-per-school). Marking the exact key **OPEN** pending an explicit product decision; the recommendation above is a proposal, not a finding.

## 20. Mutability (recommended safest policy)

- **Recommendation: immutability with a new-identity (archive + create) path for structural changes** (Level/Segment/Program/Subject change ⇒ create a new group, retire the old) — matching the existing group lifecycle (PLANNING→…→ARCHIVED, delete-guard) and preserving **historical records** (attendance, enrollments, lessons, assessments, finance references, reports) against a changing code.
- **Alternatives considered:** (A) auto-change code — **rejected**: breaks historical references (violates ADR-044 historical-preservation); (B) keep original forever — acceptable for display but requires clear retirement handling; (C) archive + create — **recommended**.
- **Renames/transfers:** must not silently rewrite the operational code without a ratified policy → **OPEN**.

## 21. Concurrency

- **No DB SEQUENCE exists**; certificate/receipt counters are guarded by **optimistic version** (reject-on-conflict; no atomic lock/auto-retry).
- Any new generator (Student reference, Group code, Enrollment number) **must** use a **transaction-safe primitive**: (1) DB unique constraint on the generated column, AND (2) atomic allocation (row-locked counter / `SELECT … FOR UPDATE` / dedicated per-tenant sequence table) with **retry-on-conflict**.
- A naive application-only `max+1` **will race** under concurrent reception (User A and User B create students/groups simultaneously) — explicitly forbidden design.

## 22. Tenant isolation

- Generated references are unique per **school (tenant)** by default; Tenants may each hold `STU-000001` / `EN-K-L2-G02`/`ENR-2026-000001`.
- Academic config remains parent-scoped (program/curriculum/level).
- Sequence counters must be **tenant-scoped** (and scoped by the chosen sequence key within the tenant).

## 23. Historical preservation

- A generated code changing for an existing group would orphan every historical reference (roster, attendance, finance, reports).
- **Recommendation:** generated identifiers are **immutable once created**; structural changes go through **archive + create**; per ADR-044 Q11/Q12, historical records retain the configuration context that gave them meaning.

## 24. UX consequences (summary)

- No manual student code entry (system reference).
- Group creation = structured selectors + system-generated code (employee never types the code).
- Clear, honest empty/load/error states for any future generator; 409 duplicates become impossible-by-construction for generated fields.
- Academic config codes remain curator-entered with optional format hints.

## 25. Open decisions (unresolved, must not be hidden)

Ratify separately before any implementation: Student code format & scope · Student year/reset · Enrollment `ENR` wiring · Group code exact format & segment codes · Group sequence scope key · Group code mutability · Educational Segment model & values · Teacher code semantics · Year/reset policy per entity · Import behavior & legacy-code mapping · Concurrency primitive. Each is marked OPEN/PROPOSED above and is **not silently decided** by this document.

## 26. Non-goals / implementation boundary

- **No implementation is authorized or implied by this proposal.**
- Nothing here changes: application code, schema, migrations, APIs, permissions, roles, Books, Finance, or UX-01/02/03. Academic config codes remain curated. Publisher target audience and government grade remain **separate** and **not folded into codes**. No parallel numbering system is introduced for Finance/Documents.

---

**FINAL STATUS:**
- **IDENTIFIER STRATEGY:** PROPOSED — NOT RATIFIED
- **GROUP CODE:** PROPOSED — NOT RATIFIED (legacy `EN-en2/2` evidence not present in the repository; recorded as user-provided context)
- **STUDENT AUTO-CODE:** PROPOSED — NOT RATIFIED
- **ENROLLMENT:** EXISTING DOMAIN CONVENTION (`ENR-YYYY-NNNNNN`) — IMPLEMENTATION STATUS TO VERIFY (VO exists, not wired)
- **Books:** UNTOUCHED · **Finance:** UNCHANGED · **UX-01:** UNCHANGED · **UX-02:** UNCHANGED · **UX-03:** UNCHANGED
