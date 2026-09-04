# ACT-26 Verification Report — Guardian identity and the guardian-student link

| Field | Value |
|---|---|
| **Act** | ACT-26 — Guardian identity and the guardian-student link |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §1020–1039 (execution order item **36**, scope **L**) |
| **Governing authorization** | **ADR-037 §18 (Amendment A1)**, ratified 2026-08-24 as GOV-02. §18.2 names the **Students BC** as owner (option b); §18.3 refuses a new bounded context; §18.5 pins the two tables, the one enum and the index set; §18.6 pins the sibling derivation and the "never synchronised" ruling; §18.7 discharges §16.2 **blocker 1 only**; §18.8 lists released and still-forbidden vocabulary; §18.9 authorizes **zero** new permission codes; §18.10 lists the nine things A1 does *not* decide |
| **Date** | 2026-08-27 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | **`a7b8c9d0e1f2`** — new, single head; `down_revision = f6a7b8c4d5e6` (ACT-24, the live head at implementation) |
| **Dependencies** | GOV-02 (landed 2026-08-24). ACT-04's admission table is related but **not touched** — the nullable `admission_requests.guardian_id` of §18.6 is ACT-27's change |

---

## 1. Verification gates

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **4153 passed, 4 skipped** (510.71s) |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npm run test -- --run` | **42 files, 407 tests passed** — was 41/370, **+1 file, +37 tests** |
| Migration head | `python -m alembic heads` | **`a7b8c9d0e1f2 (head)`** — single |

### 1.1 The six ACT-26 backend suites

| Suite | Count |
|---|---|
| `tests/domains/student/test_guardian_domain.py` | **22** |
| `tests/domains/student/test_guardian_no_financial_coupling.py` | **27** |
| `tests/infrastructure/student/test_guardian_repository.py` | **46** |
| `tests/infrastructure/student/test_guardian_migration.py` | **16** |
| `tests/application/student/test_guardian_application.py` | **43** |
| `tests/api/business/test_guardians_api.py` | **61** |

Run together: **215 passed in 42.93s**. These six files are the only test files this act created; no pre-existing suite gained a test. (The ACT-25 report records a 3928 backend baseline, which does not reconcile exactly with 4153 − 215; the 10-test difference is not attributable to any ACT-26 file.)

### 1.2 The three frontend suites

| Suite | Count |
|---|---|
| `src/screens/StudentDetail.test.tsx` | **50** (+10) |
| `src/components/GuardianPicker.test.tsx` | **21** (new file) |
| `src/screens/StudentForm.test.tsx` | **13** (+6) |

### 1.3 Live API surface

`app.openapi()` reports **167 paths / 226 methods**, up from the 161/217 baseline. The nine ACT-26 endpoints occupy **six paths carrying nine methods**:

| Path | Methods |
|---|---|
| `/guardians` | `get`, `post` |
| `/guardians/{guardian_id}` | `get`, `put` |
| `/guardians/{guardian_id}/students` | `get` |
| `/students/{student_id}/guardians` | `get`, `post` |
| `/students/{student_id}/guardians/{guardian_id}` | `delete` |
| `/students/{student_id}/siblings` | `get` |

`components.schemas.GuardianRelationship` is exactly `["FATHER", "MOTHER", "OTHER"]`.

---

## 2. What was implemented

### 2.1 The shape §18.5 pinned, and nothing else

`backend/alembic/versions/a7b8c9d0e1f2_act26_guardian_identity_and_link.py` creates two tables and one enum — "and nothing else", in §18.5's own words.

`guardians` (nine columns): `id`, `tenant_id`, `school_id`, `full_name` 150, `full_name_ar` 150 nullable, `phone` 30 nullable, `version`, `created_at`, `updated_at`. The two widths are the widths of `students.guardian_name` and `students.guardian_phone` **exactly**, so no live value could fail to move — though nothing moves today (§18.10 item 8 withholds the backfill, because any backfill embeds a deduplication rule).

`student_guardians` (nine columns): `id`, `tenant_id`, `student_id`, `guardian_id`, `relationship`, `version`, `created_at`, `updated_at`, `created_by` nullable.

`tenant_id` is NOT NULL on both from this, their first migration (TI-1) — never nullable-then-backfilled.

### 2.2 A link table, and why a column was never an option

§18.6 forbids a `parent_id` column outright: a column cannot express two guardians for one student *or* one guardian for many students. No column was added to `students` — no `parent_id`, no `guardian_id`, no `family_id` — and a migration test asserts that while confirming both legacy free-text columns are still present and still writable.

`uq_student_guardian_pair` on `(tenant_id, student_id, guardian_id)` allows one row per pair, because the relationship kind is an **attribute** of the pair, not part of its key: the same person is not simultaneously father and mother of one student. A mis-entered `relationship` is therefore corrected by UPDATE, which is why the link table carries a `version` ConcurrencyToken (ADR-028 P4) — and why re-linking an existing pair with a *different* relationship is an **eventless in-place correction** that returns the same row id, while re-linking with the *same* relationship is a 409 whose message contains "already linked". Both are asserted at the application and API layers.

Three indexes, all **non-unique**, exactly as §18.5 lists: `ix_student_guardians_tenant_student`, `ix_student_guardians_tenant_guardian`, `ix_guardians_tenant_phone`. Both link directions are indexed because both are ratified reads; the guardians index is on `phone` because search-and-reuse looks a guardian up by phone.

### 2.3 There is no unique constraint on `guardians`, on any column or combination

§18.5: "Two guardians may share a name and a phone. A uniqueness rule here would be an invented deduplication policy (§18.10 item 1)." Plan field 15 names adding one as a risk to this act. It is not added. This is asserted three ways: `TestNoUniquenessOnGuardians` in the repository suite, `test_guardians_carries_no_uniqueness_of_any_kind` against the real migrated schema, and an API test that registers the same name **and** the same phone twice and gets two 201s with two distinct ids.

### 2.4 The new enum is not the `enrollmentstatus` case

`guardianrelationship` is a **new** PG type, created by `sa.Enum(...).create()` and dropped on downgrade. That is a CREATE TYPE, not the `ALTER TYPE … ADD VALUE` of `a1b2c3d4e5f7`, so **no `autocommit_block` is used** — plan field 15 names using one here as a risk — and PostgreSQL's "no DROP VALUE" caveat does not apply: the downgrade is complete and reversible. `create_type=False` on the column type keeps `create_table` from emitting a second CREATE TYPE (the BCMP-006 DuplicateObject collision). SQLite compiles the column to VARCHAR, which is what lets the migration suite run there. A test reads the revision source and asserts `autocommit_block` appears nowhere in it; another runs upgrade → downgrade → re-upgrade.

### 2.5 Nine handlers, four commands, four events with zero subscribers

`backend/app/application/student/handlers.py` gained the nine handlers the nine routes need: `RegisterGuardianHandler`, `UpdateGuardianHandler`, `LinkGuardianToStudentHandler`, `UnlinkGuardianFromStudentHandler`, `GetGuardianByIdHandler`, `SearchGuardiansHandler`, `ListStudentGuardiansHandler`, `ListGuardianStudentsHandler`, `ListSiblingsHandler`.

The four commands are §18.8's verbatim: `RegisterGuardian`, `UpdateGuardian`, `LinkGuardianToStudent`, `UnlinkGuardianFromStudent`. The four events — `GuardianRegistered`, `GuardianUpdated`, `GuardianLinkedToStudent`, `GuardianUnlinkedFromStudent` — are published and have **zero subscribers**: `subscribe(` appears only in the `EventPublisher` ABC and its infrastructure implementation, nowhere in application wiring.

### 2.6 Siblings are a read, computed on every call

`ListSiblingsHandler` resolves the subject student, then reads `list_sibling_student_ids` — the §18.6 self-join over `student_guardians` for students sharing a `guardian_id` within the tenant, excluding the subject — and re-filters each resolved sibling by tenant before returning `StudentDTO`s. There is no `Sibling` entity, no `siblings` table, no `family_id`, no cached list and no count. Tests assert the derivation is recomputed with `uow.commits == 0`, that half-siblings appear (a shared guardian is a shared guardian), that two shared guardians yield **one** distinct sibling, and that the sibling payload is byte-identical to `GET /students/{sibling}`.

### 2.7 Nine endpoints on the students surface, zero new permission codes

All nine routes live in `backend/app/api/v1/students.py`, so their error bodies are `detail`-keyed like the rest of that router.

| Endpoint | Claim |
|---|---|
| `POST /guardians` | `students.create` |
| `GET /guardians?q=` | `students.view` |
| `GET /guardians/{id}` | `students.view` |
| `PUT /guardians/{id}` | `students.update` |
| `GET /guardians/{id}/students` | `students.view` |
| `GET /students/{id}/guardians` | `students.view` |
| `POST /students/{id}/guardians` | `students.update` |
| `DELETE /students/{id}/guardians/{gid}` | `students.update` |
| `GET /students/{id}/siblings` | `students.view` |

**Unlink is gated by `students.update`, not a delete code** (§18.9: "unlink is an update to the student's guardian set, deliberately not a delete code"). An API test unlinks successfully with a principal holding **no** delete code at all. `DELETE /students/{id}` still answers **405** (ADR-037 R-1), and there is **no** `DELETE /guardians/{id}` — that path answers 405 too, because §18.10 item 2 leaves guardian deletion undecided.

Two absence tests hold the §18.8 line from the other side: the router source contains none of `guardians.view`, `guardians.create`, `guardians.update`, `guardians.delete` or `students.delete`, and `scripts/seed_identity_roles.py` contains no `"guardian"` at all.

### 2.8 Nothing propagates, in either direction

`students.guardian_name` and `students.guardian_phone` are retained exactly as they are: not altered, not dropped, not deprecated, not renamed, and never synchronised by code. `UpdateGuardian` writes nothing to them; `RegisterGuardian` writes nothing to them; editing them writes nothing to a guardian row. `TestNoPropagationToTheFreeTextColumns` (API) and the corresponding application class assert both directions and confirm the legacy columns stay writable afterwards.

`admission_requests.guardian_name`/`guardian_phone` are likewise untouched — a migration test asserts this revision does not alter that table, since the nullable identity-only `guardian_id` is ACT-27's change.

### 2.9 Schemas expose the ratified fields and no more

`backend/app/schemas/guardian.py`: `GuardianResponse` is exactly `{id, school_id, full_name, full_name_ar, phone, created_at, updated_at}`; `StudentGuardianResponse` adds `{student_id, guardian_id, relationship, guardian, created_by}`. `school_id` mirrors `tenant_id`; `tenant_id` never appears; `version` never appears. Every payload is `extra="forbid"`, so a client-supplied `tenant_id` or `school_id` is a **422**, as are 14 forbidden guardian keys and 7 forbidden link keys.

---

## 3. Field 11 — tests required, item by item

| Field 11 requirement | Where | Result |
|---|---|---|
| **Both cardinalities** | `TestBothCardinalities` (repository), `TestLinkAndUnlink` (API), application `TestLinkGuardianToStudent` | One guardian → many students via `GET /guardians/{id}/students`; one student → many guardians via `GET /students/{id}/guardians` |
| **A sibling-derivation query test** | `TestSiblingDerivation` (repository **and** application), `TestSiblingsEndpoint` (API) | Shared guardian derives; no shared guardian derives nothing; two shared guardians derive one distinct sibling; half-siblings appear; link → 2, unlink → 1 within one request cycle |
| **No payer, invoice or discount field on any guardian artifact** — the mandatory OD-8 guard | `test_guardian_no_financial_coupling.py` (27 tests) + `test_guardian_migration.py` + the API schema-boundary class | A source scan over every guardian module for `payer_id`, `is_payer`, `payer_type`, `billing_*`, `account_*`, `balance`, `discount_*`, `family_id`, `household`; a column scan over both migrated tables; a negative control (`test_the_scan_would_catch_a_real_payer_field`) proving the scan can fail |
| **`email` absent from `guardians`** | `test_guardians_has_no_email_and_no_lifecycle_column` | R-9 names `email`; also absent: `address`, `national_id`, `occupation`, `notes`, `status`, `is_active` — a guardian has no lifecycle |
| **`parent_id`/`guardian_id`/`family_id` absent from `students`** | `test_students_gains_no_guardian_reference_column`, `test_students_gains_no_reference_column_and_keeps_both_legacy_ones` | Asserted against both the table metadata and the real migrated schema |
| **Tenant isolation** | `TestTenantIsolation` (repository and API), application cross-tenant cases | Cross-tenant **403** on every owned edge with the link surviving; a foreign guardian id → **404** parity; siblings never cross a tenant; unscoped writes raise `ValueError` |
| **Migration tests** | `test_guardian_migration.py` (16) | upgrade/downgrade/re-upgrade; no uniqueness; one link per pair as a database fact; all three indexes non-unique; `tenant_id` NOT NULL on both; nullability matches the ratified field sets; no financial column; no ranking/pickup column; no family/household/sibling table; **new tables start empty — nothing is backfilled**; no `autocommit_block`; single head; follows ACT-24 |

Two further absence tests were added beyond field 11's list: `test_no_guardian_port_offers_a_delete_or_a_merge` (no `remove` on the guardian port, no `MergeGuardians` anywhere) and `test_no_sibling_or_family_table_exists_anywhere`.

---

## 4. Field 8 — the frontend

> "Guardian capture and, where GOV-02 permits, guardian search and reuse at registration. §18.10 item 1: guardian search is a read that **may legitimately return several rows** — reuse is **operator-selected**."

### 4.1 `src/components/GuardianPicker.tsx` — the operator searches, the operator selects

`canSearch` = `students.view`, `canRegister` = `students.create`. The search runs **only** when the operator presses "Search guardians" — never on keystroke, never on blur, never on mount — and an empty term is refused locally rather than asking the server for everything. The term goes out as typed (outer whitespace aside): no normalisation, no fuzzing.

Results render as a plain list in the server's order, with one explicit **Use this guardian** button per row and **none pre-selected**. Deliberately absent, and not to be added: no duplicate warning, no "possible duplicate", no confidence score, no "did you mean", no merge control (no merge endpoint exists), and no delete control. Registering a new guardian sits **beside** the search rather than behind a duplicate gate — a test registers a guardian with a name and phone identical to a row the search just returned, and nothing blocks it.

21 tests cover all of the above plus: the ratified widths at the boundary (150/150/30, and the search box bounded to 150), the Arabic field carrying `dir="rtl"` and `lang="ar"` and never derived from the Latin name (P-07), optional fields sent as `null` rather than `""`, a failed search that does not invent an empty result, a rejected registration that keeps the draft on screen, the two permission degradations naming the claim they need, and an assertion that no `guardians.*` code is ever named on screen.

### 4.2 `src/screens/student360/GuardiansTab.tsx` — a Student 360 panel

Registered in `src/screens/student360/tabs.ts` between `assessments` and `certificates`, gated by **`students.view`** — the panel has no claim of its own because §18.9 releases none. The registry's own comment previously asserted a guardian or sibling tab would be an inference GOV-02 and OD-8 forbid; that comment was rewritten to record that §18 now authorizes it, and what remains unauthorized behind it (family billing and the sibling discount stay NOT_DECIDED).

The two reads run in parallel and fail independently — a guardian list that loaded is still worth showing when the sibling derivation did not. The link table's columns are Guardian / Relationship / Action, and the action is **Unlink**, never Delete; the notice says "…unlinked — the guardian record is kept". **The list has no first**: no star, no "primary" badge, no reorder control, and copy that states outright it is not ordered by importance (§18.10 item 4). The Siblings section links each sibling to their own workspace and says the derivation happens on every visit; nothing is grouped into a family record and nothing is counted.

### 4.3 `src/screens/StudentForm.tsx` — capture at registration

The picker and a relationship `<select>` render in create mode only; edit mode leaves the association to the Guardians tab. The legacy inputs were relabelled "Guardian name (free text)" / "Guardian phone (free text)" and an expanded file header explains that the two representations coexist and neither derives the other.

The link is a **second, separate write** after the student exists: the student POST carries no `guardian_id`, no `guardians` and no `relationship`. If the link fails, the student is kept, the message names both the student and the guardian, and the operator is sent to `/students/{id}?tab=guardians` to finish the job — tested end to end, including the ordering of the two writes and the absence of any rollback or retry.

### 4.4 The three `StudentDetail.test.tsx` expectations that had to change

Adding an authorized tab moved observable behaviour, so three existing assertions were updated rather than the tab withdrawn:

* `lists every permitted section in the tab bar…` — the forbidden-tab regex was `/Books|Progress|Guardian|Siblings|Family/i`. `Guardian` and `Siblings` were removed from it (§18 authorizes them) and it was split so that `Books|Progress` and `Family|Household|Billing` are each still refused, with a positive assertion that the Guardians tab is present.
* `says so honestly when no section permission is held` — a principal holding only `students.view` used to see "No sections available" and zero tabs. Because the Guardians panel rides on the shell's own claim, that state no longer exists; the test now asserts the bar holds **exactly** `['Guardians']`, that the panel renders, and that linking is still refused without `students.update`.
* `shows only the permitted tabs in the bar` — now expects `['Enrollments', 'Guardians', 'Certificates']`.

The per-tab deep-link degradation `it.each` runs over `SECTION_TABS` (the tabs with a claim of their own) rather than `TABS`, because there is no state in which the workspace opens and the Guardians tab is refused. A replacement test covers that directly: without `students.view` the whole screen answers "No access" and **no guardian or sibling read is issued**.

---

## 5. Field 12 — acceptance criteria

| Criterion | Verdict |
|---|---|
| A guardian may hold many students and a student many guardians | ✅ §2.2, both cardinalities tested at three layers |
| Siblings are derived from the shared guardian and **no `Sibling` entity exists** | ✅ §2.6; `test_no_sibling_or_family_table_exists_anywhere` |
| The free-text `guardian_name`/`guardian_phone` on `admission_requests` are left untouched with the reason recorded | ✅ Discharged by §18.6 and recorded in the revision header; `test_admission_requests_is_untouched_by_this_revision` |
| **No financial field ships** | ✅ §3, the mandatory OD-8 guard with a negative control |
| `alembic heads` remains single | ✅ `a7b8c9d0e1f2 (head)` |

---

## 6. Field 14 — explicit non-goals, confirmed not built

| Non-goal | Confirmed by |
|---|---|
| No sibling entity (OD-3) | No `Sibling*` object, no `siblings` table; the derivation is a query |
| No sibling discount (GD-12, GOV-10), no family billing (§16.2), no payer field (E-14) | The 27-test no-financial-coupling suite, the two-table column scan, the API 422 on 14 forbidden guardian keys, and a frontend scan of both surfaces for `payer`/`billing`/`balance`/`discount`/`invoice`/` DA` |
| No parent portal (R-9) | No portal table, user row or credential; no `email` on `guardians` |
| **No dedup or merge** (§18.10 item 1) | No unique constraint anywhere; no `MergeGuardians` command; no `remove` on the guardian port; the picker warns nothing and collapses nothing |
| **No guardian deletion** (§18.10 item 2) | `DELETE /guardians/{id}` → 405; unlink removes the link row only and the guardian survives, asserted at every layer; no `ondelete` on any of the three FKs |
| No rule that a student *must* have a guardian (item 3) | A student with an empty guardian list is a normal read; registration completes with no guardian picked |
| **No primary / emergency-contact / pickup flag** (item 4) | No such column on the link; the panel and the form both refuse to present position as rank |
| No guardian-as-payer (item 5) | Covered by the OD-8 guard |
| No portal (item 7) | Above |
| **No backfill of `guardians` from the free-text columns** (item 8) | `test_new_tables_start_empty_and_nothing_is_backfilled` |
| No ruling on registering a guardian from inside the admission flow (item 9) | No admission route touches a guardian row; `admission_requests` is untouched by this revision |

---

## 7. Field 15 — risks, and what closes each

| Risk | Closed by |
|---|---|
| "A `parent_id` column silently contradicts OD-3 by making one direction unrepresentable" | A link table; no reference column was added to `students`, asserted against both the metadata and the migrated schema |
| "Any payer or discount field imports an undecided financial rule into a structural one" | The mandatory OD-8 absence guard, with a negative control proving the scan can fail |
| "Adding `autocommit_block` to a *new*-enum migration" | `test_the_revision_uses_no_autocommit_block` reads the revision source |
| "Adding a unique constraint on `guardians`" | §2.3 — refused on any column or combination, asserted three ways |

---

## 8. Files touched

| File | Change |
|---|---|
| `backend/alembic/versions/a7b8c9d0e1f2_act26_guardian_identity_and_link.py` | **New** — two tables, one enum, three non-unique indexes, three PG FKs without `ondelete` |
| `backend/app/domains/student/entities/guardian.py`, `student_guardian.py` | **New** — the two aggregates |
| `backend/app/domains/student/value_objects/guardian_relationship.py` | **New** — three labels |
| `backend/app/domains/student/events/guardian_registered.py`, `guardian_updated.py`, `guardian_linked_to_student.py`, `guardian_unlinked_from_student.py` | **New** — §18.8's four events |
| `backend/app/domains/student/repositories/guardian_repository.py`, `student_guardian_repository.py` | **New** — the two ports |
| `backend/app/infrastructure/persistence/student/guardian_tables.py`, `guardian_mapper.py`, `guardian_repository.py`, `student_guardian_mapper.py`, `student_guardian_repository.py` | **New** — house repository shape, version-guarded writes |
| `backend/app/application/student/commands.py`, `dtos.py`, `queries.py`, `handlers.py` | Four commands, the guardian DTOs, five queries, nine handlers |
| `backend/app/schemas/guardian.py` | **New** — five schemas, `extra="forbid"`, no `version`, no `tenant_id` |
| `backend/app/api/v1/students.py` | Nine routes, the two repo factories, the two response adapters, `_probe_guardian_owned` |
| `backend/tests/infrastructure/student/conftest.py` | Creates the two guardian tables after `students`, drops them before it |
| `backend/tests/…` (six files) | **New** — 215 tests (§1.1) |
| `backend/tests/infrastructure/**/test_*_migration.py` (15 files) | Single-head chain assertions moved to `a7b8c9d0e1f2` |
| `frontend/src/api/client.ts` | `GuardianRelationshipValue`, `GUARDIAN_RELATIONSHIPS`, `Guardian`, `GuardianPayload`, `StudentGuardian`, `StudentGuardianLinkPayload` |
| `frontend/src/components/GuardianPicker.tsx` | **New** — search-and-reuse, operator-selected |
| `frontend/src/screens/student360/GuardiansTab.tsx` | **New** — the panel |
| `frontend/src/screens/student360/tabs.ts` | Registered `guardians` at `students.view`; rewrote the comment that had asserted the tab was unauthorized |
| `frontend/src/screens/StudentForm.tsx` | Picker + relationship select in create mode; the post-create link; legacy inputs relabelled "(free text)" |
| `frontend/src/components/GuardianPicker.test.tsx` | **New** — 21 tests |
| `frontend/src/screens/StudentDetail.test.tsx` | Guardian/sibling fixtures and routes; the ACT-26 panel describe (+7); three expectations updated (§4.4) |
| `frontend/src/screens/StudentForm.test.tsx` | Guardian routes and fixture; the ACT-26 describe (+6); a `LocationProbe` |

No new permission code, no new bounded context, no new vocabulary outside §18.8.

---

## 9. What ACT-26 leaves undecided

The nine items of §18.10 stand as listed in §6. In particular: whether two guardian rows may ever be recognised as one person, whether a guardian may be deleted, who if anyone is primary, and whether a guardian may be registered from inside the admission flow. Silence there is not permission.

Family billing and the sibling discount remain **NOT_DECIDED** — §18.7 discharges §16.2 **blocker 1 only**; blockers 2, 3 and 4 stand behind GOV-10 (OD-8, GD-12, E-14).

**ACT-26 is complete.** Next in the §1234 execution order: item **37 = ACT-27** — the nullable identity-only `admission_requests.guardian_id` of §18.6, with Admission as consumer and never owner. Items 38–40 stay blocked behind GOV-04/GOV-05/GOV-10; ACT-20 (item 30) stays blocked on the demand threshold; ACT-15 and ACT-16 run last.
