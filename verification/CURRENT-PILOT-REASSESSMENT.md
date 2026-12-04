# EDUNOVA CURRENT PILOT REASSESSMENT

**Mode:** READ-ONLY AUDIT. No source, test, migration, schema, permission or configuration change. No fix, no refactor, no stage, no commit, no push.

---

## 1. Audit date

2026-09-10

Post-F5/F6 reassessment. F5 implemented the Finance enrollment → contract handoff; F6 independently verified it (150 focused tests green, typecheck exit 0). This audit asks only: **what, if anything, still blocks or materially weakens the CURRENT PILOT?**

---

## 2. Repository baseline

Verified with read-only Git commands from the real repository root.

| Item | Value |
|---|---|
| Repository root (`git rev-parse --show-toplevel`) | `C:/Users/abdos/OneDrive/Desktop/EduNova/edunova-erp` |
| Branch (`git branch --show-current`) | `feat/frontend-ux-01` |
| HEAD (`git rev-parse --short HEAD`) | `d8d48b0` |
| `git status --short` at audit start | **120 entries — 102 modified, 18 untracked, 0 staged** |

The working tree carries substantial pre-existing in-flight work (admission intake, program/subject R-2.2, guardian reference, academic content, schedule/attendance F3-F4, and the F5 finance handoff). None of it was touched, staged, reset, restored, checked out, cleaned, stashed or reverted by this audit.

Note: the outer directory `C:\Users\abdos\OneDrive\Desktop\EduNova` is **not** a Git working tree (`git status` there returns `fatal: not a git repository`). All Git evidence in this report comes from `edunova-erp`.

---

## 3. Authoritative sources consulted

Read in full, in the project's authority order:

1. `verification/EDUNOVA_PRODUCT_TRUTH_V4.md` (756 lines, dated 2026-08-29, HEAD `b506d9d`) — canonical reconstruction; source hierarchy, status vocabulary, three horizons, conflict register (§33), forgotten-requirements register (§34), implementation matrix (§35), NO-INVENTION ledger (§39).
2. `verification/EDUNOVA-V1-COMPLETION-AUDIT.md` (523 lines, dated 2026-09-10) — baseline consolidation; CLOSED capability list (§3), domain statuses, P0/P1/P2 (§15-§17), governance decisions required (§18).
3. `verification/NEXT-SLICE-DECISION.md` (372 lines, dated 2026-09-10) — the three-domain evidence-based audit that selected Finance and specified the F5 slice.
4. `verification/PILOT-HARDENING-F5-FINAL-REPORT.md` (241 lines) — F5 implementation report.
5. `verification/PILOT-HARDENING-F6-FINAL-REPORT.md` (297 lines) — F6 independent verification of F5.

Authority handling: where a later document supersedes an earlier one, the later was applied and the supersession recorded (§5, §8). Product Truth was **not** replaced by implementation assumptions, and no requirement was invented. Two stale claims in the older authorities were found and are recorded in §8.4 rather than silently acted upon.

---

## 4. Current operational chain

The chain audited, with the verified state of each seam:

```
Inquiry / Guardian ──► Admission ──► Student ──► Placement ──► Enrollment
   IMPLEMENTED         IMPLEMENTED   IMPLEMENTED   PARTIAL       IMPLEMENTED
                                              (scoring NOT_DEFINED)
       │
       ▼
     Group ──► Teacher ──► Schedule / Lesson ──► Attendance ──► Assessment ──► Finance AR
  IMPLEMENTED  IMPLEMENTED    IMPLEMENTED         IMPLEMENTED    IMPLEMENTED    IMPLEMENTED
               (as record;     (interim;          (Receptionist   (≠ Placement)  (chain + F5/F6
                workspace       F3/F4 done)        records)                       handoff done)
                = D-2 blocked)
```

Every seam is now traversable in the UI. The single seam that NEXT-SLICE-DECISION identified as broken — enrollment → contract — was closed by F5 and verified by F6. No seam in the chain is BLOCKED.

---

## 5. Domain-by-domain status

| Domain | CURRENT capability | Status | Operator impact | F7? |
|---|---|---|---|---|
| **Admission** | 9-state pipeline NEW…ENROLLED, Mini-CRM (follow-ups, contact attempts, notes), management decision `admission.decide`, confirmation → enrollment request, student materialization, guardian search & reuse (ACT-27), single-intake (ACT-01) | `IMPLEMENTED` | None. Routes `/admissions`, `/admissions/new`, `/admissions/:id`, `/admissions/:id/enroll` (`App.tsx:142-145`) | No |
| **Guardian** | Guardian 1..N students and student 1..N guardians via `StudentGuardian` link; browse + search (`GET /guardians`); `GuardianPicker` reuse; `GuardiansList`/`GuardianDetail` | `IMPLEMENTED` (business + identity + persistence models). Primary-guardian ranking `SUPERSEDED` (OD-3 / CONFLICT-G1); portal `FUTURE`; auto-provisioning `NOT_DECIDED` (RR-4) | None for CURRENT. No primary flag exists by decision, and no UI assumes one | No |
| **Student** | Students list/form/detail; Student 360 with 7 lazy tabs (Admission, Assessments, Attendance, Certificates, Enrollments, Finance, Guardians); search; canonical STU code | `IMPLEMENTED` | None. `StudentDetail.tsx:137-148` offers `+ Enroll`, `+ New Admission`, `+ New Assessment`, `Edit`, each permission-gated | No |
| **Placement** | Placement test entity, `PlacementPanel`, `PlacementSummary`, recommended level surfaced in admission | `PARTIAL` | None blocking. Operator records a result and a recommended level; the system does not score | No — scoring thresholds and level-override are `NOT_DEFINED` (§39 NO-INVENTION ledger) |
| **Enrollment** | Create, assign-group, transfer-group, activate, pause, resume, promote, withdraw, fail, complete, cancel; 11-state lifecycle; history; version guards; tenant isolation | `IMPLEMENTED` — **ENR-LIFE-01/02/03 CLOSED claim verified true** | None. All 8 client verbs (`client.ts:297-327`) are surfaced in `student360/EnrollmentsTab.tsx:178-200`; assign/transfer-group at `:240-241`; route `/students/:id/enroll` (`App.tsx:116`) | No |
| **Group** | Lifecycle PLANNING→OPEN→ACTIVE→PAUSED→COMPLETED→ARCHIVED (`transitionGroup`, `client.ts:330`), occupancy, roster, academic-chain compatibility, teacher assignment (ACT-28/ACT-30), delete restrictions, terminal immutability, F3 New Session handoff | `IMPLEMENTED` | None. Never auto-created (owner invariant preserved) | No |
| **Teacher** | Teacher records, assignment to groups, assignment history, academic context. Salary now gated on `teachers.compensation.view` (OWNER DECISION D-3B) | `IMPLEMENTED` as a record; **not** an Identity principal | None blocking. Salary exposure defect is **fixed**, not live (see §8.4) | No — Teacher Workspace / My Groups / My Schedule is `MISSING` but **GOVERNANCE-BLOCKED** on D-2 |
| **Schedule / Lessons** | Interim weekly schedule bounded to the displayed week (ACT-09/S-6), group timetable (`/lessons?group_id=`), lesson lifecycle start/complete/cancel/postpone/reschedule/teacher/note, F3 Group→New Session, F4 Schedule/Lesson→Attendance exact preselect | `IMPLEMENTED` (interim, as authorized) | None blocking. F4 preselects only on exactly one match and never guesses | No — recurrence/holiday/make-up/conflict/resource are `NOT_DEFINED` or `FUTURE` |
| **Attendance** | Session selection, group context, roster resolution, PRESENT/LATE/ABSENT/EXCUSED, atomic bulk register (ACT-12), duplicate protection = CONFLICT never update, history, tenant isolation, Receptionist as recorder | `IMPLEMENTED` | None blocking. See §7 for the bounded picker | No — teacher `attendance.record` is `MISSING` **by policy**, not defect |
| **Assessment** | Assessments list/form/detail, grades, progress, student/enrollment context, `complete` verb; kept distinct from Placement | `IMPLEMENTED` | None. `StudentDetail.tsx:143-145` offers `+ New Assessment` | No — cadence is per-catalog config; no scoring invented |
| **Finance AR** | Contract → Invoice (one atomic command) → Payment → Balance roll-up → Refund recording; cancel guard conditionalized by refund coverage; enrollment → contract handoff from 4 surfaces | `IMPLEMENTED` | None. The F5/F6 handoff closed the last entry-path gap; the false ACT-29 statement in FinanceTab was removed | No — payer/BillingAccount/allocations/discounts/receipts `SUPERSEDED`→`FUTURE` (ADR-035, CONFLICT-F1); ageing `DEFERRED` (GD-1/GOV-04) |

---

## 6. Confirmed CURRENT blockers

**NONE.**

No capability in the CURRENT PILOT operational chain was found to be BLOCKED. Specifically verified against the operator-blocker test (§10):

- Every seam from Inquiry/Guardian through to Finance AR is traversable in the UI with the correct identifier carried.
- Every enrollment lifecycle verb authorized in the backend is reachable from a screen, not merely from the API client.
- The one seam previously recorded as broken (enrollment → contract entry, `NEXT-SLICE-DECISION.md` §B "The one gap found") is closed and independently verified: `RegistrationConfirm.tsx:93-103`, `EnrollmentsList.tsx:122-132`, `student360/FinanceTab.tsx:195-221`, all → `/finance/contracts/new?enrollment_id={id}`, all gated on `finance.contract_create`.
- No false or misleading UI assertion of the kind F5 removed from `FinanceTab.tsx:170` was found elsewhere in the chain. The guidance text on the audited surfaces states only behavior the code actually has.
- The seeded administrative principal (`School Admin`, and `super_admin`) holds the complete operational permission matrix — `OPERATIONAL_CANONICAL_CODES`, including `enrollments.view/create/update/delete` (`seed_identity_roles.py:155-158`, granted at `:253` and `:259`) — so the CURRENT pilot's operating role can complete Create Enrollment → Assign Group → Activate without obstruction.

`EDUNOVA-V1-COMPLETION-AUDIT.md` §15 ("No confirmed P0 blocker") remains accurate, and this audit confirms no P1 CURRENT implementation blocker either.

---

## 7. Degraded-but-workable items

Real friction, but in every case a reasonable existing path completes the authorized task. Per §10 these are **DEGRADED BUT WORKABLE**, not blockers, and none qualifies for F7.

| # | Item | Evidence | Existing path | Classification |
|---|---|---|---|---|
| 7.1 | **Attendance session picker is bounded to the newest 100 sessions tenant-wide** and narrowed client-side; `GET /api/v1/sessions` accepts `limit`/`offset` only, with **no `group_id` parameter** | `AttendanceWorkspace.tsx:148` (`limit: 100`), `:253-260` (client-side narrowing), `backend/app/api/v1/attendance.py:208-215` | Above 100 sessions the operator pages, or uses the **exact** direct links: F3 (`Group → New Session`, which hands the workspace an explicit `session_id`) and F4 (`group + date + time`), plus any `?session_id=` link. F3/F4 substantially mitigate this — the operator is no longer asked to search | DEGRADED BUT WORKABLE. Already disclosed as a known limitation by `NEXT-SLICE-DECISION.md` §B. Fixing it requires a **server-side `?group_id=` filter = a new, unratified API contract**, so it is excluded by the governance filter (§8) |
| 7.2 | **`EnrollmentsList` header action is labelled `+ New Enrollment` but navigates to `/students`** | `EnrollmentsList.tsx:149` → `/students`; `/students/:studentId/enroll` → `EnrollmentForm` (`App.tsx:116`) | An enrollment requires a student, so the operator picks a student, then uses `+ Enroll` on `StudentDetail.tsx:138`. Two extra clicks; no dead end; nothing is lost | DEGRADED BUT WORKABLE — a label/destination mismatch, i.e. **cosmetic navigation friction**. `EDUNOVA-V1-COMPLETION-AUDIT.md` §17 classifies "minor navigation friction" as **P2** and directs that P2 not be prioritized over CURRENT business blockers |
| 7.3 | **EnrollmentsList action-column presentation** (row actions rendered as ` · `-separated inline links rather than a structured action group) | `EnrollmentsList.tsx:114-135` | All actions remain reachable and correctly gated | DEGRADED BUT WORKABLE — cosmetic. Previously recorded as out-of-scope by `PILOT-HARDENING-F6-FINAL-REPORT.md` |
| 7.4 | **Duplicate-contract detection lives only in `ContractForm`**, not on the source screens that hand off | `ContractForm.tsx:94-98` (detects), `:195-201` (offers the existing contract), `:238` (submit disabled) | Correct by design: the receiving form owns the invariant, so every handoff source inherits it. Adding the check to each source screen would duplicate an owned guarantee and add a read per screen | IMPLEMENTED — recorded as a deliberate design fact, **not** a gap |
| 7.5 | Cosmetic raw identifiers in a few surfaces | `EDUNOVA-V1-COMPLETION-AUDIT.md` §17 | Human-readable codes exist on the audited chain surfaces (STU / ENR / group code) | P2 cosmetic |

---

## 8. Governance / NOT_DEFINED exclusions

Explicitly excluded from F7. Each was **re-verified against the current code and the current authorities**, not assumed from the exclusion list in the task brief.

### 8.1 Blocked on an open owner decision (D-1 … D-5, GOV-07)

| Item | Decision | Verified state | Why it cannot be F7 |
|---|---|---|---|
| Canonical role set; **no Receptionist / Director / Financial Officer role is seeded** | **D-1** (CONFLICT-R1, R2) | Exactly **3** baseline roles seeded: `super_admin`, `School Admin`, `Teacher` (`seed_identity_roles.py:243-275`). `School Admin` has no source provenance; the source names Director/Receptionist/Financial Officer | Seeding or renaming a role is an RBAC/permission change requiring an owner ruling. Explicitly forbidden by this task's §5-§6 and by `EDUNOVA-V1-COMPLETION-AUDIT.md` §13 ("Do not change RBAC without explicit authorization") |
| **Receptionist and `enrollments.update`** — the one item `EDUNOVA-V1-COMPLETION-AUDIT.md` §14 flags as affecting Create Enrollment → Assign Group → Activate | **D-1** (governance) | `assign-group` and `activate` both require `enrollments.update` (`backend/app/api/v1/enrollments.py:392`, `:427`); `create` requires `enrollments.create` (`:335`). No Receptionist role is seeded, so any such role is operator-created and its codes are an **administrative choice**. The role administration surface already exists to grant them: `POST /roles/{id}/permissions` and `DELETE /roles/{id}/permissions/{code}` (added 2026-08-28, documented at `seed_identity_roles.py:222-224`), with `IdentityRoles.tsx` as the UI | **GOVERNANCE-BLOCKED, and administratively resolvable with zero code change.** The audit doc states verbatim: "Do NOT solve this automatically. This is a governance decision." Implementing it would mean changing role seeds/permissions — out of scope. Note also that the seeded `School Admin` holds the full matrix, so the workflow is not blocked for the CURRENT operating role |
| Principal → Teacher link; Teacher Workspace / My Groups / My Students / My Schedule; ACT-08 teacher own-day default | **D-2** (CONFLICT-D2) | `identity_users.person_id` exists but is never populated or exposed; no `Person` aggregate; every principal lands on a single `/dashboard`. `GET /lessons?teacher_id=` exists in the backend with no teacher-facing surface | Building "my lessons" requires deciding **who owns** the principal→teacher relationship. `Product Truth V4` §36 lists it as **BLOCKED (B-b)**. Cannot be resolved by inventing a join |
| Scope dimension (School / Campus / Academic Year / Department / Group); teacher/parent own-data enforcement | **D-3** (CONFLICT-S1) | `PermissionCode` is `family.action`; effective permissions are a flat union with **no scope** dimension. `ScopesList`/`ScopeForm` are academic-catalog units, not permission scopes | Enforcement-vs-default-filter is undecided. `MISSING` by decision (RR-17, B-c) |
| Workspace model / multi-role landing ("Choose Workspace") | **D-4** (CONFLICT-W1) | Union of permissions only; single dashboard | Role-driven vs permission-driven landing is undecided (RR-21, B-e) |
| **Operations Center / Work Queue** | **D-5 / GOV-07 / OD-5** (CONFLICT-O1) | `MISSING` — the only code references are comments noting the overdue queue is blocked by GOV-07. The existing `workflow` domain is a **generic workflow-definition engine**, not the work queue, and must not be conflated with it | Authorization is **owner-only and explicitly withheld**. Cannot be taken by any act (G-a) |

### 8.2 NOT_DEFINED — no ratified rule exists, so none may be inferred

Per `EDUNOVA_PRODUCT_TRUTH_V4.md` §39 (NO-INVENTION ledger), re-verified as still undefined:

| Item | State |
|---|---|
| Placement scoring thresholds beyond per-subject `passing_score` config | `NOT_DEFINED` — ADR-033 §20.6/§20.10 leave scoring, bands, fees and level-mapping undecided and FUTURE |
| Placement re-evaluation / level-override rule | `NOT_DEFINED` (RR-7) |
| Make-up session eligibility / booking / recording | `NOT_DEFINED` (RR-6) — the source poses these as questions, not rules |
| Recurrence | `NOT_DEFINED` — 0 hits for "recurrence" in the primary source |
| Holiday policy, conflict detection, room/resource scheduling | `PARTIAL` entities only; rules `NOT_DEFINED` / `FUTURE`. A full scheduling engine is `FUTURE` |
| Billing cadence / installment counts | `NOT_DEFINED` in V1 (RR-16 adjacent) |
| Group financial independence values (own reg fee / monthly / discount / max installments) | `NOT_DEFINED` in V1 (RR-16) |
| Teacher hourly rate | `NOT_DEFINED` — salary is per Teacher Assignment; "hourly" = 0 source hits |
| Role precedence / deny rules | `NOT_DEFINED` — no precedence anywhere (D-4) |
| Person → Teacher ownership BC | `NOT_DEFINED` / open (D-2) |

### 8.3 SUPERSEDED / DEFERRED / FUTURE — correctly absent, not gaps

| Item | Classification | Authority |
|---|---|---|
| Payer model / Billing Account / Family Account, payment allocation across siblings | `SUPERSEDED` → `FUTURE` (CONFLICT-F1, RR-1) | ADR-035: Finance = AR only, "no BillingAccount … no allocations" |
| Discounts (8 types incl. sibling, scholarship) | `SUPERSEDED` → `FUTURE` (RR-2) | ADR-035 |
| Receipts / credit notes as first-class documents | `SUPERSEDED` in V1 → `FUTURE` (RR-3). A receipt *generation* action exists under ADR-045 T5 | ADR-035 |
| Refund **workflow** (recording only is implemented) | `PARTIAL` — workflow is NEXT | ADR-040 |
| Ageing / overdue / delinquency / reminders | `DEFERRED` | **GD-1 (GOV-04)**; the ACT-11 read model deliberately never selects `invoices.due_date` (`student_account_read_model.py:11-17`) |
| Cash register / treasury / expenses / payroll / general accounting | `FUTURE` (HR BC) | ADR-035; RR-13, RR-14 |
| Guardian / Student / Teacher portals; mobile apps | `FUTURE` (RR-19) | Platform vision |
| Notifications / communication BC; scheduled jobs | `FUTURE` (RR-11, RR-12) | — |
| AI suite; analytics/BI; SaaS (subscriptions/marketplace/white-label/multi-campus/public API); integrations (Stripe/Chargify/Calendar/Zoom/M365/WhatsApp/SMS) | `FUTURE` (RR-20 …) | — |
| General Timeline; effective dating everywhere | `FUTURE` / `PARTIAL` (RR-9, RR-10) | — |
| Business-authorization policy engine (financial authorization matrix) | `FUTURE` (RR-15) | Business Authorization ≠ Technical Permission |
| Server-side `?group_id=` filter on `/sessions` | Excluded — **unratified API contract**, not a ratified CURRENT requirement | `NEXT-SLICE-DECISION.md` §B: "would be a new API contract, not a ratified CURRENT requirement, and is therefore not proposed" |
| Teacher `attendance.record` | `MISSING` **by policy, not a defect**. Architecture capability = YES · current Teacher authorization = NO · future configurable grant = POSSIBLE | Attendance Actor decision; `Product Truth V4` §5/§38. Teacher seed holds `attendance.view` only (`seed_identity_roles.py:265-273`) |
| Guardian account auto-provisioning at admission | `NOT_DECIDED` (RR-4) | — |
| Primary-guardian ranking (`BR-003`) | `SUPERSEDED` (CONFLICT-G1) | OD-3 / ADR-037 §18: "no `is_primary`, no `family_id`, nothing ranks the links" |

### 8.4 Stale authority claims found — recorded, NOT acted upon

Two claims in the older authoritative documents no longer match the code. Both were verified directly. They are recorded so the decisions are not reopened, and **neither was "fixed"** by this audit.

1. **CONFLICT-T8 / the salary-exposure "live defect" is resolved.** `EDUNOVA_PRODUCT_TRUTH_V4.md` §33 records CONFLICT-T8 as a *live defect*: "Salary visible to any `teachers.view` holder — `TeacherDetail.tsx:120`", `NOT_DECIDED` (GD-6/D-3), and §36 lists R-a as a READY fix. **This is stale.** The current code gates compensation on a dedicated canonical permission under **OWNER DECISION D-3B (salary protection, 2026-08-29)**:
   - `TeacherDetail.tsx:118-127` — salary renders only when `canViewCompensation`; the comment states the backend is the security boundary and already strips `salary` to null for callers without the code.
   - `teachers.compensation.view` is a real canonical code, asserted in `backend/tests/infrastructure/identity/test_seed_identity_roles.py:405` (School Admin holds it), `:410` (super_admin holds it), `:415` and `:447-451` (Teacher does **not**), `:421-422` (valid `PermissionCode`), `:436-442` (grantable/revocable).
   - Consequence: **R-a and GD-6 are no longer open implementation work.** No F7 candidate arises. The defect was closed by an owner decision, not left to inference.
2. **`Product Truth V4` §36 R-e (stale seed docstring "27/55/8 → 92/92/6")** — documentation-only, and the numbers have since moved again: `test_seed_identity_roles.py:93` now reads `TOTAL_CANONICAL = 192  # 93+93+6 (+1 teachers.compensation.view per operational role, D-3B)`. Zero operator impact; not an F7 candidate.

`Product Truth V4` is dated 2026-08-29 at HEAD `b506d9d`; the current HEAD is `d8d48b0`. Where V4 and the code disagree, the code plus the later owner decision (D-3B) and the later audits (2026-09-10) were treated as authoritative for **status**, while V4 remains authoritative for **product intent and the NO-INVENTION ledger**. No product intent was overridden.

---

## 9. F7 candidate shortlist

**EMPTY.**

Every candidate surfaced during the audit was tested against all six §11 criteria and each fails at least one. Recorded here so the reasoning is auditable and the items are not re-proposed:

| Candidate | Domain | Fails which criterion | Verdict |
|---|---|---|---|
| C-1 Seed a Receptionist role holding `enrollments.update` so Create → Assign Group → Activate is guaranteed | Enrollment / RBAC | **(2)** not authorized — canonical roles are D-1 `NOT_DECIDED`; **(5)** requires changing role seeds/permissions, which is forbidden without an owner ruling. Also **(3)** fails: not missing in code, since the role-admin surface already grants it | REJECTED — GOVERNANCE-BLOCKED |
| C-2 Teacher Workspace / My Groups / My Schedule / ACT-08 own-day default | Teacher | **(2)** D-2 open — principal→teacher ownership undecided; **(5)** cannot be built without inventing the join | REJECTED — GOVERNANCE-BLOCKED |
| C-3 Server-side `?group_id=` filter on `GET /sessions` (removes the 100-row bound) | Attendance | **(2)** unratified API contract; **(4)** fails the operator-blocker test — F3/F4 hand the workspace an exact `session_id`, and paging works | REJECTED — unratified API + DEGRADED BUT WORKABLE |
| C-4 Point `EnrollmentsList` `+ New Enrollment` at a real enrollment-creation destination, or relabel it | Enrollment UX | **(4)** fails — no operator is blocked; `StudentDetail` `+ Enroll` → `/students/:id/enroll` (`App.tsx:116`) completes the task in two extra clicks. Classified **P2** by `EDUNOVA-V1-COMPLETION-AUDIT.md` §17, which directs P2 not be prioritized over CURRENT business blockers | REJECTED — P2 cosmetic (see §7.2) |
| C-5 Placement scoring / recommended-level automation | Placement | **(2)** and **(5)** — thresholds `NOT_DEFINED`; §39 NO-INVENTION ledger bars inferring them | REJECTED — NOT_DEFINED |
| C-6 Ageing / overdue / outstanding-since figures on Student 360 or Finance | Finance | **(2)** GD-1 (GOV-04) `DEFERRED`; the ACT-11 read model deliberately never selects `due_date` | REJECTED — DEFERRED |
| C-7 Payer / Billing Account / sibling allocation / discounts / receipts model | Finance | **(2)** `SUPERSEDED` by ADR-035 for V1; revival needs a **new ADR** (G-b) | REJECTED — SUPERSEDED → FUTURE |
| C-8 Operations Center / work queue | Cross-domain | **(2)** GOV-07 / OD-5 authorization explicitly withheld, owner-only | REJECTED — GOVERNANCE-BLOCKED |
| C-9 Holiday / recurrence / make-up / conflict / resource scheduling engine | Schedule | **(2)** `NOT_DEFINED` or `FUTURE`; `EDUNOVA-V1-COMPLETION-AUDIT.md` §8: "Do not invent these rules" | REJECTED — NOT_DEFINED / FUTURE |
| C-10 Refund **workflow** beyond recording | Finance | **(1)** NEXT RELEASES, not CURRENT; ADR-040 scope is recording only | REJECTED — not CURRENT |
| C-11 Grant Teacher `attendance.record` | Attendance | **(2)** `MISSING` **by policy**, not a defect; a future authorized admin *may* grant it through the existing surface | REJECTED — policy, and administratively grantable |
| C-12 Scope dimension (campus / academic year / department enforcement) | RBAC | **(2)** D-3 `NOT_DECIDED`; **(5)** requires schema + permission-model change | REJECTED — GOVERNANCE-BLOCKED |
| C-13 Fix the salary exposure at `TeacherDetail.tsx:120` (Product Truth R-a) | Teacher | **(3)** fails — already implemented. Resolved by OWNER DECISION D-3B; verified at `TeacherDetail.tsx:118-127` and `test_seed_identity_roles.py:405-451` | REJECTED — already CLOSED (§8.4) |
| C-14 Correct stale seed/docstring counts (Product Truth R-e) | Documentation | **(4)** zero operator impact; documentation-only | REJECTED — not materially useful |

No candidate satisfied all six criteria simultaneously.

---

## 10. Recommended F7

> **NO F7 CANDIDATE**

The CURRENT PILOT is sufficiently complete. The full operational chain — Inquiry/Guardian → Admission → Student → Placement → Enrollment → Group → Teacher → Schedule/Lesson → Attendance → Assessment → Finance AR — is implemented and traversable in the UI, with correct identifiers carried at each seam and correct permission gating at each action. The last seam recorded as broken was closed by F5 and independently verified by F6.

Everything that remains is **not implementation work**:

- **Governance-blocked** (needs an owner ruling, cannot be taken by any act): D-1 canonical roles incl. the Receptionist question, D-2 principal→teacher + teacher workspace, D-3 scope dimension, D-4 workspace model, D-5/GOV-07 Operations Center.
- **NOT_DEFINED** (no ratified rule exists, and inferring one is forbidden): placement scoring and level override, make-up eligibility, recurrence, holiday/conflict/resource policy, billing cadence, group financial independence, teacher hourly rate, role precedence.
- **SUPERSEDED / DEFERRED / FUTURE** (correctly absent): payer model, allocations, discounts, receipts-as-model, refund workflow, ageing/overdue, treasury/expenses/payroll/accounting, portals, mobile, AI, analytics, SaaS, integrations, communication, Timeline.
- **DEGRADED BUT WORKABLE / P2 cosmetic**: the 100-row session picker bound, the `+ New Enrollment` label/destination, action-column presentation, raw-ID cosmetics.

**What is actually needed next is a decision, not a slice.** The highest-value next action for the Owner is **D-1 (canonical role set)** — specifically whether a Receptionist role is seeded and which codes it holds, since that is the only item in the entire chain that `EDUNOVA-V1-COMPLETION-AUDIT.md` §14 flags as affecting an operator's ability to complete Create Enrollment → Assign Group → Activate. It is resolvable **today with zero code change** through the existing role-administration surface (`POST /roles/{id}/permissions`, `IdentityRoles.tsx`); what is missing is the ruling, not the mechanism. Until D-1/D-2 are decided, any further "implementation" slice would either duplicate closed work or invent authority.

If the Owner instead wants continued implementation momentum without a governance decision, the only defensible options are P2 cosmetic items (§7.2, §7.3) — which the completion audit explicitly says **not** to prioritize over CURRENT business blockers, and which therefore should not be promoted to F7.

---

## 11. Evidence limitations

Stated plainly, so no claim is over-read.

**Inspected (read-only):**
- All five authoritative documents in §3, in full.
- `backend/app/api/v1/enrollments.py` (563 lines, complete) — all 11 lifecycle endpoints and their exact permission gates.
- `backend/scripts/seed_identity_roles.py` — `BASELINE_ROLES` (`:243-275`), the three seeded role names, the Teacher code list (`:265-273`), `enrollments.*` codes (`:155-158`), the role-administration grant/revoke surface (`:222-224`).
- `backend/tests/infrastructure/identity/test_seed_identity_roles.py` — the `teachers.compensation.view` / D-3B assertions (`:65`, `:93`, `:385`, `:405-451`).
- `frontend/src/App.tsx` — enrollment/student/admission/finance routes (`:105`, `:112-117`, `:142-145`, `:149-153`).
- `frontend/src/screens/RegistrationConfirm.tsx` (149 lines), `EnrollmentsList.tsx` (186), `student360/FinanceTab.tsx` (224), `ContractForm.tsx` (247, handoff-related lines), `TeacherDetail.tsx:100-159`, `StudentDetail.tsx:110-159`.
- `frontend/src/api/client.ts:288-332` — enrollment lifecycle verbs and group transition.
- `frontend/src/screens/student360/EnrollmentsTab.tsx:178-200`, `:240-241` — lifecycle and group-move call sites.
- `frontend/src/screens/FinanceHandoff.f5.test.tsx` — assertion inventory (18 tests; exact-href, permission-gating, false-statement-removal assertions).
- Targeted greps across `frontend/src` and `backend/` for lifecycle verbs, `finance.contract_create`, `teachers.compensation.view`, and enrollment/student/admission routes.

**Tests run in THIS audit: NONE.** No test suite — focused or broad — was executed for this reassessment. No disputed fact required a test run to resolve; every finding rests on source reading. Nothing was modified, so no re-verification of prior green runs was needed.

**Test evidence relied upon from prior verified runs (not re-executed here):**
- F6 focused run: 6 files, **150 passed / 0 failed**, 6.49s; `npx tsc -b --noEmit` exit 0 (TypeScript 5.9.3) — `PILOT-HARDENING-F6-FINAL-REPORT.md` §9-§10.
- NEXT-SLICE-DECISION focused run: 6 files, 134 passed — §0 of that document.

**Tests NOT run:** the entire backend suite (out of scope by instruction, and consistent with both prior audits). No backend test result is claimed anywhere in this report; backend statements rest on source reading plus the named existing test files.

**Could not be verified / not verified:**
- **Runtime behaviour.** No server, database, browser or end-to-end journey was started. Reachability was verified by route table + screen source + call sites, not by clicking through a live pilot.
- **Domains outside the audited chain** — Identity administration beyond role seeding, the document/report engine (ADR-045 T0-T5), certificates, books/academic-catalog internals, classes, configuration, and the `workflow` engine were confirmed to exist as surfaces but were **not** audited line-by-line. No claim is made about them.
- **The 357-entry pre-existing dirty working tree.** This audit did not attempt to attribute or validate unrelated in-flight work (admission intake, R-2.2 program→subject, guardian reference, academic content). Those changes were left exactly as found; their correctness is out of scope and unassessed.
- **Whether the seeded `School Admin` matrix is the intended pilot operator role** in production — that is D-1 territory, not a verifiable fact.
- **Subagent delegation failed** (token quota exhausted / connection reset), so all inspection was performed directly in the main session. This reduced breadth, not accuracy; it is disclosed because it means the audit is scoped to the chain in §4 plus the specific items named above, and is not an exhaustive line-by-line review of every screen.

---

## 12. Git integrity

Read-only Git operations only. Permitted commands used: `git rev-parse --show-toplevel`, `git branch --show-current`, `git rev-parse --short HEAD`, `git status --short`.

**Not run:** `git reset`, `git restore`, `git checkout`, `git clean`, `git stash`, `git revert`, `git add`, `git commit`, `git push`. No pre-existing modification was touched.

| Check | Result |
|---|---|
| Repository root | `C:/Users/abdos/OneDrive/Desktop/EduNova/edunova-erp` |
| Branch | `feat/frontend-ux-01` (unchanged) |
| HEAD | `d8d48b0` (unchanged — no commit created) |
| Staged | **0** (nothing staged) |
| Modified at audit start | 102 |
| Untracked at audit start | 18 |
| Total at audit start | 120 |
| Source/test/migration/schema/permission/config files changed by this audit | **0** |
| Files created by this audit | **exactly 1** — `verification/CURRENT-PILOT-REASSESSMENT.md` |

Expected post-report state: **121 entries — 102 modified, 19 untracked, 0 staged.** The single delta against the audit-start baseline is this report file, which is untracked. No tracked file was modified, so the modified count is unchanged at 102 and `frontend/tsconfig.tsbuildinfo` retains its pre-existing protected state (hash `75AA67E2…04AF40`, 6059 bytes, mtime 2026-09-09 12:28:25) — this audit ran no typecheck and did not touch it.

---

## 13. Final verdict

> **NO F7 CANDIDATE**

The CURRENT PILOT has no confirmed implementation blocker. Every authorized CURRENT capability in the operational chain is implemented and reachable; the last recorded seam gap was closed by F5 and verified by F6. What remains is governance (D-1…D-5, GOV-07), NOT_DEFINED rules that must not be inferred, SUPERSEDED/DEFERRED/FUTURE scope that is correctly absent, and P2 cosmetic friction that the project's own completion audit says not to prioritize.

The next required action is an **Owner decision on D-1 (canonical roles, including the Receptionist question)** — not an implementation slice. It is resolvable with zero code change through the existing role-administration surface.

Two stale authority claims were found and recorded rather than acted upon (§8.4): the CONFLICT-T8 salary-exposure "live defect" is already resolved by OWNER DECISION D-3B (`teachers.compensation.view`), and Product Truth R-a/R-e are therefore no longer open work.

```
REASSESSMENT = COMPLETE
CODE CHANGED          = NO
TESTS CHANGED         = NO
MIGRATIONS CHANGED    = NO
SCHEMA CHANGED        = NO
PERMISSIONS CHANGED   = NO
CONFIGURATION CHANGED = NO
BUGS FIXED            = NONE (audit only)
STAGED                = NONE
COMMITTED             = NONE
PUSHED                = NONE
FILES CREATED         = 1 (verification/CURRENT-PILOT-REASSESSMENT.md)
F7 CANDIDATE          = NONE
```
