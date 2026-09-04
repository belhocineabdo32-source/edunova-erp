# EDUNOVA — PRODUCT TRUTH V3 (CANONICAL BASELINE)

| | |
|---|---|
| **Mode** | READ-ONLY / NO IMPLEMENTATION |
| **Date** | 2026-08-22 |
| **Status** | **CANONICAL** — future implementation acts reference this document instead of restating the product specification |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova` (`edunova-erp` + `edunova-blueprint`) |
| **Git** | branch `feat/frontend-ux-01` @ `b506d9d` — working tree carries pre-existing WIP, nothing staged |
| **Alembic** | head `d4e5f6a7b8c9`, `current` == head |
| **Live DB** | `edunova` @ container `edunova-postgres` — read-only probes only |
| **Output** | THIS FILE ONLY |
| **Amended** | **2026-08-22 — OWNER DECISION RECONCILIATION ACT.** §29 records product-owner rulings that supersede the product-intent side of CR-A1, CR-A4, CR-A5 and CR-A3/CR-5. **Read §29 and §30 before acting on §26 or §27** |

---

## HOW TO USE THIS DOCUMENT

Every requirement below carries exactly one status:

| Status | Meaning | What an implementer may do |
|---|---|---|
| **DECIDED** | A ratified decision exists and is not contradicted by a live source | Implement when authorized. No further product decision needed |
| **CONFLICT** | Two or more live sources disagree and neither has been withdrawn | **Build nothing.** The product owner must rule first |
| **NOT_DECIDED** | The concept is named somewhere but has no rule content | **Build nothing.** Requires specification, not just authorization |
| **OUT_OF_SCOPE** | Deliberately excluded, with a stated reason | Do not build. Do not add placeholders that imply it exists |
| **OWNER_DECIDED** | The product owner ruled explicitly during the 2026-08-22 review (§29). Product intent is settled and may not be re-litigated against an older ADR | **Build nothing yet.** Product intent is fixed, but implementation still waits on the governance/ADR act §29 names as outstanding |

**DECIDED does not mean implemented.** The ADR-044 governance register states this verbatim: *"DECIDED ≠ IMPLEMENTED."* Where a requirement is DECIDED but absent from the code, this document says so.

**Current code is never product truth.** That the system behaves a certain way is evidence of what was built, never evidence of what was intended.

**OWNER_DECIDED outranks a prior ADR on product intent, never on engineering sequencing.** An owner ruling settles *what the product is*. Where an ADR must be amended to match that ruling, §29 names the amendment as still outstanding, and the capability stays unbuildable until it lands.

### Source authority order

| Tier | Source | Weight |
|---|---|---|
| **T1** | The owner's own words — `تعلم البرمجة باستخدام AI.txt` (5,933,008 bytes, 281,098 lines) | Highest. Original business reality |
| **T2** | Ratified blueprint design documents — `edunova-blueprint/` discovery, domain specs, boundary reviews, manifesto | Design intent derived from T1 |
| **T3** | ERP governance — ADR-025…045, `governance/` ratifications | Binding engineering decisions |
| **T4** | Implementation and verification reports — `verification/` (100+ files) | Evidence of what shipped. Ratifies nothing |
| **T5** | Shipped code, live schema, live data | Fact, never truth |

Where T1/T2 and T3 disagree, this document records **CONFLICT** and refers the decision to the owner. It does not choose.

### Prior acts consolidated here

`EDUNOVA_V3_PRODUCT_REBASELINE_AUDIT.md` · `EDUNOVA_V3_UX_RECONSTRUCTION.md` · `EDUNOVA_V3_FINANCE_DEEP_PRODUCT_AUDIT.md` · `EDUNOVA_V3_PRODUCT_TRUTH_RECONCILIATION.md` · `EDUNOVA_ADMISSION_V2_RECONCILIATION_REPORT.md` · `EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` · ADR-025…045 · `governance/` (44 documents) · the MAS academic content and registration import acts.

Conflict IDs from those acts are **carried forward unchanged** so nothing is re-litigated under a new number: `CR-1…CR-18` (V3 reconciliation), `GC-1…GC-12` (Finance audit), `CR-A1…CR-A10` (Admission V2). New conflicts found by *this* act are numbered **`PT-C1…PT-C6`**.

### Sources named in the mandate — existence verified

| Named source | Exists | Note |
|---|---|---|
| `تعلم البرمجة باستخدام AI.txt` | **YES** | `edunova-erp/` — used as T1 throughout |
| `chat[1].html` | **NO** | No file of that name. `edunova-erp/chat.html` exists (30,747,102 bytes) and covers the same conversation; the `.txt` transcript is the machine-readable form of it and was mined instead |
| Blueprint V2 | YES | `edunova-erp/EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md`, 901 lines, §31 self-declares binding for UX |
| Admission V2 reconciliation | YES | 819 lines |
| Finance deep product audit | YES | 707 lines |
| V3 product truth reconciliation | YES | 836 lines |
| V3 UX reconstruction | YES | 416 lines |
| ADRs / governance | YES | 21 ADRs (025–045) + 44 governance documents |

---

## 0. THE SINGLE MOST IMPORTANT FINDING OF THIS ACT

Three prior audits recorded **cash handling, teacher compensation, and expenses** as settled exclusions — rejected or unauthorized, with the Finance audit stating that expenses were *"never designed anywhere"* with *"no vision document to recover."*

**That is contradicted by the primary source.** In the original design conversation the owner describes, in his own words, how MAS Academy actually operates financially (transcript 164,041–164,049):

> "المدرسة تعمل كاش فقط. يتم حساب قيمة الكاش في الصندوق و تسجيله ورقيا بالدارجة الصرف. يعني طفل يدفع 2000 دج نرجع له 250 دج من صندوق. يتم دفع تجربة الاستاذ ليس شهريا بل عند اكمال حصص حسب المجموعة 8 حصص… يتم حساب الاجرة ب 3 طرق حسب العقد مبلغ معين مقابل كل تلميذ يدرس x حصص في شهر، مثلا 400 دج للطفل يدرس 8 حصص. موظفة الاستقبال مبلغ ثابت شهريا. مع إضافة فواتير الكهرباء و الماء و الكراء التأمين الخاص بالاعمال… الخ"
>
> *(The school works cash only. The cash in the box is counted and recorded on paper, including change. So a child pays 2000 DA and we return 250 DA from the box. The teacher is paid not monthly but on completing sessions per group — 8 sessions. Pay is calculated three ways depending on the contract: an amount per student who studies x sessions per month, e.g. 400 DA for a child doing 8 sessions. The receptionist is a fixed monthly amount. Plus electricity, water, rent and business insurance bills… etc.)*

From this the design conversation derived a **`Financial Operations` bounded context** (transcript 164,224–164,244) containing `Cash Register`, `Cash Movement`, `Expense`, `Payroll`, `Payroll Contract`, `Salary`, `Salary Payment`, `Treasury` — explicitly kept **separate** from the existing student-facing Finance (`Student Contract`, `Invoice`, `Payment`, `Refund`, `Discount`), and explicitly **not** an accounting system: *"هدف EduNova ليس أن يكون Odoo أو SAP"* (transcript 164,323). The blueprint manifesto §9 ratifies the same philosophy: *"EduNova's Financial Operations manages operational money movement, not accounting"*, naming Treasury, Revenue, Pricing, **Compensation**, and **Expenses**.

The ERP-side ADRs (ADR-035 R-2/R-4 rejecting cash sessions, ADR-044 Q16 refusing payroll) rejected these on the ground that they were **island code with zero production artifacts**. That reasoning is sound as an *engineering* judgment about the code that existed. It is not a *product* decision that the school does not do these things — the owner says it does, and it does them in cash.

**This is registered as `PT-C1` and is the highest-priority conflict in this document.** It is not resolved here. See §18.

A second finding of the same kind: the **Operations Center / Work Queue** — which the design conversation called *"أول فكرة شعرت أنها ليست مجرد تحسين للنظام، بل قد تصبح هوية EduNova"* (*the first idea that felt not like an improvement but like it could become EduNova's identity*, transcript 192,236) and which the owner endorsed as *"فكرة عبقرية اعجبتني كتيرا"* — has **no ADR, no governance document, and no code**. Registered as `PT-C2`. See §21.

---

## 1. PRODUCT VISION AND SCOPE

### 1.1 What EduNova is

| # | Statement | Status | Evidence |
|---|---|---|---|
| V-1 | EduNova is an **operations management system for a language academy**, not a general ERP and not an accounting package | **DECIDED** | T1 192,106 *"سيكون Operations Management System"*; manifesto §9; ADR-035 |
| V-2 | The system's purpose is to answer, per user, per morning: **"what work must I do today?"** — not to display data | **CONFLICT (PT-C2)** | T1 191,110 / 192,244 *"هذه أعمالك اليوم"*. Endorsed by the owner; never entered governance; zero code |
| V-3 | The primary tenant is **MAS Academy**; the product generalizes from how MAS actually operates | **DECIDED** | T1 163,950–163,958 (As-Is → To-Be → analysis method) |
| V-4 | The product is **multi-tenant by construction** from day one | **DECIDED** | ADR-027, ADR-028 |
| V-5 | The product is **bilingual-operating** (Arabic / French / English content), Algerian context, currency **DZD** | **DECIDED** | ADR-035; Blueprint V2 P-07; live schema |
| V-6 | EduNova does **not** produce financial statements, tax reporting, or replace an accountant; financial events are exported downstream | **DECIDED** | Manifesto §9; ADR-035 |
| V-7 | Architecture is **DDD with bounded contexts**, single-writer ownership per context, additive-only schema | **DECIDED** | ADR-028; ADR-021 core-domain freeze |

### 1.2 The four-layer product architecture

The design conversation closed on a four-layer model (T1 192,262–192,290):

```
                     Users
                       │
                       ▼
      Operations Center (Execution)      ← Work Queue, Tasks, Reminders,
                       ▲                    Assignments, Approvals
                       │
      Decision Intelligence (Analysis)   ← Recommendations, KPIs, Alerts,
                       ▲                    Capacity Analysis, Risk Detection
                       │
      Business Domains                   ← Admission, Enrollment, Group, Finance,
                                            Academic, Attendance, Assessment …
```

**Layers 1 and 2 do not exist in any form.** Business Domains know nothing of the Operations Center; the Operations Center consumes events only. Status: **CONFLICT (PT-C2)** — endorsed in T1, absent from all governance and all code.

### 1.3 Scope boundary in one line

**In:** the academy's daily operations — who enrolls, what they study, when, with whom, what they owe, what the school issues on paper.
**Contested:** what the academy pays out and holds in cash (§18, PT-C1).
**Out:** legal accounting, double-entry, tax, general ledger.

---

## 2. PERSONAS AND ROLE-SPECIFIC WORKSPACES

### 2.1 The personas

| Persona | Exists as a seeded role? | Intended home | Status |
|---|---|---|---|
| **Receptionist** (موظفة الاستقبال) | **NO** — must be hand-assembled from 91 permission codes | Reception cockpit `/reception` | **NOT_DECIDED** (canonical role never ratified) |
| **Teacher** (الأستاذ) | YES — 8 canonical codes | "My day" — my lessons, my groups, read-only attendance | **DECIDED** (role) / **NOT_DECIDED** (workspace never built) |
| **Cashier / Finance** (المحاسب) | **NO** — *and this is the primary Finance actor in the original discovery* | Student Accounts `/finance/accounts` | **NOT_DECIDED** (CR-9 / GC-11) |
| **Academic Coordinator** | **NO** | Academic Catalog `/academics/catalog` | **NOT_DECIDED** |
| **School Administrator / Manager** (الإدارة) | YES — full 91 codes | Dashboard + decisions awaiting approval | **DECIDED** (role) / **CONFLICT** (decision queue, PT-C2) |
| **Super Admin** | YES | Administration | **DECIDED** |
| **Guardian / Parent** (ولي الأمر) | N/A — no portal | Pays at the desk in person | **OUT_OF_SCOPE** for V1 |
| **Student** | N/A — no portal | — | **OUT_OF_SCOPE** for V1 |

Live probe: **3 roles seeded** — `School Admin`, `super_admin`, `Teacher`. **91 distinct permission codes**, 188 role-permission grants.

### 2.2 Role-specific interfaces — verified, not assumed

The mandate asked to verify this rather than assume it. The primary source is explicit and goes further than the current implementation:

> "أي أن كل مستخدم، حسب صلاحياته، يدخل صباحًا ويرى: ما هي الأعمال التي يجب أن أقوم بها اليوم؟" — T1 191,108
> *(Each user, according to their permissions, arrives in the morning and sees: what work must I do today?)*

T1 gives four worked examples of role-specific task lists (191,146–191,220): Reception (call 5 guardians, 11 preliminary registrations for Beehive Starter, confirm Sarah, a registration missing a phone number), Manager (approve opening a group, splitting G-201, merging G-110 with G-115, **raising teacher Ahmed's rate to 450 DA**, approving a bonus for teacher Mohamed), Accountant (**pay 5 teachers' wages, review two expenses**, a student who hasn't finished paying, **review today's cash box**), Teacher (record attendance for Group A, enter quiz results, submit the lesson report, complete Teaching Progress).

| Requirement | Status | Note |
|---|---|---|
| Each role sees a permission-filtered navigation | **DECIDED** and implemented | `AppShell.tsx`, Blueprint V2 §31 |
| Each role lands on a workspace appropriate to the persona, not a generic dashboard | **DECIDED** (Blueprint V2 P-03; T1) — **not implemented** for Teacher | The teacher lands on a mostly-gated Dashboard |
| Each role sees a **task list** rather than data lists | **CONFLICT (PT-C2)** | T1's central UX claim; no governance, no code |
| The manager's home is a **decision queue** | **CONFLICT (PT-C2)** | Two of T1's five manager decisions are compensation items — also blocked by PT-C1 |
| Do not build a generic dashboard for every role | **DECIDED** (design rule) | V3 reconciliation §M.3 |

---

## 3. RECEPTION / ADMISSION

The Admission V2 reconciliation is the authority for this section; its findings are summarized, not re-derived.

### 3.1 The concept chain the product requires

```
Inquiry → Preliminary Registration → Guardian/Family context → Student
→ Program → Placement Test (when required) → Placement Result → Recommended Level
→ Group/Demand Recommendation → Management Decision → Contact/Follow-up
→ Confirmation → Enrollment Request → Enrollment → Finance
```

**Admission is a workflow and demand-management system, not a CRUD screen.**

### 3.2 The eight stages (ADM-000, ratified as `ADMISSION_PIPELINE.md`, sourced from T1 190,800–191,100)

| Stage | Content | Status |
|---|---|---|
| 1 Inquiry | Person requests information. No registration yet | **OWNER_DECIDED** (§29 OD-1) — was CONFLICT (CR-A1) |
| 2 Preliminary Registration | Reception records personal info, guardian, phone, desired program, desired level, preferred schedule, notes. **Free. No payment. No student account yet** | **DECIDED** (free) / **PARTIAL** (capture fields missing) |
| 3 Admission Pipeline | 9 states: `NEW` `WAITING` `CONTACT_SCHEDULED` `CONTACTED` `DEFERRED` `CONFIRMED` `DECLINED` `CANCELLED` `ENROLLED`. **History is never deleted** | **OWNER_DECIDED** (§29 OD-1) — was CONFLICT (CR-A1); **ADR-033 amendment LANDED** (A1 §19.3–§19.4, act GOV-01, 2026-08-24) → ACT-17 |
| 4 Recommendation | System analyses demand and recommends. **The system NEVER creates groups automatically** | **OWNER_DECIDED** (§29 OD-1) — was CONFLICT (CR-A4); **§13 vocabulary released** (A1 §19.6) → ACT-20, still blocked on the demand threshold |
| 5 Management Decision | Open group / delay / reject / merge demand / open multiple / split. **The decision always belongs to management** | **OWNER_DECIDED** (§29 OD-1) — was CONFLICT (CR-A4); **§13 vocabulary released** (A1 §19.6), `admission_management_decisions` + `admission.decide` authorized (§19.5, §19.7) → ACT-21 |
| 6 Contact | Every attempt recorded: Date, User, Result, Notes, Next Follow-up | **OWNER_DECIDED** (§29 OD-1) — was CONFLICT (CR-A1); **§11 refusal withdrawn** (A1 §19.5) — `admission_contact_attempts` authorized with the BR-105/BR-109 field set → ACT-18, ACT-19 |
| 7 Confirmation | Accepted → confirmed. Otherwise Deferred / Declined / Cancelled — **remain in history** | **OWNER_DECIDED** (§29 OD-1) — was CONFLICT (CR-A1) |
| 8 Enrollment Request | **Admission requests Enrollment BC to create membership. Admission does NOT create enrollment itself** | **DECIDED** and honoured |

Business rules BR-101…BR-109 (`ADMISSION_BUSINESS_DISCOVERY.md:290-298`): captures all inquiries · preliminary registration is free · pipeline history never deleted · system recommends, management decides · every contact attempt recorded · Admission does not create enrollment · a registration may remain in pipeline indefinitely · notes are business history · a person may be contacted multiple times.

### 3.3 What is actually built

Three states (`NEW → ENROLLED | CANCELLED`), six endpoints, two tables, four permissions, 97 tests. No pipeline, no contact history, no follow-up date, no recommendation, no management decision, no placement, no state-history audit trail. **Live Admission dataset: 1 request, status CANCELLED. 0 notes.**

**Post-2026-08-22:** the three-state model is no longer a candidate product position. §29 OD-1 rules it out explicitly. Everything listed as absent above is now a gap against **owner-decided Product Truth**, not one side of a live conflict — which changes its classification, not its authorization. ~~None of it may be built before the ADR-033 amendment act.~~ **Post-2026-08-24 (ADR-033 Amendment A1, act GOV-01):** the amendment has landed, so the authorization now exists too. Buildable: the nine-state lifecycle and its append-only status history (ACT-17), contact attempts (ACT-18), the follow-up date (ACT-19), the management decision (ACT-21), the coordinator surface (ACT-22). Still not buildable: the demand recommendation (ACT-20 — no threshold), placement (GOV-03), and any guardian entity (GOV-02).

### 3.4 CR-A1 — the pipeline conflict, stated in full — **SUPERSEDED BY OWNER DECISION (§29 OD-1, 2026-08-22)**

| Position | Content | Class |
|---|---|---|
| **A** | The 9-state pipeline, deferral, contact history and the recommend-don't-create principle are the owner's stated business reality, spoken in his own words: *"التسجيل الأولي مجاني بالكامل"* (190,349); on a parent who says call me next month — *"ما زال في Waiting Pool مع اضافة ملاحضة"* (190,351); and on the group-creation authority discussion — *"ممتاز هادا ما كنت اسعى اليه"* | **T1** |
| **B** | ADR-033 R-6 rejects the pipeline as *"invented business process with no runtime counterpart"*; §7 reduces the lifecycle to `NEW → ENROLLED \| CANCELLED`; §11 refuses `admission_contact_attempts`; §13 freezes the vocabulary and forbids `RecommendationGenerated` | **T3, APPROVED 2026-08-03** |

**Why it conflicts:** ADR-033's stated *premise* — that the pipeline was invented by a prior agent — is factually contradicted by the transcript. The ADR may still be the right call on cost or sequencing grounds, but it cannot stand on the reason it gives.

**Decision required — RULED 2026-08-22.** The three options were: (a) amend ADR-033 and reinstate the pipeline, contact history and audit trail; (b) uphold ADR-033 with a corrected rationale and record formally that the owner's stated pipeline is out of V1; (c) reinstate a reduced subset (`NEW` / `WAITING` / `CONTACTED` / `CONFIRMED` / `ENROLLED` / `CANCELLED`). **The owner chose (a)** — see §29 OD-1. Position A is now Product Truth. **Position B is not deleted:** ADR-033 R-6 / §7 / §11 / §13 remain on the record and are now *superseded on product intent but still binding on the codebase*, so a formal **ADR-033 amendment act** must land before any pipeline, contact-history or recommendation code is written.

**Amendment landed — 2026-08-24, act GOV-01 (ADR-033 §19, Amendment A1).** R-6's *"invented"* verdict is withdrawn while its *"no runtime counterpart"* observation is upheld; §7's three-state lifecycle is superseded by the nine states and the exhaustive transition matrix of §19.3–§19.4; §11's refusal of `admission_contact_attempts` is withdrawn on that one point; §13 is released for the recommendation and decision terms while the freeze itself stands. The "must land before any code is written" precondition in the paragraph above is therefore **discharged**, not lifted: nothing in ADR-033 was deleted, and the codebase is now bound by ADR-033 **as amended**.

### 3.5 Reception workspace

| Requirement | Status | Evidence |
|---|---|---|
| Reception cockpit exists as the receptionist's home | **DECIDED** and implemented | `ReceptionToday.tsx`; Blueprint V2 §7 |
| "Call these parents today" follow-up queue | **OWNER_DECIDED** (§29 OD-1) — follow-up dates are first-class workflow data | The current screen still filters on `status` and `created_at`; there is no follow-up date to query. ~~Blocked on the ADR-033 amendment~~ **Unblocked 2026-08-24** — ADR-033 §19.5 authorizes the nullable `admission_requests.next_follow_up_date` projection (source of truth = the contact attempt) → ACT-19 |
| Reception records attendance (Teacher is view-only) | **DECIDED** | ADR-032 + ratified actor decision |
| Two parallel intake paths exist and neither knows about the other | **CONFLICT (CR-13 / GD-A8)** | `/intake/new` makes **zero** admission calls; `/admissions/new` creates an admission request |

---

## 4. GUARDIAN → 1..N STUDENTS

**This is not a "three siblings" feature.** It is a general relationship: a guardian may have many students, and a student may have several guardians (father / mother / other).

### 4.1 What the primary source says

- *"ولي الأمر يمكن أن يمتلك أكثر من طالب"* — a guardian may have more than one student (T1 122,227), with the worked tree Father → {Ahmed, Sarah, Mohamed}.
- The design conclusion in the same passage: a `Parent` entity plus a `ParentStudent` link table, **explicitly rejecting** a `parent_id` column on the student row, because a column cannot express two guardians for one student or one guardian for many students.
- Siblings are **derived from the shared Guardian**, not modelled as a `Sibling` entity (T1 region 214,378 onward).
- `ADMISSION_BOUNDARY_REVIEW.md:43` classifies **Guardian as an Entity** — *"Has identity; may have multiple children over time."*
- `ADMISSION_DOMAIN_SPEC.md:540` — *"Guardian is an Entity; can be shared across multiple AdmissionRequests."* Line 541: adult learners may have no guardian.

### 4.2 What exists

```
students (row)
  ├── guardian_name   VARCHAR  -- free text, nullable
  └── guardian_phone  VARCHAR  -- free text, nullable
```

No `guardians` table. No `persons` table. No link table. No `payer_id`. No finance table references a guardian. The Admission side carries the same two strings as an embedded value object, **copied** per request, never linked. Verified by live `information_schema` probe: tables matching `%guardian%`, `%person%`, `%parent%`, `%family%` — **zero**.

**Note — 2026-08-24 (act GOV-02).** The paragraph above remains an accurate description of the **live schema**; nothing has been built. What changed is authorization: ADR-037 §18.5 now authorizes `guardians` and `student_guardians` (plus the `guardianrelationship` enum and one nullable FK on `admission_requests`) as an **additive** change, to be built by ACT-26/ACT-27. The two free-text columns shown above are **retained on both tables and never synchronised by code**. `persons`, `parties`, `payer_id`, `family_id` and a `parent_id` column stay forbidden (ADR-037 §18.8).

### 4.3 CR-A3 / CR-5 — ~~guardian identity is owned by nobody~~ — **RULED 2026-08-24 (act GOV-02, ADR-037 §18 Amendment A1): guardian identity is owned by the STUDENTS BC**

| Position | Content |
|---|---|
| **A** | T1 + `ADMISSION_BOUNDARY_REVIEW.md:43` + `ADMISSION_DOMAIN_SPEC.md:540`: Guardian is an Entity with identity, shared across children |
| **B** | ADR-033 R-4 rejects the Guardian entity in Admission; ADR-037 R-9 forbids "guardian machinery" in Students |

**~~Why it conflicts:~~ How it was resolved (2026-08-24, act GOV-02).** ~~the two ADRs are individually coherent and jointly leave guardian identity owned by **no bounded context at all**~~ — the two ADRs were individually coherent and jointly left guardian identity owned by no bounded context. **Position A is adopted for the entity, position B is preserved where it was actually about something else.** ADR-033 R-4 is **not** amended: it rejects a Guardian entity *in Admission*, and Admission was not chosen. ADR-037 R-9 **is** amended — narrowed, not lifted — because read against its own finding row it rejected attribute machinery *on the student row*, not the existence of guardian identity. The tie was broken on structure: **ADR-033 §4's cross-BC ownership matrix already named the Student BC as Guardian's owner**, and ADR-033 is FROZEN.

**~~Decision required (GD-2 / GD-A3) — NARROWED BY OWNER DECISION, STILL OPEN.~~ RULED (GD-2 / GD-A3) — act GOV-02, 2026-08-24.** Option (c) — accept permanently that guardian identity does not exist — was already withdrawn by §29 OD-3. Of the two live options, **(b) the Students BC owns a guardian entity** is ruled, and R-9 is the one ADR amended (GOV-02 field 6 permits exactly one). The authorized shape: a `guardians` entity (`full_name`, `full_name_ar`, `phone` — **no email**, no address, no status) plus a **`student_guardians` link table carrying `relationship` ∈ {`FATHER`, `MOTHER`, `OTHER`}** — **never a `parent_id` column**. The link is **optional in both directions**. Siblings are a **query over the link**. `students.guardian_name`/`guardian_phone` and the same pair on `admission_requests` are **retained, unchanged, and never synchronised by code**. Admission gains a **nullable identity-only `guardian_id` FK** and nothing else. **Zero new permission codes** — `students.view`/`create`/`update`. **No payer field, no family invoice, no discount hook** (§29 OD-8). Full text: ADR-037 §18.

| Capability | Status |
|---|---|
| Guardian identity | ~~**CONFLICT**~~ **RULED 2026-08-24 (act GOV-02)** — owned by the **Students BC**; a `guardians` entity with `full_name`/`full_name_ar`/`phone` (ADR-037 §18.5) |
| Guardian → 1..N students | ~~**OWNER_DECIDED** … not representable today; owning context still CONFLICT~~ **OWNER_DECIDED (§29 OD-3) + REPRESENTABLE** — the `student_guardians` link, many students per guardian |
| Student → 1..N guardians | ~~**OWNER_DECIDED** … not representable today; owning context still CONFLICT~~ **OWNER_DECIDED (§29 OD-3) + REPRESENTABLE** — the same link, `relationship` ∈ {FATHER, MOTHER, OTHER}, and **optional** (adult learners may have none) |
| Guardian search / reuse at registration | ~~**CONFLICT** — blocked by the above~~ **AUTHORIZED as a read** — `students.view`, over the non-unique `(tenant_id, phone)` index. **Reuse is operator-selected: no automatic matching, no deduplication rule, no merge** (ADR-037 §18.10 item 1) |
| Sibling derived from shared guardian | **OWNER_DECIDED** (§29 OD-3) — derived from the shared guardian, **never a first-class entity**. No sibling discount and no family billing follow from this (§29 OD-8) — **AUTHORIZED 2026-08-24 as a query over `student_guardians`; no `Sibling` entity, no `siblings` table, no `family_id`, no stored count** |
| Legal guardian vs financial payer distinction | **NOT_DECIDED** — never drawn in either repository (E-14); **confirmed still open** by §29 OD-8 — **and confirmed still open by act GOV-02: the party model ships with no payer field at all** (ADR-037 §18.7) |

---

## 5. PRELIMINARY REGISTRATION

| # | Requirement | Status | Evidence |
|---|---|---|---|
| PR-1 | Preliminary registration is **completely free** | **OWNER_DECIDED** (§29 OD-1) — reaffirmed 2026-08-22 | T1 190,349 *"التسجيل الأولي مجاني بالكامل"*; BR-102; owner ruling 2026-08-22 |
| PR-2 | **No payment** is collected at preliminary registration | **OWNER_DECIDED** as a rule (§29 OD-1) — **CONFLICT (CR-13) survives** for the shipped wizard | Blueprint V2 §10 *"Step 4 does NOT collect payment"* vs the shipped 5-step wizard which collects "Amount paid now (DA)". The owner reaffirmed the rule for *preliminary registration*; the ruling does **not** classify whether the wizard's step 4 is preliminary registration or confirmation — GD-8 stays open |
| PR-3 | No student account is created at preliminary registration | **DECIDED** | ADM-000 stage 2 |
| PR-4 | Capture: personal info, guardian, phone, desired program, desired level, **preferred schedule**, notes | **PARTIAL** | No `preferred_schedule`, no `source`, no notes-at-create. `AdmissionRequestCreate` is `extra="forbid"`, so this cannot be closed in the frontend |
| PR-5 | An inquiry that has not yet chosen a program can still be captured | **PARTIAL** | `program_id` and `level_id` are NOT NULL — an undecided inquiry cannot be recorded |
| PR-6 | A registration may remain in the pipeline indefinitely | **OWNER_DECIDED** (§29 OD-1) — waiting and deferred applicants remain in history | BR-107; owner ruling 2026-08-22; no waiting state exists in code |
| PR-7 | Registration expiration policy (e.g. 90-day auto-defer) | **NOT_DECIDED** | Named as a policy in ADM-000; no parameters |

### 5.1 CR-13 — the registration payment step

| Element | Source | Content |
|---|---|---|
| Step count | Blueprint V2 §10 (binding UX) | *"4 steps reusing existing contracts"* |
| Step-4 content | Blueprint V2 §10 | *"Review & Finance **intent** (no payment yet)"* … *"**Step 4 does NOT collect payment — that is §14.**"* |
| Contract creation in step 4 | Gate 2 §P0-02 | **RATIFIED** as a composition |
| What shipped | `RegistrationWizard.tsx` | **5 steps**; step 4 collects course price, discount, registration fee, due date, **amount paid now, payment method** — calling `POST /finance/contracts` **plus** `POST /finance/invoices/{id}/payments` |
| Ratifying document for in-wizard payment | — | **none exists** |

**Why it conflicts:** the binding UX contract forbids it in words; the shipped product does it. Contract creation is ratified; payment collection is an unauthorized addition.

**Decision required (GD-8):** (a) ratify — amend Blueprint §10, accept a money-write inside a non-transactional wizard, and make the resume path mandatory; (b) revert — step 4 creates the contract only and hands off to Finance.

**Compounding risk, not part of the conflict:** the wizard executes `students` → `enrollments` → `assign-group` → `contracts` → `payments` as five client-side calls with no transaction, no saga, and no compensating action. A failure after the enrollment call leaves an enrolled, unbilled student and no resume path.

---

## 6. PLACEMENT TESTING

### 6.1 What the primary source requires

- *"ليس كل برنامج يحتاج Placement Test"* (T1 127,071) with the configuration flag `requires_placement_test = True/False` (127,083).
- *"كل Program يحدد إذا كان يحتاج Placement Test"* (130,340).
- *"Placement Test may be mandatory or optional depending on Program configuration"* (138,806) and *"until placement has been completed when required"* (138,820) — admission approval is **gated** on placement completion where required. This is BR-005 of the original EDU-004 spec: *"Admission cannot be approved until placement has been completed when required."*
- *"Placement Policy belongs to the Program"* (135,299 / 139,418).
- A placement **re-evaluation** workflow exists when a student contests the result (126,289).
- Placement produces a **recommended level** which management may override; it does not auto-mutate enrollment.
- The canonical student journey (T1 138,330–138,371) places it: `Parent Inquiry → Lead → Registration → Placement Test → Placement Result → Suggested Level → Suggested Group → Admission Decision → Enrollment`.

### 6.2 What exists

**Nothing.** No entity, no table, no endpoint, no event, no screen, in either the backend or the frontend. Verified by grep over both trees: the only backend token is `WAITING_PLACEMENT`, an Enrollment-BC status that ~~**no code path can set or clear**~~ — **CORRECTED 2026-08-24 (act GOV-03, ADR-033 §20.7): that claim is not accurate.** `WAITING_PLACEMENT` is a **ratified ADR-029 §6.3 initial state**: `POST /enrollments` accepts it (`backend/app/api/v1/enrollments.py:108`, `pattern="^(PENDING|WAITING_PLACEMENT|WAITING_PAYMENT)$"`) and `EnrollmentStatus._valid_transitions` clears it to `ACTIVE`, `WAITING_PAYMENT` or `CANCELLED`. What it lacks is not reachability but a placement **record** behind it. ADR-033 §20 leaves it exactly as ADR-029 ratified it and does **not** authorize wiring it — who moves an enrollment out of `WAITING_PLACEMENT`, and when, is listed as undecided at §20.10. The only frontend hit was `replacement` in `LessonView.tsx`, a false positive.

### 6.3 CR-A5 — three candidate owners, each primary-source-supported — ~~**EXISTENCE OWNER-DECIDED (§29 OD-2); OWNERSHIP STILL CONFLICT**~~ → **RULED 2026-08-24 (act GOV-03, ADR-033 §20 Amendment A2)**

| Position | Content | Source |
|---|---|---|
| **A** | Placement is an **Admission** capability | T1 138,402 — Admission = inquiry, preliminary registration, **placement test**, waiting list, admission decision |
| **B** | `PlacementTest` / `PlacementResult` are **Assessment** BC entities that Admission consumes via a `PlacementTestCompleted` event | T1 152,367–152,371; `ADMISSION_DOMAIN_SPEC.md` §17 |
| **C** | `PlacementPolicy` belongs to **Program** | T1 135,299 / 139,418 |

**Why it conflicts:** all three are stated in the primary sources and they assign the same capability to different contexts. B and C are partially reconcilable (Assessment owns the test, Program owns the policy, Admission consumes the result), but no document states that reconciliation, and this act does not invent it.

~~**Decision required (GD-A5) — STILL OPEN, NARROWED.**~~ **RULED — 2026-08-24, act GOV-03 (ADR-033 §20, Amendment A2).** §29 OD-2 settled that placement testing **is** a real product requirement and may not be dropped; it then stated that *"the ownership question is untouched and is explicitly left to architecture"*, which makes the remainder a **T3** decision, taken as follows:

- **Program declares *whether*** — one released column, `programs.requires_placement_test` (`BOOLEAN NOT NULL DEFAULT false`). Position **C** adopted; `PlacementPolicy` stays forbidden, because a flag declares whether and a policy would decide how.
- **Admission owns the test, the result, the recommended level, the override and the BR-005 gate** — three additive `admission_placement_*` tables. Position **A** adopted.
- **Assessment owns nothing placement-related.** Position **B** is *not* adopted, and the tie was broken **on structure, not on tier** (A and B are both T1). The decisive facts, cited to code at ADR-033 §20.3: `assessment_results.student_id` is NOT NULL while a placement candidate has no `students` row; there is no type discriminator and ADR-034 R-3 rejected `assessment_type` and `PLACEMENT`; `assessments.level_id` is NOT NULL, which inverts the causality of a test whose purpose is to *determine* a level; and the ratified catalog presumes an enrolled student in a group. Assessment ownership would require three simultaneous reversals of a FROZEN ADR's core invariants — a redesign of ADR-034, not an amendment to it.
- **What position B keeps:** `PlacementTestCompleted` remains an authorized event and stays open for a future enrolled-student capability, which §20.10 explicitly does **not** grant to Admission by inheritance.
- **No `Placement` bounded context** — no source names one, and ADR-028 admits contexts only through a BCMP discovery act.
- **Enrollment is untouched.** See the §6.2 correction above.

The reconciliation sketched in the paragraph above ("Assessment owns the test, Program owns the policy, Admission consumes the result") was a candidate and is **rejected** in its Assessment half, for the reasons just given.

| Capability | Status |
|---|---|
| Placement test as a concept | **OWNER_DECIDED** (§29 OD-2) — the requirement exists and stays in Product Truth; ~~ownership still CONFLICT (CR-A5)~~ **ownership RULED 2026-08-24 (ADR-033 §20.2): Admission** |
| `requires_placement_test` flag on Program | **OWNER_DECIDED** (§29 OD-2) — a Program may require a placement test; **MISSING** in code, ~~blocked by CR-A5 ownership~~ **UNBLOCKED 2026-08-24 → ACT-23** (on `programs`, not `curricula`/`levels`/`scopes`) |
| Placement gate on admission approval | **OWNER_DECIDED** (§29 OD-2) — where required, placement must complete before admission approval or enrollment progression (BR-005); **MISSING** → **ACT-25**, ruled a **guard on the existing `Confirm` command**, not a new state and not a new edge (ADR-033 §20.7 — Amendment A1's matrix stays exhaustive) |
| Placement result → recommended level | **OWNER_DECIDED** (§29 OD-2) — placement yields a result and a recommended level, which management may override; **MISSING** → **ACT-24**. **Ruled 2026-08-24:** the recommended level is **recorded as a human judgment, never derived** — no scoring band, threshold, mapping table or default may be written (ADR-033 §20.6), and an override is appended **beside** the recommendation, never over it |
| Recommended level does not auto-mutate enrollment | **OWNER_DECIDED** (§29 OD-2) — placement never automatically mutates enrollment. **Reinforced:** E-1 stands in full; the gate never auto-creates a placement record either (ADR-033 §20.7) |
| Placement re-evaluation on contest | **NOT_DECIDED** — named once, no rule. §29 OD-2: it may exist **only** if a detailed policy is specified later. **Unchanged by GOV-03** — `retake` stays forbidden vocabulary and retake semantics are listed undecided at ADR-033 §20.10 |
| Placement test **fee** (500 DA in the price list; "Placement Test Fees" as a revenue line) | **CONFLICT (CR-A6)** vs "registration is free" — reconcilable if the fee attaches to the test rather than the registration, but no document says so. **Untouched by GOV-03** — no fee column exists on any placement table |

---

## 7. ENROLLMENT

| # | Requirement | Status | Evidence |
|---|---|---|---|
| E-1 | Enrollment is its **own bounded context**; Admission hands off and never writes enrollment persistence | **DECIDED** and honoured | BR-106; ADR-033 §8; verified — Admission imports nothing from Enrollment's write side |
| E-2 | Enrollment carries an 11-state lifecycle with assign / transfer | **DECIDED** and implemented | ADR-029 |
| E-3 | The handoff direction is Admission *requests* → Enrollment *creates* | **DECIDED** — **inverted in practice** | The shipped intake requires the enrollment to **already exist**; Admission then confirms it. Ownership is correct; ordering is reversed |
| E-4 | The admission that produced an enrollment is traceable to it | **MISSING** | No `enrollment_id` on `admission_requests`; the detail screen links to the *student*, not the enrollment |
| E-5 | Group assignment is part of enrollment, not admission | **DECIDED** | `enrollment_group_assignments` |
| E-6 | Promotion / repeat parameters | **NOT_DECIDED** | Promote currently uses prompt-grade input and is policy-unguarded |
| E-7 | Level completion / promotion policy | **NOT_DECIDED** | `completion_policies` table exists; the rule content does not |

Live data: 22 enrollments across 20 students.

---

## 8. PROGRAMS / CURRICULA / LEVELS / GROUPS

### 8.1 The hierarchy

```
Subject → Program → Curriculum → Level → (Book Package → Book Products)
                                    ↓
                                  Group   ← students are assigned here
```

**Status: DECIDED and implemented.** ADR-044 Phase 1 + Phase 2. This is the healthiest area of the product.

Live probe (active programs only):

| Program | Curricula | Active levels |
|---|---|---|
| Family and Friends | 1 | 13 |
| Beehive | 1 | 13 |
| Les Loustics | 1 | 6 |
| Edito | 1 | 5 |
| Imagine | 1 | 4 |

54 levels total, **42 active**. Inactive programs: `Grammar Friends` (deliberately deactivated — see §13), `Beginner Track`, `ENGLISH` (legacy).

### 8.2 Groups

| # | Requirement | Status | Evidence |
|---|---|---|---|
| G-1 | Groups are created by **management decision**, never automatically by the system | **DECIDED** | T1: the system never creates groups; ADM-000 stage 4 |
| G-2 | Management sets the number of registrations needed to open a group | **NOT_DECIDED** | T1 188,940 states the principle; no threshold parameter exists |
| G-3 | Admission must **NOT** create groups | **DECIDED** and honoured | Verified: no group call anywhere in the Admission BC |
| G-4 | Group owns **operational pricing**; Finance reads, never sets | **CONFLICT (CR-2 / CR-3 / GC-2 / GC-3)** | Re-ratified four times (BD-005, BR-FIN-035, ADR-030, ADR-035, ADR-044 Q7) — **no price column exists on `groups`** |
| G-5 | Group owns **teacher assignment** | **DECIDED** (BD-005) — domain + table exist, **0 rows, no API, no UI** | `group_teacher_assignment` |
| G-6 | Group split / merge recommendations | **CONFLICT (PT-C2 / CR-A4)** | T1's manager decision queue names split and merge explicitly |
| G-7 | Group capacity / demand thresholds | **OWNER_DECIDED (OD-G7)** | **OD-G7** (owner ruling, 2026-09-02) — **Seat predicate:** a group seat is occupied *only* when `enrollment.status = ACTIVE` **and** `enrollment.current_group_id` = the target group. **Do not occupy a seat:** `PAUSED`, `PENDING`, `WAITING_PLACEMENT`, `WAITING_PAYMENT`, and every terminal status. Not to be reinterpreted via non-terminal status, `TERMINAL_STORAGE_STATUSES`, `enrollment_group_assignments.ended_at`, or the presence of `current_group_id` alone. **Exposure:** occupancy is **NOT** part of `GroupResponse` or the Group aggregate; it is exposed only through a bounded read/query capability or an equivalent Reports/Dashboard metric. **Capacity stays declarative:** `min_capacity`/`max_capacity` remain declarations only. **Preserved exclusions:** capacity enforcement, automatic blocking at `max_capacity`, `available_seats`, full/available group state, waitlist, reservation/temporary-hold semantics, admission thresholds, scheduling logic, teacher-scope changes. Demand thresholds are **not** settled by OD-G7 (see G-2). Record only — no implementation authorized. |

Live data: 7 groups.

---

## 9. TEACHERS / SUBJECTS / TEACHER ASSIGNMENT

| # | Requirement | Status | Evidence |
|---|---|---|---|
| T-1 | Teacher is a first-class entity with a lifecycle | **DECIDED** and implemented | ADR-041; 7 teachers live |
| T-2 | Teacher → Group assignment is owned by Group | **DECIDED**, domain-only | Tables + domain exist; **no API, no UI, 0 rows** |
| T-3 | Teacher subject capability | **DECIDED**, table exists | `teacher_subject_capability` |
| T-4 | "Who teaches Group A?" is answerable in the product | **MISSING** | Answerable only lesson by lesson. The coordinator's core staffing job is impossible today |
| T-5 | Admission must **NOT** assign teachers | **DECIDED** and honoured | |
| T-6 | Teacher sees only their own lessons and groups | **DECIDED** (intent) / **MISSING** | `GET /lessons?teacher_id=` already exists; no default filter |
| T-7 | Teacher compensation | **CONFLICT (PT-C1)** | See §18 |
| T-8 | `teachers.salary` is visible to any holder of `teachers.view` — and Teacher holds `teachers.view` | **DEFECT + NOT_DECIDED (GD-6)** | Teachers can read colleagues' salaries. This is the only place compensation data surfaces and it is ungated |

---

## 10. SCHEDULE

| # | Requirement | Status | Evidence |
|---|---|---|---|
| S-1 | Staff can see the week's classes and reach the lesson and attendance from them | **DECIDED** and implemented as an **interim** client-derived view | Blueprint V2 §12 |
| S-2 | The full **Scheduling BC** — recurrence, rooms as resources, holidays, cancellations, make-up sessions, conflict detection | **NOT_DECIDED** | Designed in T1/T2, never authorized. Do not confuse it with the interim view |
| S-3 | Week starts Saturday | **DECIDED** and implemented | Algerian school week |
| S-4 | Teacher default filter "my lessons" | **MISSING (UX only)** | No backend needed |
| S-5 | The client week-scan caps at 100 lessons | **Known bound** | 9 lessons live — no current risk, disclosed |
| S-6 | Server-side `?from=&to=` filter | **MISSING** | P1 backend, small |

---

## 11. ATTENDANCE

| # | Requirement | Status | Evidence |
|---|---|---|---|
| A-1 | **Reception/Admission records attendance; Teacher is view-only** | **DECIDED** | ADR-032 + ratified actor decision; 403 verified |
| A-2 | Attendance is anchored to sessions | **DECIDED** | ADR-032 |
| A-3 | Attendance **corrections** are rejected vocabulary | **DECIDED — do not build** | ADR-032 |
| A-4 | The attendance **workspace** is the only primary surface | **DECIDED** — **violated in code** | The legacy `/attendance` route is still live and shows UUID slices as primary labels for sessions, enrollments and students — a wrong-student data-entry risk. A P0 defect, not a conflict |
| A-5 | Attendance thresholds, justified absence | **NOT_DECIDED** (E-8) | `POLICY_UNDEFINED` register |
| A-6 | Bulk atomic save | **MISSING** | Current save is a per-student loop, honestly disclosed |

Live data: 16 attendance records, 3 learning sessions.

---

## 12. ASSESSMENT / STUDENT PROGRESS

| # | Requirement | Status | Evidence |
|---|---|---|---|
| AS-1 | Assessment lifecycle `SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED` with roster grading | **DECIDED** and implemented | ADR-034 |
| AS-2 | Assessment **types and triggers** are frozen | **DECIDED — do not extend** | ADR-034 freeze |
| AS-3 | Configurable curriculum assessment model (sections, plans, mappings, learning objectives, skills) | **DECIDED** and implemented as reference data | ADR-044; `academic_assessment_*` tables |
| AS-4 | Student Progress as a dedicated product surface | **NOT_DECIDED** | Blueprint V2 §18 proposes it as P1; fragments exist inside Student 360 |
| AS-5 | Teaching Progress completion by the teacher | **CONFLICT (PT-C2)** | Named in T1's teacher task list; no surface |
| AS-6 | A grader without `students.view` sees UUID slices instead of names | **DEFECT** | Honest placeholders required |

Live data: 2 assessments.

---

## 13. BOOKS / ACADEMIC CATALOG

**The most solid area of the product.** ADR-044 Phase 2 shipped and is verified end to end.

### 13.1 The verified hierarchy

```
Subject → Program (publisher shown) → Curriculum → Level (42 active)
        → Book Package (35) → Book Products (64) ← built from 64 publisher source books
```

Live probe of `book_source_books.resource_type`: `MAIN_COURSE_BOOK` **29**, `WORKBOOK` **29**, `GRAMMAR_BOOK` **6** — total 64.

### 13.2 The mappings the mandate asked to verify

| Claim | Verified | Evidence |
|---|---|---|
| **Grammar Friends is a GRAMMAR_BOOK resource inside Family & Friends** — never a program, curriculum, level, or navigation item | **CONFIRMED — DECIDED** | Reclassification act: 6 GF source books remain active with `resource_type=GRAMMAR_BOOK`, re-homed into F&F packages `PKG-FNF-L1/L3/L5/L7/L9/L11` (each now 3 books: Class Book + Workbook + Grammar Friends SB). The `Grammar Friends` program row is **`is_active = false`** in the live DB, confirmed by probe. Removed from `SUBJECT_OF_PROGRAM` in both `AcademicCatalog.tsx` and `SourceBooksList.tsx`. 90 GF units preserved |
| F&F Starter = Class Book + Workbook (no grammar); L1–L12 resolve partners by odd/even unit range | **CONFIRMED** | 13 active F&F levels (Starter + 12) |
| **Beehive** Starter + L1–12 | **CONFIRMED** | 13 active levels |
| **Édito** A1–C1 | **CONFIRMED** | 5 active levels |
| **Les Loustics** L1–6 | **CONFIRMED** | 6 active levels |
| **Imagine** L1–4 | **CONFIRMED** | 4 active levels |
| Publishers OUP / Didier / Hachette FLE shown on program cards | **CONFIRMED** | |
| Human labels everywhere — "Class Book" / "Workbook" / "Grammar Book", never `MAIN_COURSE_BOOK` or `book_source_books` | **DECIDED** | Blueprint V2 P-06 |
| **Package-first**: staff never browse a physical book outside its Package | **DECIDED** | Blueprint V2 P-02 |
| Historical preservation: past events retain the configuration context that gave them meaning | **DECIDED** | ADR-044 Phase-0 register; FNF historical reference reparenting act |

### 13.3 What books are NOT

| Capability | Status |
|---|---|
| Book **sale**, price, purchase history, stock | **NOT_DECIDED** — a whole capability family, GOVERNANCE_REQUIRED (Master Scenarios E2). Configuration only today |
| Book/package pricing carried by Product or Package | **CONFLICT (CR-3)** — ADR-044 Q7 permits it while restating that Group owns pricing |
| Level → required package surfaced at registration | **MISSING (UX only)** — the data exists |

---

## 14. STUDENT 360

| # | Requirement | Status | Evidence |
|---|---|---|---|
| S360-1 | One deep workspace holding everything about one student | **DECIDED** and implemented | Blueprint V2 P-03, §9 |
| S360-2 | Tabbed, deep-linkable, lazy-loaded, route-is-state | **DECIDED** — **not implemented** | Currently a 704-line monolith with an 8-fetch fan-out; Blueprint V2 P-10 |
| S360-3 | A **Finance tab** inside Student 360 | **DECIDED** — **not implemented** | Currently a per-enrollment contract link column |
| S360-4 | Arabic name displayed as secondary alongside Latin primary | **DECIDED** and implemented | `first_name_ar` / `last_name_ar`, `dir="rtl"` |
| S360-5 | Books section per student | **MISSING** | |
| S360-6 | No raw UUID as a primary label | **DECIDED** — **violated** in the attendance block and on `AdmissionDetail` | Blueprint V2 P-06 |

Live data: 20 students.

---

## 15. FINANCE / ACCOUNTS RECEIVABLE

### 15.1 The certified chain

```
enrollment ──▶ financial_contract ──▶ invoice ──▶ payment
 (owner:          (Finance,            (1 per        (1 per invoice,
 Enrollment)       single-writer)       contract,     immutable, ≤ balance)
                                        at creation)      ├──▶ refund (recording-only)
                                                          └──▶ receipt (ADR-045 engine)
```

### 15.2 DECIDED and implemented

| # | Truth | Authority |
|---|---|---|
| F-1 | Student-facing Finance is **Accounts Receivable only** — one AR book, not accounting, not treasury | ADR-035 (FROZEN), re-affirmed ADR-040 |
| F-2 | The financial obligation belongs to the **enrollment**; `financial_contracts.enrollment_id` is the only anchor | ADR-035 §4/§6 |
| F-3 | Finance is **single-writer** on its own tables; it never writes `enrollments`, and Enrollment never writes finance | ADR-035 §6 |
| F-4 | Money is `Numeric(12,2)`, currency **DZD**; **overpayment is impossible** (`amount ≤ balance`) | ADR-035; ADR-040 |
| F-5 | Payments are **write-once immutable**; invoices and payments are never rewritten or deleted; invoice totals never change | ADR-040 |
| F-6 | Six payment methods ratified — CASH / CHEQUE / CARD / BANK_TRANSFER / ONLINE / WALLET | ADR-035 §5.3, superseding the cash-only BD-025 |
| F-7 | Refunds are **recording-only** — no money movement, full-refund default, single-step authorization, cumulative cap, idempotency key | ADR-040 D1–D6 |
| F-8 | Cancel is blocked (409) if any payment exists, unless refunds cover it | ADR-040 |
| F-9 | Receipts belong to the **ADR-045 document engine**, not to Finance; printing is always manual | ADR-045 T5, Q12 |
| F-10 | Admission must **NOT** own Finance | Verified: zero finance references in the Admission BC, zero admission references in Finance |

**Live reality: 1 contract, 1 invoice, 1 payment, 0 refunds.** The entire Finance model has been exercised once. The refund path is certified, permissioned, UI-complete and has never run.

### 15.3 CR-1 / GC-1 — billing cadence, the highest-priority Finance conflict

| | Documented (never withdrawn) | Implemented (no document records the change) |
|---|---|---|
| Trigger | monthly cycle start, or enrollment activation mid-month | contract creation, once |
| Rule | BR-FIN-001 *"Each active enrollment generates one invoice per billing period"* | one invoice, ever |
| Period | `billing_period_days` = 30 | none |
| Due | `payment_due_days` = 15 | `due_date` typed by hand, never acted on |
| Pro-ration | BR-FIN-006 for mid-month activation | none |
| Overdue | BR-FIN-013 → OVERDUE → reminders → DelinquencyPolicy | no OVERDUE state exists |

**Why it conflicts:** this is not a set of missing features, it is a **different billing model**. Every downstream absence — outstanding, aging, reminders, delinquency, installments, year-closing, carry-forward — is a consequence of it.

**Decision required (GD-1):** (a) ratify one-shot-per-contract as the product model and formally retire BR-FIN-001/003/006/013–015; (b) ratify monthly billing and schedule it as a new ADR.

**BLOCK: no Finance business rule beyond the existing chain may be implemented until GD-1 is answered.**

Recurring billing and cadence, verified rather than assumed: the documented model is monthly per active enrollment; the built model is one-shot; **no document anywhere records a decision to change it.**

### 15.4 Other Finance positions

| Capability | Status |
|---|---|
| Study Contract auto-created on enrollment | **NOT_DECIDED** — BR-FIN-008/034 documented, subscriber never built |
| Invoice **line items** (TUITION / BOOKS / MATERIALS / ACTIVITIES) | **NOT_DECIDED** — BR-FIN-007; one scalar amount today |
| Outstanding / aging / delinquency | **CONFLICT** — blocked by GD-1 |
| Credit / credit transfer | **OUT_OF_SCOPE** — rejected vocabulary, ADR-035 |
| Server-side student-account aggregation | **MISSING** — currently a client join |
| Receipt for **every** payment (BR-FIN-011) vs on-demand generation (ADR-045) | **CONFLICT (CR-11 / GC-7)** — minor, but the rule says "every" |
| `financeFormat.ts` derives an `OVERPAID` status the backend cannot produce | **Dead branch** — P2 cleanup |

---

## 16. FAMILY / GUARDIAN FINANCIAL RELATIONSHIPS

### 16.1 The six candidate mechanisms, each tested

| Option | Supported? | Evidence |
|---|---|---|
| **A. Independent invoices per student** | **YES — the only supported mechanism, and it is what exists** | One contract per enrollment, one invoice per contract, one payment per invoice. Reinforced by MAS field evidence: *"three consecutive receipts (NOT one receipt for three siblings)"* |
| **B. One family invoice** | **NO** | `invoices.contract_id` is a single FK to one enrollment-anchored contract. No invoice can span two children |
| **C. Shared payment allocation** | **NO — architecturally excluded** | `payments.invoice_id` is a single non-null FK; `payment_allocations` is on ADR-035's rejected list |
| **D. Family discount** | **DOES NOT EXIST** | The term appears nowhere in either repository |
| **E. Sibling discount** | **NOT_DECIDED** | One bullet in FIN-000 P-05. No rule, no percentage, no base, no cap, no owner, no trigger, no approval path |
| **F. Another documented mechanism** | **None found** | The nearest artifact is admission-side and was rejected |

### 16.2 Status

**NOT_DECIDED**, with four independent blockers, each needing its own decision:

1. ~~No guardian identity to group by (§4, CR-A3).~~ **DISCHARGED 2026-08-24 (act GOV-02, ADR-037 §18): guardian identity is owned by the Students BC and is groupable by `student_guardians.guardian_id`. This discharges the blocker and decides nothing else.**
2. No sibling-discount rule content (E-1).
3. No cross-invoice allocation, by architecture (ADR-035).
4. The only empirical field evidence points the other way (three separate receipts).

**Blockers 2, 3 and 4 stand untouched, so family billing remains NOT_DECIDED.** ADR-037 §18.7 states this in terms: the party model ships with no payer field, no family invoice and no discount hook — not even behind a flag or a nullable column "for later".

**Do not prototype a family account.** If the school genuinely runs family accounts, that is *new production evidence* and the correct response is a Discovery act, not a screen. **Unaffected by act GOV-02.**

**Note the asymmetry with §4:** the guardian *relationship* (1..N students) is well-attested in T1 and is a live CONFLICT worth resolving — **resolved 2026-08-24 by act GOV-02**. The guardian *financial* relationship is a different question, and on that one the sources are near-silent. Resolving GD-2 does not by itself authorize family billing — **and it did not: GOV-02 discharged blocker 1 only.**

---

## 17. PRICING / DISCOUNTS / CONTRACTS / INVOICES / PAYMENTS / RECEIPTS / REFUNDS

### 17.1 Pricing — documented vs built

```
DOCUMENTED:
Program → Curriculum → Level → Group ──owns price──▶ [read at invoice time]
   ──▶ PriceSnapshot (deferred) ──▶ Invoice line items ──▶ Payment

BUILT:
… → Level → Group   (no price anywhere)
Human types 3 numbers ──▶ contract.base_amount / discount_amount / registration_fee
                     ──▶ invoice.amount = base − discount + fee   (one scalar)
```

**Not one link of the documented chain exists.** Prices are contract-level literals typed by a human — the one option the design documents never proposed. The school's price list lives in the operator's head; two contracts for the same level can differ silently, with no audit trail and no rule violated.

| Conflict | Positions | Status |
|---|---|---|
| **CR-2 / GC-2** — pricing ownership vs existence | *"Group owns pricing, Finance consumes"* re-ratified **four times** (BD-005, BR-FIN-035, ADR-030, ADR-035, ADR-044 Q7) — vs no price column on `groups`, no `GroupPriceSet` producer | **CONFLICT** |
| **CR-3 / GC-3** — which artifact carries the price | BD-005: the Group — vs ADR-044 Q7: Book Products **and** Packages may carry operational pricing, *while restating* Group ownership | **CONFLICT** |

**Decision required (GD-3, GD-4):** build the price producer, or formally record that pricing stays manual; and name the carrier with an explicit precedence rule if more than one is allowed.

### 17.2 Fee ownership

| Fee | Documented owner | Built location | Status |
|---|---|---|---|
| Tuition | Group price → invoice line TUITION | `contract.base_amount`, manual | **CONFLICT** (wrong model) |
| Registration fee | *undocumented anywhere* | `contract.registration_fee` | **Implemented, unsourced** |
| Discount | Finance, under DiscountPolicy | `contract.discount_amount`, manual, untyped | **NOT_DECIDED** |
| Books | Group Book Package (BR-FIN-004); ADR-044 Q7 permits Product/Package pricing | nowhere | **CONFLICT (CR-3)** |
| Materials | invoice line MATERIALS (BR-FIN-007) | nowhere | **NOT_DECIDED** |
| Activities | invoice line ACTIVITIES (BR-FIN-007) | nowhere | **NOT_DECIDED** |
| **Placement test (500 DA)** | price list + "Placement Test Fees" revenue line | nowhere | **CONFLICT (CR-A6)** vs free registration |

### 17.3 Discounts — every documented concept

| Discount | Rule content | Status |
|---|---|---|
| Sibling | **none** | **NOT_DECIDED** |
| Family | *term absent from both repositories* | **DOES NOT EXIST** |
| Early payment | name only | **NOT_DECIDED** |
| Manual | percentage or fixed, approval above threshold (BR-FIN-019/020); P-FIN-02's 4 parameters never implemented | **NOT_DECIDED** — a bare scalar exists: no type, no reason, no actor, no threshold |
| Scholarship | mechanism stated (*"applied as a discount"*, BR-FIN-021), eligibility never | **NOT_DECIDED** |
| Promotion / referral | names only | **NOT_DECIDED** |
| Group-defined discounts | BR-FIN-036: Finance never defines them; Group may (future) | **OUT_OF_SCOPE** for now |

**CR-7 / GC-8 — discount audit fields.** BR-FIN-032 requires every discount to record the authorizing actor and the reason. The entity that carried those fields was rejected with the island; the surviving column carries neither. **Money is reduced today with no recorded reason** — an audit gap, not merely a missing feature. **Decision required (GD-7):** restore the fields additively, or formally withdraw BR-FIN-032.

### 17.4 Configuration reality

**Configurable today:** currency, base/discount/registration-fee amounts (manual), payment method, payment reference, invoice due date, refund reason and return method, receipt template.

**Designed but nonexistent — 7 policies, 31 parameters, 0 implemented:** `BillingPolicy` (4), `DiscountPolicy` (4), `RefundPolicy` (4), `DelinquencyPolicy` (4, deferred), `CashSessionPolicy` (4, rejected), `CreditPolicy` (3, deferred), `AuditPolicy` (3).

**Not configurable and not designed:** group price, fee catalog, sibling/family discount, installment plans, late fees, payment plans, cash drawer parameters, expense categories, compensation rates.

---

## 18. FINANCE BOUNDARIES — CASH, PAYROLL, EXPENSES

**This section supersedes the treatment of these three topics in all prior audits.** They previously read as settled exclusions. The primary source shows they are not settled as *product* decisions.

### 18.1 What the ERP governance says

| Boundary | ERP position | Authority |
|---|---|---|
| Cash session / cash desk / treasury | **REJECTED** — the island was authored against a parallel data model; `cash_sessions` was one of 7 island tables with 0 rows in live PostgreSQL. Rejected vocabulary includes cash management, session accounting, general ledger, cash movements, allocations | ADR-035 R-2/R-4; BCMP-008R; PC-002 |
| Payroll / teacher compensation | **NOT AUTHORIZED** — belongs to a future HR/Personnel BC. `payroll.*` permissions deliberately not created. Master Scenarios K5: *"Do NOT claim payroll is implemented"* | ADR-044 Q16; ADR-045 |
| Expenses / money-out | Recorded by the prior Finance audit as *"never designed anywhere… no vision document to recover"* | Finance audit §L |

### 18.2 PT-C1 — what the primary source actually says

The Finance audit's factual claim about expenses is **incorrect**. The design conversation contains a full As-Is description and a derived design:

| Element | Primary source | Content |
|---|---|---|
| Cash-only operation | T1 164,041 | *"المدرسة تعمل كاش فقط"* — the school works cash only; the box is counted and recorded on paper |
| **Change (الفكة)** | T1 164,090–164,120 | A student pays 2000 DA against 1750 DA due: `Cash Received = 2000`, `Change Returned = 250`, `Net Payment = 1750`. Explicitly: **change is not a discount** |
| Cash Register aggregate | T1 164,056–164,084 | Opening balance, current amount, every cash-in, every cash-out, closing balance. Worked example: `Opening 20,000 + Payment 2,000 − Change 250 − Electricity 5,000 = Closing 16,750` |
| **Event-driven payroll** | T1 164,124–164,148 | *"Payroll عندكم Event Driven وليس Calendar Driven"* — not month-end, but `Group Completed → Teacher Eligible → Generate Payroll` |
| Teacher contract types | T1 164,152–164,181 | Today: per-student (e.g. 400 DA per child completing 8 sessions). Design must accommodate per-student, per-session, fixed salary, per-hour, per-group, and combinations → a **Compensation Policy** |
| Reception salary | T1 164,185–164,193 | Fixed monthly — so payroll must support more than one contract type |
| **Expense Management** | T1 164,197–164,214 | Electricity, water, rent, internet, insurance, maintenance, supplies, cleaning — *"كلها تخرج من الصندوق أو البنك"* |
| The proposed BC | T1 164,220–164,258 | A **new** `Financial Operations` BC containing Cash Register, Cash Movement, Expense, Payroll, Payroll Contract, Salary, Salary Payment, Treasury — with existing Finance keeping Student Contract, Invoice, Payment, Refund, Discount |
| The monthly cycle | T1 164,264–164,283 | `Opening Cash → Student Payments → Expenses → Teacher Payroll → Reception Payroll → Closing Cash`. Noted at the time as *"لم تكن موجودة في الـ Blueprint، وهي أساسية"* (absent from the blueprint, and essential) |
| The philosophy | T1 164,319–164,343 | *"هدف EduNova ليس أن يكون Odoo أو SAP"* — name it `Financial Operations`, not `Accounting` |
| Blueprint ratification | Manifesto §9 | *"EduNova's Financial Operations manages operational money movement, not accounting"* — naming Treasury, Revenue, Pricing, **Compensation**, **Expenses** |
| The next step that never happened | T1 164,291–164,309 | *"KB-005 — School Financial Operations Knowledge Base"*. **No such file exists in either repository** |

**Why it conflicts.** ADR-035 rejected specific *code* — an island with zero production artifacts — and was right to do so on that ground. It did not, and could not, decide that the academy does not handle cash, pay teachers, or incur expenses. Two of the five items in T1's own manager decision queue are compensation decisions (*raise teacher Ahmed's rate to 450 DA from 1 October*; *approve a bonus for teacher Mohamed*), and the accountant's task list is composed almost entirely of these excluded capabilities. The manifesto — a blueprint-tier ratified document — names Compensation and Expenses as part of Financial Operations.

**What is genuinely settled:** that these capabilities do **not** belong inside the existing student-facing AR Finance context. T1 and ADR-035 agree on that. The disagreement is about whether they belong in the **product** at all, as a separate bounded context.

**Decision required (PT-C1) — the single largest scope question facing EduNova:**

- (a) Authorize a **`Financial Operations` Discovery act** (the KB-005 that was planned and never written), leading to its own ADR and a new bounded context covering Cash Register, Change, Expense, Payroll with a Compensation Policy, and Treasury.
- (b) Formally record that school-side money-out is **permanently out of product scope**, that MAS will keep running its cash box, teacher pay and expenses on paper, and amend the manifesto §9 accordingly.
- (c) Authorize a reduced slice — most plausibly Cash Register + Change first, since change handling is already entangled with the AR payment path and is the one item that touches existing certified code.

**Until PT-C1 is ruled, the honest statement of the boundary is: EduNova does not manage the school's cash box, expenses, or teacher pay, and no document has decided whether it ever will.**

### 18.3 Two consequences that must not be glossed

1. **BR-FIN-029 is contradicted by design (CR-4 / GC-4).** Payments are recorded with no session, no shift, no drawer. That is certified behaviour, but the rule forbidding it was never formally withdrawn — only orphaned with its island. **Decision required (GD-9):** withdraw it explicitly, or reinstate it.
2. **Change (الفكة) has no representation.** A cash payment of 2000 DA against 1750 DA due is recorded as a 1750 DA payment; the 2000 in and 250 out are invisible. This is correct for AR and incomplete for the cash box — and it is the precise seam where PT-C1 touches shipped, certified code.

### 18.4 Do not resurrect the rejected island

Whatever PT-C1 decides, the rejected `CashSession` architecture is not the starting point. ADR-035 §13 and Finance v1.1 R-10 require fresh production evidence re-verified in Discovery. **T1 164,041 is exactly that evidence** — it is the owner describing real practice — but it must go through Discovery, not straight to code.

---

## 19. USERS / RBAC / ROLE-SPECIFIC UI

| # | Requirement | Status | Evidence |
|---|---|---|---|
| R-1 | Every endpoint is permission-gated | **DECIDED** and implemented | 91 codes, verified live |
| R-2 | Navigation is permission-filtered | **DECIDED** and implemented | `AppShell.tsx`; Blueprint V2 §31 |
| R-3 | Identity administration is gated by the `super_admin` system role — the only role-name gate in the frontend, by design | **DECIDED** | ADR-026 |
| R-4 | Canonical **Receptionist** role | **NOT_DECIDED** | Never named in governance at all |
| R-5 | Canonical **Cashier** role | **NOT_DECIDED (GD-5)** | Master Scenarios: *"OPEN whether a canonical cashier role is needed"* — while FIN-000 §3 names Cashier the **primary** Finance actor |
| R-6 | Canonical **Academic Coordinator** role | **NOT_DECIDED** | |
| R-7 | Salary visibility as a distinct permission | **NOT_DECIDED (GD-6)** + live defect | No code splits it from `teachers.view` |
| R-8 | Any **new permission vocabulary** | **OUT_OF_SCOPE** without governance | |
| R-9 | Guardian / parent portal | **OUT_OF_SCOPE** for V1 | Deferred; ~~also blocked by the absent party model~~ **the party-model block is removed (act GOV-02, 2026-08-24) — the portal stays OUT_OF_SCOPE for V1 on its own terms, and ADR-037 §18.10 item 7 confirms it. `guardian_portal` remains a forbidden token (§18.8)** |

**Two different gaps, deliberately separated.** Missing *roles* (no seeded role object) are fixed by a seed act. Missing *permissions* (no code exists for the action) require a vocabulary decision, and new vocabulary is currently on the do-not-build list.

---

## 20. DOCUMENTS / CERTIFICATES / REPORTS

| # | Requirement | Status | Evidence |
|---|---|---|---|
| D-1 | A **generic document and report engine** owns templates, documents, certificates and receipts | **DECIDED** and implemented | ADR-045 |
| D-2 | Receipts belong to the engine, **not** to Finance | **DECIDED** | ADR-045 T5 |
| D-3 | Printing is **always manual** | **DECIDED** | ADR-045 Q12 |
| D-4 | Reports are **config-driven typed data sources**, not an analytics module | **DECIDED** | ADR-045 T2 |
| D-5 | Official documents carry immutable snapshots and audit events | **DECIDED** and implemented | `official_document_snapshots`, `document_audit_events` |
| D-6 | Analytics / BI / notification modules | **OUT_OF_SCOPE** | Not modules; the engine provides report *definitions* only |

Live data: **0 templates, 0 certificates, 0 documents generated.** The engine is built and has never been used.

---

## 21. WORK QUEUE / OPERATIONAL WORKFLOWS

### 21.1 PT-C2 — the Operations Center

| Position | Content |
|---|---|
| **A** | T1: the Work Queue / Operations Center is the product's identity. *"بدل أن يرى الموظف مجرد قوائم، يرى مهام عمل"* (191,072 — instead of lists, the employee sees work items). Owner's response: *"فكرة عبقرية اعجبتني كتيرا… و عند اكمال المهمة يسجلها لانها اكتملت"* (191,114 — a brilliant idea; and on completing a task it records that it is done). Renamed `Operations Center` (191,128), given a four-layer architecture (192,262–192,290), declared *"مشروعًا استراتيجيًا داخل EduNova، وليس مجرد Dashboard"* (192,252). A follow-up document was planned: **ADR-023 — Operational Work Management** (192,206), specifying what a Work Item is, when it is created, who creates it, who closes it, and how it binds to domain events, permissions and notifications |
| **B** | No ADR-023 exists in the ERP (the ADR sequence runs 025–045; the only `ADR-023` in the workspace is an unrelated `graphify-out/obsidian/ADR-023 Module Communication.md`). No governance document. No `work_item`, `work queue` or `operations center` symbol anywhere in `backend/app` or `frontend/src`. No table |

**Why it conflicts:** a capability the primary source calls the product's identity, explicitly endorsed by the owner, with a named follow-up document, was never carried into the ERP governance chain. This is not a deferral — deferrals are recorded. There is no record.

**Decision required:** (a) authorize the ADR-023 that was planned, and treat the Operations Center as the strategic layer T1 describes; (b) formally record it as out of scope for V1 with a target release; (c) declare it abandoned. **Do not build any part of it before this ruling** — in particular, do not add task lists to existing workspaces as an approximation.

**Dependency note:** the Operations Center consumes domain events. Its Reception queue is largely the Admission pipeline (blocked by CR-A1); its Manager queue is largely group recommendations (CR-A4) plus compensation approvals (PT-C1); its Accountant queue is almost entirely PT-C1. It cannot be scoped before those rule.

### 21.2 Workflows that do exist

| Workflow | Status |
|---|---|
| Registration (5-step wizard) | **CONFLICT (CR-13)** — see §5 |
| Admission → cancel / enroll / note | **DECIDED** as built; **CONFLICT (CR-A1)** as designed |
| Enrollment → group assign / transfer | **DECIDED** and implemented |
| Schedule → lesson → attendance handoff | **DECIDED** and implemented |
| Student → contract → payment → receipt | **DECIDED** and implemented, exercised once |
| Coordinator staffing a group with a teacher | **MISSING** — no API, no UI |
| Teacher's day | **MISSING** — no workspace |
| Manager's decision queue | **CONFLICT (PT-C2)** |

---

## 22. TENANT ISOLATION

| # | Requirement | Status | Evidence |
|---|---|---|---|
| TI-1 | **Tenant-by-construction** — `tenant_id` NOT NULL from the first migration of each context | **DECIDED** and implemented | ADR-027, ADR-028; verified across the Admission, Finance and Student contexts |
| TI-2 | Tenant-scoped write repositories | **DECIDED** and implemented | ADR-028 §9 |
| TI-3 | **Zero translation** — `school_id` mirrors `tenant_id` verbatim at the API boundary | **DECIDED** | ADR-027 |
| TI-4 | Unscoped reads are legal only for ownership probes that separate 404 from 403 | **DECIDED** | ADR-028 P3; ID-008A; verified in `admission.py` |
| TI-5 | The concurrency `version` token is never exposed at the API | **DECIDED** | ADR-028 P4 |
| TI-6 | A user from another tenant receives 403, not data | **DECIDED** and verified | |
| TI-7 | Schema changes are **additive-only** | **DECIDED** | ADR-028 |

This is the most consistently honoured area of the product. No conflicts.

---

## 23. UX / UI PRINCIPLES

Blueprint V2 §31 self-declares binding for UX. **It binds screens, navigation and labels. It cannot create or remove a business rule** — which is why §5's CR-13 is a conflict rather than a resolution.

| # | Principle | Status |
|---|---|---|
| P-01 | **Workflow over tables** — if a job needs more than 2 page transitions, the workflow is broken | **DECIDED** |
| P-02 | **Package-first** — books live inside Packages, Packages inside Levels | **DECIDED**, implemented |
| P-03 | **One cockpit, one deep workspace** — Reception (today) + Student 360 (one student) | **DECIDED**, implemented |
| P-04 | **Context travels** — once a student or group is selected, finance/attendance/schedule travel with it | **DECIDED**, partial |
| P-05 | **Progressive depth** — Subject→Program first; Curriculum/Level/Package on drill-down | **DECIDED**, implemented |
| P-06 | **Honest emptiness** — no raw UUID as primary content; `—` plus a note plus the next action | **DECIDED**, violated in three places (legacy attendance, `AdmissionDetail`, assessment fallbacks) |
| P-07 | **Arabic is a citizen, not a field** — Latin required, Arabic optional, `dir="rtl"` on inputs, never auto-translated, display shows Latin primary + Arabic secondary | **DECIDED**, implemented in Student, **absent from Admission** |
| P-08 | **P2 never pollutes P0** | **DECIDED** |
| P-09 | **No corporate ERP** — Finance is Student Account → Contract → Payment → Remaining → Receipt. No ledger, no double-entry | **DECIDED** |
| P-10 | **Route is state** — catalog view, schedule week, Student 360 tab live in the URL | **DECIDED**, not implemented |
| P-11 | Human-readable labels everywhere — never internal enum tokens in the UI | **DECIDED**, partially violated (raw `NEW` / `CANCELLED` badges) |
| P-12 | Full RTL shell flip | **OUT_OF_SCOPE** for V1 — deliberately deferred |

**Arabic identity, verified:** implemented end to end in the Student context — `first_name_ar` / `last_name_ar` columns, domain fields, events, commands, DTOs, mapper, handlers, schemas, API, and four frontend surfaces with correct `dir="rtl" lang="ar"`. **Entirely absent from Admission**, for applicant and guardian alike, and `AdmissionRequestCreate` sets `extra="forbid"`, so this cannot be closed in the frontend. A name taken in Arabic at the counter is lost if the person arrives through Admission.

**Note — 2026-08-24 (act GOV-02).** An Arabic *guardian* name now has a home: `guardians.full_name_ar String(150)` nullable is authorized by ADR-037 §18.5, with the P-07 discipline attached in terms — **no transliteration and no auto-fill from `full_name`**. This closes ACT-27 field 12's conditional (*"Arabic guardian names follow P-07 if and only if GOV-02 authorizes a guardian entity that can carry them"*). The Admission-side gap for the **applicant** is unchanged and is not touched by this act.

---

## 24. EXPLICIT NON-GOALS

Each is excluded for a stated reason. **This is a boundary to communicate, not a backlog to clear.**

| Non-goal | Reason | Status |
|---|---|---|
| Legal accounting, general ledger, double-entry, tax reporting, financial statements | EduNova is not Odoo or SAP; accounting is downstream | **OUT_OF_SCOPE** (T1 + manifesto + ADR-035) |
| Attendance corrections | Rejected vocabulary | **OUT_OF_SCOPE** (ADR-032) |
| Assessment types and triggers | Frozen | **OUT_OF_SCOPE** (ADR-034) |
| Credit / credit transfer | Rejected vocabulary | **OUT_OF_SCOPE** (ADR-035) |
| Universal Person entity | Rejected at BCMP-006 | **OUT_OF_SCOPE** |
| Analytics / BI / notification modules | Not modules; ADR-045 gives report definitions only | **OUT_OF_SCOPE** |
| Parent and student portals | Deferred; also blocked by the absent party model | **OUT_OF_SCOPE** for V1 |
| Book sale, purchase history, stock | A new capability family | **NOT_DECIDED** |
| Full Scheduling BC (recurrence, rooms, holidays, cancellations, make-up, conflicts) | Designed, never authorized | **NOT_DECIDED** |
| Family accounts / family billing | No party model, no rule content, field evidence contradicts | **NOT_DECIDED** |
| Any new permission vocabulary | Requires governance | **OUT_OF_SCOPE** without a decision |
| MAS import automation | Gates not re-verified | **NOT_DECIDED** |
| Full RTL shell flip | Deliberately deferred | **OUT_OF_SCOPE** for V1 |
| **Cash box / change / expenses / payroll** | **Previously listed here as excluded — now reclassified** | **CONFLICT (PT-C1)** — see §18 |

---

## 25. NEW CONFLICTS FOUND BY THIS ACT

| ID | Conflict | Position A | Position B | Why it conflicts | Decision required |
|---|---|---|---|---|---|
| **PT-C1** | **School financial operations** — cash box, change, expenses, teacher payroll | T1 164,041–164,309: the owner describes all of it as live practice; a `Financial Operations` BC is designed; manifesto §9 names Compensation and Expenses | ADR-035 rejects cash sessions; ADR-044 Q16 refuses payroll; the prior Finance audit records expenses as never designed | The ADR rejections were engineering judgments about island code with zero rows, not product decisions that the school does not do these things. The Finance audit's factual claim about expenses is contradicted by T1 | **Authorize a Financial Operations Discovery (the planned KB-005), or formally exclude school-side money-out from the product** |
| **PT-C2** | **Operations Center / Work Queue** | T1 191,070–192,290: called EduNova's identity, endorsed by the owner, given a four-layer architecture and a named follow-up document ADR-023 | No ADR-023, no governance record, no code, no table | A capability the primary source treats as strategic was never carried into governance, and there is no record of a decision to drop it | **Authorize ADR-023 Operational Work Management, defer with a target, or declare it abandoned** |
| **PT-C3** | **Teacher compensation model** | T1 164,124–164,181: event-driven (`Group Completed → Teacher Eligible → Generate Payroll`), per-student today (400 DA per child completing 8 sessions), with a Compensation Policy accommodating per-session, per-hour, fixed and per-group | Prior audits: *"not documented"* on every question — hourly vs monthly, payable-hour definition, session counting, cancellation, replacement | The prior audits' finding of total silence is wrong; T1 answers several of these questions directly. What remains genuinely undocumented is narrower | **Subsumed by PT-C1** — but the model must be read from T1, not treated as greenfield |
| **PT-C4** | **Change (الفكة) in cash payments** | T1 164,090–164,120: `Cash Received` / `Change Returned` / `Net Payment`, explicitly *not* a discount | The payment record stores only the net amount | AR is correct; the cash box is unrepresentable. This is the one seam where PT-C1 touches certified code | **Ruled by PT-C1**, but flagged separately because it is the smallest coherent slice |
| **PT-C5** | **Documentation currency** | Prior audits and this one keep re-discovering the same stale claims | Aug-15 governance still says 56 permissions, no books, no wizard, no schedule UI, no student finance hub; the live seed holds **91** codes and all five shipped | Every future implementer is misdirected by documents that were true two weeks ago. Carried forward from CR-8, still unfixed | **Authorize a docs-only synchronization act appending dated post-act sections** |
| **PT-C6** | **Named authorities that do not exist** | The mandate names `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` and `chat[1].html`; T1 names `KB-005 School Financial Operations Knowledge Base`; T1 names `ADR-023` | None of the four exist in either repository | Governance cites authorities nobody can read. `EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` was also named by a prior mandate and does not exist | **Produce them, point to where they live, or declare them absent so they stop being cited** |

---

## 26. FINAL DECISION TABLE

| Domain | Product Truth | Status | Evidence | Decision Needed |
|---|---|---|---|---|
| **Product vision** | An operations management system for a language academy; not accounting; multi-tenant; DZD | DECIDED | T1 192,106; manifesto §9; ADR-027/035 | — |
| **Four-layer architecture** | Operations Center over Decision Intelligence over Business Domains | CONFLICT (PT-C2) — **confirmed unresolved** by OD-5 | T1 192,262–192,290 vs no ADR, no code | Authorize ADR-023, defer with a target, or abandon — **the owner has explicitly withheld authorization** |
| **Personas** | Receptionist, Teacher, Cashier, Coordinator, Admin, Super Admin | DECIDED (set) / NOT_DECIDED (3 of 6 unseeded) | 3 roles live; 91 codes | GD-5 — seed canonical roles or leave to each school |
| **Role-specific UI** | Each role lands on its workspace and sees the work it must do today | CONFLICT (PT-C2) | T1 191,108–191,220 | Ruled with PT-C2 |
| **Reception cockpit** | The receptionist's home, actionable | DECIDED, implemented | Blueprint V2 §7 | — |
| **Admission pipeline** | 9 states, permanent history, never deleted. `NEW → ENROLLED` / `NEW → CANCELLED` is explicitly rejected | **OWNER_DECIDED** (OD-1) — was CONFLICT (CR-A1) | Owner ruling 2026-08-22 over T1 190,349/190,351; supersedes ADR-033 R-6 §7 §11 §13 on intent | GD-A1 **RULED**. ~~Outstanding: **ADR-033 amendment act** before any code~~ **DISCHARGED** — ADR-033 Amendment A1, act GOV-01, 2026-08-24 (§19.3–§19.4). Buildable: ACT-17 |
| **Contact / follow-up history** | Every attempt: date, user, result, notes, next follow-up. Follow-up dates are first-class workflow data | **OWNER_DECIDED** (OD-1) | Owner ruling 2026-08-22; BR-105/109 | ~~Outstanding: ADR-033 §11 amendment~~ **DISCHARGED** — A1 §19.5 authorizes `admission_contact_attempts` (BR-105/109 field set) and the projected `next_follow_up_date`. Buildable: ACT-18, ACT-19 |
| **Management decision** | The system recommends; management decides; the system never creates groups | **OWNER_DECIDED** (OD-1) — was CONFLICT (CR-A4) | Owner ruling 2026-08-22; ADM-000 stages 4–5 | GD-A4 **RULED on principle**. ~~Outstanding: ADR-033 §13 vocabulary amendment~~ **DISCHARGED** — A1 §19.5–§19.7 authorize `admission_management_decisions` and `admission.decide`. Buildable: ACT-21. **The demand threshold is still unspecified** |
| **Demand recommendation** | open_group / urgent / insufficient / merge / growth_trend — recommendation only, never automatic group creation | **OWNER_DECIDED** (OD-1) — was CONFLICT (CR-A4) | Owner ruling 2026-08-22; `ADMISSION_PIPELINE.md` | ~~Outstanding: ADR-033 §13 vocabulary amendment~~ **Vocabulary released** — A1 §19.6; A1 §19.5 rules it a **read model, no recommendation table**. **ACT-20 still blocked on the threshold**, not on the ADR |
| **Enrollment handoff** | Admission requests; Enrollment creates; Admission never persists enrollment | **OWNER_DECIDED** (OD-1), reaffirming DECIDED and honoured (ordering inverted) | Owner ruling 2026-08-22; ADR-033 §8; verified | — (add `enrollment_id` traceability) |
| **Guardian → 1..N students** | A guardian may have one or more students; siblings derive from the shared guardian and are never a first-class entity | **OWNER_DECIDED** (OD-3) — was CONFLICT (CR-A3 / CR-5) — **OWNING CONTEXT RULED 2026-08-24** | Owner ruling 2026-08-22; T1 122,227; BOUNDARY_REVIEW:43 | ~~GD-2 **narrowed, still open** — name the owning context (a Guardian BC, or the Student BC with an ADR-037 R-9 amendment)~~ **GD-2 DISCHARGED — act GOV-02, 2026-08-24: the Students BC, via ADR-037 §18 (Amendment A1, R-9 amended). Nothing any more.** |
| **Student → 1..N guardians** | Father / mother / other — preserved as a required possibility | **OWNER_DECIDED** (OD-3) — **REPRESENTABLE 2026-08-24** | Owner ruling 2026-08-22; T1 122,227 | ~~Ruled with GD-2 (owning context)~~ **RULED with GD-2 — `student_guardians.relationship` ∈ {FATHER, MOTHER, OTHER}, optional in both directions (ADR-037 §18.5)** |
| **Preliminary registration is free** | No payment, no student account | **OWNER_DECIDED** (OD-1) — reaffirmed | Owner ruling 2026-08-22; T1 190,349; BR-102 | — |
| **Payment during registration** | The wizard collects "Amount paid now" | CONFLICT (CR-13) — **unchanged** | Blueprint V2 §10 *"Step 4 does NOT collect payment"* vs the shipped wizard. OD-1 reaffirms the rule for *preliminary* registration but does not classify the wizard's step 4 | GD-8 — ratify or revert |
| **Placement test** | Required per Program; gates admission approval; yields a recommended level management may override; never auto-mutates enrollment | **OWNER_DECIDED** (OD-2) on *existence*; ~~**CONFLICT (CR-A5)** on *ownership*~~ **OWNERSHIP RULED 2026-08-24 (act GOV-03, ADR-033 §20)** | Owner ruling 2026-08-22; T1 138,402 (Admission) vs 152,367 (Assessment) vs 135,299 (Program policy) — **the A/B tie broken on structure, ADR-033 §20.3** | ~~GD-A5 — name the owner of test, result and policy.~~ **DISCHARGED.** Program declares *whether*; **Admission owns test, result, recommended level, override and gate**; Assessment owns nothing; Enrollment untouched → **ACT-23, ACT-24, ACT-25**. The requirement itself was never droppable |
| **Placement fee (500 DA)** | A revenue line in the price list | CONFLICT (CR-A6) | vs "registration is free" | GD-A6 — state which act the fee attaches to |
| **Enrollment lifecycle** | 11 states, assign / transfer | DECIDED, implemented | ADR-029 | — |
| **Promotion policy** | — | NOT_DECIDED | Promote is prompt-grade and unguarded | Specify parameters |
| **Academic hierarchy** | Subject → Program → Curriculum → Level → Package → Products | DECIDED, implemented | ADR-044 Phase 1–2; live probe | — |
| **Grammar Friends** | A GRAMMAR_BOOK resource inside Family & Friends — never a program | DECIDED, implemented, **verified** | Reclassification act; program row `is_active=false`; 6 GF books in F&F packages | — |
| **Beehive / Édito / Les Loustics / Imagine** | 13 / 5 / 6 / 4 active levels, one curriculum each | DECIDED, **verified live** | DB probe | — |
| **Book sale / stock / purchase history** | — | NOT_DECIDED | Master Scenarios E2 | Whole capability family — specify or exclude |
| **Group creation authority** | Management decides; the system recommends | DECIDED (principle) / NOT_DECIDED (threshold) | T1 188,940 | Define the demand threshold |
| **Group owns pricing** | Group owns operational pricing; Finance reads | CONFLICT (CR-2) — **confirmed unresolved** by OD-7 | Re-ratified 4× vs no price column anywhere | GD-3 — build the producer, or record that pricing stays manual. Explicitly NOT resolved by this act |
| **Which artifact carries price** | Group vs Book Product/Package | CONFLICT (CR-3) — **confirmed unresolved** by OD-7 | BD-005 vs ADR-044 Q7 | GD-4 — name the carrier and a precedence rule. Explicitly NOT resolved by this act |
| **Teacher assignment** | Group owns teacher assignment | DECIDED, domain-only (0 rows, no API) | `group_teacher_assignment` | GD-10 — authorize the API slice |
| **Teacher compensation** | Event-driven; per-student today; a Compensation Policy for other types | CONFLICT (PT-C1 / PT-C3) — **evidence affirmed, resolution withheld** by OD-4 | T1 164,124–164,181 + manifesto §9 vs ADR-044 Q16 | **PT-C1** — dedicated Financial Operations act |
| **Salary visibility** | — | NOT_DECIDED + live defect — **confirmed governance-required** by §30 | Teachers can read colleagues' salaries | GD-6 |
| **Schedule (interim)** | Weekly Saturday-first view over lessons and sessions | DECIDED, implemented | Blueprint V2 §12 | — |
| **Scheduling BC** | Recurrence, rooms, holidays, cancellations, make-up, conflicts | NOT_DECIDED | Designed, never authorized | Authorize or defer with a target |
| **Attendance actor** | Reception records; Teacher view-only | DECIDED | ADR-032 | — |
| **Attendance corrections** | — | OUT_OF_SCOPE | Rejected vocabulary | — |
| **Assessment lifecycle** | 4 states, roster grading, frozen types | DECIDED, implemented | ADR-034 | — |
| **Student Progress surface** | — | NOT_DECIDED | Blueprint V2 §18 (P1) | Specify or defer |
| **Student 360** | One deep workspace, tabbed, deep-linkable, with a Finance tab | DECIDED (contract) / not implemented | Blueprint V2 §9 | — (UX work, no decision needed) |
| **Finance = AR only** | One AR book; obligation anchored to the enrollment; single-writer | DECIDED, implemented | ADR-035 FROZEN | — |
| **Billing cadence** | Monthly per active enrollment, 30-day period, 15-day due, pro-rated | CONFLICT (CR-1) — **confirmed unresolved** by OD-6 | BR-FIN-001/003/006 vs one-shot at contract creation, with **no document recording the change** | **GD-1 — highest Finance priority.** Explicitly NOT resolved by this act |
| **Payments** | Immutable, ≤ balance, 6 methods | DECIDED, implemented | ADR-035/040 | — |
| **Refunds** | Recording-only, no money movement | DECIDED, implemented, **0 rows** | ADR-040 | — |
| **Receipts** | ADR-045 engine, manual printing | DECIDED, implemented | ADR-045 | BR-FIN-011 "every payment" vs on-demand (CR-11) |
| **Invoice line items** | TUITION / BOOKS / MATERIALS / ACTIVITIES | NOT_DECIDED | BR-FIN-007; one scalar today | Ruled with GD-1 |
| **Discount audit fields** | Every discount records actor and reason | CONFLICT (CR-7) | BR-FIN-032 vs a bare amount | GD-7 — restore additively or withdraw the rule |
| **Sibling / family discount** | Named once, no rule content | NOT_DECIDED — **confirmed unresolved** by OD-8 | FIN-000 P-05 | GD-12 — specify or exclude. **Guardian → 1..N (OD-3) does not decide this** — **and act GOV-02 did not either: ADR-037 §18.7 forbids any discount hook on the party model** |
| **Family billing** | Independent invoices per student is the only supported mechanism | NOT_DECIDED (as a capability) — **confirmed unresolved** by OD-8 | Field evidence: three separate receipts, not one | ~~Blocked behind GD-2.~~ **GD-2 discharged 2026-08-24; family billing is NOT unblocked** — §16.2 blockers 2, 3 and 4 stand (no discount rule, no cross-invoice allocation by ADR-035, contrary field evidence). **Guardian → 1..N (OD-3) does not decide this** |
| **Legal guardian vs financial payer** | Never distinguished anywhere | NOT_DECIDED — **confirmed unresolved** by OD-8 | E-14 | Draw the distinction or record that there is none — **act GOV-02 explicitly declined to draw it (ADR-037 §18.10 item 5); no `payer_id` ships with the party model** |
| **Cash box / change / treasury** | The school works 100% cash; change is not a discount | CONFLICT (PT-C1 / PT-C4) — **evidence affirmed, resolution withheld** by OD-4 | T1 164,041–164,120 vs ADR-035 R-2/R-4 | **PT-C1** — a dedicated Financial Operations governance/discovery act. Must **not** be inserted into the AR Finance BC |
| **Expenses** | Electricity, water, rent, internet, insurance, maintenance, supplies, cleaning | CONFLICT (PT-C1) — **evidence affirmed, resolution withheld** by OD-4 | T1 164,197–164,214 + manifesto §9 vs "never designed" | **PT-C1** — dedicated Financial Operations act |
| **BR-FIN-029 (no payment outside an open session)** | Never formally withdrawn | CONFLICT (CR-4) | vs certified sessionless payments | GD-9 |
| **RBAC gating** | Every endpoint and nav item permission-gated | DECIDED, implemented | 91 codes | — |
| **Canonical roles** | Receptionist / Cashier / Coordinator | NOT_DECIDED — **confirmed governance-required** by §30 | Cashier is the *primary* Finance actor in FIN-000 and has no role | GD-5 |
| **Documents / certificates / reports** | ADR-045 engine; reports are typed sources, not analytics | DECIDED, implemented, **never used** | 0 templates, 0 certificates live | — |
| **Work Queue / Operations Center** | Every user sees "what work must I do today?" | CONFLICT (PT-C2) — **confirmed unresolved** by OD-5 | T1 191,070–192,290 vs nothing | Held open until the owner explicitly authorizes it |
| **Tenant isolation** | Tenant-by-construction, scoped repos, zero translation, additive-only | DECIDED, implemented | ADR-027/028 | — |
| **UX principles P-01…P-12** | Blueprint V2 §31 binds UX only | DECIDED | Blueprint V2 | — |
| **Arabic identity** | Part of identity, captured at first contact, never auto-translated | DECIDED — implemented in Student, **absent from Admission** | `student_tables.py:66-67` vs `admission_requests_table.py:28-33` | — (backend work, no decision needed) |
| **Named-but-absent authorities** | 4 documents cited that do not exist | CONFLICT (PT-C6) | Glob probes | Produce, locate, or declare absent |
| **Documentation currency** | Governance is stale on 5 load-bearing points | CONFLICT (PT-C5 / CR-8) | Aug-15 docs vs the live seed | GD-13 — authorize a docs-only sync |

---

## 27. DO NOT IMPLEMENT YET

Every unresolved conflict. **Nothing in this list may be built, prototyped, stubbed, or approximated with a placeholder until the owner rules.** Adding a disabled tab or an empty screen asserts that a decision has been made.

### Tier 1 — blocks the largest scope questions

| ID | Blocked until | What must not be built |
|---|---|---|
| **PT-C1** | A **dedicated Financial Operations governance/discovery act** (OD-4). The owner affirmed the evidence and explicitly withheld resolution | No cash register, cash movement, change field, expense record, payroll, payroll contract, salary payment, or treasury — **and no "coming soon" affordance for any of them.** Equally: do not re-assert in any document that expenses were "never designed", because T1 designs them. **And do not insert any of it into the existing AR Finance BC** |
| **PT-C2** | A ruling on the Operations Center — **the owner has explicitly withheld it (OD-5)** | No work items, task lists, "my tasks" panels, approval queues, or reminder surfaces — including partial versions bolted onto Reception or the Dashboard |
| **CR-A1 / CR-A4** | ~~**Product intent RULED (OD-1). Now blocked on the ADR-033 amendment act**, not on the owner~~ **NO LONGER BLOCKED — ADR-033 Amendment A1 landed 2026-08-24 (act GOV-01).** Product intent RULED (OD-1); the implementation authorization now exists | ~~Still nothing: no pipeline states, no `admission_contact_attempts`, no state-history table, no follow-up queue, no `ScheduleContact` / `RecordContact` / `Defer` / `Decline` / `Confirm` / `Requeue` commands, no demand aggregation, no recommendation surface, no management-decision record. Every one of those names is on ADR-033's forbidden list and **the ADR has not yet been amended**.~~ **Released by A1 §19.3–§19.7** and buildable under Phase 6: the nine pipeline states, `admission_request_status_history`, `admission_contact_attempts`, the follow-up projection, `ScheduleContact` / `RecordContact` / `Confirm` / `Defer` / `Decline`, `admission_management_decisions`, and the single new code `admission.decide`. **Still forbidden:** `Requeue` (the authorized spelling is `QueueForFollowUp`), any recommendation *table*, any second new permission code, and the demand **surface** until a threshold is specified (ACT-20). An owner ruling on product intent is not an implementation authorization — A1 is |
| **CR-1 / GC-1** | GD-1 (billing cadence) — **explicitly left open by OD-6** | No outstanding, aging, overdue state, reminders, delinquency, pro-ration, installments, invoice line items, or Study-Contract auto-creation |

### Tier 2 — blocks a domain

| ID | Blocked until | What must not be built |
|---|---|---|
| **CR-A5** | ~~GD-A5 (placement **ownership**). The *requirement* is OWNER_DECIDED (OD-2) and may not be dropped; the owning context is still unnamed~~ **NO LONGER BLOCKED — ADR-033 Amendment A2 landed 2026-08-24 (act GOV-03).** The owning context is named: Program declares *whether*, Admission owns the test, the result, the recommended level, the override and the BR-005 gate | ~~No placement test, result, recommended level, `requires_placement_test` flag, or placement gate — in any bounded context, until the owner of test / result / policy is named~~ **Released:** `programs.requires_placement_test`, the three `admission_placement_*` tables, the `placementteststatus` enum, and the gate as a guard on `Confirm` → ACT-23/24/25. **Still forbidden:** `PlacementPolicy`; any Assessment-BC placement artifact; `assessment_type` and `PLACEMENT`; `retake`; any score, band, grade or mapping term; a `Placement` bounded context; any placement fee column; any wiring of `WAITING_PLACEMENT` |
| **CR-A3 / CR-5** | ~~GD-2 (party model **owner**). The Guardian → 1..N relationship is OWNER_DECIDED (OD-3); the owning context is not~~ **NO LONGER BLOCKED — GD-2 ruled 2026-08-24 (act GOV-02, ADR-037 §18 Amendment A1): the owning context is the Students BC** | ~~No `guardians` table, no guardian entity, no guardian search or reuse, no sibling derivation, no family grouping — until a context is named.~~ **Released:** a `guardians` entity, a `student_guardians` link table with `relationship` ∈ {FATHER, MOTHER, OTHER}, guardian search and operator-selected reuse (`students.view`), sibling derivation **as a query**, and a nullable identity-only `guardian_id` FK on `admission_requests`. **Still forbidden:** a `parent_id`/`guardian_id`/`family_id` column on `students`; `persons`/`parties`; `Parent`/`parents` as names; a `Sibling` entity or `siblings` table; `family*`/`household`/`family_account`; `payer*`; `guardian_portal`; `email`/`address`/`status` on the guardian; `is_primary`; a `guardians.*` permission family; automatic guardian matching, merging or backfill. **Sibling is never a first-class entity, and no discount or family billing may be inferred from OD-3 (OD-8) — nor from GOV-02 (ADR-037 §18.7)** |
| **CR-2 / CR-3** | GD-3 + GD-4 (pricing) | No group price field, no `GroupPriceSet`, no `PriceSnapshot`, no package pricing, no pricing UX |
| **CR-A4** | Folded into the CR-A1 row above — the principle is RULED (OD-1); ~~the ADR-033 §13 vocabulary amendment is not~~ the §13 vocabulary was released by A1 §19.6 on 2026-08-24 | ~~No demand aggregation, no recommendation surface, no management-decision record~~ The management-decision record is authorized (A1 §19.5, ACT-21). **Demand aggregation and the recommendation surface remain blocked** — on the unspecified threshold, and A1 §19.5 forbids a recommendation table in any case |
| **CR-13** | GD-8 (registration payment) | Do not "fix" the wizard in either direction. Do not remove the payment step, and do not harden it into a saga — either move presumes the ruling |

### Tier 3 — blocks a feature or needs specification

| ID | Blocked until | What must not be built |
|---|---|---|
| **PT-C4** | PT-C1 | No change / `الفكة` capture on the payment form |
| **CR-A6** | GD-A6 | No placement fee, and no statement in any UI that registration is free *or* paid, until the two are reconciled. **Untouched by ADR-033 Amendment A2 (2026-08-24)** — the authorized placement tables carry no fee, price, or amount column, and none may be added by ACT-23/24/25 |
| **CR-7 / GC-8** | GD-7 | No discount type, reason, actor, or approval threshold |
| **CR-4 / GC-4** | GD-9 | Do not cite BR-FIN-029 as live, and do not delete it |
| **CR-11 / GC-7** | A receipt-policy ruling | No automatic receipt generation on payment |
| **E-1 / GD-12** | A sibling-discount specification — **explicitly not created by OD-3, and confirmed open by OD-8** — **and not created by act GOV-02 (2026-08-24): ADR-037 §18.7 forbids a discount hook on any guardian artifact, and §18.10 item 6 leaves GD-12 open** | No sibling discount, at any percentage |
| **E-14** | A payer-model ruling — **confirmed open by OD-8** — **and confirmed still open by act GOV-02 (ADR-037 §18.10 item 5): the party model carries no `payer_id`, `is_payer` or `payer_type`** | No payer field on payments or receipts |
| **Book sale** | A governance act | No price, stock, sale, or purchase history on books |
| **Scheduling BC** | An authorization | No recurrence, rooms, holidays, cancellations, make-up sessions, or conflict detection |
| **GD-5 / GD-6** | Role and salary rulings | No new permission vocabulary — **with exactly one exception**, `admission.decide`, authorized by ADR-033 A1 §19.7 (2026-08-24). **Which role holds it is still GD-5's ruling**, so no role→code seeding follows from that authorization. **ADR-033 Amendment A2 (act GOV-03) creates no further exception** — placement reuses `programs.update`, `admission.view`, `admission.create` and `admission.decide`, so the count of new codes stays at one |
| **PT-C6** | Locating or declaring the four absent documents | Do not cite `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md`, `chat[1].html`, `KB-005`, or `ADR-023` as if they existed |

### What IS safe to work on without any further ruling

For completeness, so this document does not read as a total freeze. All of these are UX or hygiene work on capabilities that already ship, and none presumes a contested decision:

**Unchanged by the 2026-08-22 owner decisions.** §30 adopts this list verbatim as the authorized hygiene scope. Items 3, 4, 6, 7 and 8 gain weight, because they are the parts of Admission that can be improved without touching the pipeline that ADR-033 still forbids. **(Post-2026-08-24: the pipeline is no longer forbidden — A1 released it. These items stay safe, and are now also a sensible order of work *ahead of* the Phase 6 acts rather than a substitute for them.)**

1. Retire the legacy `/attendance` route by redirecting to the workspace — a live wrong-student risk.
2. Add a resume affordance to the registration wizard naming what was created and what was not — independent of GD-8, since partial failure is possible either way.
3. Replace raw UUIDs used as primary labels on `AdmissionDetail`, in the assessment grading fallbacks, and in the attendance block, with names or honest placeholders.
4. Human-readable status labels at the presentation boundary (`NEW` → "New request").
5. Teacher default "my lessons" filter on Schedule — the endpoint already exists.
6. Arabic name fields on Admission, mirroring the Student BC — backend work, no product decision, since the Student BC sets the precedent.
7. Add `enrollment_id` to admission requests so a converted admission links forward to what it produced.
8. `GET /admission-requests/{id}/notes` — notes are currently write-only, a defect against BR-108 rather than a contested capability.
9. Server-side filters (`lessons ?from=&to=`, `enrollments ?group_id=`) and server-side student-account aggregation.
10. Documentation synchronization (PT-C5), as a docs-only act.
11. Realistic demo data on the demo tenant — needed before any acceptance gate can be honestly run, and requiring its own DB-write authorization.

---

## 28. HOW FUTURE IMPLEMENTATION PROMPTS SHOULD REFERENCE THIS DOCUMENT

A future act should not restate the product specification. It should say:

> Product Truth: `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` §N.
> Status required before starting: the capability must be **DECIDED** in §26.
> If it is CONFLICT or NOT_DECIDED, the act is a **governance act**, not an implementation act.

Three standing rules that follow from this baseline:

1. **Never promote code to truth.** If §26 says CONFLICT and the code does one of the two things, the code is not the answer.
2. **Never resolve a conflict inside an implementation act.** Resolution is a governance act producing an ADR or a ratification document; only then does implementation follow.
3. **When this document and a newer ADR disagree, the ADR wins and this document must be amended in the same act** — otherwise the next reader inherits the staleness problem recorded as PT-C5.
4. **An owner decision (§29) outranks any ADR on product intent, and no ADR on engineering sequencing.** Where §29 marks an ADR position as superseded, do not cite that position as product truth — and do not treat the ruling as permission to build. The named amendment act must land first.

---

## 29. OWNER DECISIONS — PRODUCT TRUTH RECONCILIATION

| | |
|---|---|
| **Act** | OWNER DECISION RECONCILIATION |
| **Date** | **2026-08-22** |
| **Authority** | **T0 — the product owner's explicit ruling during the current review.** T0 outranks T1…T5 on *product intent*. It does not by itself amend any ADR |
| **Effect** | Product intent only. No source, database, migration, seed, test or UI change was made by this act |

**Reading rule.** Where §1–§28 recorded a conflict that this section resolves, the row there is annotated `OWNER_DECIDED` and points here; this section governs. Where this section says a governance or ADR act is still required, **the capability is still not implementable** — a ruling on *what the product is* is not an authorization to *build it*.

**Non-expansion rule.** These rulings decide exactly what they say and nothing adjacent. Guardian → 1..N Students (OD-3) does **not** decide family billing, sibling discounts, or who pays (OD-8). Affirming the evidence for cash and payroll (OD-4) does **not** authorize building them.

**Nothing historical is deleted.** Every superseded ADR position is retained in place and marked, so the record of what was decided, when, and on what rationale stays legible.

---

### OD-1 — Admission is the original demand-management workflow

**Decision.** Admission is a workflow and demand-management system, not a CRUD screen. The original pipeline is restored as Product Truth.

**Previous conflict.** **CR-A1** (§3.4) and **CR-A4** (§3.2 stages 4–5). Position A: T1's 9-state pipeline, contact history, deferral, and the recommend-don't-create principle, in the owner's own words. Position B: ADR-033 R-6 (*"invented business process with no runtime counterpart"*), §7 (lifecycle reduced to `NEW` → `ENROLLED` or `CANCELLED`), §11 (refuses `admission_contact_attempts`), §13 (freezes the vocabulary, forbids `RecommendationGenerated`).

**Owner ruling.** Position A. `NEW → ENROLLED` and `NEW → CANCELLED` are **explicitly rejected** as the product model. The intended workflow is:

```
Inquiry → Preliminary Registration → Waiting / Follow-up → Contact / Contact History
→ Placement Test when required → Placement Result → Recommended Level
→ Demand / Group Recommendation → Management Decision
→ Confirmation / Deferred / Declined / Cancelled → Enrollment Request → Enrollment
```

**What is now DECIDED.**

1. Preliminary registration is **free**; no payment is taken at that step.
2. Contact attempts are **business history**, recorded per attempt.
3. Follow-up dates are **first-class workflow data**, not a derived filter over `created_at`.
4. Waiting and deferred applicants **remain in history**.
5. History is **never silently deleted**.
6. The system **recommends**; management **decides**.
7. The system **never** creates a group automatically.
8. Admission **requests** the Enrollment BC to create the enrollment.
9. Admission **does not own** enrollment persistence.

**What remains NOT_DECIDED.**

- The **demand threshold** at which a recommendation fires (§26, *Group creation authority*).
- The **registration expiration policy** — PR-7 names a 90-day auto-defer with no parameters.
- Whether the **registration wizard's step-4 payment** is preliminary registration or confirmation — **CR-13 / GD-8 survives untouched.** OD-1 reaffirms that *preliminary registration* takes no money; it does not classify the shipped wizard.
- The precise **state set**. The owner named the workflow stages, not a normative enumeration of state codes. ADM-000's nine codes remain the best available reading, not an owner-ratified list. **Resolved for implementation only, 2026-08-24 (ADR-033 §19.3, act GOV-01):** the nine ADM-000 codes are authorized as a **T3 engineering decision inside the owner's decided intent**. That authorization binds the code; it does not convert into an owner ruling, and this line stays NOT_DECIDED at T0.

**Implementation consequence.** The gap described in §3.3 is now a gap against owner-decided Product Truth. Its size is unchanged: three states, no contact history, no follow-up date, no recommendation, no management decision, no state-history audit trail. ~~**None of it may be built yet** — every command and table name involved is on ADR-033's forbidden list.~~ **SUPERSEDED 2026-08-24 by ADR-033 Amendment A1 (act GOV-01).** The names are released and the gap is now buildable under Phase 6 — ACT-17 (nine-state lifecycle + status history), ACT-18 (contact attempts), ACT-19 (follow-up date), ACT-21 (management decision), ACT-22 (coordinator surface). **ACT-20** (demand recommendation) stays blocked, on the threshold above rather than on the ADR.

**Governance act LANDED — GOV-01, 2026-08-24.** ~~**An ADR-033 amendment act**, which must~~ **ADR-033 Amendment A1** discharges all four requirements: (a) the R-6 rationale is corrected — *"no runtime counterpart"* is upheld, *"invented"* is withdrawn against T1 190,349 and T1 190,351 (ADR-033 §19.1); (b) the lifecycle is restored, nine states with an exhaustive transition matrix, no reopen edge (§19.3–§19.4); (c) the §11 refusal of `admission_contact_attempts` is withdrawn on that one point and the table authorized with the BR-105/BR-109 field set (§19.5); (d) the §13 vocabulary is released for the recommendation and decision terms only — the freeze itself is **not** lifted, and §19.6 is now the complete list (§19.6). One new permission code is authorized, `admission.decide`, and no other (§19.7). ~~Until it lands, ADR-033 remains binding on the codebase.~~ ADR-033 **as amended** remains binding on the codebase.

---

### OD-2 — Placement Testing is a real product requirement

**Decision.** Placement Testing stays in Product Truth. It is not dropped, deferred out of the model, or reduced to a note.

**Previous conflict.** **CR-A5** (§6.3) — three primary-source-supported owners for the same capability: Admission (T1 138,402), Assessment (T1 152,367–152,371 and `ADMISSION_DOMAIN_SPEC.md` §17), and Program policy (T1 135,299 / 139,418).

**Owner ruling.** The *requirement* is affirmed. The *ownership question* is untouched and is explicitly left to architecture.

**What is now DECIDED.**

1. A **Program may require** a placement test.
2. Where required, placement must be **completed before** admission approval or enrollment progression.
3. Placement produces a **result** and a **recommended level**.
4. Management **may override** the recommendation.
5. Placement **does not automatically mutate** enrollment.

**What remains NOT_DECIDED.**

- ~~**Ownership** of the test, the result, and the policy. CR-A5 stands, unnarrowed on this point. This document does **not** adopt the Assessment-owns-test / Program-owns-policy / Admission-consumes-result split; that remains a candidate reconciliation, not a ruling.~~ **RESOLVED 2026-08-24 (act GOV-03, ADR-033 §20 Amendment A2) as a T3 architectural decision, exactly as this ruling's "explicitly left to architecture" invites.** Program declares *whether* (one column, `programs.requires_placement_test`); **Admission owns the test, the result, the recommended level, the override and the BR-005 gate**; Assessment owns nothing placement-related; Enrollment is untouched. The candidate split above is adopted in its Program half and **rejected in its Assessment half** — the tie between two T1 positions was broken on structure (ADR-033 §20.3), not on authority. **This resolves the ownership question for implementation; it does not convert into an owner ruling, and it decides nothing else on this list.**
- **Re-evaluation on contest** — permitted to exist **only** if a detailed policy is specified later. Absent that specification it is not part of the product. **Unchanged by GOV-03:** `retake` remains forbidden vocabulary and retake semantics stay undecided (ADR-033 §20.10).
- The **placement fee**. **CR-A6 is untouched.** The 500 DA price-list line still sits against "registration is free", and OD-1's reaffirmation of a free preliminary registration does not resolve it, because no document says which act the fee attaches to. **Still untouched after GOV-03** — no fee column exists on any authorized placement table.

~~**Implementation consequence.** §6.2 remains accurate: nothing exists. `WAITING_PLACEMENT` is still an Enrollment-BC status that no code path can set or clear. No placement entity, table, endpoint, event, flag, gate or screen may be built in **any** bounded context until ownership is named.~~

**Implementation consequence — restated 2026-08-24.** Nothing exists **yet**; the build is now authorized and scoped to ACT-23 (the Program flag), ACT-24 (the Admission test, result and append-only override) and ACT-25 (the BR-005 gate as a guard on `Confirm`). Two corrections to the struck text: the `WAITING_PLACEMENT` claim was **wrong** — it is a ratified ADR-029 §6.3 initial state that `POST /enrollments` can set and that clears to `ACTIVE`/`WAITING_PAYMENT`/`CANCELLED` (see the §6.2 correction); and the moratorium is lifted only for the four persistence items ADR-033 §20.6 names. Everything else placement-shaped — scoring, bands, retakes, fees, notifications, per-level flags, placement for an already-enrolled student, and any Assessment-BC placement artifact — remains unbuildable.

~~**Governance act still required.** **A small governance act naming the owning context** for the test, the result and the policy — separately if need be. This is architectural rather than a product question, and it is the sole remaining blocker on the capability.~~

**Governance act LANDED — GOV-03, 2026-08-24.** Deliverable: **ADR-033 §20 (Amendment A2, APPROVED)**, which names the owning context for the test, the result and the flag; narrows ADR-034 §13 to the Assessment BC, ADR-031 §9 by one column and ADR-044 identically; creates **zero** new permission codes; and adds no state and no edge to Amendment A1's exhaustive §19.4 matrix. The sole remaining blocker on the capability is therefore **discharged**, not lifted.

---

### OD-3 — Guardian → 1..N Students is the real relationship — **OWNING CONTEXT RULED 2026-08-24 (act GOV-02, ADR-037 §18 Amendment A1): the STUDENTS BC**

**Decision.** A guardian may have one or more students. This is a general relationship, **not** a "three siblings" feature.

```
Guardian / Parent 1
    ├── Student A
    ├── Student B
    └── Student C
    └── … 1..N students
```

**Previous conflict.** **CR-A3 / CR-5** (§4.3). Position A: T1 122,227, `ADMISSION_BOUNDARY_REVIEW.md:43` and `ADMISSION_DOMAIN_SPEC.md:540` — Guardian is an Entity with identity, shared across children. Position B: ADR-033 R-4 rejects the Guardian entity in Admission, and ADR-037 R-9 forbids "guardian machinery" in Students. Jointly they left guardian identity owned by no bounded context at all.

**Owner ruling.** The relationship is real Product Truth. Additionally preserved as required possibilities: **one student may have multiple guardians**; **siblings are derived** from the shared guardian relationship; **sibling is NOT a first-class entity**.

**What is now DECIDED.**

1. Guardian → 1..N Students is part of the product.
2. Student → 1..N Guardians remains a supported possibility (father / mother / other).
3. Siblings are **derived**, never modelled as a `Sibling` entity.
4. Option (c) of GD-2 — *accept permanently that guardian identity does not exist* — **is withdrawn.** Some context must own it.

**What remains NOT_DECIDED.**

- ~~**Which context owns guardian identity** — a Guardian BC or table with a student link, or the Student BC with an ADR-037 R-9 amendment. GD-2 is narrowed to these two and is still open.~~ **RULED 2026-08-24 by act GOV-02 — the Students BC, option (b), with R-9 amended (ADR-037 §18).** This was a **T3 decision made on T3 authority**: this ruling's own text says the owning context is "explicitly left to architecture", GOV-02 field 5 records that no owner decision remains on the relationship, and the residue was architectural. **It does not convert into an owner ruling on anything OD-3 or OD-8 withheld.**
- **Guardian as financial payer.** The legal-guardian / financial-payer distinction (E-14) is untouched. **Still untouched after GOV-02 — ADR-037 §18.7 ships the party model with no payer field, and §18.10 item 5 declines the question.**
- **Family billing** and **sibling discount** — see OD-8. Neither follows from OD-3. **Neither follows from GOV-02 either: §16.2's blocker 1 is discharged, blockers 2, 3 and 4 stand.**

**Implementation consequence.** ~~§4.2 is unchanged: two free-text columns, no `guardians` table, no link table, no `payer_id`, and zero matching tables in the live schema. Nothing may be built until the owning context is named~~ — **§4.2 still describes the live schema accurately (nothing is built yet), but the moratorium is lifted for exactly what ADR-037 §18.5 authorizes: `guardians`, `student_guardians`, the `guardianrelationship` enum, and one nullable identity-only `guardian_id` FK on `admission_requests`. Nothing outside that list is released.** The two free-text columns are **retained on both tables and never synchronised by code**, because a backfill would need the deduplication rule §18.10 item 1 withholds — and when it is built, the schema must express the many-to-many link, because a `parent_id` column on the student row cannot represent either direction and was explicitly rejected in the primary source.

~~**Governance act still required.** **GD-2 — a party-model ownership ruling**, which will amend either ADR-033 R-4 or ADR-037 R-9 depending on the context chosen.~~ **Governance act LANDED — GOV-02, 2026-08-24.** Deliverable: **ADR-037 §18 (AMENDMENT A1, APPROVED 2026-08-24)**. Of the two candidates, **ADR-037 R-9 is the one amended** — narrowed, not lifted; **ADR-033 R-4 stands verbatim**, since Admission was not chosen and its own §4 matrix already named the Student BC. **Zero new permission codes.** Unblocks **ACT-26** and **ACT-27**.

---

### OD-4 — Finance operations: evidence affirmed, resolution withheld

**Decision.** The Finance conflicts are **not** silently resolved. The primary-source evidence is affirmed and preserved.

**Previous conflict.** **PT-C1 / PT-C3 / PT-C4** (§18, §25). T1 164,041–164,309 describes the cash register, change (الفكة), cash movements, expenses, teacher compensation, payroll, compensation policies and treasury as live practice; ADR-035 rejects cash sessions and ADR-044 Q16 refuses payroll.

**Owner ruling.** Preserve the evidence. These capabilities **must not simply be inserted into the existing AR Finance BC**. They require a **dedicated Financial Operations governance/discovery act**. Do not implement.

**What is now DECIDED.** Only this: the primary source genuinely describes these operations; the prior claim that expenses were "never designed" is factually wrong; and the resolution path is a dedicated act rather than an extension of AR.

**What remains NOT_DECIDED.** Everything substantive — whether school-side money-out is in the product at all, the cash-session model, the change representation (PT-C4), the expense taxonomy, and the teacher compensation model (PT-C3) including hourly versus monthly, the payable-hour definition, session counting, cancellation and replacement.

**Implementation consequence.** The Tier-1 freeze in §27 stands in full, plus an explicit prohibition on grafting any of it onto the AR Finance BC.

**Governance act still required.** **A Financial Operations Discovery act** — the KB-005 named but absent in T1 (see PT-C6).

---

### OD-5 — Operations Center stays unresolved

**Decision.** Do not implement. **PT-C2 remains unresolved until the owner explicitly authorizes it.**

**Previous conflict.** PT-C2 (§21.1) — T1 191,070–192,290 calls it EduNova's identity and names a follow-up ADR-023 that was never written; there is no governance record, no code and no table.

**Owner ruling.** Authorization is explicitly withheld. The conflict is not closed in either direction: it is neither authorized nor declared abandoned.

**What is now DECIDED.** Only that the decision is reserved to the owner and may not be taken by any implementer or governance act in the meantime.

**What remains NOT_DECIDED.** The whole capability, and with it the four-layer architecture row and the role-specific-UI row in §26, both of which are ruled with PT-C2.

**Implementation consequence.** §27 Tier 1 stands: no work items, task lists, "my tasks" panels, approval queues or reminder surfaces, including partial versions bolted onto Reception or the Dashboard.

**Governance act still required.** None may be started. An explicit owner authorization must come first.

---

### OD-6 — Billing cadence stays a governance decision

**Decision.** Not resolved automatically. **GD-1 / CR-1 remain open until explicitly ruled.**

**Previous conflict.** CR-1 / GC-1 (§15.3) — BR-FIN-001/003/006 specify monthly billing per active enrollment with a 30-day period, a 15-day due and pro-ration; the shipped system bills one-shot at contract creation, and **no document records the change**.

**Owner ruling.** Do not resolve. This act must not pick a side.

**What is now DECIDED.** Nothing. The status is deliberately unchanged.

**What remains NOT_DECIDED.** Cadence, period, due-date policy, pro-ration, and the invoice line-item breakdown (TUITION / BOOKS / MATERIALS / ACTIVITIES) that is ruled with it.

**Implementation consequence.** The §27 Tier 1 CR-1 row stands unchanged.

**Governance act still required.** **GD-1** — still the highest-priority Finance ruling.

---

### OD-7 — Pricing stays a governance decision

**Decision.** Not resolved automatically. **Pricing ownership and carrier conflicts stand until an explicit governance ruling.**

**Previous conflict.** CR-2 (§17.1) — "Group owns operational pricing", re-ratified four times, with no price column anywhere. CR-3 — which artifact carries price: Group (BD-005) or Book Product/Package (ADR-044 Q7).

**Owner ruling.** Do not resolve.

**What is now DECIDED.** Nothing.

**What remains NOT_DECIDED.** The pricing producer, the carrying artifact, the precedence rule between them, price snapshotting, and package pricing.

**Implementation consequence.** The §27 Tier 2 CR-2 / CR-3 row stands unchanged.

**Governance act still required.** **GD-3** (build the producer, or record that pricing stays manual) and **GD-4** (name the carrier and a precedence rule).

---

### OD-8 — Family billing and sibling discount are not decided by OD-3

**Decision.** Guardian → 1..N is DECIDED. **Family billing and sibling discount are NOT decided by that relationship, and no rules may be invented for them.**

**Previous conflict.** Less a conflict than a standing inference risk: §16 tested six candidate family-billing mechanisms and found rule content for none; §17.3 records the sibling discount as named once in FIN-000 P-05 with no rule; E-14 records that legal guardian and financial payer were never distinguished.

**Owner ruling.** Do not invent a sibling discount. Do not invent family billing. Those financial rules remain separate decisions.

**What is now DECIDED.** Only the boundary itself: a structural relationship between people carries **no** financial consequence until a financial rule is written.

**What remains NOT_DECIDED.** Family billing as a capability (~~GD-2-blocked~~ **GD-2 discharged 2026-08-24, but §16.2 blockers 2, 3 and 4 stand, so it is still NOT_DECIDED**), the sibling discount (GD-12), the guardian-as-payer model, and the legal-guardian / financial-payer distinction (E-14).

**Implementation consequence.** The §27 Tier 3 rows for E-1 / GD-12 and E-14 stand unchanged. When the party model is eventually built under OD-3, it must ship **without** any payer field, family invoice, or discount hook — adding one would assert a decision that has not been made. **Discharged as written: act GOV-02 (2026-08-24) authorized the party model, and ADR-037 §18.7 states this requirement in terms — no `payer_id`/`is_payer`/`payer_type`, no family invoice (`invoices.contract_id` stays a single FK), no `payment_allocations`, no sibling or family discount at any percentage, no `household`/`family_account`/guardian balance, and not behind a flag or a nullable column "for later". ACT-26 field 11 requires a test asserting their absence.**

**Governance act still required.** **GD-12** (specify or exclude the sibling discount) and a **payer-model ruling** for E-14.

---

### OD-summary — status transitions made by this act

| Area | Status before | Status after | Still blocked by |
|---|---|---|---|
| Admission model / pipeline / contact history / follow-up | CONFLICT (CR-A1) | **OWNER_DECIDED (OD-1)** | ~~ADR-033 amendment act~~ **nothing — ADR-033 A1 landed 2026-08-24 (act GOV-01)** |
| Recommendation and management decision | CONFLICT (CR-A4) | **OWNER_DECIDED (OD-1)** | ~~ADR-033 §13 vocabulary amendment;~~ the demand threshold, still unspecified (management decision itself is unblocked by A1 §19.5) |
| Preliminary registration is free | DECIDED | **OWNER_DECIDED (OD-1)**, reaffirmed | — |
| Enrollment handoff (Admission requests, Enrollment creates) | DECIDED | **OWNER_DECIDED (OD-1)**, reaffirmed | — (`enrollment_id` traceability is safe UX work) |
| Placement testing exists and gates approval when required | CONFLICT (CR-A5) | **OWNER_DECIDED (OD-2)** on existence | ~~GD-A5 — ownership of test / result / policy~~ **DISCHARGED 2026-08-24 (act GOV-03, ADR-033 §20)** |
| Placement fee (500 DA) | CONFLICT (CR-A6) | CONFLICT (CR-A6) — unchanged | GD-A6 |
| Guardian → 1..N Students; Student → 1..N Guardians; sibling derived | CONFLICT (CR-A3 / CR-5) | **OWNER_DECIDED (OD-3)** on the relationship | ~~GD-2 — owning context~~ **GD-2 DISCHARGED — act GOV-02, 2026-08-24: the Students BC (ADR-037 §18)** |
| Cash / change / expenses / payroll / treasury | CONFLICT (PT-C1 / PT-C3 / PT-C4) | CONFLICT — **evidence affirmed (OD-4)** | Financial Operations Discovery act |
| Operations Center | CONFLICT (PT-C2) | CONFLICT — **explicitly held (OD-5)** | Explicit owner authorization |
| Billing cadence | CONFLICT (CR-1) | CONFLICT — **explicitly held (OD-6)** | GD-1 |
| Pricing ownership and carrier | CONFLICT (CR-2 / CR-3) | CONFLICT — **explicitly held (OD-7)** | GD-3 / GD-4 |
| Family billing / sibling discount / payer model | NOT_DECIDED | NOT_DECIDED — **explicitly held (OD-8)** | GD-12, payer-model ruling — **unchanged by act GOV-02 (2026-08-24), which forbids all three on the party model (ADR-037 §18.7)** |
| Registration wizard step-4 payment | CONFLICT (CR-13) | CONFLICT (CR-13) — unchanged | GD-8 |

### ADR positions superseded on product intent — none deleted

| ADR position | What it says | Effect of the owner decision |
|---|---|---|
| **ADR-033 R-6** | The Admission pipeline is an *"invented business process with no runtime counterpart"* | **Superseded on intent (OD-1).** The premise is factually contradicted by T1. ~~**Requires ADR amendment** — still binding on the codebase until amended~~ **AMENDED 2026-08-24 — A1 §19.1/§19.2.** *"No runtime counterpart"* upheld; *"invented"* withdrawn. Binding text is now ADR-033 as amended |
| **ADR-033 §7** | Lifecycle reduced to `NEW` → `ENROLLED` \| `CANCELLED` | **Superseded on intent (OD-1).** ~~Requires ADR amendment~~ **AMENDED 2026-08-24 — A1 §19.3/§19.4** replace it with nine states and an exhaustive transition matrix |
| **ADR-033 §11** | Refuses `admission_contact_attempts` | **Superseded on intent (OD-1).** ~~Requires ADR amendment~~ **AMENDED 2026-08-24 — A1 §19.5** withdraws the refusal on that one point; the rest of §11 (additive-only, no drops, `tenant_id` NOT NULL, single alembic head) stands |
| **ADR-033 §13** | Freezes the vocabulary; forbids `RecommendationGenerated` and the contact/decision commands | **Superseded on intent (OD-1).** ~~Requires ADR amendment~~ **PARTLY AMENDED 2026-08-24 — A1 §19.6** releases four rows and adds ~25 terms. **The freeze itself is not lifted:** §19.6 is now the complete list, and a term absent from it is still forbidden |
| **ADR-033 R-4** | Rejects the Guardian entity in Admission | **Not superseded.** OD-3 decides the *relationship*, not its owner. Amend only if GD-2 places guardian identity in Admission — **GD-2 ruled 2026-08-24 (act GOV-02) in favour of the Students BC, so R-4 is NOT amended and stands verbatim. Admission gains one nullable identity-only `guardian_id` FK, which is a reference and not ownership (ADR-033 §4 clarifying note)** |
| **ADR-037 R-9** | Forbids "guardian machinery" in Students | ~~**Not superseded.** Amend only if GD-2 places guardian identity in the Student BC~~ **AMENDED 2026-08-24 — act GOV-02, ADR-037 §18 (Amendment A1). NARROWED, not lifted: R-9's ratification of the legacy-parity columns and its prohibition on machinery *on the student row* both stand; the guardian entity carries no `email`. This is the one ADR amended, per GOV-02 field 6** |
| **ADR-037 §11 (vocabulary freeze)** | Forbids a "`guardian entity` beyond the marked two columns" | **Narrowed 2026-08-24 (act GOV-02) by ADR-037 §18.8's exhaustive released list — `guardian`, `guardians`, `student_guardians`, `GuardianId`, `guardianrelationship` + FATHER/MOTHER/OTHER, four commands, four events. `Parent`, `parents`, `persons`, `parties`, `Sibling`, `family*`, `payer*`, `guardian_portal` and a `parent_id` column stay forbidden. A token absent from the released list is forbidden** |
| **ADR-037 §8 / header type ("no new tables")** | A-additive: live table + additive columns only | **Extended 2026-08-24 (act GOV-02) by exactly two tables and one enum (ADR-037 §18.5). Additive-only, no drops, no renames, no existing column altered, `tenant_id` NOT NULL from the first migration, single alembic head preserved** |
| **ADR-035** | Rejects `payment_allocations`; `payments.invoice_id` a single non-null FK | **Not superseded and not touched.** Act GOV-02 authorized no finance change of any kind (ADR-037 §18.7) |
| **ADR-035 R-2 / R-4** | Rejects cash sessions | **Not superseded.** OD-4 affirms the evidence and withholds resolution |
| **ADR-044 Q16** | Refuses payroll | **Not superseded.** OD-4 affirms the evidence and withholds resolution |
| **ADR-034 §13** | Forbids `placement_test`, `placement_result`, `retake`, `assessment_type` and the six assessment types incl. `PLACEMENT` | **Not superseded by any owner decision** — OD-2 left ownership to architecture. **NARROWED 2026-08-24 (act GOV-03, ADR-033 §20.8):** `placement_test`/`placement_result` are narrowed to the **Assessment BC**, which is what R-3 was always about; Admission's `admission_placement_*` names fall outside by construction. `assessment_type`, the six types and `retake` stay forbidden — `retake` everywhere. **Assessment gains nothing** |
| **ADR-031 §9** | Freezes the Program vocabulary; names `PlacementPolicy` forbidden | **Not superseded by any owner decision.** **NARROWED 2026-08-24 (act GOV-03, ADR-033 §20.8):** exactly one column released — `programs.requires_placement_test`. `PlacementPolicy` stays forbidden: a flag declares *whether*, a policy would decide *how*, and the *how* is Admission's |
| **ADR-044 §6** | Re-affirms the ADR-031 §9 freeze while adding Curriculum and Scope | **NARROWED IDENTICALLY 2026-08-24** — the same one column, and no placement dimension on `curricula`, `levels` or `scopes` |
| **ADR-029 §6.3** | Ratifies `WAITING_PLACEMENT` as an Enrollment initial state | **Not superseded and not touched.** ADR-033 §20.7 leaves it exactly as ratified and does **not** authorize wiring it. It also corrects this document's earlier claim that no code path can set or clear it — see §6.2 |

---

## 30. IMPLEMENTATION AUTHORIZATION STATUS

**As of 2026-08-22, after the owner decisions in §29.**

Three tiers, and the boundary between the first two is the point most likely to be misread: **AUTHORIZED PRODUCT TRUTH means the product question is closed, not that code may be written.** Every item in the first list still sits behind at least one governance act named in the second.

### AUTHORIZED PRODUCT TRUTH

Settled by the owner. Not to be re-litigated against an older ADR, and not to be silently simplified in any future act.

| # | Authorized product truth | Source | Implementable now? |
|---|---|---|---|
| 1 | **Admission's original workflow** — Inquiry → Preliminary Registration → Waiting/Follow-up → Contact/Contact History → Placement Test when required → Placement Result → Recommended Level → Demand/Group Recommendation → Management Decision → Confirmation/Deferred/Declined/Cancelled → Enrollment Request → Enrollment | OD-1 | ~~**No** — ADR-033 amendment first~~ **Yes for the pipeline, since 2026-08-24** (ADR-033 A1 §19.3–§19.5 → ACT-17). ~~**Not** the placement/result/recommended-level links (GOV-03)~~ **The placement / result / recommended-level links are also authorized as of 2026-08-24** (A2 §20 → ACT-23/24/25), with the recommended level **recorded, never derived**. Still **not** the demand recommendation (no threshold, ACT-20) |
| 2 | **Preliminary Registration** — free, no payment, no student account, may remain in the pipeline indefinitely | OD-1 | Partly — the free-and-no-account rule already holds; ~~the waiting state does not exist~~ the `WAITING`/`DEFERRED` states are authorized by A1 §19.3 and are non-terminal, so "indefinitely" is now expressible (ACT-17) |
| 3 | **Contact and follow-up** — every attempt recorded as business history; follow-up dates are first-class workflow data | OD-1 | ~~**No** — ADR-033 §11 amendment first~~ **Yes, since 2026-08-24** — A1 §19.5 authorizes `admission_contact_attempts` (BR-105/109 field set) and the projected `next_follow_up_date` (ACT-18, ACT-19) |
| 4 | **Placement requirement** — a Program may require it; where required it gates approval; it yields a result and a recommended level that management may override; it never auto-mutates enrollment | OD-2 | ~~**No** — ownership must be named first.~~ **YES — LANDED 2026-08-24 (act GOV-03, ADR-033 §20 Amendment A2)** → ACT-23, ACT-24, ACT-25. A1 §19.3 still gives placement **no admission state**, and that is preserved: the gate is a **guard on `Confirm`**, so nothing arrives through the pipeline and the §19.4 matrix is unchanged |
| 5 | **Guardian → 1..N Students**, Student → 1..N Guardians, siblings derived and never a first-class entity | OD-3 | ~~**No** — owning context must be named first~~ **YES — LANDED 2026-08-24 (act GOV-02, ADR-037 §18): the Students BC owns it. Authorized scope = `guardians` + `student_guardians` + `guardianrelationship` + one nullable identity-only FK on `admission_requests`; siblings by query; zero new permission codes; no financial field** |
| 6 | **The system recommends; management decides** — the system never creates a group automatically | OD-1 | ~~**No** — ADR-033 §13 amendment first~~ **The decision half: yes, since 2026-08-24** — A1 §19.5/§19.7 authorize `admission_management_decisions` and `admission.decide` (ACT-21). **The recommendation half: no** — the demand threshold is unspecified (ACT-20), and A1 forbids a recommendation table in any case |
| 7 | **Enrollment handoff** — Admission requests, the Enrollment BC creates, Admission never owns enrollment persistence | OD-1 | **Yes, already honoured.** The ordering is inverted in the shipped intake and `enrollment_id` traceability is missing; both are safe corrections |

### GOVERNANCE REQUIRED BEFORE IMPLEMENTATION

| Act | Question to rule | Blocks |
|---|---|---|
| ~~**ADR-033 amendment**~~ **ADR-033 Amendment A1 — LANDED 2026-08-24 (act GOV-01)** | Correct the R-6 rationale; restore the §7 lifecycle; withdraw the §11 refusal; unfreeze the §13 vocabulary | ~~All of Admission items 1, 3 and 6 above~~ **Nothing any more.** All four were done (§19.1–§19.6), and one new permission code — `admission.decide` — was authorized (§19.7). Admission items 1, 3 and the decision half of 6 are now implementable |
| ~~**GD-A5 — placement ownership**~~ **GD-A5 — RULED 2026-08-24 as ADR-033 §20 (Amendment A2, act GOV-03)** | Which context owns the test, the result, and the policy | ~~All placement work~~ **Nothing any more.** Program declares *whether* (`programs.requires_placement_test`); **Admission owns the test, the result, the recommended level, the override and the BR-005 gate**; Assessment owns nothing placement-related; Enrollment untouched. ACT-23/24/25 implementable. **Still blocked, and each needs its own act:** retake semantics, scoring/bands/mappings, the placement fee (GD-A6), placement for an already-enrolled student, and who clears `WAITING_PLACEMENT` |
| **PT-C1 — Financial Operations Discovery** | Cash register, change, cash movements, expenses, teacher compensation, payroll, compensation policies, treasury — in the product or not, and in which BC. **Not** an extension of AR Finance | All school-side money-out |
| **GD-1 — billing cadence** | Monthly per enrollment vs one-shot at contract creation; period, due date, pro-ration, line items | Outstanding, aging, reminders, installments, invoice line items |
| **GD-3 / GD-4 — pricing** | Who produces price; which artifact carries it; the precedence rule | All pricing work |
| **GD-2 — party model** | ~~A Guardian BC, or the Student BC with an ADR-037 R-9 amendment~~ **RULED 2026-08-24 (act GOV-02) — the Students BC, with R-9 amended (ADR-037 §18 Amendment A1)** | ~~Guardian identity, sibling derivation, family grouping~~ **Nothing any more.** Guardian identity, the two cardinalities, search with operator-selected reuse and sibling derivation are all authorized. **Family *billing* was never unblocked by GD-2 and still is not** — §16.2 blockers 2, 3 and 4 stand |
| **GD-12 — sibling discount** | Specify or exclude | Any sibling pricing |
| **PT-C2 — Operations Center** | Explicit owner authorization; nobody else may open it | Work items, task lists, approval queues, reminder surfaces |
| **GD-5 — canonical roles** | Seed Receptionist / Cashier / Coordinator, or leave role definition to each school | Role-specific workspaces beyond what ships |
| **GD-6 — salary visibility** | Who may read compensation | The live defect where teachers can read colleagues' salaries |

Also still open and unchanged by this act: **GD-8** (registration-wizard payment, CR-13), **GD-A6** (placement fee, CR-A6), **GD-7** (discount audit fields, CR-7), **GD-9** (BR-FIN-029), **GD-10** (teacher-assignment API), **GD-13 / PT-C5** (documentation currency), the receipt-generation policy (CR-11), and the **E-14** payer model.

### SAFE EXISTING UX/HYGIENE ACTS

Adopted verbatim from §27, *What IS safe to work on without any further ruling*. Unchanged by the owner decisions — each is UX or hygiene work on a capability that already ships, and none presumes a contested decision.

1. Retire the legacy `/attendance` route by redirecting to the workspace — a live wrong-student risk.
2. Add a resume affordance to the registration wizard naming what was created and what was not.
3. Replace raw UUIDs used as primary labels on `AdmissionDetail`, in the assessment grading fallbacks, and in the attendance block, with names or honest placeholders.
4. Human-readable status labels at the presentation boundary (`NEW` → "New request").
5. Teacher default "my lessons" filter on Schedule.
6. Arabic name fields on Admission, mirroring the Student BC.
7. Add `enrollment_id` to admission requests so a converted admission links forward to what it produced.
8. `GET /admission-requests/{id}/notes` — notes are currently write-only, a defect against BR-108.
9. Server-side filters (`lessons ?from=&to=`, `enrollments ?group_id=`) and server-side student-account aggregation.
10. Documentation synchronization (PT-C5), as a docs-only act.
11. Realistic demo data on the demo tenant — requires its own DB-write authorization.

**A caution on items 3, 4 and 6.** They touch Admission screens whose *workflow* is now owner-decided but still unbuildable. They remain safe **only** as presentation and identity work: rendering an existing status readably is hygiene; introducing a status that does not exist is pipeline work and is forbidden until ADR-033 is amended. **(Post-2026-08-24: ADR-033 *is* amended, so introducing a status is no longer forbidden — but it is now ACT-17's job, under the exhaustive A1 §19.4 matrix. The caution survives in a narrower form: a hygiene pass on these screens must not introduce a status, command, table or permission code that A1 §19.6 does not list.)**

---


## SAFETY VERIFICATION

Executed read-only at the close of this act:

- `git status --porcelain` — the working tree contains the same modified and untracked entries as at the start (98 modified files, ~120 untracked entries of pre-existing work). The only new entry is `verification/EDUNOVA_PRODUCT_TRUTH_V3.md`.
- `git diff --name-only` — unchanged from the pre-act capture; no tracked file was modified by this act.
- `git diff --cached --name-only` — **empty**. Nothing staged.
- `git log --oneline -1` — `b506d9d feat(frontend): add UX-03 reception workspace` — unchanged. Branch `feat/frontend-ux-01`.
- `alembic heads` / `alembic current` — both `d4e5f6a7b8c9`. No migration generated, applied, or downgraded.
- Database access limited to `SELECT`, `count(*)`, `\d`, and `information_schema` reads. No INSERT, UPDATE, DELETE, or DDL.
- No source file, backend, frontend, seed, migration, test, API contract, or configuration was modified. Nothing was reset, checked out, cleaned, stashed, staged, or committed. All pre-existing dirty work was preserved exactly.

```
PRODUCT TRUTH V3 = COMPLETE
SOURCE CODE CHANGED = NO
DATABASE CHANGED = NO
MIGRATION CHANGED = NO
SEED CHANGED = NO
TESTS CHANGED = NO
STAGED = NONE
COMMIT = NONE
IMPLEMENTATION = NOT AUTHORIZED
STOP
```

---

### Safety verification — 2026-08-22 OWNER DECISION RECONCILIATION ACT

Executed read-only at the close of the amendment act:

- `git status --porcelain` — identical to the pre-act capture: **97 modified files, 160 untracked entries** of pre-existing work. `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` remains untracked; this act edited it in place and created nothing else.
- `git diff --name-only` — unchanged from the pre-act capture; no tracked file was modified by this act.
- `git diff --cached --name-only` — **empty**. Nothing staged.
- `git log --oneline -1` — `b506d9d feat(frontend): add UX-03 reception workspace` — unchanged. Branch `feat/frontend-ux-01`.
- `alembic heads` / `alembic current` — both `d4e5f6a7b8c9`. No migration generated, applied, or downgraded.
- Database access was limited to the single read `alembic current` performs against `alembic_version`. No INSERT, UPDATE, DELETE, or DDL, and no business data was read.
- No source file, backend, frontend, seed, migration, test, API contract, or configuration was modified. Nothing was reset, checked out, cleaned, stashed, staged, or committed. All pre-existing dirty work was preserved exactly.

```
OWNER DECISION RECONCILIATION = COMPLETE
DOCUMENT AMENDED = verification/EDUNOVA_PRODUCT_TRUTH_V3.md (§29, §30, status rows)
HISTORICAL EVIDENCE DELETED = NONE
SOURCE CODE CHANGED = NO
DATABASE CHANGED = NO
MIGRATION CHANGED = NO
SEED CHANGED = NO
TESTS CHANGED = NO
UI CHANGED = NO
STAGED = NONE
COMMIT = NONE
IMPLEMENTATION = NOT AUTHORIZED
STOP
```

---

### Safety verification — GOV-01, ADR-033 AMENDMENT A1 ACT (2026-08-24)

Executed read-only at the close of the act:

- **Files edited — four, all documents:** `docs/architecture/adr/ADR-033-admission-domain-modernization.md` (five non-destructive supersession pointers + the new §19), `ADR_INDEX.md` (the ADR-033 registry row, the `## ADR-033` prose section, the `Updated:` line), `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` (§3.2 stage rows 3–6, §3.3, §3.4, §3.5, §26 four rows, §27 three rows, §29 OD-1 + both §29 registers, §30 five rows + the closing caution), `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` (status rows only).
- `git diff --cached --name-only` — **empty**. Nothing staged.
- `git log --oneline -1` — `b506d9d feat(frontend): add UX-03 reception workspace` — unchanged. Branch `feat/frontend-ux-01`. Nothing committed.
- `alembic heads` — **`f6a7b8c9d0e1` (head)**, single. No migration generated, applied, or downgraded; no database access of any kind.
- **No backend, frontend, seed, migration, test, API-contract or configuration file was touched by this act.** The pre-existing dirty working tree (the uncommitted output of the earlier ACTs) was preserved exactly; nothing was reset, checked out, cleaned, stashed, staged, or committed.
- **No historical text was deleted** in ADR-033. Superseded clauses carry pointers; superseded status lines in the Product Truth are struck through and annotated, not removed.

```
GOV-01 = COMPLETE
DELIVERABLE = ADR-033 §19 (AMENDMENT A1, APPROVED 2026-08-24)
DOCUMENTS AMENDED = ADR-033, ADR_INDEX.md, PRODUCT_TRUTH_V3, MASTER_IMPLEMENTATION_PLAN
HISTORICAL TEXT DELETED = NONE
SOURCE CODE CHANGED = NO
DATABASE CHANGED = NO
MIGRATION CHANGED = NO
ALEMBIC HEADS = 1 (f6a7b8c9d0e1)
SEED CHANGED = NO
TESTS CHANGED = NO
UI CHANGED = NO
STAGED = NONE
COMMIT = NONE
NEW PERMISSION CODES AUTHORIZED = 1 (admission.decide) — NOT YET IMPLEMENTED
UNBLOCKED = ACT-17, ACT-18, ACT-19, ACT-21, ACT-22
STILL BLOCKED = ACT-20 (demand threshold), GOV-02, GOV-03, GOV-07, GOV-09
STOP
```

---

### Safety verification — GOV-03, ADR-033 AMENDMENT A2 ACT (2026-08-24)

Executed read-only at the close of the act:

- **Files edited — seven, all documents:** `docs/architecture/adr/ADR-033-admission-domain-modernization.md` (the new **§20**, eleven subsections), `docs/architecture/adr/ADR-034-assessment-domain-modernization.md` (§13 — one forbidden-terms row annotated + a dated clarifying note; **nothing removed from the freeze**), `docs/architecture/adr/ADR-031-program-domain-modernization.md` (§9 — a dated clarifying note releasing one column), `docs/architecture/adr/ADR-044-configuration-driven-academic-model.md` (§6 — the same narrowing), `ADR_INDEX.md` (the `Updated:` line, the ADR-031/033/034/044 registry rows, the `## ADR-033` Amendment line and the new A2 prose paragraph), `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` (§6.2 correction, §6.3 ruling, §26 placement row, §27 Tier 2 CR-A5 + Tier 3 CR-A6 and GD-5/GD-6, §29 OD-2 + both registers, §30 rows 1 and 4 + the GD-A5 governance row), `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` (PHASE MAP row 7, the GOV-03 spec, the Phase 0 summary, the Phase 7 header, ACT-23/24/25 spec fields, the Phase 7 summary, IMPLEMENTATION ORDER rows 18 and 33–35, and the sequencing note).
- `git diff --cached --name-only` — **empty**. Nothing staged.
- `git log --oneline -1` — `b506d9d feat(frontend): add UX-03 reception workspace` — unchanged. Branch `feat/frontend-ux-01`. Nothing committed.
- `git status --porcelain` over `ADR_INDEX.md`, `docs/architecture/adr/` and `verification/` — exactly five tracked documents modified (`ADR_INDEX.md`, ADR-031, ADR-033, ADR-034, ADR-044) and the two Product-Truth/plan files still untracked as before. **No other tracked file was touched by this act**; the pre-existing dirty working tree from the earlier ACTs was preserved exactly, and nothing was reset, checked out, cleaned, stashed, staged, or committed.
- `alembic heads` — **`f6a7b8c9d0e1` (head)**, single. No migration generated, applied, or downgraded; no database access of any kind.
- **No backend, frontend, seed, migration, test, API-contract or configuration file was touched.** The three tables and one column this amendment authorizes are **specified, not created** — they are ACT-23 and ACT-24's work.
- **No historical text was deleted.** Superseded lines are struck through and annotated; the ADR-034, ADR-031 and ADR-044 freezes are **narrowed by dated notes appended beneath them**, with their original text intact.
- **The verification triad does not apply.** GOV-03's fields 7, 8, 9 and 11 are all "None" — it is a documents-only act, so there was no frontend typecheck, vitest run, or backend pytest run to perform.

```
GOV-03 = COMPLETE
DELIVERABLE = ADR-033 §20 (AMENDMENT A2, APPROVED 2026-08-24)
RULING = Program declares WHETHER · Admission owns test/result/recommended level/override/gate · Assessment owns NOTHING · Enrollment UNTOUCHED
DOCUMENTS AMENDED = ADR-033, ADR-034 (§13 narrowed), ADR-031 (§9 narrowed), ADR-044 (§6 narrowed), ADR_INDEX.md, PRODUCT_TRUTH_V3, MASTER_IMPLEMENTATION_PLAN
HISTORICAL TEXT DELETED = NONE
FREEZES LIFTED = NONE (three narrowed)
SOURCE CODE CHANGED = NO
DATABASE CHANGED = NO
MIGRATION CHANGED = NO
ALEMBIC HEADS = 1 (f6a7b8c9d0e1)
SEED CHANGED = NO
TESTS CHANGED = NO
UI CHANGED = NO
STAGED = NONE
COMMIT = NONE
NEW PERMISSION CODES AUTHORIZED = 0 (total still 1: admission.decide, from A1)
NEW ADMISSION STATES = 0 — the BR-005 gate is a guard on Confirm; the A1 §19.4 matrix is unchanged
DERIVATION LOGIC AUTHORIZED = NONE — the recommended level is recorded, never computed
UNBLOCKED = ACT-23, ACT-24, ACT-25
STILL BLOCKED = ACT-20 (demand threshold), GOV-04…GOV-10 (owner decisions withheld), retake semantics, scoring, placement for an enrolled student, WAITING_PLACEMENT wiring, the placement fee (CR-A6)
STOP
```

---

### Safety verification — GOV-02, ADR-037 AMENDMENT A1 ACT (2026-08-24)

Executed read-only at the close of the act:

- **Files edited — five, all documents:** `docs/architecture/adr/ADR-037-students-domain-modernization.md` (the new **§18**, eleven subsections, plus dated in-place annotations on the header type row, R-9, §3, §4, §6, §7, §8, §10, §11 and Final Status), `docs/architecture/adr/ADR-033-admission-domain-modernization.md` (**two notes only** — the R-4 row and a §4 clarifying note; **R-4's decision text is unchanged and this ADR is not amended**), `ADR_INDEX.md` (the `Updated:` line, the ADR-037 registry row, a new `## ADR-037` prose section with the A1 blockquote, and a "not amended by GOV-02" line under ADR-033's amendment list), this file, and `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md`.
- **Plan propagation — complete.** `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` was updated at eleven sites: the GOV-02 spec (heading, an **Outcome** paragraph, and fields 2/5/6/9/10/12/14/15); **PHASE MAP row 8** → READY; the **Phase 0 summary** (four of twelve governance acts now ratified — GOV-11, GOV-01, GOV-03, GOV-02); the **Phase 8 header** (the BLOCKED preamble struck, the released shape stated, the OD-8 paragraph confirmed **unchanged**); **ACT-26** fields 2/5/6/7/8/9/10/11/12/13/14/15; **ACT-27** fields 2/5/6/7/8/9/10/11/12/13/14/15; the **Phase 8 summary** (both acts implementable in the order ACT-26 → ACT-27; the nine §18.10 items recorded as what remains blocked); **IMPLEMENTATION ORDER rows 19, 24, 36 and 37**; the **sequencing note** (GOV-02 ran in place at 19 and was ratified the same day); and three consistency annotations where earlier acts cite GOV-02 as a block — **ACT-04** fields 14/15 and the slice's exclusions table, the finance-aggregate act's field 14, and the Student-360 act's fields 14/15 — each of which **stays excluded**, now because ACT-26 has not shipped rather than because the ruling is missing. **GD-12's dependency (GOV-10 field 13) is satisfied in structure only** — siblings are derivable from `student_guardians`; the discount itself is still an owner decision OD-8 withheld.
- `git diff --cached --name-only` — **empty**. Nothing staged.
- `git log --oneline -1` — `b506d9d feat(frontend): add UX-03 reception workspace` — unchanged. Branch `feat/frontend-ux-01`. Nothing committed.
- `git status --porcelain` over `ADR_INDEX.md`, `docs/architecture/adr/` and `verification/` — six tracked documents modified (`ADR_INDEX.md`, ADR-031, ADR-033, ADR-034, **ADR-037**, ADR-044); ADR-031, ADR-034 and ADR-044 carry **GOV-03's** edits, not this act's. The Product-Truth and plan files remain untracked as before. **No other tracked file was touched.**
- `alembic heads` — **`f6a7b8c9d0e1` (head)**, single. No migration generated, applied or downgraded; no database access of any kind.
- **No backend, frontend, seed, migration, test, API-contract or configuration file was touched.** The two tables, the enum and the FK this amendment authorizes are **specified, not created** — they are ACT-26 and ACT-27's work.
- **No historical text was deleted.** Superseded lines are struck through and annotated; ADR-037's freeze and R-9 are **narrowed by dated notes appended beneath the original text**, which stays intact.
- **The verification triad does not apply.** GOV-02's fields 7, 8, 9 and 11 are all "None" — it is a documents-only act, so there was no frontend typecheck, vitest run or backend pytest run to perform.

```
GOV-02 = COMPLETE
DELIVERABLE = ADR-037 §18 (AMENDMENT A1, APPROVED 2026-08-24)
RULING = Guardian identity is owned by the STUDENTS BC · a `guardians` entity + a `student_guardians` LINK TABLE (never a parent_id column) · relationship FATHER/MOTHER/OTHER · optional in both directions · siblings DERIVED BY QUERY · Admission CAPTURES, never owns
ADRs AMENDED = EXACTLY ONE — ADR-037 at R-9 (narrowed, not lifted). ADR-033 R-4 NOT amended and stands verbatim
DOCUMENTS AMENDED = ADR-037, ADR-033 (two clarifying notes), ADR_INDEX.md, PRODUCT_TRUTH_V3, MASTER_IMPLEMENTATION_PLAN
HISTORICAL TEXT DELETED = NONE
FREEZES LIFTED = NONE (ADR-037 §11 narrowed; the "no new tables" type extended by exactly 2 tables + 1 enum)
SOURCE CODE CHANGED = NO
DATABASE CHANGED = NO
MIGRATION CHANGED = NO
ALEMBIC HEADS = 1 (f6a7b8c9d0e1)
SEED CHANGED = NO
TESTS CHANGED = NO
UI CHANGED = NO
STAGED = NONE
COMMIT = NONE
NEW PERMISSION CODES AUTHORIZED = 0 — reuses students.view / students.create / students.update; a guardians.* family is FORBIDDEN; students.delete stays REJECTED (R-1)
NEW TABLES AUTHORIZED = 2 (guardians, student_guardians) + 1 new PG enum (guardianrelationship, created not altered — no autocommit_block) + 1 nullable identity-only FK (admission_requests.guardian_id)
FREE-TEXT GUARDIAN COLUMNS = RETAINED on students AND on admission_requests, never synchronised by code, never backfilled
FINANCIAL SURFACE AUTHORIZED = NONE — no payer field, no family invoice, no discount hook, not behind a flag (OD-8)
FAMILY BILLING = STILL NOT_DECIDED — §16.2 blocker 1 discharged; blockers 2, 3 and 4 stand
AUTOMATIC GUARDIAN MATCHING = NOT AUTHORIZED — reuse is operator-selected; no dedup rule, no merge
UNBLOCKED = ACT-26, ACT-27
STILL BLOCKED = ACT-20 (demand threshold), GOV-04…GOV-10 (owner decisions withheld — OD-4…OD-7), the sibling discount (GD-12), the payer model (E-14), family billing, a parent portal, guardian deletion, guardian dedup/merge, the guardians backfill, and guardian registration from inside the admission flow
STOP
```

---

### Governance blockade determination — execution-order items 20–26 (2026-08-24)

**Mode: READ-ONLY. No document was amended by this determination and no code was written.** It records why the next seven acts in the plan's execution order were **not performed**, so that skipping them is an auditable decision rather than an omission.

GOV-01, GOV-03 and GOV-02 were performable on architectural authority for one reason that does not generalise: each one's field 5 records that the *product* question is already ruled and that the residue is explicitly architectural — OD-1 chose option (a); OD-2 says the placement-ownership question is "explicitly left to architecture"; OD-3 says the same of the owning context for guardian identity. A T3 act may settle a T3 question. It may not settle a T0 one.

Items 20 through 26 are all T0 questions the owner **explicitly withheld**, verified field by field against the plan:

| # | Act | Field 5, as written | Withheld by |
|---|---|---|---|
| 20 | **GOV-04** — billing cadence | "**Yes — wholly undecided.** OD-6 explicitly withheld resolution." Option (a) ratify one-shot and retire BR-FIN-001/003/006/013–015; option (b) ratify monthly billing | **OD-6** |
| 21 | **GOV-05** — pricing ownership and carrier | "**Yes — wholly undecided.** OD-7 withheld resolution." | **OD-7** |
| 22 | **GOV-08** — canonical roles and salary visibility | "**Yes, both.**" | owner |
| 23 | **GOV-09** — wizard payment and placement fee | "**Yes, both.**" OD-1 reaffirmed that preliminary registration takes no money but explicitly did **not** classify wizard step 4, so CR-13 survives | **OD-1, in terms** |
| 24 | **GOV-10** — GD-7 / GD-9 / GD-12 / E-14 / CR-11 | "**Yes, all five.**" OD-8 confirmed that Guardian → 1..N does **not** decide family billing, the sibling discount, or who pays | **OD-8** |
| 25 | **GOV-06** — Financial Operations Discovery | "**Yes.** OD-4 affirmed the primary-source evidence and explicitly withheld resolution." Three live options, including permanent exclusion | **OD-4** |
| 26 | **GOV-07** — Operations Center authorization | "**Yes, and only the owner may open it.** OD-5 withheld authorization explicitly. **No governance act may take this decision in the meantime.**" | **OD-5** |

Choosing among live options on the owner's behalf would invent business rules with no source content — the one thing the plan's own rule forbids in terms: *"It invents no business rule."* GOV-07 forecloses it explicitly. **GOV-10 deserves a specific note:** GOV-02 landed the same day and made siblings *derivable*, which satisfies GD-12's structural precondition and nothing else — ADR-037 §18.7 authorizes no discount hook at any percentage, and OD-8 exists precisely to stop the relationship from being read as a financial rule.

**Consequence for the run.** Execution order **20–26 are recorded blocked and skipped**; the run continues at **item 27, ACT-17**. The acts they gate stay blocked with them: ACT-29 (GOV-04), ACT-30 (GOV-05), ACT-31 (GOV-10), the wizard-payment classification (GOV-09), Phase 11 in its entirety (GOV-06, GOV-07), and ACT-20, which is blocked on a demand-threshold specification that §8.2 G-2 records as absent from every source. **Nothing here re-opens, narrows or reinterprets any owner decision, and no option was chosen on the owner's behalf.**

```
GOVERNANCE BLOCKADE DETERMINATION = COMPLETE
ITEMS EXAMINED = 7 (order 20–26: GOV-04, GOV-05, GOV-08, GOV-09, GOV-10, GOV-06, GOV-07)
ITEMS PERFORMABLE = 0
OWNER DECISIONS WITHHELD = OD-1 (wizard step 4 only), OD-4, OD-5, OD-6, OD-7, OD-8
DOCUMENTS AMENDED = NONE
SOURCE CODE CHANGED = NO
RULINGS TAKEN ON THE OWNER'S BEHALF = NONE
RUN CONTINUES AT = order item 27 — ACT-17 (pipeline states and permanent history), gate GOV-01 RATIFIED
STOP
```

---

## Post-act correction — 2026-08-27 (ACT-15, authorized by GOV-12)

Nothing above this line has been edited. §25's conflict table keeps its rows, IDs and wording; §26's decision table keeps its verdicts. This section attaches outcomes to two of those rows. Authority: `governance/EDUNOVA_GOV_12_DOCUMENTATION_SYNCHRONIZATION_AUTHORIZATION_ACT.md` §3–§6; this document's own §27/§30 safe-list item 10, which names documentation synchronization as safe **without further ruling**.

### PT-C5 — CORRECTED

The row's Position B reads: *"Aug-15 governance still says 56 permissions, no books, no wizard, no schedule UI, no student finance hub; the live seed holds **91** codes and all five shipped."* The row was right, and it is now discharged. Each claim was corrected **by appending a dated block to the document that carries it** — never by editing the stale sentence, which remains the record of what was believed on 2026-08-15/16.

| # | Stale claim | Verified fact, 2026-08-27 | Correction appended to |
|---|---|---|---|
| 1 | "56 permissions" | **91** unique codes in `OPERATIONAL_CANONICAL_CODES` (`backend/scripts/seed_identity_roles.py:54–179`) across **23** families, **plus one** authorized-but-deliberately-**unassigned** code `admission.decide` in the separate `AUTHORIZED_UNASSIGNED_CODES` constant, held by no baseline role pending GD-5. **No `guardians.*` family exists** — ACT-26/ACT-27 added zero codes, per ADR-037 §18.9 | `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` §12 · `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` §16 · `verification/FULL_OPERATIONAL_UX_AUDIT_REPORT.md` · `ADR_INDEX.md` · `HANDOFF.md` |
| 2 | "no books" | Book **configuration** shipped: `backend/app/api/v1/books.py`; migrations `c3d4e5f6a7b8` + `l6a1b2c3d8e9`; `BookProductsList`/`BookProductForm`/`BookProductVersionsList`/`BookPackagesList`/`BookPackageForm`/`BookPackageVersionsList` + `SourceBooksList`/`SourceBookForm` + `AcademicCatalog` | scenarios §12 · blueprint §16 · UX audit · `ADR_INDEX.md` |
| 3 | "no wizard" | `frontend/src/screens/RegistrationWizard.tsx` + `RegistrationConfirm.tsx` + `RegistrationWizard.test.tsx` | scenarios §12 · blueprint §16 · UX audit |
| 4 | "no schedule UI" | `frontend/src/screens/Schedule.tsx` + `Schedule.test.tsx` / `Schedule.act08.test.tsx` / `Schedule.act09.test.tsx` | scenarios §12 · blueprint §16 · UX audit |
| 5 | "no student finance hub" | `frontend/src/screens/StudentAccounts.tsx` + `StudentAccounts.test.tsx` / `StudentAccounts.act11.test.tsx`, over `backend/app/infrastructure/persistence/finance/student_account_read_model.py` | blueprint §16 · scenarios §12 · UX audit |

**Three scope limits ACT-15 recorded rather than smoothed over.** The row's phrase "all five shipped" is true as a statement about the five *surfaces*; it is not a statement that the surrounding gaps closed. (a) What shipped for books is **configuration only** — book sale, price, purchase history, materials and activities remain absent, remain NOT AUTHORIZED, remain on the do-not-build list, and **Q-B1 / Q-B4 / Q-B8 remain OPEN**. (b) The schedule screen exists, but **group-level** schedule and teacher configuration does not — the Group aggregate still carries no such field — so blueprint gap **U6 remains OPEN**. (c) The student finance hub discharges blueprint gap **U5 on its finance leg only**; the lessons, attendance and assessment legs stay P2/UX_ONLY and **U5 stays open**.

**Not corrected, deliberately.** Authorization-scope statements of the form *"this act does NOT authorize a registration wizard"* (`governance/EDUNOVA_IDENTIFIER_SYSTEM_IMPLEMENTATION_AUTHORIZATION_ACT.md:87`, `governance/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION.md:130`) record what an act authorized, not what exists. They were accurate then and remain accurate; "correcting" them would falsify the authorization record. Documents that **already** flag the staleness needed no correction, only cross-reference: `verification/EDUNOVA_V3_PRODUCT_REBASELINE_AUDIT.md:340`, `verification/EDUNOVA_V3_PRODUCT_TRUTH_RECONCILIATION.md:171` (CR-8), `verification/EDUNOVA_V3_UX_RECONSTRUCTION.md:71,258` (DC-1).

### PT-C6 — RESOLVED

The row asks that the four named authorities be *"produce[d], point[ed] to, or declare[d] absent so they stop being cited."* All four are now disposed of, per GOV-12 §3. **Two were located; two are declared absent.**

- **`EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` — declared absent, superseded.** Its content lives in the 819-line Admission V2 reconciliation report. GD-A10's second exit is taken; cite the reconciliation report, never the V2 filename.
- **`chat[1].html` — located.** It is `edunova-erp/chat.html`, 30,747,102 bytes. The `[1]` was a browser duplicate-download suffix, not part of the name. Cite `chat.html`.
- **`KB-005 School Financial Operations Knowledge Base` — declared absent by design.** It is GOV-06's deliverable at execution order item 25 and was never written, because GOV-06 is blocked on **OD-4**, which the owner explicitly withheld. Cite it as a *planned deliverable of a blocked act*, never as an existing authority.
- **`ADR-023` — located; it was never absent.** `ADR_INDEX.md:14` and §125 point to `governance/GOV-003-REPOSITORY-FIRST-DEVELOPMENT.md` (3,345 bytes, 2026-07-30). The cause of the apparent gap is mechanical and worth stating once: **`docs/architecture/adr/` begins at ADR-025**, so ADR-001…024 exist as index entries with their substance held in `governance/` under that directory's own naming. A filename search for any ADR below 025 in the ADR directory returns nothing **by convention, not by omission**. Cite such an ADR as "ADR-0NN (`ADR_INDEX.md:LL` → `governance/<file>`)".

**The fifth stale absence claim — inside the PT-C6 row itself.** The row's closing sentence states that `EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` *"was also named by a prior mandate and does not exist."* **It exists:** `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md`, 33,911 bytes, 2026-08-16 — six days *after* the mandate that could not find it, and six days *before* this document was written. This is the PT-C5 failure mode operating inside the PT-C6 row that describes it: the document became true and the finding did not. The sentence is left standing; this is its correction.

**What PT-C6's resolution does not settle.** **PT-C2 — the Operations Center / Work Queue four-layer architecture — remains a live OPEN conflict**, exactly as §26 records it. Locating ADR-023 resolves the bibliographic question (does the cited authority exist?) and not the product question (is the capability authorized, deferred, or abandoned?). The owner has explicitly withheld authorization via **OD-5**, and §26's verdict stands untouched. Likewise **PT-C1, PT-C3 and PT-C4 remain OPEN**, blocked on OD-4; declaring KB-005 absent by design records its non-existence and grants nothing.

### Platform figures at this act

Verified at the close of ACT-27, same date: single Alembic head **`b8c9d0e1f2a3`** · OpenAPI **167 paths / 226 methods** · backend suite **4270 passed + 4 skipped** · frontend suite **43 files / 428 tests passed**.

### What this correction does not do

It changes no product position, chooses no option on the owner's behalf, re-opens nothing, and writes no code. Every OD (OD-1, OD-4…OD-8) remains withheld. Every conflict other than PT-C5 — and PT-C6's bibliographic half — remains exactly as §25 and §26 leave it. The tier model, the mandate-source table, §27's "DO NOT IMPLEMENT YET" tiers and §30's safe list are unchanged.

```
ACT-15 DOCUMENTATION SYNCHRONIZATION = COMPLETE
PT-C5 = CORRECTED (five claims, five appended blocks, zero in-place rewrites)
PT-C6 = RESOLVED (2 located, 2 declared absent, + 1 additional stale absence claim corrected)
PT-C1 / PT-C2 / PT-C3 / PT-C4 = OPEN, UNCHANGED
OWNER DECISIONS TAKEN = NONE
SOURCE CODE CHANGED = NO
MIGRATIONS / PERMISSIONS / TESTS CHANGED = NONE
STOP
```

---

## Post-act correction — 2026-08-28 (ACT-13 landed; §27/§30 safe-list item 10)

Nothing above this line has been edited, including the 2026-08-27 block. §25's conflict table, §26's verdicts, §27's tiers and §30's safe list all keep their rows and wording. This block attaches one outcome and corrects one figure that this document itself now carries.

### §30 safe-list items 3, 4, 6, 7 and 8 — IMPLEMENTED, with the attached caution honoured

ACT-13 (execution order item 7) landed on 2026-08-28. It is the act §30's safe list anticipated, and it consumed exactly those five items:

| §30 item | What ACT-13 did with it |
|---|---|
| 3 — the Arabic name pair on Admission | captured on `AdmissionForm` with `dir="rtl" lang="ar"` and `maxLength={100}`, following the four existing Student surfaces, and displayed on `AdmissionDetail` as a marked-Arabic secondary line under the Latin primary |
| 4 — forward traceability to the enrollment | a link that appears only when `enrollment_id` is set, labelled with the enrollment **number** rather than its uuid |
| 6 — the note read endpoint's surface | the add-only history rendered read-only, in the server's `created_at ASC` order |
| 7 — honest placeholders | `notes === null` (the read failed) and `notes.length === 0` (nothing recorded) render **differently**; collapsing them would let a failed read masquerade as an empty history |
| 8 — human-readable labels | the enrollment link degrades to an honest sentence naming the missing permission rather than falling back to the uuid |

**The caution attached to those items was the operative constraint, and it held.** §30 warns that these are presentation work on Admission screens whose *workflow* remains blocked by GOV-01 — *"displaying a field that exists is hygiene; displaying a state that does not exist is pipeline work."* ACT-13 added **no** pipeline state, **no** status filter beyond the three live statuses, **no** contact-attempt form, **no** follow-up date field, **no** recommendation panel and **no** management-decision control. Each absence is asserted by test, not asserted in prose: no `<select>` on the screen offers any of the nine lifecycle statuses; the only `input[type="date"]` is ACT-24's placement input, named explicitly rather than tolerated by luck; and no label matches `/recommend/i` outside ACT-24's placement region — a *recommended level* being a placement fact ACT-24 shipped, not the ACT-20 demand recommendation that remains blocked. Structurally: **the act added no `POST` call and no mutating handler of any kind**, so nothing in it could move a status.

**P-06 and P-07 in particular.** P-07 forbids deriving Arabic from Latin *in terms*, and was treated as a construction constraint rather than a caveat: two independent pieces of state, no effect watching the Latin fields, no "fill from Latin" control anywhere, and a blank input sending `null` rather than a generated string. The `?studentId=` prefill carries the student's **own recorded** Arabic name across like every other prefilled field; nothing is generated from the Latin pair, so this is not derivation. P-06 is not merely preserved but extended: the enrollment cell previously carried no identifier at all, and now carries a human-readable number while still showing no uuid.

### Platform figures — the frontend count in the block above, restated

The 2026-08-27 block records the frontend suite at **43 files / 428 tests passed**, verified at the close of ACT-27. That sentence stands as written. As of **2026-08-28**, at the close of ACT-13, it is **43 files / 442 tests passed** (+14, all in `frontend/src/screens/Admission.test.tsx`). Single Alembic head **`b8c9d0e1f2a3`**, OpenAPI **167 paths / 226 methods**, backend suite **4270 passed + 4 skipped**, and **91** canonical permission codes across **23** families plus the unassigned `admission.decide` are all **unchanged** — ACT-13 created no permission code, no endpoint and no migration.

### What this correction does not do

It changes no product position, closes no `PT-C*`, and grants nothing. **PT-C1, PT-C2, PT-C3 and PT-C4 remain OPEN**, blocked on OD-4 and OD-5. Every owner decision — OD-1, OD-4…OD-8 — remains withheld. §27's "DO NOT IMPLEMENT YET" tiers are untouched, and the do-not-build list is untouched. The one thing that is now true and was not before is narrow and was already authorized: **an applicant recorded in Arabic at the counter keeps their Arabic name, is traceable forward to the enrollment they produced, and carries a readable note history** — the minimum viable vertical slice this document scoped, complete at its fourth and last act.

```
ACT-13 = PERFORMED (order item 7; the MVVS closes with it)
§30 SAFE-LIST ITEMS 3, 4, 6, 7, 8 = IMPLEMENTED, caution honoured
P-06 / P-07 / P-11 = HELD; P-07 by construction, not by review
FRONTEND SUITE = 43 files / 442 tests (was 428; +14)
BACKEND / MIGRATIONS / PERMISSIONS / OPENAPI = UNCHANGED
PT-C1 / PT-C2 / PT-C3 / PT-C4 = OPEN, UNCHANGED
OWNER DECISIONS TAKEN = NONE
DOCUMENTS REWRITTEN IN PLACE = NONE
STOP
```

---

## Post-act correction — 2026-09-03 (ACT-16 CLOSED / PASS; §30 safe-list item 11)

Nothing above this line has been edited, including the 2026-08-27 and 2026-08-28 blocks. §25's conflict table, §26's verdicts, §27's tiers and §30's safe list all keep their rows and wording — **including §30 item 11's own sentence, *"requires its own DB-write authorization"*, which was accurate every day it stood.** This block records that the authorization arrived and the item is consumed. It is a status registration and nothing more.

### §30 safe-list item 11 — IMPLEMENTED, with its precondition satisfied first

Item 11 reads: *"Realistic demo data on the demo tenant — needed before any acceptance gate can be honestly run, and requiring its own DB-write authorization"* (§27; restated at §30). It is the only safe-list item that carried a precondition rather than a caution, and the precondition was met before any row was written: **the owner granted the DB-write authorization on 2026-09-03**, as an engineering authorization explicitly *"NOT a product ruling"* and *"DEMO DATA ONLY… DATA SEEDING, not application feature development."*

ACT-16 (execution order item 42) landed and was closed **PASS** on the same date. Report: `verification/EDUNOVA_V3_ACT_16_VERIFICATION_REPORT.md`. What item 11 exists for is now true: **an acceptance gate can be run against data that was created by the shipped commands**, in a tenant that was proved to be the demo tenant before the first write.

### §22 tenant isolation — where the evidence for it comes from

§22 is the section this act could most easily have damaged, so the evidence is stated precisely rather than summarily. The live development database holds **one** school; a run there proves the seed wrote **nothing outside the demo tenant**, and it cannot prove more than that, because there was no second tenant to protect. **The second-tenant protection evidence comes from the test database**, where the fixture provisions a second school, gives it rows of its own, and asserts those rows are byte-identical after the seed runs and that every one of that tenant's ids still resolves. The seed's live report says this in its own words rather than overclaiming, and this document does not claim otherwise.

Figures, verified 2026-09-03: **67** tenanted tables scanned · **2031** demo-tenant rows across **61** tables · **51** returned ids confirmed in the demo tenant · **18** immutable tables digest-checked · **§6 tenancy verification PASS**, identically on two consecutive runs.

### What this correction does not do

It changes no product position, closes no `PT-C*`, ratifies no capability and grants nothing. **PT-C1, PT-C2, PT-C3 and PT-C4 remain OPEN.** Every owner decision — OD-1, OD-4…OD-8 — remains withheld. §24's non-goals, §27's "DO NOT IMPLEMENT YET" tiers and the do-not-build list are untouched, and **no row was seeded for anything on them**: the authorization's own §4 prohibition list was digest-checked before and after, all 18 tables byte-identical with zero demo-tenant rows. **OD-G7 is untouched** — occupancy remains ACTIVE enrollment + `current_group_id`, capacity remains a declaration, and none is enforced.

Two follow-ups are registered OPEN against the act, neither of them an ACT-16 defect and neither fixed by it: **F-16-2**, the legacy `students.tenant_id` mapping mismatch (`OPEN / FOLLOW-UP`, architectural hygiene, **not fixed**), and **F-16-3**, two inert rows left in the *development* database by a run interrupted at ~10:26 on 2026-09-03 (`PENDING OWNER DECISION`, **not deleted** — deletion is destructive and this act authorized seeding only). Both are specified in full in the act's report.

```
ACT-16 = CLOSED / PASS (order item 42)
§30 SAFE-LIST ITEM 11 = IMPLEMENTED, its DB-write authorization granted 2026-09-03
§22 TENANT ISOLATION = HELD; second-tenant protection proven IN THE TEST DATABASE
DO-NOT-BUILD LIST / §27 TIERS / §24 NON-GOALS = UNTOUCHED, NOTHING SEEDED FOR THEM
OD-G7 = UNCHANGED, NOT REINTERPRETED
PT-C1 / PT-C2 / PT-C3 / PT-C4 = OPEN, UNCHANGED
APPLICATION CODE / SCHEMA / MIGRATION / PERMISSIONS = UNCHANGED
F-16-2 = OPEN / FOLLOW-UP, NOT FIXED · F-16-3 = PENDING OWNER DECISION, NOT DELETED
OWNER DECISIONS TAKEN = NONE
DOCUMENTS REWRITTEN IN PLACE = NONE
STOP
```



