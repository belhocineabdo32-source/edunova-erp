# VERIFICATION REPORT — MAS ACADEMIC REFERENCE DATA DESIGN PROPOSAL

**Date:** 2026-08-19
**Mode:** Governance verification only. **No implementation; independent read-only DB evidence.**
**Git baseline:** branch `feat/frontend-ux-01`, HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`

This report independently verifies the repository/academic-record facts used by `governance/EDUNOVA_MAS_ACADEMIC_REFERENCE_DATA_DESIGN_PROPOSAL.md` (direct DB queries, not the proposal text) and confirms the safety post-state.

## 1. Independent record verification (read-only queries)

**Programs (4), all tenant-owned (`a3ac8595-…`):**
`Beehive (code 'Beehive', id 87318b2e)` · `PRG-B1 'Beginner Track'` · `eng 'ENGLISH'` · `01 'family and friend'`.
→ Confirms **Beehive exists**; **Family-and-Friends / Edito / Imagine / Les Loustics Program records are MISSING**; `eng` and `01` exist as pilot records.

**Curricula (5):** `BH ('Beehive English') → Beehive` · `CUR-B1`, `DEFAULT → PRG-B1` · `DEFAULT`, `FNF ('Family and Friends') → eng`.
→ Confirms **`BH` re-usable under Beehive**; **`FNF` is parented to `eng`, not to a F&F Program** (re-parent = MIGRATION DEPENDENCY).

**Levels (3):** `L1 → DEFAULT(PRG-B1)` · `L1 → FNF(eng)` · `L2 → BH(Beehive)`.
→ Confirms **Beehive has exactly one level (`L2`)**; `Level 3/4` missing; existing `L1`s are under the wrong parents for MAS.

**Subjects (3):** `Eng 'ENGLISH' token=EN` · `01 'francais' token=NULL` · `MATH 'Mathematics' token=NULL`.
→ Confirms **no French Subject with token `FR`**; the French-representing row has token NULL; English has `EN`.

**Groups (7):** `En-en2/2, G-A1, G-A2, G-A4, G-ENG1, G-LC-0817, G-LC-8239` — all `segment=NULL`, `legacy_source_code=NULL`.
→ Confirms historical/manual group codes are stored as `group.code`; no operational segment groups; preservation rule applies.

**CEFR representation capability:** `levels` are string-code rows (code/name VARCHAR in the repository schema); the group-code contract uses the level token verbatim → the model **can** hold `level_code = A1/A2/B1/B2` (proposal's Option A is technically feasible — still requires ratification).

**Tenant model:** `programs`, `curricula`, `levels` each expose both `school_id` and `tenant_id` (read-only columns check) → tenant-owned (evidence-based §17).

**Segment model:** canonical `K/T/S/GA` is a domain constant (`app.application.group.handlers._CANONICAL_SEGMENTS`) + `groups.segment` column (verified earlier) → Segment is authoritative on Group; proposal preserves this.

## 2. Current MAS import blockers (verified)

- Program/Curriculum/Level records missing for F&F/Edito/Imagine/Les Loustics; Beehive levels incomplete → aligns with the proposal's IMPLEMENTATION DEPENDENCY calls.
- No French Subject with token `FR` (depends on §12 design — governed update, not authorized here).
- Authoritative Segment unresolved for all 20 rows (acquisition design PROPOSED, not selected).
- 20 rows remain new-student candidates (identity re-run: CONFIDENT 0 · AMBIGUOUS 0 · NEW 20 — from the readiness analysis).
- Historical group codes unchanged; CEFR teaching rows (4 Edito) UNRESOLVED pending seeding ratification.

The proposal accurately reflects all of the above (no contradiction with the readiness/dry-run reports).

## 3. No silent ratification / no forbidden item (verified)

- Every decision in the proposal is labeled RATIFIED / PROPOSED / OPEN / IMPLEMENTATION DEPENDENCY / OUT OF SCOPE; §21/22 keep the acquisition mechanism, CEFR seeding, program-codes, French-token update, and migration strategy unratified.
- No Program/Curriculum/Level/Subject/Group/Student/Enrollment was created or modified; no CEFR equivalence, no `FRANCAIS` token, no second French Subject, no `subject.code` change, no schema/migration/API/frontend/permission/role, no importer.

## 4. Safety before/after

**Before:** alembic `o7a5f3d1c9e2`; students 20 · groups 7 · enrollments 22 · admission_requests 1 · identifier_sequences 0; git branch `feat/frontend-ux-01` · HEAD `b506d9d0…` · staged 0 · dirty 148.
**After:** (verified post-write) alembic `o7a5f3d1c9e2`; students 20 · groups 7 · enrollments 22 · admission_requests 1 · identifier_sequences 0 → **database writes 0**; git dirty 148 → **150** = exactly the **two** new documents below; staged NONE; commit NONE; no source code/migration/seed/Excel change.

New files:
1. `governance/EDUNOVA_MAS_ACADEMIC_REFERENCE_DATA_DESIGN_PROPOSAL.md`
2. `verification/EDUNOVA_MAS_ACADEMIC_REFERENCE_DATA_DESIGN_PROPOSAL_REPORT.md`

## 5. Final verification summary

| | |
|---|---|
| 25 required governance sections | present (1–25) |
| Design questions A–P | covered |
| Independent DB evidence vs proposal | consistent |
| Unknowns marked OPEN | yes (segment acquisition, CEFR seeding, `eng`↔F&F, Beehive token scheme, French attribution, canonical-tenancy, AR/EN names) |
| Implementation authorized | NO |
| Database writes | 0 |
| Excel | UNCHANGED |
| Staged / Commit | NONE / NONE |

**Verification result: PASS** — the proposal is faithful, evidence-backed, preserves every ratified decision, invents no equivalence or ID, and was produced with zero writes/changes beyond the two documents.
