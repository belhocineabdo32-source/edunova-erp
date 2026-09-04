# EDUNOVA — MAS ACADÉMIE ACADEMIC CONTENT KNOWLEDGE BASE — DESIGN PROPOSAL

**Status: PROPOSAL ONLY — design/governance; implementation NOT authorized**
**Date:** 2026-08-20
**Mode:** Design only. No code, no schema, no migration, no seed, no importer, no DB write, no Excel change, no API/frontend, no Registration/Student/Enrollment/Group or Books/Finance/Attendance/Teacher work.
**Status vocabulary:** RATIFIED (binding, preserved) · OPEN (undecided) · PROPOSED (this document suggests; needs approval) · IMPLEMENTATION DEPENDENCY (ratified principle; implementing needs authorization) · OUT OF SCOPE.

Writing this document ratifies **nothing**.

---

## 1. Governance principle (preserved)

The following are **RATIFIED** and this design preserves them without change:

- MAS academic structure is **school-specific** (do not generalize MAS mappings to other schools).
- MAS Levels are **NOT** Government School Years; Government education year is stored **separately on Student registration**.
- MAS Level 1–12 is a **MAS-specific progression system**.
- **Starter** remains separate where specified.
- Do **not** infer CEFR equivalence unless explicitly ratified.
- Do **not** infer Educational Segment.
- Subject canonical tokens remain `English→EN`, `French→FR`, `Arabic→AR`; `subject.code` is NOT the canonical token.
- Historical Group codes remain unchanged.
- Existing academic reference data must not be silently rewritten.
- **FNF re-parenting** remains a separate governed issue unless explicitly resolved (currently BLOCKED).
- This act does **NOT** authorize implementation.

## 2. Existing project read (what exists today — reuse first)

Inspected (read-only): `governance/`, `verification/`, `backend/app/`, `backend/alembic/`, `backend/tests/`, and the existing Books, Program, Curriculum, Level, Subject, Student, Enrollment, Group, and Assessment modules.

**Reusable existing entities (do not duplicate):**
- **Program / Curriculum / Level** — DDD aggregates + ORM (tenant-owned `school_id`/`tenant_id`), hierarchy `Program → Curriculum → Level`. Current records include the MAS programs and levels (e.g. Beehive `L2–L4`, Edito `A1–B2`, Imagine `L1`, Les Loustics `L1/L2`, and legacy `eng/FNF/L1`).
- **Books (ADR-044 Phase 2)** — `book_source_books` (physical textbook catalog: `title`, `publisher_ref`), `book_products` (**already FK to `level_id`** and `source_book_id` — a physical book scoped/used at a level), `book_packages` (+ items), with additive tables and a migration.
- **Assessment (BCMP-007/ADR-034)** — `assessments` (**already linked to `program_id` + `level_id` + `group_id`**, status lifecycle), `assessment_results` (per-`student_id`: `overall_score`, `overall_grade`, `pass_fail`, comments, recorded-by/at), `assessment_notes`.
- **Subject / Student / Enrollment / Group** — existing aggregates; unaffected.

**Gaps (what is missing for the KB):** physical-book ↔ **MAS Level (1–12)** many-level mapping with unit ranges; **Unit / Lesson** structure; **Skill** taxonomy; normalized **Learning Objective**; **assessment sections + skill/objective surface scoring**; **assessment plan** per MAS level; **age-group** metadata; **source provenance** on academic-content rows.

## 3. Source material (MAS-specific, not generic)

The owner-supplied MAS blueprint is a **MAS-specific mapping** and must not be transformed into generic CEFR/grade mappings:

| Program | Book / Level → MAS Level |
|---|---|
| Family and Friends | Starter separate; Book 1→MAS L1+2 · Book 2→MAS L3+4 · Book 3→MAS L5+6 · Book 4→MAS L7+8 · Book 5→MAS L9+10 · Book 6→MAS L11+12 |
| Beehive | Starter separate; Book 1→MAS L1+2 … Book 6→MAS L11+12 (same pattern) |
| Édito | A1→MAS L1+2 · A2→MAS L3+4 · B1→MAS L5+6 · B2→MAS L7+8 · C1→MAS L9+10 · L11–12 reserved/open per the supplied design |
| Les Loustics | Book 1→MAS L1 · Book 2→L2 · Book 3→L3 · Book 4→L4 · Book 5→L5 · Book 6→L6 |
| Imagine | Book 1→MAS L1 · Book 2→L2 · Book 3→L3 · Book 4→L4 |

Marked **SOURCE-DERIVED** (owner-supplied), not generalized.

## 4. Official book names (preserve exactly)

Preserve the exact supplied terminology; no silent rename. Examples (full list in the supplied source):

- Family and Friends: `Family and Friends Starter Class Book`, `Family and Friends Starter Workbook`, `Family and Friends 1 Class Book`, `Family and Friends 1 Workbook`, … `Family and Friends 6 …` (Class Book + Workbook).
- Beehive: `Beehive Starter Student Book`, `Beehive Starter Workbook`, `Beehive 1 Student Book`, `Beehive 1 Workbook`, … `Beehive 6 …`.
- Les Loustics: `Les Loustics 1 Livre de l'élève`, `Les Loustics 1 Cahier d'activités`, … `Les Loustics 6 …`.
- Édito: `Édito A1 Livre de l'élève`, `Édito A1 Cahier d'activités`, … `Édito C1 …`.
- Imagine: `Imagine 1 Livre de l'élève`, `Imagine 1 Cahier d'activités`, … `Imagine 4 …`.

## 5. Book → Level relationship (PROPOSED)

One physical book maps to **multiple MAS Levels**; the database must **not** duplicate the physical Book:

- Reuse **`book_source_books`** for the physical book (one row per official title).
- **NEW `academic_book_level`** (BookLevelMapping): `book_source_id`, `mas_level_id`, `sequence`, `unit_start`, `unit_end`, `half`/`period`, `notes`. Example: `Family and Friends 1` → MAS Level 1 (Units 1–7) and MAS Level 2 (Units 8–15).
- No duplicate physical-book rows for two levels. **PROPOSED** (table + semantics require ratification).

## 6. Age group (PROPOSED — metadata only)

- **NEW `academic_age_group`**: `program_id`/`book_id`/`level_id`(context), `min_age`, `max_age`, `label`, `source_provenance`.
- **Never infer** age from Government Grade, DOB, Segment, Program name, or textbook name unless the source explicitly provides it.
- Distinguish and keep separate: **recommended age range** (metadata) · **actual student age** (Student DOB is authoritative for the student) · **MAS target audience** (publisher recommendation).

## 7. Unit structure (PROPOSED)

- **NEW `academic_unit`**: `book_source_id`, `unit_number`, `title` (only if supplied — do not invent), `sequence`, `scope`.
- **NEW `academic_lesson`**: `unit_id`, `lesson_number`, `title`, `type`, `sequence`.
- Model `Book → Unit → Lesson`; capture only supplied titles; unknowns marked OPEN.

## 8. Family and Friends content model (SOURCE-DERIVED)

- Lesson structure (supplied): L1 `Words` · L2 `Grammar` · L3 `Words in Context / Song` · L4 `Phonics` · L5 `Skills Time! Reading` · L6 `Skills Time! Listening, Speaking, Writing`.
- Assessment structure (supplied): `Vocabulary · Grammar · Phonics/Spelling · Reading/Writing`.
- Not claimed publisher-verified beyond the supplied source.

## 9. Beehive content model (SOURCE-DERIVED)

- Unit structure (supplied): `Vocabulary & Grammar 1 · Vocabulary & Grammar 2 · Reading · Listening & Speaking · Writing · Global Skills / Team Up!`.
- Assessment (supplied): `Vocabulary 1 & 2 · Grammar 1 & 2 · Reading/Writing · Listening`.
- Preserve uncertainty where exact scoring differs between tests.

## 10. Les Loustics (SOURCE-DERIVED)

- Unit structure: `Leçons 1–5 · Petit Doc · Projet · Bilan`.
- Assessment: `Compréhension de l'oral · Production orale · Compréhension des écrits · Production écrite` — 20-point model `5+5+5+5`.

## 11. Édito (SOURCE-DERIVED)

- Unit structure: `Documents · Grammaire · Vocabulaire · Phonétique · Civilisation/Francophonie · Ateliers · L'essentiel`.
- Assessment: `CO · CE · PE · PO` — supplied model `10+10+10+10 = 40`.

## 12. Imagine (SOURCE-DERIVED)

- Unit structure: `Leçon 1 · Leçon 2 · Leçon 3 · Culture · Fais le point · Fais le bilan`.
- Assessment: `CO · CE · PE · PO` — supplied model `10+10+10+10 = 40`.

## 13. Learning Objectives (PROPOSED)

**NEW `academic_learning_objective`** (normalized): `book_source_id`, `unit_id` (nullable), `lesson_id` (nullable), `objective`, `skill_id`. It allows `Book/Unit/Lesson → Objective → Skill`.

- Do **NOT** invent individual learning objectives that were not supplied.
- The design supports later ingestion of detailed book/unit content.

## 14. Skills (PROPOSED taxonomy — not globally mandatory)

**NEW `academic_skill`** with a normalized taxonomy: `LISTENING, SPEAKING, READING, WRITING, VOCABULARY, GRAMMAR, PHONICS, PRONUNCIATION, CULTURE, PROJECT` (+ extensible `OTHER`).

| Skill set | Status |
|---|---|
| Taxonomy itself | PROPOSED |
| Default skill list | PROPOSED / SOURCE-DERIVED (from the series models) |
| Making it globally mandatory for every curriculum | OPEN (deliberately not assumed) |
| Per-series skill mapping | SOURCE-DERIVED |

## 15. Assessments (PROPOSED — reuse + extend)

- Reuse existing **`assessments`** (already carries `program_id`, `level_id`, `group_id`) — add optional **Book / MAS Level / Unit or Unit-range** linkage via mapping tables.
- **NEW `academic_assessment_section`** (per-skill/per-criterion section with `max_score`, `section_type`) and **`academic_assessment_mapping`** (assessment ↔ unit(s)/objective/skill/criterion).
- Assessment types: `UNIT_TEST, PROGRESS_TEST, SKILLS_TEST, MID_YEAR, FINAL, CONTINUOUS_ASSESSMENT, MOCK_DELF, OTHER` (extensible; not every Program uses every type).

## 16. Assessment scoring (PROPOSED — flexible, not hardcoded)

Scoring is **per-section and program-configurable** (no global single model):

| Program | Sections → score |
|---|---|
| Les Loustics | Listening 5 · Speaking 5 · Reading 5 · Writing 5 = 20 |
| Édito | CO 10 · CE 10 · PE 10 · PO 10 = 40 |
| Family and Friends | Vocabulary 5 · Grammar 5 · Phonics 5 · Reading/Writing 5 = 20 |
| Beehive | (per supplied Vocabulary/Grammar/Reading/Writing/Listening weights; exact per-test scores marked uncertain) |

Represented by `academic_assessment_section.max_score` + section-type, not a fixed global formula.

## 17. MAS Level assessment plan (PROPOSED — represent the supplied blueprint)

Represent per program × level-parity count via **NEW `academic_assessment_plan`**: `program_id`, `level_parity` (starter/odd/even or explicit MAS Level), `assessment_type`, `count`.

- Family and Friends: Starter = 9 Unit Tests, 3 Progress, 1 Final; **Odd** (1,3,5,7,9,11) = 8 UT, 4 PT, 1 Mid-Year; **Even** (2,4,6,8,10,12) = 8 UT, 6 PT, 1 Official End-of-Year.
- Beehive: Starter = 8 UT, 0 Progress, 1 Final; **Odd** = 5 UT, 1 PT, 1 Mid-Year; **Even** = 5 UT, 2 PT, 1 Official End-of-Year.
- Not implemented here — only the data representation is designed.

## 18. Unit → Assessment relationship (PROPOSED)

Support all cases without duplication:

- one Unit → Unit Test;
- Units 1–3 → Progress Test;
- MAS Level → Mid-Year / Final;
- a test over a skill set.
- Implement via `academic_assessment_mapping` (assessment ↔ unit(s)/level/skill) with a scope type.

## 19. Student results (PROPOSED — future; reuse existing)

- Reuse existing **`assessment_results`** (student + overall_score/grade/pass_fail).
- **Future** per-section/skill/objective result detail (score, max_score, percentage, skill, objective, assessment_section, teacher, date, notes) via a result-detail/attempt shape.
- Do **NOT** modify current Student/Enrollment/Assessment behavior; no implementation.

## 20. Book components (PROPOSED — optional per series)

Component dimension: `Class Book, Student Book, Workbook, Cahier d'activités, Teacher's Guide, Teacher Resources, Assessment Resources, Audio, Video, Digital Resources`.

- Do **not** assume every component exists for every series; model as optional attributes/mappings on source books.

## 21. Source provenance (PROPOSED — critical)

Every academic-content record carries provenance: `source_type ∈ {OWNER_SUPPLIED, PUBLISHER_OFFICIAL, VERIFIED_EXTERNAL, INFERRED, PROPOSED}`, plus `source_reference`, `source_date`, `verification_status`.

- Owner-supplied MAS methodology and publisher facts must not be mixed; a record can be consumed/stored only with its provenance.

## 22. Age / Government education separation (RATIFIED principle, applied)

Two **separate dimensions**:

- **Government**: Primary Year 1–5 · Middle School Year 1–4 · Secondary Year 1–3 (stored separately on Student registration — existing behavior; unchanged).
- **MAS**: Starter · MAS Level 1–12 · program-specific mappings.

**No** automatic `Government Year = MAS Level` or `Government Grade = MAS Level` mapping.

## 23. Book / Unit data acquisition (PROPOSED future process)

Per Book: (1) identify official book · (2) verify edition · (3) collect unit list · (4) collect lesson structure · (5) collect objectives · (6) collect skills · (7) collect assessment structure · (8) collect assessment resources · (9) record provenance · (10) mark unknowns. Store **structured metadata and references only** — never scrape unauthorized full copyrighted textbook content.

## 24. Database design (PROPOSED ERD, after comparing with existing tables)

**Reuse (do not duplicate):** `programs`, `curricula`, `levels`, `subjects`, `students`, `enrollments`, `groups`, `assessments`, `assessment_results`, `assessment_notes`, `book_source_books`, `book_products`, `book_packages`(+items).

**NEW tables (PROPOSED):**

```
academic_book_level      book_source_id, mas_level_id, sequence, unit_start, unit_end, half, notes
academic_unit            book_source_id, unit_number, title, sequence, scope
academic_lesson          unit_id, lesson_number, title, type, sequence
academic_skill           code, label, family, is_active
academic_learning_objective  book_source_id, unit_id?, lesson_id?, objective, skill_id
academic_assessment_section  assessment_id, section_type, skill_id?, max_score, label
academic_assessment_mapping  assessment_id, scope_type (unit|units|level|skill), unit_id?, level_id?, skill_id?
academic_assessment_plan     program_id, level_parity, assessment_type, count
academic_age_group       context (program/book/level), min_age, max_age, label
academic_source_provenance  entity_ref, source_type, source_reference, source_date, verification_status
```

Relationships: `academic_unit.book_source_id → book_source_books.id` · `academic_book_level.book_source_id → book_source_books.id` and `mas_level_id → levels.id (MAS-level rows)` · `academic_lesson.unit_id → academic_unit.id` · `academic_learning_objective.skill_id → academic_skill.id` · `academic_assessment_section.assessment_id → assessments.id` · provenance is shared/reference rows keyed to content entities.

**Key open design point (§5/§17):** MAS Level 1–12 is a **MAS-specific progression**. PROPOSED: represent MAS Levels as rows in the existing **`levels`** table (curriculum-scoped, MAS codes/names) and reuse **`book_products.level_id`** + new `academic_book_level`; an alternative is a dedicated `academic_mas_level` table. Reconciling the full 12-level blueprint with the current reference-data Level records (e.g. Beehive `L2–L4`, Edito `A1–B2`) is **OPEN** — existing reference data must not be silently rewritten.

## 25. Governance matrix

| Decision | Status |
|---|---|
| MAS structure school-specific; MAS Level ≠ Government Year; Government year separate on Student | RATIFIED (preserved) |
| MATRIX: MAS structure is MAS-specific | RATIFIED |
| MAS Level 1–12 progression; Starter separate | RATIFIED (concept) / representation OPEN |
| Subject tokens EN/FR/AR; subject.code ≠ token | RATIFIED |
| No Segment inference; no CEFR equivalence | RATIFIED |
| Historical Group codes unchanged; academic reference data not rewritten | RATIFIED |
| FNF re-parenting | SEPARATE / OPEN (currently BLOCKED) |
| Book→MAS Level via `academic_book_level` (no physical-book duplication) | PROPOSED |
| MAS Levels as rows in existing `levels` vs new `academic_mas_level` | OPEN / PROPOSED |
| Unit / Lesson / Skill / LearningObjective tables | PROPOSED |
| Assessment section/mapping/plan tables; scoring flexibility | PROPOSED |
| Age-group metadata (recommended ≠ actual; never inferred) | PROPOSED |
| Source provenance | PROPOSED |
| Exact unit/lesson/objective content | OPEN (SOURCE-DERIVED, not publisher-verified) |
| Official assessment data / scoring rules / editions | SOURCE-DERIVED / OPEN |
| Édito CEFR representation (A1–C1 → MAS L1–9/10; L11–12 reserved) | PROPOSED (not generic equivalence) / L11–12 OPEN |
| Government Year relationship | RATIFIED (separate; no automatic mapping) |
| Importer / API / schema / UI / implementation | OUT OF SCOPE (not authorized) |

---

*End of MAS Academic Content Knowledge Base Design Proposal. Design only — nothing was implemented, created, migrated, or written to the database.*
