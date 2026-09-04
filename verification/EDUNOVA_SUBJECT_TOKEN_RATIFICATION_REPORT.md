# VERIFICATION REPORT — SUBJECT TOKEN RATIFICATION

**Date:** 2026-08-19
**Mode:** Governance verification only. **No implementation occurred.**
**Git baseline:** branch `feat/frontend-ux-01`, HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`

This report verifies `governance/EDUNOVA_SUBJECT_TOKEN_RATIFICATION.md` and the facts that motivated it, against this repository's current state.

## 1. Why this act exists (verified)

The ratified Group code contract is `EN-K-L2-G02` (`governance/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_RATIFICATION.md`, `EDUNOVA_IDENTIFIER_SYSTEM_IMPLEMENTATION_AUTHORIZATION_ACT.md` §1C). The current implementation derives the subject token mechanically from `subject.code`:

- `backend/app/api/v1/groups.py:282` — passes `subject.code` into the generator.
- `backend/app/application/identifier/sequence_service.py:64` — `subject_token = sanitize_token(subject_code)`; `sanitize_token` (lines 27–34) uppercases and strips non-alphanumerics.
- English Subject is seeded with `code="Eng"` (`backend/scripts/seed_demo_data.py:300`; confirmed in the live database: `subjects(code='Eng', name='ENGLISH')`).

`sanitize_token("Eng")` → `ENG`, so a generated group code today would be `ENG-K-...` (tests assert `ENG-K-L2-G\d{2}` in `backend/tests/api/business/test_identifier_generation.py:263,300`). That contradicts the ratified `EN-K-L2-G02` contract — a **GOVERNANCE AMBIGUITY — BLOCKING**, resolved by the ratified Subject token decision.

## 2. Ratified mappings (verified)

| Subject | Canonical token | Status |
|---|---|---|
| English | `EN` | RATIFIED |
| French | `FR` | RATIFIED |
| Arabic | `AR` | RATIFIED |

- **No other Subject mapping was invented.** The governing document §3 explicitly forbids guessing a token from `subject.code`, `subject.name`, sanitized text, first letters, translated name, or any other heuristic, and mandates `token = UNRESOLVED` (fail group-code generation) for any Subject without a ratified mapping.
- Live database contains Subjects `'Eng'` (English), `'01'` (francais), `'MATH'` (Mathematics). Only English/French/Arabic are covered by the three ratified tokens; **Mathematics has no ratified token** and remains `UNRESOLVED` — no token was invented for it. **No `ENG`/`MATH` fallback** appears in the ratified document.

## 3. Only the Subject Token decision was ratified

The act resolves the single blocked ambiguity (Subject token source). Everything else listed in the act's §10 (Subject-token storage mechanism, import mapping mechanics, Government Grade model, Teacher assignment, Attendance correction, substitute-teacher authorization, UX-05) is explicitly **OPEN** and was **not** promoted to ratified.

## 4. Implementation authorization (verified)

```
Implementation Authorized:
    NO
```

The governance document is documentation-only. An explicit **GO — EXECUTE** act is required before any correction (`ENG → EN`) is implemented.

- **No code changed** by this act — the only files created are the two new governance/verification documents; no existing source file was modified during this act.
- Working-tree modifications listed under §7 below pre-date this act (prior uncommitted identifier-system implementation work); they are unchanged by it.

## 5. Existing data (verified against the live database)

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

- Counts: total groups = 7; groups matching `ENG-%` = **0**; groups matching `EN-%` = **0**.
- **Zero operational Groups were generated with `ENG-K-...`.** All 7 existing groups are historical/manual codes (`segment` is NULL), so **no generated Group requires repair and no data migration or historical Group-code repair is authorized or needed.**

## 6. Preservation & isolation (verified)

| Area | Status |
|---|---|
| Backend | UNCHANGED (by this act) |
| Frontend | UNCHANGED |
| Database | UNCHANGED (read-only queries only) |
| Migrations | NONE |
| APIs | UNCHANGED |
| Schemas | UNCHANGED |
| Tests | UNCHANGED |
| Permissions / Roles | UNCHANGED |
| Books | UNTOUCHED |
| Finance | UNCHANGED |
| Attendance | UNCHANGED |
| Teacher Assignment | UNCHANGED |
| UX (incl. UX-05) | UNCHANGED |
| Implementation | NOT AUTHORIZED |

## 7. Git safety (recorded, no git mutation)

- Branch: `feat/frontend-ux-01`
- HEAD: `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`
- Git status: working tree has **106 pre-existing dirty paths** (uncommitted work from prior sessions, incl. `backend/app/api/v1/groups.py`, `backend/app/application/identifier/*`, `backend/scripts/seed_demo_data.py`, etc.). These pre-date this act and were neither created nor modified by it.
- Staged files: **NONE** (`git diff --cached --name-only` empty).
- Per the act: **no `git add`, `commit`, `reset`, `rebase`, `merge`, or `cherry-pick` was run.**
- Deliverables created by this act (new files only):
  1. `governance/EDUNOVA_SUBJECT_TOKEN_RATIFICATION.md`
  2. `verification/EDUNOVA_SUBJECT_TOKEN_RATIFICATION_REPORT.md` (this file)

## 8. Final safety check

```
Existing files modified:      0 (by this act)
New governance:               governance/EDUNOVA_SUBJECT_TOKEN_RATIFICATION.md
New verification:             verification/EDUNOVA_SUBJECT_TOKEN_RATIFICATION_REPORT.md
Subject.code as Group token:  NOT AUTHORIZED
Fallback heuristic:           NOT AUTHORIZED
Unknown Subject token:        BLOCK GROUP-CODE GENERATION
Backend:                      UNCHANGED
Frontend:                     UNCHANGED
Database:                     UNCHANGED
Migrations:                   NONE
Books:                        UNTOUCHED
Finance:                      UNCHANGED
UX:                           UNCHANGED
Staged:                       NONE
Commit:                       NONE
```

**Verification result: PASS** — owner approval is the basis for the ratification, only the Subject Token decision was ratified (English → `EN`, French → `FR`, Arabic → `AR`), no other Subject mapping was invented, no OPEN decision was promoted, implementation remains unauthorized, no code/database/migration/API was changed, Books/Finance/UX are unchanged, and the only artifacts produced are the two new documents.
