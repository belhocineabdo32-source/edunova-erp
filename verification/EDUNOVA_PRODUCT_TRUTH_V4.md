# EDUNOVA — PRODUCT TRUTH V4 (RECONSTRUCTION)

**Document type:** Canonical Product Truth reconstruction. Read-only. Not a plan, not an ADR, not a governance ruling.
**Mode:** READ-ONLY / RECONSTRUCTION ONLY. No application change.
**Date:** 2026-08-29 · **Branch:** `feat/frontend-ux-01` · **HEAD:** `b506d9d`
**Primary source:** `تعلم البرمجة باستخدام AI.txt` (5,933,008 bytes, 281,098 lines; decoded to `%TEMP%\_pt4_src.txt`, 4,490,244 chars, UTF-8, **outside the repository**). Byte offsets cited as `@N` refer to that decode and are reproducible.
**Supersedes for canonical reference:** `EDUNOVA_PRODUCT_TRUTH_V3.md` (retained; V4 reconciles against it, does not delete it).

---

## 0. HOW TO READ THIS DOCUMENT

### 0.1 Source hierarchy applied (mandate §SOURCE HIERARCHY)

1. Explicit later owner decisions
2. Ratified governance / Business Decisions (BD-*, OD-*, GD-*, GOV-*, PT-C*, R-*)
3. Ratified ADRs (021, 024, 025–045 on disk)
4. **Original product discussion — `تعلم البرمجة باستخدام AI.txt`** (never silently discarded)
5. Product Truth documents (V3 and its reconciliation)
6. Implementation reports (`verification/*`)
7. Current code (`backend/app`, `frontend/src`)
8. Tests

**The prime directive of this reconstruction:** where a later decision contradicts the original discussion, the original requirement is **preserved**, the conflict is **marked**, and the superseding decision is **identified**. The original is never deleted. Where nothing supersedes it, it is preserved as Product Vision / Product Truth.

### 0.2 Status vocabulary (no other value is used)

`CURRENT` · `IMPLEMENTED` · `PARTIAL` · `MISSING` · `OWNER_DECIDED` · `DEFERRED` · `FUTURE` · `SUPERSEDED` · `CONFLICT` · `NOT_DECIDED` · `UNKNOWN`

Additional literal used only where the mandate's §39 NO-INVENTION rule applies: **`NOT_DEFINED`** (the source defines no amount/percentage/threshold/formula/permission/precedence/ownership/lifecycle rule, and none is inferred).

### 0.3 The three product horizons (mandate §32)

- **CURRENT PILOT / V1** — what MAS Academy can run now. Governed by ADR-043 (frontend pilot), ADR-035 (Finance = AR only), ADR-032 (attendance), the Identity/tenant strategy (ADR-026/027), and the Identity V2 Decision Pack's open questions.
- **NEXT RELEASES** — designed and ratified in intent, scoped out of V1 (e.g. discounts, refunds workflow, the payer/billing-account model, teacher default scope).
- **FUTURE PLATFORM VISION** — the original long-term vision: Parent/Student/Teacher portals, mobile apps, AI assistant, LMS, marketplace, multi-campus, franchise, public API.

FUTURE is never rendered as CURRENT. IMPLEMENTED is never rendered as Product Truth on its own. DEFERRED is never rendered as DELETED.

### 0.4 Two load-bearing flags carried throughout

- **GUARDIAN (mandate §37)** — Guardian 1..N students, guardian identity, guardian account, and the Guardian Portal are a cross-domain dependency touching Admission, Student, Finance, Identity, Communication and the portal model. Tracked in §5 and the registers.
- **ATTENDANCE (mandate §38)** — Current recorder = Receptionist. Teacher does **not** currently hold `attendance.record`. A future authorized administrator **may** grant it (flexible RBAC). Architecture capability = YES, current Teacher authorization = NO, future configurable authorization = POSSIBLE. Tracked in §5-ATT and §29.

---

## 1. EDUNOVA CORE — Identity / Auth / RBAC / Multi-tenancy / Audit

| Capability | Source evidence | Status |
|---|---|---|
| Multi-tenant SaaS ("the most important point in the project") | `@15675` "ميزة الـ Multi-Tenant هذه أهم نقطة"; every record scoped to a School (`schools`, then `users/students/...`). Ratified as ADR-027 (tenant = School, 1:1). | `IMPLEMENTED` (tenant resolved server-side from JWT; `POST /tenants/switch` re-issues token) |
| JWT + Refresh Token authentication | `@15472` stack table "Authentication | JWT + Refresh Token". Ratified TECH-003 (login-time claim snapshot). | `IMPLEMENTED` |
| Roles / Permissions / role_permissions / user_roles | `@396969` "roles / permissions / role_permissions / user_roles" with `Super Admin / School Admin / Teacher / Student / Parent / Accountant / Receptionist`. | `PARTIAL` — RBAC engine `IMPLEMENTED` (permission-driven, 234 `require_*` sites, 0 role gates in business logic); only 3 roles seeded (`super_admin`, `School Admin`, `Teacher`) — see D-1 (Identity V2 Decision Pack) |
| Permission model = Module / Action / Resource / **Scope** | `@` discovery questionnaire "Module / Action / Resource / Scope: School / Campus / Academic Year / Department / Student Group"; answer "Permissions ✓ Complete — … Scope granularity". | `PARTIAL` — `PermissionCode` = `family.action` exists; **Scope dimension is MISSING in code** (effective permissions are a flat union, no scope). See D-3 |
| Multi-role users, temporary / inherited / delegated / default roles | `@` "Role Management ✓ Complete — Multiple roles, temporary, inherited, delegated, default roles". | `PARTIAL` — multi-role union `IMPLEMENTED`; temporary/inherited/delegated/default = `MISSING` / `NOT_DECIDED` |
| Audit — "every important action is traceable" | `@1417896` Success Criteria "Every important action is traceable"; `@` proposed Identity decision 5 "audit-log every sensitive operation". Owner assent to the six Identity decisions **not evidenced** → `UNKNOWN`. | `PARTIAL` — `AuditInfo` on aggregates `IMPLEMENTED`; a dedicated audit-log surface = `MISSING` |
| Users CRUD | `@396969` `POST/GET/PUT/DELETE /users`. | `IMPLEMENTED` |
| Role = template, admin may customize permissions | `@3581954` "إذن الـ Role هو **قالب**، ويمكن للإدارة تخصيص الصلاحيات حسب الحاجة". | `OWNER_DECIDED` (intent) / role-editing UI = `PARTIAL` |

**Blocking decisions:** the canonical role set, the principal→teacher link, the scope model, the multi-role landing model, and the Operations Center are the five open questions of `EDUNOVA_IDENTITY_V2_DECISION_PACK.md` (D-1…D-5). V4 does not re-decide them.

---

## 2. PEOPLE / IDENTITY OWNERSHIP — Person / Student / Guardian / Teacher / Employee / User

| Concept | Source evidence | Status |
|---|---|---|
| **Person** as the root of the account lifecycle | `@` lifecycle `Person ↓ Admission/HR ↓ Create User ↓ Assign Role ↓ Activate ↓ First Login ↓ … ↓ Deactivate ↓ Archive` — the User is created **from** a Person. | `MISSING` in code (no `Person` aggregate; `identity_users.person_id` exists but is never populated / not exposed). `NOT_DECIDED` per D-2 |
| Person / User distinction | Same lifecycle: a Person may exist without a User; a Guardian becomes a User only when an account is created. | `OWNER_DECIDED` (intent) / model `MISSING` |
| Student (People domain) | `@1269362` People Domain `Student / Teacher / Parent / Employee`; `@598255` students table design. | `IMPLEMENTED` (Student aggregate, ADR-037) |
| Guardian | `@1269362` "Parent" in People domain; ADR-037 §18 rulings. | `IMPLEMENTED` as a Student-BC entity + link table (see §5) |
| Teacher | People domain + ADR-041 (teacher domain). `teachers.user_id` = **legacy** anchor FK (ADR-041 RT-4). | `IMPLEMENTED` as a record; **not** an Identity principal — see D-2 |
| Employee | `@1269362` People domain "Employee"; `@437067` HR Sprint "Employees / Payroll / Vacations / Contracts". | `FUTURE` (HR BC) — no Employee aggregate today |
| User (Identity) | `@396969` Users CRUD; ADR-026 Identity BC. | `IMPLEMENTED` |
| **Ownership by Admission / HR / Identity** | Lifecycle: Admission/HR creates the Person; Identity owns the User + roles. | `NOT_DECIDED` — cross-BC ownership of the Person→Teacher link is a D-2 / ADR-020 question |

---

## 3. ADMISSION (complete original model preserved)

**Primary evidence:** `@2902875` the real lifecycle begins at Admission, not Student/Group: "شخص يأتي ↓ نجمع معلوماته ↓ Preliminary Registration ↓ Program Level ↓ Waiting Pool ↓ الإدارة تراقب ↓ إذا بلغ العدد ↓ Create Group ↓ Assign Teacher ↓ Assign Schedule". `@2921454` Admission became a **Mini-CRM** (Leads / Follow-up / Notes / Contact Attempts / Conversion). `@2924909` Stage 3 pipeline states; `@2925115` Stages 4–5.

**Original full model (preserved verbatim as required):** Inquiry · Lead · Preliminary Registration · Guardian/Family Context · Student · Program Interest · Desired Level · Preferred Schedule · Placement Test · Placement Result · Recommended Level · Waiting Pool · Contact History · Follow-up · Demand Analysis · Group Recommendation · Management Decision · Confirmation · Enrollment Request · Enrollment.

**States (preserved):** `NEW · WAITING · CONTACT_SCHEDULED · CONTACTED · DEFERRED · CONFIRMED · DECLINED · CANCELLED · ENROLLED`.

**Three preserved invariants (verbatim from source):**
- "**History is never deleted.**" (`@2924909`)
- "**The system NEVER creates groups automatically.**" (`@2925115`) → "Management may Open Group / Delay / Reject / Merge demand / Open multiple / Split existing. The decision always belongs to management."
- "**System recommends; management decides.**" (`@2677108` "System recommends. Management decides.")

| Element | Status |
|---|---|
| Pipeline states `NEW…ENROLLED` (all 9) | `IMPLEMENTED` — `admission_status.py` carries all nine verbatim, with the OD-1 §19.4 transition matrix; DEFERRED/DECLINED/CANCELLED retained in history |
| Preliminary registration / Mini-CRM (follow-up, contact attempts, notes) | `IMPLEMENTED` — `AdmissionsList`, `AdmissionDetail`, `admissionFollowUp.ts`; `/follow-ups` answers "one day at a time" (Operations-Center overdue queue deferred, GOV-07) |
| Placement Test / Result / Recommended Level | `PARTIAL` — placement test entity exists (`admission/entities/placement_test.py`); scoring thresholds `NOT_DEFINED` (source gives per-subject `passing_score` config only) |
| Demand Analysis → Group Recommendation | `PARTIAL` — recommendation is advisory; "12 preliminary registrations → consider opening a group" is a computed hint, not an action |
| Management Decision → Confirmation → Enrollment Request | `IMPLEMENTED` — `admission.decide` (ADR-033 §19.7), enrollment requested via event `enrollment_requested` |
| Guardian/Family context reuse in admission | `IMPLEMENTED` — ACT-27 guardian search & reuse (`AdmissionGuardianReference`) |

---

## 4. GUARDIAN / FAMILY (load-bearing — mandate §4, §37)

**Business requirement (preserved):** a guardian may have 1..N students; the system supports existing-guardian search, children visibility, adding another child, and a reusable guardian context. `@3582072` "Parent محمد ↓ Children: أحمد / سارة / يوسف — ولي الأمر يدخل بحساب واحد فقط ومن خلاله يرى جميع أبنائه".

**Four distinct models kept separate (mandate §4):**

| Model | Source evidence | Status |
|---|---|---|
| **Business requirement** — guardian 1..N students, reuse, add-a-child | `@3582072`; `@1964454` `BR-001 Parent can have multiple students`. | `IMPLEMENTED` (business flow) |
| **Identity model** — guardian 1..N students, and **student 1..N guardians** | `@1964454` `BR-002 Student can have multiple guardians`. ADR-037 §18.2 ruling 2: "the link table is not one option … both directions representable". | `IMPLEMENTED` — `StudentGuardian` link aggregate (`student_guardian.py`), migration `act26_guardian_identity_and_link` |
| **Persistence model** (do NOT invent) | ADR-037 §18: `Guardian` is a Student-BC entity; the link is a table carrying a `GuardianRelationship` kind; "**Nothing ranks the links of one student. No `is_primary`, no `family_id`, no stored count**" (OD-3). | `IMPLEMENTED` as described — **but see CONFLICT-G1** |
| **Portal access model** | `@3582231` guardian account auto-created at admission (`Username = Phone`, temp password, SMS/Email); Guardian Portal in Long-Term Vision. | `FUTURE` (portal) / account-provisioning `NOT_DECIDED` |
| **Payer model** | `@3300206` "الطالب ليس هو الزبون … الذي يدفع هو Belhocine Family → Billing Account / Family Account". | `SUPERSEDED` for V1 by ADR-035 (no BillingAccount) — see §12 and CONFLICT-F1 |

**Multiple guardians per student — explicitly investigated (mandate §4):** the source **does** support it — `@1964454` `BR-002 Student can have multiple guardians`, `BR-003 One guardian must be Primary`, `BR-004 Guardian phone must be unique per school`.

**CONFLICT-G1 (load-bearing):** the source's `BR-003 One guardian must be Primary` and `BR-004 phone unique per school` conflict with the ratified persistence model (ADR-037 §18 / OD-3), which deliberately has **no `is_primary` ranking**, no `family_id`, and (per the guardian aggregate docstring) no uniqueness ranking. Recorded in the conflict register; original requirement preserved, superseding decision = OD-3 / ADR-037 §18.

**Guardian Portal access scope investigated (mandate §4):** the source (`@4816` تطبيق الولي; `@3576861` Parent role) says a guardian may see: children (own only), attendance/absence, results/grades, schedule, financial balance & payments, notifications, homework/files download, and message the administration. All are `FUTURE` (Guardian Portal / mobile), none `CURRENT`.

---

## 5. ATTENDANCE (load-bearing policy — mandate §5, §38)

**Owner policy, recorded with the mandated distinction:**

| Dimension | Value | Source |
|---|---|---|
| CURRENT recorder | **Receptionist records attendance** | `@` Attendance Actor decision; `@11437600` Receptionist duties "record attendance"; chat "record lesson progress **وليس الحضور حسب قراراتنا السابقة**" (attendance moved away from teacher) |
| Current Teacher authorization | **Teacher does NOT hold `attendance.record`** | Seed `Teacher` role = `students.view, students.update, teachers.view, attendance.view, teaching.view, teaching.update` — `attendance.view` only |
| Architecture capability | **YES** — RBAC is permission-driven; `attendance.record` is grantable to any role | `PermissionCode` has no whitelist; `@3581954` "Attendance (إذا مُنحت له)" — teacher may get it *if granted* |
| Future configurable authorization | **POSSIBLE** — a future authorized admin MAY grant `attendance.record` to Teacher | Same |

**Do NOT interpret architectural capability as current authorization** (mandate §5). Recorded explicitly:
`Architecture capability = YES · Current Teacher authorization = NO · Future configurable authorization = POSSIBLE`.

| Capability | Status |
|---|---|
| Attendance anchored to learning sessions | `IMPLEMENTED` (ADR-032; anchored to `learning_sessions`) |
| Receptionist records attendance | `CURRENT` / `IMPLEMENTED` (bounded roster ACT-10, atomic bulk register ACT-12) |
| Teacher records attendance | `MISSING` by policy (not a defect) — `POSSIBLE` future grant |
| Attendance threshold (`attendance_required 80%`) | `IMPLEMENTED` as **configuration** (per-subject JSON `@1226268`), not a hard rule — see §28 |

---

## 6. ENROLLMENT

**Primary evidence:** `@2183436` "Enrollment = عقد الدراسة (Study Contract) … Aggregate Root = Enrollment { Student, Program, Level, … }"; `@733293` a new Enrollment is created on level/group change (never mutate the old one) "so history is never lost"; `@736345` Promotion is an independent operation, not a group edit.

| Lifecycle element | Source | Status |
|---|---|---|
| Enrollment owns membership; Admission **requests** enrollment | ADR-029; admission event `enrollment_requested` | `IMPLEMENTED` |
| Group assignment | `@2902875` "Assign to Group" | `IMPLEMENTED` |
| Activation / Pause / Resume | `@1269362` "Suspension"; `@2002385` "تجميد الدراسة ثم استئنافها" | `PARTIAL` — enrollment states exist; pause/resume verbs `PARTIAL` |
| Transfer (group→group, level→level) | `@2002385` Student Transfer Workflow; `@733293` new Enrollment #128 | `PARTIAL` |
| Promotion | `@736345` "ترقية إلى المستوى التالي": close current enrollment, open next | `PARTIAL` / intent `OWNER_DECIDED` |
| Completion / Graduation | `@1269362` "Graduation" | `PARTIAL` |
| Withdrawal / Cancellation | `@1269362` "Withdrawal" | `PARTIAL` |
| "New enrollment, never mutate old" invariant | `@733293` | `OWNER_DECIDED` (preserved as Product Truth) |

---

## 7. GROUPS

**Primary evidence:** `@1223751` "الفوج هو الوحدة الأساسية"; group = { Level, Teacher, Schedule, Students, Capacity }; `@2925115` groups are opened by **management decision only**, never automatically.

| Element | Source | Status |
|---|---|---|
| Group lifecycle | ADR-030 (group domain) | `IMPLEMENTED` |
| Students / capacity | `@1223751` | `IMPLEMENTED` |
| Teacher assignment | ADR-041 / `teacher_assignment` domain; ACT-28 | `IMPLEMENTED` |
| Academic path (Level/Program) | `@1223751` | `IMPLEMENTED` |
| Schedule link | `scheduling` domain | `PARTIAL` (interim — see §9) |
| Operational role & boundary with Admission | `@2925115` Admission recommends demand; management opens the group; Group ≠ Admission | `OWNER_DECIDED` boundary |
| System never auto-creates groups | `@2925115` | `OWNER_DECIDED` (invariant preserved) |

---

## 8. TEACHER

| Capability | Source | Status |
|---|---|---|
| Teacher identity (as a record) | ADR-041 | `IMPLEMENTED` |
| Teacher as Identity principal (login) | D-2 open | `NOT_DECIDED` / `MISSING` by construction |
| Teacher assignment to groups | `teacher_assignment`, ACT-28 | `IMPLEMENTED` |
| **Teacher workspace / My Groups / My Students / My Schedule** | `@3576861` "Teacher: رؤية مجموعاته … الاطلاع على جدوله"; `@1933819` Teacher dashboard | `MISSING` — no workspace system (every principal → `/dashboard`); default "my lessons" is UX-only (S-4) and blocked on D-2 (ACT-08) |
| Attendance policy | §5 above | Teacher = view-only `CURRENT` |
| Assessment / grades entry | `@3576861` "إدخال العلامات" | `IMPLEMENTED` (assessment domain) — actor authorization per RBAC |
| Homework / lesson management | `@5018` "رفع الدروس والواجبات"; teaching domain | `PARTIAL` — teaching progress `IMPLEMENTED`; homework upload = `FUTURE` (teacher app) |
| Future compensation | §12 / §23 | `FUTURE` (HR/payroll) |

---

## 9. SCHEDULE

**CURRENT (interim):** a schedule **view** over sessions (`Schedule.tsx`; `GET /lessons?teacher_id=` exists; `scheduling` domain has `schedule`, `session`, `time_slot`, `holiday`, `room_replacement`, `teacher_replacement`, `makeup_session`, `carry_forward`, `session_cancelled` events, `session_conflict` exception, `schedule_policy`, `holiday_policy`).

| Future / undecided element (mandate §9) | Source | Status |
|---|---|---|
| Recurrence | source: 0 hits for "recurrence" | `NOT_DEFINED` |
| Rooms as first-class resources | `@263689` `classroom.py` exists; "room" mostly incidental | `PARTIAL` — `room_replacement` event exists; room-as-resource scheduling `NOT_DECIDED` |
| Holidays | `holiday.py`, `holiday_policy.py` | `PARTIAL` (entities exist) |
| Cancellations | `session_cancelled` event | `PARTIAL` |
| Make-up sessions | `@2002385` Make-up Session Workflow ("does an absent student get one? how booked/recorded?" — questions, not rules); `makeup_session_created` event | `PARTIAL` entity / rules `NOT_DEFINED` |
| Conflict detection | `session_conflict` exception | `PARTIAL` |
| Schedule generation | `sessions_generated` event | `PARTIAL` |
| Dedicated Scheduling BC | present as `scheduling` domain | `PARTIAL` — entities exist; a full scheduling engine is `FUTURE` |

**No scheduling rules invented.** Where the source poses make-up/recurrence as open questions, status = `NOT_DEFINED`.

---

## 10. ASSESSMENT (kept separate from Placement)

| Element | Source | Status |
|---|---|---|
| Grades / marks / evaluation | `@437067` "Marks / Grades / Transcripts / Report Cards"; ADR-034 | `IMPLEMENTED` (assessment domain) |
| Progress / teaching progress | teaching domain, ADR-042 | `IMPLEMENTED` |
| Post-enrollment assessment | assessment domain | `IMPLEMENTED` |
| Unit test / summative / final per book | `@2033924` "كل وحدة عندها test و كاين samative test و final test" | `PARTIAL` — assessment plans configurable; specific cadence = per-catalog config |

**Assessment ≠ Placement:** placement (§11) determines entry level; assessment measures progress after enrollment. Kept distinct as mandated.

---

## 11. PLACEMENT

| Element | Source | Status |
|---|---|---|
| Placement test flagged per subject | `@1226268` `placement_test: true`, `passing_score: 60` (config) | `PARTIAL` |
| Placement result → recommended level | admission placement entity | `PARTIAL` |
| Program-aware prerequisite | source: level ordering within program (`@1223751`) | `PARTIAL` |
| Level override where authorized | `@2002385` "Placement Re-evaluation Workflow" (posed as workflow, not rule) | `NOT_DEFINED` (no override rule specified) |
| Scoring thresholds | only per-subject `passing_score` config exists | `NOT_DEFINED` (no invented thresholds) |

---

## 12. FINANCE

**This is the most heavily reconstructed area, because the original design and the V1 implementation diverge deliberately.**

**Original design (preserved) — `@3300206`–`@3311145`:**
- The **student is not the customer**; the payer is the **Family / Billing Account** ("Belhocine Family").
- `Billing Account (Family Account) ↓ Study Contract per child ↓ Invoices ↓ Payments ↓ Payment Allocations`.
- A single payment (e.g. 10,000 DZD) is **allocated** across siblings' contracts; supports partial payment, prepayment, discounts, carry-over balance, sponsor/company/association payer.
- Finance actors frozen (`@3311145` FIN-000): `Billing Account · Student · Guardian · Study Contract · Cashier · Administrator`.
- Finance documents frozen: `Invoice · Receipt · Payment · Payment Allocation · Credit Note · Refund`.
- Pricing items (`@1443257`): Course Price · Registration Fee · Books · Learning Materials · Exams · Certificates · Administrative Fees · Other. "The academy decides which items apply."
- Discounts (`@1443257`): Percentage · Fixed · Early Registration · **Sibling** · Employee · Scholarship · Promotional · Voucher — "each stored separately, history never lost."
- Scholarships: 100/75/50/25/custom %.
- Group financial independence (`@1429388`): a Group may define Registration Fee / Monthly Fee / Discount Policy / Max Installments; else academy defaults.

**V1 implementation (ADR-035 / ADR-040):** Finance = **Accounts Receivable only** — `FinancialContract + Invoice + Payment` (+ refund *recording* only, ADR-040). The finance package docstring states the rejected concepts explicitly: "**no BillingAccount, no CashSession, no ledger, no general ledger, no accounting, no refund workflow, no payment requests, no credit transfers, no discounts, no receipts, no session accounting** — zero production evidence."

| Element | Original | V1 status |
|---|---|---|
| Contracts (Study Contract) | Aggregate per child | `IMPLEMENTED` as `FinancialContract` |
| Invoices | frozen document | `IMPLEMENTED` |
| Payments | frozen document | `IMPLEMENTED` |
| Receipts | frozen document | `SUPERSEDED` in V1 (ADR-035 "no receipts") — `FUTURE` |
| Refunds | frozen document | `PARTIAL` — recording only (ADR-040), no workflow |
| **Billing / Family Account (payer model)** | core of Finance | **`SUPERSEDED` for V1** (ADR-035 "no BillingAccount") → CONFLICT-F1; preserved as NEXT/FUTURE |
| **Payment Allocation** (siblings, partial, prepay) | core of Finance | `SUPERSEDED` for V1 (ADR-035 "no … allocations") → CONFLICT-F1 |
| Discounts (incl. sibling, scholarship) | 8 types | `SUPERSEDED` for V1 (ADR-035 "no discounts") — `FUTURE` |
| Registration fee / tuition / pricing items | academy-configurable | `PARTIAL` — contract carries amount; itemized pricing = `FUTURE` |
| Outstanding balances | derived | `IMPLEMENTED` (from invoices/payments) |
| Billing cadence / installments | group-defined | `NOT_DEFINED` in V1 |
| Financial accounts / Treasury / Cash box | Financial Officer manages الصندوق | `FUTURE` (ADR-035 "no CashSession") |
| Expenses | `@437067` HR/Finance | `FUTURE` |
| Compensation / Payroll | `@1435011` salary from Teacher Assignments; "changing teacher never changes historical payroll" | `FUTURE` (HR BC) — payroll model preserved as vision |
| Family billing / sibling discounts / payer model | `@3300764` | `SUPERSEDED` for V1 → `FUTURE`; preserved |

**CONFLICT-F1 (load-bearing):** the original Finance heart (Billing/Family Account + Payment Allocation + Discounts) is explicitly rejected by ADR-035 for V1 as having "zero production evidence." Original requirement **preserved as NEXT/FUTURE**; superseding decision = ADR-035. **No unresolved financial rule invented** — installments, cadence, and itemized pricing are `NOT_DEFINED` where the source leaves them open.

---

## 13. BOOKS / ACADEMIC CATALOG

**Primary evidence:** `@1223751` Program → Levels → curriculum (Family & Friends, Les Loustics, Édito); `@2033924` "Family and friends 2nd … نقسم هذا الكتاب على 2 … فيه 3 كتب: grammar book, work book, class book, يدفع عليه 1000 دج، كل وحدة عندها test، summative test، و final test".

| Element | Source | Status |
|---|---|---|
| Program / Curriculum / Level / Subject | `@1223751`; ADR-031 (program), ADR-036 (subject), ADR-044 (config-driven academic model) | `IMPLEMENTED` |
| Books / Packages | `@2033924`; ADR-044 Phase 2 (books configuration); `BookProduct`, `BookPackage`, `SourceBook` screens | `IMPLEMENTED` |
| Book = component set (grammar / work / class book) | `@2033924` | `IMPLEMENTED` (source books + packages) |
| **"Grammar Friends is a Grammar Book inside Family & Friends, NOT a Program"** | Mandate §13 preservation. **Source note:** "Grammar Friends" = **0 hits**; "Grammar Book" = 3 hits (`@2033924`, generic); "Family & Friends" = 30 hits (a **curriculum/منهج**, not a Program — `@1223751`). | Preserved as a **catalog-modeling invariant**: a book title is a Book under a curriculum, never a Program. Status `OWNER_DECIDED` (modeling rule); the specific "Grammar Friends" string is `NOT_DEFINED` in the source |
| Academic catalog vs book ownership vs sales vs inventory | catalog = ADR-044; sales/inventory = `@63484` "Inventory / Library" modules | catalog `IMPLEMENTED`; **book sales / inventory** = `FUTURE` (plugin modules) |

**No invented catalog beyond the source.** The "Grammar Friends" example is honored as a *rule about how books relate to curricula and programs*; the exact title is not asserted as present in the primary source.

---

## 14. COMMUNICATION

| Channel | Source | Status |
|---|---|---|
| Notifications | `@16408` "Email / SMS / WhatsApp / Push"; ADR-045-adjacent (document/report engine present) | `FUTURE` — no notification BC in code |
| Email | `@16408` | `FUTURE` |
| WhatsApp | `@3467`, `@16408`, `@1766112` (integration priority 5) | `FUTURE` |
| SMS | `@16408`; `@3582231` guardian temp-password via SMS | `FUTURE` |
| Messages (guardian↔admin) | `@63484` "Communication / Messages"; `@5037` "مراسلة الإدارة" | `FUTURE` |
| Scheduled jobs | `@1766112` "المهام المجدولة"; stack `Celery / ARQ` | `FUTURE` |

---

## 15. WORK QUEUE / OPERATIONS CENTER

**Original idea (preserved):** permission-derived, actionable work — "ماذا يجب أن أفعل الآن؟" — per-persona queues (Receptionist / Director / Accountant / Teacher), lifecycle `NEW → ASSIGNED → IN_PROGRESS → COMPLETED → VERIFIED → CLOSED`, domain-events generate work items, visibility strictly **حسب صلاحياته** (permission-driven).

| Aspect | Status |
|---|---|
| Concept fully designed | `OWNER_DECIDED` at concept level (owner: "فكرة عبقرية … مشروعًا استراتيجيًا") |
| Authorization to build (GOV-07 / OD-5) | `NOT_DECIDED` — reserved to owner; explicitly withheld |
| Any implementation (`work_item`, queue, table) | `MISSING` — the only code references are comments in `admission.py` / `AdmissionsList.tsx` noting the overdue queue is "blocked by GOV-07" |
| `workflow` domain | `IMPLEMENTED` but is a **generic workflow-definition engine** (WorkflowDefinition/Execution/Step/Transition), **not** the Operations Center work-queue — do not conflate |

**Do NOT invent a generic workflow engine as the Operations Center** (mandate §15). The existing `workflow` domain is noted as distinct. Full status and options are in `EDUNOVA_IDENTITY_V2_DECISION_PACK.md` D-5.

---

## 16. TEACHER PORTAL

`@886201` / `@1402041` Long-Term Vision "Teacher Portal"; `@5058` تطبيق الأستاذ (record attendance, enter marks, upload lessons/homework, student notes). **Status: `FUTURE` platform capability.** Kept separate from current School Operations (where teachers are not yet principals — D-2). The current pilot has no teacher-facing portal.

---

## 17. GUARDIAN / PARENT PORTAL

`@886201` "Parent Portal"; `@4891` تطبيق الولي (results, attendance, balance/payments, notifications, download homework/files, message admin). **Status: `FUTURE` platform capability — part of the FINAL product vision, NOT deleted.** Current pilot scope: none. Access scope enumerated in §4.

---

## 18. STUDENT PORTAL

`@886201` "Student Portal"; `@3576861` Student may see schedule, grades, attendance, financial balance. **Status: `FUTURE` platform capability.**

---

## 19. MOBILE

`@1940304` Mobile = Flutter (Android/iOS); `@4816`/`@5058` Guardian App + Teacher App; `@1402041` Student Portal/App in vision. **Guardian App / Teacher App / Student App = `FUTURE`.** Distinguished from current pilot (web only, ADR-043).

---

## 20. ANALYTICS

`@1933819` Sprint 4 Analytics: Dashboard · Revenue · Attendance · Enrollment · Teacher Performance · Student Performance. `@1766112` KPIs, enrollment stats, revenue, attendance %, charts.

| Analytic | Status |
|---|---|
| Revenue / Attendance / Enrollment dashboards | `FUTURE` |
| Teacher performance | `FUTURE` |
| Student performance | `FUTURE` |
| BI Dashboards | `FUTURE` (Long-Term Vision) |

---

## 21. AI

`@1934137` `ai/{prompts,agents,rag}`; `@1940304` AI stack "OpenAI / Claude / RAG / LangGraph / Agents"; `@1933819` Sprint 5 AI: Assistant · Chat · Report Generator · Attendance Analysis · Student Risk Detection · Recommendations; `@66918` AI Assistant as a plugin module.

| AI capability | Source | Status |
|---|---|---|
| AI Assistant | `@66918`, `@1933819` | `FUTURE` |
| AI Chat | `@1933819` | `FUTURE` |
| AI Reports / Report Generator | `@1933819` | `FUTURE` |
| AI Recommendations | `@1933819` | `FUTURE` |
| Attendance analysis | `@1933819` | `FUTURE` |
| Student risk detection | `@1933819` | `FUTURE` |
| AI agents / RAG / LangGraph | `@1934137`, `@1940304` (1 hit LangGraph) | `FUTURE` |

**No AI business rules invented.** All AI is `FUTURE`; the note "System recommends, management decides" (`@2677108`) governs any future AI recommendation.

---

## 22. CRM

`@2921454` "Admission أصبح **Mini-CRM**: Leads / Follow-up / Notes / Contact Attempts / Conversion". Inquiries · Leads · Demand · Follow-up · Communication. **Status: `IMPLEMENTED` inside Admission** (follow-ups, contact history); standalone CRM analytics = `FUTURE`.

---

## 23. HR

`@437067` HR Sprint "Employees / Payroll / Vacations / Contracts"; `@1435011` salary from Teacher Assignments; `@2581715` Financial Officer manages salaries. **Status: `FUTURE` HR BC.** Currently authorized scope: none (no Employee aggregate, no payroll). Teacher-compensation model preserved as vision (§12). Distinguished from current scope as mandated.

---

## 24. LMS

`@1220980` "EduNova = LMS/ERP لأكاديميات اللغات"; `@1417795` "LMS Integration" / "Online Exams" in Long-Term Vision. **Status: `FUTURE`** — the academic catalog (§13) is the LMS-adjacent piece that exists; online delivery/exams are `FUTURE`.

---

## 25. SaaS

`@15675` multi-tenant; `@185513` "Subscription Plans / Custom Branding"; `@1417896` marketplace / franchise / multi-campus / public API.

| Element | Source | Status |
|---|---|---|
| Multi-tenant platform | `@15675` | `IMPLEMENTED` |
| Subscriptions / plans | `@185513`, `@` (subscription 28 hits) | `FUTURE` |
| Marketplace | `@1417896` (marketplace 20 hits) | `FUTURE` |
| White-label / custom branding | `@185513` (white-label 0 hits; "Custom Branding" present) | `FUTURE` |
| Multi-campus / franchise / public API | `@1417896` | `FUTURE` |

---

## 26. INTEGRATIONS

`@1766112` Integration priority 6: Stripe/Chargily, Google Calendar, Google Meet, Zoom, Microsoft 365.

| Integration | Source hits | Status |
|---|---|---|
| Chargily | 15 | `FUTURE` |
| Stripe | 17 | `FUTURE` |
| Google Calendar / Meet | present | `FUTURE` |
| Zoom | present | `FUTURE` |
| Microsoft 365 | present | `FUTURE` |
| WhatsApp / SMS | 64 / present | `FUTURE` |

All integrations `FUTURE`; none wired in the pilot.

---

## 27. ARCHITECTURE (development discipline preserved)

**Original discipline (`@759030`, `@11948`, `@21948`):**
```
Specification (SRS/PRD) → ERD → API → Repository → Service → Tests → Documentation
```
Also `@759030` the per-table gate: Business Analysis → Business Rules → Database Design → API Design → Implementation (Model/Schema/Repository/Service/Router/Migration).

| Principle | Source | Status |
|---|---|---|
| Spec-first, design-before-code ("two days designing before coding") | `@11948` | `OWNER_DECIDED` (preserved) |
| DDD purity gate (IG-001 Domain Purity) | `@3439235` "بوابة إلزامية (Mandatory Gate)" | `IMPLEMENTED` as governance |
| Repository-first (ADR-023 = *Repository First Development*, ACCEPTED) | ADR_INDEX | `IMPLEMENTED` |
| Blueprint = single source of truth; "No implementation may contradict the Blueprint" | `@2677108` §15 | `OWNER_DECIDED` |
| **Frontend implementation must NOT become business truth** | mandate §27 | Enforced by this document's status vocabulary |

---

## 28. BUSINESS CONFIGURATION

**Principle preserved (`@1227147`, `@1226268`):** Business Rule ≠ Configuration. Instead of dozens of columns, a `settings JSONB` per subject holds configurable values.

**Configuration examples extracted from source (mandate §28):**
- `default_sessions: 36`, `default_duration_months: 3` (`@1227147`)
- `passing_score: 60`, `attendance_required: 80%` (`@1226268`)
- `default_fee: 12000`, `registration fee`, `monthly fee`, `max installments` (group-defined, `@1429388`)
- teacher hourly rate — **`NOT_DEFINED`** (source: "hourly" = 0 hits; salary is per **Teacher Assignment**, `@1435011`, not an hourly rate)
- discount percentage — types enumerated (`@1443257`) but values academy-set → configuration, amounts `NOT_DEFINED`

**Effective dating / versioning (`@1243980`):** "everything in EduNova must be Versioned — `effective_from` / `effective_to` or `is_active`, keeping history"; the **Timeline** feature. Status: `PARTIAL` — versioning present in academic catalog (ADR-044) and enrollment history; a general Timeline = `FUTURE`.

| Item | Status |
|---|---|
| `settings JSONB` config model | `IMPLEMENTED` (ADR-044 config-driven academic model) |
| Business-rule-vs-config separation | `OWNER_DECIDED` (preserved) |
| Effective dating / versioning | `PARTIAL` |
| Teacher hourly rate | `NOT_DEFINED` |

---

## 29. RBAC (role definition vs assignment vs policy vs seed vs future)

**Kept strictly separated (mandate §29):**

| Layer | Content | Status |
|---|---|---|
| **Permission-based authorization** | 234 `require_*` sites / 26 files; 0 role-name gates in business logic | `IMPLEMENTED` |
| **Configurable roles** | role = template, admin-customizable (`@3581954`) | `PARTIAL` (engine yes; role-editor UI partial) |
| **Multi-role users** | union of permissions across role assignments | `IMPLEMENTED` |
| **Role definition** (which roles exist canonically) | source names Super Admin / Director / Receptionist / Financial Officer / Teacher / Accountant / Parent / Student | `NOT_DECIDED` (D-1) |
| **Permission assignment** (which codes per role) | seed maps 3 roles | `PARTIAL` |
| **Business policy** (who is *allowed* by school policy) | `@11437600` Financial Authorization matrix — "**not technical Permissions, but Business Authorization → Policies & Workflows**" | `FUTURE` (policy engine) — distinct from RBAC |
| **Current role seed** | `super_admin`, `School Admin`, `Teacher` | `IMPLEMENTED` (but `School Admin` sourceless — D-1) |
| **Future capability** (temporary/inherited/delegated/default roles) | `@` "Role Management ✓ Complete" | `FUTURE` / `NOT_DECIDED` |

**Roles from the source, mapped:** Super Admin `IMPLEMENTED` · Director `MISSING` (only in org chart; `School Admin` implemented instead — CONFLICT, D-1) · Receptionist `MISSING` as seed / `CURRENT` as actor · Financial Officer `MISSING` · Teacher `IMPLEMENTED` · Accountant `UNKNOWN` (Manager vs Accountant, D-1) · Guardian-as-external-user `FUTURE` (portal) · Student-as-external-user `FUTURE`.

**Business Authorization ≠ Technical Permission** — the source is explicit (`@11437600`); the financial authorization matrix (who may pay salaries, approve expenses, edit financial operations) is a **Policy** layer, not RBAC codes. Preserved as `FUTURE`.

---

## 30. PORTAL ACCESS MODEL

| Portal | Users | Can access (from source) | Status |
|---|---|---|---|
| **Internal (School Operations)** | Super Admin, Director, Receptionist, Financial Officer, Teacher | full business modules per permissions; single `/dashboard` today | `CURRENT` (web pilot) |
| **Guardian Portal** | Guardian (external) | own children, attendance, results, schedule, balance/payments, notifications, homework, messages (`@4891`, `@3576861`) | `FUTURE` |
| **Teacher Portal** | Teacher (external-ish) | my groups, my students, my schedule, attendance (view now), marks, lessons/homework (`@5058`) | `FUTURE` |
| **Student Portal** | Student (external) | schedule, grades, attendance, balance (`@3576861`) | `FUTURE` |

**Internal vs External split:** internal users log in today; external users (Guardian/Student, and Teacher-as-portal-user) are `FUTURE`. Guardian account auto-provisioning at admission (`@3582231`) is designed but `NOT_DECIDED` for the pilot.

---

## 31. CROSS-DOMAIN JOURNEYS (reconstructed end-to-end)

**The canonical journey (preserved, not isolated CRUD):**
```
Guardian (inquiry/reuse)
   ↓
Inquiry / Lead                          [Admission Mini-CRM — IMPLEMENTED]
   ↓
Preliminary Registration                [IMPLEMENTED]
   ↓
Placement Test → Recommended Level      [PARTIAL — thresholds NOT_DEFINED]
   ↓
Waiting Pool → Demand Analysis          [PARTIAL — advisory]
   ↓
Management Decision (open group)        [OWNER_DECIDED — never automatic]
   ↓
Confirmation → Enrollment Request       [IMPLEMENTED]
   ↓
Enrollment (Study Contract)             [IMPLEMENTED]
   ↓
Financial Contract → Invoice → Payment  [IMPLEMENTED as AR; payer/allocation SUPERSEDED→FUTURE]
   ↓
Group assignment → Teacher assignment   [IMPLEMENTED]
   ↓
Schedule (interim view)                 [PARTIAL]
   ↓
Attendance (Receptionist records)       [CURRENT; Teacher view-only]
   ↓
Assessment → Progress                   [IMPLEMENTED]
   ↓
Promotion / Transfer / Completion       [PARTIAL]
   ↓
Guardian Portal (visibility)            [FUTURE]
```

**Journey breaks (where the chain is not yet continuous today):**
- Payment step runs on AR only — the family/sibling allocation the source designed is `FUTURE` (CONFLICT-F1).
- Schedule → Attendance is `PARTIAL`/interim (no recurrence/rooms engine).
- The final Guardian-Portal visibility loop is entirely `FUTURE`.
- Teacher's own-day view is blocked on D-2 (principal→teacher).

---

## 32. CURRENT VS FINAL PRODUCT

| Horizon | Contents |
|---|---|
| **CURRENT PILOT / V1** | Multi-tenant core, Identity/Auth/RBAC (permission-driven, 3 seeded roles), Admission Mini-CRM (full pipeline + follow-ups + guardian reuse), Student + Guardian (link table), Enrollment, Groups, Teacher assignment, Assessment, Teaching progress, Academic catalog + Books (ADR-044), Finance = AR (contract/invoice/payment + refund recording), Attendance (Receptionist records), interim Schedule view, Document/report engine (ADR-045) |
| **NEXT RELEASES** | Full scope model (D-3), principal→teacher + teacher own-day (D-2/ACT-08), workspace model (D-4), Operations Center (D-5, if authorized), Finance payer/billing-account + allocations + discounts + receipts, refund workflow, scheduling engine (recurrence/rooms/make-up), notifications/communication, compensation/payroll (HR), role-editor + canonical roles (D-1) |
| **FUTURE PLATFORM VISION** | Parent/Student/Teacher portals, mobile apps (Flutter), AI (assistant/chat/reports/risk/RAG/agents), LMS/online exams, analytics/BI, SaaS (subscriptions/marketplace/white-label/multi-campus/franchise/public API), integrations (Chargily/Stripe/Calendar/Zoom/M365/WhatsApp/SMS), business-policy engine, general Timeline |

---

## 33. CONFLICT REGISTER

| ID | Requirement | Source A | Source B | Conflict | Current status | Owner decision | Implementation consequence |
|---|---|---|---|---|---|---|---|
| CONFLICT-F1 | Payer = Family/Billing Account with Payment Allocation, discounts, receipts | `@3300206` original Finance heart | ADR-035 Finance = AR only ("no BillingAccount/allocations/discounts/receipts") | Original core rejected for V1 | `SUPERSEDED`→`FUTURE` | ADR-035 (ratified) | Sibling/family billing deferred; V1 charges per contract |
| CONFLICT-G1 | `BR-003 One guardian must be Primary`; `BR-004 phone unique/school` | `@1964454` business-rules.md | ADR-037 §18 / OD-3 ("no is_primary, no family_id, nothing ranks links") | Primary-guardian ranking removed | `SUPERSEDED` | OD-3 / ADR-037 §18 | No primary flag; UI cannot assume a lead guardian |
| CONFLICT-R1 | Canonical top role = **Director (School Owner)** | `@11437600` org chart | seed `School Admin` (92 codes) | `School Admin` has no source provenance | `CONFLICT` | `NOT_DECIDED` (D-1) | Rename/retire migration pending owner ruling |
| CONFLICT-R2 | Cashier = primary Finance actor | FIN-000 §3 (`@3311145`) | `@11437600` cash duties split Receptionist+Financial Officer | Cashier: role or function? | `CONFLICT` | `NOT_DECIDED` (D-1/GC-11) | Whether to seed a Cashier role |
| CONFLICT-A1 | Teacher records attendance | `@1933819`/`@5058` teacher app | Attendance Actor decision (Receptionist records) | Later decision moved it | `SUPERSEDED` | Attendance Actor (ratified) | Teacher = `attendance.view` only; grant POSSIBLE |
| CONFLICT-S1 | Teacher "sees only" own lessons | Product Truth T-6 (DECIDED intent) | Product Truth S-4 (UX only, no backend) | Boundary vs default | `CONFLICT` | `NOT_DECIDED` (D-3) | Enforcement vs default filter |
| CONFLICT-T8 | Salary visible to any `teachers.view` holder | seed + `TeacherDetail.tsx:120` | every persona "cannot see salaries" (`@3576861`, Finance audit) | Live defect | `CONFLICT` + defect | `NOT_DECIDED` (GD-6/D-3) | Compensation permission needed |
| CONFLICT-W1 | Landing = "حسب الدور" (role dashboards) | `@1933819` early design | Operations Center "حسب صلاحياته" | Role- vs permission-driven | `CONFLICT` | `NOT_DECIDED` (D-4) | Workspace model undecided |
| CONFLICT-D2 | ACT-08 "Owner decisions required: None" | Master Plan ACT-08 | Schedule report §5 (boundary held) | Depends on missing link | `CONFLICT` | `NOT_DECIDED` (D-2) | ACT-08 blocked on principal→teacher |
| CONFLICT-O1 | Operations Center inside "v1 Pilot" | `@` epic list | OD-5/GOV-07 withheld authorization | V1-deliverable vs unauthorized | `CONFLICT` | `NOT_DECIDED` (D-5/GOV-07) | Cannot build; owner-only |

---

## 34. FORGOTTEN REQUIREMENTS REGISTER — "Recovered from تعلم البرمجة باستخدام AI.txt"

Requirements found in the original discussion that are missing / partial / forgotten / deferred / future / conflicting — **not silently merged away**:

| # | Recovered requirement | Source | Status |
|---|---|---|---|
| RR-1 | **Billing/Family Account** payer model + Payment Allocation across siblings | `@3300206` | `SUPERSEDED`→`FUTURE` (CONFLICT-F1) |
| RR-2 | 8 discount types incl. **Sibling** & Scholarship (100/75/50/25/custom) | `@1443257` | `FUTURE` |
| RR-3 | **Receipts** & Credit Notes as first-class documents | `@3311145` | `FUTURE` (SUPERSEDED in V1) |
| RR-4 | **Guardian account auto-provision** at admission (Username=Phone, temp pwd, SMS) | `@3582231` | `NOT_DECIDED` |
| RR-5 | **Student 1..N guardians** with a Primary guardian | `@1964454` | link `IMPLEMENTED`; Primary `SUPERSEDED` (CONFLICT-G1) |
| RR-6 | **Make-up Session Workflow** | `@2002385` | `NOT_DEFINED` (posed as questions) |
| RR-7 | **Placement Re-evaluation / level override** | `@2002385` | `NOT_DEFINED` |
| RR-8 | **Promotion** as an independent operation (not group edit) | `@736345` | `PARTIAL` |
| RR-9 | **Timeline** ("open any entity, see its full history") | `@1243980` | `FUTURE` |
| RR-10 | **Effective dating everywhere** (`effective_from/to`) | `@1243980` | `PARTIAL` |
| RR-11 | **Notifications** (Email/SMS/WhatsApp/Push) | `@16408` | `FUTURE` |
| RR-12 | **Scheduled jobs** (Celery/ARQ) | `@1766112` | `FUTURE` |
| RR-13 | **Compensation/Payroll** from Teacher Assignments; historical payroll immutable | `@1435011` | `FUTURE` (HR) |
| RR-14 | **Expenses / Treasury / Cash box** | `@2581715`, `@437067` | `FUTURE` |
| RR-15 | **Business Authorization → Policies & Workflows** (financial authorization matrix) | `@11437600` | `FUTURE` (policy engine) |
| RR-16 | **Group financial independence** (own reg fee / monthly / discount / max installments) | `@1429388` | `NOT_DEFINED` in V1 |
| RR-17 | **Scope dimension** (School/Campus/Academic Year/Department/Group) | discovery Q | `MISSING` (D-3) |
| RR-18 | **Operations Center / Work Queue** | `@` design region | `NOT_DECIDED` (D-5) |
| RR-19 | **Parent/Student/Teacher portals + mobile apps** | `@886201`, `@4816` | `FUTURE` |
| RR-20 | **AI suite** (assistant/chat/reports/risk/RAG/LangGraph) | `@1933819`, `@1940304` | `FUTURE` |
| RR-21 | **Multi-role landing / Choose Workspace** | `@` D-4 evidence | `NOT_DECIDED` (D-4) |
| RR-22 | **Plugin/modular licensing** (HR/Library/Inventory as buyable modules) | `@66918` | `FUTURE` |
| RR-23 | **Certificates** | `@2071059`, catalog | `PARTIAL` (certificate screens exist) |
| RR-24 | **Library / Inventory / Book sales** | `@63484` | `FUTURE` |
| RR-25 | **Person aggregate** (root of account lifecycle) | `@` lifecycle | `MISSING` (D-2) |

---

## 35. IMPLEMENTATION MATRIX

| Capability | Product Truth | Source | Current Code | Backend | API | Database | Frontend | RBAC | Tests | Status | Phase | Blocking Decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Multi-tenancy | Tenant=School 1:1 | `@15675`/ADR-027 | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | — |
| Identity/Auth (JWT+refresh) | ADR-026/027 | `@15472` | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | — |
| RBAC (permission-driven) | permission-based | `@396969` | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | — |
| Canonical roles | Director/Recep/FinOff/Teacher | `@11437600` | 3 seeded | ~ | — | ~ | ~ | ~ | ~ | PARTIAL | V1/Next | **D-1** |
| Scope dimension | Module/Action/Resource/Scope | discovery | no | ✗ | ✗ | ✗ | partial(ScopesList=catalog) | ✗ | ✗ | MISSING | Next | **D-3** |
| Principal→Teacher | person-first | `@` lifecycle | no | ✗ | ✗ | person_id unused | ✗ | n/a | ✗ | MISSING | Next | **D-2** |
| Admission pipeline | 9 states + CRM | `@2902875` | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | — |
| Guardian + link table | 1..N both ways | `@1964454`/ADR-037 | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | Primary=CONFLICT-G1 |
| Enrollment lifecycle | Study Contract | `@2183436`/ADR-029 | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | pause/resume PARTIAL |
| Groups + teacher assign | mgmt-opened | `@2925115`/ADR-030 | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | — |
| Assessment | grades/progress | ADR-034 | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | — |
| Academic catalog + Books | Program/Level/Books | `@1223751`/ADR-044 | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | — |
| Finance = AR | contract/invoice/payment | ADR-035 | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | — |
| Finance payer/allocation | Billing Account | `@3300206` | no | ✗ | ✗ | ✗ | ✗ | n/a | ✗ | SUPERSEDED→FUTURE | Next | CONFLICT-F1 |
| Refunds | recording only | ADR-040 | partial | ~ | ~ | ~ | ~ | ✓ | ~ | PARTIAL | V1 | workflow=Next |
| Attendance (Receptionist) | ADR-032 | Attendance Actor | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | Teacher grant POSSIBLE |
| Schedule (interim view) | view over sessions | scheduling domain | partial | ~ | ~ | ~ | ✓ | ✓ | ✓ | PARTIAL | V1/Next | recurrence NOT_DEFINED |
| Teacher own-day | my groups/schedule | `@3576861` | no | ✗ | lessons?teacher_id= ✓ | — | ✗ | n/a | act08 test | MISSING | Next | **D-2** (ACT-08) |
| Workspaces | Choose Workspace/union | `@` D-4 | union only | ~ | ~ | ✗ | single dashboard | ✓ | ~ | PARTIAL | Next | **D-4** |
| Operations Center | work queue | `@` design | no | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | MISSING | Next | **D-5/GOV-07** |
| Document/report engine | reports | ADR-045 | yes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | IMPLEMENTED | V1 | — |
| Communication/Notifications | Email/SMS/WA | `@16408` | no | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | FUTURE | Future | — |
| Compensation/Payroll (HR) | from assignments | `@1435011` | no | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | FUTURE | Future | — |
| Portals (Guardian/Student/Teacher) | vision | `@886201` | no | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | FUTURE | Future | — |
| Mobile apps | Flutter | `@1940304` | no | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | FUTURE | Future | — |
| AI suite | assistant/RAG | `@1933819` | no | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | FUTURE | Future | — |
| Analytics/BI | dashboards | `@1933819` | no | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | FUTURE | Future | — |
| SaaS (subs/marketplace) | platform | `@1417896` | no | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | FUTURE | Future | — |
| Integrations | Chargily/Stripe/… | `@1766112` | no | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | FUTURE | Future | — |

Legend: ✓ present · ~ partial · ✗ absent · n/a not applicable.

---

## 36. 10-DAY EXECUTION INPUT (NOT the plan — classification only)

**READY** (no owner decision blocking; buildable now):
- R-a: Fix `TeacherDetail.tsx:120` salary exposure — *but* gated by GD-6 ruling (Q3-d); if authorized as an interim hide, READY.
- R-b: Enrollment pause/resume/transfer/promotion completion (verbs partially present).
- R-c: Schedule interim hardening (cancellations, holidays surfacing — entities exist).
- R-d: Refund recording completeness (ADR-040 scope only).
- R-e: Correct stale seed docstring (27/55/8 → 92/92/6) — documentation only.

**BLOCKED** (needs an owner decision from the Identity V2 Decision Pack):
- B-a: Canonical role seeding / rename `School Admin` → **D-1**.
- B-b: Principal→Teacher link + ACT-08 teacher own-day → **D-2**.
- B-c: Scope enforcement (teacher/parent own-data) → **D-3**.
- B-d: Compensation permission (`teachers.compensation.view`) → **GD-6/D-3**.
- B-e: Workspace model / multi-role landing → **D-4**.

**GOVERNANCE REQUIRED** (owner-only, cannot be taken by any act):
- G-a: Operations Center authorize/defer/abandon → **GOV-07/OD-5** (D-5).
- G-b: Finance payer/billing-account model revival → new ADR (supersede/extend ADR-035).
- G-c: Guardian Primary-guardian ranking (reverse OD-3?) → governance.

**FUTURE** (not for the 10-day window):
- Portals, mobile, AI, analytics, SaaS, integrations, communication BC, HR/payroll BC, LMS/online exams, general Timeline, business-policy engine.

---

## 37. GUARDIAN — LOAD-BEARING CROSS-DOMAIN DEPENDENCY (flag)

- **Guardian 1..N students** — `IMPLEMENTED` (link table, both directions).
- **Guardian identity** — a Student-BC entity today; a Person/Identity link is `MISSING` (D-2-adjacent).
- **Guardian account** — auto-provision designed (`@3582231`), `NOT_DECIDED` for pilot.
- **Guardian Portal** — `FUTURE`.
- **Cross-domain reach:** Admission (reuse), Student (link), Finance (payer — CONFLICT-F1), Identity (account), Communication (notifications), Portal (access). Any Finance payer-model or portal work is blocked until the guardian identity/account model is decided.

---

## 38. ATTENDANCE — LOAD-BEARING POLICY (flag)

- **Receptionist = current recorder** — `CURRENT`/`IMPLEMENTED`.
- **Teacher = no `attendance.record` currently** — by policy, not defect.
- **Future RBAC grant = POSSIBLE** — permission-driven engine allows a future authorized admin to grant it.
- Recorded triple: **Architecture capability = YES · Current Teacher authorization = NO · Future configurable authorization = POSSIBLE.**

---

## 39. NO-INVENTION LEDGER (mandate §39)

Items where the source defines no amount/percentage/threshold/formula/permission/precedence/ownership/lifecycle rule — written `NOT_DEFINED`, not inferred:

- Placement scoring thresholds beyond per-subject `passing_score` config.
- Make-up session eligibility / booking / recording rules.
- Placement re-evaluation / level-override rule.
- Teacher hourly rate (salary is per Teacher Assignment; no hourly formula).
- Billing cadence / installment counts in V1.
- Group financial independence values (fees are academy-set).
- Role precedence / deny rules (no precedence anywhere — D-4).
- Person→Teacher ownership BC (D-2 open).
- "Grammar Friends" exact title (0 source hits; only the modeling rule is preserved).

---

## 40. OUTPUT & SAFETY

Created: `verification/EDUNOVA_PRODUCT_TRUTH_V4.md` (this file). No other file created.
Not modified: backend, frontend, migrations, database, seeds, tests, ADRs. No implementation, no staging, no commit.

## 41. VERIFICATION PERFORMED

| Check | Result |
|---|---|
| File exists | ✓ `verification/EDUNOVA_PRODUCT_TRUTH_V4.md` (714 lines, 54,791 bytes) |
| UTF-8 valid | ✓ decodes clean as UTF-8 |
| No source (.py/.tsx/.ts) changed by this act | ✓ `find -newermt "-30 min"` over `backend/app` + `frontend/src` = 0 hits |
| Backend / frontend changes | ✓ none by this act (357 pre-existing dirty entries left untouched — not reset/cleaned/stashed/staged) |
| Migration changes | ✓ none |
| Seed changes | ✓ none |
| Tests changed | ✓ none |
| Database changes | ✓ none (no DB touched) |
| Git staged | ✓ 0 |
| HEAD unchanged | ✓ `b506d9d` |
| Primary source integrity | ✓ `تعلم البرمجة باستخدام AI.txt` untracked and unmodified; decode lives in `%TEMP%`, outside the repo |

---

## 42. FINAL REPORT

```
PRODUCT TRUTH V4 = COMPLETE

Requirements recovered = 25 (RR-1 … RR-25, §34)
Current     = 6   (multi-tenancy, auth, RBAC engine, admission CRM, attendance-by-Receptionist, internal ops portal)
Implemented = 14  (core, admission, guardian link, enrollment, groups, teacher-assign, assessment, catalog+books, finance AR, attendance, doc engine, users, JWT, workflow engine)
Partial     = 12  (roles, scope-vs-catalog, placement, refunds, schedule, teaching/homework, promotion/transfer, role-editor, effective-dating, versioning, demand-analysis, certificates)
Missing     = 6   (Person aggregate, principal→teacher, scope dimension, teacher own-day, workspaces, Operations Center)
Deferred    = (folded into Superseded→Future) Finance payer/allocations/discounts/receipts, Primary-guardian
Future      = 20+ (portals ×3, mobile ×3, AI suite, analytics/BI, SaaS ×5, integrations ×6, communication, HR/payroll, LMS, timeline, policy engine)
Conflicts   = 10  (CONFLICT-F1, G1, R1, R2, A1, S1, T8, W1, D2, O1 — §33)
Not decided = 5 owner decisions (D-1…D-5) + GD-6 + GOV-07

CODE CHANGED = NO
DATABASE CHANGED = NO
MIGRATION CHANGED = NO
SEED CHANGED = NO
TESTS CHANGED = NO
STAGED = NONE
COMMIT = NONE

STOP
```





