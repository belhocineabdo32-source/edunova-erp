# EDUNOVA — ROLE / PERMISSION MATRIX V1 (GAP-1 GOVERNANCE DOCUMENT)

**Date:** 2026-08-30
**Mandate:** OWNER DECISIONS D-1 → D-5 FINAL GOVERNANCE RULING → *GAP RESOLUTION RULING*, deliverable **(B) GAP-1**
**Type:** GOVERNANCE DOCUMENTATION ONLY — **no code, no migration, no role change**
**Status:** RECONSTRUCTED FROM EXISTING AUTHORITATIVE SOURCES. D-1 role migration **NOT** implemented.

---

## 0. Binding constraints on this document

The ruling that commissioned this document imposed a hard limit:

> Reconstruct from existing authoritative sources ONLY.
> **DO NOT invent those matrices. Do NOT implement D-1 role migration yet.**
> Mark undefined permissions `NOT_DEFINED`.

Accordingly:

* Every `Required holder` cell is either **traceable to a named authoritative
  source** or marked **`NOT_DEFINED`**. No cell is inferred, extrapolated,
  or filled by analogy.
* `NOT_DEFINED` is the **honest majority answer**. **85 of the 93** canonical
  permission codes have **no** governance source naming a required holder
  under the canonical V1 role set (arithmetic in §4). That is the gap this
  document exists to record — not a defect of the reconstruction.
* Nothing here was implemented. No role was created, renamed, migrated or
  re-scoped. No permission assignment changed as a result of this document.

---

## 1. Authoritative source register

Only these sources were used. Each is cited by path (and line where a
specific claim is anchored).

| ID | Source | Authority for |
|---|---|---|
| **S-SEED** | `backend/scripts/seed_identity_roles.py` | THE canonical matrix of baseline role → permission assignments (declared convergent source of truth, lines 7–18) |
| **S-PC** | `backend/app/domains/identity/value_objects/permission_code.py` | Permission-code grammar; **no whitelist** exists |
| **S-D3B** | GAP RESOLUTION RULING (D-3B), implemented per `verification/EDUNOVA_TEACHER_COMPENSATION_IMPLEMENTATION_REPORT.md` | Required holders of `teachers.compensation.view` |
| **S-ATT** | `verification/ATTENDANCE_ACTOR_GOVERNANCE_DECISION.md` | Attendance recording actor (Reception/Admission vs Teacher) |
| **S-ADM** | `backend/scripts/seed_identity_roles.py` lines 203–239 (OWNER DECISION 2026-08-28) + ADR-033 §19.7 | Required holder of `admission.decide` |
| **S-B8** | ADR-044 Phase 2 Q-B8 (Implementation Authorization Act), recorded at S-SEED lines 105–109 | Required holders of `books.*` |
| **S-PT4** | `verification/EDUNOVA_PRODUCT_TRUTH_V4.md` lines 476–612 | Canonical V1 role names; role conflicts R1/R2 |
| **S-PRE** | `verification/EDUNOVA_D1_D5_PRE_IMPLEMENTATION_REPORT.md` | D-1 blocker record; canonical role list; NOT_DEFINED declarations |
| **S-L2** | `verification/BOARD_DECISION_L2_SUPER_ADMIN_PERMISSION_ENUMERATION.md` | `super_admin` enumerates the full operational matrix (informational; BR-AUTHZ-07 bypass unchanged) |
| **S-027** | ADR-027 §4, §10 | Claims-only authorization; role assignment = tenant membership |

**Explicitly NOT used as authority:** any inference from endpoint code about
who *should* hold a permission. What a router *checks* proves the current
mechanism, never the *required* holder.

---

## 2. Role register — what exists vs. what is canonical

### 2.1 Roles that actually exist (S-SEED lines 243–275)

| Role | `is_system` | Canonical codes | Provenance | Canonical in V1? |
|---|---|---|---|---|
| `super_admin` | **true** | **93** | S-SEED 245–253, S-L2 | YES (as "Super Admin", S-PT4 482) |
| `School Admin` | false | **93** | S-SEED 256–259 | **NO — CONFLICT-R1** (S-PT4 560: "no source provenance") |
| `Teacher` | false | **6** | S-SEED 262–273 | YES (S-PT4 482 `IMPLEMENTED`) |

**Total baseline assignments: 192** (93 + 93 + 6), verified by execution.

### 2.2 Canonical V1 roles that DO NOT EXIST

Per S-PRE line 38, the canonical V1 role set is **Director,
Manager/Financial Officer, Receptionist, Teacher**; `School Admin` is **not
canonical**; **Cashier is a function, not a role**.

| Canonical role | Exists in seed? | Exists in DB? | Permission matrix | Status |
|---|---|---|---|---|
| **Director** | **NO** | **NO** | **`NOT_DEFINED`** | S-PT4 482 `MISSING` (org-chart only); S-PRE 34, 41 |
| **Manager / Financial Officer** (one role) | **NO** | **NO** | **`NOT_DEFINED`** | S-PT4 482 `MISSING`; S-PRE 34, 45 |
| **Receptionist** | **NO** (never a baseline role) | operator-created only | **`NOT_DEFINED`** | S-PT4 482 `MISSING` as seed / `CURRENT` as actor; S-ATT 26 |
| **Teacher** | YES | YES | **DEFINED (6 codes)** | S-SEED 262–273 |
| **Accountant** | NO | NO | **`NOT_DEFINED`** | S-PT4 482 `UNKNOWN` — "Manager vs Accountant, D-1" |
| **Cashier** | NO | NO | **N/A — not a role** | S-PRE 38; **CONFLICT-R2** (S-PT4 561) |

**Consequence for every `Required holder` cell below:** three of the four
canonical V1 roles have no permission matrix from any source. Therefore a
required holder can only be stated where a ruling named it **explicitly by
role name**. Everywhere else the honest value is `NOT_DEFINED`.

---

## 3. THE MATRIX

Columns are exactly as mandated: **Role · Permission · Source · Current
holder · Required holder · Status · Evidence · Conflict**.

Grouping by module is **presentational only** — where a group shares
identical values in all eight columns it is stated once, with the per-code
evidence lines enumerated. Codes with an individually-ruled holder are
broken out as their own rows.

Legend — **Status**: `DEFINED` = a source names the required holder ·
`NOT_DEFINED` = no source names one · `CONFLICT` = sources disagree ·
`RETIRED` = code deliberately removed from the vocabulary.
`SA` = `School Admin`, `SU` = `super_admin`.

### 3.1 Permissions WITH an authoritative required holder (8 of 93)

The eight codes are `teachers.compensation.view`, `admission.decide`,
`books.view`, `books.manage`, `attendance.view`, `attendance.create`,
`attendance.record`, `teaching.record_attendance`. Multiple rows below may
cover one code (one row per named role).

| Role | Permission | Source | Current holder | Required holder | Status | Evidence | Conflict |
|---|---|---|---|---|---|---|---|
| Director | `teachers.compensation.view` | S-D3B | SU, SA | **YES** | `DEFINED` | S-SEED:77 | Director role does not exist → **GAP-1a** |
| Manager / Financial Officer | `teachers.compensation.view` | S-D3B | SU, SA | **YES** | `DEFINED` | S-SEED:77 | role does not exist → **GAP-1a** |
| Receptionist | `teachers.compensation.view` | S-D3B | — | **NO** | `DEFINED` | S-SEED:77 | not a baseline role → NO holds only by absence |
| Teacher | `teachers.compensation.view` | S-D3B | **NO** | **NO** | `DEFINED` | S-SEED:265–273 (absent), pruned by `_reconcile_permissions` S-SEED:283 | — |
| School Admin | `teachers.compensation.view` | S-D3B (transition) | **YES** | **YES until Director migration exists** | `DEFINED` | S-SEED:77 | transitional by ruling — **must not be pruned early** |
| Teacher | `attendance.record`, `attendance.create`, `teaching.record_attendance` | S-ATT:23,26 | **NO** | **NO** (`attendance.view` only) | `DEFINED` | S-SEED:265–273; S-ATT:32–34 | supersedes ADR-021 "Teacher records primarily" — **CONFLICT-A1 (resolved)** |
| Reception / Admission staff | `attendance.view`, `attendance.create`, `attendance.record` | S-ATT:26 | operator-created role only | **YES** | `DEFINED` | S-ATT:26 | Receptionist not a baseline role → **GAP-1b** |
| Teacher | `admission.decide` | S-ADM | **NO** | **NO** | `DEFINED` | S-SEED:227–231 | — |
| School Admin | `admission.decide` | S-ADM (OWNER 2026-08-28) | **YES** | **YES (by default)** | `DEFINED` | S-SEED:178, 207–211 | holder named for `School Admin`, a non-canonical role → **GAP-1c** |
| Receptionist | `admission.decide` | S-ADM | — | **GRANTABLE / REVOCABLE** (not default) | `DEFINED` | S-SEED:222–226 | — |
| SU, SA only | `books.view`, `books.manage` | S-B8 | SU, SA | **SU + SA only; no other role** | `DEFINED` | S-SEED:110–111, 105–109 | stated for `School Admin`, non-canonical → **GAP-1c** |

### 3.2 Permissions with NO authoritative required holder (85 of 93)

Every row below: **Current holder = `super_admin` + `School Admin`**
(the shared `OPERATIONAL_CANONICAL_CODES` tuple, S-SEED:56–200), except
where the Teacher column notes otherwise. **Required holder = `NOT_DEFINED`**
for **all** of them — no source assigns them to Director,
Manager/Financial Officer, or Receptionist.

| Role | Permission (module group) | Source | Current holder | Required holder | Status | Evidence | Conflict |
|---|---|---|---|---|---|---|---|
| ALL canonical | `students.view`, `students.create`, `students.update` | S-SEED (ADR-037) | SU, SA + **Teacher holds view, update** | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:59–61; Teacher S-SEED:266–267 | — |
| ALL canonical | `teachers.view`, `teachers.create`, `teachers.update` | S-SEED (ADR-041) | SU, SA + **Teacher holds view** | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:62–64; Teacher S-SEED:268 | — |
| ALL canonical | `academic_years.view/create/update` | S-SEED (ADR-038) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:80–82 | — |
| ALL canonical | `programs.view/create/update/delete` | S-SEED | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:83–86 | — |
| ALL canonical | `classes.view/create/update` | S-SEED | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:87–89 | — |
| ALL canonical | `levels.view/create/update/delete` | S-SEED | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:90–93 | — |
| ALL canonical | `curriculum.view/create/update/delete` | S-SEED (ADR-044 P1 Q1) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:97–100 | — |
| ALL canonical | `scopes.view/create/update/delete` | S-SEED (ADR-044 P1 Q3) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:101–104 | — |
| ALL canonical | `template.view/create/update/publish/retire` | S-SEED (ADR-045 T1) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:114–118 | Issuer ≠ Template Manager (ADR-045 Q4) but neither role is defined |
| ALL canonical | `report.view/create/update/generate/export` | S-SEED (ADR-045 T2) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:123–127 | — |
| ALL canonical | `operational_form.view/create/update/generate` | S-SEED (ADR-045 T2) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:128–131 | — |
| ALL canonical | `document.view/generate/download` | S-SEED (ADR-045 T3) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:135–137 | — |
| ALL canonical | `receipt.view/generate/download` | S-SEED (ADR-045 T5) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:141–143 | Cash duties split Receptionist/Financial Officer → **CONFLICT-R2** |
| ALL canonical | `certificate.view/issue/revoke/reissue/download` | S-SEED (ADR-045 T4) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:146–150 | — |
| ALL canonical | `groups.view/create/update/delete` | S-SEED | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:151–154 | — |
| ALL canonical | `enrollments.view/create/update/delete` | S-SEED | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:155–158 | — |
| ALL canonical | `subjects.view/create/update` | S-SEED (ADR-036) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:159–161 | — |
| ALL canonical | `admission.view/create/cancel/enroll` | S-SEED (ADR-033) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:169–172 | Receptionist is the *de facto* admission actor (S-ATT:26) but no ruling assigns these four |
| ALL canonical | `assessment.view/create/update/grade/result` | S-SEED (ADR-034) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:180–184 | Teacher grading not ruled — **GAP-1d** |
| ALL canonical | `finance.contract_view/contract_create/contract_cancel/invoice_view/invoice_create/payment_view/payment_record` | S-SEED (ADR-035) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:186–192 | Financial Officer named as manager in S-PT4:270,386 but no code list → **CONFLICT-R2** |
| ALL canonical | `finance.refund_view/refund_create` | S-SEED (ADR-040 §14) | SU, SA | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:194–195 | **CONFLICT-R2** |
| ALL canonical | `teaching.view`, `teaching.update` | S-SEED (BCMP-001) | SU, SA + **Teacher** | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:197,199; Teacher S-SEED:271–272 | — |
| ALL canonical | `teaching.create` | S-SEED (BCMP-001) | SU, SA (**not** Teacher) | `NOT_DEFINED` | `NOT_DEFINED` | S-SEED:198 | — |
| ALL canonical | `attendance.view` | S-SEED | SU, SA + **Teacher** | Teacher **YES** (S-ATT:23) | `DEFINED` for Teacher; `NOT_DEFINED` for others | S-SEED:164; Teacher S-SEED:269 | — |

### 3.3 Retired / non-existent codes (recorded so they are not re-invented)

| Role | Permission | Source | Current holder | Required holder | Status | Evidence | Conflict |
|---|---|---|---|---|---|---|---|
| — | `teachers.delete` | S-SEED (ADR-041 RT-1) | **none** | **none — deactivation replaces delete** | `RETIRED` | S-SEED:78–79 | — |
| — | `students.delete` | S-SEED (ADR-037 R-1) | **none** | **none** | `RETIRED` | S-SEED:57–58; pruned by `_reconcile_permissions` | — |
| — | `subjects.delete` | S-SEED (ADR-036 R-1) | **none** | **none** | `RETIRED` | S-SEED:162–163 | — |
| — | `teachers.compensation.update` | **no source** | none | **`NOT_DEFINED`** | `NOT_DEFINED` | — | D-3B ruled **read** only; write asymmetry flagged → **GAP-1e** |
| — | `payroll.*`, `qr.*`, `certificate` HR family | S-PT4:386 (`FUTURE` HR BC) | none | **`NOT_DEFINED`** | `NOT_DEFINED` | S-PT4:386 | out of authorized scope |

### 3.4 Authorized-but-unassigned codes

`AUTHORIZED_UNASSIGNED_CODES` is currently **empty** (S-SEED:240). The
mechanism is retained deliberately, for declaring a future code before its
holder is decided. `admission.decide` formerly lived here and was moved into
the canonical matrix by the OWNER DECISION of 2026-08-28.

---

## 4. Coverage arithmetic

| Measure | Count |
|---|---|
| Canonical permission codes in the operational matrix | **93** |
| Codes with **at least one** authoritative required-holder statement | **8** (§3.1) — from 3 rulings: D-3B, `admission.decide` 2026-08-28, ADR-044 Q-B8, plus the Attendance Actor decision |
| Codes whose required holder is **`NOT_DEFINED`** | **85 of 93 = 91.4 %** |
| Canonical V1 **operational** roles (Director, Manager/FO, Receptionist, Teacher) with a defined matrix | **1 of 4** (`Teacher`, 6 codes) |
| Canonical V1 operational roles with a **`NOT_DEFINED`** matrix | **3** (Director, Manager/Financial Officer, Receptionist) |
| Canonical V1 operational roles that **do not exist** at all | **3** (same three) |
| `super_admin` | exists, 93 codes, `is_system=true` |
| Roles seeded but **non-canonical** | **1** (`School Admin`, 93 codes — CONFLICT-R1) |
| Total baseline assignments today | **192** (93 / 93 / 6) |
| Retired codes recorded so they are not re-invented | **3** (`teachers.delete`, `students.delete`, `subjects.delete`) |

**This is the gap.** 91 % of the permission vocabulary has no ruling on who
must hold it under the canonical role set, and 3 of the 4 canonical
operational roles do not exist. D-1 cannot be executed from these sources.

---

## 5. Conflict register

| ID | Conflict | Sources in tension | Effect on D-1 | Status |
|---|---|---|---|---|
| **CONFLICT-R1** | Canonical top role is **Director (School Owner)**, but the seeded top business role is **`School Admin`** with 93 codes and **no source provenance** | S-PT4:560 vs S-SEED:256–259 | `School Admin → Director` migration would re-point live `identity_role_assignments`, silently redefining access for every tenant | `NOT_DECIDED` (D-1) |
| **CONFLICT-R2** | **Cashier** = primary Finance actor (FIN-000 §3) vs cash duties **split** between Receptionist + Financial Officer | S-PT4:561 | Whether to seed a Cashier role; who holds `finance.*` / `receipt.*` | `NOT_DECIDED` (D-1 / GC-11) |
| **CONFLICT-A1** | ADR-021 "Teacher marks attendance (primary)" vs ADR-003 "Attendance recorded by Reception" | S-ATT:12–17 | **RESOLVED** by S-ATT:23–27 — Reception/Admission records; Teacher = `attendance.view` only. Already implemented (Teacher = 6 codes) | `RESOLVED` |
| **CONFLICT-R3** | **Manager** vs **Accountant** — are they one role or two? | S-PT4:482 (`Accountant UNKNOWN`), S-PRE:45 (`Manager/Financial Officer` = one role, no separate Accountant) | Determines whether 1 or 2 roles are created, and how `finance.*` splits | `NOT_DECIDED` (D-1) |
| **CONFLICT-R4** | D-3B named required holders (**Director, Manager/Financial Officer**) that **do not exist**; the *actual* transitional holder is **`School Admin`**, which is non-canonical | S-D3B vs §2.2 | The compensation permission is correct but its long-term holder is unreachable until D-1 lands | `OPEN` — transition is explicitly authorized |
| **CONFLICT-R5** | `_reconcile_permissions` **prunes** any code absent from a baseline role's canonical matrix (S-SEED:283–302) | S-SEED | Creating `Director` with a `NOT_DEFINED` (empty) matrix would **strip** permissions on the next seed run — a live-authorization loss | **HIGH RISK** — recorded in S-PRE:47 |

---

## 6. Blocking questions — owner decisions required before D-1

These are the exact unresolved items. Each blocks D-1; none is answerable
from the sources above without invention.

1. **Director's canonical permission list.** Which of the 93 codes does
   `Director` hold? (S-PT4:560 names the role but no code set.)
2. **Manager / Financial Officer's canonical permission list** — and whether
   `Accountant` is the same role or a second one (**CONFLICT-R3**).
3. **Receptionist's canonical permission list.** S-ATT:26 fixes only the
   three attendance codes; the admission, finance and receipt codes are
   unassigned.
4. **`School Admin` disposition.** Retire it, rename it to `Director`, or
   keep it alongside? If re-pointed, existing `identity_role_assignments`
   are rewritten — a live-authorization change (**CONFLICT-R1**,
   **CONFLICT-R5**).
5. **Cashier** — role or function? If a role, which `finance.*` /
   `receipt.*` codes (**CONFLICT-R2**)?
6. **`teachers.compensation.view` end-state.** When `Director` exists, is
   the code pruned from `School Admin`? The ruling says not before a safe
   migration path exists; it does not say *at* that point (**CONFLICT-R4**).
7. **Compensation *write*.** Is a `teachers.compensation.update` code
   required? Today `teachers.update` alone can set `salary`
   (**GAP-1e**, §3.3). D-3B governed read only.
8. **Assessment grading holder.** Does `Teacher` hold `assessment.grade` /
   `assessment.result`? Teacher currently holds neither (**GAP-1d**).

### 6.1 Derived gap identifiers used above

| ID | Gap |
|---|---|
| **GAP-1a** | D-3B named `Director` / `Manager-FO` as required holders; the roles do not exist |
| **GAP-1b** | S-ATT assigned attendance recording to `Receptionist`; not a baseline role, so the grant depends on an operator-created role surviving |
| **GAP-1c** | Rulings named `School Admin` (non-canonical) as holder, entangling owner decisions with a role marked for retirement |
| **GAP-1d** | No ruling on whether `Teacher` grades assessments |
| **GAP-1e** | Compensation **read** is gated; compensation **write** is not |

---

## 7. What was NOT done

Per the ruling, this document is documentation only.

* **No role created, renamed, migrated, deleted or re-scoped.**
* **No permission assignment changed.** The matrix remains 93/93/6 = 192.
* **No `Director` / `Manager-FO` / `Receptionist` matrix invented** — the
  central prohibition. Every such cell reads `NOT_DEFINED`.
* **No migration, no backfill, no seed edit** as a result of this document.
* **No code change.** (The only code in this mandate was D-3B, reported
  separately in `EDUNOVA_TEACHER_COMPENSATION_IMPLEMENTATION_REPORT.md`.)

**STOP.** D-1 role migration awaits answers to §6.
