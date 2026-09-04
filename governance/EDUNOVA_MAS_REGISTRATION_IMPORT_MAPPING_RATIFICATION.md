# EDUNOVA — MAS REGISTRATION IMPORT MAPPING — RATIFICATION

**Status: RATIFIED (eight decisions) — governance only; implementation NOT authorized**
**Date:** 2026-08-19
**Mode:** Ratification act. **NO implementation, NO staging, NO commit.**

## Act identity

- **Act:** EDUNOVA — MAS Registration Import Mapping — Ratification
- **Owner approval:** written instruction ratifying exactly the eight decisions below.
- **Promotion rule:** promote **exactly** the eight decisions to RATIFIED; nothing else is promoted (no PROPOSED / OPEN / UNRESOLVED / RECOMMENDED item is elevated).

## Source documents

- `governance/EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_PROPOSAL.md` (primary basis)
- `verification/EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_PROPOSAL_REPORT.md`
- `verification/EDUNOVA_MAS_REGISTRATION_UX_01_E2E_VERIFICATION_REPORT.md` (verified 20-row MAS dataset)

All previously RATIFIED EduNova governance is respected and unchanged: Identifier System ratifications, Subject Token (English→EN, French→FR, Arabic→AR; `subject.code ≠ token`), Registration UX-01 design, D1 admission-subject ratification, Educational Segment (`K/T/S/GA`), and the Student/Enrollment/Group identifier contracts (`STU-…`, `ENR-…`, `SUBJECT-SEGMENT-LEVEL-SEQUENCE`, immutability, atomic tenant-isolated sequences, historical preservation).

## Scope

Ratification of **mapping principles only**. For every ratified decision:

```
Implementation Authorized = NO
```

No importer, migration, API, schema, frontend, test, permission, role, seed, database, Excel, Books, Finance, Attendance, Teacher-Assignment, or UX change.

---

## The eight RATIFIED decisions

### 1. Program mapping — RATIFIED

The five MAS programs are represented as **distinct EduNova Program records**:

- Beehive
- Family and Friends
- Les Loustics
- Edito
- Imagine

- Do **NOT** invent final database IDs.
- Do **NOT** invent Program codes unless already ratified elsewhere.
- Publisher audience remains **metadata/recommendation** and is **NOT a placement authority**.

### 2. Curriculum mapping — RATIFIED

Each MAS Program is associated with its **own appropriate EduNova Curriculum** representation, using the existing hierarchy:

```
Program → Curriculum → Level
```

- Do **NOT** create additional hierarchy concepts.
- Do **NOT** invent Curriculum IDs or implementation details.

### 3. Level / source-token policy — RATIFIED

**Source level tokens must be preserved.**

| Source tokens |
|---|
| `A1` `A2` `B1` `B2` |
| `Level 1` `Level 2` `Level 3` … |

- **Do NOT infer equivalence** between `A1 ↔ Level 1`, `A2 ↔ Level 2`, `B1 ↔ Level 3`, etc. Different publishers/programs may use different level systems.
- **CEFR token ≠ EduNova numeric Level** unless an explicit future mapping decision exists (CEFR equivalence is NOT ratified).
- Unresolved equivalence must result in **`MANUAL_REVIEW` / `UNRESOLVED`**.
- Do **NOT** invent normalization.

### 4. Gender transformation — RATIFIED

| Source | Target |
|---|---|
| `M` | `MALE` |
| `F` | `FEMALE` |

- Any unsupported/unknown source value → **`MANUAL_REVIEW`**.
- Do **NOT** silently fabricate a gender value.

### 5. Historical group preservation — RATIFIED

Historical MAS group identifiers are preserved exactly.

| Examples |
|---|
| `En-FF-A` |
| `En-BH-B` |
| `Fr-ED-C` |

- They must **NOT** be rewritten into the operational format (`EN-K-L2-G01`).
- Historical source identifiers remain historical.
- Do **NOT** rename existing historical Groups.
- Do **NOT** generate replacement codes for historical records.
- If exact storage mechanics require additional implementation design, that implementation remains **UNAUTHORIZED**.

### 6. Educational Segment — RATIFIED

The canonical Segment vocabulary is ratified:

| Code | Segment |
|---|---|
| `K` | Kids |
| `T` | Teen |
| `S` | Senior |
| `GA` | Grand Adolescent |

- Segment is **authoritative on the Group**.
- Do **NOT** derive the authoritative Segment automatically from age, Government Grade, Program, Curriculum, Level, Publisher, or textbook.
- If Segment cannot be established reliably → **`MANUAL_REVIEW` / `UNRESOLVED`**.
- A suggested Segment may be displayed as a **suggestion only**; it must **never silently become authoritative**.

### 7. Student identity / duplicate policy — RATIFIED

Student matching is **tenant-scoped**, using the existing verified identity information:

- First name
- Last name
- Date of birth
- Phone
- Guardian phone

- A sufficiently confident deterministic match **may reuse** the existing Student.
- Ambiguous or insufficient evidence → **`MANUAL_REVIEW`**.
- **NEVER** automatically merge two Student records.
- **NEVER** silently overwrite an existing Student.
- **NEVER** create a duplicate Student when a confident existing match already exists.

### 8. Import status model — RATIFIED

Exactly these import classification statuses are ratified:

```
READY
MANUAL_REVIEW
UNRESOLVED
REJECTED
```

- Do **NOT** introduce additional statuses.
- Definitions remain consistent with the Proposal.

---

## Explicitly NOT ratified — remains OPEN / NOT AUTHORIZED

The following remain **OPEN / NOT AUTHORIZED**:

- Arabic/English separate-name schema
- Government Grade schema
- Teacher mapping
- Teacher Assignment
- Substitute Teacher mechanism
- CEFR → numeric Level equivalence
- Automatic Segment inference
- Final historical-code storage mechanics if not already ratified
- Import API design
- Importer architecture
- Import transaction mechanics
- Import batch mechanics
- Import rollback mechanics
- Import dry-run implementation
- Import database migration
- Import frontend
- New permissions
- New roles
- New endpoints
- New schema fields
- Any additional Program codes
- Any additional Subject mappings
- Any Mathematics token
- Any new canonical mapping not explicitly listed above

None of the above is silently promoted.

## Implementation authorization

```
Implementation Authorized:
    NO
```

For **every** ratified decision. Therefore no backend, frontend, database, migration, API, test, importer, Excel, seed, permission, role, Books, Finance, Attendance, Teacher-Assignment, or UX change.

## Historical preservation rules

- Historical source identifiers (`En-FF-A`, `En-BH-B`, `Fr-ED-C`, MAS `MAS-###` and the source Group codes) are preserved exactly.
- No existing historical Student, Enrollment, Group, or Subject record is renamed, rewritten, or re-coded.
- Operational codes (`STU-…`, `ENR-…`, `SUBJECT-SEGMENT-LEVEL-SEQUENCE`) are generated only by the ratified identifier system, never fabricated or overridden.

## Import safety principles (ratification-level)

1. Historical preservation — never rewrite an existing identifier or code.
2. Tenant isolation — every target row belongs to one known tenant; identifier sequences are tenant-scoped and atomic.
3. Duplicate protection — reuse a confident existing Student; never auto-create on a confident match; never auto-merge.
4. Canonical identifier generation — `STU-…` / `ENR-…` are always server-generated.
5. Subject token preservation — exactly `EN` / `FR` / `AR`; no other token, no fallback to `subject.code`.
6. Group-code generation — an operational code is generated only when Subject token + Segment + Level exist.
7. Legacy code preservation — source Group codes preserved verbatim.
8. No fabricated values — a missing/ambiguous field yields `MANUAL_REVIEW` / `UNRESOLVED` / `REJECTED`, never a guess.

## Final status

```
MAS IMPORT MAPPING:      RATIFIED (eight decisions)
IMPORTER:                NOT IMPLEMENTED
IMPLEMENTATION:          NOT AUTHORIZED
```

---

*End of MAS Registration Import Mapping Ratification. Governance only — the next authorized step is a separate **GO — EXECUTE — MAS IMPORT** act.*
