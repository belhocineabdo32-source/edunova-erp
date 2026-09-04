# EDUNOVA — MAS → EDUNOVA REGISTRATION IMPORT MAPPING — GOVERNANCE PROPOSAL

**Status: PROPOSAL ONLY — design/governance; implementation NOT authorized**
**Date:** 2026-08-19
**Mode:** Governance/design only. **No importer, no migration, no API, no schema, no frontend, no tests, no permissions/roles, no commit.**
**Basis:** `verification/EDUNOVA_MAS_REGISTRATION_UX_01_E2E_VERIFICATION_REPORT.md` (verified MAS workbook: 20 real students, `👨 Students` sheet of `MAS_Academie_Pro_v3_4.xlsx`, read-only).
**Status vocabulary:** RATIFIED (binding, preserved) · PROPOSED (this document suggests; requires explicit ratification) · OPEN (deliberately undecided) · OUT OF SCOPE.

Nothing in this document is ratified by writing it. Every PROPOSED/OPEN item stays exactly that until the project owner approves it.

---

## 1. Program mapping

MAS source programs (verified counts): Family and Friends (7) · Beehive (5) · Les Loustics (3) · Edito (4) · Imagine (1). These are publisher-textbook programs; the ratified rule that **Publisher audience is a recommendation, not a placement restriction** (ADR-044) is preserved — program choice never determines the Educational Segment.

PROPOSED (no ratification implied):

| MAS Program | EduNova Program (proposed) | Notes |
|---|---|---|
| Family and Friends | `Family and Friends` (English textbook) | English-language flagship |
| Beehive | `Beehive` (English textbook) | English-language |
| Les Loustics | `Les Loustics` (French textbook) | French-language |
| Edito | `Edito` (French textbook) | French-language |
| Imagine | `Imagine` (French textbook) | French-language |

- Each maps to one EduNova **Program** record (proposed codes/names subject to approval).
- **Language signal** for Subject resolution (`En-*` → English, `Fr-*` → French in the source Group codes) is source metadata that **supports but does not substitute** a ratified Subject mapping (see §12; Subject tokens remain exactly `EN`/`FR`/`AR`).
- The decision to create those five Program records (code, name, display_order) is **OPEN / REQUIRES MAPPING** until ratified.

## 2. Curriculum mapping

PROPOSED: one **Curriculum per Program** (a `Default` curriculum, following the existing per-program default convention used in the repository), so every MAS program has at least one valid Curriculum→Level path. No invented hierarchy; curricula are program-owned (existing `curricula.program_id`).

- Which Curricula to seed (code/name per Program) is **OPEN / REQUIRES MAPPING**.

## 3. Level mapping

MAS levels are a **mixed taxonomy** (verified): `Level 1`,`Level 2`,`Level 3`,`Level 4`,`Level 5` (used by Family and Friends, Beehive, Les Loustics, Imagine) **and** CEFR `A1`,`A2`,`B1`,`B2` (used by Edito) **in the same sheet**.

- **Do NOT invent CEFR ↔ Level equivalence.** There is no ratified cross-program normalization, and this proposal does not create one.
- PROPOSED handling (**Option A — source-token preservation, recommended**): reseed each program's levels using the **source's own level token** as the EduNova `level_code` (e.g., Edito keeps `A1`/`A2`/`B1`/`B2`; Family and Friends keeps `Level 1`…`Level 5` or normalized to `L1`…`L5` **only if** approved as a pure relabeling, never as an equivalence). The group-code contract permits any level token (`EN-K-L2-G01`, `EN-K-A1-G01`).
- PROPOSED alternative (**Option B — uniform numeric ladder**): would assign `Level 1..N` per program with a per-program offset; this **is inventing an equivalence** and is therefore **NOT recommended** without explicit, separately-ratified semantics.
- Every row's Level mapping is **REQUIRES MAPPING / UNRESOLVED** today; nothing is guessed from age or government grade.

## 4. Gender transformation

MAS `M/F` → EduNova `Student.gender` (`MALE`/`FEMALE`) is a **TRANSFORM** — this is **supported by the current contract** (verified in the E2E run against the live API/enum). No schema change. Proposed importer responsibility: `M→MALE`, `F→FEMALE`; any other source value → `MANUAL_REVIEW`.

## 5. Historical Group

Source codes (`En-FF-A`, `En-BH-B`, `En-FF-B`, `En-BH-A`, `Fr-ED-C`, `Fr-LS-A`, `Fr-ED-A`, `Fr-IM-A`) are **historical/source identifiers** and are **never rewritten** into the operational `SUBJECT-SEGMENT-LEVEL-SEQUENCE` form.

- PROPOSED storage: when an **operational Group is created for a cluster**, preserve the source code in the existing **`legacy_source_code`** field (the ratified identifier-system preservation mechanism). When **no operational Group is created**, the source code stays **source-only import metadata** (a report/annotation), not a stored Group code.
- The **exact storage policy is NOT already ratified** → **OPEN**. This proposal recommends `legacy_source_code` but does not ratify it.
- Any new operational Group code is generated only when Subject token + Segment + Level exist (see §13).

## 6. Educational Segment

Canonical `K / T / S / GA`, **authoritative on the Group**, never derived from age, government grade, textbook, publisher, or Program (RATIFIED principle, preserved).

- **Authoritative Segment is UNRESOLVED per cluster.** The only accepted ways to establish it today:
  1. an **explicit school/operator decision** at group creation (the Registration UX-01 Group step), or
  2. a **future, separately-ratified rule** that maps an authoritative source attribute to a segment.
- This proposal may label an analysis value **SUGGESTED ONLY** (e.g., a DOB-band suggestion for the pilot: 2010–2016 ≈ 16–10 yrs at 2026-08-19 → K/T) — clearly non-authoritative, never written to the database.
- **Required information to establish the authoritative segment:** an operator decision (recommended for import) and/or a ratified grade→segment rule **if** Government-Grade governance later provides one. Until then: `UNRESOLVED` → row goes to `MANUAL_REVIEW`.

## 7. Arabic / English names

The verified MAS workbook provides **no Arabic-name or English-name columns** (NOT REPRESENTED). This proposal does not invent them.

- Current EduNova `Student` registration uses `first_name` / `last_name` (+ gender, birth_date, phones, guardian) — **sufficient for the current registration contract** (verified E2E). The source's `First Name`/`Last Name` map DIRECT.
- If separate Arabic/English display names become a product requirement, that is a **separate schema decision** → **marked OPEN** (not required by this mapping).

## 8. Government Grade

MAS source contains government-school academic context (year/grade), verified **not present as a column** in this export's Students sheet (treated as `NOT REPRESENTED` here; where future exports include it, it is **SOURCE DATA / FUTURE MAPPING**).

- It is **kept separate**; **no Government Grade schema is created**; Government Grade governance remains **OPEN**.
- PROPOSED: government-grade values may remain **import/source metadata** (annotations in the import report) until Government-Grade governance is ratified.

## 9. Student identity

An importer must identify an existing Student **deterministically within the tenant** — it must never fabricate or auto-merge identity.

- PROPOSED identity key (in priority order, all within the tenant): `(last_name, first_name, birth_date)` + any of `phone`/`guardian_phone` when present. **Note:** EduNova has **no national-identity field**; identity is name+DOB+phone based — a **proposed matching rule requiring ratification** (not a property of the system today).
- If a confident existing match exists → reuse that `student_id` (Scenario B behavior verified: re-registration creates no duplicate Student). If confidence is insufficient or ambiguous → **`MANUAL_REVIEW`**; never auto-merge, never overwrite.

## 10. Duplicate handling

- **Deterministic matching fields (PROPOSED):** `first_name`, `last_name`, `birth_date`, `phone`, `guardian_phone` (within tenant) — the same fields used by the Registration UX-01 duplicate-review gate.
- **Rules (PROPOSED):** exact full match → reuse existing Student (no new student); partial/ambiguous → `MANUAL_REVIEW`; never create a second Student automatically when a confident match exists; **never merge records automatically**. (Verified: the Registration UX-01 UI review gate + Scenario G show create-distinct-after-review, never overwrite.)
- Adoption of this specific matching rule is **OPEN / REQUIRES MAPPING** (import mechanics are not yet ratified).

## 11. Import status model

PROPOSED per-row statuses (implementation only; nothing built):

| Status | Meaning |
|---|---|
| `READY` | all required authoritative fields map; can be imported without invention |
| `MANUAL_REVIEW` | identity confidence insufficient, or Segment/mapping requires a human decision |
| `UNRESOLVED` | a required mapping (Level/Program/Segment identity) has no ratified resolution |
| `REJECTED` | source value is unusable/conflicts with a ratified rule (e.g., a Subject outside `EN/FR/AR`) |

This status model is **PROPOSED ONLY** — it requires ratification before an importer uses it.

## 12. Mapping matrix

| MAS Field | EduNova Field | Classification |
|---|---|---|
| Student ID (`MAS-001`) | `Student.legacy_source_code` / import reference | TRANSFORM |
| First Name | `Student.first_name` | DIRECT |
| Last Name | `Student.last_name` | DIRECT |
| Gender (`M`/`F`) | `Student.gender` (`MALE`/`FEMALE`) | TRANSFORM |
| Date of Birth | `Student.birth_date` | DIRECT |
| Age | — | IGNORE (mixed units; derived) |
| Program | `Program` (via Program→Curriculum→Level) | REQUIRES MAPPING |
| Level (`Level N` / `A1`–`B2`) | `Level.level_code/level_name` | REQUIRES MAPPING |
| Group (`En-FF-A`) | `Group.legacy_source_code` / source metadata | TRANSFORM / OPEN storage policy |
| Teacher (`Ms. Amira`) | `Teacher` reference (assignment OOS) | REQUIRES MAPPING |
| Parent Name | `Student.guardian_name` | DIRECT |
| Parent Phone | `Student.guardian_phone` | DIRECT |
| Reg. Date | `Student.enrollment_date` | TRANSFORM |
| Payment / Notes | — | IGNORE (Finance OOS / not represented) |
| Arabic name | — | NOT REPRESENTED / UNRESOLVED |
| English name | — | NOT REPRESENTED / UNRESOLVED |
| Government year/grade | Government Grade (source metadata) | NOT REPRESENTED / FUTURE MAPPING |

## 13. Import safety

PROPOSED hard rules an importer must obey (none implemented):

1. **Historical preservation** — never rewrite an existing Student/Enrollment/Group/Subject identifier or code.
2. **Tenant isolation** — every target row is created within a single, known tenant; never cross-tenant writes or collisions (identifier sequences are already tenant-scoped and atomic).
3. **Duplicate protection** — reuse a confident existing Student; no auto-create on a confident match; no auto-merge.
4. **Canonical identifier generation** — `STU-…`/`ENR-…` are always server-generated; the importer must not assign or override them.
5. **Subject token preservation** — exactly `EN`/`FR`/`AR`; a Subject outside these is `REJECTED`/`UNRESOLVED`, never guessed, and `subject.code` is never a token source.
6. **Group-code generation** — an operational `SUBJECT-SEGMENT-LEVEL-SEQUENCE` code is generated **only when** Subject token + Segment + Level exist; otherwise the cluster stays manual/`legacy_source_code`.
7. **Legacy code preservation** — source Group codes preserved verbatim (storage policy OPEN, see §5).
8. **No fabricated values** — a missing/ambiguous field yields `UNRESOLVED`/`REJECTED`, never a guess (no age→segment, no textbook→level, no invented names).

## 14. Pilot — proposed classification of the 20 MAS rows

For planning only (before any future import implementation), the verified rows would be classified as follows (no data written):

- **English, directly importable once mapping is ratified:** `En-FF-A`×4, `En-FF-B`×3, `En-BH-A`×1, `En-BH-B`×4 (English Family-and-Friends/Beehive clusters; Level 1–5 tokens) → `READY` **after** Program/Curriculum/Level ratification + Segment decision.
- **French clusters:** `Fr-ED-C`×3, `Fr-LS-A`×3, `Fr-ED-A`×1, `Fr-IM-A`×1 → `READY` for a French registration path after ratification.
- **CEFR-level rows (manual review):** Edito `A1/A2/B1/B2` rows (MAS-005, MAS-013, MAS-015, MAS-019) → `MANUAL_REVIEW` / `REQUIRES MAPPING` (no CEFR equivalence invented).
- **Age-missing row:** MAS-003 → `READY` otherwise (Age is IGNORED; not a required field).
- **Duplicate checks:** no exact duplicates in source → no auto-reuse triggered; synthetic duplicates exercised only in tests (Scenario G).
- **Segment:** every cluster → `MANUAL_REVIEW` for the authoritative Segment decision (suggested-only analysis provided, never written).

## 15. Governance blockers — every decision requiring explicit ratification

1. Create the five **Program** records (codes/names).
2. Create per-program **Curriculum** (Code) records.
3. **Level** seeding policy — including the CEFR (`A1/B2`) vs `Level N` handling (Option A recommended; Option B requires separate semantics).
4. **Historical-Group storage policy** — `legacy_source_code` vs source-only metadata (§5; currently OPEN).
5. **Authoritative Segment** acquisition rule (operator decision now, or a ratified grade→segment rule later).
6. **Arabic/English-name** schema requirement (currently NOT REPRESENTED; Student first/last sufficient today).
7. **Student-identity matching rule** (name+DOB+phone, tenant-scoped) and duplicate-handling semantics.
8. **Import status model** adoption (`READY`/`MANUAL_REVIEW`/`UNRESOLVED`/`REJECTED`).
9. The **import mechanics itself** (a separate GO — EXECUTE once the mapping is ratified).

All of the above are recorded here as PROPOSED/OPEN. **Nothing is ratified by this document.**

---

*End of MAS → EduNova Registration Import Mapping Proposal. Governance/design only — no importer, no migration, no schema, no API, no frontend, no tests, no permissions or roles were created or modified.*
