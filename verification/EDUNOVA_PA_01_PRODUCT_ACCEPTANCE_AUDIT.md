# PA-01 Product Acceptance Audit

**Act:** PA-01 — EDUNOVA PRODUCT ACCEPTANCE / JOURNEY RECONCILIATION AUDIT
**Status:** FORENSIC + PRODUCT RECONCILIATION ONLY · IMPLEMENTATION AUTHORIZATION: NONE
**Date:** 2026-09-04
**Mode:** RUNTIME-FIRST — executed against the running application, not only source and tests
**Runtime environment:** backend `uvicorn` on `127.0.0.1:8000` (live OpenAPI: **170 paths**) · frontend Vite dev server on `localhost:5173` · authenticated as `admin@edunova.com` (role `super_admin`, **92 effective permission codes**) · active tenant `a3ac8595-76f5-4b98-b32a-c3ca0f0d41bc` (verified on Identity › Permissions; matches all 23 students, so "wrong tenant" is ruled out for every symptom in this report)
**Database:** PostgreSQL 17, Alembic head `b8c9d0e1f2a3` — read-only `SELECT` only

---

## 1. Executive Verdict

**The product is substantially more complete than the owner can reach through the browser.** The canonical student journey is implemented end to end in the backend — including the stages three governance documents still record as absent (placement, contact/follow-up, management decision, guardian reuse). What the owner experienced as "the student journey does not match the design" is, in its largest part, **a small number of frontend-only defects that sever the journey at three points**, plus **two genuine product gaps**, plus **one modelling question that governance deferred and never resumed**.

**The single dominant finding.** Every HTTP failure observed anywhere in the running application — 27 failed requests across the entire runtime sweep — has one cause: the Vite dev-server proxy in `frontend/vite.config.ts` is an **allowlist of 21 path prefixes**, and **nine real backend route families are absent from it**. Requests to those families never leave the dev server; Vite answers `404` with `Content-Length: 0`. The backend access log contains **zero** entries for any of them. **Zero 500s. Zero backend errors. Not one observed failure originates in the backend.** Both 404s the owner reported (Reports, Guardian registration) are this defect. So are three the owner had not yet reported, including the placement-result endpoint — which means the proxy defect alone breaks the canonical journey at **PLACEMENT RESULT**, at **GUARDIAN REUSE**, and at **REPORTS**.

**The second finding, one line of code.** `AdmissionEnroll.tsx:115` gates Curriculum on the permission string `curricula.view`. That code **does not exist**: the live catalog contains exactly four curriculum codes and all are singular (`curriculum.view/create/update/delete`). The gate therefore never opens for anyone, and it short-circuits the fetch, so `/curricula` is never even requested. This is proven not to be RBAC by a direct control: `RegistrationWizard.tsx:116` fetches the same `/curricula` with **no permission gate at all** and renders it correctly, for the same user, in the same session.

**What is genuinely missing from the product**, independent of any bug: (a) an admission applicant is never materialised into a Student — no subscriber exists, so the receptionist must create the Student separately, which is the true reason Enrollment cannot find the applicant; (b) the ratified academic hierarchy `Subject → Program → Curriculum → Level` **is not persisted** — `programs` has no `subject_id`, and the binding survives only in a seed script's prose and a hard-coded frontend map.

**What is governance-blocked and must not be touched:** the Subject→Program schema relationship (explicitly deferred to "v2" in the origin source and never resumed), the primary-guardian ranking (CONFLICT-G1), and the three-way disagreement over whether "Family and Friends" is a Program or a Curriculum.

**Verdict: PRODUCT ACCEPTANCE = FAILED — but not for the reason the symptoms suggest.** The failure is concentrated in the frontend delivery layer, not in the product model. Of the ten symptoms the owner reported, **six are frontend-only defects**, **two are correct-by-design behaviour that is merely presented badly**, **one is a genuine workflow gap**, and **one is a governance-blocked modelling question**.

---

## 2. Source Hierarchy Used

Every document below was opened and read in this act. Where two sources disagree, **neither was silently preferred** — the conflict is classified in the table that follows.

| # | Source (mandate letter) | Path | Date / status line | Read |
|---|---|---|---|---|
| A | Origin discussion transcript | `تعلم البرمجة باستخدام AI.txt` (281,098 lines) | undated running record | Targeted — grepped and read at lines 69,980–70,054 · 96,030–96,069 · 101,300–101,394. **Never read whole.** |
| B | Admission Product Truth V2 | *(named in the mandate)* | — | **DOES NOT EXIST.** No file of that name exists anywhere in the repository. Its role is filled by `verification/EDUNOVA_PRODUCT_TRUTH_V4.md` §3 and `verification/EDUNOVA_ADMISSION_V2_FULL_IMPLEMENTATION_REPORT.md`. Reported, not substituted silently. |
| C | Registration UX-01 Design Proposal | `governance/EDUNOVA_REGISTRATION_UX_01_DESIGN_PROPOSAL.md` (219 ln) | 2026-08-19 · **PROPOSED — design only; implementation NOT authorized** | Full |
| C′ | UX-01 D1 Subject Ratification | `governance/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION.md` | ratified; §185 "Do **NOT** implement D1" | §185 |
| D | Operational UX Blueprint | `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` (258 ln) | 2026-08-27 incl. §16 ACT-15 corrections | Full |
| E | Product Configuration Master Matrix | `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` (331 ln) | §§4–12 | §§4–10 |
| F | ADR-044 / ADR-045 set | `governance/EDUNOVA_ADR_044_*`, `EDUNOVA_ADR_045_*` (7 files) | ADR-045 proposal 2026-08-16 | ADR-045 §§1–10 |
| F′ | MAS academic reference data | `governance/EDUNOVA_MAS_ACADEMIC_REFERENCE_DATA_{DESIGN_PROPOSAL,RATIFICATION}.md` | ratified; implementation = separate GO | §§5,8,21 |
| F″ | MAS registration import mapping | `governance/EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_{PROPOSAL,RATIFICATION}.md` | ratified | §§164,215 |
| F‴ | Master School Operational Scenarios | `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` (391 ln) | 2026-08-15 + §12 ACT-15 correction 2026-08-27 | §§1,2,12 |
| G | Current frontend | `frontend/src/**` — 100+ routes, `vite.config.ts`, 14 screens read in full | HEAD | Yes |
| H | Current backend | `backend/app/api/v1/**` (24 routers), `core/config.py`, live OpenAPI (170 paths) | HEAD | Yes |
| I | Existing verification reports | `EDUNOVA_ADMISSION_V2_FULL_IMPLEMENTATION_REPORT.md` · `EDUNOVA_MAS_REGISTRATION_UX_01_E2E_VERIFICATION_REPORT.md` · `EDUNOVA_MAS_ACADEMIC_CONTENT_INGESTION_V3_REPORT.md` | 2026-08-28 / 08-20 | Yes |
| J | Product Truth V4 | `verification/EDUNOVA_PRODUCT_TRUTH_V4.md` (756 ln) | RECONSTRUCTION — **newest and highest-authority reconciliation** | §§3,4,13,31,33,34,35 |
| K | Executed seed acts (evidence, not authority) | `backend/scripts/seed_mas_academic_reference.py` · `seed_mas_grammar_friends_reclassification.py` | both **GO — EXECUTE**, 2026-08-20 | Docstrings |

### 2.1 Conflict classification

| # | Conflict | Position A | Position B | Classification |
|---|---|---|---|---|
| K-1 | Is placement implemented? | Master Scenarios §1 "Placement test — **DESIGNED, NOT in erp**"; §12 "placement … remain[s] exactly as this document leaves them"; Master Matrix §6.C "**NOT IMPLEMENTED** / erp surface: none / frontend: none" | Live backend exposes `/admission-requests/{id}/placement-tests`, `/placement-tests/{id}/result`, `/placement-results/{id}/level-overrides`; frontend wires `PlacementPanel` (`AdmissionDetail.tsx:991`) and `PlacementSummary` (`AdmissionEnroll.tsx:831`); Product Truth V4 §3 records `PARTIAL` | **HISTORICAL** (A) superseded by **RATIFIED CURRENT TRUTH** (B). V4 §3 is authoritative: placement entity + surfaces exist, scoring thresholds `NOT_DEFINED`. |
| K-2 | Is Reports an authorized capability? | Blueprint §4:102 "Reports / Analytics / Notifications: **NOT modules — NEW CAPABILITY / GOVERNANCE REQUIRED** (zero backend endpoints)"; Master Matrix §8.4 "Reports (0 endpoints)" | ADR-045 §7 phase T2 authorizes Reports + Operational Forms; Product Truth V4 §35 "Document/report engine · ADR-045 · **IMPLEMENTED** · backend ✓ API ✓ DB ✓ frontend ✓ RBAC ✓ tests ✓ · V1"; live catalog grants `report.view/create/update/generate/export`; `report_definitions` holds 2 rows | **HISTORICAL** (A) superseded by **LATER SUPERSEDING DECISION** (B). Reports is authorized and shipped. The 404 is therefore **not** an unauthorized feature. |
| K-3 | Guardian primary ranking | Source A `@1964454` `BR-003 One guardian must be Primary`, `BR-004 phone unique per school` | ADR-037 §18 / OD-3 "**no `is_primary`, no `family_id`, nothing ranks links**" | **GOVERNANCE CONFLICT — already registered** as V4 CONFLICT-G1, status `SUPERSEDED`. Consequence recorded by V4: "UI cannot assume a lead guardian." |
| K-4 | Is "Family and Friends" a Program or a Curriculum? | Source A:101,324–101,341 `Subject = English`, `Program = Family & Friends`, `Subject 1 ---- * Program`; MAS reference act creates **Program** `Family and Friends` | Product Truth V4 §13:288 "'Family & Friends' … a **curriculum/منهج, not a Program**"; invariant "a book title is a Book under a curriculum, **never a Program**" — status `OWNER_DECIDED` | **GOVERNANCE CONFLICT — UNRESOLVED.** Live data holds it as a **Program** (`programs.code = 'Family and Friends'`) *and* as a **Curriculum** (`curricula.code = 'FNF'`, name "Family and Friends") under that same program. Both readings are simultaneously present in the database. Not resolved here. |
| K-5 | Does `programs.subject_id` exist? | Source A:96,056 business rule "**Programs always belong to one Subject**"; seed act declares the architecture "`Subject -> Program -> Curriculum -> Level -> Book Package -> Books`" | Source A:101,374 "**لن نضيف `Subject` إلى `Program` الآن**" (we will not add Subject to Program now) → deferred to "v2". Backend today: **no `subject_id` on `programs` anywhere** in domains or persistence | **OPEN — deferral never lifted.** No later act resumes it; it is absent even from V4 §34's Forgotten-Requirements Register (RR-1…RR-25). See §7. |
| K-6 | `admission.decide` assignment | Blueprint §16 Correction 1 (2026-08-27): in `AUTHORIZED_UNASSIGNED_CODES`, "**held by no baseline role pending GD-5**" | Live runtime: super_admin's effective set is **92 codes and includes `admission.decide`** | **IMPLEMENTATION DRIFT / documentation divergence.** Reported factually; owner confirmation required. Not touched. |
| K-7 | Platform path count | Blueprint §16: OpenAPI **167 paths** as of 2026-08-27 | Live OpenAPI: **170 paths** | **IMPLEMENTATION DRIFT** (+3, benign). Record-keeping only. |
| K-8 | Registration wizard authorization | UX-01 §206 and D1 §185 both require a separate **GO — EXECUTE — REGISTRATION UX-01** before any PROPOSED item ships; a repo-wide grep finds that phrase **only** in those two waiting instructions | The wizard (`RegistrationWizard.tsx`) is shipped; `admission_requests.subject_id` (D1) exists and is populated on 9 of 10 rows | **GOVERNANCE CONFLICT.** Acknowledged retroactively by ACT-15 §16 Correction 5 / Master Scenarios §12 Correction 3 ("the wizard is an addition, not a replacement") under GOV-12 documentation-synchronisation authority — but the proposal's own precondition act is not in the repository. See §20. |
| K-9 | FNF parent | MAS design proposal §51/§78 "the current `FNF` is parented to `eng`… re-parenting is a MIGRATION DEPENDENCY (not done here; **no silent re-parent**)"; GOV-11 §103 and KB proposal §230 "**still BLOCKED**"; Ingestion V3 report §309 "**NO FNF re-parenting**" | Live data: `curricula.FNF` → `programs.'Family and Friends'`. The executed act `seed_mas_academic_reference.py:21` states the FNF curriculum is "**REUSED under Family and Friends (no re-parenting, owner unchanged)**" | **DOCUMENTATION-CONSISTENCY QUESTION, not an unauthorized change.** An authorized GO — EXECUTE act owns the current state and asserts no re-parenting occurred; the proposal's premise ("currently under `eng`") is not reconcilable with that assertion from evidence available here. Flagged for the owner. Nothing touched. |

---

## 3. Canonical Student Journey

Reconstructed **from the authoritative sources, not from the current screens.** Three independent sources describe the same chain; they are quoted, then merged.

**Source A (origin), `@2902875` as preserved in Product Truth V4 §3:81** — the lifecycle begins at Admission, not at Student:
> شخص يأتي ↓ نجمع معلوماته ↓ Preliminary Registration ↓ Program Level ↓ Waiting Pool ↓ الإدارة تراقب ↓ إذا بلغ العدد ↓ Create Group ↓ Assign Teacher ↓ Assign Schedule

**Product Truth V4 §3:83 — the original full model, preserved verbatim:**
> Inquiry · Lead · Preliminary Registration · Guardian/Family Context · Student · Program Interest · Desired Level · Preferred Schedule · Placement Test · Placement Result · Recommended Level · Waiting Pool · Contact History · Follow-up · Demand Analysis · Group Recommendation · Management Decision · Confirmation · Enrollment Request · Enrollment

**Product Truth V4 §31 — the canonical journey as currently reconciled** (this is the authoritative form and it is what the frontend MUST implement):
```
Guardian (inquiry/reuse) → Inquiry/Lead → Preliminary Registration
  → Placement Test → Recommended Level → Waiting Pool → Demand Analysis
  → Management Decision (open group) → Confirmation → Enrollment Request
  → Enrollment (Study Contract) → Financial Contract → Invoice → Payment
  → Group assignment → Teacher assignment → Schedule → Attendance
  → Assessment → Progress → Promotion/Transfer/Completion → Guardian Portal
```

**Three invariants carried verbatim from the source (V4 §3:87–90) — all three are honoured by the current implementation:**
- "**History is never deleted.**"
- "**The system NEVER creates groups automatically.**" → "The decision always belongs to management."
- "**System recommends; management decides.**"

### 3.1 Stage-by-stage status

Assessed against the running application. "Backend" = live route + data verified; "Browser" = reachable and functional in the actual UI.

| # | Stage | Backend | Browser | Status | Evidence |
|---|---|---|---|---|---|
| 1 | INQUIRY / LEAD | ✓ | ✓ | **SUPPORTED** | `admission_status.py` carries all 9 states `NEW·WAITING·CONTACT_SCHEDULED·CONTACTED·DEFERRED·CONFIRMED·DECLINED·CANCELLED·ENROLLED` verbatim (V4 §3:94). `POST /admission-requests`, `AdmissionForm`, `AdmissionsList` all live. |
| 2 | PRELIMINARY REGISTRATION | ✓ | ✓ | **SUPPORTED** | `/admissions/new` renders and saves; `admission_requests` holds 10 rows. V4 §3:95 `IMPLEMENTED`. |
| 3 | GUARDIAN / FAMILY CONTEXT | ✓ | ✗ | **PARTIALLY SUPPORTED — severed in the browser** | Persistence, reuse and derivation all work: `GET /students/{id}/guardians` → **200**, `GET /students/{id}/siblings` → **200**, `student_guardians` holds 6 links, Kamel Haddad → 4 students. But the **entry surface is dead**: `GET /guardians?q=…` → **404** (§12). Free-text capture works everywhere. |
| 4 | STUDENT / APPLICANT | ✓ | ✓ | **SUPPORTED as two disjoint entities** | Both exist and both work. They are **never linked automatically** — see stage 11 and §9. |
| 5 | PROGRAM INTEREST | ✓ | ✓ | **SUPPORTED** | `admission_requests` carries program/level/subject; D1 `subject_id` populated on 9 of 10 rows. |
| 6 | PLACEMENT WHEN REQUIRED | ✓ | ◐ | **PARTIALLY SUPPORTED** | `GET/POST /admission-requests/{id}/placement-tests` → 200, wired at `AdmissionDetail.tsx:991`. Scheduling a test works. |
| 7 | PLACEMENT RESULT | ✓ | ✗ | **PARTIALLY SUPPORTED — severed in the browser** | `POST /placement-tests/{id}/result` exists in live OpenAPI but is **not in the Vite proxy allowlist** → 404 before reaching the backend. Recording a result is impossible in the dev browser. V4 §3:96 additionally records scoring thresholds as `NOT_DEFINED`. |
| 8 | RECOMMENDED LEVEL | ✓ | ✗ | **PARTIALLY SUPPORTED — severed in the browser** | `POST /placement-results/{id}/level-overrides` exists; **also unproxied** → 404. RR-7 "Placement Re-evaluation / level override" is `NOT_DEFINED` in V4 §34. |
| 9 | GROUP RECOMMENDATION / DEMAND | ◐ | ◐ | **PARTIALLY SUPPORTED — by design** | V4 §3:97: recommendation is **advisory only** — "12 preliminary registrations → consider opening a group" is a computed hint, not an action. This is the "system recommends; management decides" invariant, correctly implemented. Not a defect. |
| 10 | MANAGEMENT DECISION | ✓ | ✓ | **SUPPORTED** | `POST /admission-requests/{id}/management-decisions`, `/confirm`, `/defer`, `/decline`; permission `admission.decide` present in the live 92-code set. V4 §3:98 `IMPLEMENTED`. |
| 11 | CONTACT / FOLLOW-UP | ✓ | ✓ | **SUPPORTED** | `/queue-for-follow-up`, `/schedule-contact`, `/record-contact`, `/contact-attempts`, `/status-history`, `/notes`, `GET /admission-requests/follow-ups` — all live and wired in `AdmissionDetail.tsx:42–43,187`. This is the Mini-CRM of V4 §3. |
| 12 | CONFIRMATION | ✓ | ✓ | **SUPPORTED** | `POST /admission-requests/{id}/confirm`; state `CONFIRMED` reached by live row `kechida abdessamed`. |
| 13 | ENROLLMENT REQUEST | ✓ | ◐ | **WRONG — the chain breaks here** | `POST /admission-requests/{id}/enroll` exists and `AdmissionEnroll` renders, but the workflow **requires a pre-existing Student** and admission never creates one. Master Scenarios A6 records the auto-create subscriber as **MISSING**; ADR-033 §4/E-1 confirms admission never materialises a Student or Enrollment. This is the true cause of owner symptom (1) — see §9. |
| 14 | ENROLLMENT (Study Contract) | ✓ | ✓ | **SUPPORTED** | 11-state lifecycle live (`activate/pause/resume/promote/withdraw/fail/complete/cancel`); 22 enrollments in the live DB. |
| 15 | FINANCE (contract → invoice → payment) | ✓ | ✓ | **SUPPORTED as AR only** | ADR-035 ratified Finance = accounts receivable. The family/sibling payer model of source A `@3300206` is `SUPERSEDED → FUTURE` (V4 CONFLICT-F1 / RR-1) — **GOVERNANCE BLOCKED**, not a defect. |
| 16 | GROUP + TEACHER ASSIGNMENT | ✓ | ◐ | **PARTIALLY SUPPORTED** | `POST /enrollments/{id}/assign-group` and `/transfer-group` exist; the wizard uses assign-group, but the **enrollment list exposes neither** (Master Scenarios C7/D5; Master Matrix §6.D row "NOT EXPOSED — P2 UX gap"). |
| 17 | SCHEDULE → ATTENDANCE | ◐ | ✓ | **PARTIALLY SUPPORTED — by design** | V4 §31 records Schedule as `PARTIAL` (no recurrence/rooms engine). Attendance is `IMPLEMENTED` with Reception as the recording actor (ADR-032). The session picker's lack of temporal scoping is a separate defect — §13. |
| 18 | ASSESSMENT → PROGRESS | ✓ | ✓ | **SUPPORTED** | ADR-034; V4 §35 `IMPLEMENTED`. |
| 19 | PROMOTION / COMPLETION | ◐ | ◐ | **PARTIALLY SUPPORTED** | V4 §31 `PARTIAL`; RR-8 "Promotion as an independent operation" `PARTIAL`; level completion (BR-056) still open. **GOVERNANCE BLOCKED** for the completion invariant. |
| 20 | GUARDIAN PORTAL | ✗ | ✗ | **GOVERNANCE BLOCKED** | V4 §31 `FUTURE`; RR-19. Correctly absent. |

**Summary: 11 SUPPORTED · 7 PARTIALLY SUPPORTED · 1 WRONG · 1 GOVERNANCE BLOCKED · 0 MISSING.**

Of the 7 partial stages, **three (3, 7, 8) are partial only because of the proxy allowlist** — their backend and their UI both exist and are correct. Repairing one config file moves three journey stages from severed to working.

---

## 4. Reception Entry Scenarios

### Scenario A — a new student is enrolling now

**Expected:** Student identity → Academic choice → Group → Finance → Confirmation.

**Finding: this scenario is fully implemented and matches the expectation literally.** `/intake/new` (`RegistrationWizard.tsx`) renders the step header:

> `1. Student` · `2. Academic` · `3. Group` · `4. Finance` · `5. Confirmation`

`STEPS = ['Student', 'Academic', 'Group', 'Finance', 'Confirmation']` (`RegistrationWizard.tsx:~40`). Its call chain is a complete Scenario A: `POST /students` (`:182`) → `POST /enrollments` (`:203`) → `POST /enrollments/{id}/assign-group` (`:226`) → contract + optional payment (`:264–292`). It loads `/subjects`, `/programs`, `/curricula`, `/levels`, `/groups` at `:114–118` and renders Curriculum **correctly** because it applies no permission gate to it.

**Two defects inside an otherwise correct screen:**
1. It captures **no guardian information at all** (`grep -ci guardian` → **0**), while UX-01 §2 requires `guardian_name` and `guardian_phone` at step 1. A receptionist completing Scenario A therefore produces a student with no contactable adult.
2. It contains a **Finance step** that UX-01 §18 lists as `OUT OF SCOPE` and that §155 says the journey must not reach ("the UX-01 registration **ends at Group**"). This is scope excess, not a bug — recorded as a governance item in §20.

### Scenario B — a prospect / admission only, no enrollment yet

**Expected:** Applicant → Program/Level interest → Admission → Save/follow-up.

**Finding: fully implemented, including the Mini-CRM the owner's journey requires.** `/admissions/new` captures applicant + program/level/subject interest + free-text guardian pair; `AdmissionDetail` exposes follow-up queueing, contact scheduling, contact recording, notes, status history, placement scheduling and the management decision. `GET /admission-requests/follow-ups` answers the "one day at a time" queue.

**One defect:** the guardian **Search** control is present but its endpoint is unproxied → 404, and the screen offers no **Register** guardian action (which is correct per ADR-037 §18.6, and inconsistent with the two screens that do offer it — §6).

### 4.1 Both scenarios exist. The problem is that the entry points do not say which is which.

Neither scenario is missing. **The defect is labelling and adjacency**, and it produces exactly owner symptom (2): five affordances carry the label "New Registration", and one of them leads to the other scenario.

| Affordance | File:line | Label shown | Destination | Scenario reached |
|---|---|---|---|---|
| Sidebar | `Sidebar.tsx` | New Registration | `/intake/new` | **A** |
| Dashboard hero | `Dashboard.tsx:119` | New Registration | `/intake/new` | **A** |
| Dashboard card | `Dashboard.tsx:284` | New Registration | `/intake/new` | **A** |
| Reception Today | `ReceptionToday.tsx:191` | New Registration | `/intake/new` | **A** |
| Reception Today | `ReceptionToday.tsx:199` | New Registration | `/intake/new` | **A** |
| **Quick Actions** | **`QuickActions.tsx:20`** | **New Registration** | **`/admissions/new`** | **B — different workflow, creates no Student** |
| Quick Actions | `QuickActions.tsx:2x` | New Student | `/students/new` | neither (bare Student create) |

`ReceptionToday.tsx:363` self-documents its own routing and is coherent:
> "Every action above uses an existing route: New Registration → `/intake/new` · Find Student → `/students` · Today's Classes → `/schedule` · Payments → `/finance/accounts` · Attendance → `/attendance/workspace`. No new screens introduced."

**`/reception` is therefore the canonical operator hub, and `/intake/new` is the canonical Scenario A entry.** No document says so. That absence is the governance gap; the sixth row above is the implementation defect.

---

## 5. Student Creation Entry Point Audit

Investigated exactly as instructed, without assuming that "registration" means Student creation — and it does not: two of the seven surfaces below create no Student at all.

| Entry point | Route | Existing API | Purpose | Canonical? | Problem |
|---|---|---|---|---|---|
| Registration wizard | `/intake/new` → `RegistrationWizard` (`App.tsx:110`) | `POST /students` → `POST /enrollments` → `POST /enrollments/{id}/assign-group` → contract/payment | Full Scenario A: identity → academic → group → finance → confirm | **CANONICAL for Scenario A** (by evidence: 5 of 6 "New Registration" affordances target it; it is the only surface that completes the journey in one pass) | Captures **no guardian** (UX-01 §2 breach). Contains a Finance step UX-01 §18/§155 place out of scope. Shipped without the required **GO — EXECUTE — REGISTRATION UX-01**. |
| Student form | `/students/new` → `StudentForm` (`App.tsx:112`) | `POST /students` | Bare Student identity record | **REQUIRED / not canonical for the journey** — it is the only path that creates a Student for an existing admission applicant, and the only remedy for §9 | Renders **free-text guardian pair *and* a structured GuardianPicker with Search + Register in the same form** — this is owner symptom (3), verbatim. Its Search action 404s. |
| Enrollment form | `/students/:studentId/enroll` → `EnrollmentForm` (`App.tsx:115`) | `POST /enrollments` | Add an enrollment to an existing student | **CANONICAL for Scenario "existing student, another program"** (§18) | Creates no Student (correct). Omits Curricula from its permission gate entirely (`EnrollmentForm.tsx:71–79`) — a third, different rule for one resource (§8). |
| Admission form | `/admissions/new` → `AdmissionForm` (`App.tsx:142`) | `POST /admission-requests` | Scenario B prospect intake | **CANONICAL for Scenario B** | **Creates no Student** — yet `QuickActions.tsx:20` labels it "New Registration". Guardian Search 404s; no Register action (consistent with ADR-037 §18.6, inconsistent with the other two surfaces). |
| Admission → enroll | `/admissions/:admissionId/enroll` → `AdmissionEnroll` (`App.tsx:144`) | `POST /admission-requests/{id}/enroll` | Convert a confirmed applicant into an enrollment | **CANONICAL for conversion** | **Requires a Student that admission never created** → §9. Hides Curriculum via the nonexistent `curricula.view` (`:115`) → §8. |
| Student 360 → New Admission | `StudentDetail.tsx:141` | `/admissions/new?studentId={id}` | Start an admission for an existing student | **REQUIRED** | The **reverse link does not exist** — no admission screen offers "create the Student for this applicant". The asymmetry is the whole of §9. |
| Global "+ New" menu | topbar | — | Menu of the above | duplicate surface | Repeats the same label collision. |
| `+ New Enrollment` | `EnrollmentsList.tsx:128` | — | *intended* new enrollment | **ACCIDENTAL** | Points to `/students` — a **list**, not a form. `/enrollments/new` does not exist; if typed it silently renders the Dashboard via the `*` catch-all (`App.tsx:215`). |

**Classification summary:** 2 canonical journey entries (`/intake/new`, `/admissions/new`), 2 canonical continuations (`/students/:id/enroll`, `/admissions/:id/enroll`), 1 required utility (`/students/new`), 1 accidental (`+ New Enrollment` → `/students`), 1 duplicate (topbar menu). **None is legacy or diagnostic; none should be removed.** ACT-15 §16 Correction 5 records the wizard as "an addition, not a replacement", so the multiplicity is governance-acknowledged — but **no document states which entry point the operator should use**, and that is the unresolved product question behind owner symptom (2).

---

## 6. Guardian Model Audit

### 6.1 Classification

**The guardian model is D — MIXED / INCONSISTENT AT THE SURFACE, over a fully-present A underneath.**

This needs stating precisely, because "D" alone would misrepresent the product. Two channels coexist **by ratified design**, and the mixing the owner saw is a *presentation* failure, not a data-model failure:

| Channel | What it is | Ratified by | Live state |
|---|---|---|---|
| **Structured (A — authoritative reusable model)** | `Guardian` entity + `StudentGuardian` link aggregate carrying a `GuardianRelationship` kind; guardian 1..N students **and** student 1..N guardians | ADR-037 §18 rulings 1–2; ACT-26 migration `act26_guardian_identity_and_link`; ACT-27 search & reuse (`AdmissionGuardianReference`) | **IMPLEMENTED AND POPULATED.** `student_guardians` = 6 links; Kamel Haddad → 4 students. V4 §35: "Guardian + link table · 1..N both ways · **IMPLEMENTED** · backend ✓ API ✓ DB ✓ frontend ✓ RBAC ✓ tests ✓" |
| **Free-text (C)** | `students.guardian_name`, `students.guardian_phone` | **The ratified MAS import target** — `EDUNOVA_MAS_REGISTRATION_UX_01_E2E_VERIFICATION_REPORT.md` maps workbook *Parent Name → `Student.guardian_name`* and *Parent Phone → `Student.guardian_phone`*, both DIRECT, both "OK" | **IMPLEMENTED AND IN USE.** Not vestigial — deleting it would break the ratified import. |

So the answer to "is this A, B, C or D" is: **A exists in full; C exists deliberately; the composite is D**, and the inconsistency is confined to three UI surfaces that expose three different capability sets over the same model.

### 6.2 The three surfaces — owner symptom (3) reproduced verbatim

| Surface | Free-text pair | Search | Register | Link | Unlink | Consistent with ADR-037 §18.6? |
|---|---|---|---|---|---|---|
| `/students/new` (`StudentForm`) | **YES** — fields labelled `Guardian name (free text)` / `Guardian phone (free text)` | YES (404s) | **YES** | — | — | **No** — offers Register |
| Student 360 › Guardians tab | no | YES (404s) | **YES** | YES | YES | **No** — offers Register |
| `/admissions/new` (`AdmissionForm`) | **YES** | YES (404s) | **no** | — | — | **Yes** |

`/students/new` renders `Guardian name (free text)` and `Guardian phone (free text)` **immediately above** a structured GuardianPicker offering "Search guardians" and "Register a new guardian". That single screen is owner symptom (3) in full — free-text and structured search/registration in the same workflow.

### 6.3 There are zero guardian permission codes — and that is deliberate

The live 92-code catalog contains **no `guardian.*` or `guardians.*` family at all.** This is ratified, not an omission: Master Scenarios §12 Correction 1 states "**No `guardians.*` family exists: ACT-26 and ACT-27 added zero permission codes, as ADR-037 §18.9 required.**" Guardian operations ride on `students.*`.

**Consequence to record:** the guardian capability cannot be delegated to, or withheld from, any role independently of student access. A receptionist who may view students may also link and unlink guardians. That is a product consequence of a ratified decision, not a defect — but it is the reason RBAC can play no part in fixing §12.

### 6.4 Governance-blocked item

**CONFLICT-G1 (V4 §33).** Source A `@1964454` `BR-003 One guardian must be Primary` and `BR-004 Guardian phone must be unique per school` are **SUPERSEDED** by ADR-037 §18 / OD-3: "no `is_primary`, no `family_id`, nothing ranks the links of one student." V4 records the consequence as "**UI cannot assume a lead guardian**". The Student 360 header strip's single `GUARDIAN` field (§10) is exactly the UI assuming a lead guardian. **Not repaired here; not repairable without reopening OD-3.**

---

## 7. Subject → Program Reconciliation

Ten questions, answered from evidence.

**1. Does the owner's expected model appear in an authoritative source?** **Yes, twice, explicitly.** Source A:69,982 is the owner's own request — "من الافضل ننسئ جزء خاص بالمواد المدرسة eng fr mat …" ("better to create a dedicated part for the taught subjects eng, fr, math…"). Source A:69,987–70,012 answers with the hierarchy `School → Subjects (English, French, Mathematics, Physics, Arabic) → Programs (English Kids, English Adults, French Kids, French Adults) → Levels → Groups → Students`. Source A:101,323–101,341 restates it with the school's real data and draws the cardinality:
```
English                          French
    ├── Family & Friends             ├── Les Loustics
    ├── Beehive                      ├── Edito
    ├── English File
```
> "هنا واضح أن: Subject = English · Program = Family & Friends — إذن العلاقة صحيحة: `Subject 1 ---- * Program`"

**2. Was it ever stated as a business rule?** **Yes.** Source A:96,050–96,056, under an explicit `## Business Rules` heading: "Subjects cannot be deleted if they have Programs." / "**Programs always belong to one Subject.**" Source A:96,033–96,046 draws the chain `Subjects ↓ Programs ↓ Levels ↓ Groups`.

**3. Then why is it not in the schema?** **Because it was explicitly deferred, in the same document, by a recorded decision.** Source A:101,372–101,386:
> "# لذلك قراري كـ Tech Lead — **لن نضيف `Subject` إلى `Program` الآن.** سنبقي: `School │ Program` حتى ننتهي من الـ MVP. ثم في **v2** نقوم بإضافة Subject وربط البيانات بمهاجرات (Migration) مدروسة."
> *("My decision as Tech Lead: we will NOT add Subject to Program now. We keep School → Program until the MVP is done. Then in **v2** we add Subject and link the data with carefully-designed migrations.")*

The stated reason was blast radius: "فسنحتاج إلى تعديل: Program · Class · Enrollment · API · Schemas · Alembic — كلها دفعة واحدة."

**4. Was the v2 deferral ever lifted?** **No.** No ADR, ratification, GO — EXECUTE act or verification report resumes it. It is absent even from Product Truth V4 §34's Forgotten-Requirements Register — RR-1 through RR-25 do not include it. **The register designed to catch exactly this kind of dropped requirement missed it.**

**5. Does `programs.subject_id` exist today?** **No.** `grep -rn "subject_id" backend/app/domains/ backend/app/infrastructure/persistence/ | grep -i program` returns **nothing**. Confirmed live: `programs` has `code`, `name`, `is_active`, tenant/audit columns — no subject reference.

**6. Does `subject_id` exist anywhere else?** **Yes — on admissions.** `admission_requests.subject_id` exists and is populated on **9 of 10** live rows. This is UX-01 D1, whose own ratification says at §185 "Do **NOT** implement D1". So Subject already participates in the journey at the admission step while remaining unrepresented at the Program step. That asymmetry is the drift.

**7. Do the current data actually observe the intended hierarchy?** **Yes — as data, declared by an executed act.** `backend/scripts/seed_mas_academic_reference.py` (a **GO — EXECUTE**, 2026-08-20) opens by declaring the architecture:
> "under the tenant-owned architecture (**Subject -> Program -> Curriculum -> Level -> Book Package -> Books**)"

and then states the mapping:
> "Five canonical MAS Programs… **English → Family and Friends, Beehive** · **Français → Les Loustics, Imagine, Édito**"

**8. So is the frontend map an invention?** **No — it is a faithful transcription of that act.** `AcademicCatalog.tsx:17–32`:
```ts
const SUBJECT_OF_PROGRAM: Record<string,'EN'|'FR'> = {
  'Family and Friends':'EN', Beehive:'EN',
  'Les Loustics':'FR', Imagine:'FR', Edito:'FR', 'Édito':'FR',
}
```
Those are exactly the five programs and exactly the two subject tokens of the executed act. The frontend is standing in for a relationship the database does not carry.

**9. What breaks because the relationship is not persisted?** `AcademicCatalog.tsx:118–121` silently drops any program absent from the map:
```ts
const activePrograms = useMemo(
  () => (programs ?? []).filter((p) => p.is_active && SUBJECT_OF_PROGRAM[p.name]), [programs])
```
Live consequence: **`PRG-PL1 · English Placement Track` is ACTIVE, carries a live enrollment (Nour Haddad), and is invisible in the Academic Catalog** because it post-dates the seed act. Any future program is invisible until someone edits TypeScript. Additionally, the ratified MAS importer requires *both* Program and Subject to resolve for a row to become `READY` (MAS Reference Ratification §87) — a correlation the schema cannot express or enforce.

**10. Verdict.**

> ### IMPLEMENTATION GAP — compounded by an unlifted governance deferral.
>
> **Not** "current design is valid": an authoritative business rule ("Programs always belong to one Subject"), an owner request, and an executed seed act all assert `Subject → Program`, and the schema does not carry it.
> **Not** a pure governance conflict either: no document disagrees that the hierarchy is correct. The only governance defect is that the "v2" deferral of Source A:101,374 was never revisited and never registered as outstanding.
> **The frontend hard-coded map is the drift** — an unratified substitute for a missing schema relationship, which silently hides active, in-use programs.
>
> Per PA-01 §1 and §8, **no relationship was added and no fix was designed.** Lifting the deferral is an owner decision (§20 category C/D).

---

## 8. Academic Hierarchy Audit

### 8.1 The documented hierarchy

`Subject → Program → Curriculum → Level → (Scope) → Group`, per `seed_mas_academic_reference.py:4–5` ("Subject -> Program -> Curriculum -> Level -> Book Package -> Books"), Master Matrix §4 ("**Program owns one or more Levels** — BR-061, certified PASS"), and UX-01 §5 (strict cascade, "Level↔Program consistency **via Curriculum**").

### 8.2 The live hierarchy (read-only `SELECT`, 2026-09-04)

**Subjects — 3**

| code | name | active |
|---|---|---|
| `Eng` | ENGLISH | ✓ |
| `01` | francais | ✓ |
| `MATH` | Mathematics | **✗ deactivated** |

**Programs — 9, of which 5 are the canonical MAS set and 4 are deliberately deactivated legacy**

| code | name | active | status |
|---|---|---|---|
| `Family and Friends` | Family and Friends | ✓ | canonical MAS (English) |
| `Beehive` | Beehive | ✓ | canonical MAS (English) |
| `Les Loustics` | Les Loustics | ✓ | canonical MAS (Français) |
| `Imagine` | Imagine | ✓ | canonical MAS (Français) |
| `Edito` | Edito | ✓ | canonical MAS (Français) |
| `PRG-PL1` | English Placement Track | ✓ | **active, in use, NOT in the frontend map** → invisible in Academic Catalog (§7 q9) |
| `eng` | ENGLISH | ✗ | legacy "ENGLISH catch-all", deactivated by the seed act, never deleted |
| `PRG-B1` | Beginner Track | ✗ | legacy, deactivated, never deleted |
| `Grammar Friends` | Grammar Friends | ✗ | **"incorrectly modeled independent … Program"**, soft-deactivated by `seed_mas_grammar_friends_reclassification.py` |

**Curricula — 10**: `FNF` (Family and Friends) · `BH` (Beehive) · `GF` (Grammar Friends) · `CUR-B1`, `DEFAULT` (PRG-B1) · `CUR-PL1 · Cambridge Pathway` (PRG-PL1) · `DEFAULT` ×4 (Edito, eng, Imagine, Les Loustics). **56 levels across those 10 curricula.**

### 8.3 Owner symptom (4) — the exact mechanism

The `/groups` **Program** filter renders `eng · ENGLISH` and `Grammar Friends · Grammar Friends`. Both are rows the authorized acts **deliberately deactivated and deliberately preserved**:

- `seed_mas_academic_reference.py:18–20`: "Legacy programs `eng` … and `PRG-B1` … are REFERENCED by historical groups/enrollments/admissions → **deactivated (hidden), never deleted**."
- `seed_mas_grammar_friends_reclassification.py:6–11`: "Grammar Friends 1-6 are GRAMMAR_BOOK *resources* … **NOT an independent Program/Curriculum/Levels/pathway** … Soft-deactivates the incorrectly modeled independent Grammar Friends Program / Curriculum / Levels."

**So the data is correct and the acts did their job. The defect is that the `/groups` filter pickers do not filter on `is_active`**, so rows that governance hid are shown to the operator as if they were choices. `AcademicCatalog.tsx` *does* filter `is_active` — which is why the owner sees "Grammar Friends" as a program in one screen and not in another.

**Classification: FRONTEND AFFORDANCE BUG (missing `is_active` filter in selector components).** The same mechanism exposes the deactivated `MATH · Mathematics` subject, which Master Matrix §4 records as "NOT found in any authoritative project document … Classified **OPEN** (conversation memory only)".

### 8.4 Duplicate, indistinguishable level labels — systemic

`/groups`' Level filter lists `L1 · Level 1` **six times**, `L2 · Level 2` five times, `L3` five, `L4` five, interleaved with CEFR `A1…C1`. 56 levels are rendered as bare `code · name` with no curriculum or program qualifier. The application already owns the correct idiom — `/schedule` renders `ENGLISH / English Placement Track · L1` — and simply does not apply it in the pickers.

The **underlying** mixed taxonomy (numeric `Level 1–5` alongside CEFR `A1/A2/B1/B2`) is a **documented UNRESOLVED** item: the E2E MAS report flags "Level 1–5 **and** CEFR A1/A2/B1/B2 (mixed taxonomy)" as unresolved, and the seed act deliberately refuses to bridge them ("no CEFR<->numeric equivalence, no Government-Year inference"). **Only the unqualified rendering is drift; the taxonomy itself must not be touched.**

### 8.5 Why Curriculum is hidden on the Enrollment screen — root cause, proven twice

**Root cause: a frontend permission string that does not exist.**

`AdmissionEnroll.tsx:115`
```ts
const canViewCurricula = has('curricula.view')
```

The live permission catalog contains exactly **four** curriculum codes, and every one is **singular**:
`curriculum.view` · `curriculum.create` · `curriculum.update` · `curriculum.delete`.

**`curricula.view` exists in no role and on no backend route.** Every other academic family is plural (`programs.*`, `levels.*`, `subjects.*`, `classes.*`) — Curriculum is the sole singular family, and this screen guessed plural. `super_admin`'s effective set is 92 codes and **includes `curriculum.view`**. The gate therefore never opens, for anyone, ever.

**The decisive control that eliminates every other hypothesis.** Two screens, one application, one user, one session, one dataset, opposite outcomes:

| Screen | Gate on Curriculum | Fetches `/curricula`? | Renders? |
|---|---|---|---|
| `RegistrationWizard.tsx:116` | **none** — the screen's only gate is `students.create` (`:76`) | **Yes** → 200 | **Yes, correctly** |
| `AdmissionEnroll.tsx:115` | `has('curricula.view')` | **No** — the gate short-circuits the fetch to `noop()` | **No** → renders `CURRICULUM — name hidden without permission to view curricula and levels` |
| `EnrollmentForm.tsx:71–79` | **omits curricula from its gate entirely** | Yes | Yes |

Three surfaces, three different rules, one resource.

**Therefore, of the seven hypotheses the mandate lists:**

| Hypothesis | Verdict | Why eliminated |
|---|---|---|
| Correct RBAC behaviour | **NO** | The user holds `curriculum.view`; a sibling screen shows the data with no gate at all. |
| Stale permission enumeration | **NO** — *this is the closest, but inaccurate* | The backend enumeration is not stale; it is singular and always was. The **frontend literal** is wrong. |
| **Frontend gate bug** | **YES — CONFIRMED ROOT CAUSE** | One wrong string literal at `AdmissionEnroll.tsx:115`. |
| Missing data | **NO** | 10 curricula live; `RegistrationWizard` renders them. |
| Wrong tenant | **NO** | Active tenant verified `a3ac8595-…`; same tenant serves the working screen. |
| Inconsistent seed | **NO** | Seed grants `curriculum.view` to super_admin; verified in the live catalog. |
| Product design issue | **NO** | UX-01 §5 requires Curriculum to be visible in this cascade. |

**Two aggravating consequences, both worth recording:**
1. `AdmissionEnroll.tsx:788` builds the message from `permissionRequiredNote(['curricula.view','levels.view'])`, so the operator is told **levels** are also hidden — they are not; they render correctly. The message misdirects diagnosis.
2. This breaks a **RATIFIED** requirement, not a cosmetic one: UX-01 §5 mandates "Level↔Program consistency **via Curriculum**". With Curriculum invisible, the operator cannot see the entity that guarantees the correctness of the level they are choosing. That is owner symptom (5) — the hierarchy appears "permission-dependent" — and it is a lie told by one string literal.

---

## 9. Enrollment Causal Trace

**The question:** why can the operator reach "Enroll student" from a confirmed admission, yet searching for that applicant finds no student?

**The exact causal chain — no guessing, each link verified:**

```
1. Receptionist creates an admission request for "kechida abdessamed".
   → POST /admission-requests  → 201.  Row created in admission_requests.
   → This row is an APPLICANT. It is NOT a Student. No students row is written.

2. Management confirms it.
   → POST /admission-requests/{id}/confirm → 200. status = CONFIRMED.
   → Still no students row. admission_requests.student_id IS NULL.

3. No subscriber exists to materialise a Student from a confirmed admission.
   → ADR-033 §4 / E-1: admission never materialises a Student or an Enrollment.
   → Master Scenarios A6 records the auto-create subscriber as MISSING.
   → Verified live: admission_requests.student_id IS NULL for this row, and no
     students row bears that name.

4. The operator opens /admissions/{id}/enroll. The screen renders and the
   "Enroll student" affordance is enabled, because the screen's precondition is
   status = CONFIRMED — not "a Student exists".

5. The student search runs against the students table only.
   → Live result, verbatim: "No student matched. All 23 students were scanned."
   → The applicant is not among them because step 3 never created them.

6. The operator is now stuck with no in-screen remedy. The only way forward is
   to leave, create the Student at /students/new, and come back — and nothing
   on the screen says so.
```

**Classification (from the mandate's list): TWO findings, on two different live rows.**

| Row | Condition | Classification |
|---|---|---|
| `kechida abdessamed` (`884ea9de-…`, `CONFIRMED`) | `admission_requests.student_id IS NULL` **and** no matching `students` row | **The student genuinely does not exist** + **workflow design problem** (the screen offers an action whose precondition it does not enforce and cannot satisfy) |
| `BELHOCINE Abderrazaq` | a `students` row **does** exist, but `admission_requests.student_id IS NULL` | **Applicant–student identity not linked** |

Both classifications hold; they are not alternatives. **Ruled out by evidence:** search mismatch (the search reported scanning all 23 students, and 23 is far below the 500-row cap in `studentSearch.ts`, so its known staleness is a latent aggravator, not the current cause) · wrong tenant (verified `a3ac8595-…`, the same tenant holds all 23 students) · missing projection (the read model returns all 23 correctly) · API limitation (`GET /students` answers 200 with the full set).

**The product already knows about this.** Student 360's own Admission tab renders the copy: *"This student was registered directly, or their request is recorded under a different student."* The gap was anticipated in prose and never closed in the workflow.

**Documented expectation:** the canonical journey (§3) requires `CONFIRMATION → ENROLLMENT REQUEST → ENROLLMENT`. Product Truth V4 §3:98 records "Management Decision → Confirmation → Enrollment Request" as `IMPLEMENTED`, with the enrollment "requested via event `enrollment_requested`". **The event exists; the subscriber that would create the Student does not.** That is the single missing piece, and it is the only *product* gap in the entire admission→enrollment path.

**Not repaired. Adding the subscriber, or adding an inline "create this Student" action, is new behaviour and requires authorization (§20 category C).**

---

## 10. Student 360 Audit

Assessed against the documented target. **Note on the target itself:** the Operational UX Blueprint §3 J4 lists the Student 360 sections as identity + enrollments + attendance + group links + admission + assessment + finance + books — **Guardian is not listed anywhere in the documented target.** The implementation therefore *exceeds* its specification on the very facet the owner found missing.

| Facet | Documented target | Runtime observation | Status |
|---|---|---|---|
| **Identity** | J4 | Header strip + identity fields render correctly | **SUPPORTED** |
| **Enrollment** | J4 | Enrollments render with program/level/status | **SUPPORTED** |
| **Groups** | J4 | Group links render | **SUPPORTED** |
| **Guardian** | **not in J4** | **Tab fully built and working**: renders the linked guardian `Kamel Haddad · 0550100001 / Father / Unlink`, a GuardianPicker, and a derived **Siblings** list (`Demo Student Two · STU-DEMO2`, `Demo Student One · STU-DEMO1`, `Yacine Haddad · STU-DEMO-PL1`). Served by `GET /students/{id}/guardians` → **200** and `GET /students/{id}/siblings` → **200**. **But** the header strip shows `GUARDIAN —` and `GUARDIAN PHONE —` for that same student, and in-tab search 404s. | **PARTIAL — exceeds target in the tab, WRONG in the header** |
| **Attendance** | J4 | Renders; records `excused` against a **future** session dated 9/7/2026 for Nour Haddad | **PARTIAL** (data/temporal issue — §13) |
| **Finance** | J4 | Renders | **SUPPORTED** |
| **Assessments** | J4 | Renders | **SUPPORTED** |
| **Certificates** | ADR-045 T4 | Renders `Request failed (404)` **and** `No certificates for this student` **simultaneously** | **WRONG** (unproxied `/certificates` — §11) |

### 10.1 Owner symptom (8) — the precise mechanism

**"Student 360 does not clearly expose Guardian information."** The guardian data is there, linked, and reachable. The header strip reads **only the free-text channel** (`students.guardian_name` / `guardian_phone`), which is empty for a student whose guardian is captured **structurally**. The operator sees `GUARDIAN —` and concludes the information is absent.

**This is a false negative caused by the dual-channel model of §6**, and it is aggravated by CONFLICT-G1: because OD-3 forbids `is_primary`, there is no defensible way for a single-value header field to choose *which* of a student's N guardians to display. **The header field's existence presupposes the ranking that governance removed.** Repairing the display therefore touches a governance-blocked decision and is out of scope here (§20 category B/C).

---

## 11. Reports 404 Trace

### 11.1 The shared root cause (applies to §11, §12 and to journey stages 7–8)

`frontend/vite.config.ts` defines the dev proxy as an **allowlist of exactly 21 prefixes**:

```
/api  /students  /groups  /enrollments  /lessons  /sessions  /attendance
/subjects  /programs  /curricula  /levels  /scopes  /book-source-books
/book-products  /book-packages  /teachers  /academic-years  /classes
/admission-requests  /assessments  /finance
```

Every entry carries the same fallback:
```ts
bypass: (req) => (req.headers.accept?.includes('text/html') ? '/index.html' : undefined)
```

`frontend/src/api/client.ts` always sends `Accept: application/json`. A request to a path outside the 21 prefixes therefore matches no proxy rule, does not qualify for the HTML fallback, and is answered **by Vite itself** with `404` and `Content-Length: 0`. It never reaches `127.0.0.1:8000`.

**Nine real backend route families are missing from the allowlist:**

| Missing prefix | Live backend router | Consequence |
|---|---|---|
| `/reports` | `app/api/v1/reports.py` | Reports screen dead (§11) |
| `/guardians` | guardian router | Guardian search + registration dead (§12) |
| `/documents` | `documents.py` | Documents screen dead |
| `/certificates` | `certificates.py` | Certificates screen + Student 360 tab dead |
| `/receipts` | `receipts.py` | Receipts screen dead |
| `/templates` | `templates.py` | Templates screen dead **and** Receipt-configuration dropdown dead |
| `/operational-forms` | reports/forms router | Operational Forms dead (4 routes, no nav link) |
| `/placement-tests/{id}/result` | `admission.py` | **Canonical journey stage 7 severed** |
| `/placement-results/{id}/level-overrides` | `admission.py` | **Canonical journey stage 8 severed** |

Six of the nine are precisely the **ADR-045 Document & Report Engine** families (T1 templates, T2 reports + operational forms, T3 documents, T4 certificates, T5 receipts). **The engine shipped in full; its entire delivery surface was never added to the proxy.** Product Truth V4 §35 records it as `IMPLEMENTED` with frontend ✓ — the frontend code is indeed there and correct; only the dev-server plumbing is missing.

**Scope of the resulting damage — the complete failed-request ledger for the entire runtime sweep is 27 entries, and every single one is an unproxied path:**
`/reports` ×2 · `/guardians?q=` ×2 (from two different screens) · `/placement-tests/{id}/result` ×2 · `/certificates` + `/certificates/config` + `/certificates/policies` ×7 · `/templates` ×6 · `/documents` ×2 · `/receipts` + `/receipts/config` ×4.

**Zero 500s. Zero backend errors. Not one failure originates in the backend.** The backend access log contains **zero** `/reports` and **zero** `/guardians` entries — direct proof the requests never arrived.

**The whole PAPER navigation section is dead — 5 of 5 screens:** `/templates` "Request failed (404)" · `/documents` "Request failed (404)" · `/certificates` hangs forever on "Loading certificates…" · `/receipts` hangs forever on "Loading receipts…" · `/reports` 404.

**Production exposure is NOT ESTABLISHED BY CURRENT EVIDENCE.** No nginx or reverse-proxy configuration exists anywhere in the repository (confirmed by repo-wide search, and corroborated by ADR-045 §1: "**no Redis, no nginx, no object storage**"). Whether production shares this defect cannot be determined from this repository and must not be assumed either way.

### 11.2 Reports — the mandated nine-element chain

| Element | Value |
|---|---|
| **UI ACTION** | Click "Reports" in the PAPER navigation section |
| **FRONTEND ROUTE** | `/reports` → `ConfigList category="reports"` (`App.tsx:191–198`) |
| **HTTP REQUEST** | `GET http://localhost:5173/reports` · `Accept: application/json` · `Authorization: Bearer …` |
| **BACKEND ROUTE** | `GET /reports` (`app/api/v1/reports.py`) — **never reached** |
| **HTTP STATUS** | **404** — emitted by the Vite dev server, not by FastAPI |
| **RESPONSE** | empty body, `Content-Length: 0` |
| **ROOT CAUSE** | `vite.config.ts` proxy allowlist contains no `/reports` entry; the `bypass` HTML fallback declines a JSON `Accept` header, so Vite serves its own 404 |
| **DOCUMENTED EXPECTATION** | `GET /reports` exists in the live OpenAPI (170 paths) and answers **401** when called unauthenticated — proving the route is live · `report_definitions` holds **2** rows · the live catalog grants `report.view/create/update/generate/export` to super_admin · ADR-045 §7 (phase T2) authorizes Reports + Operational Forms · Product Truth V4 §35 records the engine as `IMPLEMENTED` |
| **CLASSIFICATION** | **ROUTING BUG — dev-server proxy configuration.** Explicitly **NOT** "missing capability" and **NOT** "unauthorized feature": the Blueprint §4:102 line ("Reports … NOT modules — NEW CAPABILITY / GOVERNANCE REQUIRED, zero backend endpoints") and Master Matrix §8.4 are both **HISTORICAL**, superseded by ADR-045 and by the five live `report.*` permission codes (conflict K-2). |

---

## 12. Guardian 404 Trace

| Element | Value |
|---|---|
| **UI ACTION** | Type a surname into "Search guardians" (reproduced on both `/students/new` and Student 360 › Guardians) |
| **FRONTEND ROUTE** | `/students/new` (`StudentForm`) and `/students/:id` › Guardians tab — both via `GuardianPicker.tsx` |
| **HTTP REQUEST** | `GET http://localhost:5173/guardians?q=Haddad&limit=50` · `Accept: application/json` |
| **BACKEND ROUTE** | `GET /guardians` — **never reached** |
| **HTTP STATUS** | **404** — emitted by Vite |
| **RESPONSE** | empty body, `Content-Length: 0` |
| **ROOT CAUSE** | Identical to §11: no `/guardians` entry in the 21-prefix allowlist. **Proven by asymmetry:** `GET /students/{id}/guardians` returns **200** and `GET /students/{id}/siblings` returns **200**, because both are nested under the proxied `/students` prefix. The guardian model is fully alive for reading and derivation; it is dead **only at its top-level search/registration entry surface.** |
| **DOCUMENTED EXPECTATION** | ACT-26/ACT-27 shipped guardian identity, search and reuse (`AdmissionGuardianReference`); ADR-037 §18 ratified the link aggregate; Product Truth V4 §35 records "Guardian + link table · 1..N both ways · **IMPLEMENTED**"; live data confirms `student_guardians` = 6 links and Kamel Haddad → 4 students |
| **CLASSIFICATION** | **ROUTING BUG — dev-server proxy configuration.** Same defect, same file, same line-class as Reports. |

**Aggravating factor — the error copy misdiagnoses itself.** The UI renders: *"The guardian search could not be completed because a record it refers to was not found. Reload the page… Request failed (404)."* That message tells the operator a **record** is missing when the **route** is missing, and prescribes a page reload — which, given §19 finding P1-2 (no token refresh, in-memory-only token), **logs the operator out and discards any in-progress registration.** The error text actively worsens the outcome.

**Journey consequence:** this single 404 blocks the canonical journey's stage 3 (Guardian/Family context reuse) and makes §17 — "an existing guardian returns with a second child" — impossible to complete through the UI, even though every piece of data and logic it needs is present and working.

---

## 13. Attendance Runtime Trace

| Element | Value |
|---|---|
| **UI ACTION** | Open the session selector on `/attendance/workspace` |
| **FRONTEND ROUTE** | `/attendance/workspace` → `AttendanceWorkspace` |
| **HTTP REQUEST** | `GET /api/v1/sessions?limit=100` (`AttendanceWorkspace.tsx:141`) — resolved to `/sessions`, **proxied**, succeeds |
| **BACKEND ROUTE** | `GET /sessions` |
| **HTTP STATUS** | **200** |
| **RESPONSE** | All six seeded sessions, unfiltered |
| **ROOT CAUSE** | `AttendanceWorkspace.tsx:141` passes **only** `limit=100` — **no date filter, no week window, no "today" default.** The picker therefore offers every session that exists, in either direction in time. |
| **DOCUMENTED EXPECTATION** | Attendance is a *daily operational* surface with Reception as the recording actor (ADR-032 / Attendance Actor decision). Blueprint §10 already records U3 as a **P1** gap ("attendance selector id-only"). Nothing in the product design calls for exposing arbitrary historical or future sessions in a daily workflow. |
| **CLASSIFICATION** | **FRONTEND AFFORDANCE BUG — missing temporal scoping.** Not a data defect; not a seed defect. |

**Live picker contents (system date 2026-09-04):**

| Session | Note |
|---|---|
| Mon 07 Sept 2026 | **future** |
| Thu 03 Sept 2026 | recent past |
| Tue 01 Sept 2026 | recent past |
| Sat 29 Aug 2026 | past |
| **Tue 18 Aug 2026 · 13:00–14:30 · R2** | **the session the owner reported — owner symptom (9), reproduced exactly** |
| Sat 15 Aug 2026 | past |

**Corroborating oddity, recorded not repaired:** Nour Haddad's Attendance tab already holds an `excused` record against the **future** 9/7/2026 session. Per PA-01 §14 the seed data was not modified and no write was performed. Whether pre-recording attendance against a future session should be prevented is a **policy question** — Master Matrix §7 lists "Attendance late/absence/excused thresholds and 'justified absence' definition" as `NOT ratified`, so no rule exists to violate. **Flagged for the owner; no rule invented.**

---

## 14. Runtime Screen Map

Every row was opened in the real browser, authenticated as `super_admin`, on the verified tenant. "Console" and "Network" columns report what was actually observed. React StrictMode double-fires effects in dev, so each request appears twice in the network log; counts below are de-duplicated.

| # | Screen | Route | Renders? | Failed requests | Observed defect |
|---|---|---|---|---|---|
| 1 | Login | `/login` | ✓ | none | — |
| 2 | Dashboard | `/dashboard` | ✓ | none | Two "New Registration" affordances (`:119`, `:284`) — consistent with each other, inconsistent with QuickActions |
| 3 | Reception Today | `/reception` | ✓ | none | **Canonical hub, coherent and self-documenting** (`:363`) |
| 4 | Registration wizard | `/intake/new` | ✓ | none | No guardian capture at all; Finance step out of UX-01 scope; **Curriculum renders correctly (the control proving §8.5)** |
| 5 | Students list | `/students` | ✓ | none | Search input misleading — backend ignores `search` (Blueprint U4, P1, already documented) |
| 6 | Student form | `/students/new` | ✓ | `/guardians?q=` **404** | **Free-text guardian pair directly above a structured picker — owner symptom (3) verbatim** |
| 7 | Student 360 | `/students/:id` | ✓ | `/certificates` **404** | Header `GUARDIAN —` while the Guardians tab shows a linked guardian + 3 siblings; Certificates tab shows "Request failed (404)" **and** "No certificates" together |
| 8 | Enrollment form | `/students/:id/enroll` | ✓ | none | Omits curricula from its permission gate entirely (third distinct rule) |
| 9 | Enrollments list | `/enrollments` | ✓ | none | Raw enum leakage: `waiting_placement`, `waiting_payment` shown beside humanised `Paused`/`Pending`/`Active`. Test debris visible: `Test EnrollAudit`, two `Lifecycle Group` rows. `+ New Enrollment` → `/students` (a list). No assign/transfer-group actions. |
| 10 | Admissions list | `/admissions` | ✓ | none | — |
| 11 | Admission form | `/admissions/new` | ✓ | `/guardians?q=` **404** | Guardian Search present, Register absent (inconsistent with 2 other surfaces) |
| 12 | Admission detail | `/admissions/:id` | ✓ | `/placement-tests/{id}/result` **404** | Full Mini-CRM works (follow-up, contact, notes, decision). **Placement result cannot be recorded.** Level labels unqualified. |
| 13 | Admission → enroll | `/admissions/:id/enroll` | ✓ | none | **`CURRICULUM — name hidden without permission…`** (§8.5). Student search: "No student matched. All 23 students were scanned" (§9). |
| 14 | Groups | `/groups` | ✓ | none | Program filter exposes deactivated `eng · ENGLISH` and `Grammar Friends · Grammar Friends` (owner symptom 4). Level filter: `L1 · Level 1` ×6, `L2` ×5, `L3` ×5, `L4` ×5 + CEFR, all unqualified. |
| 15 | Academic catalog | `/academics/catalog` | ✓ | none | Silently drops `PRG-PL1 · English Placement Track` — **active and carrying a live enrollment** — because it is absent from the hard-coded map (§7) |
| 16 | Schedule | `/schedule` | ✓ | none | **Renders the correct qualified idiom** `ENGLISH / English Placement Track · L1` — proof the app owns the pattern the pickers omit |
| 17 | Attendance workspace | `/attendance/workspace` | ✓ | none | Session picker offers all 6 sessions incl. a future one and Tue 18 Aug (§13) |
| 18 | Finance accounts | `/finance/accounts` | ✓ | none | Student name renders `—` on **3 of 4** rows |
| 19 | Finance contracts | `/finance/contracts` | ✓ | none | Student column renders `Contract — 9/3/2026` instead of a student name; only "Demo Student One" resolves |
| 20 | **Reports** | `/reports` | ✗ | `/reports` **404** | Dead (§11) |
| 21 | Templates | `/templates` | ✗ | `/templates` **404** | Dead |
| 22 | Documents | `/documents` | ✗ | `/documents` **404** | Dead |
| 23 | Certificates | `/certificates` | ✗ | `/certificates`, `/certificates/config`, `/certificates/policies` **404** | Hangs forever on "Loading certificates…" |
| 24 | Receipts | `/receipts` | ✗ | `/receipts`, `/receipts/config`, `/templates` **404** | Hangs forever on "Loading receipts…" |
| 25 | Operational forms | `/operational-forms` (4 routes) | ✗ | `/operational-forms` **404** | Dead **and** unreachable — no nav link, URL-only |
| 26 | Certificate eligibility | `/certificates/eligibility` | ✗ | **404** | Unreachable — no nav link, URL-only |
| 27 | Identity · Permissions | `/identity/permissions` | ✓ | none | Used to verify tenant `a3ac8595-…` and the 92-code effective set |
| 28 | Unknown route | e.g. `/enrollments/new` | ✓ (wrongly) | none | Silently renders the Dashboard via `<Route path="*">` (`App.tsx:215`) — no not-found screen, so typos and stale links look like success |

**Console observations:** no uncaught exceptions on any screen. The only console output was React StrictMode double-invocation notices and the fetch failures already tabulated. **No frontend crash occurred anywhere in the sweep.**

**Network summary:** 27 failed requests, **100% unproxied paths, 0 backend-origin failures, 0 5xx.**

---

## 15. Product Drift Matrix

Colour is assigned on **runtime product acceptance**, not on test results. Per the mandate, nothing is GREEN merely because tests pass — the frontend suite is green (43 files / 428 tests at ACT-27) while five screens are entirely dead in the browser.

| Area | Documented | Backend | Frontend code | **Browser runtime** | Colour |
|---|---|---|---|---|---|
| Identity / Auth / RBAC | ✓ | ✓ | ✓ | works, but **session dies at 30 min with no recovery** | **AMBER** |
| Admission pipeline (9 states + Mini-CRM) | ✓ V4 §3 | ✓ | ✓ | works | **GREEN** |
| Placement test scheduling | ✓ V4 §3 `PARTIAL` | ✓ | ✓ | works | **AMBER** (thresholds `NOT_DEFINED` — governance) |
| **Placement result / level override** | ✓ | ✓ | ✓ | **404 — dead** | **RED** |
| **Guardian search / registration** | ✓ V4 §35 | ✓ | ✓ | **404 — dead** | **RED** |
| Guardian link / unlink / siblings | ✓ | ✓ | ✓ | works (200/200) | **GREEN** |
| Guardian primary ranking | conflict | ✗ by OD-3 | assumes one | header shows `—` | **BLOCKED** (CONFLICT-G1) |
| Student CRUD | ✓ | ✓ | ✓ | works | **GREEN** |
| Student 360 | ✓ J4 | ✓ | ✓ | Guardian header false-negative; Certificates tab 404 | **AMBER** |
| Enrollment lifecycle (11 states) | ✓ | ✓ | ✓ | works; raw enums leak; test debris visible | **AMBER** |
| **Admission → Student materialisation** | A6 `MISSING` | ✗ | ✗ | **journey breaks** | **RED** |
| Assign / transfer group | ✓ | ✓ | wizard only | not exposed on `/enrollments` | **AMBER** |
| **Curriculum on `/admissions/:id/enroll`** | ✓ UX-01 §5 | ✓ | wrong permission string | **hidden from everyone** | **RED** |
| Academic catalog structure | ✓ seed act | ✓ | hard-coded map | drops an active in-use program | **AMBER** |
| **`Subject → Program` schema relation** | rule in source A:96,056 | **✗ absent** | simulated in TS | operator sees an unbacked hierarchy | **BLOCKED** (deferral never lifted) |
| Selector `is_active` filtering | implied by seed acts | ✓ (`is_active` present) | not filtered | deactivated legacy rows offered as choices | **AMBER** |
| Level label qualification | ✓ (`/schedule` proves it) | ✓ | unqualified in pickers | 6× `L1 · Level 1` | **AMBER** |
| Level taxonomy (numeric vs CEFR) | **UNRESOLVED** | mixed | mixed | mixed | **BLOCKED** |
| Attendance recording | ✓ ADR-032 | ✓ | ✓ | works | **GREEN** |
| Attendance temporal scoping | implied | ✓ | no filter | 18 Aug + future sessions offered | **AMBER** |
| Assessment | ✓ | ✓ | ✓ | works | **GREEN** |
| Finance = AR | ✓ ADR-035 | ✓ | ✓ | works; student names render `—` | **AMBER** |
| Finance family/sibling payer | `SUPERSEDED→FUTURE` | ✗ | ✗ | absent | **BLOCKED** (CONFLICT-F1 / RR-1) |
| Books configuration | ✓ ADR-044 P2 | ✓ | ✓ | works | **GREEN** |
| Book sales / pricing / inventory | `FUTURE` | ✗ | ✗ | absent | **BLOCKED** |
| **Reports** | ✓ ADR-045 T2 | ✓ | ✓ | **404 — dead** | **RED** |
| **Templates / Documents / Certificates / Receipts / Operational forms** | ✓ ADR-045 T1–T6 | ✓ | ✓ | **404 — all dead** | **RED** |
| Schedule | `PARTIAL` | ◐ | ✓ | works as an interim view | **AMBER** |
| Promotion / level completion | `PARTIAL` / BR-056 open | ◐ | ◐ | partial | **BLOCKED** |
| Operations Center / work queue | `NOT_DECIDED` D-5/GOV-07 | ✗ | ✗ | absent | **BLOCKED** |
| Notifications / Analytics / AI / Portals / Mobile | `FUTURE` | ✗ | ✗ | absent | **BLOCKED** (correctly) |
| Not-found handling | — | n/a | catch-all → Dashboard | typos look like success | **AMBER** |
| `admission.decide` role assignment | "held by no baseline role" | granted live | n/a | divergence | **UNKNOWN** — owner confirmation required |
| FNF curriculum parent | 4 docs say "not re-parented" | live: under `Family and Friends` | n/a | divergence | **UNKNOWN** — owner confirmation required |
| Production reverse-proxy behaviour | **no config in repo** | n/a | n/a | **cannot be determined** | **UNKNOWN** |

**Tally: 7 GREEN · 12 AMBER · 6 RED · 8 BLOCKED · 3 UNKNOWN.**

**All six REDs are frontend-layer or workflow-layer. None is a backend defect.** Five of the six are cured by two files.

---

## 16. Critical Journey — New English Student

**Scenario.** A parent arrives at reception with a child who wants to study English. The receptionist must be able to complete the whole sequence without leaving the product, without knowing the data model, and without a developer.

Two distinct paths exist for this scenario, and **the product does not tell the receptionist which one to take**. Both were walked in the browser. Neither was mutated — every walk stopped at the point of write.

### 16.1 Path 1 — the wizard (`/intake/new`), for "enrolling now"

| Step | Receptionist action | Screen / route | Runtime result | Status |
|---|---|---|---|---|
| 1 | Greet parent, start a registration | `/reception` → `New Registration` | lands on `/intake/new` | ✓ |
| 2 | Search for an existing student first | wizard step 1 | `GET /students?limit=200` 200; client-side filter | ✓ |
| 3 | **Record the parent** (name + phone) | wizard step 1 | **no guardian field of any kind exists** (`grep -ci guardian` → 0) | **✗ MISSING** |
| 4 | Enter the child's identity | wizard step 1 | works | ✓ |
| 5 | Choose Subject = English | wizard step 2 | Subject picker renders 2 active subjects | ✓ |
| 6 | Choose the Program | wizard step 2 | renders — **but Program is not filtered by the chosen Subject**, because no `programs.subject_id` exists (§7) | **◐ WRONG MODEL** |
| 7 | Choose Curriculum | wizard step 2 | **renders correctly** (ungated fetch) | ✓ |
| 8 | Choose Level | wizard step 2 | renders — labels unqualified (`L1 · Level 1` repeated) | **◐ AMBIGUOUS** |
| 9 | Choose Group | wizard step 3 | renders | ✓ |
| 10 | Take money / issue a contract | wizard step 4 (Finance) | implemented — **but UX-01 §18/§155 place Finance out of scope for this flow** | **◐ SCOPE CONFLICT** |
| 11 | Confirm | wizard step 5 | `POST /students` → `POST /enrollments` → `POST /enrollments/{id}/assign-group` (+ contract, optional payment) | ✓ (not executed — write) |
| 12 | Hand the parent a receipt / registration form | Receipts / Operational forms | **404 — dead** (§11) | **✗ BLOCKED** |

**Path 1 verdict: reaches an enrolled, grouped, paying student — while never recording who the parent is, and unable to print anything.** The child is in the system; the family is not.

### 16.2 Path 2 — admission first (`/admissions/new`), for "prospect / placement needed"

| Step | Receptionist action | Screen / route | Runtime result | Status |
|---|---|---|---|---|
| 1 | Start an admission | `/admissions/new` (via QuickActions "New Registration") | renders | ✓ |
| 2 | Search for the parent | Guardian Search | `GET /guardians?q=…` → **404** | **✗ DEAD** |
| 3 | Register the parent | — | **no Register affordance on this surface** (ADR-037 §18.6) | **✗ MISSING HERE** |
| 4 | Fall back to free-text parent | `guardian_name` / `guardian_phone` | works | ◐ (dual channel, §6) |
| 5 | Record the applicant + program/level interest | admission form | works | ✓ |
| 6 | Save; applicant enters the pipeline | `POST /admission-requests` | 201 | ✓ |
| 7 | Schedule a placement test | `/admissions/:id` → Placement panel | `POST /placement-tests` 201 | ✓ |
| 8 | **Record the placement result** | same panel | `POST /placement-tests/{id}/result` → **404** | **✗ DEAD** |
| 9 | Read the recommended level | same panel | never reached — depends on step 8 | **✗ BLOCKED** |
| 10 | Management decision → Confirm | `/admissions/:id` | works (`confirm` → `CONFIRMED`) | ✓ |
| 11 | Enroll the confirmed applicant | `/admissions/:id/enroll` | **the student cannot be found** — no subscriber ever created one (§9); Curriculum reads "name hidden without permission" (§8.5) | **✗ BROKEN** |
| 12 | Print / issue documents | Reports, Receipts, Documents | **404 — all dead** | **✗ BLOCKED** |

**Path 2 verdict: the documented canonical journey. It cannot be completed in the browser.** It fails at step 2, again at step 8, and terminally at step 11.

### 16.3 Combined finding

The canonical journey (Path 2) is **the one the documentation specifies** and **the one that does not work**. The journey that works (Path 1) is a shortcut that skips guardian capture, placement, and the management decision — i.e. it skips exactly the stages the owner's own model (source A / V4 §3) treats as the point of admission. **The product currently rewards the receptionist for taking the non-canonical path.**

---

## 17. Critical Journey — Existing Guardian / Second Child

**Scenario.** A guardian already in the system returns to register a second child.

| Step | Action | Runtime result | Status |
|---|---|---|---|
| 1 | Find the guardian | `GET /guardians?q=…` → **404** on both surfaces that offer the search | **✗ DEAD** |
| 2 | Reach the guardian from the first child instead | `/students/:id` → Guardians tab → `GET /students/{id}/guardians` → **200**, renders `Kamel Haddad · 0550100001 / Father` | ✓ **the data is fully there** |
| 3 | See existing siblings | same tab → `GET /students/{id}/siblings` → **200**, derived list renders | ✓ |
| 4 | Create the second child **from** the guardian | **no such affordance exists anywhere** — there is no guardian-centred screen, no `/guardians/:id`, no "add another child" action | **✗ MISSING** |
| 5 | Create the second child from scratch, then link | `/students/new` → guardian picker → `GET /guardians?q=` **404** → cannot select the existing guardian | **✗ DEAD** |
| 6 | Fall back to re-typing the parent as free text | works — **and silently creates a second, unlinked representation of the same parent** | **✗ WRONG** |
| 7 | Link after creation | `POST /students/{id}/guardians` is reachable (nested route, proxied) — but the picker that supplies the guardian id is fed by the 404 search | **✗ BLOCKED at the UI** |

**Verdict: the reuse capability is fully implemented and fully unreachable.**

The evidence is unambiguous: `Kamel Haddad` is already linked to **4 students** in the live database, and `student_guardians` holds **6 links** — so guardian reuse demonstrably happened at seed time via the API. The only thing missing is the one proxy prefix that lets the browser search for a guardian. Because the search fails, the *only* path a receptionist can actually complete is step 6 — the one that duplicates the parent and destroys the family link.

**Second-order consequence.** Every duplicate created this way is invisible to the operator, because the Student 360 header reads only the free-text channel (§10) — so a re-typed parent looks identical to a linked one. The corruption is silent and cumulative. ACT-27's `AdmissionGuardianReference` reuse mechanism is bypassed for the same reason.

**Governance note.** This journey cannot be fully repaired by plumbing alone: deciding which of several linked guardians is "the" guardian for a header, a receipt, or a payer is CONFLICT-G1 (BR-003 primary + BR-004 phone-unique vs OD-3 "nothing ranks the links of one student"). The *search* is a proxy fix. The *presentation* needs an owner decision.

---

## 18. Critical Journey — Existing Student / Another Program

**Scenario.** An existing student, already enrolled in one program, wants to enrol in a second program (e.g. an English student adding French).

| Step | Action | Runtime result | Status |
|---|---|---|---|
| 1 | Find the student | `/students` list renders all 23; **the search box is decorative** — the backend ignores `search` (Blueprint U4) | **◐ MISLEADING** |
| 2 | Open Student 360 | `/students/:id` → 200 | ✓ |
| 3 | See what they are already enrolled in | Enrollment facet renders | ✓ |
| 4 | Start a second enrolment | `+ Enroll` → `/students/:id/enroll` (`EnrollmentForm`) | ✓ **this path works** |
| 5 | Choose the new Subject | **`EnrollmentForm` has no Subject step** — Subject is not a first-class selector here | **◐** |
| 6 | Choose the new Program | renders — unfiltered by Subject (§7) | **◐ WRONG MODEL** |
| 7 | Choose Curriculum | **`EnrollmentForm.tsx:71-79` omits curricula from its gate entirely** — a third distinct rule across three screens | **◐ INCONSISTENT** |
| 8 | Choose Level | renders — unqualified labels, so `L1 · Level 1` appears 6× with no way to tell English L1 from French L1 | **✗ HAZARD** |
| 9 | Submit | `POST /enrollments` → 201 (multiple concurrent enrolments per student are supported) | ✓ (not executed — write) |
| 10 | Assign a group | **not exposed on `/enrollments`** — the backend route exists (`assign-group`); only the wizard calls it (Master Matrix §8.2) | **✗ MISSING** |
| 11 | Extend the financial contract | `/finance/contracts` renders, but the Student column shows `Contract — 9/3/2026` instead of a name | **◐ UNUSABLE** |
| 12 | Print the new contract | Documents / Receipts → **404** | **✗ BLOCKED** |

**Verdict: this journey is the healthiest of the three and still cannot be finished.** Enrolment itself succeeds; the operator then cannot assign a group from the enrolment screen, cannot identify the contract they just created, and cannot print it.

**Step 8 is the sharpest risk in the whole audit.** Unqualified level labels are not cosmetic here: this is precisely the screen where a student holds two programs at once, so choosing the wrong `L1` places a child in the wrong language's group with no error, no warning, and no downstream check. `/schedule` already renders the correct qualified idiom (`ENGLISH / English Placement Track · L1`), which proves the application owns the pattern and simply does not apply it in the selectors.

---

## 19. P0/P1/P2/P3 Findings

Ranked by **product consequence** — whether a receptionist can complete a real school day's work, and whether wrong data enters the system silently. Technical effort is reported separately and deliberately does **not** drive the rank. Several P0 items are one-line fixes; two P1 items are large. That asymmetry is the point.

### P0 — the product cannot be accepted while these stand

| ID | Finding | Evidence | Consequence | Effort |
|---|---|---|---|---|
| **P0-1** | **Nine backend route families are absent from the Vite dev proxy allowlist**, so every request to them dies at the dev server with `404` + `Content-Length: 0`. Cause of **all 27** observed failures. | `vite.config.ts:14-60` (21 keys); missing `/guardians`, `/reports`, `/documents`, `/certificates`, `/receipts`, `/templates`, `/operational-forms`, `/placement-tests/{id}/result`, `/placement-results/{id}/level-overrides` | Kills **5 whole screens** (Reports, Templates, Documents, Certificates, Receipts), guardian search on **2** surfaces, and **journey stages 3, 7 and 8**. Six of the nine families are the entire ADR-045 engine, recorded `IMPLEMENTED` in V4 §35. | **one file** |
| **P0-2** | **Confirming an admission never produces a Student**, so the enrol screen it unlocks cannot find anybody. | §9 chain; ADR-033 §4/E-1; Master Scenarios A6 `MISSING`; `student_id IS NULL`; live: "No student matched. All 23 students were scanned" | The canonical journey terminates one step before enrolment. This is the owner's symptom (1) and the single genuine **workflow gap** in the audit. | **domain work** — event `enrollment_requested` exists; the subscriber does not |
| **P0-3** | **`AdmissionEnroll.tsx:115` gates Curriculum on `curricula.view`, a permission code that exists in no role and on no route** (backend uses singular `curriculum.*`). | §8.5; control: `RegistrationWizard.tsx:116` fetches the same endpoint ungated and renders correctly for the same user in the same session | Curriculum is hidden from **every user including super_admin**, breaking the RATIFIED UX-01 §5 requirement "Level↔Program consistency **via Curriculum**". Compounded: the gate short-circuits the fetch to `noop()`, and the message misnames *levels*, which render fine — so the operator is told the wrong thing about the wrong entity. | **one string** |
| **P0-4** | **Guardian reuse is unreachable, and the only completable fallback silently duplicates the parent.** | §17; `/guardians?q=` 404 vs `/students/{id}/guardians` 200; live `student_guardians` = 6 links, `Kamel Haddad` → 4 students | Family data corrupts **cumulatively and invisibly** (the 360 header reads only the free-text channel, so a duplicate looks identical to a link). Worst failure mode in the audit: it does not stop work, it poisons it. | proxy fix (P0-1) unblocks the search; presentation needs G1 |

### P1 — accepted product, unacceptable operation

| ID | Finding | Evidence | Consequence | Effort |
|---|---|---|---|---|
| **P1-1** | **Level labels are unqualified in every selector** — `L1 · Level 1` appears 6×, `L2` 5×, `L3` 5×, `L4` 5× — while `/schedule` renders the correct qualified idiom. | §14 row 14; §18 step 8 | **Mis-placement risk with no error path.** Sharpest on the second-program journey, where one student holds two languages simultaneously. | small — the pattern already exists in-app |
| **P1-2** | **`Subject → Program` is not represented in the backend at all**; the frontend substitutes a hard-coded name-keyed map that silently drops unmapped programs. | §7; `grep -rn "subject_id" domains/ persistence/ \| grep -i program` → **empty**; `AcademicCatalog.tsx:17-32,118-121` | The operator is shown an academic hierarchy the database does not enforce. **Live harm:** `PRG-PL1 · English Placement Track` is active, carries a real enrolment, and is invisible in the catalog. | schema + migration — **and a lifted deferral** |
| **P1-3** | **The session dies at 30 minutes with no recovery path.** | `config.py:14`; `POST /api/v1/auth/refresh` exists in live OpenAPI; `client.ts` stores the refresh token; `AuthContext.tsx` never exchanges it; `isAuthenticated` tests token *presence* | Mid-registration data loss during a normal reception shift. Aggravated by §12: the guardian error copy tells the operator to reload, which is exactly what logs them out. | small — the endpoint and the stored token both already exist |
| **P1-4** | **`assign-group` / `transfer-group` are implemented and not exposed** outside the wizard. | Master Matrix §6.D, §8.2; §18 step 10; `/enrollments` has no such action | A second-program enrolment cannot be seated. | small |
| **P1-5** | **The students search box does not search.** | Blueprint U4 (P1, pre-existing); §14 row 5 | Unusable at real roll sizes; teaches operators to distrust search — which is how P0-4's duplication becomes habitual. | backend filter |
| **P1-6** | **Selectors do not filter `is_active`**, presenting governance-deactivated rows as valid choices. | §8.3; `eng · ENGLISH`, `Grammar Friends`, `PRG-B1`, `MATH` all deliberately deactivated-never-deleted by authorized acts | Owner symptom (4). Not data corruption — an affordance bug. Choosing one writes a legacy program onto a new enrolment. | small |
| **P1-7** | **Attendance offers unscoped sessions**, including 18 Aug 2026 and a **future** session (07 Sept). | §13; `AttendanceWorkspace.tsx:141` `limit=100`, no date filter | Owner symptom (9). Attendance can be recorded against the wrong or a not-yet-occurred session. | small |

### P2 — visible quality defects

| ID | Finding | Evidence |
|---|---|---|
| **P2-1** | Student 360 header shows `GUARDIAN —` while the Guardians tab shows a linked guardian and 3 siblings (owner symptom 8) — a **false negative**; the header reads only the free-text channel. Repair is governance-adjacent: a single-value field presupposes the ranking OD-3 removed. | §10.1 |
| **P2-2** | **Seven distinct entry points for creating/registering a student**, with five "New Registration" labels pointing at `/intake/new` while `QuickActions.tsx:20` points at `/admissions/new` (owner symptom 2). One accidental, one duplicate; **none to be removed** — the duplication is a labelling problem, not an architecture problem. | §5, §4.1 |
| **P2-3** | Raw enum leakage on `/enrollments` (`waiting_placement`, `waiting_payment` beside humanised `Paused`/`Active`). | §14 row 9 |
| **P2-4** | Finance screens do not resolve student names — `—` on 3 of 4 accounts; `Contract — 9/3/2026` instead of a name on contracts. | §14 rows 18–19 |
| **P2-5** | Certificates tab renders "Request failed (404)" **and** "No certificates" simultaneously; Certificates and Receipts screens hang forever on their loading state instead of surfacing the error. | §14 rows 7, 23, 24 |
| **P2-6** | Unknown routes silently render the Dashboard (`App.tsx:215`), so typos and stale links look like success. | §14 row 28 |
| **P2-7** | Two ADR-045 screens are **unreachable by navigation** (`/operational-forms`, `/certificates/eligibility`) — URL-only, no nav entry. | §14 rows 25–26 |
| **P2-8** | Test debris visible in production UI: `Test EnrollAudit`, two `Lifecycle Group` rows on `/enrollments`. Consistent with the recorded ACT-16 dev-DB debris; **not touched**. | §14 row 9 |
| **P2-9** | The wizard's Finance step lies outside UX-01 §18/§155 scope; the wizard captures **zero** guardian data despite UX-01 §2 requiring the pair at step 1. | §4 |

### P3 — record, do not act

| ID | Finding |
|---|---|
| **P3-1** | Three governance documents record the admission pipeline as absent; it shipped in full (18 routes, frontend-wired). Master Scenarios §1/§5/§12:389 and Master Matrix §6.C/§8.4 are **HISTORICAL**. Documentation correction only. |
| **P3-2** | Live OpenAPI serves **170** paths; Blueprint §16 records 167 (2026-08-27). Drift of 3. |
| **P3-3** | `admission.decide` is live in super_admin's 92 codes while ACT-15 Correction 1 records it as held by no baseline role pending GD-5. Owner confirmation. |
| **P3-4** | `curricula.FNF` sits under `Family and Friends` while four documents record the re-parent as BLOCKED; the executed act's docstring states the curriculum was *"REUSED … (no re-parenting, owner unchanged)"*. **Documentation-consistency question, not drift.** |
| **P3-5** | The wizard implements PROPOSED-only UX-01 items (D1, D3, D4) while **`GO — EXECUTE — REGISTRATION UX-01` exists nowhere in the repo**; retroactively acknowledged by ACT-15 Correction 3 / Master Scenarios §12 under GOV-12. |
| **P3-6** | `admission_requests.subject_id` exists and is populated on 9 of 10 rows — i.e. **D1 is implemented** notwithstanding "Do NOT implement D1". Recorded, not reversed. |
| **P3-7** | Source **B** (`EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md`), named as mandatory reading by §2, **does not exist** in the repository. |
| **P3-8** | Product Truth V4 §34's Forgotten-Requirements Register (RR-1…RR-25) contains **no `Subject → Program` entry** — the register built to catch exactly this deferral missed it. |
| **P3-9** | CONFLICT-T8: teacher salary is visible to any `teachers.view` holder. Pre-existing, recorded, out of PA-01 scope. |

**Note on ranking.** P0-1 and P0-3 are, between them, **one config file and one string** — and they account for 5 dead screens, 2 dead searches, 3 severed journey stages, and 27 of 27 observed failures. P1-2 (`Subject → Program`) is architecturally the largest item in this report and is deliberately **not** P0: it produces a misleading hierarchy and one invisible active program, but a receptionist can still complete work. Ranking by complexity would have inverted both judgements.

---

## 20. Governance Boundaries

Every finding in §19 is classified into one of five categories. **Category C, D and E items are not implementable and are not proposed for implementation here.** Categories A and B are implementable *in principle* — but PA-01 carries `IMPLEMENTATION AUTHORIZATION: NONE`, so even A and B require a separate `GO — EXECUTE` act before any code is written.

| Cat | Meaning | Who can authorize |
|---|---|---|
| **A** | Pure implementation defect against an already-ratified requirement. No product decision exists to be made — the documented behaviour and the code disagree, and the code is wrong. | a repair act (no new governance) |
| **B** | Implementation of a capability already authorized by a ratified ADR/act, where only delivery plumbing or exposure is missing. | a repair act citing the existing authorization |
| **C** | Requires a **new governance decision** — a rule, threshold, or policy that no document currently states. | governance |
| **D** | Requires an **owner product decision** — a genuine either/or about how the product should behave. | owner |
| **E** | Requires **architecture/board authorization** — schema, contract, or model change with cross-cutting blast radius. | board / ADR |

### 20.1 Classification of every §19 finding

| ID | Finding | Cat | Basis |
|---|---|---|---|
| P0-1 | Nine families unproxied | **B** | ADR-045 §7 authorizes T1–T6; V4 §35 records the engine `IMPLEMENTED`; five `report.*` codes are live. Nothing new is being authorized — only delivered. |
| P0-2 | No applicant → Student materialisation | **A + C** | **A** for the mechanism (ADR-033 §4/E-1 and Master Scenarios A6 both record the subscriber as the intended-but-missing piece; the `enrollment_requested` event already exists). **C** for *when* it fires and what it copies — no document states the field mapping or whether confirmation alone is sufficient. |
| P0-3 | `curricula.view` → `curriculum.view` | **A** | UX-01 §5 ratifies "Level↔Program consistency via Curriculum"; the backend catalog is unambiguous; two sibling screens already behave differently. Pure defect. |
| P0-4 | Guardian reuse unreachable | **B** (search) **+ D** (presentation) | **B**: ADR-037 §18 + ACT-26/ACT-27 already authorize the model; only the proxy prefix is missing. **D**: which linked guardian a header/receipt/payer shows is CONFLICT-G1 — BR-003 primary + BR-004 phone-unique vs OD-3 "nothing ranks the links of one student". |
| P1-1 | Unqualified level labels | **A** | `/schedule` already renders the ratified qualified idiom; the selectors simply do not. |
| P1-2 | `Subject → Program` absent | **E + D** | **E**: schema + migration across Program, Class, Enrollment, API, Schemas (blast radius enumerated by the Tech-Lead decision itself, source A:101,359-101,368). **D**: the v2 deferral (`:101,374`) was never lifted; only the owner can lift it. |
| P1-3 | No token refresh | **A** | The endpoint exists in live OpenAPI and the token is already stored. Nothing to decide. |
| P1-4 | `assign-group`/`transfer-group` unexposed | **B** | Backend routes exist; Master Matrix §8.2 already records the gap as a UX exposure item. |
| P1-5 | Students search ignored | **A** | Blueprint U4 already ranks it P1. |
| P1-6 | Selectors ignore `is_active` | **A** | The seed acts deliberately deactivated-never-deleted; honouring `is_active` is implementing their intent, not deciding anything. |
| P1-7 | Attendance unscoped | **A + C** | **A** for temporal scoping of the picker. **C** for the policy question: recording attendance against a **future** session. Master Matrix §7 lists attendance thresholds as unratified, so **there is no rule to violate** — one must be written. |
| P2-1 | 360 guardian header false negative | **D** | Same CONFLICT-G1 as P0-4. A single-value header presupposes a ranking OD-3 removed. |
| P2-2 | Seven student-creation entry points | **D** | Which label means which journey is a product decision. Note: **no entry point should be removed** — §5 found none legacy and none accidental beyond one mislabel. |
| P2-3 | Raw enum leakage | **A** | |
| P2-4 | Finance student names unresolved | **A** | |
| P2-5 | 404 + empty-state shown together; infinite loading | **A** | Cured in effect by P0-1, but the error handling is independently wrong. |
| P2-6 | Unknown routes → Dashboard | **D** | Whether to add a not-found screen is a product choice. |
| P2-7 | Two screens unreachable by nav | **D** | Where they belong in the IA is a product choice. |
| P2-8 | Test debris in the UI | **D** | Matches the recorded ACT-16 dev-DB debris. **Not touched, and must not be deleted without the owner's word.** |
| P2-9 | Wizard: Finance in scope, guardian absent | **D** | UX-01 §18/§155 exclude Finance; UX-01 §2 requires the guardian pair. The shipped wizard does the opposite of both. Only the owner can reconcile the ratified proposal with the shipped screen. |
| P3-1…P3-8 | Documentation drift, stale records, missing source B, unlifted deferral not in RR register | **C/D** | Documentation and governance hygiene. No code implicated. |
| P3-9 | Salary visible to `teachers.view` | **C** | Pre-existing CONFLICT-T8. |

### 20.2 Boundaries that were respected during this audit

- **No `programs.subject_id` was added.** The v2 deferral stands until the owner lifts it.
- **Guardian persistence was not changed.** The dual channel is ratified (MAS import target + ADR-037 §18), not a bug to be unified unilaterally.
- **No permission code was created, renamed, or assigned.** In particular no `guardians.*` family — ADR-037 §18.9 ratified its absence.
- **No seed data was corrected**, including the deactivated legacy rows, the ACT-16 debris, and the future-dated `excused` attendance record.
- **The FNF curriculum parent was left exactly as found**, and reported as a documentation question rather than as unauthorized drift.
- **No level taxonomy was invented.** Numeric-vs-CEFR remains UNRESOLVED; no CEFR↔numeric equivalence was asserted.
- **No attendance rule was invented** for the future-session case.
- **No Product Truth document was modified.**

### 20.3 The two decisions that must precede any repair act

1. **Lift or reaffirm the `Subject → Program` v2 deferral** (source A:101,372-101,386). Everything in §7 and §8 hangs on it, and it is absent from the register meant to track it (V4 §34).
2. **Resolve CONFLICT-G1.** Guardian search, the 360 header, receipts, and any future payer model all need to know whether one guardian ranks above the others. Until then, guardian repairs can restore *reachability* but not *presentation*.

---

## 21. Recommended Coherent Repair Sequence

Not a bug list. Five acts, each one coherent, independently acceptance-testable, and ordered by what the evidence says must be true before the next act can be validated. **The order was derived, not assumed** — the reasoning for each position is stated.

### ACT R-1 — Restore the delivery surface

**Scope.** Add the nine missing route families to the dev proxy allowlist. Nothing else. No feature work.

**Why first, and why alone.** It is a single configuration file, and it is the precondition for *validating everything else*. Until it lands, five screens, two searches and three journey stages cannot be exercised in a browser at all — so no subsequent act can be acceptance-tested against runtime, which is the standard this audit was held to. It also resolves P0-1, unblocks the search half of P0-4, and makes P2-5's error handling observable.

**Governance:** Category **B** — ADR-045 §7 already authorizes every family involved.

**Acceptance:** Reports, Templates, Documents, Certificates, Receipts and Operational Forms render real payloads; `GET /guardians?q=` returns 200; a placement result can be recorded; the failed-request ledger goes from 27 to 0.

**Mandatory companion finding:** R-1 fixes the **development** server only. **No nginx or reverse-proxy configuration exists anywhere in the repository**, and ADR-045 §1 states "no nginx". Whether these nine families are reachable in a production deployment is **UNKNOWN** on current evidence and must be established as part of R-1 — otherwise R-1 fixes the audit environment and not the product.

### ACT R-2 — Make the academic selectors truthful

**Scope.** Three defects that share one surface and one root idea — *the operator must be shown only valid, unambiguous choices*: (a) `curricula.view` → `curriculum.view` at `AdmissionEnroll.tsx:115` and its `permissionRequiredNote` at `:788`, plus reconciling the three divergent curriculum gates across `AdmissionEnroll`, `RegistrationWizard` and `EnrollmentForm`; (b) qualify level labels using the idiom `/schedule` already uses; (c) filter `is_active` in every academic selector.

**Why second.** These are Category **A** — no decision is pending on any of them — and together they close P0-3, P1-1 and P1-6, which are the three defects that cause *wrong data to be written silently*. Doing them as one act is what makes it coherent: all three are the same class of failure on the same screens, and fixing one without the others still leaves a mis-placement path open.

**Acceptance:** Curriculum renders on all three enrolment surfaces for a `curriculum.view` holder; no two selectable levels share a label; no deactivated program or subject appears in any selector.

### ACT R-3 — Close the admission → enrolment break

**Scope.** Materialise the Student (and the enrolment request linkage) when an admission is confirmed, per the existing `enrollment_requested` event; and change the enrol screen's gate from `status = CONFIRMED` to "a Student exists", with an in-screen remedy when it does not.

**Why third.** It is the only genuine **workflow** gap (P0-2) and the terminal failure of the canonical journey. It sits after R-2 because the enrol screen it repairs is the same screen R-2 fixes — repairing the search while Curriculum is still hidden would produce a screen that finds the student and still cannot complete the enrolment.

**Governance:** **A + C.** The mechanism is authorized by ADR-033 §4/E-1 and Master Scenarios A6; the field mapping and the exact trigger point are **not documented** and need a governance answer before this act can be specified. **This act cannot be authorized as-is.**

### ACT R-4 — Make the family model reachable

**Scope.** Guardian search on both surfaces (already unblocked by R-1), reuse-driven creation of a second child, and reconciling the three inconsistent guardian affordances found in §6.2.

**Why fourth.** Its plumbing dependency is R-1, but its *product* dependency is a decision: the presentation half (P2-1, and any receipt or payer surface) is CONFLICT-G1. Sequenced here so R-1's search fix stops the silent duplication (P0-4) as early as possible, while the ranking question is resolved in parallel rather than blocking R-1, R-2 and R-3.

**Governance:** **B** for reachability, **D** for presentation. **Do not attempt the presentation half before CONFLICT-G1 is resolved.**

### ACT R-5 — Operational integrity

**Scope.** Token refresh (P1-3 — the endpoint and stored token already exist), attendance temporal scoping (P1-7), `assign-group`/`transfer-group` exposure (P1-4), students search (P1-5), enum humanisation and finance name resolution (P2-3, P2-4).

**Why last.** Every item is real and none of them blocks the canonical journey or writes wrong data unprompted. P1-3 is arguably urgent in daily use, but it is grouped here because it is independent of every other act and would only lengthen the critical path if sequenced earlier.

**Excluded from R-5, deliberately:** the future-session attendance policy (**C** — no rule exists yet), the entry-point labelling (**D**), the not-found screen (**D**), and the test debris (**D**, and per standing instruction not to be deleted without the owner's word).

### Not in any act

**`Subject → Program`** (P1-2). It is Category **E + D** and is the largest item in this report. It cannot enter a repair sequence until the owner lifts the recorded v2 deferral. Until then `AcademicCatalog.tsx`'s hard-coded map is a **faithful transcription of a ratified seed act**, not a defect to be removed — with one caveat that should be recorded now: the map silently drops `PRG-PL1 · English Placement Track`, which is active and carries a live enrolment. That is a **data-visibility** consequence of the deferral, not a licence to lift it.

**The three UNKNOWNs** (production proxy behaviour, `admission.decide` role assignment, FNF curriculum parent) need owner confirmation, not code.

---

## 22. Product Acceptance Definition

Product acceptance is not "tests pass". At the moment of this audit the frontend suite is green (43 files / 428 tests) and the backend suite is green (4270 passed / 4 skipped), while **five screens are entirely dead in a browser** and **the documented canonical journey cannot be completed**. A green suite and an unacceptable product are, on this evidence, fully compatible.

EduNova is **product-accepted** when all of the following hold **in a real browser, on the real backend, against the real database, by a user holding only the permissions their role grants**:

1. **The canonical journey completes end to end.** A receptionist can take a parent and child from first contact to an enrolled, grouped, invoiced student — via the *documented* path (§16.2), not only via the shortcut (§16.1).
2. **Every journey stage in §3.1 is SUPPORTED**, or is explicitly BLOCKED by a *recorded, current* governance decision. "Partially supported because of a config file" does not qualify.
3. **Zero failed requests** during the three critical journeys. The ledger is 0, not 27.
4. **No screen reachable from navigation is dead**, and no screen exists that navigation cannot reach.
5. **Guardian reuse is reachable**, and the path that duplicates a parent is no longer the only completable one.
6. **No selector offers an invalid, ambiguous, or governance-deactivated choice.** No two selectable levels share a label; no deactivated program appears; no active in-use program is hidden.
7. **Confirming an admission produces something a user can enrol.**
8. **What the operator is told matches what is true.** No 404 rendered as an empty state; no "hidden without permission" for a permission that does not exist; no search box that does not search; no `GUARDIAN —` above a screen showing a guardian; no unknown route rendering the Dashboard.
9. **A normal reception shift does not lose work.** The session survives it, or recovers without data loss.
10. **The academic hierarchy the operator sees is the one the database enforces** — or the divergence is a recorded, current, owner-ratified deferral rather than an unlifted one absent from its own register.
11. **Documents can be produced.** A registration form, a contract and a receipt can be printed.
12. **The governance record matches the running system**, in both directions: nothing recorded as absent is shipped, and nothing shipped is unrecorded.

**Current state against this definition: 0 of 12 fully satisfied.** Items 1, 3, 4, 5, 7 and 11 fail on P0-1 and P0-2 alone; items 6 and 8 fail on P0-3, P1-1 and P1-6; item 9 fails on P1-3; item 10 is BLOCKED; item 12 fails in both directions (§2.1, P3-1…P3-8); item 2 fails on stages 3, 7 and 8.

**After R-1 and R-2 — one config file and one screen's worth of selector corrections — items 3, 4, 6, 8 and 11 become satisfiable and item 2 loses its three proxy-caused partials.** That is the measure of how much of this audit's damage is plumbing.

---

## 23. Files Inspected

All access was **read-only**. Nothing in this section was modified.

### 23.1 Authoritative product sources (§2 hierarchy)

| Source | File | Notes |
|---|---|---|
| A | `تعلم البرمجة باستخدام AI.txt` (281,098 lines) | Read in targeted regions only: `:69,982-70,054` (subject entity + per-subject properties), `:96,030-96,069` (hierarchy + `## Business Rules`), `:101,300-101,394` (the `Subject 1 ---- * Program` cardinality and the v2 deferral) |
| B | `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` | **DOES NOT EXIST** — searched repo-wide; recorded as finding P3-7 |
| C | `governance/EDUNOVA_REGISTRATION_UX_01_DESIGN_PROPOSAL.md` | §1, §2, §5, §17, §18, §155, §206 |
| C′ | `governance/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION.md` | `:185` |
| D | `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` | §3 (J4 target), §4:102, §10 (U1–U16), §16 |
| E | `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` | §§4–10 incl. §6.A/§6.C/§6.D, §8.2, §8.4, §9 contradiction register |
| F | `governance/EDUNOVA_ADR_045_IMPLEMENTATION_AUTHORIZATION_PROPOSAL.md` | `:1-60`, §1, §§6–10 |
| F′ | `ADR_INDEX.md`, ADR-001/032/033/035/036/037/044 references | via index and citing documents |
| G | `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` | §1, §5, §12 POST-ACT CORRECTION `:371-391` |
| H | `verification/EDUNOVA_PRODUCT_TRUTH_V4.md` (756 lines) | §§3, 4, 13, 31, 33, 34, 35 — highest-authority reconciliation |
| I | `verification/EDUNOVA_ADMISSION_V2_FULL_IMPLEMENTATION_REPORT.md` | `:1-45` |
| J | `verification/EDUNOVA_MAS_ACADEMIC_CONTENT_INGESTION_V3_REPORT.md` | `:4`, `:309`, `:331` |
| J′ | `governance/EDUNOVA_MAS_ACADEMIC_REFERENCE_DATA_DESIGN_PROPOSAL.md`, `EDUNOVA_GOV_11_*`, `MAS_ACADEMIC_CONTENT_KNOWLEDGE_BASE_DESIGN_PROPOSAL.md` | FNF re-parent status (`:51`, `:78`, `:103`, `:230`) |

### 23.2 Backend

- `backend/app/main.py`; the 24 modules of `backend/app/api/v1/` (enumerated in the evidence phase)
- `backend/app/api/v1/admission.py` — all 18 route paths extracted
- `backend/app/api/v1/students.py`, `enrollments.py`, `attendance.py`, `classes.py`, `teacher_assignments.py`
- `backend/app/api/v1/identity/dependencies.py`, `identity/users.py`
- `backend/app/application/{admission,attendance,enrollment,student}/` handlers, queries, commands, dtos
- `backend/app/domains/{attendance,enrollment,student}/repositories/`, incl. `guardian_repository.py`
- `backend/app/infrastructure/persistence/{attendance,enrollment,group,student,teachers}/` repositories and tables
- `backend/app/core/config.py:14` (`ACCESS_TOKEN_EXPIRE_MINUTES = 30`)
- `backend/scripts/seed_identity_roles.py`; `backend/scripts/seed_mas_academic_reference.py:1-40`; `backend/scripts/seed_mas_grammar_friends_reclassification.py:1-29`
- Backend tests consulted for behaviour, not run as evidence of acceptance: `tests/api/business/test_{attendance,business_authorization,enrollments,students}_api.py`, `tests/application/enrollment/`, `tests/infrastructure/{attendance,identity}/`
- **Live OpenAPI document** — 170 paths enumerated and diffed against Blueprint §16's recorded 167

### 23.3 Frontend

- `frontend/vite.config.ts:14-60` — **the 21-prefix proxy allowlist; the single root cause of all 27 failures**
- `frontend/src/App.tsx` (route table incl. `:110`, `:112`, `:115`, `:142`, `:144`, `:191-198`, `:215`)
- `frontend/src/api/client.ts` (`resolvePath`, `IDENTITY_ROUTE_FAMILIES`, `:95`, `:97`, `:104`, `:115-118`), `api/studentSearch.ts`, `api/admissionFollowUp.ts`
- `frontend/src/auth/AuthContext.tsx:30-89`
- `frontend/src/screens/AdmissionEnroll.tsx` (**`:115`**, `:788`, `:831`), `AdmissionDetail.tsx` (`:42-43`, `:187`, `:991`), `AdmissionForm.tsx`, `AdmissionsList.tsx`
- `frontend/src/screens/RegistrationWizard.tsx` (533 lines: `:76`, `:114-118`, `:149`, `:182`, `:203`, `:226`, `:264-292`)
- `frontend/src/screens/EnrollmentForm.tsx:71-79`, `EnrollmentsList.tsx:128`, `StudentDetail.tsx:141`
- `frontend/src/screens/AcademicCatalog.tsx:17-32,118-121`, `AttendanceWorkspace.tsx:141`, `Schedule.tsx`, `ReceptionToday.tsx:363`
- `frontend/src/screens/student360/tabs.ts`, `student360/EnrollmentsTab.tsx`, `GuardiansList.tsx`, `GuardianDetail.tsx`
- `frontend/src/components/QuickActions.tsx:19-27`, `frontend/src/styles.css`

### 23.4 Runtime surfaces exercised in the browser

28 routes, tabulated in §14. Console and network were observed on every one. Login, tenant verification and the 92-code effective permission set were confirmed live via `/identity/permissions`.

### 23.5 Database (read-only `SELECT` only)

`subjects`, `programs`, `curricula`, `levels`, `student_guardians`, `students`, `admission_requests`, `learning_sessions`, `attendance_records`, `identity_role_permissions`, `alembic_version`. Connection parameters were parsed in-process from `.env`; **no credential value was ever printed or echoed.**

---

## 24. Files Modified

### **NO PRODUCTION FILES MODIFIED.**

No frontend source, backend source, migration, API contract, DTO, repository, domain model, permission, role, seed script, business rule, or Product Truth document was created, edited, renamed or deleted by this audit. No endpoint was created. `subject_id` was not added to `Program`. Guardian persistence was not changed. Admission, Enrollment, Reports, Guardian 404, Attendance and Finance were all left exactly as found.

**Created — the single permitted repository output:**

| File | Status |
|---|---|
| `verification/EDUNOVA_PA_01_PRODUCT_ACCEPTANCE_AUDIT.md` | this report — **the only file this audit added to the repository** |

**Created and deleted — temporary read-only artifacts (§1 permits these, and requires their removal):**

| Path | Purpose | State |
|---|---|---|
| `%TEMP%/pa01_probe.py` … `pa01_probe5.py` (5 files) | read-only `SELECT` probes and HTTP status probes | **DELETED — verified absent** |
| `<repo parent>/.claude/launch.json` | dev-server launch config needed to satisfy the RUNTIME-FIRST requirement; outside the git repository | **DELETED — verified absent** |

No other file anywhere was written by this audit.

### 24.1 Pre-existing repository state — disclosed for accuracy, not caused by PA-01

The working tree was **already uncommitted when PA-01 began**, and this report must not be read as implying a clean tree. Measured at completion:

| Metric | Value |
|---|---|
| `HEAD` | `b506d9d` — *"feat(frontend): add UX-03 reception workspace"*, **2026-08-17** |
| Tracked files modified | **203** |
| Tracked files deleted in the working tree | **2** (`frontend/src/screens/Attendance.tsx`, `Attendance.test.tsx`, superseded by `AttendanceWorkspace.tsx`; last committed 2026-08-16) |
| Untracked files | **342** (157 `backend/`, 91 `verification/`, 60 `frontend/`, 26 `governance/`, plus source A itself) |

**Attribution verified, not assumed.** Every file-write tool call in this conversation's log occurs strictly *before* the point at which the PA-01 mandate was issued; none occurs after. Independently, the newest modification timestamps on tracked source files fall hours before this audit's activity window, and the untracked set includes `backend/alembic/versions/b8c9d0e1f2a3_act27_admission_guardian_reference.py` — the live Alembic head, already recorded by ACT-15 on **2026-08-27**, eight days before this audit. The uncommitted state is therefore the accumulated output of prior authorized acts.

**This is itself an unreported operational risk, and it is severe.** Everything built since 2026-08-17 exists **only in the working tree**: the entire admission pipeline, the guardian identity model and its migration, ADR-044 books configuration, the whole ADR-045 document/report engine, all MAS academic normalization, ~20 migrations — **and the governance and verification corpus that authorizes them**, including source A, 91 verification documents and 26 governance documents. A single `git checkout .`, a stray `git clean -fd`, or a disk fault erases roughly three weeks of the product *and its own audit trail simultaneously*. It also means the repository's committed history cannot corroborate any claim in this report; only the working tree can.

This finding is out of PA-01's declared scope and **no remedial action was taken** — committing, stashing, branching or backing up would each be a repository modification, which §1 forbids. It is recorded here for the owner and escalated in §26.

---

## 25. Database Safety

### **NO DATABASE WRITES PERFORMED.**

- **Every database statement issued by this audit was a read-only `SELECT`.** No `INSERT`, `UPDATE`, `DELETE`, `TRUNCATE`, `ALTER`, `CREATE` or `DROP` was executed, directly or through the API.
- **No migration was generated, applied, downgraded or stamped.** The Alembic head is unchanged: single head `b8c9d0e1f2a3`, exactly as recorded by ACT-15 on 2026-08-27.
- **No seed script was run.** `seed_mas_academic_reference.py` and `seed_mas_grammar_friends_reclassification.py` were read as evidence only — their docstrings were the decisive material for §7 and §8.3.
- **No seed data was corrected**, including the four deliberately-deactivated legacy rows (`eng · ENGLISH`, `Grammar Friends`, `PRG-B1`, `MATH`), the ACT-16 dev-DB debris, the `Test EnrollAudit` / `Lifecycle Group` test rows visible on `/enrollments`, and the future-dated `excused` attendance record for Nour Haddad.
- **No credential value was printed, echoed, logged or written into this report.** The database connection was parsed from `.env` in-process; only query results were ever displayed. `DATABASE_URL` does not appear in this document.

### 25.1 How the runtime requirement was satisfied without writing

The RUNTIME-FIRST requirement (execute the critical receptionist journeys through the real UI) and §1 (ZERO database writes) conflict at exactly one point: the moment a journey would mutate state. The conflict was resolved by **driving every journey read-only and stopping at each mutation boundary**:

- `Save Student & Continue` was never clicked. `POST /students` was never issued.
- `Link guardian` was never clicked. No `POST /students/{id}/guardians`.
- No admission was created, confirmed, deferred, declined or cancelled.
- No enrolment, contract, invoice, payment, group assignment or attendance record was submitted.
- Every request the browser issued during the sweep was a `GET`, except the single authentication `POST /api/v1/auth/login` required to be logged in at all.

**Declared limitation.** Consequently the *write* half of each journey is verified from source, live OpenAPI and the request payloads the forms are wired to build — **not** by execution. Steps marked `✓ (not executed — write)` in §§16–18 carry that weaker standard, and this report says so at each point rather than claiming runtime proof it does not have.

**Why the conclusions nevertheless stand.** Every symptom the owner reported was reproducible on `GET` alone: all 27 failures are `GET`s; the enrolment search failure (§9) is a `GET`; the hidden Curriculum (§8.5) is a render-time gate that suppresses a `GET`; the guardian 404s are `GET`s; the unscoped attendance picker is a `GET`. **No finding in this report depends on an unexecuted write.** The one item that would require a write to observe end-to-end — whether the missing subscriber (P0-2) fires on confirmation — is instead established by absence of code, corroborated by ADR-033 §4/E-1, Master Scenarios A6 (`MISSING`), and the live `student_id IS NULL` on confirmed rows.

---

## 26. Final Status

# PA-01 COMPLETE — IMPLEMENTATION BLOCKED

**Product acceptance verdict: FAILED.** The documented canonical student journey cannot be completed in a real browser.

**The distribution of blame is the finding.** Of 27 observed HTTP failures, **27 originate in the frontend dev-server proxy configuration and 0 in the backend.** There were no 5xx responses, no backend exceptions, and no uncaught frontend errors anywhere in a 28-screen sweep. The backend is materially more complete than three governance documents record: the full 18-route admission pipeline — placement, contact attempts, management decisions, follow-ups, status history — shipped *and* is frontend-wired, and the entire ADR-045 document/report engine shipped. **What is broken is almost entirely the layer that delivers all of that to the operator.**

**Two files stand between this product and five of its six RED areas:** `frontend/vite.config.ts` (nine missing proxy prefixes) and `frontend/src/screens/AdmissionEnroll.tsx:115` (one permission string, `curricula.view`, that exists in no role and on no route). Between them they account for five dead screens, two dead searches, three severed journey stages, and every failed request recorded here.

**Three things are genuinely missing or undecided, and no amount of plumbing fixes them:**
1. Confirming an admission never materialises a Student, so the canonical journey terminates one step before enrolment (**P0-2**).
2. `Subject → Program` does not exist in the backend; the operator is shown a hierarchy the database does not enforce. The rule is documented ("Programs always belong to one Subject"), was explicitly deferred to "v2" by a recorded Tech-Lead decision, and **that deferral was never lifted and is absent from the register built to track exactly this** (**P1-2**).
3. Guardian reuse is fully implemented and entirely unreachable, so the only completable path silently duplicates the parent and destroys the family link — invisibly, because the Student 360 header reads only the free-text channel (**P0-4**).

**Governance state:** 8 areas are BLOCKED and 3 are UNKNOWN. Two decisions must precede any repair act — **lift or reaffirm the `Subject → Program` v2 deferral**, and **resolve CONFLICT-G1** (whether one guardian ranks above the others). Acts R-1, R-2 and R-5 are implementable under existing authority; **R-3 cannot be specified until its governance question is answered**, and R-4's presentation half is blocked on G1.

**Out-of-band escalation (§24.1):** the entire product built since 2026-08-17 — every migration, the admission pipeline, the guardian model, the document engine, and the governance and verification corpus that authorizes them, source A included — exists **only as uncommitted working-tree state** (203 modified · 2 deleted · 342 untracked, at `HEAD` of 2026-08-17). One careless `git` command erases roughly three weeks of the product together with its own audit trail. Remediating this would itself be a repository modification, so **nothing was done**. It is put in front of the owner here because it outranks every finding in §19 in consequence, and because until it is addressed the committed history cannot corroborate a single claim in this report.

**Compliance:**

| Constraint | Status |
|---|---|
| Production files modified | **NONE** |
| Endpoints created | **NONE** |
| `subject_id` added to `Program` | **NO** |
| Guardian persistence changed | **NO** |
| Admission / Enrollment / Reports / Guardian 404 / Attendance / Finance repaired | **NO — reported only** |
| Product Truth documents modified | **NONE** |
| Permission codes, roles, seed data changed | **NONE** |
| Database writes | **ZERO** |
| Migrations run | **ZERO** — head unchanged at `b8c9d0e1f2a3` |
| Temporary artifacts | **6 created, 6 deleted, absence verified** |
| Repository output | **1 file — this report** |
| Credentials echoed | **NONE** |

**No implementation is authorized by this document.** Each act in §21 requires its own `GO — EXECUTE`. Do not proceed to REPAIR-05. Do not proceed to REPAIR-06.

**PA-01 STATUS: COMPLETE — IMPLEMENTATION BLOCKED**
