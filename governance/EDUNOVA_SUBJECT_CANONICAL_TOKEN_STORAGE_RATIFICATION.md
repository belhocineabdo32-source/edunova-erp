# EDUNOVA — SUBJECT CANONICAL TOKEN STORAGE RATIFICATION

**Status: RATIFIED — governance only; implementation NOT authorized**
**Date:** 2026-08-19
**Mode:** Ratification act. **NO implementation, NO staging, NO commit.**

**Owner:** Project owner — this ratification is based on the owner's approval of the Subject Token storage decision.

**Basis / pre-existing findings**
The previous Subject Token Correction was correctly **BLOCKED**. The project ratified:

```
English → EN
French  → FR
Arabic  → AR
```

but the storage/resolution mechanism for the canonical Subject Token was deliberately left OPEN. That blocker is now explicitly resolved by this act.

---

## 1. Canonical Subject Token storage

RATIFIED:

Add a dedicated canonical Subject Token attribute to Subject.

Conceptually:

```
Subject
    id
    code
    name
    token
```

Where:

| Field | Meaning |
|---|---|
| `code` | existing operational Subject code |
| `name` | Subject display name |
| `token` | canonical Group-code Subject Token |

**IMPORTANT:**

```
Subject.code ≠ Subject.token
Subject.name ≠ Subject.token
```

The Group-code generator **MUST** use `Subject.token` and **MUST NOT** use `Subject.code` or `Subject.name` as a fallback.

## 2. Canonical mappings

The currently ratified mappings remain exactly:

| Subject | Canonical token |
|---|---|
| English | `EN` |
| French | `FR` |
| Arabic | `AR` |

Do **NOT** add any mapping for Mathematics, Physics, German, etc., unless separately ratified.

For Subjects without a ratified token:

```
token = unresolved / absent
```

and operational Group-code generation **MUST be rejected**.

## 3. Non-tenant-configurable

The canonical token is system-level. A tenant/school **MUST NOT** be allowed to arbitrarily change:

```
English → EN
```

into:

```
English → ENG
```

The canonical token is **not** an ordinary editable Subject setting.

## 4. Immutability / history

The canonical token is an identity component for operational Group codes.

- Changing `Subject.name` **must NOT** modify existing Group codes.
- Changing `Subject.code` **must NOT** modify existing Group codes.
- Existing historical Group codes **MUST** remain unchanged.

A future change to a canonical Subject token requires a separate governance decision and **MUST NOT** silently rewrite historical Groups.

## 5. Existing data

The prior verification established:

```
English:
    code = Eng
    name = ENGLISH
```

Existing Groups are historical/manual. There are currently:

```
0 generated ENG-* operational Groups
0 generated EN-* operational Groups
```

Therefore **NO historical Group-code migration is authorized or required**. The implementation must preserve all existing manual codes exactly.

## 6. Database implementation boundary

This act **RATIFIES the conceptual storage mechanism** `Subject.token`. It does **NOT** authorize implementation.

The implementation agent may determine the exact database details required to represent this ratified field, including:

- column type
- nullability
- index/constraint
- migration mechanics
- seed/update mechanics

provided that the implementation does **NOT** change the semantics ratified here.

If implementation discovers that an additional governance decision is required, it **MUST STOP** rather than invent it.

## 7. Resolution rule

Operational Group-code generation:

```
Subject
  ↓
Subject.token
  ↓
Group code
```

Example:

```
Subject:
    name  = English
    code  = Eng
    token = EN

Segment = K
Level   = L2
Sequence = 01

Result:
    EN-K-L2-G01
```

For:

```
Subject:
    name  = Mathematics
    code  = MATH
    token = unresolved
```

Group-code generation:

```
REJECT
```

Do **NOT** generate:

```
MATH-K-L2-G01
MA-K-L2-G01
MAT-K-L2-G01
```

## 8. Preserve all prior ratifications

Do not change:

- `STU-YYYY-NNNNNN`
- `ENR-YYYY-NNNNNN`
- `EN-K-L2-G02` contract
- Educational Segment `K/T/S/GA`
- Group sequence scope
- Group-code immutability
- atomic identifier sequence
- calendar-year policy
- `legacy_source_code`
- historical preservation
- tenant isolation

## 9. Implementation authorization

This is **RATIFICATION ONLY**.

```
Implementation Authorized:
    NO
```

Do **NOT** modify: backend, frontend, database, migrations, APIs, tests, permissions, roles, Books, Finance, Attendance, Teacher Assignment, UX-05.

## 10. Documents

This governance document records:

```
Subject.token = canonical Group-code Subject Token
Subject.code ≠ Subject.token
```

Accompanied by the verification report at `verification/EDUNOVA_SUBJECT_CANONICAL_TOKEN_STORAGE_RATIFICATION_REPORT.md`.

## 11. Verification scope

The verification report confirms: owner approval is the basis; the `Subject.token` storage mechanism is the only newly ratified decision; English→EN / French→FR / Arabic→AR remain ratified; no other Subject mapping is invented; `Subject.code` is not promoted to canonical token; the token is not tenant-configurable; historical Groups remain untouched; implementation remains unauthorized; and no code / schema / migration / database / Books / Finance / Attendance / UX changed.

## 12. Git safety

Recorded in the verification report:

- branch, HEAD, git status, staged files

Do **NOT** run `git add`, `git commit`, `git reset`, `git rebase`, `git merge`, `git cherry-pick`.

Only the two new governance/verification documents may be created.

## 13. Final status

```
SUBJECT CANONICAL TOKEN STORAGE:
    RATIFIED
```

## 14. Absolute stop

After creating and verifying the two documents:

```
STOP.
```

Do **NOT** implement `Subject.token` yet. Wait for a separate **GO — EXECUTE — SUBJECT TOKEN STORAGE + CORRECTION**.

END.
