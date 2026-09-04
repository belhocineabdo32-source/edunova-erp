# VERIFICATION REPORT — SUBJECT CANONICAL TOKEN STORAGE RATIFICATION

**Date:** 2026-08-19
**Mode:** Governance verification only. **No implementation occurred.**
**Git baseline:** branch `feat/frontend-ux-01`, HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`

This report verifies `governance/EDUNOVA_SUBJECT_CANONICAL_TOKEN_STORAGE_RATIFICATION.md` against the binding ratified decisions and this repository's current state.

## 1. Owner approval is the basis

The ratification records the project owner's approval of the canonical Subject Token **storage** decision. It is a governance act only; the earlier `governance/EDUNOVA_SUBJECT_TOKEN_RATIFICATION.md` (mappings) remains binding, and the previous Subject Token Correction correctly returned BLOCKED pending exactly this storage decision. This act closes that blocker at the governance level.

## 2. Only the storage mechanism was newly ratified

The sole newly ratified decision is **`Subject.token` as the canonical Group-code Subject Token attribute** (with `Subject.code ≠ Subject.token` and `Subject.name ≠ Subject.token`). All prior ratifications are preserved unchanged (see §8 of the act): `STU-YYYY-NNNNNN`, `ENR-YYYY-NNNNNN`, `EN-K-L2-G02`, Educational Segment `K/T/S/GA`, Group sequence scope, immutability, atomic sequence, calendar-year policy, `legacy_source_code`, historical preservation, tenant isolation.

## 3. Ratified mappings remain unchanged (verified)

| Subject | Canonical token | Status |
|---|---|---|
| English | `EN` | RATIFIED (unchanged) |
| French | `FR` | RATIFIED (unchanged) |
| Arabic | `AR` | RATIFIED (unchanged) |

- **No other Subject mapping was invented.** The act (§2) explicitly forbids adding Mathematics / Physics / German and mandates `token = unresolved / absent` with Group-code generation **REJECTED** for such Subjects. Live database contains Subjects `'Eng'` (English), `'01'` (francais), `'MATH'` (Mathematics) — Mathematics has **no ratified token** and must reject group-code generation (no `MATH-K-L2-G01`, no `MA-K-...`, no `MAT-K-...`).

## 4. Subject.code not promoted to canonical token (verified)

- No `token` field or column exists today: `Subject` domain entity (`backend/app/domains/subject/entities/subject.py`), subject table (`app/infrastructure/persistence/subject/subject_tables.py`, `app/models/subject.py`), and the ratified schema migration `m8d3e5f7a9b1` contain only `code`, `name`, `description`, etc.
- The current Group-code generator derives the token from `subject.code` (`backend/app/api/v1/groups.py:282` → `sequence_service.py:64` `sanitize_token`), which is the pre-correction behavior being corrected; the ratification does **not** legitimize or promote that behavior — it declares `Subject.code` and `Subject.token` distinct and forbids `Subject.code`/`Subject.name` as a token fallback.
- The token is **not tenant-configurable**: the act forbids a tenant changing `English → EN` into `English → ENG` and excludes the token from ordinary editable Subject settings.

## 5. Historical Groups remain untouched (verified against the live database)

Query: `SELECT code, name, segment FROM groups ORDER BY code`

| code | name | segment |
|---|---|---|
| `En-en2/2` | `En-en2/2` | NULL |
| `G-A1` | `Group A1` | NULL |
| `G-A2` | `Group A2` | NULL |
| `G-A4` | `Group A4` | NULL |
| `G-ENG1` | `Group English 1` | NULL |
| `G-LC-0817` | `Lifecycle Group` | NULL |
| `G-LC-8239` | `Lifecycle Group` | NULL |

Counts: total groups = 7; `ENG-%` = **0**; `EN-%` = **0**. All 7 existing groups are historical/manual (`segment` IS NULL). Consistent with the act: **0 generated `ENG-*`/`EN-*` operational Groups; no historical Group-code migration authorized or required; all existing manual codes preserved exactly.**

## 6. Implementation authorization (verified)

```
Implementation Authorized:
    NO
```

- The act is documentation-only; the **exact database details** (column type, nullability, index/constraint, migration mechanics, seed/update mechanics) are left to a future implementation agent without changing the ratified semantics, and any need for an additional governance decision mandates STOP.
- **No code / schema / migration / database / API / test / permission / role changed** by this act.

## 7. Preservation & isolation (verified)

| Area | Status |
|---|---|
| Backend | UNCHANGED |
| Frontend | UNCHANGED |
| Database | UNCHANGED (read-only queries only) |
| Schema | UNCHANGED (no `subject.token` column created) |
| Migrations | NONE |
| APIs | UNCHANGED |
| Tests | UNCHANGED |
| Permissions / Roles | UNCHANGED |
| Books | UNTOUCHED |
| Finance | UNCHANGED |
| Attendance | UNCHANGED |
| Teacher Assignment | UNCHANGED |
| UX (incl. UX-05) | UNCHANGED |
| Implementation | NOT AUTHORIZED |

## 8. Git safety (recorded, no git mutation)

- Branch: `feat/frontend-ux-01`
- HEAD: `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`
- Git status: working tree has **110 dirty paths** (106 pre-existing uncommitted paths from prior sessions + `governance/EDUNOVA_SUBJECT_TOKEN_RATIFICATION.md` and `verification/EDUNOVA_SUBJECT_TOKEN_RATIFICATION_REPORT.md` from the previous ratification + the two new documents of this act). None of these were created or modified by this act except the two new documents.
- Staged files: **NONE** (`git diff --cached --name-only` empty).
- Per the act: **no `git add`, `commit`, `reset`, `rebase`, `merge`, or `cherry-pick` was run.**
- Deliverables created by this act (new files only):
  1. `governance/EDUNOVA_SUBJECT_CANONICAL_TOKEN_STORAGE_RATIFICATION.md`
  2. `verification/EDUNOVA_SUBJECT_CANONICAL_TOKEN_STORAGE_RATIFICATION_REPORT.md` (this file)

## 9. Final safety check

```
Existing files modified:      0 (by this act)
New governance:               governance/EDUNOVA_SUBJECT_CANONICAL_TOKEN_STORAGE_RATIFICATION.md
New verification:             verification/EDUNOVA_SUBJECT_CANONICAL_TOKEN_STORAGE_RATIFICATION_REPORT.md
Storage mechanism ratified:   Subject.token
English / French / Arabic:    EN / FR / AR (unchanged, RATIFIED)
Other Subject mapping:        NONE invented (Mathematics = unresolved → reject)
Subject.code as token:        NOT PROMOTED (separate from Subject.token)
Tenant-configurable:          NO
Historical Group codes:       PRESERVED (0 generated ENG-*/EN-* operational groups)
Implementation:               NOT AUTHORIZED
Backend:                      UNCHANGED
Frontend:                     UNCHANGED
Database:                     UNCHANGED
Schema:                       UNCHANGED (no token column created)
Migrations:                   NONE
Books:                        UNTOUCHED
Finance:                      UNCHANGED
Attendance:                   UNCHANGED
UX:                           UNCHANGED
Staged:                       NONE
Commit:                       NONE
```

**Verification result: PASS** — owner approval is the basis; the `Subject.token` storage mechanism is the only newly ratified decision; English→EN / French→FR / Arabic→AR remain ratified; no other Subject mapping was invented; `Subject.code` is not promoted to the canonical token; the token is not tenant-configurable; historical Groups remain untouched; implementation remains unauthorized; and no code / schema / migration / database / Books / Finance / Attendance / UX was changed. The only artifacts produced are the two new documents.
