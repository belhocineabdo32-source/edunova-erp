# EDUNOVA — EDUCATIONAL SEGMENT + ATOMIC IDENTIFIER SEQUENCE — TECHNICAL DESIGN & GOVERNANCE RATIFICATION

**Status: DESIGN RATIFIED (six decisions) — rest PROPOSED/OPEN — NO implementation**
**Date:** 2026-08-18
**Ratification note:** This document incorporates **FINAL TECHNICAL DESIGN RATIFICATION (2026-08-18)**. The project owner explicitly approved **exactly six** decisions, promoted below from PROPOSED/OPEN to **RATIFIED** (segment taxonomy, segment configurability, segment placement, atomic sequence mechanism, calendar-year policy, legacy-source-code principle). All other decisions remain OPEN; no implementation is authorized.
**Baseline:** `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` (branch `feat/frontend-ux-01`)
**Mode:** Design + ratification only.

**Authoritative sources**
- `governance/EDUNOVA_IDENTIFIER_SYSTEM_IMPLEMENTATION_AUTHORIZATION_ACT.md` + its verification report
- `governance/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_RATIFICATION.md` (incl. FINAL IDENTIFIER RATIFICATION CORRECTION)
- `governance/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_DECISION_PROPOSAL.md`
- `governance/EDUNOVA_IDENTIFIER_AND_GROUP_CODE_STRATEGY_PROPOSAL.md`
- Repository current state (authoritative), inspected read-only: Student/Enrollment/Group/Subject/Program/Curriculum/Level models, persistence, tests, dialects.

This document resolves **only** the two verified implementation blockers from the previous GO — EXECUTE (which stopped BLOCKED):
1. **Educational Segment** has no authoritative model.
2. **No safe atomic year/sequence mechanism** exists.

Per the act, any design decision with multiple technically valid options is presented as **Option(s) + Recommendation + Consequences** and left **OPEN — REQUIRES EXPLICIT RATIFICATION** for the project owner — never silently ratified.

---

## A. Context (verified blockers)

Pre-flight evidence (read-only, current working tree):
- **Educational Segment / Government Grade: ABSENT** — zero occurrences in `app/models`, `app/schemas`, `app/domains` (only unrelated "segment" uses in document storage keys / permission codes).
- **No atomic counter, no DB sequence, no `SELECT … FOR UPDATE`, no `UPDATE … RETURNING`** anywhere. All `next_id()` = `str(uuid4())`. The only counters (document-engine certificate/receipt `next_sequence`) are plain Integer columns incremented in the domain entity (`self.next_sequence += 1`) and persisted via `update` — a **non-atomic read-modify-write**, forbidden by the ratified concurrency rule.
- Dialects: production **PostgreSQL 17**, tests use **file-based SQLite** engines (e.g., `test_enrollments_api.py`), SQLAlchemy **2.0.51**, python `sqlite3` **3.50.4** (supports `UPDATE … RETURNING` ≥ 3.35).

---

## B. Design Question A — Educational Segment

### B.1 Concept (not interchangeable)
Educational Segment is the **school's operational educational audience/category** (e.g., Kids, Teen, Senior, Grand Adolescent). It is **distinct** from: Government Grade, Language Level, Program, Curriculum, Publisher Target Audience. It must **not** be auto-derived from age, grade, program, curriculum, or publisher audience **unless** an explicit rule is defined and ratified.

### B.2 Proposed taxonomy (owner-provided school context) — RATIFIED
**RATIFIED (explicit owner approval 2026-08-18):**
- Canonical Educational Segments: **Kids=`K` · Teen=`T` · Senior=`S` · Grand Adolescent=`GA`**.
- The **two-character `GA` code is intentional and valid** (the canonical set is 1–2 characters).
- Educational Segment is a **first-class educational concept**.
- **Configurability RATIFIED:** the taxonomy is **canonical and NOT tenant-configurable** — schools cannot redefine `K/T/S/GA`; historical segment values must remain stable.
- Segment codes are immutable once assigned (consistent with the identifier-immutability principle).

### B.3 Placement in the academic chain (minimum authoritative representation) — RATIFIED
**RATIFIED (explicit owner approval 2026-08-18):**
- **Educational Segment is explicitly represented on the Group**; the Group carries an **authoritative segment value** used by the group-code contract.
- The Group Segment is **NOT derived** from age, Government Grade, Program, Curriculum, or Publisher Audience — those may provide context/recommendations but are **not** the authoritative Group Segment.
- (Registration may still *suggest* a segment non-bindingly; the authoritative representation is on the Group.)

Chain: Student ↓ Government Grade ↓ Educational Segment ↓ Subject ↓ Program ↓ Curriculum ↓ Level ↓ Group.

### B.4 Program / Publisher audience rule — RATIFIED/PRESERVED
Publisher Target Audience = **metadata / recommendation, NOT a restriction** (ADR-044 ratified). A school may use a program outside its recommended audience. Design allows **Program↔Segment mismatch → optional non-blocking warning**, never automatic rejection. (Beehive→Kids; Family & Friends→Teen/Senior; Édito/Imagine→Adolescent/Grand Adolescent; Les Loustics→Kids — all recommendations.)

### B.5 Government Grade — OPEN / OUT OF SCOPE (this act)
Government Grade remains a **separate concept** (Primary / Middle / Secondary must not be collapsed into the Segment). Example valid: Government Grade=Middle School · Segment=Teen · Subject=English · Program=Family & Friends · Level=L2. The full Government Grade data model is **not invented here**; it is marked **OPEN / OUT OF SCOPE** for this design.

### B.6 Group code contract — RATIFIED/PRESERVED
**`EN-K-L2-G02`** (`EN`=Subject · `K`=Educational Segment · `L2`=Language Level · `G02`=sequence). Must **not** encode Program, Curriculum, Government Grade, Publisher, Age, or Textbook. If the canonical Segment code taxonomy changes, that is a separate ratification decision (never a silent change).

---

## C. Design Question B — Atomic identifier sequences

### C.1 Sequence scopes
| Identifier | Scope | Status |
|---|---|---|
| Student `STU-YYYY-NNNNNN` | **Tenant + Year** | PROPOSED (format RATIFIED; year policy OPEN — see C.6) |
| Enrollment `ENR-YYYY-NNNNNN` | **Tenant + Year** | PROPOSED (format CONFIRMED; wiring future) |
| Group `EN-K-L2-G02` | **Tenant + Subject + Educational Segment + Language Level** | RATIFIED/PRESERVED |

Examples: English+Kids+L2 → `G01..G03`; English+Kids+L3 → own `G01..G02`; English+Teen+L2 → own `G01..G02`. Student `2026 → 000001..`, `2027` starts independently if the ratified year-based convention requires it. Enrollment follows the same `YYYY` principle. **The counter itself is tenant-scoped** (see C.5).

### C.2 Atomicity — RATIFIED (mechanism)
**RATIFIED (explicit owner approval 2026-08-18):**
- Use a dedicated **`identifier_sequences`** counter mechanism/table.
- The allocation operation **MUST be atomic**, preferred mechanism **`UPDATE … SET value = value + 1 … RETURNING value`**.
- Implementation must use the repository's supported SQLAlchemy/database conventions while preserving the **same business semantics across PostgreSQL and SQLite tests** (SQLAlchemy 2.0.51; SQLite 3.50 supports `UPDATE … RETURNING`).
- **Explicitly prohibited:** `MAX(existing)+1` and any unsafe read-modify-write counter. Concurrency safety is mandatory.

(Background — evaluated options: A dedicated counter + `UPDATE…RETURNING` — ratified; B DB `nextval` (PostgreSQL-only, dialect-divergent) and C row-lock `FOR UPDATE` — not selected.)

### C.3 Counter-table design (if Option A is ratified)
- Table name: `identifier_sequences` (generic; not per-domain, to avoid parallel machinery; alternative per-domain tables presented as Option A-2 if the owner prefers strict domain isolation).
- Columns (SQLAlchemy core Table, mirroring project conventions):
  - `id` UUID PK (project convention)
  - `tenant_id` (school id, NOT NULL, indexed)
  - `sequence_kind` (VARCHAR, NOT NULL — `student` | `enrollment` | `group`)
  - `year` (INTEGER, NULL for group where the scope is the composite key; NOT NULL for student/enrollment)
  - `scope_key` (VARCHAR, NOT NULL — for group: `subject_id|segment|level_id` composite; for student/enrollment: `''` or unused)
  - `current_value` (INTEGER NOT NULL, default 0)
  - `created_at`, `updated_at`
- **Primary key / uniqueness:** `UNIQUE (tenant_id, sequence_kind, year, scope_key)` — this row is the allocation unit; an INDEX on `(tenant_id, sequence_kind, year, scope_key)` for lookup.
- **Increment:** `UPDATE identifier_sequences SET current_value = current_value + 1 WHERE tenant_id=… AND sequence_kind=… AND year=… AND scope_key=… RETURNING current_value` (row inserted on first use within the same transaction).
- **Transaction behavior:** allocation happens inside the same UnitOfWork transaction as the parent entity create (project `SessionUnitOfWork`). On commit, both the counter and the entity persist; on rollback, the entity insert is undone and the counter value **is NOT rolled back** (see C.4) — this is safe because uniqueness is guaranteed by the counter's own unique row + the entity's existing uniqueness constraints.
- **Safety vs concurrent A/B:** two transactions both run the atomic UPDATE; PostgreSQL serializes the row update (second waits then reads the incremented value); SQLite's write-lock serializes writers equivalently. They can never read the same value.
- **If A rolls back:** gap in the numbering; B keeps the value it already read (committed) → no duplicate, historical integrity intact.

### C.4 Failure / retry semantics
- **Gaps are acceptable.** The requirement is **uniqueness and historical integrity, NOT gaplessness** (no governance requires gapless numbering — documented distinction).
- Transaction fails after allocation → counter advanced, insert undone → gap.
- Duplicate submission → entity-level uniqueness already enforced (students `UNIQUE(school_id, student_code)`; groups `UNIQUE(school_id, code)`; enrollment uniqueness to be enforced by the same counter + its unique row) → honest 409.
- API timeout after commit → the record exists; retry would hit uniqueness → 409 (existing pattern).
- `MAX+1` and any non-atomic read-modify-write are **explicitly rejected**.

### C.5 Tenant isolation
- **Constraint level:** `tenant_id` is part of the counter row's unique key; entity uniqueness constraints are tenant-scoped (existing pattern).
- **Domain/application level:** every allocation is issued with the current tenant id from the server-side tenant context (never from the client). No cross-tenant consumption/collision possible.

### C.6 Year policy (Student/Enrollment) — RATIFIED
**RATIFIED (explicit owner approval 2026-08-18):**
- The `YYYY` component of `STU-YYYY-NNNNNN` and `ENR-YYYY-NNNNNN` represents the **CALENDAR YEAR of identifier creation**.
- It does **not** represent the academic year, government school year, or enrollment period.
- **Student identity remains stable across academic years**: a student created in 2026 is `STU-2026-000001` and does **not** receive a new reference in 2027. Academic-year semantics remain in the academic/enrollment context.
- Rollover: a new `(tenant, kind, year)` counter row begins at `000001`; counters never reset mid-year (a rolled-back allocation leaves a gap — see C.4).

### C.7 Identifier immutability — RATIFIED/PRESERVED
Student reference, Enrollment reference, Group code: **immutable after assignment**. Material group identity change → **archive old group + create new group** (never mutate). Historical identifiers are historical facts.

### C.8 Legacy imports — RATIFIED (principle)
**RATIFIED (explicit owner approval 2026-08-18):**
- Historical/source-system identifiers are preserved **separately** from canonical generated identifiers via the conceptual field **`legacy_source_code`** (e.g., canonical `EN-K-L2-G02`, legacy `En-en2/2`).
- The canonical code must **not overwrite or transform** the historical source identifier.
- **Historical preservation itself is RATIFIED.**
- Detailed **import mapping mechanics remain OPEN** and may be designed during implementation; legacy codes are never auto-converted to the canonical format (governance principle §12).

---

## D. Required ratification table

| Decision | Status | Implementation Authorized |
|----------|--------|----------------------------|
| Educational Segment concept (distinct from grade/level/program/curriculum/audience) | RATIFIED (owner approval 2026-08-18) | NO |
| Segment canonical values (Kids/Teen/Senior/Grand Adolescent) | RATIFIED | NO |
| Segment canonical codes (`K`,`T`,`S`,`GA`) | RATIFIED (1–2 chars; GA valid) | NO |
| Segment tenant configurability (canonical, non-configurable) | RATIFIED | NO |
| Segment placement (explicit on Group; not derived from age/grade/program/curriculum/publisher) | RATIFIED | NO |
| Government Grade separation | RATIFIED/PRESERVED (model OPEN / OUT OF SCOPE) | NO |
| Publisher audience = recommendation (non-blocking warning only) | RATIFIED/PRESERVED | NO |
| Student sequence scope (Tenant + Year, `STU-YYYY-NNNNNN`) | RATIFIED (format) / mechanics PROPOSED | NO |
| Enrollment sequence scope (Tenant + Year, `ENR-YYYY-NNNNNN`) | RATIFIED (format) / wiring PROPOSED | NO |
| Group sequence scope (Tenant + Subject + Segment + Level) | RATIFIED/PRESERVED | NO |
| Atomic counter mechanism (`identifier_sequences`, `UPDATE…RETURNING`) | RATIFIED | NO |
| Concurrency requirement (no duplicates under concurrent creation) | RATIFIED/PRESERVED | NO |
| Identifier immutability | RATIFIED/PRESERVED | NO |
| Historical preservation | RATIFIED/PRESERVED | NO |
| Year policy (calendar year of creation) | RATIFIED | NO |
| Legacy source identifier principle (`legacy_source_code`) | RATIFIED (import mapping mechanics OPEN) | NO |

**Nothing in this document becomes implementation-authorized.**

## E. Open decisions requiring explicit ratification (the project owner chooses)

The six ratified decisions above are **closed**. Still **OPEN** (not promoted by this ratification):

1. Exact **Government Grade** data model (its *separation* is ratified; the model is OPEN / OUT OF SCOPE).
2. Detailed **import mapping mechanics** (the preservation *principle* is ratified; mechanics may be designed during implementation but remain OPEN).
3. Counter **rollback/gap policy beyond the ratified principle** (the principle — uniqueness + historical integrity, not gaplessness — is ratified).
4. **API contract changes** for the identifier create flows.
5. **Student/Enrollment/Group migration mechanics**.
6. **Exact database indexes beyond the technical design.**
7. Teacher assignment (conceptual model ratified separately; technical design/implementation OUT OF SCOPE).
8. Substitute-teacher authorization/mechanism.
9. Attendance correction.
10. Teacher attendance recording.

All remain **OPEN**; none is promoted by this act.

---

## F. Final status

```
TECHNICAL DESIGN RATIFICATION: COMPLETE
Educational Segment:           RATIFIED
Segment Codes:                 K / T / S / GA
Segment Configurability:       CANONICAL / NON-CONFIGURABLE
Segment Placement:             GROUP
Atomic Identifier Sequence:    identifier_sequences
Atomic Allocation:             UPDATE + RETURNING
Year Policy:                   CALENDAR YEAR
Legacy Identifier:             legacy_source_code
Implementation:                NOT AUTHORIZED
Database:                      UNCHANGED
Backend:                       UNCHANGED
Frontend:                      UNCHANGED
Migrations:                    NONE
APIs:                          UNCHANGED
Permissions:                   UNCHANGED
Roles:                         UNCHANGED
Books:                         UNTOUCHED
Finance:                       UNCHANGED
UX:                            UNCHANGED
Staged:                        NONE
Commit:                        NONE
```

*End of Technical Design & Ratification package. The six ratified decisions await a separate **GO — EXECUTE** instruction before implementation; all other decisions remain OPEN.*
