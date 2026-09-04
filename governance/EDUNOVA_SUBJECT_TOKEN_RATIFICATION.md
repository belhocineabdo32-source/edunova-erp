# EDUNOVA — SUBJECT TOKEN RATIFICATION

**Status: RATIFIED — governance only; implementation NOT authorized**
**Date:** 2026-08-19
**Mode:** Ratification act. **NO implementation, NO staging, NO commit.**

**Owner:** Project owner — this ratification is based on the owner's approval of the Subject Token decision.

**Basis / pre-existing findings**
The prior Identifier System verification identified one remaining governance ambiguity:

- Ratified Group-code example: `EN-K-L2-G02`
- Current implementation derives the subject token from `subject.code`
- For the current English Subject that yields `ENG-K-L2-G01` (because `subject.code = "Eng"`)
- The discrepancy was classified as a **GOVERNANCE AMBIGUITY — BLOCKING**

This act resolves that ambiguity. It is a **ratification act only** — it authorizes no implementation.

---

## 1. Canonical Subject token

RATIFIED:

The Subject token used in the operational Group code is **NOT** derived automatically from `subject.code`.

It is a separate canonical Subject abbreviation/token.

Example:

```
English → EN
```

Therefore:

```
English + Kids + L2 + Group 02
```

must produce:

```
EN-K-L2-G02
```

The existing operational `subject.code` remains a separate field and does **not** automatically define the Group-code token.

## 2. Canonical, not tenant-configurable

RATIFIED:

Canonical Subject tokens are system-level canonical identifiers. They are **NOT tenant-configurable**.

A tenant cannot change:

```
English → EN
```

into:

```
English → ENG
```

because doing so would change the operational Group-code identity semantics. Historical Group codes must remain unchanged.

## 3. Initial canonical mappings

RATIFIED initial mappings:

| Subject | Canonical token |
|---|---|
| English | `EN` |
| French | `FR` |
| Arabic | `AR` |

These mappings are canonical.

**IMPORTANT — do NOT invent mappings for other Subjects.**

For every existing Subject not covered by an explicitly ratified mapping:

```
token = UNRESOLVED
```

Group operational-code generation must **NOT** guess a token from:

- `subject.code`
- `subject.name`
- sanitized text
- first letters
- translated name
- any other heuristic

## 4. Unknown Subject token

RATIFIED:

A Group requiring an operational code cannot be generated if its Subject has no canonical approved token. The system must **fail explicitly** with a domain/application validation error.

It must **NOT** generate `ENG`, `MAT`, `MATH`, `FRN`, etc., based on heuristics.

## 5. Subject.code separation

Preserve:

```
Subject.code
    ≠
Canonical Subject Token
```

Example:

```
Subject.name = English
Subject.code = Eng
Subject.token = EN
```

The Group-code generator uses `Subject.token`, **NOT** `Subject.code`.

## 6. Group code contract (unchanged)

The already-ratified Group-code contract remains:

```
SUBJECT-SEGMENT-LEVEL-SEQUENCE
```

Example:

```
EN-K-L2-G02
```

| Segment | Meaning |
|---|---|
| `EN` | Canonical Subject token |
| `K` | Educational Segment |
| `L2` | Language Level |
| `G02` | Scoped Group sequence |

Do **NOT** encode: Program, Curriculum, Government Grade, Publisher, Age, Textbook.

## 7. Token immutability

RATIFIED principle:

Once a canonical Subject token is used by an operational Group code, the historical Group code must never be rewritten because of later configuration or naming changes.

- Subject display-name changes must not rewrite historical Group codes.
- `Subject.code` changes must not rewrite historical Group codes.
- Canonical token governance changes must not rewrite historical Group codes.

Any future change to a canonical token requires a separate governance decision and must preserve historical identifiers.

## 8. Existing data

The prior verification confirmed:

- zero operational Groups were generated with `ENG-K-...`
- existing Groups are historical/manual
- no generated Group requires repair

Therefore **NO data migration or historical Group-code repair is authorized by this act.**

## 9. Implementation authorization

This is a **RATIFICATION ACT only**.

```
Implementation Authorized:
    NO
```

Do **NOT** modify: backend, frontend, database, migrations, APIs, schemas, tests, permissions, roles, Books, Finance, Attendance, Teacher Assignment, UX-05.

A separate **GO — EXECUTE** act will authorize the correction.

## 10. What remains OPEN

Do **NOT** promote any other decision. Remain OPEN:

- canonical mappings for Subjects other than English/French/Arabic
- Subject-token storage mechanism
- whether tokens are represented as a database field, registry, value object, or another implementation mechanism
- import mapping mechanics
- Government Grade model
- Teacher assignment
- Attendance correction
- substitute-teacher authorization
- UX-05

The implementation team must not invent these during this act.

## 11. Documents

This governance document records:

```
English → EN     RATIFIED
French  → FR     RATIFIED
Arabic  → AR     RATIFIED
```

It explicitly states:

```
Subject.code ≠ Canonical Subject Token
```

and:

```
subject.code must not be used as a fallback.
```

Accompanied by the verification report at `verification/EDUNOVA_SUBJECT_TOKEN_RATIFICATION_REPORT.md`.

## 12. Verification scope

The verification report confirms:

- owner approval is the basis for this ratification
- only the Subject Token decision was ratified
- English → EN / French → FR / Arabic → AR, and no other Subject mapping was invented
- no OPEN decision was silently promoted
- implementation remains unauthorized
- no code / database / migration / API changed
- Books and Finance unchanged; UX unchanged

## 13. Git safety

Recorded in the verification report:

- branch, HEAD, git status, staged files

Do **NOT** run `git add`, `git commit` (incl. `--amend`), `git reset`, `git rebase`, `git merge`, `git cherry-pick`.

Only the two new governance/verification documents may be created.

## 14. Final status

```
SUBJECT TOKEN RATIFICATION:    COMPLETE
```

## 15. Absolute stop

After creating and verifying the two documents:

```
STOP.
```

Do **NOT** correct `ENG → EN` yet. Wait for a separate **GO — EXECUTE**.

END.
