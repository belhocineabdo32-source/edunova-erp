# EDUNOVA P0 CORE COMPLETION & CORRECTION — AUDIT

**Mode:** Phase A gap audit + one narrowly authorized Phase B UX slice.
**Date:** 2026-09-11
**Branch:** `feat/frontend-ux-01` · **HEAD:** `d8d48b0611ad5502f1e578403628e50c60cfd8e7` (unchanged)

---

## 1. Executive summary

The P0 core is **substantially implemented**. `verification/NEXT-SLICE-DECISION.md:47-56` records Subject CRUD, Program CRUD, the R-2.2 Program→Subject reference, Curriculum CRUD, Level CRUD, Scope CRUD, Academic Catalog browse, Group academic-chain validation and inactive-item selector integrity as **IMPLEMENTED**; `:126-134` records the interim Schedule, F3 group→session and F4 lesson→session handoffs as **IMPLEMENTED**; `:210-217` records the Finance AR chain as **IMPLEMENTED**; `:111` states "no open CURRENT-blocking governance decision"; `:200` states "CURRENT INTERIM SCHEDULING = IMPLEMENTED and verified. No CURRENT PILOT blocker."

Independent verification of the working tree and the live database largely confirms that, with three important corrections:

1. **One genuine CURRENT MISSING gap was found and fixed.** D1 UX V2 deliberately removed Subjects/Programs from the primary nav on the stated basis that they "live inside Academic Catalog" (`frontend/src/components/AppShell.test.tsx:57-79`). But `AcademicCatalog.tsx` contained **no navigation at all** — no `react-router-dom` import, no `Link`, no `navigate`. Nothing else in the application links to `/subjects`, `/programs` or `/books`. The entire academic administration cluster (Subjects, Programs, Curricula, Levels, Scopes, Books, Book Products, Book Packages) was reachable **only by typing its URL**. The catalog's own empty state told the operator to "Configure a subject and a program first" while offering no way to do so. **Fixed** by adding permission-gated entry points inside the Catalog (§13).

2. **The cross-subject Program leakage in §4 is a DATA condition, not a selector bug.** All 9 live programs have `programs.subject_id IS NULL`, and unassigned programs are intentionally offerable under every Subject (`frontend/src/api/academicContext.ts:280`, policy documented at `:240-253`). Root cause = **B (existing programs with `subject_id = NULL`)** plus intentional "unassigned" behaviour — **not** A (filtering bug), C (stale legacy rows), or E. See §4.

3. **The "optional hierarchy" requirement in §2 conflicts with ratified schema.** `Program → Curriculum (NOT NULL) → Level (NOT NULL)` and `Group`/`Enrollment` requiring `subject_id + program_id + level_id` are **ratified** (Q1/Q2/Q3 and the BD-028 shape, `verification/EDUNOVA_SUBJECT_PROGRAM_CURRICULUM_AUDIT_REPORT.md:80-89`). A literal "Mathematics → Group with no Program/Level" is therefore **not representable without a schema migration**, which §20/§26 require me to stop and document rather than create. See §15 decision D-2.

**Final verdict: YELLOW** (§19).

---

## 2. Source hierarchy used

Applied in the mandated order, and used to resolve two conflicts:

1. Explicit later owner decisions — D1 UX V2 (nav placement), R-2.2 (Program→Subject), ACT-01 (gender/relationship).
2. Ratified governance — `EDUNOVA_SUBJECT_PROGRAM_CURRICULUM_AUDIT_REPORT.md` Q1/Q2/Q3, BD-028; ADR-044 Phase-2 Books ratification.
3. Ratified ADRs — ADR-029 (enrollment states), ADR-031 (program vocabulary freeze), ADR-036 (subject, no delete), ADR-030/032/033/034.
4. Original product discussion — `تعلم البرمجة باستخدام AI.txt` (original intent only).
5. Product Truth V4.
6. Implementation reports.
7. Current code (working tree, including uncommitted changes).
8. Tests.

**Conflict resolutions:**

- `EDUNOVA_SUBJECT_PROGRAM_CURRICULUM_AUDIT_REPORT.md:38-40` states Program management has "no create button, no edit link, no ProgramForm component, no `/programs/new` route". That is **superseded**: `ProgramForm.tsx` exists, `App.tsx:160-162` defines the routes, and `NEXT-SLICE-DECISION.md:48-49` records Program CRUD and R-2.2 as IMPLEMENTED. The older audit was **not** treated as current.
- §2's "optional hierarchy" was **not** used to override ratified Q1/Q2/Q3 nullability. Per the instruction not to silently revive a superseded requirement, it is recorded as a governance decision (§15 D-2), not implemented.

---

## 3. Subject — requirements and status

| Requirement (§3) | Status | Evidence |
|---|---|---|
| List Subjects | IMPLEMENTED | `SubjectsList.tsx`; `App.tsx:157` |
| Search Subjects | PARTIAL (list is unfiltered) | `SubjectsList.tsx` renders all rows; catalog/books provide subject filtering |
| Create Subject | IMPLEMENTED | `SubjectForm.tsx`; `POST /api/v1/subjects` |
| Edit Subject | IMPLEMENTED | `App.tsx:159`; `PUT /api/v1/subjects/{id}` |
| Activate/deactivate per domain rules | IMPLEMENTED — **no delete by design** | ADR-036 R-1: deactivation replaces delete; `AcademicConfigUX.test.tsx:142` asserts no Delete action; deactivate guard blocks when referenced by enrollments/groups (`subject_repository.py:109-137`) |
| Archive state | NOT IMPLEMENTED — **ratified as boolean-only** | Subject/Program/Curriculum/Level deliberately have `is_active` only; Group alone has an ARCHIVED status. Classified FUTURE-by-design |
| Useful status/context | IMPLEMENTED | `StatusBadge` per row |
| Usable in dependent selectors | IMPLEMENTED | `GroupForm.tsx:73`, `EnrollmentForm.tsx:123`, `AdmissionForm.tsx:129`, `ProgramForm.tsx:57`, `Schedule.tsx:156`, `AttendanceWorkspace.tsx:175` |
| Real configurable entity, not hard-coded | **VERIFIED** | The former hard-coded `SUBJECT_OF_PROGRAM` name→token map was removed; `academicContext.ts:19-23` and `AcademicCatalog.tsx:133-142` document that it capped subjects at EN/FR and hid `PRG-PL1`. Subject rows are DB-driven; live DB holds `Eng` and `MATH` |
| No invented fields (passing score, attendance threshold, default fee, certificate template, duration, session count, language attributes) | **VERIFIED ABSENT** | Subject fields are id/school_id/tenant_id/code/name/description/display_order/color/icon/is_active/audit. Program carries only `requires_placement_test` (ratified, gates nothing: `test_program_domain.py:221-270`) |

Non-language support: `MATH` exists as a real Subject in the live database with groups and enrollments. No language assumption is hard-coded in the generic model.

---

## 4. Program — requirements and status

| Requirement (§4) | Status | Evidence |
|---|---|---|
| Program supports Subject relationship | IMPLEMENTED (R-2.2, uncommitted) | `programs.subject_id` nullable FK; migration `t3c4d5e6f7a8`; `program.py:86` |
| Create/Edit exposes Subject | IMPLEMENTED | `ProgramForm.tsx:159-201`, with a "Not recorded" empty option at `:169` |
| Subject ↔ Program consistency maintained | IMPLEMENTED server-side | same-tenant validation, unknown/cross-tenant subject rejected, retractable to NULL, `exclude_unset` so an omitted field is never silently cleared (`test_programs_api.py::TestProgramSubjectReference`, 14 tests) |
| Program may have 0..N Levels | IMPLEMENTED | `Program → Curriculum → Level`; a Program with no Curriculum has no Levels |
| Do not require a Level for every Program | **VERIFIED** | no such constraint |

**Root-cause determination for the reported cross-subject options** (French showing Beehive / Family and Friends / English Placement Track / Les Loustics):

Answer: **B — existing programs with `subject_id = NULL`**, combined with **D — intentional "unassigned" behaviour**. Not A (filtering bug) and not C (stale rows).

- Live data: **9 of 9 programs have `subject_id IS NULL`**, including `Grammar Friends`, `PRG-B1`, `Beehive`, `Family and Friends`, `Les Loustics`, `PRG-PL1`.
- `academicContext.ts:272-281` `programsForSubject(...)` defaults to the `'include'` policy, whose `:280` branch keeps a program with no recorded Subject offerable under **every** Subject. That is documented as deliberate (`:240-253`) precisely because the live programs carry no Subject.
- Only programs with a *different non-null* `subject_id` are excluded, which is correct.
- No name/code inference remains anywhere: the hard-coded map was removed and R-2.2 makes `program.subject_id` authoritative.

Per §20 and R-2.2 ("NULL is a first-class 'not recorded' value, never backfilled"), **no backfill was performed**. The remediation is operator data entry through the now-reachable `ProgramForm` Subject select — not code, and not name-based inference.

---

## 5. Curriculum — requirements and status

| Requirement (§5) | Status | Evidence |
|---|---|---|
| Curriculum CRUD where supported | IMPLEMENTED | `api/v1/curricula.py`; `CurriculaList.tsx`, `CurriculumForm.tsx`; `App.tsx:163-165` |
| Belongs to the appropriate Program | IMPLEMENTED — **ratified as mandatory** | `curricula.program_id` FK NOT NULL; Q1 ratified + implemented (`SUBJECT_PROGRAM_CURRICULUM_AUDIT:80`) |
| UI maintains parent consistency | IMPLEMENTED | reached via `/programs/:programId/curricula`; back-link `CurriculaList.tsx:47` |
| Parent change resets dependent selections | IMPLEMENTED | `AcademicCatalog.tsx:162-165` derives Levels from the selected Program's Curricula; `GroupForm` narrows Level by `curriculum_id` |
| Inactive records excluded from creation selectors | IMPLEMENTED | `academicContext.ts:163-171` `creatableOptions` filters `is_active !== false`, retaining the currently-held value; 26 tests in `academicContext.test.ts` |
| Historical/edit views preserve existing references | IMPLEMENTED | `isRetainedInactive` (`academicContext.ts:173-180`); `test_fnf_reparenting_migration.py:128-219` proves a legacy `eng→FNF→L1` group is never re-validated |
| Not universally required | **CONFLICT — see §15 D-2** | Level cannot exist without a Curriculum (Q2 ratified). Seeds fabricate `DEFAULT` curricula to cope (`seed_mas_academic_reference.py:109-115`) |

No new Curriculum BC was invented. Curriculum is fully implemented, not governance-blocked.

---

## 6. Level — requirements and status

| Requirement (§6) | Status | Evidence |
|---|---|---|
| Level management | IMPLEMENTED | `api/v1/levels.py`; `LevelsList.tsx`, `LevelForm.tsx`; `App.tsx:166-168` |
| Contextual to parent structure | IMPLEMENTED | `levels.curriculum_id` NOT NULL; per-curriculum code uniqueness; `program_id` removed by migration `e7a4b2c1d5f6`; validators resolve Level → Curriculum → Program (Q2/Q3) |
| No universal CEFR ladder | **VERIFIED** | CEFR is "NOT implemented — remains optional metadata direction only (Q13 DECIDED-not-implemented)" (`SUBJECT_PROGRAM_CURRICULUM_AUDIT:61`). A `cefr` column exists on `book_source_books` only, populated for the FR Didier/Hachette books |
| No `Level 1 = A1` assumption | **VERIFIED** | no cross-program equivalence table or mapping exists |
| Program-specific levels preserved | **VERIFIED in live data** | Family & Friends L1–L12, Beehive L1–L12, Placement Track `Starters`/`Movers`; 56 levels total; duplicate codes (`L1` ×7) are unique only per curriculum, which is the ratified scope |

**Data-integrity note (not a code defect):** `level_repository.py:17-24` delete guard consults only `enrollments` and `groups`; `book_products.level_id` has **no FK** (`books_tables.py:64`), so deleting a Level can orphan ACTIVE book rows. Classified PARTIAL / hardening candidate (§15 D-5).

---

## 7. Books — requirements and status

The four concepts are **correctly kept distinct** and were not collapsed:

| Concept | Meaning | Evidence |
|---|---|---|
| `BookSourceBook` | publisher identity (title + optional publisher_ref; deliberately **no ISBN**, Q-B2) | `domains/program/entities/books.py:1-18` |
| `BookProduct` | school operational **version** row belonging to exactly one Level, referencing one source book; `entity_id` groups versions | `books.py:134-147` |
| `BookPackage` | commercial grouping for one Level | `books.py:243-248` |
| `BookPackageItem` | membership only, pins a product version, **no quantity** (Q-B4 open) | `books.py:341-351` |

Versioning integrity: effective-dating, immutability and explicit retirement (`books.py:185-238`).

**A source book split by level/scope yields distinct products — verified in live data.** The 6 Grammar Friends source books exist as 6 ACTIVE products (`GFR-L1-SB … GFR-L11-SB`) whose `level_id` points at the **Family & Friends odd levels** (GF book *n* → F&F L(2n−1)), embedded as the third item of ACTIVE packages `PKG-FNF-L1/L3/L5/L7/L9/L11`. `resource_type='GRAMMAR_BOOK'` distinguishes them.

**Grammar Friends is NOT modeled as a Program in current data.** `scripts/seed_mas_grammar_friends_reclassification.py:6-11` states verbatim that GF 1-6 are GRAMMAR_BOOK resources, "NOT an independent Program/Curriculum/Levels/pathway". The correction soft-deactivated the wrongly modeled GF Program/Curriculum/12 Levels and retired the 6 `PKG-GFR-*` packages. Live data confirms: the GF program/curriculum/levels are all `is_active=false` and the 6 GF packages are `RETIRED`. **The dead layer remains present as inactive/retired data** — preserving history rather than deleting it.

**Purchase history preserved:** 70 package items, 0 dangling references; `product_entity_id` resolves to `book_products.entity_id` for all 70. No purchase row was modified by this work.

Gaps: `resource_type` and `cefr` are modeled, migrated (`c3d4e5f6a7b8`) and persisted, but **not settable through any API** — `SourceBookCreate`/`SourceBookUpdate` omit them (`schemas/book.py:13-21`) and `CreateSourceBookCommand` never passes them (`books_handlers.py:54-58`); only seed scripts write them. Classified **PARTIAL** (§15 D-4). No structural guard prevents re-creating a book series as a Program (the ratified pattern still models F&F/Beehive/Les Loustics/Imagine/Édito *as* Programs) — classified **FUTURE**.

---

## 8. Book Sales / Inventory — governance boundary

Determined from the ratified source rather than assumed:

```
governance/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_RATIFICATION.md:23
  Book Sales; `BookSale` / `BookSaleItem`; payment linkage; Finance mutations
  (BR-FIN-035); pricing surfaces; GroupPriceSet (ADR-030 R-7, unchanged-deferred);
  inventory/stock; lost/replacement books; refunds/cancellations; book-specific
  receipts; reports/data sources for sales; ... — excluded

:75   Book Sales:                         NOT AUTHORIZED
:77   Inventory:                          NOT AUTHORIZED
```

**Classification: NOT AUTHORIZED / OUT OF SCOPE.** No Book Sales or Inventory BC was created, and none was invented.

What *is* satisfied without it:
- The Academic Catalog represents the authorized book/product/package concepts (§7).
- Finance does **not** model books as Programs; books attach to Levels, and contracts attach to Enrollments.
- The missing operational capability, stated precisely: there is **no way to record that a student bought a book or package**. No `BookSale`/`BookSaleItem` entity, no sale→payment linkage, no stock/quantity tracking (package items carry no quantity by design, Q-B4 open), no lost/replacement flow, and no book-specific receipt. Book revenue can only enter Finance as part of a contract amount.

---

## 9. Groups — requirements and status

| Requirement (§9) | Status | Evidence |
|---|---|---|
| Relates to applicable academic context | IMPLEMENTED — all four mandatory | `models/group.py:63-79` `subject_id`/`program_id`/`level_id` NOT NULL; `GroupForm.tsx:175-178` |
| Program/Curriculum/Level optional for Subjects that don't use them | **NOT SUPPORTED — ratified as mandatory** | §15 D-2 |
| Integrates with Students/Enrollments | IMPLEMENTED | `enrollments.current_group_id` + `enrollment_group_assignments` history |
| Teacher assignment | IMPLEMENTED | `group_teacher_assignment` (PRIMARY, `effective_from/to`); `EDUNOVA_GROUPS_TEACHER_ASSIGNMENT_V2_IMPLEMENTATION_REPORT.md` |
| Schedule | IMPLEMENTED | `GroupDetail.tsx:418-440` lists the group's lessons |
| Lessons/Sessions | IMPLEMENTED | F3 `POST /api/v1/sessions` from `SessionForm.tsx` via `?group_id=` |
| Attendance | IMPLEMENTED | `attendance_records.session_id` FK → `learning_sessions`; 23 records / 4 sessions / 0 dangling |
| Financial context where authorized | IMPLEMENTED via Enrollment→Contract | Finance attaches at Enrollment, not Group |
| Lifecycle | IMPLEMENTED | `groupstatus` enum, 6 labels (PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED); live use OPEN 6, ACTIVE 2 |
| Occupancy | IMPLEMENTED | `count_active_in_group` resolved in SQL (`enrollment_repository.py:198-210`), OD-G7 predicate `status = ACTIVE AND current_group_id` |
| Student membership | IMPLEMENTED | 26 assignment rows, none ended |
| Academic consistency | IMPLEMENTED | `application/group/handlers.py:97-131` validates same-tenant + Level↔Program via Curriculum |
| Tenant isolation | IMPLEMENTED | repository scoping; `GroupsWorkspace.act30.test.tsx` |
| Historical integrity | IMPLEMENTED | assignment rows carry `ended_at`, never deleted |
| No invented capacity enforcement / waitlist / auto-creation / financial rules / new code semantics | **VERIFIED ABSENT** | `min_capacity`/`max_capacity` columns exist (defaults 1/30) but no enforcement or waitlist logic was found |

Live-data defects (not code defects): 5 of 8 groups hang off the **inactive** Subject `MATH` and **inactive** Program `PRG-B1`; `G-ENG1` has `program ≠ level.curriculum.program`; 6 of 8 groups have no teacher; `teacher_subject_capability` is empty; `group_teacher_assignment` has no FK constraints.

---

## 10. Group creation UX — dependency awareness

| Requirement (§10) | Status | Evidence |
|---|---|---|
| Program selector filtered by Subject | IMPLEMENTED | `GroupForm.tsx:129` via `programsForSubject` |
| If Subject has no Program → optional/empty | **PARTIAL** | unassigned programs are offered (`'include'`), but a Subject with *zero* programs cannot yield a Group because `program_id` is NOT NULL |
| If Program has no Curriculum → not artificially mandatory | IMPLEMENTED at the wire level | `curriculum_id` is a **UI-only** narrowing step; the payload sends only `subject_id`/`program_id`/`level_id` (`GroupForm.tsx:199-201`) |
| If no Level → not artificially mandatory | **NOT SUPPORTED** | `level_id` NOT NULL (`models/group.py:75-77`), enforced at `GroupForm.tsx:175-178` |
| Mathematics / Cooking / Pastry group without inventing a Program | **NOT SUPPORTED — requires migration** | §15 D-2. The live DB demonstrates the workaround the ratified schema forces: `MATH` was given placeholder Program `PRG-B1` ("Beginner Track"), Curriculum `CUR-B1`/`DEFAULT` and Level `L1` (`seed_demo_data.py`) |
| Form adapts to configured structure | IMPLEMENTED for what the schema permits | dependent narrowing, inactive filtering, honest empty states (`EnrollmentForm.tsx:487-506`, `GroupsList.tsx:289-292`) |

No fake placeholder options are fabricated by the UI: `ProgramForm.tsx:174,177` render honest disabled placeholders ("Recorded — subjects.view required to show it", "Recorded — subject unavailable"), and `academicContext.ts:45` labels the NULL bucket "No subject recorded".

---

## 11. Schedule — requirements and status

| Requirement (§11) | Status | Evidence |
|---|---|---|
| Group → Timetable → Lesson/Session → Attendance | IMPLEMENTED (interim) | `NEXT-SLICE-DECISION.md:126-134`, `:200` |
| Group-centric schedule | IMPLEMENTED | `GroupDetail.tsx:418-440` |
| Day/time | IMPLEMENTED | `Schedule.tsx` Saturday-first weekly grid (`:49-51`, `:458-483`), `GET /api/v1/lessons?from=&to=` |
| Lesson/session linkage | IMPLEMENTED **by convention, not FK** | a Lesson carries no session identity (ADR-032 §9, `Schedule.tsx:26-34`); pairing is group + date/time |
| Teacher context | IMPLEMENTED | lesson cards labelled with group/teacher (`Schedule.tsx:287-343`); teacher filter is an operator control (`:388-404`); no principal→teacher identity is derived (`:36-40`) — the boundary `Schedule.act08.test.tsx` pins |
| Attendance handoff | IMPLEMENTED | `Schedule.tsx:335` → `/attendance/workspace?group_id=&date=&time=`; consumed at `AttendanceWorkspace.tsx:104-112` |
| F3 behaviour | IMPLEMENTED | Group → New Session, `SessionForm.tsx:21-71,105-122`; tests F3-2…F3-5c |
| F4 behaviour | IMPLEMENTED | Lesson → exact session preselect, `AttendanceWorkspace.tsx:267-295`; tests F4-1…F4-5 |
| Explicit `session_id` precedence | IMPLEMENTED | `AttendanceWorkspace` narrows by `session_id` when present, else by group + date/time |
| Date/time matching | IMPLEMENTED | `api/lessonTime.ts:56` `localTime` |
| Lesson lifecycle | IMPLEMENTED | `POST /lessons/{id}/{start,complete,cancel,postpone,reschedule}`, `PUT /lessons/{id}/teacher`, `POST /lessons/{id}/note` (`api/v1/lessons.py:278-392`) |
| No future scope implemented | **VERIFIED ABSENT** | no recurrence engine, holiday engine, make-up rules, resource-conflict engine or room allocation logic. Room renders as an em-dash (`Schedule.tsx:322-327`) |

Live-data defects: the `lessons` table has **no FK constraints at all** and carries test contamination — `G-A1` has 7 rows all with `lesson_number=1` including three byte-identical future-dated rows, one row with a dangling literal `teacher_id='t-eval'`, and two NULL-date rows; `G-PL1` has duplicate lesson numbers. 15 lessons / 6 learning_sessions; 2 of 6 sessions have no attendance; 4 of 8 groups have no session.

---

## 12. Finance — requirements and status

| Requirement (§12/§13) | Status | Evidence |
|---|---|---|
| Enrollment → Contract | IMPLEMENTED | `POST /api/v1/finance/contracts` (`api/v1/finance.py:379-420`, `handlers.py:188-265`); unique index on `enrollment_id` (1:0..1) |
| Contract → Invoice | IMPLEMENTED | first invoice issued inside CreateContract, riding `finance.invoice_create`; no standalone route |
| Invoice → Payment | IMPLEMENTED | `POST /finance/invoices/{id}/payments` (`finance.py:572-603`) |
| Refund recording | IMPLEMENTED | `createRefund`/`listInvoiceRefunds`, gated `finance.refund_create` (`InvoiceDetail.tsx:21,213-242`) |
| Contract cancel | IMPLEMENTED | ACTIVE → CANCELLED terminal (`finance.py:447-481`) |
| Contract-by-enrollment duplicate guard | IMPLEMENTED | `GET /finance/enrollments/{id}/contract` (`finance.py:484-505`), used at `ContractForm.tsx:92-100`; submit disabled when a contract exists (`:238`) |
| Not disconnected CRUD | **VERIFIED** | `ContractDetail` → invoices → `InvoiceDetail` → payments/refunds/receipt → back to contract; `StudentAccounts.tsx:307-309` links contract/invoice/Student 360 |
| Student → Enrollment → Contract → Invoice → Payments → Balance comprehensible | IMPLEMENTED | Student360 FinanceTab + StudentAccounts (balance 32000 across live invoices) |
| RegistrationConfirm handoff preserved | **PRESERVED — untouched** | `RegistrationConfirm.tsx:93-103` |
| EnrollmentsList handoff preserved | **PRESERVED — untouched** | `EnrollmentsList.tsx:122-132` |
| Student360/FinanceTab handoff preserved | **PRESERVED — untouched** | `student360/FinanceTab.tsx:195-221` |
| Destination `/finance/contracts/new?enrollment_id={id}` | **VERIFIED** | `AdmissionEnroll.tsx:1316-1321`; received at `ContractForm.tsx:50-51,82-87` |
| Permission `finance.contract_create` | **VERIFIED** | plus `finance.invoice_create` and `enrollments.view` (`ContractForm.tsx:42-44,123,170-184`) |
| Package price as contract amount (V1) | IMPLEMENTED | contract `base_amount`; no book line items |
| Itemizing books inside invoice | **P1 — correctly absent** | no invoice-line entity exists |
| No BillingAccount / payer model / allocation / sibling discounts / installment cadence / ageing / overdue / treasury / payroll / accounting | **VERIFIED ABSENT** | none found in `domains/finance` |

Live-data gaps: only **5 of 27** enrollments have any finance row (the whole 15-student `En-en2/2` cohort has none); one CANCELLED contract has a PAID invoice (demo row); the single refund has `payment_id NULL` and is tracked separately rather than netted into invoice balance.

---

## 13. Implemented changes (Phase B)

Exactly one slice was implemented, because it was the only gap classified **CURRENT MISSING** whose required behaviour is already supported by ratified decisions.

**Gap:** the academic administration cluster was unreachable by navigation.

**Why the fix went inside the Catalog and not the nav:** D1 UX V2 is an explicit later owner decision (`AppShell.test.tsx:57-59`, `:77-79`) that academic structures are *not* primary nav items and "live inside Academic Catalog". Adding nav entries would have contradicted a ratified decision and broken two existing tests. The Catalog was missing the entry points that decision presupposes, so the Catalog is where they belong.

**Files changed:**

| File | Change |
|---|---|
| `frontend/src/screens/AcademicCatalog.tsx` | Additive: imported `Link` and `useAuth`; derived a permission-gated `adminLinks` list; rendered it on the landing view |
| `frontend/src/screens/AcademicCatalog.test.tsx` | New focused test file, 7 tests |

**The change:**

```tsx
const { user } = useAuth()
const adminLinks = useMemo(() => {
  const has = (code: string) => user?.permissions?.includes(code) ?? false
  const links: Array<{ to: string; label: string }> = []
  if (has('subjects.view')) links.push({ to: '/subjects', label: 'Manage Subjects' })
  if (has('programs.view')) links.push({ to: '/programs', label: 'Manage Programs' })
  if (has('books.view') || has('books.manage')) links.push({ to: '/books', label: 'Manage Books' })
  return links
}, [user])
```

rendered on the landing view above the subject grid / empty state.

Each link is gated on the **same read permission its destination already enforces** (`SubjectsList.tsx:15-16`, `ProgramsList.tsx:21-24`, `SourceBooksList.tsx:27`), so nothing is offered that the destination would refuse. No route, API contract, permission code, backend file or domain rule was added or changed. `AcademicCatalog.tsx` was already modified in the protected working tree; the edit is purely additive and preserved all existing R-2.2/R-2.3 logic.

**Deliberately not implemented** (each would exceed the smallest-change rule or need a decision):
- A `Subject` column/filter on `ProgramsList` — §4's actual requirement ("Create/Edit Program UI must expose Subject") is already met by `ProgramForm.tsx:159-201`. A list column is polish, recorded as a recommendation.
- Exposing `resource_type`/`cefr` on the Books API — an API-contract change (§15 D-4).
- Making Group/Enrollment `program_id`/`level_id` nullable — a schema migration (§15 D-2, §20 STOP).
- Any `programs.subject_id` backfill — forbidden by §20 and by R-2.2.

---

## 14. Cross-domain integration matrix

| From → To | Mechanism | Status | Evidence |
|---|---|---|---|
| Subject → Program | `programs.subject_id` (R-2.2) | IMPLEMENTED | migration `t3c4d5e6f7a8`; 14 API tests |
| Program → Curriculum | `curricula.program_id` NOT NULL | IMPLEMENTED (ratified Q1) | `SUBJECT_PROGRAM_CURRICULUM_AUDIT:80` |
| Curriculum → Level | `levels.curriculum_id` NOT NULL | IMPLEMENTED (ratified Q2) | `:83` |
| Level → Scope | `scopes.level_id` NOT NULL | IMPLEMENTED (ratified Q3) | `:86` |
| Level → Book Product/Package | `level_id` (no FK) | IMPLEMENTED, constraint missing | `books_tables.py:64,100` |
| Source Book → Product versions | `entity_id` + `source_book_id` | IMPLEMENTED | `books.py:141-147` |
| Package → Product items | `package_version_id`, `product_version_id`, `product_entity_id` (no FK) | IMPLEMENTED, 0 dangling | live: 70/70 resolve |
| Subject/Program/Level → Enrollment | `subject_id`+`program_id`+`level_id` NOT NULL | IMPLEMENTED (BD-028) | `models/enrollment.py:78-92` |
| Enrollment → Group | `current_group_id` + assignment history | IMPLEMENTED | `enrollment_repository.py` |
| Group → Teacher | `group_teacher_assignment` (no FK) | IMPLEMENTED | live: 2 rows, both PRIMARY |
| Group → Lesson | `lessons.group_id` (no FK) | IMPLEMENTED | live: 15 lessons, 0 dangling groups |
| Lesson → Session | group + date/time convention | IMPLEMENTED (F4) | `AttendanceWorkspace.tsx:267-295` |
| Session → Attendance | `attendance_records.session_id` FK | IMPLEMENTED | live: 23 records, 0 dangling |
| Enrollment → Contract | `financial_contracts.enrollment_id` unique | IMPLEMENTED | live: 5 contracts, 0 orphans |
| Contract → Invoice → Payment → Refund | FK chain | IMPLEMENTED | live: 0 orphans at every layer |
| Admission → Enrollment → Contract | `AdmissionEnroll.tsx:1316-1321` | IMPLEMENTED | handoff verified |
| Student 360 → Finance | `FinanceTab.tsx:195-221` | IMPLEMENTED | handoff verified |
| **Nav → Academic admin** | was **absent** | **FIXED in §13** | `AcademicCatalog.tsx` |

---

## 15. Remaining gaps and governance-required decisions

### Gap classification

| # | Area | Gap | Classification |
|---|---|---|---|
| 1 | Academic admin reachability | Cluster unreachable from navigation | **CURRENT MISSING — FIXED (§13)** |
| 2 | Program | All 9 live programs have `subject_id IS NULL`, so every program appears under every Subject | **DATA GAP + GOVERNANCE REQUIRED** (D-1) |
| 3 | Group/Enrollment | Subject-only Group ("Mathematics → Group") not representable | **GOVERNANCE REQUIRED** (D-2) |
| 4 | Books | `resource_type`/`cefr` not settable via API | **CURRENT PARTIAL** (D-4) |
| 5 | Books/Level | No FK on `book_products.level_id`, package items; Level/Scope delete guards ignore book tables | **PARTIAL — hardening** (D-5) |
| 6 | Book Sales / Inventory | No sale, stock, quantity or book-receipt capability | **NOT AUTHORIZED** (D-3) |
| 7 | Schedule | `lessons` has no FKs; test contamination (duplicate lesson numbers, dangling `t-eval`, NULL dates) | **DATA GAP + schema hardening** |
| 8 | Groups (data) | 5/8 groups on inactive `MATH`/`PRG-B1`; `G-ENG1` program≠level-curriculum; 6/8 groups teacherless | **STALE DATA + GOVERNANCE REQUIRED** (D-6) |
| 9 | Finance (data) | 22/27 enrollments have no contract/invoice/payment | **DATA GAP** |
| 10 | Enrollments (data) | 22/27 pre-date `enrollment_number` | **STALE DATA** |
| 11 | Books (data) | GF product codes encode the retired GF level scale while `level_id` uses the F&F scale and names use book numbers — three numbering systems on one row | **GOVERNANCE REQUIRED** (D-7) |
| 12 | Program | ADR-031 vocabulary freeze does not yet name `subject_id` | **GOVERNANCE** (D-8) |
| 13 | Subject | List has no search filter | **UX GAP (minor)** |
| 14 | ProgramsList | No Subject column/filter, so NULL assignments are invisible to operators | **UX GAP (recommended)** |
| 15 | Books UI | `BookProductsList.tsx:34` / `BookPackagesList.tsx:32` back-link says "← Programs" though reached via `/levels/:levelId/books` | **UX GAP (minor, misleading)** |
| 16 | GroupDetail | Raw teacher id can render as a fallback label (`GroupDetail.tsx:388,395`) | **UX GAP (permission-bound)** |
| 17 | AcademicCatalog | An active Subject with no Program is dropped from the landing grid (`:148-155`) | **UX GAP — honest but hides the Subject**; §17 asks that it be stated clearly |
| 18 | Testing | No test rendered `AcademicCatalog` before this slice | **TEST GAP — FIXED (§13)** |
| 19 | Legacy ORM | `Program.groups/enrollments` still carry `cascade="all, delete-orphan"` (`models/program.py:144-153`) vs the no-cascade principle applied to Subject | **PARTIAL / GOVERNANCE** |

### Decisions required from the Owner

**D-1 — Assign Subjects to the 9 existing Programs.**
Why code cannot decide it: R-2.2 makes NULL a first-class "not recorded" value and explicitly forbids backfill; §20 forbids inferring Program→Subject from names or codes. `subjects.token` (EN/FR) and `academic_book_level.subject_token` exist as a candidate bridge, but using them would be inference. Affected workflows: every subject-scoped Program selector (Group, Enrollment, Admission, Catalog). Blocked at: operator data entry via `ProgramForm` Subject select — now reachable (§13). **This is the single highest-value non-code action available.**

**D-2 — Should a Subject be able to own a Group/Enrollment with no Program and no Level?**
Why code cannot decide it: `groups`/`enrollments` declare `program_id` and `level_id` NOT NULL (ratified BD-028 shape, `SUBJECT_PROGRAM_CURRICULUM_AUDIT:89`), and `levels.curriculum_id` is NOT NULL (ratified Q2). Honoring §2's "Mathematics → Group" literally requires making those columns nullable, which cascades into group academic-chain validation (`application/group/handlers.py:97-131`), enrollment validation, Level→Curriculum→Program resolution, book attachment (books require `level_id`), assessment anchoring (Program+Level per ADR-034) and the unique open-enrollment index (per student+subject). Options: (a) ratify the current mandatory chain and accept that a non-language Subject needs a real Program/Level configured — the pattern the demo seed already follows for MATH; (b) authorize a migration making `program_id`/`level_id` nullable with conditional validation. **Per §20 no migration was created.** Blocked at: `models/group.py:69-77`, `GroupForm.tsx:175-178`.

**D-3 — Book Sales / Inventory authorization.** Currently `NOT AUTHORIZED` (ADR-044 Phase-2 ratification `:75,:77`). If the pilot needs to record a student buying a book, that authorization must change first; Q-B4 (package-item quantity) is also still open.

**D-4 — Expose `resource_type`/`cefr` on the Books API?** They are migrated and persisted but seed-only. Without them an operator cannot classify a source book as a GRAMMAR_BOOK through the UI — the very distinction that resolved the Grammar Friends mis-modeling.

**D-5 — FK/guard hardening.** Add FKs (or delete guards) for `book_products.level_id`, `book_packages.level_id`, `book_package_items.product_version_id`/`product_entity_id`, `lessons.group_id`/`teacher_id`, `group_teacher_assignment`. Schema change → §20 STOP.

**D-6 — Re-anchor or archive the 5 groups on inactive `MATH`/`PRG-B1`,** and correct `G-ENG1` (program `eng` with a Family & Friends level).

**D-7 — Book product code naming policy** (three numbering systems on one row).

**D-8 — ADR-031 §9 vocabulary-freeze amendment** to name `subject_id` (acknowledged outstanding in `domains/program/entities/program.py:30-34`).

---

## 16. Future / deferred exclusions

Confirmed absent from the code and **not** implemented by this work:

- Scheduling: recurrence engine, holiday engine, make-up eligibility/rules, resource-conflict engine, advanced room allocation, complex scheduling constraints.
- Finance: BillingAccount, payer model, payment allocation, sibling discounts, installment cadence, ageing, overdue workflow, treasury, expenses, payroll, accounting, itemized book invoicing (P1).
- Books: BookSale/BookSaleItem, inventory/stock, lost/replacement, book-specific receipts, GroupPriceSet (ADR-030 R-7 unchanged-deferred), package-item quantity (Q-B4 open).
- Academic: universal CEFR ladder, cross-program Level equivalence, Subject archive state, passing score, attendance threshold, default fee, certificate template, duration, session count, language-specific Subject attributes.
- Platform: portals, mobile, AI, analytics, SaaS, integrations, communication, Timeline.
- Governance-blocked: D-1…D-8 above; plus the previously recorded D-1 canonical roles, principal→teacher workspace, scope dimension, workspace model, Operations Center.

---

## 17. Tests

Command (from `frontend/`):

```text
npx vitest run src/screens/AcademicCatalog.test.tsx src/components/AppShell.test.tsx src/screens/AcademicConfigUX.test.tsx
```

Result:

```text
Test Files  3 passed (3)
     Tests  42 passed (42)
  Duration  2.67s
exit=0
```

The 7 new tests pin: all three entry points render with correct hrefs for a fully permitted operator; Subjects and Programs links actually navigate; only permitted destinations are offered; `books.manage` alone suffices for Books; no entry point appears without any academic read permission; and the entry points remain present alongside the "No programs to browse" empty state so its instruction is actionable.

`AppShell.test.tsx` was included specifically to prove the D1 UX V2 nav tests (`:57-79`) still pass — the fix did not reintroduce primary-nav items.

**No TypeScript command was run**, so `frontend/tsconfig.tsbuildinfo` was not rewritten (§18).

### Pre-existing failures — not touched (§19)

The full frontend suite was last measured at **899 passed / 10 failed (909)**. Those 10 remain:

- `Schedule.act08.test.tsx` (1): date-dependent false positive — `TODAY = new Date()` at `:40` is unmocked, and on a week containing Thursday the 10th–19th the rendered `Thu10` contains the substring `u1` that `:164` asserts absent. **Unrelated to P0**; my change touches neither the clock nor teacher identity. Left alone.
- `AdmissionGuardianReference.test.tsx` (9): fixture lag — the program fixture at `:103` has no `subject_id` while `AdmissionForm.tsx:159-162` applies the `'exclude'` policy (`academicContext.ts:279-280`), so no program survives, `programId` stays empty, and submit is refused at `:237-239`. This is caused by the **already-present uncommitted R-2 work**, not by this slice: I did not modify `AdmissionForm`, `academicContext.ts`, or that fixture. Left alone per §19, and reported.

No backend file was modified by this slice, so no backend test run was required; F7's focused suites (`86`/`92` passed) remain valid and the F7 diff is byte-identical (§18).

---

## 18. Git safety

| Item | Before P0 | After P0 |
|---|---|---|
| Repository root | `C:/Users/abdos/OneDrive/Desktop/EduNova/edunova-erp` | unchanged |
| Branch | `feat/frontend-ux-01` | unchanged |
| HEAD | `d8d48b0611ad5502f1e578403628e50c60cfd8e7` | unchanged |
| Working-tree entries | 125 (104 M / 21 ?? / 0 D) | 127 (104 M / 23 ?? / 0 D) |
| `frontend/tsconfig.tsbuildinfo` | `F1694335264618612EC090CECA4D7F817CC635B26FA501CDCB7654012DE7628A` | **identical** |
| F7 files | mapper +10/-2, parity test +70 | **identical diffstat** — F7 untouched |

Files changed by P0: `frontend/src/screens/AcademicCatalog.tsx` (additive edit to an already-modified file) and `frontend/src/screens/AcademicCatalog.test.tsx` (new), plus this report. The `git status` delta against the pre-P0 snapshot contains exactly one new entry — the new test file — because `AcademicCatalog.tsx` was already in the protected modified set.

Not performed: `reset`, `checkout`, `restore`, `clean`, `stash`, `revert`, `commit`, `push`, history rewrite. No protected pre-existing change was overwritten. No TypeScript/build command that rewrites `tsbuildinfo` was run. No migration, schema change, seed, or database write of any kind was performed; all database access was `SELECT`/`information_schema` only.

---

## 19. Final verdict

> **YELLOW — CURRENT PILOT P0 CORE is partially verified.**

Operational and verified: Subject CRUD, Program CRUD with the R-2.2 Subject reference, Curriculum, Level, Scope, the four-concept Books catalog with versioning and purchase-history integrity, Groups with lifecycle/occupancy/membership/teacher/history/tenant isolation, interim Schedule with F3/F4 attendance handoffs, and the complete Finance AR chain with all three enrollment handoffs intact. One CURRENT MISSING gap (unreachable academic administration) was found and fixed with focused tests.

Not GREEN because important authorized work remains that this task could not complete without a decision:

- **D-1** — every live Program still has `subject_id IS NULL`, so subject-scoped selectors cannot yet discriminate. This is the direct cause of the reported cross-subject Program list and is resolvable **today by operator data entry**, with no code change.
- **D-2** — the "Mathematics → Group with no Program/Level" acceptance example (§25 Example B) is **not representable** under the ratified schema and needs either a ratification of the mandatory chain or an authorized migration.
- **D-3** — Book Sales/Inventory remain `NOT AUTHORIZED`, so no student book purchase can be recorded.
- Live-data debt: 22/27 enrollments without finance, 5/8 groups on inactive academic records, an FK-less `lessons` table with contaminated rows.

This is **not** a claim that EduNova is complete. The CURRENT PILOT P0 core is partially verified: the authorized workflows are implemented and reachable, while one acceptance example is governance-blocked and one data condition still degrades selector precision.

---

## 20. Runtime evidence summary

Read-only queries against the live pilot database (`edunova-postgres`, host port 5433) and the running backend (port 8000, 171 OpenAPI paths, Alembic head `u4d5e6f7a8b9`):

| Collection | Live state |
|---|---|
| Subjects | `Eng`, `MATH` (MATH inactive) |
| Programs | 9 total; **9 with `subject_id IS NULL`**; inactive: `eng`, `Grammar Friends`, `PRG-B1` |
| Curricula | inactive: `GF`, `CUR-B1`, `DEFAULT`(eng), `DEFAULT`(PRG-B1) |
| Levels | 56; 12 inactive GF levels; duplicate codes unique only per curriculum; 18 referenced by nothing |
| Book source books | OUP/EN + Didier/Hachette FR; `resource_type` incl. `GRAMMAR_BOOK`; `cefr` populated for FR only |
| Book products | ACTIVE, attached to F&F/Beehive odd levels + Starter |
| Book packages | 35 = 29 ACTIVE + 6 RETIRED (exactly the `PKG-GFR-*` set); 70 items, 0 dangling |
| Groups | 8; **0 NULL** subject/program/level (schema NOT NULL); OPEN 6 / ACTIVE 2; 5 anchored to inactive MATH+PRG-B1; 6 without a teacher |
| Lessons | 15 (SCHEDULED 9 / IN_PROGRESS 4 / COMPLETED 2); no FKs; 1 dangling `teacher_id='t-eval'` |
| Learning sessions | 6; 4 of 8 groups have none |
| Attendance | 23 records over 4 distinct sessions; 0 dangling; unique per enrollment+session |
| Enrollments | 27 (ACTIVE 20, PENDING 3, WAITING_PLACEMENT 2, WAITING_PAYMENT 1, PAUSED 1); enum carries 13 labels |
| Finance | contracts 5, invoices 5, payments 4, refunds 1; **0 orphans at every layer**; only 5/27 enrollments covered; base 56150, invoiced 62150, balance 32000, paid 30150, refunded 2000 |

No write, DDL, seed, migration or service restart was performed; backend and database were left running as found.
