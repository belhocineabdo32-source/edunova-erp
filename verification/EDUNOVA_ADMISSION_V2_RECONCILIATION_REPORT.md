# EDUNOVA — ADMISSION V2 PRODUCT-TRUTH RECONCILIATION REPORT

| | |
|---|---|
| **Mode** | READ-ONLY AUDIT — no implementation |
| **Date** | 2026-08-22 |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova` (`edunova-erp` + `edunova-blueprint`) |
| **Git HEAD** | `b506d9d` — `feat(frontend): add UX-03 reception workspace` |
| **Alembic head** | `d4e5f6a7b8c9` (current == head) |
| **Live DB** | `edunova` @ container `edunova-postgres` (read-only probes only) |
| **Output** | THIS FILE ONLY — no other file created, modified, staged, or committed |

---

## 0. SOURCE INVENTORY AND SOURCE-EXISTENCE VERIFICATION

Before any conclusion: the sources named in the audit mandate were verified for existence.

| Named source | Exists | Evidence | Use in this report |
|---|---|---|---|
| `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` | **NO** | Glob `**/*ADMISSION_PRODUCT_TRUTH*` over the workspace root returned zero files | Cannot be used. Its absence is itself a finding — see §20 DC-0 |
| `تعلم البرمجة باستخدام AI.txt` | **YES** | `edunova-erp/تعلم البرمجة باستخدام AI.txt` — 5,933,008 bytes, 281,098 lines, UTF-8, CRLF | **Primary Product Truth source (T1)** — the owner's own words in the original design conversation |
| `chat[1].html` | **NO** (a differently-named file exists) | No `chat[1].html` anywhere; `edunova-erp/chat.html` exists at 30,747,102 bytes | Not mined — the Arabic transcript covers the same conversation in text form and is machine-readable |
| ADMISSION_BUSINESS_DISCOVERY | YES | `edunova-blueprint/docs/admission/ADMISSION_BUSINESS_DISCOVERY.md` (BR-101…BR-109 at lines 290–298) | T2 |
| ADMISSION_PIPELINE | YES | `edunova-blueprint/governance/ADMISSION_PIPELINE.md` (195 lines, ADM-000) | T2 |
| ADMISSION_DOMAIN_SPEC | YES | `edunova-blueprint/docs/admission/ADMISSION_DOMAIN_SPEC.md` (575 lines, ADM-002) | T2 |
| ADMISSION_BOUNDARY_REVIEW | YES | `edunova-blueprint/governance/ADMISSION_BOUNDARY_REVIEW.md` (Person/Guardian entity classification, lines 25/42/43/117/118) | T2 |
| `EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` | **NO** | Not present in either repository | Cannot be used |
| ADR-033 (Admission modernization) | YES | `edunova-erp/docs/architecture/adr/ADR-033-admission-domain-modernization.md` — **APPROVED**, 2026-08-03 | T3 — the governance act that *reduced* the model |
| Current backend Admission domain/API | YES | `backend/app/domains/admission/`, `backend/app/api/v1/admission.py` | T4 |
| Current frontend Admission/Registration screens | YES | `frontend/src/screens/Admission*.tsx`, `RegistrationWizard.tsx` | T4 |
| Current Placement screens/API/domain | **NONE EXIST** | See §9 | — |

**Source authority order used throughout:** T1 (owner's stated business reality) > T2 (ratified blueprint design documents) > T3 (ADR governance decisions in the ERP) > T4 (shipped code). Code is never treated as Product Truth. Where T1/T2 and T3 disagree, the disagreement is recorded as CONFLICT and referred to governance — it is not resolved here.

---

## 1. EXECUTIVE SUMMARY

The EduNova Admission bounded context, as originally discovered and specified, is a **demand-management pipeline**: a free preliminary registration that enters a nine-state pipeline, accumulates contact history and follow-ups, feeds a demand-recommendation service that tells management when to open a group, and hands off to Enrollment only after a management decision and an explicit confirmation. What is shipped today is a **two-table lead-capture form**: one `admission_requests` row, one optional notes child, three states (`NEW` → `ENROLLED` | `CANCELLED`), six endpoints, and no pipeline, no contact history, no follow-up, no recommendation, no placement, and no management-decision step.

The reduction was not accidental. ADR-033 (APPROVED, 2026-08-03) deliberately rejected the nine-state pipeline (finding R-6), the `Person`/`Guardian` entities (R-4), the `admission_contact_attempts` table, and seven of the ten domain events, on the stated grounds that they were "invented business process with no runtime counterpart." That justification is contradicted by the primary source: the pipeline, the contact history, the deferral semantics, and the recommend-don't-create principle are all stated **by the product owner in his own words** in the original design conversation, not invented by a prior agent. This is the single most important finding of this audit and is registered as **CR-A1** in §20 — it is a governance conflict, not something to be silently resolved.

Placement is a second, independent gap. The owner states that placement testing is part of Admission's responsibility, that it is configured per Program (`requires_placement_test = True/False`), and that admission cannot complete before placement when placement is required. **Zero placement artifacts exist anywhere in the ERP** — no table, no entity, no endpoint, no screen. The only trace is the vestigial `WAITING_PLACEMENT` enrollment status in the Enrollment BC, which no Admission code path can ever produce. The blueprint additionally places `PlacementTest`/`PlacementResult` inside the **Assessment** BC, while the audit mandate's Rule 5 places placement inside **Admission** — a second conflict (**CR-A5**) that must be decided by governance before any implementation.

A third finding concerns the guardian model. The owner states that a guardian may have several children and that sibling identity is derived from the shared guardian. Today the guardian is two nullable string columns (`guardian_name`, `guardian_phone`) copied onto each admission request and each student row. There is no guardian identity, no guardian search, no way to attach a second child to an existing guardian, and therefore no sibling relationship anywhere in the system.

A fourth finding concerns the **Registration Wizard**, which is the screen reception staff actually use. It does not touch Admission at all. It creates a Student, then an Enrollment, then assigns a Group, then creates a Finance contract and records a payment — five steps, non-transactional, with no admission request, no pipeline, and no confirmation gate. It is a parallel implementation of the whole journey that bypasses the bounded context designed to own its first half, and it collects money at registration time, which the Product Truth explicitly forbids for preliminary registration.

**Verdict: the shipped Admission BC is a WRONG_MODEL relative to the Product Truth.** It is not an incomplete version of the designed model; it is a different, smaller model whose reduction was ratified by an ADR built on a factually incorrect premise. Nothing should be built on top of Admission until §25's governance decisions are taken.

---

## 2. CURRENT PRODUCT STATE (what exists today, as fact)

### 2.1 Backend

| Layer | Artifact | Fact |
|---|---|---|
| Domain | `AdmissionRequest` aggregate | `backend/app/domains/admission/entities/admission_request.py` — fields `tenant_id`, `applicant`, `program_id`, `level_id`, `subject_id?`, `status`, `guardian?`, `student_id?`, `created_at`, `updated_at`. Methods: `create`, `cancel`, `request_enrollment`, `add_note`, `_transition` |
| Domain | `AdmissionNote` entity | `entities/admission_note.py` — leaf child, `content` ≤ 2000 |
| Domain | `Applicant` VO | `value_objects/applicant.py` — `first_name`, `last_name`, `email?`, `phone?` |
| Domain | `GuardianData` VO | `value_objects/guardian_data.py` — **only** `guardian_name?` (≤150) and `guardian_phone?` (≤50); docstring states "R-4: the island's `Guardian` entity is rejected" |
| Domain | `AdmissionStatus` | `value_objects/admission_status.py` — exactly `NEW`, `ENROLLED`, `CANCELLED`; transition map `NEW → {ENROLLED, CANCELLED}`, both terminal |
| Domain | Events (3) | `admission_request_created.py`, `admission_request_cancelled.py`, `enrollment_requested.py` |
| Application | Commands (4) | `CreateAdmissionRequest`, `CancelAdmissionRequest`, `RequestEnrollment`, `AddAdmissionNote` |
| Application | Queries (2) | `ListAdmissionRequests`, `GetAdmissionRequestById` |
| Application | Validator | `_AdmissionReferenceValidator` — same-tenant probes on program, level, curriculum→program pairing, subject, student |
| API | Endpoints (6) | See §6 |
| Persistence | Tables (2) | `admission_requests_table.py`, `admission_notes_table.py` |
| Permissions | Codes (4) | `admission.view`, `admission.create`, `admission.cancel`, `admission.enroll` — `backend/scripts/seed_identity_roles.py:148-151` |

### 2.2 Database (live, read-only probe)

`admission_requests`: `id`, `tenant_id`, `first_name`, `last_name`, `email`, `phone`, `guardian_name`, `guardian_phone`, `program_id`, `level_id`, `student_id`, `status` (PG enum `admissionstatus`, default `NEW`), `version`, `created_at`, `updated_at`, `subject_id`. FKs to `levels`, `programs`, `students`, `subjects`. Indexes on `tenant_id` and `subject_id`. Referenced by `admission_notes` (ON DELETE CASCADE).

Row counts: `admission_requests` = **1 row, status CANCELLED**. `admission_notes` = **0 rows**.

Tables matching `%guardian%`, `%placement%`, `%person%`, `%contact%`, `%family%`, `%parent%`: **0 rows returned** — none of them exist.

### 2.3 Frontend

`AdmissionsList.tsx` (list + inline cancel), `AdmissionDetail.tsx` (detail, enroll-against-existing-enrollment, cancel, add note), `AdmissionForm.tsx` (create), plus admission reads inside `ReceptionToday.tsx`, `Dashboard.tsx`, `StudentDetail.tsx`, `QuickActions.tsx`, `AppShell.tsx`. Routes `/admissions`, `/admissions/new`, `/admissions/:admissionId` (`App.tsx:135-137`).

`RegistrationWizard.tsx` at route `/intake/new` (`App.tsx:108`) — 5 steps: Student → Academic → Group → Finance → Confirmation. **Contains no admission call of any kind.**

### 2.4 Tests

| File | `def test_` / `it(` count |
|---|---|
| `backend/tests/domains/admission/test_admission_domain.py` | 19 |
| `backend/tests/application/admission/test_admission_application.py` | 27 |
| `backend/tests/infrastructure/admission/test_admission_repository.py` | 17 |
| `backend/tests/infrastructure/admission/test_admission_subject_migration.py` | 2 |
| `backend/tests/api/business/test_admission_api.py` | 23 |
| `frontend/src/screens/Admission.test.tsx` | 9 |
| **Total** | **97** |

### 2.5 Seed / demo data

`backend/scripts/seed_demo_data.py` contains **zero** admission references (case-insensitive grep: no matches). The only admission seeding anywhere is the four permission codes in `seed_identity_roles.py`.

---

## 3. ORIGINAL PRODUCT TRUTH (reconstructed from primary sources)

### 3.1 The owner's own statement of the journey (T1)

The transcript records the moment the Admission BC was discovered. The owner writes (Arabic, transcript region 188,940):

> "عند توفر التسجيلات تنشا المجموعة، و تحدد ادارة عدد تسجيلات الازمة لفتح مجموعة جديدة… تأخذ المعلومات الشخصية… ثم نضع تسجيل اولي في برنامج و يضاف إلى مركز طلبات أو تسجيلات اولية بعدها ناكد تسجيله و نضيفه في مجموعة"
> *(Groups are created when registrations accumulate; management sets the number of registrations needed to open a group. You take the personal information, then place a preliminary registration in a program, it joins a pool of requests/preliminary registrations, then we confirm the registration and add them to a group.)*

And, on why cancellation matters:

> "يوجد من يأتي يسال و يسجل عند الاتصال بيه لاضافته رسمية في مجموعة يلغي تسجيله"
> *(Some people come, ask, and register; when we call them to formally add them to a group, they cancel.)*

Two direct answers were given to the two questions that shaped the model:

- **"التسجيل الأولي مجاني بالكامل"** — *preliminary registration is completely free* (transcript line 190,349).
- On a parent who says "call me next month": **"ما زال في Waiting Pool مع اضافة ملاحضة"** — *stays in the Waiting Pool with a note added* (line 190,351).

The owner then approved the resulting pipeline states and the recommend-don't-create principle, and stated of the Group-creation authority discussion: **"ممتاز هادا ما كنت اسعى اليه"** *(excellent, this is what I was after)*.

### 3.2 The canonical Student Journey (T1, transcript lines 138,330–138,371)

```
Parent Inquiry → Lead → Registration → Placement Test → Placement Result
→ Suggested Level → Suggested Group → Admission Decision → Enrollment
→ Financial Contract → Cash Payment → Book Package → Schedule → Active Student
```

### 3.3 Admission's stated contents (T1, transcript lines 138,289–138,301 and 138,402)

```
Admission
├── Inquiry
├── Lead
├── Registration
├── Placement Test
├── Placement Result
├── Waiting List
├── Admission Decision
├── Group Recommendation
└── Admission Workflow
```

Domain responsibility table (line 138,402): **Admission = الاستفسار، التسجيل الأولي، اختبار المستوى، قائمة الانتظار، قرار القبول** *(inquiry, preliminary registration, placement test, waiting list, admission decision)*.

### 3.4 ADM-000 — the eight stages (T1 transcript region 190,800–191,100; ratified as `edunova-blueprint/governance/ADMISSION_PIPELINE.md`)

| Stage | Content |
|---|---|
| 1 Inquiry | Person requests information. No registration yet. |
| 2 Preliminary Registration | Reception records personal information, guardian, phone, desired program, desired level, preferred schedule, notes. **"Registration is FREE. No payment. No student account yet."** |
| 3 Admission Pipeline | States: `NEW`, `WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `DEFERRED`, `CONFIRMED`, `DECLINED`, `CANCELLED`, `ENROLLED`. **"History is never deleted."** |
| 4 Recommendation | System analyses demand and recommends. **"The system NEVER creates groups automatically."** |
| 5 Management Decision | Open group / delay / reject / merge demand / open multiple / split. **"The decision always belongs to management."** |
| 6 Contact | Every contact attempt recorded: Date, User, Result, Notes, Next Follow-up. |
| 7 Confirmation | Accepted → confirmed. Otherwise Deferred / Declined / Cancelled — **"Remain in history."** |
| 8 Enrollment Request | **"Admission requests Enrollment BC to create membership. Admission does NOT create enrollment itself."** |

Aggregate: `AdmissionRequest`. Entities: `Person`, `Guardian`, `ContactAttempt`, `AdmissionNote`. Value objects: `PhoneNumber`, `GuardianInformation`, `DesiredProgram`, `DesiredLevel`, `AdmissionStatus`, `PreferredSchedule`. Policies (5): AdmissionPipeline, Waiting, ContactRetry, Recommendation, RegistrationExpiration. Events (10): `InquiryReceived`, `PreliminaryRegistrationCreated`, `AdmissionPipelineEntered`, `RecommendationGenerated`, `ParentContactScheduled`, `ParentContacted`, `RegistrationConfirmed`, `RegistrationDeferred`, `RegistrationCancelled`, `EnrollmentRequested`.

Non-responsibilities, verbatim: Admission does NOT **Create Groups, Assign Teachers, Receive Payments, Take Attendance, Manage Assessments, Manage Payroll.**

### 3.5 Business rules (T2 — `ADMISSION_BUSINESS_DISCOVERY.md:290-298`)

| Rule | Statement |
|---|---|
| BR-101 | Admission captures all inquiries |
| BR-102 | Preliminary registration is free (no payment) |
| BR-103 | Pipeline history is never deleted |
| BR-104 | System recommends; management decides on groups |
| BR-105 | Every contact attempt is recorded |
| BR-106 | Admission does not create enrollment |
| BR-107 | A registration may remain in pipeline indefinitely |
| BR-108 | Notes are part of business history |
| BR-109 | A person may be contacted multiple times |

### 3.6 Guardian and siblings (T1)

- "ولي الأمر يمكن أن يمتلك أكثر من طالب" — *a guardian may have more than one student* (line 122,227), with the explicit tree Father → {Ahmed, Sarah, Mohamed} and the reverse (a student may have Father / Mother / Guardian).
- Design conclusion in the same passage: a `Parent` entity plus a `ParentStudent` link table, **explicitly rejecting** a `parent_id` column on the student table, because that would not support two guardians for one student or one guardian for many students.
- Sibling identification (transcript region 214,378 onward): the owner asks how the system knows two students are siblings; the answer developed is that siblings are derived from the shared **Guardian**, not from a `Sibling` entity — "لأن الأخوة ليست دائمًا نفس الولي" (*because siblings are not always under the same guardian*) is handled by making Guardian the carrier.
- `ADMISSION_BOUNDARY_REVIEW.md:43` classifies **Guardian as an Entity** with the rationale "Has identity; **may have multiple children over time**".
- `ADMISSION_DOMAIN_SPEC.md:540` edge case: "Guardian has multiple children | Guardian is an Entity; can be shared across multiple AdmissionRequests". Line 541: adult learners may have no guardian (optional).

### 3.7 Placement (T1)

- "ليس كل برنامج يحتاج Placement Test" (line 127,071) and the configuration flag `requires_placement_test = True/False` (line 127,083).
- "كل Program يحدد إذا كان يحتاج Placement Test" (line 130,340).
- "Placement Test may be mandatory or optional depending on Program configuration" (line 138,806) and "until placement has been completed when required" (line 138,820) — i.e. admission approval is gated on placement completion where required. This is BR-005 of the original EDU-004 task spec: "Admission cannot be approved until placement has been completed when required."
- "Placement Policy belongs to the Program" (lines 135,299 / 139,418).
- A placement re-evaluation workflow exists when a student contests the result (line 126,289).
- Blueprint Assessment BC owns `PlacementTest`, `PlacementResult` entities and the `PlacementTestCompleted` event (lines 152,367–152,371); `ADMISSION_DOMAIN_SPEC.md` §17 correspondingly lists placement as a *future* integration where Admission **consumes** `PlacementTestCompleted` from Assessment.
- A placement test fee of **500 DA** appears in the price list (line 41,621) and "Placement Test Fees" is listed as a revenue line (line 166,267).

---

## 4. BACKEND AUDIT

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| `AdmissionRequest` aggregate root | Aggregate root of the admission journey | Exists, 1:1 with table | Exposed | Exposed | **PARTIAL** | `entities/admission_request.py`; ADR-033 §5.1 | Extend to carry pipeline, contact history, follow-up |
| `Person` entity | Entity — person distinct from student | Absent; flattened into `Applicant` VO (4 scalar fields) | 4 scalar fields | 4 inputs | **WRONG_MODEL** | ADR-033 R-4 "REJECT Person/Guardian entities"; `value_objects/applicant.py` | Governance decision GD-A2 |
| `Guardian` entity | Entity, shared across siblings, 1..N students | Absent; `GuardianData` VO = 2 nullable strings, copied per request | 2 nullable strings | 2 text inputs | **WRONG_MODEL** | `value_objects/guardian_data.py` docstring: "the island's `Guardian` entity is rejected"; `ADMISSION_BOUNDARY_REVIEW.md:43` | GD-A3 |
| `ContactAttempt` entity | First-class business history: date, user, result, notes, next follow-up | Absent entirely | None | None | **MISSING** | ADR-033 §11: "**no `admission_contact_attempts`**"; no file in `domains/admission/` | GD-A1 then implement |
| `AdmissionNote` entity | Business history, categorised, authored | Exists: `content` ≤2000, `created_by`, `created_at`. No category | POST notes only (no list endpoint) | Add-only textarea | **PARTIAL** | `entities/admission_note.py`; `api/v1/admission.py:340-365` | Add list endpoint + category |
| 9-state pipeline | `NEW`/`WAITING`/`CONTACT_SCHEDULED`/`CONTACTED`/`DEFERRED`/`CONFIRMED`/`DECLINED`/`CANCELLED`/`ENROLLED` | 3 states only | 3 states | 3 badges | **WRONG_MODEL** | `value_objects/admission_status.py:20-30`; ADR-033 §7 explicit rejection list | GD-A1 |
| Immutable state history / audit trail | `(from_state, to_state, timestamp, user_id, reason, metadata)`, permanent | Absent. Only `updated_at` + `version` are mutated in place | None | None | **MISSING** | `_transition()` overwrites `self.status`; no history table in DB | Implement after GD-A1 |
| Recommendation service | Demand aggregation → recommendation, never creates groups | Absent | None | None | **MISSING** | No `services/` package under `domains/admission/`; `RecommendationGenerated` in ADR-033 §13 forbidden-terms table | GD-A4 |
| Management decision | Explicit approve/reject of a recommendation | Absent | None | None | **MISSING** | No command, no table, no endpoint | GD-A4 |
| Placement | Program-configured gate producing a recommended level | Absent | None | None | **MISSING** | No `placement` symbol in `backend/app` except `WAITING_PLACEMENT` enrollment status | GD-A5 |
| Policies (5) | WaitingPolicy, ContactRetryPolicy, RecommendationPolicy, RegistrationExpirationPolicy, AdmissionPipelinePolicy | Zero policies | None | None | **MISSING** | No `policies/` package under `domains/admission/` | After GD-A1 |
| Domain events (10) | 10 designed | 3 implemented | n/a | n/a | **PARTIAL** | `events/` contains exactly 3 files; ADR-033 §10 ratifies 3, §13 forbids 9 of the original names | GD-A1 |
| Enrollment handoff | Admission *requests*, Enrollment creates | Correct in direction: Admission never writes `enrollments`/`students`; confirms an already-created enrollment | `POST /{id}/enroll` with `enrollment_id` | Select existing enrollment | **PARTIAL** | `handlers.py:258-319`; `api/v1/admission.py:308-337` | Add pre-confirmation request state |
| Tenant isolation | Required | Enforced everywhere: `tenant_id` NOT NULL, scoped repos, 403 ownership probe | Enforced | n/a | **EXACT** | `api/v1/admission.py:186-201`; `admission_requests_table.py:25` | None |
| Concurrency/version guard | Required by SK-005 | `version` column, `_increment_version()`, never exposed at API | Not exposed | n/a | **EXACT** | `admission_request.py:189`; ADR-028 P4 | None |

### 4.1 Notable backend observations (not defects against Product Truth)

- `AdmissionRequest.request_enrollment()` mutates `self.student_id` **before** the transition guard runs (`admission_request.py:138-139`). On a request already in a terminal state the guard raises, but the in-memory aggregate has already had `student_id` overwritten. The handler does not persist on the failure path, so no row is corrupted; the object is discarded.
- `RequestEnrollmentHandler` validates program, level, and subject parity between the request and the enrollment (`handlers.py:349-367`) — stronger than anything the Product Truth requires, and a genuine strength.
- `_probe_request_owned` deliberately reads **unscoped** to distinguish 404 from 403 (`api/v1/admission.py:186-201`). Correct per ID-008A.

---

## 5. FRONTEND AUDIT

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| Admissions list | Pipeline board grouped by state with demand counts | 3 states | `GET /admission-requests` | Flat table: Applicant, Email, Status, Created + Cancel | **PARTIAL** | `AdmissionsList.tsx:62-93` | Rebuild as pipeline after GD-A1 |
| Admission detail | Full case file: person, guardian, program interest, placement, contact history, notes, decision | Fields only | `GET /admission-requests/{id}` | Detail grid + enroll + cancel + add-note | **PARTIAL** | `AdmissionDetail.tsx:88-140` | Extend after backend |
| Create admission | Free preliminary registration capturing guardian, desired program/level, preferred schedule, notes | No schedule, no notes at create | `POST /admission-requests` | Form with 10 fields | **PARTIAL** | `AdmissionForm.tsx:158-227` | Add missing capture fields |
| Contact history UI | Log an attempt with date/user/result/notes/next follow-up | Absent | Absent | Absent | **MISSING** | No such component exists | Backend first |
| Follow-up queue | "Call these parents today" | Absent | Absent | `ReceptionToday.tsx` shows NEW admissions and today's registrations — **derived from `created_at`/`status`, not from follow-up dates** | **MISSING** | `ReceptionToday.tsx:142,151` | Backend first |
| Group recommendation screen | "12 preliminary registrations for Beehive Starter — consider opening a group" with Approve/Reject | Absent | Absent | Absent | **MISSING** | No screen | Backend first |
| Placement screens | Schedule test, record result, show recommended level | Absent | Absent | Absent | **MISSING** | Zero `placement` matches in `frontend/src` | GD-A5 first |
| Notes list | Notes are business history and must be readable | Notes persist | **No GET endpoint for notes** | Add-only textarea; created notes are never displayed | **PARTIAL** | `api/v1/admission.py` has no notes GET; `AdmissionDetail.tsx:131-140` | Add `GET /{id}/notes` + render |
| Registration Wizard | Preliminary registration → pipeline → confirmation | Bypassed | Uses students/enrollments/groups/finance | 5 steps ending in a contract + payment | **WRONG_MODEL** | `RegistrationWizard.tsx:28,150,167,214,224` | See §15 |
| Admission ↔ Enrollment link | Terminal ENROLLED should show the enrollment it produced | `student_id` stored, `enrollment_id` **not stored** | Response has no `enrollment_id` | Detail links to the *student*, not the enrollment | **PARTIAL** | `admission_requests` has no `enrollment_id` column; `AdmissionDetail.tsx:98-101` | Persist `enrollment_id` |

---

## 6. API AUDIT

| # | Endpoint | Permission | Product-Truth counterpart | Status |
|---|---|---|---|---|
| 1 | `GET /api/v1/admission-requests` | `admission.view` | ListAdmissionRequests | **EXACT** |
| 2 | `POST /api/v1/admission-requests` | `admission.create` | Preliminary Registration (partial capture) | **PARTIAL** |
| 3 | `GET /api/v1/admission-requests/{id}` | `admission.view` + ownership probe | GetAdmissionRequestById | **EXACT** |
| 4 | `POST /api/v1/admission-requests/{id}/cancel` | `admission.cancel` | RegistrationCancelled — **but no reason captured** | **PARTIAL** |
| 5 | `POST /api/v1/admission-requests/{id}/enroll` | `admission.enroll` | Stage 8 handoff — but requires the enrollment to already exist | **PARTIAL** |
| 6 | `POST /api/v1/admission-requests/{id}/notes` | `admission.create` | AdmissionNote creation | **PARTIAL** (no read side) |

**Endpoints that the Product Truth requires and that do not exist:** schedule contact, record contact, defer, decline, confirm, requeue, reschedule follow-up, list notes, list contact attempts, get demand/recommendations, approve/reject recommendation, request placement, record placement result, get recommended level, search guardians, attach student to guardian, list a guardian's children, get admission state history.

**Contract observations:**
- `AdmissionRequestCreate` uses `extra="forbid"` (`schemas/admission.py:19`) — a client cannot smuggle extra fields; any new capture field is a backend change.
- `status` is serialised as the raw enum token (`"NEW"`, `"CANCELLED"`) with no label field (`api/v1/admission.py:113`).
- `school_id` mirrors `tenant_id` verbatim (ADR-027 zero translation) — intentional.
- `version` is never exposed (ADR-028 P4) — intentional.
- **No pagination, no filtering, no sorting** on the list endpoint: `ListAdmissionRequestsHandler` returns `list_by_tenant()` in full (`handlers.py:435`). At pipeline scale this is a real problem; at 1 row it is invisible.

---

## 7. DATABASE AUDIT

| Product-Truth table | Exists in live DB | Evidence |
|---|---|---|
| `admission_requests` | **YES** (16 columns — see §2.2) | `\d admission_requests` |
| `admission_notes` | **YES** (0 rows) | `select count(*)` = 0 |
| `admission_contact_attempts` | **NO** | ADR-033 §11 explicitly refuses to create it; `information_schema` probe on `%contact%` returned 0 rows |
| `guardians` | **NO** | `%guardian%` probe → 0 rows |
| `persons` | **NO** | `%person%` probe → 0 rows |
| `placement_tests` / `placement_results` | **NO** | `%placement%` probe → 0 rows |
| `admission_state_history` | **NO** | No table; no migration |
| `recommendations` / demand tables | **NO** | No table; no migration |
| `parents` / `parent_student` | **NO** | `%parent%` probe → 0 rows |

**Column-level gaps on `admission_requests` versus the Product Truth:** no `preferred_schedule`, no `source`, no `desired_start_date`, no `deferred_until`, no `decline_reason`, no `cancel_reason`, no `enrollment_id`, no `guardian_id`, no `placement_required`, no `placement_result_id`, no `recommended_level_id`, no `next_follow_up_at`, no `assigned_to`.

**Migrations:** `a4e8c2f9b1d6_bcmp006_admission_greenfield.py` (creates the two tables and the `admissionstatus` enum) and `o7a5f3d1c9e2_admission_subject.py` (adds `subject_id`). Head `d4e5f6a7b8c9`; `alembic current` == head.

**Data reality:** the entire production Admission dataset is **one cancelled request and zero notes**. No conclusion about real-world usage can be drawn from the data, and no migration of existing admission data would be required by any future change.

---

## 8. GUARDIAN / FAMILY AUDIT

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| Guardian identity | Entity with an id | Two nullable strings on the request | Two nullable strings | Two text inputs | **WRONG_MODEL** | `guardian_data.py:11-19` | GD-A3 |
| Guardian → 1..N students | Supported and load-bearing (siblings derive from it) | Impossible — no guardian row to point at | Impossible | Impossible | **MISSING** | No `guardians` table; `students` carries its own `guardian_name`/`guardian_phone` | GD-A3 |
| Student → 1..N guardians (father/mother/other) | Supported | Impossible — one name, one phone | Impossible | Impossible | **MISSING** | Same | GD-A3 |
| Guardian search / reuse | "Attach a new child to an existing guardian" | Absent | Absent | Absent | **MISSING** | No search endpoint, no autocomplete in `AdmissionForm.tsx` | GD-A3 |
| Guardian context reusable across requests | Required (Rule 2) | Each request re-types the guardian; `AdmissionForm.tsx:90-91` copies from the student record when launched from StudentDetail — a one-way copy, not a link | Copy | Copy | **WRONG_MODEL** | `AdmissionForm.tsx:88-92` | GD-A3 |
| Sibling relationship | Derived from shared guardian | Does not exist anywhere in the system | — | — | **MISSING** | No sibling concept in any table, entity, or screen | GD-A3 |
| Family/household billing | Discussed in T1 for Finance | Not in Admission (correct — Admission must not own Finance) | — | — | **EXACT** (correctly out of scope for Admission) | Rule 18 | None in Admission |

**Note on ownership:** ADR-033 §4 assigns guardian data to the **Student BC** (`students.guardian_name` / `guardian_phone`) and forbids Admission from owning a guardian record. ADR-037 R-9 ("no guardian machinery") reinforces this. The Product Truth requires a guardian **identity** somewhere; the two ADRs together ensure it exists **nowhere**. This is registered as **CR-A3**.

---

## 9. PLACEMENT AUDIT

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| Placement test as a capability | Admission-listed capability (T1 line 138,402); Assessment-owned entity (blueprint) | Absent | Absent | Absent | **CONFLICT** + **MISSING** | See CR-A5 | GD-A5 |
| Program-aware placement requirement | `requires_placement_test` per Program | **No such column on `programs`** | Absent | Absent | **MISSING** | Transcript 127,083 / 130,340; live `programs` table has no such column | GD-A5 |
| Gate: cannot proceed past the relevant stage without placement | BR-005 of the original spec | No gate — `NEW → ENROLLED` needs only an existing enrollment row | No gate | No gate | **MISSING** | `handlers.py:294-319` | GD-A5 |
| Placement result storage | `PlacementResult` with score/level | Absent | Absent | Absent | **MISSING** | No table, no entity | GD-A5 |
| Recommended level | Produced by placement, does not auto-mutate enrollment | Absent — `level_id` is chosen manually at create time and is NOT NULL | Absent | Manual dropdown | **MISSING** | `AdmissionForm.tsx:218-226`; `admission_requests.level_id` NOT NULL | GD-A5 |
| Management visibility of results | Required | Absent | Absent | Absent | **MISSING** | — | GD-A5 |
| Placement re-evaluation | Discussed (transcript 126,289) | Absent | Absent | Absent | **MISSING** | — | Out of V1 scope; record only |
| Placement fee (500 DA) | Priced item in the price list | Absent | Absent | Absent | **MISSING** / **CONFLICT** | Transcript 41,621, 166,267 vs BR-102 "registration is free" | GD-A6 |

**The only placement-shaped artifact in the entire ERP** is the Enrollment status `WAITING_PLACEMENT` (`domains/enrollment/value_objects/enrollment_status.py:14`, `models/enrollment.py:14`, accepted as an `initial_status` at `api/v1/enrollments.py:106`). Nothing in Admission can set it, and no placement process can clear it. It is an orphaned state token inherited from the legacy enrollment model.

---

## 10. PIPELINE AUDIT

| Product-Truth state | Meaning | Exists today | Status |
|---|---|---|---|
| `NEW` | Registration captured | Yes | **EXACT** |
| `WAITING` | In the demand pool awaiting a group | No | **MISSING** |
| `CONTACT_SCHEDULED` | A call is booked | No | **MISSING** |
| `CONTACTED` | A call happened | No | **MISSING** |
| `DEFERRED` | "Call me next month" — stays in pool with a note | No | **MISSING** |
| `CONFIRMED` | Parent accepted; not yet enrolled | No | **MISSING** |
| `DECLINED` | Parent refused | No | **MISSING** |
| `CANCELLED` | Withdrawn | Yes | **EXACT** |
| `ENROLLED` | Terminal success | Yes | **PARTIAL** — reachable only by confirming an enrollment that already exists |

**Transition rules.** The Product Truth mandates no state skipping, `CANCELLED` reachable from any non-terminal state, terminal finality, immutable history, and a permanent append-only audit trail of `(from_state, to_state, timestamp, user_id, reason, metadata)`.

Today: terminal finality is enforced (`admission_status.py:26-30`, both terminals map to an empty frozenset, covered by `test_cancel_then_enroll_400`). Everything else is absent: there are no intermediate states to skip, `CANCELLED` is reachable only from `NEW`, and **no history of any kind is written** — `_transition()` overwrites `status` in place and bumps `version`.

**Consequence for BR-103 ("history is never deleted"):** the current model does not delete history; it never records it. A request that was cancelled after three failed calls and a request that was cancelled the same hour it was created are indistinguishable after the fact. Status: **MISSING**, not WRONG_MODEL — the rule is not violated by deletion, it is unimplementable.

---

## 11. CONTACT / FOLLOW-UP AUDIT

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| `ContactAttempt` record | date, user_id, result (reached / voicemail / no_answer / callback_requested), notes, next_follow_up | Absent | Absent | Absent | **MISSING** | `ADMISSION_DOMAIN_SPEC.md` entity table; ADR-033 §11 refuses the table | GD-A1 |
| Multiple attempts per person | BR-109 | Absent | Absent | Absent | **MISSING** | — | GD-A1 |
| Next follow-up date | Stage 6 field; drives the reception work queue | Absent | Absent | Absent | **MISSING** | — | GD-A1 |
| Contact retry policy | max_attempts 3, retry_interval_days 3, auto_escalate_after 3 | Absent | Absent | Absent | **MISSING** | `ADMISSION_PIPELINE.md` policy table | GD-A1 |
| Free-text notes | BR-108 | Exists (write-only) | POST only | Add-only | **PARTIAL** | §5 | Add read side |
| Reception work queue | "Call these 5 parents today" | Absent | Absent | `ReceptionToday.tsx` approximates with *new* admissions and *today's* registrations | **MISSING** | `ReceptionToday.tsx:142,151` — filters on `status === 'NEW'` and `isToday(created_at)` | GD-A1 |

The transcript is explicit that this is not a nice-to-have: the owner's example table of Waiting Pool entries is composed entirely of contact-derived notes ("wants the morning slot", "call after the exams", "waiting for his brother to register with him", "moved to another city"). The absence of `ContactAttempt` removes the operational substance of the pipeline.

---

## 12. GROUP RECOMMENDATION AUDIT

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| Demand aggregation by program/level | Count of waiting registrations per program+level | Absent | Absent | Absent | **MISSING** | No query, no handler | GD-A4 |
| Recommendation generation | `open_group`, `urgent_open_group`, `insufficient_demand`, `merge_suggestion`, `growth_trend` | Absent | Absent | Absent | **MISSING** | `ADMISSION_PIPELINE.md` recommendation table | GD-A4 |
| Recommendation thresholds | `min_for_recommendation` 8, `min_for_urgent` 15, `review_period_days` 7 | Absent | Absent | Absent | **MISSING** | Same | GD-A4 |
| Admission must NOT create groups (Rule 11) | Hard rule | **Honoured** — Admission has no group import, no group write | No group endpoint in the admission router | No group action on admission screens | **EXACT** | `api/v1/admission.py` imports no group repository | None |
| Admission must NOT assign teachers (Rule 12) | Hard rule | **Honoured** | — | — | **EXACT** | Same | None |
| `RecommendationGenerated` event | Designed event | Retired by ADR-033 §13 as a forbidden term | — | — | **CONFLICT** | ADR-033 §13 forbidden-terms table | GD-A4 |

The two prohibitions (Rules 11 and 12) are the only parts of the recommendation model that are correctly implemented — by omission. The system cannot create groups from Admission because Admission cannot do anything at all beyond capture, cancel, note, and confirm.

---

## 13. MANAGEMENT DECISION AUDIT

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| Explicit Management Decision step | Stage 5 — approve/delay/reject/merge/split; the decision always belongs to management | Absent | Absent | Absent | **MISSING** | No command, no state, no table | GD-A4 |
| "System recommends, management decides" (BD-052 / BR-104) | Foundational principle | Trivially satisfied — the system recommends nothing | n/a | n/a | **MISSING** | §12 | GD-A4 |
| Decision audit (who decided, when, why) | Implied by BR-103 | Absent | Absent | Absent | **MISSING** | No audit trail at all | GD-A4 |
| Decision-permission separation (management vs reception) | Implied by the two Work-Queue examples in T1 | Four flat permissions, no decision permission | `admission.view/create/cancel/enroll` | Same four | **MISSING** | `seed_identity_roles.py:148-151` | §16 |

---

## 14. ENROLLMENT HANDOFF AUDIT

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| Admission does not own enrollment persistence (Rule 17, BR-106) | Hard rule | **Honoured** — Admission never writes `students` or `enrollments`; the enrollment repository is used read-only as a probe | `POST /{id}/enroll` takes an existing `enrollment_id` | Select an existing enrollment | **EXACT** | `handlers.py:321-329` comment "frozen reader"; ADR-033 §8 | None |
| `EnrollmentRequested` as a *request* | Admission asks Enrollment to create membership (Stage 8) | **Inverted** — the event fires *after* the enrollment already exists, as a confirmation | Same | Same | **WRONG_MODEL** | `admission_request.py:122-161`: "Fires ONLY on confirmed enrollment intake"; ADR-033 R-3 | GD-A7 |
| Confirmation distinct from Enrollment | `CONFIRMED` precedes `ENROLLED` | Collapsed — no `CONFIRMED` state | Collapsed | Collapsed | **MISSING** | §10 | GD-A1 |
| Enrollment link preserved on the request | Terminal `ENROLLED` should reference the enrollment | `enrollment_id` is passed into the event but **never persisted** on the row | Not returned | Detail links to the student instead | **PARTIAL** | `admission_requests` column list; `AdmissionDetail.tsx:98-101` | Add `enrollment_id` column |
| Event consumers | Outbox-ready | `InMemoryEventPublisher` with zero subscribers | n/a | n/a | **PARTIAL** | `api/v1/admission.py:237` | Accept for V1 |

The direction of ownership is right and should be preserved. What is wrong is the *ordering*: the Product Truth has Admission produce an enrollment **request** that Enrollment fulfils; the implementation has the operator create the enrollment first through a different screen and then retroactively mark the admission as enrolled. In practice this makes the admission record a formality appended after the real work — which is exactly what the Registration Wizard demonstrates by skipping it entirely.

---

## 15. REGISTRATION WIZARD AUDIT

`frontend/src/screens/RegistrationWizard.tsx`, route `/intake/new` (`App.tsx:108`).

| Step | What it does | Endpoint | Product-Truth position |
|---|---|---|---|
| 1 Student | Creates a **Student** row directly, after a bounded client-side duplicate scan of up to 200 students | `POST /api/v1/students` | Product Truth: a preliminary registration creates **no student account** (ADM-000 Stage 2: "No student account yet") |
| 2 Academic | Creates an **Enrollment** | `POST /api/v1/enrollments` | Product Truth: enrollment comes after confirmation |
| 3 Group | Assigns a group | `POST /api/v1/enrollments/{id}/assign-group` | Product Truth: group membership is the last step |
| 4 Finance | Creates a contract and **records a payment** | `POST /finance/contracts`, then `POST /finance/invoices/{id}/payments` | Product Truth: **"Registration is FREE. No payment."** (Rules 4 and 19) |
| 5 Confirmation | Summary | — | — |

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| Wizard creates an admission request | Preliminary Registration is the entry point | n/a | n/a | **No admission call at all** | **MISSING** | `RegistrationWizard.tsx` imports no admission API; the file contains no `admission` symbol | GD-A8 |
| Wizard skips pipeline stages | Stages 3–7 | n/a | n/a | Skips Inquiry, Pipeline, Recommendation, Decision, Contact, Confirmation | **WRONG_MODEL** | `STEPS` constant, line 28 | GD-A8 |
| Wizard combines Admission and Enrollment | Must be separate (Rules 16, 17) | n/a | n/a | Combines Student + Enrollment + Group + Finance in one non-transactional sequence | **WRONG_MODEL** | Lines 107-237 | GD-A8 |
| Payment during registration | Forbidden for preliminary registration | Finance accepts it | `POST /finance/invoices/{id}/payments` | "Amount paid now (DA)" + method selector, lines 402-408 | **CONFLICT** | Blueprint V2 §10 says "Step 4 does NOT collect payment"; the wizard collects it | GD-A9 |
| Transactionality | Not specified | — | — | **None.** A failure at step 4 leaves an orphan Student + Enrollment + Group assignment with no contract | **PARTIAL** | Lines 214-233: on payment failure the contract already exists and the function returns `false` | Document as risk R-A3 |
| UUID exposure | Must not be shown | — | — | **Clean** — every selector renders `code · name`; no UUID rendered | **EXACT** | Lines 335-357 | None |
| Arabic name capture | Present in the real registration form | `students.first_name_ar`/`last_name_ar` exist | Supported | Captured (lines 290-291) | **EXACT** | — | None |

The wizard is the most-used registration surface and it is a complete parallel implementation of the student journey that bypasses the Admission BC. Two independent registration paths now exist (`/intake/new` and `/admissions/new`) with different data models and different outcomes.

---

## 16. PERMISSION / RBAC AUDIT

| Capability | Product Truth | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| Permission-gated endpoints | Required | All 6 gated | All 6 gated | Permission-driven UI | **EXACT** | `api/v1/admission.py:213,231,269,289,315,348`; `AdmissionDetail.tsx:16-18` | None |
| Reception vs Management separation | Reception contacts and registers; management decides | **Not modelled** — the same four codes cover both | Same | Same | **MISSING** | `seed_identity_roles.py:148-151` | Add decision permissions with GD-A4 |
| Teacher access to Admission | Not an admission actor | The Teacher role holds 8 canonical codes, **none of them `admission.*`** | No access | Nav item hidden | **EXACT** | Teacher permission set contains no admission code | None |
| Tenant isolation | Required | Enforced; cross-tenant read → 403, missing → 404 | Enforced | n/a | **EXACT** | `_probe_request_owned`; `test_get_foreign_id_403`, `test_cancel_foreign_tenant_404` | None |
| Permission for notes | Notes are business history | Reuses `admission.create` | Reuses | Reuses | **PARTIAL** | `api/v1/admission.py:348` | Consider a distinct code later |

---

## 17. UUID / HUMAN-READABLE UX AUDIT

| Surface | Finding | Status | Evidence |
|---|---|---|---|
| `AdmissionDetail` — Program | Renders the raw `program_id` UUID to the user | **WRONG_MODEL** | `AdmissionDetail.tsx:91` — `<DetailItem label="Program" value={admission.program_id} />` |
| `AdmissionDetail` — Level | Renders the raw `level_id` UUID | **WRONG_MODEL** | `AdmissionDetail.tsx:92` |
| `AdmissionDetail` — Subject | Not displayed at all despite being captured | **MISSING** | No `subject_id` row in the detail grid |
| Status token | Raw enum (`NEW`, `CANCELLED`) rendered via `StatusBadge`, no human label mapping | **PARTIAL** | `AdmissionDetail.tsx:90`; `api/v1/admission.py:113` returns `dto.status.value` |
| `AdmissionForm` selectors | Correct — every dropdown shows `code · name` | **EXACT** | `AdmissionForm.tsx:189,203,214,224` |
| `AdmissionsList` | No UUID rendered | **EXACT** | `AdmissionsList.tsx:66-88` |
| `RegistrationWizard` | No UUID rendered | **EXACT** | §15 |
| Arabic fields on admission | The Product Truth registration captures Arabic names; `AdmissionForm` has none (the wizard does) | **MISSING** | `AdmissionForm.tsx:158-227` has no `*_ar` inputs |
| Enrollment link from a terminal admission | Shows "View student", never the enrollment | **PARTIAL** | `AdmissionDetail.tsx:98-101` |

---

## 18. TEST COVERAGE AUDIT

| Area | Tests | What is covered | What is not |
|---|---|---|---|
| Domain | 19 | Aggregate creation, the 3-state transition map, terminal finality, VO bounds, version increment | No pipeline, no contact, no policy, no recommendation — because none exist |
| Application | 27 | All 4 commands, both queries, reference validation, failure mapping | Same |
| Infrastructure | 17 | Mapper round-trip, tenant scoping, version guard, delete guard | Same |
| Subject migration | 2 | `subject_id` column added and nullable | — |
| API | 23 | Authentication, all 4 permission gates, CRUD round-trip, 404/422/403 parity, subject match/mismatch, cancel-then-enroll 400, foreign-tenant cases | No pipeline transitions, no contact endpoints, no notes read-back |
| Frontend | 9 | Admission screens render, permission gating | No wizard↔admission integration test |

**Assessment:** the tests are of good quality and are thorough **for the model that exists**. Test coverage is therefore not a defect to fix — it is a faithful mirror of a reduced model. Every test would survive an extension of the model; none of them would catch its absence. There is **no test anywhere** asserting that a registration can be deferred, contacted, or confirmed, because no such behaviour is specified in code.

Status: **EXACT** against the shipped model, **MISSING** against the Product Truth.

---

## 19. SEED / DEMO DATA AUDIT

| Item | Finding | Status |
|---|---|---|
| Admission demo data | `seed_demo_data.py` contains zero admission references | **MISSING** |
| Admission permissions | 4 codes seeded idempotently | **EXACT** |
| Live admission rows | 1 request (CANCELLED), 0 notes | — |
| Consequence | No demo tenant can show an admission pipeline, a waiting pool, or a recommendation, because the data and the model both stop at "one cancelled lead" | **MISSING** |

---

## 20. DOCUMENTATION CONFLICT MATRIX

| ID | Conflict | Position A | Position B | Evidence | Resolution |
|---|---|---|---|---|---|
| **DC-0** | The mandated Product-Truth document does not exist | The audit mandate names `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` as a source | No such file exists in the workspace | Glob `**/*ADMISSION_PRODUCT_TRUTH*` → 0 files | **GOVERNANCE DECISION REQUIRED** — either the document was never written or it lives outside the repository. This report reconstructs Product Truth from T1/T2 instead |
| **CR-A1** | Pipeline legitimacy | T1/T2: the 9-state pipeline, contact history and deferral are the owner's stated business reality | ADR-033 R-6: "invented business process with no runtime counterpart"; states rejected, vocabulary frozen | Transcript region 190,349–191,442 vs `ADR-033 §7/§13` | **CONFLICT — GOVERNANCE DECISION REQUIRED.** ADR-033's premise (that the pipeline was invented) is contradicted by the primary source. Do not implement either side until ADR-033 is amended or upheld |
| **CR-A2** | `Person` entity | T2 `ADMISSION_DOMAIN_SPEC` OQ-001 resolves Person as an Entity | ADR-033 R-4 rejects it; the `Applicant` VO replaces it | `ADMISSION_BOUNDARY_REVIEW.md:42` vs `ADR-033 §2 R-4` | **CONFLICT — GOVERNANCE DECISION REQUIRED** |
| **CR-A3** | Guardian identity | T1: a guardian may have several children; siblings derive from the guardian. T2: Guardian is an Entity | ADR-033 R-4 rejects the Guardian entity and assigns guardian data to Student BC as two strings; ADR-037 R-9 forbids "guardian machinery" in Students | Transcript 122,227 and region 214,378–214,528; `ADMISSION_BOUNDARY_REVIEW.md:43` vs `ADR-033 §4` and ADR-037 R-9 | **CONFLICT — GOVERNANCE DECISION REQUIRED.** The combination leaves guardian identity owned by nobody |
| **CR-A4** | Recommendation service | T1/T2: demand aggregation and recommendation are Admission's reason to exist | ADR-033 §13 lists `RecommendationGenerated` as a forbidden term | `ADMISSION_PIPELINE.md` recommendation section vs `ADR-033 §13` | **CONFLICT — GOVERNANCE DECISION REQUIRED** |
| **CR-A5** | Placement ownership | Audit Rule 5 and T1 line 138,402: placement is an Admission capability | T2 `ADMISSION_DOMAIN_SPEC` §17 and transcript 152,367: `PlacementTest`/`PlacementResult` are Assessment BC entities consumed by Admission via `PlacementTestCompleted`; `PlacementPolicy` belongs to Program | Transcript 138,402 vs 152,367 / 135,299 | **CONFLICT — GOVERNANCE DECISION REQUIRED.** Three candidate owners (Admission / Assessment / Program) are each supported by primary text |
| **CR-A6** | Placement fee vs free registration | Price list: placement test 500 DA; "Placement Test Fees" is a revenue line | BR-102: preliminary registration is free, no payment | Transcript 41,621 / 166,267 vs 190,349 | **CONFLICT — GOVERNANCE DECISION REQUIRED.** These are reconcilable (the fee may attach to the test, not the registration) but no document states it |
| **CR-A7** | Aggregate name | T2 review proposed `AdmissionCase` over `AdmissionRequest` | Implementation and ADR-033 use `AdmissionRequest` | Transcript region 191,681 | Cosmetic. Recommend upholding `AdmissionRequest`; record as closed unless governance disagrees |
| **CR-A8** | Registration payment step | Blueprint V2 §10: "Step 4 does NOT collect payment" | `RegistrationWizard.tsx` collects "Amount paid now (DA)" and posts a payment | `EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` §10 vs `RegistrationWizard.tsx:402,224` | **CONFLICT — GOVERNANCE DECISION REQUIRED** (carried forward from `EDUNOVA_V3_PRODUCT_TRUTH_RECONCILIATION.md` CR-13; unchanged) |
| **CR-A9** | Historical implementation claim | Transcript 206,464: "Admission BC: Fully implemented (ADM-003 + ADM-004). 152 tests… Person, Guardian, ContactAttempt, AdmissionNote. 10 events. 3 tables." | ADR-033 §14 retires all of it as a never-wired "fictional island" | Transcript 206,464 vs `ADR-033 §1/§14` | **Resolved as HISTORICAL.** The 153-test island existed in source and was deleted; it never reached a database. Both statements are true at different times |
| **CR-A10** | `WAITING_PLACEMENT` enrollment status | Enrollment BC accepts `WAITING_PLACEMENT` as an initial status | No placement process exists that could set or clear it | `api/v1/enrollments.py:106` vs §9 | Orphaned token. Record; do not remove without an Enrollment-BC decision |

---

## 21. PRODUCT TRUTH vs CURRENT IMPLEMENTATION — MASTER MATRIX

The twenty rules from the audit mandate, each judged against evidence.

| # | Rule (Product Truth) | Current Backend | Current API | Current Frontend | Status | Evidence | Required Action |
|---|---|---|---|---|---|---|---|
| 1 | Guardian may have 1..N students | Two strings per request | Two strings | Two inputs | **MISSING** | §8 | GD-A3 |
| 2 | Guardian/family context reusable | Copied, never linked | Copied | Copied | **WRONG_MODEL** | `AdmissionForm.tsx:88-92` | GD-A3 |
| 3 | Preliminary Registration is free | No amount field on admission | No amount field | No amount field on `/admissions/new` | **EXACT** | `schemas/admission.py:18-30` | None |
| 4 | Preliminary Registration must NOT collect payment | Admission collects none | Admission collects none | **`/intake/new` step 4 collects payment** | **CONFLICT** | CR-A8; `RegistrationWizard.tsx:402` | GD-A9 |
| 5 | Placement is an Admission capability, not post-enrollment Assessment | Absent | Absent | Absent | **CONFLICT** + **MISSING** | CR-A5, §9 | GD-A5 |
| 6 | Placement is Program-aware | No `requires_placement_test` on `programs` | Absent | Absent | **MISSING** | §9 | GD-A5 |
| 7 | Placement gate blocks progress when required | No gate | No gate | No gate | **MISSING** | §9 | GD-A5 |
| 8 | Placement produces a result / recommended level | Absent | Absent | Absent | **MISSING** | §9 | GD-A5 |
| 9 | Recommendation does not auto-mutate Enrollment | Vacuously true (no recommendation exists) | — | — | **MISSING** | §12 | GD-A4 |
| 10 | System recommends; management decides | Vacuously true | — | — | **MISSING** | §13 | GD-A4 |
| 11 | Admission must NOT create Groups | Honoured | Honoured | Honoured | **EXACT** | `api/v1/admission.py` imports | None |
| 12 | Admission must NOT assign Teachers | Honoured | Honoured | Honoured | **EXACT** | Same | None |
| 13 | Contact History is first-class | Absent | Absent | Absent | **MISSING** | §11 | GD-A1 |
| 14 | Contact attempts carry date/user/result/notes/next follow-up | Absent | Absent | Absent | **MISSING** | §11 | GD-A1 |
| 15 | Deferred/declined/cancelled history never silently deleted | Nothing is deleted; nothing is recorded either | — | — | **MISSING** | §10 | GD-A1 |
| 16 | Enrollment remains its own domain | Honoured | Honoured | Honoured | **EXACT** | ADR-033 §8; `handlers.py:321-329` | None |
| 17 | Admission hands off rather than owning Enrollment persistence | Honoured in ownership, inverted in ordering | Confirmation-only | Select-existing | **PARTIAL** | §14 | GD-A7 |
| 18 | Admission must NOT own Finance | Honoured — no finance import in the admission tree | Honoured | Honoured on `/admissions/*` | **EXACT** | `api/v1/admission.py` imports | None |
| 19 | No payment during Preliminary Registration | Honoured in Admission | Honoured | **Violated by `/intake/new`** | **CONFLICT** | CR-A8 | GD-A9 |
| 20 | Do not invent scoring/discount/pricing/family-billing rules | No invented rules found in Admission | — | — | **EXACT** | Full read of the admission tree | None |

**Tally:** EXACT 7 · PARTIAL 1 · MISSING 8 · WRONG_MODEL 2 · CONFLICT 3 (Rules 4 and 19 are the same conflict counted on both rules; Rule 5 carries both CONFLICT and MISSING).

---

## 22. P0 / P1 / P2 CLASSIFICATION

### P0 — blocks any further Admission work

| ID | Item | Why P0 |
|---|---|---|
| **P0-A1** | Resolve CR-A1 (pipeline legitimacy) at governance | Every other Admission decision depends on whether the 9-state pipeline is in or out. ADR-033's stated premise is factually wrong; it must be amended or explicitly upheld with a corrected rationale |
| **P0-A2** | Resolve CR-A5 (placement ownership) | Three primary sources name three different owners. Implementing placement anywhere before this is decided guarantees rework |
| **P0-A3** | Resolve CR-A3 (guardian identity ownership) | Two ADRs together leave guardian identity owned by nobody, which makes the sibling model — and the family-billing model that depends on it — unbuildable |
| **P0-A4** | Decide the fate of the two parallel registration paths (CR-A8 / GD-A8) | `/intake/new` and `/admissions/new` produce different data. Reception staff are currently trained on the one that bypasses Admission |
| **P0-A5** | Locate or declare-absent `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` (DC-0) | A named authority that does not exist cannot govern |

### P1 — required for a credible Admission V1 once P0 is settled

| ID | Item |
|---|---|
| **P1-A1** | Append-only admission state history table + audit trail |
| **P1-A2** | `ContactAttempt` persistence, API, and reception follow-up queue |
| **P1-A3** | `GET /admission-requests/{id}/notes` and note rendering (notes are currently write-only) |
| **P1-A4** | Persist `enrollment_id` on the request and link to it from the detail screen |
| **P1-A5** | Replace raw `program_id`/`level_id` UUIDs on `AdmissionDetail` with human labels; display the captured Subject |
| **P1-A6** | Cancel/decline reason capture |
| **P1-A7** | List-endpoint pagination and status filtering |
| **P1-A8** | Human-readable status labels at the presentation boundary |

### P2 — valuable, not blocking

| ID | Item |
|---|---|
| **P2-A1** | Demand aggregation and recommendation surface |
| **P2-A2** | Admission KPIs (conversion rate, time-to-contact, deferral rate) |
| **P2-A3** | Preferred schedule and source capture |
| **P2-A4** | Arabic name capture on `AdmissionForm` (parity with the wizard) |
| **P2-A5** | Registration expiration policy (90-day auto-defer) |
| **P2-A6** | Admission demo/seed data |

---

## 23. BACKEND-REQUIRED CHANGES (not authorized — inventory only)

1. New PG enum values, or a replacement status type, for the pipeline states (`WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `DEFERRED`, `CONFIRMED`, `DECLINED`) — **blocked on P0-A1**. Adding values to an existing PG enum is constrained on PG < 16; a new type plus a column swap may be required.
2. New table `admission_state_history` (append-only: `from_state`, `to_state`, `occurred_at`, `user_id`, `reason`, `metadata`).
3. New table `admission_contact_attempts` (`admission_request_id`, `attempted_at`, `user_id`, `result`, `notes`, `next_follow_up_at`) — **directly contradicts ADR-033 §11**, so blocked on P0-A1.
4. Columns on `admission_requests`: `enrollment_id`, `cancel_reason`, `decline_reason`, `deferred_until`, `next_follow_up_at`, `preferred_schedule`, `source`.
5. Guardian identity: either a `guardians` table with a `guardian_students` link, or an agreed owning BC — **blocked on P0-A3**.
6. Placement: `requires_placement_test` on `programs`, plus placement result storage in whichever BC wins CR-A5 — **blocked on P0-A2**.
7. New commands: `ScheduleContact`, `RecordContact`, `Defer`, `Decline`, `Confirm`, `Requeue` — **every one of these names is on ADR-033's forbidden-terms list**, so blocked on P0-A1.
8. New queries: `ListNotes`, `ListContactAttempts`, `GetStateHistory`, `GetDemandByProgramLevel`.
9. New permissions for the management-decision boundary.
10. Pagination and filtering on `ListAdmissionRequests`.

---

## 24. FRONTEND-ONLY CHANGES (possible today, no backend needed)

| # | Change | Why it is frontend-only |
|---|---|---|
| 1 | Replace `program_id`/`level_id` UUIDs on `AdmissionDetail` with names | `/api/v1/programs` and `/api/v1/levels` are already fetched elsewhere; the lookup is a client concern |
| 2 | Display the captured Subject on `AdmissionDetail` | `subject_id` is already in the response payload |
| 3 | Human-readable status labels (`NEW` → "New request", `CANCELLED` → "Cancelled") | Presentation mapping only |
| 4 | Add Arabic name fields to `AdmissionForm` — **NOT frontend-only**: `AdmissionRequestCreate` is `extra="forbid"` | Listed explicitly to record that this requires a backend change |
| 5 | Show a clear "This registration collects no payment" affordance on `/admissions/new` | Copy only |
| 6 | Cross-link `/intake/new` and `/admissions/new` so staff understand that two paths exist | Copy and routing only |

Everything else in §22's P1 list requires backend work.

---

## 25. GOVERNANCE DECISIONS REQUIRED

| ID | Decision | Options | Blocks |
|---|---|---|---|
| **GD-A1** | Is the 9-state Admission pipeline part of EduNova V1? | (a) Amend ADR-033 and reinstate the pipeline, contact history and audit trail; (b) uphold ADR-033 and formally record that the owner's stated pipeline is out of V1 scope; (c) reinstate a reduced subset (`NEW`/`WAITING`/`CONTACTED`/`CONFIRMED`/`ENROLLED`/`CANCELLED`) | P0-A1, and transitively §23 items 1, 3, 7 |
| **GD-A2** | Is `Person` an entity or an embedded value object? | Entity / VO (status quo) | CR-A2 |
| **GD-A3** | Where does Guardian identity live? | (a) A new Guardian BC or table with a student link; (b) Student BC owns a guardian entity (requires amending ADR-037 R-9); (c) accept that guardian identity does not exist and that siblings and family billing are permanently out of scope | P0-A3, family billing, sibling discounts |
| **GD-A4** | Is demand recommendation + management decision in V1? | In / out / deferred | P2-A1, CR-A4 |
| **GD-A5** | Who owns Placement — Admission, Assessment, or Program (policy)? | Three options, all primary-source-supported | P0-A2, all of §9 |
| **GD-A6** | Is the placement test a paid item, and if so does that violate "registration is free"? | Fee attaches to the test (compatible) / no fee / registration is not free after all | CR-A6 |
| **GD-A7** | Should the handoff be request-then-create, or create-then-confirm (status quo)? | Either | §14 |
| **GD-A8** | Which registration path is canonical: `/intake/new` (wizard) or `/admissions/new` (admission request)? | Wizard becomes admission-backed / the admission form is retired / both retained with distinct purposes | P0-A4 |
| **GD-A9** | Does the registration wizard collect payment? | Yes (amend Blueprint V2 §10) / no (remove the step) | CR-A8, unchanged from CR-13 of the V3 reconciliation |
| **GD-A10** | Does `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` exist outside the repository? | Produce it / declare this report the baseline | DC-0 |

---

## 26. RISKS

| ID | Risk | Severity | Basis |
|---|---|---|---|
| **R-A1** | Building on ADR-033 as if its premise were sound will permanently encode a reduced product | High | CR-A1: the ADR's justification is contradicted by the primary source |
| **R-A2** | Two divergent registration paths in production means two data shapes for the same business event; reports and KPIs will disagree | High | §15 |
| **R-A3** | The wizard is non-transactional: a failure at the finance step leaves an orphan Student + Enrollment + Group assignment | High | `RegistrationWizard.tsx:214-233` |
| **R-A4** | No admission audit trail means cancellations and deferrals are unexplainable after the fact, and BR-103 cannot be demonstrated to an auditor | Medium | §10 |
| **R-A5** | Notes are write-only: staff will enter business history that no screen ever shows, and will conclude the feature is broken | Medium | §5, §11 |
| **R-A6** | Reinstating pipeline states requires a PG enum change; on PG < 16 this needs a type swap, not an `ALTER TYPE` | Medium | ADR-030 note carried into ADR-033 §11 |
| **R-A7** | Guardian data is duplicated between `admission_requests` and `students` with no link; the two will diverge | Medium | §8 |
| **R-A8** | `WAITING_PLACEMENT` is an enrollment state no process can produce or clear — a latent dead state | Low | CR-A10 |
| **R-A9** | The unpaginated admission list will degrade once the pipeline carries real volume | Low | §6 |
| **R-A10** | The audit's mandated source document does not exist, so future acts may cite an authority nobody can read | Medium | DC-0 |

---

## 27. RECOMMENDED IMPLEMENTATION ORDER (proposal only — not authorized)

| Step | Content | Precondition |
|---|---|---|
| **A0** | Governance session resolving GD-A1, GD-A3, GD-A5, GD-A8 (the four that block everything else) | This report |
| **A1** | Amend or uphold ADR-033 in writing, with a corrected evidentiary basis either way | A0 |
| **A2** | Frontend-only corrections from §24 items 1–3, 5, 6 (safe under any A0 outcome) | none |
| **A3** | `GET /{id}/notes` + note rendering; persist and expose `enrollment_id`; cancel-reason capture | A1 |
| **A4** | Admission state-history table and audit trail | GD-A1 = (a) or (c) |
| **A5** | Pipeline states + transition commands + tests | GD-A1 = (a) or (c) |
| **A6** | `ContactAttempt` + follow-up queue in reception | A5 |
| **A7** | Guardian identity and the student link | GD-A3 |
| **A8** | Placement, in the BC chosen by GD-A5, with the `requires_placement_test` program flag and the completion gate | GD-A5 |
| **A9** | Reconcile the registration wizard with Admission per GD-A8 | GD-A8 |
| **A10** | Demand aggregation, recommendation, management decision | GD-A4 |

---

## 28. ACCEPTANCE SCENARIOS (for whichever model governance ratifies)

| # | Scenario | Passes today |
|---|---|---|
| AS-1 | Reception registers a walk-in enquiry with guardian details and no payment is requested at any point | **Yes** on `/admissions/new`; **No** on `/intake/new` |
| AS-2 | A second child of the same guardian is registered by selecting the existing guardian | **No** |
| AS-3 | A parent says "call me next month"; the registration is deferred with a note and appears in next month's follow-up queue | **No** |
| AS-4 | Three contact attempts are logged with results, and the third escalates to a supervisor | **No** |
| AS-5 | A cancelled registration remains visible with its reason and its full state history | **No** — the row remains; the reason and the history never existed |
| AS-6 | Management sees "12 waiting for Beehive Starter" and approves opening a group; the system creates nothing on its own | **No** |
| AS-7 | A program requiring placement blocks confirmation until a placement result exists | **No** |
| AS-8 | A placement result yields a recommended level that management may override | **No** |
| AS-9 | A confirmed registration produces an enrollment request that the Enrollment BC fulfils, and the admission then shows the enrollment it produced | **Partially** — the enrollment must pre-exist, and the link is not shown |
| AS-10 | A teacher cannot see any admission data | **Yes** |
| AS-11 | A user from another tenant receives 403, not data, for a foreign admission id | **Yes** |
| AS-12 | No screen shows a UUID to an operator | **No** — `AdmissionDetail` shows two |

---

## 29. EXPLICIT NON-GOALS OF THIS ACT

- No source code, backend, frontend, database, migration, seed, test, API contract, or configuration was modified.
- No Guardian table was created. No Placement endpoint was created. No Admission state was modified. The Registration Wizard was not modified. Finance was not modified. Enrollment was not modified. The database was not written to.
- No conflict was silently resolved. Where two primary sources disagree, both are recorded and the decision is referred to governance.
- No business rule was invented. Every rule cited carries a source reference.
- No scoring algorithm, discount rule, pricing rule, or family-billing rule was proposed.
- The pre-existing dirty working tree (98 modified files, ~120 untracked entries) was left exactly as found. Nothing was reset, checked out, cleaned, stashed, staged, or committed.

---

## 30. FINAL VERDICT

**The shipped Admission bounded context is WRONG_MODEL against the Product Truth.**

It is a correct, well-tested, well-isolated implementation of a *different and much smaller* product than the one the owner described and the blueprint specified. Its engineering quality is high: tenant isolation, permission gating, concurrency guards, reference validation, and cross-BC ownership discipline are all done properly, and the two hard prohibitions the Product Truth cares most about — Admission must not create groups and must not assign teachers — are honoured. Nothing in the code needs to be repaired for correctness.

What is missing is the product. Seven of the nine pipeline states, the entire contact history, the follow-up mechanism, the demand recommendation, the management decision, the guardian identity, the sibling relationship, and the whole of placement are absent — and the governance act that removed most of them (ADR-033) rests on the claim that they were invented, which the owner's own transcript contradicts.

Two further facts must not be lost in the detail. First, the registration surface reception staff actually use bypasses Admission entirely and collects money during what the Product Truth defines as a free preliminary registration. Second, the entire production Admission dataset is one cancelled row — so there is no migration cost, and no operational reason, to defer the governance decisions in §25.

**IMPLEMENTATION IS NOT AUTHORIZED.** The evidence-based gap matrix is delivered. The next act is a governance session on GD-A1, GD-A3, GD-A5, and GD-A8 — not code.

---

## 31. FINANCE BOUNDARY AUDIT

**1 — What the original product requires.** Admission must not own Finance. Preliminary registration is free and takes no payment (BR-102; T1 transcript 190,349 — «التسجيل الأولي مجاني بالكامل»). Pricing, discounting and family billing are Finance/AR concerns (ADR-035) and are explicitly outside the scope of this act. Admission may hand a confirmed enrollment to Finance; it may not create, price, or collect anything.

**2 — What currently exists.** The boundary is clean *inside* the Admission bounded context, and clean in the reverse direction too:

- `backend/app/domains/admission/**` contains no finance, invoice, payment, fee, tuition or price reference. The only occurrences of the word "contract" are the repository-interface docstrings (`admission_request_repository.py:13`, `admission_note_repository.py:13`).
- `backend/app/api/v1/admission.py` — zero matches for finance/invoice/payment/contract/fee across all 365 lines.
- `backend/app/domains/finance/**` — zero matches for "admission". Finance has no admission foreign key, no admission-derived pricing, and no awareness that Admission exists.
- The enrollment-confirmation intake (`api/v1/admission.py:315`) accepts only `enrollment_id` and an optional `student_id` (`schemas/admission.py`, `EnrollmentConfirmationCreate`). No money crosses it.
- `admission_requests_table.py:21-48` has no monetary column of any kind.

The leak is not in Admission — it is in the surface a user actually registers through. `frontend/src/screens/RegistrationWizard.tsx` performs, in one non-transactional client-side sequence: `POST /api/v1/students` (line 150) → `POST /api/v1/enrollments` (line 167) → `POST /api/v1/enrollments/{id}/assign-group` (line 183) → `api.createContract(...)` (line 214) → `api.recordPayment(contract.invoices[0].id, ...)` (line 224). Registration and first payment are the same act in the UI, executed with no saga, no compensating action, and no server-side transaction. If the contract call fails after the enrollment call succeeds, the system is left with an enrolled, unbilled student and no record that the wizard failed.

**3 — Evidence.** `RegistrationWizard.tsx:150,167,183,214,224`; `api/v1/admission.py` (no finance symbols); `domains/finance/**` (no admission symbols); `admission_requests_table.py:21-48`.

**4 — Frontend-only, backend-required, or governance decision.** The Admission-side boundary needs no change. The wizard's finance coupling is **governance first** (is "register and pay in one screen" intended product behaviour, or an accident of implementation?), then **backend-required** (server-side orchestration) if governance wants it atomic. It cannot be fixed frontend-only without leaving the same partial-failure window.

**5 — Priority.** P1 for the wizard's non-transactional finance coupling. The Admission-side boundary itself is **not** a gap.

**6 — Recommended correction.** (a) Add a regression test asserting that the Admission BC imports nothing from `domains/finance` and writes no finance table — the boundary holds by convention today, with no test defending it. (b) Refer the wizard's register-plus-pay sequence to governance. (c) Resolve CR-A6 — the 500 DA placement-test fee versus "preliminary registration is free" — by stating in writing which act the fee attaches to. The two are reconcilable, but no document reconciles them, and this report does not invent the rule.

---

## 32. ARABIC IDENTITY AUDIT

**1 — What the original product requires.** The product is operated in Algeria, in Arabic and French. A person's Arabic name is part of their identity, not a translation of it, and is captured at first contact — which, in the target concept chain, is the Admission inquiry.

**2 — What currently exists.** Arabic identity is implemented end-to-end in the **Student** bounded context and is entirely absent from **Admission**.

Present in Student:

- Columns `first_name_ar` / `last_name_ar`, `String(100)`, nullable — `student_tables.py:66-67`.
- Domain entity fields and update path — `domains/student/entities/student.py:100-101,124-125,198-221`.
- Carried on `StudentCreated` / `StudentUpdated` — `events/student_created.py:22-23`, `events/student_updated.py:20-21`.
- Commands, DTOs, mapper, handlers, schemas, API — `commands.py:29-30,62-63`, `dtos.py:21-22`, `student_mapper.py:35-36,66-67`, `handlers.py:45-46,100-101,206-207,221-222`, `schemas/student.py:52-53,91-92,113-114`, `api/v1/students.py:110-111,243-244,299-300`.
- Four frontend surfaces capture or render it with correct `dir="rtl" lang="ar"`: `StudentForm.tsx:226-231`, `StudentDetail.tsx:397-398`, `StudentAccounts.tsx:282-283`, `RegistrationWizard.tsx:290-291,427-428`. One test asserts it (`StudentAccounts.test.tsx:98`).

Absent in Admission:

- `admission_requests_table.py:28-33` stores `first_name`, `last_name`, `email`, `phone`, `guardian_name`, `guardian_phone` — no `*_ar` column, for the applicant or the guardian.
- The `Applicant` and `GuardianData` value objects carry no Arabic field.
- `AdmissionRequestCreate` sets `model_config = ConfigDict(extra="forbid")` (`schemas/admission.py`), so a client that sends `first_name_ar` receives a 422. This gap is therefore **not** closable from the frontend.
- `AdmissionForm.tsx` has no Arabic input; `AdmissionsList.tsx:71` renders `{a.first_name} {a.last_name}` in Latin only.

The consequence is a data-loss seam: a person whose Arabic name is taken at the counter loses it if they arrive through Admission, and the enrollment-confirmation intake carries no Arabic name forward into the Student record either.

**3 — Evidence.** As cited; the two anchors are `student_tables.py:66-67` (present) against `admission_requests_table.py:28-33` (absent).

**4 — Frontend-only, backend-required, or governance decision.** **BACKEND_REQUIRED.** A migration adding nullable `String(100)` columns, then the value-object and mapper fields, then the schema fields, and only then the form inputs. `extra="forbid"` makes this ordering mandatory. No governance decision is needed — the Student BC already establishes the precedent.

**5 — Priority.** P1. Not P0, because it does not block the governance decisions that gate everything else, and it is additive and non-breaking once those are settled.

**6 — Recommended correction.** Mirror the Student BC field for field — same column names, same `String(100)` nullable shape, same `dir="rtl" lang="ar"` input treatment — so the enrollment handoff can copy the values across untransformed. Do not introduce a translation layer (ADR-027, zero translation). Do not make the fields required; the Student BC does not.

---

## 33. MAIN GAP MATRIX

Mandated 7-column format. One row per capability in the target concept chain and the verification checklist. Each row is the index entry for the full six-point treatment in the section named in its Evidence cell, or in §21.

| Capability | Product Truth | Current State | Evidence | Status | Priority | Required Action |
|---|---|---|---|---|---|---|
| Inquiry capture | Every inquiry is captured even if it never converts (BR-101) | `POST /admission-requests` creates a NEW request, but `program_id` and `level_id` are NOT NULL — an undecided inquiry cannot be recorded at all | `api/v1/admission.py:231`; `admission_requests_table.py:35-36` | PARTIAL | P1 | Allow capture without a committed program/level, or ratify that "inquiry" is a distinct pre-request concept |
| Preliminary registration is free | No payment is taken at preliminary registration (BR-102) | Holds. The Admission BC has zero finance references in either direction | §31; `domains/admission/**` and `domains/finance/**` greps | EXACT | — | Add a regression test defending the boundary (it holds by convention only) |
| Guardian → 1..N students | Guardian has identity and is reusable across children and across requests | Embedded value object: `guardian_name` + `guardian_phone`, copied per request. No guardian table, no identity, no reuse, no relationship type, no second guardian | `admission_requests_table.py:32-33`; `value_objects/guardian_data.py`; ADR-033 R-4 vs `ADMISSION_BOUNDARY_REVIEW.md:43` | WRONG_MODEL | P0 | Governance must resolve ADR-033 R-4 against the ratified spec before any guardian work. No table until then |
| Student linkage on conversion | Admission references the Student produced by enrollment | `student_id` nullable, set by `request_enrollment` | `entities/admission_request.py:138`; `admission_requests_table.py:42` | EXACT | — | None |
| Program-aware journey | Program drives placement policy and level | `program_id` / `level_id` are stored as reference identity; no policy is read or applied anywhere | `admission_requests_table.py:35-36` | PARTIAL | P1 | Define `PlacementPolicy` ownership in Program before Admission consumes it |
| Placement test | Admission triggers a placement test when the program requires one | Nothing exists: no entity, table, endpoint, event, or UI. The only token in the codebase is `WAITING_PLACEMENT` in the Enrollment BC, which no Admission path can set or clear | §9; grep `placement` over backend and frontend (the sole frontend hit is `replacement` in `LessonView.tsx`) | MISSING | P0 | Decide the owning context (CR-A5: Admission vs Assessment) before writing any code |
| Placement result | Placement produces a recorded result | Nothing | §9 | MISSING | P0 | Blocked on the same ownership decision |
| Recommended level | Placement yields a recommended level that does NOT auto-mutate enrollment | Nothing; level is chosen by hand at capture time | §9; `admission_requests_table.py:36` | MISSING | P0 | Blocked on the same ownership decision |
| Placement gate | Enrolling above the placed level requires an explicit override | The enrollment intake accepts any level with no check | `api/v1/admission.py:315` | MISSING | P1 | Specify the override actor and its audit record |
| Waiting pool / demand accumulation | Unconverted demand accumulates and is visible | No waiting concept. `NEW` is the only non-terminal state | `value_objects/admission_status.py:1-33` | MISSING | P0 | Blocked on the pipeline decision |
| Group / demand recommendation | System recommends `open_group` / `urgent_open_group` / `insufficient_demand` / `merge_suggestion` / `growth_trend`, and never creates groups | No recommendation surface exists, and ADR-033 §13 lists `RecommendationGenerated` as a forbidden term, while T1/T2 make recommendation Admission's reason to exist | §12; `ADMISSION_PIPELINE.md` vs `ADR-033 §13` | CONFLICT | P0 | Governance decision required. This is the largest single divergence in the audit |
| Admission must NOT create Groups | Hard prohibition | Upheld inside Admission — no group call anywhere in the BC. The Registration Wizard does assign a group, but from outside the Admission BC | §12; `RegistrationWizard.tsx:183` | EXACT | P2 | Keep; add a boundary test |
| Admission must NOT assign Teachers | Hard prohibition | Upheld — zero teacher references in the Admission BC | §12 | EXACT | — | None |
| Management decision | The system recommends; a human decides, and the decision is recorded | No decision entity, endpoint, or field. The only human acts available are cancel and enrollment confirmation | §13; `api/v1/admission.py:7-13` | MISSING | P1 | Blocked on the recommendation decision — a decision record is meaningless without something to decide on |
| Contact attempt / follow-up | First-class history: date, user, result, notes, next follow-up (BR-105, BR-109) | No entity or table. ADR-033 §11 states "no `admission_contact_attempts`". `AdmissionNote` is free text capped at 2000 chars, with no result, no outcome, and no next-follow-up date | §11; `ADR-033 §11`; `entities/admission_note.py:19` | CONFLICT | P0 | Governance decision required; the transcript records the owner specifying this behaviour in his own words |
| Follow-up queue | Reception works a queue driven by the next-follow-up date | `ReceptionToday` filters `status === 'NEW'` and "created today". No follow-up date exists to query | `ReceptionToday.tsx:142,151` | MISSING | P1 | Depends on the contact-attempt decision |
| Pipeline states | 9 states: NEW / WAITING / CONTACT_SCHEDULED / CONTACTED / DEFERRED / CONFIRMED / DECLINED / CANCELLED / ENROLLED | 3 states: NEW / ENROLLED / CANCELLED, justified in code as "invented process with no runtime counterpart" | `value_objects/admission_status.py:1-33` vs `ADMISSION_PIPELINE.md` (ADM-000) | CONFLICT | P0 | Governance decision required. Everything else in this matrix is downstream of it |
| Pipeline audit trail | Permanent append-only `(from_state, to_state, timestamp, user_id, reason, metadata)` (BR-103) | No history table. Only `version` and `updated_at` on the row; prior states are overwritten in place | `admission_requests_table.py:43-47` | MISSING | P0 | Blocked on the pipeline decision |
| Deferred / declined retention | Deferral, decline and cancellation are history and are never silently deleted | Deferral and decline cannot be expressed at all; cancellation is terminal and reasonless — the cancel endpoint takes no body | `api/v1/admission.py:289`; `AdmissionsList.tsx:8-9` | MISSING | P1 | Blocked on the pipeline decision |
| Confirmation | An explicit confirmation precedes enrollment | No CONFIRMED state; the enrollment-confirmation intake is the only forward transition | `value_objects/admission_status.py`; `api/v1/admission.py:315` | MISSING | P1 | Blocked on the pipeline decision |
| Enrollment handoff | Admission hands off; it does not own enrollment persistence | Holds exactly: the intake accepts an `enrollment_id` created elsewhere and only marks the request ENROLLED | `api/v1/admission.py:315`; `schemas/admission.py` (`EnrollmentConfirmationCreate`) | EXACT | — | Add a test asserting Admission writes no enrollment table |
| Finance boundary | Admission must not own Finance; no payment at preliminary registration | Clean inside Admission. The Registration Wizard, outside the BC, creates a contract and records a payment in the same non-transactional client-side sequence as student and enrollment creation | §31; `RegistrationWizard.tsx:214,224` | PARTIAL | P1 | Refer register-plus-pay to governance; server-side orchestration if it is to stay atomic |
| Registration Wizard | The wizard is the Admission intake surface | The wizard makes **zero** admission calls: students → enrollments → assign-group → contracts → payments | §15; `RegistrationWizard.tsx:150,167,183,214,224` | WRONG_MODEL | P0 | Governance must decide whether the wizard is Admission's UI or a separate direct-enrollment path. Two parallel intake paths exist today and neither knows about the other |
| Arabic identity | The Arabic name is part of identity and is captured at first contact | Complete in the Student BC (columns, events, API, four screens with `dir="rtl"`); wholly absent from Admission, and `extra="forbid"` blocks any frontend workaround | §32; `student_tables.py:66-67` vs `admission_requests_table.py:28-33`; `schemas/admission.py` | MISSING | P1 | Mirror the Student BC: migration → value object → mapper → schema → form |
| Human-readable identity (no UUID leaks) | Staff see people and codes, not identifiers | Admission has no request code; the list links `/admissions/<uuid>` and the detail screen is addressed by raw UUID. Students, by contrast, have `student_code` | §17; `AdmissionsList.tsx:76`; `admission_requests_table.py:24` | PARTIAL | P2 | Add a human-readable admission reference, mirroring `student_code` |
| Permissions / RBAC | Each capability is separately grantable | Four permissions exist and every endpoint is gated (`admission.view` / `create` / `cancel` / `enroll`), but the notes endpoint reuses `admission.create` — a user who may add notes must also be able to create requests | §16; `api/v1/admission.py:213,231,269,289,315,348` | PARTIAL | P2 | Split out an `admission.note` permission |
| Tenant isolation | Every read and write is tenant-scoped | Holds. `tenant_id` NOT NULL from day one (R-1), tenant-scoped write repositories, and an ownership probe that separates 404 from 403 | `admission_requests_table.py:25`; `api/v1/admission.py` `_probe_request_owned` | EXACT | — | None |
| Notes | Notes are permanent business history (BR-108) | `AdmissionNote` exists, append-only via `POST /{id}/notes`, capped at 2000 chars, with `created_by` | `entities/admission_note.py:19`; `api/v1/admission.py:348` | PARTIAL | P2 | Notes are the only surviving fragment of the contact model; do not let them stand in for it |
| Seed / demo data | The Admission journey is demonstrable | None. `seed_demo_data.py` seeds no admission data; the live database holds one CANCELLED request and zero notes | §19; `seed_demo_data.py` grep; read-only DB probe | MISSING | P1 | Seed the journey once the model is ratified — seeding the current 3-state model would entrench it |
| Tests | The pipeline is covered | Tests exist and pass, but they cover only the 3-state model and would need rewriting under any restored pipeline | §18 | PARTIAL | P1 | Do not extend the current tests before governance rules |
| `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` | Named by this mandate as the authoritative source | The file does not exist anywhere in the workspace | §0; Glob `**/*ADMISSION_PRODUCT_TRUTH*` → 0 files | UNKNOWN | P0 | Produce it, or point to where it lives. This report reconstructs Product Truth from T1/T2 in its place, which is a weaker basis for ratification |

**Tally (30 capabilities):** EXACT 6 · PARTIAL 8 · MISSING 11 · WRONG_MODEL 2 · CONFLICT 3 · UNKNOWN 1 · FRONTEND_ONLY 0 · BACKEND_ONLY 0.

Note the absence of FRONTEND_ONLY rows. Not one Admission gap in this matrix can be closed in the frontend alone: `AdmissionRequestCreate` forbids extra fields, and every missing capability needs a table, a state, or an endpoint that does not exist. The frontend-only items in §24 are presentation improvements to what already ships — they close none of these gaps.

---

## SAFETY VERIFICATION

Post-audit verification, executed read-only:

- `git status --porcelain` — the working tree contains exactly the same modified and untracked entries recorded at the start of this act. No entry was added, removed, or altered by this audit other than the creation of this single report file.
- `git diff --name-only` — unchanged from the pre-audit capture.
- `git diff --cached --name-only` — **empty**.
- `git log --oneline -1` — `b506d9d feat(frontend): add UX-03 reception workspace` — unchanged.
- `alembic heads` / `alembic current` — both `d4e5f6a7b8c9`. No migration was generated, applied, or downgraded.
- Database access was limited to `\d`, `SELECT count(*)`, and an `information_schema.tables` query. No INSERT, UPDATE, DELETE, or DDL was issued.

```
ADMISSION V2 RECONCILIATION = COMPLETE
CODE CHANGED = NO
DATABASE CHANGED = NO
MIGRATION CHANGED = NO
SEED CHANGED = NO
TESTS CHANGED = NO
STAGED = NONE
COMMIT = NONE
IMPLEMENTATION = NOT AUTHORIZED
STOP
```
