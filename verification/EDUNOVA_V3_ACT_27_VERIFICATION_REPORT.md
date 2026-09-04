# ACT-27 Verification Report — Guardian context on the Admission record

| Field | Value |
|---|---|
| **Act** | ACT-27 — Guardian context on the Admission record |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §1041–1059 (execution order item **37**, scope **M**) |
| **Governing authorization** | **ADR-037 §18.6 (Amendment A1)**, ratified 2026-08-24 as GOV-02, whose own words bound this act: a nullable `admission_requests.guardian_id` FK → `guardians.id` is "a **reference, not ownership and not a copy**". §18.6 also forbids **any** admission route from writing, updating or deleting a `guardians` row; §18.9 authorizes **zero** new permission codes; §18.10 items 1, 8 and 9 withhold deduplication, the backfill and in-flow registration. **ADR-033 R-4 stands verbatim** — a stored id is not an entity, a copy or a snapshot |
| **Date** | 2026-08-27 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | **`b8c9d0e1f2a3`** — new, single head; `down_revision = a7b8c9d0e1f2` (ACT-26, the live head at implementation) |
| **Dependencies** | GOV-02 and GOV-01 (both landed 2026-08-24). **ACT-26 shipped first** — plan field 13: "the FK has no target until `guardians` exists" |

---

## 1. Verification gates

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **4270 passed, 4 skipped** (578.39s) — was 4153/4, **+117, exactly the ACT-27 count** |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npm run test -- --run` | **43 files, 428 tests passed** — was 42/407, **+1 file, +21 tests** |
| Migration head | `python -m alembic heads` | **`b8c9d0e1f2a3 (head)`** — single |

### 1.1 The five ACT-27 backend suites

| Suite | Count |
|---|---|
| `tests/infrastructure/admission/test_admission_guardian_reference_migration.py` | **18** |
| `tests/domains/admission/test_admission_guardian_reference_domain.py` | **30** |
| `tests/infrastructure/admission/test_admission_guardian_reference_repository.py` | **22** |
| `tests/application/admission/test_admission_guardian_reference_application.py` | **31** |
| `tests/api/business/test_admission_api.py` `-k GuardianReference` | **16** |

**117 tests** across all five layers, and the full-suite delta is **exactly 117** — 4153 → 4270 — so no pre-existing test changed count and none was displaced. Four of the files are new; the fifth is one added class, `TestAdmissionGuardianReference`, inside the existing admission API suite (233 tests total, 16 selected), placed there rather than in a new file because it exercises the same `client`/`admin_ctx` fixtures as every other admission route test.

### 1.2 The two frontend suites

| Suite | Count |
|---|---|
| `src/screens/AdmissionGuardianReference.test.tsx` | **18** (new file) |
| `src/components/GuardianPicker.test.tsx` | **24** (+3) |

### 1.3 Live API surface — unchanged

`app.openapi()` reports **167 paths / 226 methods**, *identical* to the ACT-26 figure. ACT-27 adds **no path and no method**: the reference rides the admission routes that already exist, and guardian search/read are ACT-26's `/guardians` endpoints under `students.view`.

A probe for a guardian-shaped admission path — any path containing both `admission` and `guardian` — returns `[]`. There is no `POST /admission-requests/{id}/guardian`, no nested guardian creation route, nothing.

Exactly two schemas changed, and each gained exactly one field:

| Schema | Guardian-related properties |
|---|---|
| `AdmissionRequestCreate` | `guardian_name`, `guardian_phone`, **`guardian_id`** |
| `AdmissionRequestResponse` | `guardian_name`, `guardian_phone`, **`guardian_id`** |

No `guardian_name_ar`, no nested `guardian` object, no `payer_id`, no `family_id`, no sibling count. The response returns an **id**, never a composed guardian — the client resolves the name through `GET /guardians/{guardian_id}`, because composing it in would make Admission carry guardian data, which R-4 forbids.

---

## 2. What was implemented

### 2.1 One column, and the reasons each of its four properties is the ruled one

`backend/alembic/versions/b8c9d0e1f2a3_act27_admission_guardian_reference.py` adds `admission_requests.guardian_id`, `String(36)`, and does nothing else.

**Nullable.** Every historical request predates `guardians` entirely, and plan field 15 names making the reference NOT NULL as the failure that would move ownership into Admission and contradict ADR-033 R-4.

**Identity-only.** The same thing `student_id`, `subject_id` and `enrollment_id` already mean on this table: a stored id, never a navigation path, never a snapshot.

**FK → `guardians.id`, PostgreSQL only, no `ondelete`.** §18.10 item 2 leaves guardian deletion undecided, so a `CASCADE` or `SET NULL` would be unreachable machinery encoding a deletion policy no source ratifies. SQLite cannot `ALTER … ADD CONSTRAINT`; the dialect guard follows house precedent `a4e8c2f9b1d6` and ACT-26's own `a7b8c9d0e1f2`.

**No index.** §18.5 pins ACT-26's index set at three and says "nothing else"; field 9 authorizes "an additive nullable reference column" and no more. The three reference columns already on this table carry no index either.

Asserted by `test_the_column_set_is_exactly_the_ratified_one`, `test_the_reference_is_nullable`, `test_the_revision_adds_exactly_one_column`, `test_the_revision_creates_no_index`, `test_the_fk_carries_no_ondelete_and_names_guardians`, `test_the_revision_uses_no_autocommit_block`, and `test_the_revision_performs_no_data_write` — the last reading the revision source and finding no `INSERT`, `UPDATE` or `execute` of a data statement.

### 2.2 The free-text pair is untouched — not altered, not dropped, not deprecated, not renamed

`admission_requests.guardian_name` (150) and `guardian_phone` (50) ship out of this act byte-identical to how they entered it. §18.6 records why in terms: they are the R-4 seed capture of what an applicant said at the desk, they are historical rows nothing may rewrite, and converting them into links would need the deduplication rule §18.10 item 1 withholds.

Every existing row upgrades to `guardian_id = NULL`. There is no backfill — §18.10 item 8 withholds it because *any* backfill embeds a dedup rule — and `test_a_historical_free_text_row_upgrades_to_null_and_keeps_both_values` runs the real migration over a row inserted before it to prove both values survive and the reference arrives null. `test_the_downgrade_destroys_no_history` proves the same on the way back down: the revision never owned those columns, so dropping the reference leaves the free text standing.

### 2.3 The domain gained a field and no capability

`AdmissionRequest` gained `guardian_id: str | None = None`, accepted by `create()` and left alone by every transition. What it did **not** gain is the point:

- **No `Guardian` entity, no VO wrapping the id, no navigation.** The pre-existing `GuardianData` VO keeps capturing free text and is unchanged.
- **No guardian write command.** `TestNoGuardianOwnership` scans the aggregate's public members and asserts none names a guardian write; `test_setting_the_reference_creates_no_guardian_and_no_event` proves referencing raises nothing.
- **The event payloads are byte-unchanged.** `AdmissionRequestCreated` and the enrollment-requested event still carry the free-text pair and deliberately **not** `guardian_id` — a four-test class asserts this. Adding the id to an event with zero subscribers would publish a Students-BC identifier out of Admission for no reader.
- **Transitions preserve it and derive nothing.** Nine tests walk follow-up, contact scheduling and recording, confirm, defer, decline, cancel and enrollment, each asserting the reference and the seed pair both come out exactly as they went in — including that enrolling links **no** student to the guardian, because `student_guardians` is the Students BC's table and Admission may not write it.

### 2.4 Persistence: two independent columns, zero synchronisation

The ADR-027 mapper writes `guardian_id` verbatim and the free-text pair from the `GuardianData` VO, in both directions, with **no derivation between them**. `test_referencing_a_guardian_leaves_the_free_text_null` and `test_typing_free_text_invents_no_reference` are the two halves of that; `test_both_representations_coexist_untouched` stores a reference to *Karim Benali* beside free text reading *Samir Haddad* and asserts both persist, disagreeing, because a row where the desk note and the linked record differ is a fact about history and not a defect to repair.

`test_updating_the_guardian_row_does_not_touch_the_request` renames the guardian through the Students BC and asserts the admission row's free text is still the old string — the reference is a pointer, not a subscription.

`TestAdmissionNeverWritesAGuardian` covers add, update and remove of an admission aggregate against a raw count of `guardians`, and closes with a source scan of the admission repository module finding no guardian write.

### 2.5 The application layer: probe 5, and why the optional reader still fails closed

`_AdmissionReferenceValidator` gained a fifth probe beside program, level, subject and student: `guardian_id`, when present, must reference an existing **same-tenant** guardian or the create is a 404. The reader is a `GuardianRepository` port — the Students BC's own — held as a **reader and nothing else**; there is no path from this class to `add` or `update`.

The constructor parameter is keyword-only and defaults to `None`, because every caller predating ACT-27 builds this validator with five positional readers and must keep working unchanged. That default does not weaken the probe, and the application suite proves it in three tests:

- a `guardian_id` arriving at a validator built the pre-ACT-27 way returns `NOT_FOUND` **even though the guardian row exists** — it fails closed rather than waving an unchecked reference through;
- a request carrying **no** reference still succeeds through that same unwired validator, so the keyword is genuinely backwards-compatible;
- the wired construction resolves the identical reference successfully.

**Parity 404 in both directions.** An unknown guardian and a foreign tenant's guardian produce failures whose `code` *and* `message` are word-for-word identical (`Guardian {id} not found`, ID-008A), so a reference can never be used to probe a neighbouring school's records. Four tests assert the two messages are equal strings, not merely equal codes.

`TestNoHandlerWritesAGuardian` closes the layer with a structural guard over the handlers module source: the only member ever called on the guardian port is `get_by_id`, and the source contains no `Guardian.register` and no `guardians_table`.

### 2.6 The API: a field on two schemas, zero new permission codes

`backend/app/api/v1/admission.py` wires `SqlAlchemyGuardianRepository(db)` into the validator as a reader and passes `data.guardian_id` through the create command; the response DTO returns it. That is the whole surface. §18.9 authorizes zero new permission codes and zero were added:

- setting the reference is gated by the **existing** admission write permission that already gates writing that row — `test_the_reference_needs_no_new_permission_code` proves a caller with admission permissions and no `guardians.*` anything can set it;
- reading the guardian's name is ACT-26's `GET /guardians/{guardian_id}` under **`students.view`**;
- no `guardians.create`, `guardians.link`, `admissions.guardian` or any other new code exists anywhere in the catalogue.

`test_no_admission_route_writes_a_guardian_row` drives a full admission lifecycle through the API against a raw `guardians` count and asserts it never moves; `test_cancelling_never_deletes_the_guardian` covers the delete direction. `test_the_admission_contract_gained_only_the_id` and `test_no_financial_or_family_field_rides_in_on_the_reference` guard the schema surface itself.

---

## 3. Plan field 11 — the required tests, item by item

> "A reuse test proving a second child attaches to the existing guardian rather than creating a duplicate; a test that historical free-text rows remain readable; tenant isolation. **The reuse test asserts operator-selected reuse** — that linking a second child to a guardian the operator chose creates no second `guardians` row — **not** that the system deduplicated. Add a test that no admission route can create, update or delete a `guardians` row."

### 3.1 The reuse test — and the distinction it is required to preserve

`test_a_second_child_reuses_the_selected_guardian` exists at the **repository**, **application** and **API** layers. Each creates two admission requests carrying the same `guardian_id` and asserts the guardians table still holds exactly **one** row, with `version == 1` — untouched, not upserted.

The assertion is deliberately about the **row count and the version**, not about a matching decision. Nothing in the code compares names or phones and nothing concludes "same person". `test_two_guardians_sharing_a_name_and_phone_stay_distinct` states the negative directly: two guardians with an identical name **and** an identical phone remain two rows with two ids, and an admission request that references the second is referencing the second. `test_search_may_return_several_rows_and_the_operator_picks` covers §18.10 item 1's own words — the search "may legitimately return several rows" — and the frontend suite proves the operator, not the system, resolves it (§4.3).

### 3.2 Historical free-text rows remain readable

Four tests, at three layers:

| Test | Layer |
|---|---|
| `test_a_historical_free_text_row_upgrades_to_null_and_keeps_both_values` | migration, real schema |
| `test_a_legacy_free_text_row_loads_with_a_null_reference` | repository |
| `test_a_legacy_row_survives_a_status_transition` | repository |
| `test_a_historical_free_text_row_stays_readable` | API |

`test_no_backfill_runs_on_read_or_write` adds the guarantee that reading or re-saving such a row does not quietly acquire a reference for it — the §18.10 item 8 backfill is absent not just from the migration but from the runtime.

### 3.3 Tenant isolation

Repository: a referencing request is invisible cross-tenant; each tenant sees only its own references; an unscoped write is still refused (ADR-028 P3). Application: three tests, one of which proves a **tenant-scoped** guardian reader refuses a foreign guardian identically to the validator's own `tenant_id` comparison, so both wirings are safe. API: `test_a_foreign_tenants_guardian_is_a_404`, with the parity message assertion of §2.5.

### 3.4 No admission route creates, updates or deletes a guardian row

Five tests plus two structural scans, listed in §2.4 and §2.6. The two scans matter more than the behavioural ones: they fail if a *future* edit introduces a guardian write into the admission handlers or repository, whether or not any current route exercises it.

---

## 4. Plan field 8 — the frontend

> "Guardian search and reuse in the admission and registration flows. **Reuse is operator-selected** (§18.10 item 1): search may return several rows and the operator picks. No automatic match, no 'same phone ⇒ same guardian' inference."

### 4.1 The write path — `AdmissionForm.tsx`

Mounts ACT-26's `GuardianPicker` and sends `guardian_id: guardian?.id ?? null`. Absent selection sends `null`, never a guess derived from the free-text inputs. `onSelect` touches only the `guardian` state — it never writes `guardianName` or `guardianPhone`, and the two text inputs remain exactly as the operator typed them. The reverse holds too: typing a name and phone that exactly match an existing guardian fires **zero** `/guardians` calls and sends `guardian_id: null`, which the frontend suite asserts by counting fetches.

### 4.2 `allowRegister={false}` — reading §18.10 item 9 as a prohibition

Plan field 7 is explicit: whether a guardian may be *registered* from inside the admission flow "is **not decided**, so this act must not add one; it is buildable without settling that." Mounting ACT-26's picker unchanged would have shipped that undecided capability by accident, since the picker offers registration to any holder of `students.create`.

`GuardianPicker` therefore gained an `allowRegister` prop, defaulting to **`true`** so the Students screens (`StudentForm`, `GuardiansTab`) are byte-unchanged, and the admission flow mounts it `allowRegister={false}`. Its intro line switches from "…and reuse it, or register a new one." to "…and reuse it." Three new picker tests assert every registration affordance disappears even for a user holding `students.create`, that search and reuse still work with zero register calls, and that the default stays on. A frontend test drives an entire admission create and asserts **no non-GET request to `/guardians`** is ever issued.

### 4.3 The operator picks — proved by construction

The frontend suite seeds two guardians with the **same name and the same phone** (`grd-1`, `grd-2`). A search renders **two** buttons, **nothing is pre-selected**, and clicking the second sends `guardian_id: 'grd-2'`. A vocabulary scan asserts the screen never renders "duplicate", "did you mean", "confidence", "merge" or any other wording that would imply a system verdict. Sibling reuse — a second child linked to the first child's guardian — issues **zero** `POST /guardians`.

### 4.4 The read-back — `AdmissionDetail.tsx`

A "Guardian record" item resolves the id through `GET /guardians/{id}` under `students.view` and renders `full_name · phone`. P-06 is honoured: the uuid is **never** shown as a label. Without `students.view` the item degrades to `Linked — name requires students.view` and issues **zero** reads; with no reference it renders an em dash. The free-text pair keeps its own display beside it, so a row where the two disagree shows both.

### 4.5 `RegistrationWizard.tsx` — an explicit non-change

Field 8 names "the admission and registration flows". The registration wizard was inspected and deliberately left alone: it contains zero guardian references and creates a **Student**, not an admission request, so there is no `admission_requests.guardian_id` for it to set. Adding a guardian step there would be guardian capture on the Students path — ACT-26 territory, already delivered through `StudentForm` — not this act's reference. Recorded here as a non-change with its reason rather than left as an unexplained gap.

---

## 5. Plan field 12 — acceptance criteria

| Criterion | Status |
|---|---|
| A returning guardian is **found and reused** | **MET.** Search under `students.view`, operator picks, the reference is stored; a second child attaching to the same guardian creates no second row (§3.1) |
| **No historical value is destroyed** | **MET.** The free-text pair is not altered, dropped, deprecated or renamed; every pre-existing row upgrades to `NULL`; the downgrade destroys nothing either (§2.2, §3.2) |
| Arabic guardian names follow **P-07** if and only if GOV-02 authorizes an entity that can carry them | **MET — and the conditional is now live.** `guardians.full_name_ar` exists (§18.5), so P-07 applies, **including its prohibition**: no transliteration and no auto-fill from `full_name`. ACT-27 adds **no** Arabic guardian column to `admission_requests` — §18.6 leaves that table's guardian columns untouched, and a migration test asserts no such column lands. The Arabic name lives on the guardian row and is authored there |

---

## 6. Plan field 14 — explicit non-goals, each verified absent

| Non-goal | Verified by |
|---|---|
| Sibling discount | No `discount_*` column, field, schema property or UI string. Migration and domain forbidden-name scans; the frontend OD-8 vocabulary scan |
| Family invoice / family total anywhere | No `balance`, no aggregate total on any admission or guardian surface |
| Shared payment allocation (§16.1 option C) | Untouched — `payments.invoice_id` is still a single non-null FK and `payment_allocations` stays on the ADR-035 rejected list |
| Backfilling the reference from the free text (§18.10 item 8) | `test_the_revision_performs_no_data_write`, `test_no_backfill_runs_on_read_or_write`, and the frontend test proving an exact free-text match fires no search |
| Registering a guardian from the admission flow (§18.10 item 9) | `allowRegister={false}` plus the no-non-GET assertion (§4.2) |
| Any guardian write from an admission route (§18.6) | Five behavioural tests and two source scans (§2.4, §2.6, §3.4) |
| `family_id`, `households`, `family_account`, a `Sibling` entity, a sibling count | `test_no_family_household_or_sibling_table_appears`; siblings remain a **query** over `student_guardians` |
| A payer field (OD-8 / §18.7) | No `payer_id`, `is_payer` or `billing_*`; `test_the_scan_would_catch_a_real_payer_column` proves the scan is not vacuous |
| A guardian column on `students` | `test_students_gains_no_guardian_reference_column` — no `parent_id`, no `guardian_id`, no `family_id` |
| A second guardian reference or a relationship column on `admission_requests` | `test_the_column_set_is_exactly_the_ratified_one` |
| A new permission code | §2.6 — zero, per §18.9 |

---

## 7. Plan field 15 — the risks, and what closes each

| Risk | What closes it |
|---|---|
| **Dropping the free-text columns destroys history** | They are retained unchanged, in the migration's upgrade *and* downgrade, and four tests read legacy rows back at three layers (§2.2, §3.2) |
| **Presenting a family total anywhere builds family billing** — contradicted by the field evidence of three separate receipts | Nothing anywhere sums across a guardian's children. The reference is identity-only and no finance surface reads it |
| **Making the reference NOT NULL would move ownership into Admission and contradict ADR-033 R-4** | The column is nullable in the migration, the Core table, the entity, the command, both schemas and the TypeScript interfaces; `test_the_reference_is_nullable` asserts it against the real migrated schema |
| **Letting an admission route upsert a guardian would do the same** | The validator holds a **reader**; the handlers-module scan permits exactly `get_by_id`; five behavioural tests count `guardians` rows across create, update, transition, cancel and delete |
| Adding a uniqueness rule to the reference (an invented dedup policy) | `test_the_reference_is_not_unique_across_requests` — many requests may point at one guardian, by design |

---

## 8. Files touched

### Backend — production (9)

| File | Change |
|---|---|
| `backend/alembic/versions/b8c9d0e1f2a3_act27_admission_guardian_reference.py` | **new** — one nullable column, PG-only FK, no index, no data write |
| `backend/app/infrastructure/persistence/admission/admission_requests_table.py` | `guardian_id` column on the Core table |
| `backend/app/domains/admission/entities/admission_request.py` | `guardian_id` field, accepted by `create()`; events unchanged |
| `backend/app/infrastructure/persistence/admission/admission_request_mapper.py` | read and write verbatim, no derivation either way |
| `backend/app/application/admission/commands.py` | `guardian_id` on the create command |
| `backend/app/application/admission/dtos.py` | `guardian_id` on the DTO — an id, never a composed guardian |
| `backend/app/application/admission/handlers.py` | validator probe 5 + the keyword-only, fail-closed guardian reader |
| `backend/app/schemas/admission.py` | `guardian_id` on `AdmissionRequestCreate` and `AdmissionRequestResponse` |
| `backend/app/api/v1/admission.py` | wires `SqlAlchemyGuardianRepository` as a **reader**; passes the id through |

### Backend — tests (5)

`tests/infrastructure/admission/test_admission_guardian_reference_migration.py` (new, 18) · `tests/domains/admission/test_admission_guardian_reference_domain.py` (new, 30) · `tests/infrastructure/admission/test_admission_guardian_reference_repository.py` (new, 22) · `tests/application/admission/test_admission_guardian_reference_application.py` (new, 31) · `tests/api/business/test_admission_api.py` (+16)

### Frontend (6)

| File | Change |
|---|---|
| `frontend/src/api/client.ts` | `guardian_id?: string \| null` on `AdmissionRequest` and `AdmissionCreatePayload` |
| `frontend/src/components/GuardianPicker.tsx` | `allowRegister` prop, default `true`; conditional intro line |
| `frontend/src/screens/AdmissionForm.tsx` | picker mounted `allowRegister={false}`; sends the id or `null` |
| `frontend/src/screens/AdmissionDetail.tsx` | resolves the id under `students.view`; P-06 respected |
| `frontend/src/screens/AdmissionGuardianReference.test.tsx` | **new**, 18 tests |
| `frontend/src/components/GuardianPicker.test.tsx` | 21 → 24 |

**Not touched, deliberately:** `admission_requests.guardian_name` / `guardian_phone` (§2.2); `students` (no guardian column, ever — §18.6); `student_guardians` (Students BC's table); the permission catalogue (§18.9); `RegistrationWizard.tsx` (§4.5); the two admission events (§2.3); ACT-26's `guardian_repository.py` and `student/queries.py`, which already carried the forward comments this act relies on.

---

## 9. What ACT-27 leaves undecided

The act discharges §18.6's reference column and nothing further. All nine items of **ADR-037 §18.10** remain open, and three of them bound this act directly:

- **Item 1 — deduplication and merging.** Search returns rows; the operator decides. No normalisation, no fuzzy matching, no ranking, no "same person" verdict, no merge. Two guardians may share a name and a phone and stay two guardians.
- **Item 8 — backfilling `guardians`** (and, by extension, backfilling this reference from the free-text pair). Withheld, because any backfill embeds item 1's rule. Every historical row carries `NULL`.
- **Item 9 — whether a guardian may be registered from inside the admission flow.** Undecided, therefore **not built**: `allowRegister={false}`. Should it later be ruled *permitted*, the change is one prop; should it be ruled *forbidden*, nothing needs undoing.

Also still open: item 2 (guardian deletion — which is why the FK carries no `ondelete`), item 3 (whether a student *must* have a guardian), item 4 (primary/emergency contact), item 5 (guardian-as-payer), item 6 (family billing and the sibling discount), item 7 (a parent portal). **Family grouping itself stays forbidden** — no `household`, `family_account`, `family_id` or `Sibling` entity; siblings are a query over `student_guardians`.

Beyond §18.10: §18.7 discharges **§16.2 blocker 1 only**. Blockers 2, 3 and 4 stand, and family billing, the sibling discount and the payer model remain blocked behind **GOV-10**. **ADR-033 R-4 is unamended** — Admission holds a reference, never an entity, a copy or a snapshot.

Phase 8 is now complete: ACT-26 (item 36) and ACT-27 (item 37) both shipped.

Next in the §1234 execution order: items **38–40**, blocked behind **GOV-04 / GOV-05 / GOV-10**; then **ACT-20**, blocked on the demand threshold; then **ACT-15** and **ACT-16** last.

