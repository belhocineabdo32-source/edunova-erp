# PA-01 ACCEPTANCE DELTA — 2026-12-04

**Document type:** Verification — read-only re-measurement of a prior audit
**Baseline:** `release/pilot-sprint1-task2-metadata-fix`, HEAD `cd9a89b`, working tree clean
**Method:** source inspection only. No browser run, no test suite, no migration, no database write.
**Implementation authorization:** NONE — this document authorizes nothing.
**Governance effect:** NONE — it records code-level status only; it does not ratify, approve, accept, or close any decision.

> **What this is.** `verification/EDUNOVA_PA_01_PRODUCT_ACCEPTANCE_AUDIT.md` is dated 2026-09-04. It predates act R-2.2 (Program→Subject), ACT-01/ACT-22 (admission student materialisation), ACT-11 (student-account aggregate), ADR-044 Phase 2 Books, ADR-045 T0–T5, F5/F6 (finance handoff), and the 2026-09-10/09-11 re-assessments. Reusing its §19 list as a worklist would re-execute closed work. This delta re-measures every §19 finding against the current tree and records the residual.

---

## 1. Status vocabulary and limits

| Status | Meaning here |
|---|---|
| **CLOSED** | The defect's mechanism is gone from the current code path, and the replacement is evidenced in source. |
| **PARTIAL** | Part of the mechanism is gone; the residual is a decision, a policy, or a disclosed degradation. |
| **OPEN** | The mechanism is still present in the current tree. |
| **SUPERSEDED** | A later act or audit replaced the finding's premise; the original record is preserved, its currency is not. |
| **DECISION** | No code fix can close it; an owner/board act is required. |

**Not verified by this document:** browser runtime, full backend suite, full frontend suite, live database state, production proxy behaviour. A **CLOSED** verdict below is a **code-level** verdict, not a product-acceptance verdict.

---

## 2. Result summary

| Group | CLOSED | PARTIAL | OPEN | DECISION |
|---|---|---|---|---|
| P0 (4) | 3 | 1 | 0 | 0 |
| P1 (7) | 5 | 1 | 1 | 0 |
| P2 (9) | 3 | 3 | 3 | 0 |
| P3 (9) | documentation — partially superseded; no code effect | — | — | — |

The two P0 items that once killed the canonical journey (`P0-1` proxy, `P0-2` student materialisation) are closed. The P0 item that once hid Curriculum from every user (`P0-3`) is closed. The remaining P0 residual (`P0-4`) is reachability-closed and presentation-blocked by `CONFLICT-G1` / OD-3.

---

## 3. P0 findings

| ID | PA-01 finding | Current status | Evidence | Residual |
|---|---|---|---|---|
| **P0-1** | Nine backend route families missing from the Vite dev proxy | **CLOSED** | `frontend/vite.config.ts` now proxies `/guardians`, `/reports`, `/documents`, `/certificates`, `/receipts`, `/templates`, `/operational-forms`, `/placement-tests`, `/placement-results` | None in code. Production reverse-proxy behaviour remains UNKNOWN and is not established by this file. |
| **P0-2** | Confirming an admission never produced a Student | **CLOSED** | `backend/app/api/v1/admission.py:96-108` — ACT-01 materialises the Student on `/confirm` through `StudentBcIntakeAdapter`; the repair path `POST /{id}/student` also exists | None. The historical record of the gap remains in PA-01. |
| **P0-3** | Curriculum gated on the non-existent `curricula.view` | **CLOSED** | `frontend/src/screens/AdmissionEnroll.tsx:151,155` gates on `curriculum.view`; `:1053` names the same code | None. |
| **P0-4** | Guardian reuse unreachable; fallback duplicates the parent | **PARTIAL** | Proxy + `GET /guardians?q=` + `GuardiansList` search + `GuardianPicker` make reuse reachable (`GuardiansList.tsx:22,39,51-56`) | Presentation still depends on **CONFLICT-G1 / OD-3** (no ranking of a student's guardians). `DECISION`. |

---

## 4. P1 findings

| ID | PA-01 finding | Current status | Evidence | Residual |
|---|---|---|---|---|
| **P1-1** | Level labels unqualified in every selector | **CLOSED** | `frontend/src/api/academicContext.ts:90-104` (`levelSegment`, `levelContextLabel`) and `creatableOptions`; used by Admission, Enrollment, Group, Lesson, Assessment, Class, Program, Placement and Wizard screens | None. |
| **P1-2** | `Subject → Program` absent from the backend | **CLOSED** | Act **R-2.2**: `backend/alembic/versions/t3c4d5e6f7a8_r2_program_subject_reference.py`; `programs.subject_id` in `program_table.py:54`, entity `program.py:86`, DTO/schema/API; 14 API tests. `NEXT-SLICE-DECISION.md:111` records the deferral as **lifted, not worked around** | Data gap only: live Programs may carry `subject_id = NULL`; NULL is a first-class "not recorded" value and backfill is forbidden. Populating it is operator data entry (P0-CORE audit D-1), not a code defect. |
| **P1-3** | Session dies at 30 minutes with no recovery | **OPEN** | `frontend/src/api/client.ts:115-119` holds the refresh token and says the flow is "wired at the auth layer", but `frontend/src/auth/AuthContext.tsx` never calls `POST /api/v1/auth/refresh`; it only re-reads `/users/me` and re-sets tokens on tenant switch | Category **A**. The endpoint and the token both exist; the exchange is missing. No decision required. |
| **P1-4** | `assign-group` / `transfer-group` unexposed | **CLOSED** | `frontend/src/screens/student360/EnrollmentsTab.tsx` (assign/transfer actions); also `AdmissionEnroll.tsx` and `RegistrationWizard.tsx` | None. |
| **P1-5** | Students search box does not search | **CLOSED** | `backend/app/api/v1/students.py` imports and dispatches `SearchStudentsHandler`; server-side `search` is documented at the route; `StudentsList` consumes it | None in code. |
| **P1-6** | Selectors do not filter `is_active` | **CLOSED** | `frontend/src/api/academicContext.ts` `creatableOptions()` filters `is_active !== false` while retaining a currently-referenced inactive value; used across 10 screens | None. |
| **P1-7** | Attendance offers unscoped sessions, incl. future sessions | **PARTIAL** | `AttendanceWorkspace.tsx:148` still fetches `limit: 100` tenant-wide; `:276-279` only preselects on an exact group+date+time match. The backend `/sessions` accepts `limit`/`offset` only — no server `group_id`/date filter | Two residuals: (a) the 100-row bound is **DEGRADED BUT WORKABLE** (F3/F4 exact links, documented by `NEXT-SLICE-DECISION.md` and `CURRENT-PILOT-REASSESSMENT.md` §7.1); (b) recording against a **future** session is a policy question with **no ratified rule** (ND-10 / NOT_DEFINED). Category **C** for (b). |

---

## 5. P2 findings

| ID | PA-01 finding | Current status | Evidence | Residual |
|---|---|---|---|---|
| **P2-1** | Student 360 header shows `GUARDIAN —` beside a linked guardian | **OPEN** | `frontend/src/screens/StudentDetail.tsx:161-162` still reads `student.guardian_name` / `guardian_phone` (the free-text channel) | **DECISION** — `CONFLICT-G1 / OD-3`: a single-value header presupposes a ranking that was removed. |
| **P2-2** | Seven student-creation entry points; five labels diverge | **PARTIAL** | `QuickActions.tsx:30` now points "New Registration" at `/admissions/new`; `/intake/new` redirects there in `App.tsx`. The seven entry points remain | IA/labelling is a **DECISION** (PA-01 §20.1 classified it D; no entry point should be removed). |
| **P2-3** | Raw enum leakage on `/enrollments` | **CLOSED** | `EnrollmentsList.tsx:140` renders `<StatusBadge status={e.status} />`; `StatusBadge` humanises | None. |
| **P2-4** | Finance screens do not resolve student names | **CLOSED** | `ContractsList.tsx:11` labels rows by resolved student name; `StudentAccounts.tsx:17,132` uses `studentDisplayName`; ACT-11 server-side `student_account_read_model.py` resolves the join | None. |
| **P2-5** | 404 shown with "No certificates"; screens hang on loading | **CLOSED** | `CertificatesList.tsx:91-92` distinguishes `LoadingState` / `ErrorState`; `ReceiptsList.tsx:91,126,128` distinguishes error / loading / empty | None. |
| **P2-6** | Unknown routes silently render the Dashboard | **OPEN** | `frontend/src/App.tsx:216` — `path="*"` navigates to `/dashboard` or `/login` | **DECISION** (PA-01 §20.1 D): whether to add a not-found surface is a product choice. |
| **P2-7** | Two ADR-045 screens unreachable by navigation | **PARTIAL** | `/certificates/eligibility` is linked from `CertificatesList.tsx:99`; `/operational-forms` still has routes but no nav entry or in-app link | **DECISION** — where Operational Forms belongs in the IA. |
| **P2-8** | Test debris visible in the UI | **OPEN** | Database data, not source. Not re-inspected by this read-only delta | **DECISION** — destructive cleanup needs the owner's word (ACT-16 F-16-3). |
| **P2-9** | Wizard includes Finance and omits guardian capture | **PARTIAL** | `RegistrationWizard.tsx:24,60` still declares `Student → Academic → Group → Finance → Confirmation`, but `:392-407` now demotes the wizard for new registrations and sends them to Admission, "the single entry point … captures the applicant, the guardian and the gender". Guardian capture therefore moved to Admission; the administrative wizard keeps its Finance step | **DECISION** — whether the administrative wizard should retain a Finance step is still a product choice; the canonical-registration conflict is resolved. |

---

## 6. P3 findings

PA-01 §20.1 already classified P3-1…P3-9 as documentation/governance hygiene (C/D). Several have since moved:

- **P3-1** (documents call the admission pipeline absent) — superseded by ACT-01/ACT-22; the documents remain historical.
- **P3-3** (`admission.decide` role assignment) — the code was moved into the canonical catalog; the ownership question is an owner confirmation, not a code defect.
- **P3-5** (wizard implements PROPOSED-only UX-01 items) — the wizard was retroactively acknowledged under GOV-12 / ACT-15 Correction 3; the underlying IA choice is still P2-9.
- **P3-6** (`admission_requests.subject_id` implemented despite "Do NOT implement D1") — recorded, not reversed; the current state is authoritative.
- **P3-2/P3-4/P3-7/P3-8/P3-9** — documentation drift and one pre-existing compensation question; no code action is proposed here.

No P3 item is re-adjudicated by this delta.

---

## 7. Later audits that outrank PA-01 for currency

These documents already re-measured the tree after PA-01 and are the correct source for status:

| Document | Date | What it establishes |
|---|---|---|
| `verification/NEXT-SLICE-DECISION.md` | 2026-09-10 | Subject/Program/R-2.2, interim Schedule, Finance AR: **no CURRENT implementation blocker** in the three domains |
| `verification/P0-CORE-COMPLETION-AUDIT.md` | 2026-09-11 | P0 core substantially implemented; verdict **YELLOW**; one CURRENT MISSING gap (academic-admin reachability) fixed; remaining items are decisions/data |
| `verification/CURRENT-PILOT-REASSESSMENT.md` | 2026-09-10 | **No confirmed CURRENT blocker**; remaining items are DECISION / NOT_DEFINED / DEGRADED-BUT-WORKABLE |

**Decision-ID collision (record hazard).** `CURRENT-PILOT-REASSESSMENT.md` uses **D-1…D-5** for canonical roles, principal→teacher, scope dimension, role precedence, and Operations Center. `P0-CORE-COMPLETION-AUDIT.md` uses **D-1…D-8** for different items (subject data assignment, optional academic chain, book sales, book metadata, FK hardening, stale groups, book code naming). The two sets must be namespaced before any decision pack is issued; otherwise "D-2" means two unrelated things.

---

## 8. Revised repair sequence (PA-01 §21, re-measured)

| PA-01 act | Original scope | Current status |
|---|---|---|
| **R-1** | Restore the delivery surface (proxy) | **CLOSED** (P0-1) |
| **R-2** | Truthful academic selectors | **CLOSED** (P0-3, P1-1, P1-6; P1-2 closed later by R-2.2) |
| **R-3** | Close admission → enrolment | **CLOSED** (P0-2 via ACT-01/ACT-22) |
| **R-4** | Make the family model reachable | **PARTIAL** — reachability CLOSED; presentation is DECISION (CONFLICT-G1) |
| **R-5** | Operational integrity | **MOSTLY CLOSED** (P1-4, P1-5, P2-3, P2-4, P2-5). Residual: **P1-3 token refresh** (A). P1-7 is degraded-but-workable + policy. |
| **R-6 (new, small)** | Session continuity | **P1-3** only: exchange the stored refresh token. Category A; no decision. |

**What is not in any repair act:** P1-2 (closed), P2-1/P2-2/P2-6/P2-7/P2-8/P2-9 (decisions), P1-7 future-session policy (C), and the stale-data items (owner action / data entry).

---

## 9. Acceptance criteria re-measurement (code level only)

PA-01 §22 defines twelve criteria. This delta can only score the ones that are source-verifiable:

| # | Criterion | Code-level status |
|---|---|---|
| 1 | Canonical journey completes end to end | **NOT VERIFIED** — requires a browser + live backend; the prior blockers (P0-1/P0-2/P0-3) are closed in code |
| 2 | Every journey stage SUPPORTED or recorded BLOCKED | **NOT VERIFIED** — P0-2/P0-3/P1-2 closures improve it; P2-9 still conflicts |
| 3 | Zero failed requests | **NOT VERIFIED** — proxy families are present; runtime ledger not run |
| 4 | No dead reachable screen / no unreachable screen | **PARTIAL** — `/operational-forms` still has no navigation (P2-7) |
| 5 | Guardian reuse reachable | **CLOSED in code** — search + picker exist; presentation still DECISION |
| 6 | No invalid/ambiguous/deactivated option | **CLOSED in code** — `creatableOptions` + qualified level labels |
| 7 | Confirming an admission produces something enrolable | **CLOSED in code** — ACT-01 materialisation |
| 8 | What the operator is told matches what is true | **PARTIAL** — P2-5 closed; P2-1 header still false-negative; P2-6 still redirects |
| 9 | A normal shift does not lose work | **OPEN** — P1-3 token refresh missing |
| 10 | Visible hierarchy equals enforced hierarchy | **PARTIAL** — R-2.2 persists Subject→Program; live Program rows may be NULL (data, not schema) |
| 11 | Documents can be produced | **NOT VERIFIED** — ADR-045 T0–T5 exist; production runtime not exercised |
| 12 | Governance record matches the running system | **PARTIAL** — this delta and the record correction reduce drift; the decision-ID collision remains |

**This is not an acceptance verdict.** Criteria 1, 2, 3 and 11 require a runtime acceptance run, which this document did not perform.

---

## 10. What this delta changes in the completion plan

1. **Remove R-1/R-2/R-3 from the worklist** — they are closed.
2. **Reduce the "acceptance hardening" act to one Category-A defect**: token refresh (P1-3).
3. **Reclassify P1-2** from "governance-blocked" to **CLOSED by R-2.2**; the remaining action is operator data entry (assign Subjects to Programs), not code.
4. **Move the centre of gravity to decisions**, not implementation:
   - `CURRENT-PILOT-REASSESSMENT` D-1…D-5 (roles, teacher identity, scope, precedence, Operations Center),
   - `P0-CORE-COMPLETION-AUDIT` D-1…D-8 (data, optional chain, book sales/metadata, FK hardening, stale groups, book codes),
   - `CONFLICT-G1` guardian ranking,
   - attendance future-session / absence policy,
   - finance BTR decisions and I-004 `PQ-1…PQ-11`,
   - TD-07-A G1 `B-01…B-07` / `D-07-01…09`.
5. **Do not claim product acceptance** on the strength of this delta. It is a code-level re-measurement.

---

## 11. Evidence index

| Claim | Source |
|---|---|
| Proxy families present | `frontend/vite.config.ts` |
| Student materialisation | `backend/app/api/v1/admission.py:96-108` |
| Curriculum gate | `frontend/src/screens/AdmissionEnroll.tsx:151,155,1053` |
| Qualified labels / active filtering | `frontend/src/api/academicContext.ts:90-104`, `creatableOptions` |
| Program→Subject | `backend/alembic/versions/t3c4d5e6f7a8_r2_program_subject_reference.py`; `backend/app/domains/program/entities/program.py:27,86`; `verification/NEXT-SLICE-DECISION.md:48-49,111` |
| Refresh token not exchanged | `frontend/src/api/client.ts:115-119`; `frontend/src/auth/AuthContext.tsx` |
| Assign/transfer exposed | `frontend/src/screens/student360/EnrollmentsTab.tsx` |
| Student search | `backend/app/api/v1/students.py` (`SearchStudentsHandler`) |
| Enum humanisation | `frontend/src/screens/EnrollmentsList.tsx:140`; `StatusBadge` |
| Finance names | `frontend/src/screens/ContractsList.tsx:11`; `frontend/src/screens/StudentAccounts.tsx:17,132`; `student_account_read_model.py` |
| Error/empty separation | `frontend/src/screens/CertificatesList.tsx:91-92`; `frontend/src/screens/ReceiptsList.tsx:91,126,128` |
| Unknown route | `frontend/src/App.tsx:216` |
| Guardian header | `frontend/src/screens/StudentDetail.tsx:161-162` |
| Wizard steps | `frontend/src/screens/RegistrationWizard.tsx:24,60` |
| Attendance bound | `frontend/src/screens/AttendanceWorkspace.tsx:148,276-279`; `backend/app/api/v1/attendance.py` |

---

## 12. Post-delta change — P1-3 fixed (2026-12-04)

This delta measured **P1-3 OPEN** at the baseline HEAD `cd9a89b`. Commit
`e472c14` (Category A) closes it in code:

- `ApiClient` exchanges the in-memory refresh token at
  `POST /api/v1/auth/refresh` on a `401` and replays the request once;
- the exchange is single-flight (rotating refresh tokens cannot be spent by
  concurrent requests);
- a refused refresh clears the tokens and notifies `AuthContext`, which drops
  the cached user; a 5xx/network fault leaves the session intact;
- it applies to `request()`, `postBinary()` and `getBinary()`.

Verification: 5 new tests; **946 frontend tests passed in 61 files**;
`tsc -b --noEmit` exit 0.

**The §2 counts and the §4 P1-3 row above remain the measurement at `cd9a89b`.**
This section records currency only; it is not a product-acceptance verdict.

---

## 13. Slice A — P1-7 future and P2-6/P2-7 currency (2026-12-04)

The owner authorized **slice A** (record:
`governance/IMPLEMENTATION-AUTHORIZATION-SLICE-A-2026-12-04.md`). It changes
the currency of three findings without changing the §2 measurement at
`cd9a89b`:

| Finding | Before | After |
|---|---|---|
| **P1-7** future session | OPEN (Category C: no ratified rule) | **CLOSED in code** — `_AttendanceRecordValidator` invariant 6 refuses a session whose calendar day is after today (`INVALID_STATE` 422); the screen disables Save and warns. The 100-row bound (P1-7a) is **unchanged** (still degraded-but-workable, needs a server filter). `ABSENT` policy and `SD-017` are **unchanged**. |
| **P2-6** unknown route | OPEN | **CLOSED** — authenticated unknown paths render `NotFound` inside the shell; unauthenticated → `/login`. |
| **P2-7** Operational Forms buried | PARTIAL | **CLOSED** — nav entry gated on the existing `operational_form.view`. |

**Not closed by slice A:** P1-7a (100-row bound), `X-DP-06` items 1/2/5/6
(guardian header, label unification, wizard Finance step, test debris), and
`X-DP-08` (Phase-0 Discovery). None is authorized.

Verification: **956 frontend tests / 62 files**, `tsc -b --noEmit` exit 0;
**63** focused backend attendance tests. The full backend suite was not re-run.

---

## 14. X-DP-06 items 1/2 — UI decisions (2026-12-04)

The owner delegated the technical decisions in session. Under that delegation
(record: `governance/DECISION-MEMORANDUM-2026-12-04.md`; **not** a business or
board ratification), two safe findings change currency:

| Finding | Before | After |
|---|---|---|
| **P2-2** entry-point label collision | OPEN — five affordances said “New Registration”; one led to a different workflow | **CLOSED (labels only)** — every affordance already targeting `/admissions/new` now says **“New Admission”** (shell nav, quick actions, dashboard, reception); `+ Enroll` is **“+ Enroll Student”**. Destinations unchanged; all seven entry points retained; no screen removed. |
| **Guardian header** | em dash when the free-text guardian pair is absent | **CLOSED** — the student header says **“Not registered”**, with no ranking and no “primary”. |

**Not closed by this section:** the guardian-model inconsistency (free text plus
a structured picker on `/students/new`, and the Search path that 404s) is a
separate finding and is **untouched**. P2-5 (certificate/receipt error
separation), P2-8 (test debris), the wizard Finance step, and `X-DP-08` remain
as recorded. No schema, migration, API, permission, or backend change.

Verification: **957 frontend tests / 62 files**, `tsc -b --noEmit` exit 0;
**182** tests across the seven affected files.

---

## 15. Finance V1 — P2-4 verified, P2-5 corrected (2026-12-04)

The owner selected **Finance V1 now** (record:
`verification/FINANCE-V1-ACCEPTANCE-2026-12-04.md`).

| Finding | This pass |
|---|---|
| **P2-4** | **VERIFIED CLOSED** — the contract and student-account reads return every row, and both screens walk `/enrollments` and `/students` across pages; the page-two regression test passes. |
| **P2-5** | **CORRECTED.** The §4 row above marks P2-5 closed, but the Receipts **list** path was not: a failed `GET /receipts` left `receipts` null, so the screen showed “Loading receipts…” forever and never an error. `ReceiptsList` now has a dedicated list-error state; error, loading and empty are distinct, and action errors no longer replace a loaded list. A `404` regression test pins it. The §4 row remains the record of its own date; this section supersedes its currency for P2-5 only. Certificates were **not** re-tested here. |

Verification: **958 frontend tests / 62 files**, `tsc -b --noEmit` exit 0;
**183** backend Finance V1 tests (temporary SQLite; no live database, no
Alembic). No schema, migration, API, permission, or consumer change.

---

**End of delta. No acceptance, approval, or authorization is implied.**
