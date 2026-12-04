# GROUP PRICING GOVERNANCE DECISION REGISTER — REVISION 1.6

**Project:** EduNova ERP
**Workstream:** Group Pricing Governance
**Document Type:** Governance Decision Register
**Version:** 1.6 (governance decision consolidation of Revision 1.5)
**Source document:** `GROUP_PRICING_GOVERNANCE_DECISION_REGISTER_REVISION_1.5.md`
**Status:** PARTIALLY APPROVED — PD-8 CLOSED (GOVERNANCE); C6 APPROVED (LIMITED SCOPE); ALL OTHER ITEMS PROPOSED — NOT RATIFIED
**Baseline:** Revisions 15, 15.1, 15.2, the Revision 1.0 review report, Revision 1.1, Revision 1.2, Revision 1.3, Revision 1.4, and Revision 1.5
**Overall Readiness:** C — NOT READY
**Implementation Authorization:** NOT AUTHORIZED

> **ALL NEW OR CHANGED NORMATIVE STATEMENTS IN THIS DOCUMENT ARE `PROPOSED — NOT RATIFIED`, EXCEPT THE PROJECT OWNER APPROVALS RECORDED IN PO-01, PO-02, PO-07, PO-08, THE PD-8 ONE-ACTIVE RECONCILIATION, AND C6.**
> This register does not exercise authority on behalf of the Project Owner, the Architecture Board, or Migration Governance. PD-8 is `CLOSED — GOVERNANCE` only. That closure does not approve technical design, database schema, migration strategy or content, runtime behavior, or implementation.

---

## 1. Document Control and Status

| Field | Value |
|---|---|
| Document | Group Pricing Governance Decision Register — Revision 1.6 |
| Supersedes | Group Pricing Governance Decision Register — Revision 1.5 |
| Source document | `GROUP_PRICING_GOVERNANCE_DECISION_REGISTER_REVISION_1.5.md` (preserved unchanged) |
| Correction basis | Governance decision consolidation: record the Project Owner's explicit approval of PO-01 (Option A), PO-02 (all seven rules), PO-07 (PO-DIR-1), PO-08 (PO-DIR-2), and the one-ACTIVE reconciliation; record **PD-8 — CLOSED (GOVERNANCE)** |
| Baseline documents | Revision 15, Revision 15.1, Revision 15.2, Revision 1.0 review report, Revision 1.1, Revision 1.2, Revision 1.3, Revision 1.4, Revision 1.5 |
| Authority exercised by this document | None; records Project Owner approvals already given |
| Consolidated decisions recorded as closed | 1 (PD-8) |
| Implementation authorizations granted | 0 |
| Overall readiness | **C — NOT READY** |
| Implementation | **NOT AUTHORIZED** |

**Revision 1.6 governance decision consolidation**

| Entry | Decisions consolidated | Status | Recorded in |
|---|---|---|---|
| PD-8 governance closure | PO-01 RETIRED semantic definition (Option A); PO-02 effective-date and timezone semantics (all seven rules); PO-07 PO-DIR-1; PO-08 PO-DIR-2; one-ACTIVE reconciliation | **CLOSED — GOVERNANCE** | §5, §9, §13 |

**Revision 1.5 correction/decision traceability (historical, preserved)**

| Entry | Theme | Status | Recorded in |
|---|---|---|---|
| C6 | Project Owner approval of Option A — Idempotent No-op for already-`UNRECORDED` enumerated legacy FinancialContract records; limited to the eligibility/no-op question | `APPROVED — PROJECT OWNER (LIMITED SCOPE)` | §5 (PO-06) |

**Revision 1.4 corrections (historical, preserved for traceability)**

| Correction | Theme | Corrected in |
|---|---|---|
| C5 | Clarify the preconditions (eligibility and verification conditions) for the PO-06 legacy provenance-classification operation; distinguish preconditions from postconditions; identify the already-`UNRECORDED` case as requiring explicit governance clarification. | §5 (PO-06) |

**Revision 1.3 corrections (historical, preserved for traceability)**

| Correction | Theme | Corrected in |
|---|---|---|
| C4 | Define the permitted provenance-classification postconditions for every enumerated legacy FinancialContract ID: `price_source = UNRECORDED`; `source_group_price_id`, `original_group_amount`, and `override_reason` remain NULL; no other field modified; auditable and idempotent; zero-row rerun; mismatches are integrity failures | §5 (PO-06) |

**Revision 1.2 corrections (historical, preserved for traceability)**

| Correction | Theme | Corrected in |
|---|---|---|
| C1 | Separate PD-5 execution evidence (production row count + enumerated/approved IDs) from PD-9 S3 attestation evidence (writer inventory + Project Owner attestation) | §5 (PO-05, PO-06), §9, §11, §12 |
| C2 | Clarify that PD-5 classification is provenance-metadata-only and is not historical reconstruction, financial backfill, pricing reconstruction, or general backfill | §5 (PO-06) |
| C3 | Clarify that the S4 invariant is a controlled classification/validation responsibility, not an assumed database constraint; no technical mechanism is approved | §5 (PO-05), §8 |

**Revision 1.1 corrections (historical, preserved for traceability)**

| Correction | Theme | Corrected in |
|---|---|---|
| F1 | Restore settled Group Pricing decisions (PD-2 through PD-9) | §3, §4 |
| F2 | Replace circular dependencies with a component model | §9, §10 |
| F3 | Restore all fourteen PD-5 boundaries | §5 (PO-06) |
| F4 | Resolve PD-9 vocabulary vs legacy-classification dependency; align sequence | §9, §10 |
| F5 | Split PO-05 Project Owner requirement from Technical Design Governance details | §5 (PO-05), §8 |
| F6 | Restore the four provenance scenarios | §5 (PO-03) |
| M1 | F-01 neutrality | §6 (AB-01) |
| M2 | Correct decision ownership of attestation evidence and migration recovery testing | §5 (PO-05), §7 (MG-01), §8 |
| M3 | Remove the unverified Book Sales decision count | §3 |
| PD-9 closure | Separate ratification, transition-strategy approval, technical design, and implementation | §11, §13 |

---

## 2. Executive Summary

Revision 1.6 consolidates Project Owner governance decisions concerning PD-8. It is a documentation-only update. It does not modify any ADR, schema, code, migration, test, or database record, and it does not authorize implementation.

**PD-8 — CLOSED (GOVERNANCE).** The Project Owner has explicitly approved the five components below, and PD-8 is recorded as closed at the governance level.

**PO-01 — RETIRED semantic definition: Option A (Operational meaning).** `APPROVED — PROJECT OWNER`

`RETIRED` means that a Group Price no longer occupies the Group's single `ACTIVE` operational slot. It does not necessarily mean that the price has ceased to be temporally effective. When future replacement B is created, A transitions to `RETIRED`; B becomes the single `ACTIVE` price; A remains resolver-eligible until B's effective date; a future price superseded before its effective date becomes `SUPERSEDED`; the one-ACTIVE-per-Tenant-and-Group constraint and the approved resolver model are preserved. `RETIRED` is not equivalent to `SUPERSEDED`.

**PO-02 — Effective-date and timezone business semantics: all seven rules.** `APPROVED — PROJECT OWNER`

The stored Tenant timezone is authoritative; `Africa/Algiers` is not mandatory for every Tenant; `effective_from` is inclusive from the beginning of the local calendar date; same-day replacement is prohibited; there is no priority rule for a prohibited same-date competing state; duplicate `effective_from` per Tenant and Group is prohibited; historical resolution uses the Tenant timezone in effect at the historical time. Technical implementation details remain unresolved in §8.

**PO-07 — PO-DIR-1.** `APPROVED — PROJECT OWNER`

No retirement without replacement; retirement and replacement constitute one atomic business operation; no temporal coverage gap; PD-2 `OPEN_ENDED` remains in force; no `effective_to` field is introduced.

**PO-08 — PO-DIR-2.** `APPROVED — PROJECT OWNER`

A future-dated price superseded before its effective date becomes terminal `SUPERSEDED`; it cannot return to `ACTIVE` or `RETIRED`; it is permanently excluded from resolver eligibility; the preceding eligible price continues to govern until the valid replacement's effective date; previously created FinancialContracts are not retroactively changed.

**One-ACTIVE reconciliation.** `APPROVED — PROJECT OWNER`

Exactly one Group Price per Tenant and Group occupies `ACTIVE`; creating B moves A to `RETIRED` and makes B `ACTIVE`; A remains temporally eligible until B's inclusive `effective_from`; B is not resolved before that date; a superseded future price becomes terminal `SUPERSEDED`; resolver eligibility follows the approved effective-date rules and considers `ACTIVE` and `RETIRED` while excluding `SUPERSEDED`; temporal coverage remains continuous; PD-2 `OPEN_ENDED` and the no-`effective_to` rule remain unchanged.

**Scope of PD-8 governance closure.** PD-8 governance closure does **not** mean that technical design is approved, database schema is approved, migration strategy or migration content is approved, implementation is authorized, runtime behavior is verified, or any code, database, or migration change has been performed.

**Outstanding limitations.** PD-5 remains only partially approved within C6's limited scope and is not fully ratified. PD-9 remains not ratified and not closed. PD-7 remains not ratified. F-01 remains not ratified. Production evidence requirements remain unchanged. Overall readiness remains **C — NOT READY**. Implementation remains **NOT AUTHORIZED**.

**Revision 1.5 content preserved.** The C6 limited approval and the earlier correction history remain in force. The fourteen PD-5 boundaries and four PO-03 provenance scenarios are unchanged.

**Summary counts (method in §11):** 11 register items; 7 consolidated governance decision labels; 10 prerequisite-free ratification items; 1 conditionally dependent ratification item; 2 evidence-dependent execution items; 1 closed consolidated decision (PD-8); 0 implementation-authorized. PO-07 and PO-08 are both PD-8 constituents and separately mapped PO-DIR-1/PO-DIR-2 labels; the closed-decision count avoids double-counting them, as explained in §11.

**Verdict:** C — NOT READY. Implementation NOT AUTHORIZED.

---

## 3. Immutable Governance Baseline

The following decisions and boundaries are preserved and are not reopened by this register. `PROPOSED — NOT RATIFIED` applies only to the register items that remain proposed, not to these settled entries.

| Reference | Existing decision / boundary | Status |
|---|---|---|
| ADR-035 | Approved architectural decision | APPROVED / FROZEN |
| ADR-040 | Approved architectural decision | APPROVED / FROZEN |
| ADR-044 | Group owns operational pricing | APPROVED |
| ADR-045 | Must not be modified | PRESERVED |
| ADR-046 | Enrollment owns Lesson Entitlement lifecycle | APPROVED |
| ADR-047 | Group session inputs; no universal price-to-lesson formula | APPROVED |
| Study Dues Integration Contract Governance | Integration contract governance | APPROVED |
| Finance V1 | FinancialContract → Invoice → Payment (+ Refund) | CLOSED |
| Book Sales | — | HOLD / NOT AUTHORIZED |
| Historical contract backfill | Not permitted | NOT AUTHORIZED |
| Automatic FinancialContract creation | Not permitted | NOT AUTHORIZED |
| F-01 | Group → Finance integration boundary | Architecture Board decision |
| PD-7 | Migration dependency and execution strategy | Migration Governance decision |
| PO-DIR-1 / PO-DIR-2 | Project Owner directions | APPROVED — PROJECT OWNER (constituents of PD-8) |
| PD-2 | OPEN_ENDED; no `effective_to` | SETTLED / UNCHANGED |
| Implementation | No implementation authorization | NOT AUTHORIZED |

**Ownership boundaries**

- **Group:** operational pricing.
- **Enrollment:** Study Contract and Lesson Entitlement ownership.
- **Finance:** monetary truth and financial records.
- **Architecture Board:** cross-domain integration boundary decisions.
- **Migration Governance:** migration strategy and execution governance.

Group Pricing must not become an alternative owner of financial truth.

**Book Sales note (M3):** Revision 1.0 stated a count of unresolved Book Sales decisions. No verified source for that count is available in the baseline material. This revision states only **HOLD / NOT AUTHORIZED** and does not infer or invent a number.

---

## 4. Preserved Group Pricing Decisions

The following settled decisions are part of the immutable baseline. They are included explicitly so that no settled decision is silently omitted (F1).

| ID | Decision | Status |
|---|---|---|
| **PD-2** | OPEN_ENDED; a price persists until superseded; no `effective_to` | SETTLED — UNCHANGED |
| **PD-3** | GROUP scope; one price per Group, not per subject or level | SETTLED — UNCHANGED |
| **PD-4** | `override_reason` required only when overriding an existing Group price | SETTLED — UNCHANGED |
| **PD-5** | No historical contract backfill; classification boundaries preserved in PO-06 | SETTLED; partial clarification approved (C6: already-`UNRECORDED` no-op only); NOT FULLY RATIFIED |
| **PD-6** | Session-count semantics deferred | SETTLED AS DEFERRED |
| **PD-7** | Migration dependency strategy | OPEN — NOT RATIFIED |
| **PD-8** | Future-price replacement lifecycle | **CLOSED — GOVERNANCE** |
| **PD-9** | Provenance and writer transition | OPEN — NOT RATIFIED |

`PROPOSED — NOT RATIFIED` applies to any remaining proposed change to these entries. PD-8 is closed only at the governance level; PD-5, PD-7, and PD-9 remain open as stated.

---

## 5. Project Owner Decision Register

PO-01, PO-02, PO-07, and PO-08 are `APPROVED — PROJECT OWNER`. The C6 clarification in PO-06 is `APPROVED — PROJECT OWNER (LIMITED SCOPE)`. All other items remain `PROPOSED — NOT RATIFIED`.

### PO-01 — PD-8: RETIRED Semantic Definition

**Authority:** Project Owner
**Priority:** Critical
**Status:** APPROVED — PROJECT OWNER
**Constitutes:** PD-8 component
**Approval date:** Project Owner approval recorded in conversation on 2026-11-18.

**Approved option:** Option A — Operational meaning.

**Approved meaning.** `RETIRED` means that a Group Price no longer occupies the Group's single `ACTIVE` operational slot. It does not necessarily mean that the price has ceased to be temporally effective.

**Approved consequences.** `APPROVED — PROJECT OWNER`

1. When a future replacement B is created, the preceding price A transitions to `RETIRED`.
2. B becomes the single `ACTIVE` price.
3. A remains resolver-eligible until B's effective date.
4. A future price superseded before its effective date becomes `SUPERSEDED`.
5. The one-ACTIVE-per-Tenant-and-Group constraint and the approved resolver model are preserved.

**Not selected — historical alternative.** Option B — Temporal meaning (RETIRED means the price has ceased to be temporally effective). It was not selected.

`RETIRED` is not equivalent to `SUPERSEDED`.

---

### PO-02 — PD-8: Effective-Date and Timezone Business Semantics

**Authority:** Project Owner
**Priority:** Critical
**Status:** APPROVED — PROJECT OWNER
**Constitutes:** PD-8 component
**Approval date:** Project Owner approval recorded in conversation on 2026-11-18.

**Approved rules (all seven).** `APPROVED — PROJECT OWNER`

1. The stored Tenant timezone is authoritative for interpreting Group Price effective dates.
2. `Africa/Algiers` is not a mandatory timezone for every Tenant. It may remain the current application default, but it is not a universal Group Pricing business rule.
3. `effective_from` is inclusive and takes effect from the beginning of the specified local calendar date.
4. Same-day replacement for the same Tenant and Group is not permitted.
5. There is no priority rule for competing prices on the same effective date because that competing state is prohibited.
6. Duplicate `effective_from` values for the same Tenant and Group are prohibited.
7. Historical resolution must use the Tenant timezone that was in effect at the historical time being interpreted, rather than blindly using the current timezone.

**Boundary.** The approved business semantics are distinct from unresolved technical implementation details. No timezone-history storage mechanism or technical architecture is approved or invented here; those remain Technical Design Governance work items (§8).

---

### PO-03 — PD-9: Provenance Vocabulary for New and Legacy Contracts

**Authority:** Project Owner
**Priority:** Critical
**Status:** OWNER DECISION REQUIRED
**Constitutes:** PD-9 component

**Proposed four-scenario structure (F6).** `PROPOSED — NOT RATIFIED`

| # | Scenario | `price_source` | `source_group_price_id` | `original_group_amount` | `override_reason` |
|---|---|---|---|---|---|
| 1 | Existing Group price unchanged | `GROUP` | populated | populated | NULL |
| 2 | Existing Group price overridden | `MANUAL` | populated | populated | **Required** |
| 3 | No Group price exists | `MANUAL` | NULL | NULL | NULL |
| 4 | Enumerated legacy contract classified under PD-5 | `UNRECORDED` | NULL | NULL | NULL |

**Rules.** `PROPOSED — NOT RATIFIED`

- `MANUAL` does not necessarily mean override.
- `override_reason` is required only when an existing Group price is overridden (PD-4).
- `UNRECORDED` is not a valid provenance value for newly created contracts through the approved creation path.
- The approved creation path must reject omitted provenance according to the applicable transition stage, and must reject explicit `UNRECORDED` on new contract creation.

**Enforcement limitation.** `NOT NULL` prevents omission but does not establish writer identity and does not reject an explicitly supplied `UNRECORDED`. Without a separately authorized database-level control, the restriction is enforced by the approved application path, not as a universal database invariant.

**Decision:** NOT RATIFIED.

---

### PO-04 — PD-9: No-Server-Default Requirement

**Authority:** Project Owner
**Priority:** High
**Status:** OWNER DECISION REQUIRED
**Constitutes:** PD-9 component

**Proposed interpretation.** `PROPOSED — NOT RATIFIED`

- The no-server-default requirement remains in force.
- Option A (temporary default followed by removal) is excluded under the current wording.
- Option B (permanent default) is incompatible with the requirement.
- Option A may be reconsidered only through an explicit Project Owner exception that revises the requirement and defines contamination controls, including the default value, the window, the guarantee that no writer can insert during the window, the verification of removal, and the treatment of any row that acquired the default.

No transition mechanism is selected by this item.

**Decision:** NOT RATIFIED.

---

### PO-05 — PD-9: Fail-Closed Business Requirement

**Authority:** Project Owner
**Priority:** Critical
**Status:** OWNER DECISION REQUIRED
**Constitutes:** PD-9 component

> **F5 correction:** this record contains the Project Owner business requirement only. Implementation location, API/error mapping, and technical verification are Technical Design Governance work items in §8.

**Proposed business requirement.** `PROPOSED — NOT RATIFIED`

| Stage | Schema | Omission behavior | Explicit `UNRECORDED` |
|---|---|---|---|
| S1 Expand | Nullable, no default | Permitted during expansion | No authoritative rejection point yet |
| S2 Mixed-version | Nullable | Approved application path rejects | Approved application path rejects |
| S3 Drained / attested | Nullable | Application rejects | Application rejects |
| S4 Legacy classification | Nullable | NULL outside the enumerated legacy set is an integrity failure | Only enumerated legacy IDs may carry it |
| S5 Final NOT NULL | NOT NULL, no default | Database rejects omission | Approved application path continues to reject |

**Additional business constraints.** `PROPOSED — NOT RATIFIED`

- `NOT NULL` does not prove writer identity.
- `NOT NULL` does not prevent an unapproved writer from explicitly supplying `UNRECORDED`.
- No trigger or cutover marker is authorized by this proposal.
- Rollback after S5 may require relaxing `NOT NULL` first or accepting a Finance write outage.

**S4 enforcement responsibility (C3).** `PROPOSED — NOT RATIFIED`

- **Business invariant:** only enumerated legacy IDs may carry `UNRECORDED`; a NULL outside the enumerated set is an integrity failure.
- **Enforcement mechanism:** at S4 this is a **controlled classification and validation responsibility**, not an assumed database constraint. No trigger, cutover marker, database constraint, or other technical mechanism is approved by this record.
- The technical implementation of the S4 validation remains an unresolved Technical Design Governance work item (§8).

**Operational evidence obligation (M2, C1).** `PROPOSED — NOT RATIFIED`

For the PD-9 S3 transition, the Project Owner is responsible for:

- A complete writer inventory.
- The Project Owner attestation that no old writer remains active.

These are not Technical Design Governance decisions. Technical Design Governance may define the verification method, but it does not determine whether the evidence is sufficient. Writer inventory and attestation evidence are PD-9 evidence; they are not PD-5 classification execution evidence.

**Decision:** NOT RATIFIED.

---

### PO-06 — PD-5: Legacy Contract Classification Boundary

**Authority:** Project Owner
**Priority:** Critical
**Status:** PARTIALLY APPROVED — LIMITED SCOPE (C6); REMAINDER OWNER DECISION REQUIRED
**Constitutes:** PD-5

**Proposed fourteen boundaries (F3).** `PROPOSED — NOT RATIFIED`

1. Only records whose `FinancialContract.id` values are explicitly enumerated in the ratification record are eligible.
2. Eligibility is not determined by `created_at`, any other date predicate, or any inferred writer version.
3. The operation may populate provenance classification only.
4. No amount, currency, discount, registration fee, status, date, invoice, payment, balance, or relationship may change.
5. No Group Price source may be inferred.
6. No `source_group_price_id` may be fabricated.
7. No `original_group_amount` may be fabricated.
8. No `override_reason` may be fabricated.
9. `UNRECORDED` means "provenance was not captured", not "manual price".
10. `UNRECORDED` must not be used as a default for new FinancialContracts. (Cross-reference: PO-03 and PO-04.)
11. New FinancialContracts must receive a valid provenance value from the approved creation contract. (Cross-reference: PO-03.)
12. Reporting must not aggregate `UNRECORDED` as `GROUP` or `MANUAL`.
13. Corrections to an `UNRECORDED` classification require a separately governed process.
14. The classification operation must be auditable and idempotent; a rerun must affect zero rows.

**Permitted provenance-classification postconditions (C4).** `PROPOSED — NOT RATIFIED`

For every enumerated legacy FinancialContract ID, the classification operation may set:

- `price_source = UNRECORDED`

It must preserve the following values as NULL:

- `source_group_price_id = NULL`
- `original_group_amount = NULL`
- `override_reason = NULL`

1. These are required postconditions for every eligible record after classification.
2. No other FinancialContract field may be modified.
3. The operation must remain auditable and idempotent.
4. A rerun must affect zero rows.
5. Any record that does not satisfy the expected preconditions or postconditions must be treated as an integrity failure and must not be silently corrected.
6. This clarification does not authorize historical reconstruction, financial backfill, pricing reconstruction, or changes to financial facts or relationships.

**C4 — Preconditions and Postconditions for Permitted Provenance Classification.** `PROPOSED — NOT RATIFIED`

*Correction identifier: C5. This subsection expands the C4 postconditions above; it does not replace or weaken them.*

**Proposed preconditions.** For a record to be eligible for classification:

1. The `FinancialContract` record exists.
2. Its ID is explicitly included in the formally approved and enumerated PD-5 classification list.
3. Before classification, `price_source` must be NULL, unless the governance decision explicitly defines a separately approved idempotent handling rule for an already-`UNRECORDED` record. (The exception in this precondition is defined by the Project Owner clarification below.)
4. Before classification, all three fields must be NULL:
   - `source_group_price_id`
   - `original_group_amount`
   - `override_reason`
5. If any precondition fails, the record must be treated as an integrity failure. It must not be silently corrected, overwritten, inferred, or automatically normalized.

**Postconditions retained (C4).** The postconditions in the preceding subsection remain in force without weakening or change:

- `price_source = UNRECORDED`.
- `source_group_price_id = NULL`.
- `original_group_amount = NULL`.
- `override_reason = NULL`.
- No other FinancialContract field may be modified.
- The operation must be auditable.
- The operation must be idempotent.
- A successful rerun must affect zero rows.
- Any failed precondition or postcondition is an integrity failure and must not be silently corrected.

**Preconditions versus postconditions.**

- **Preconditions** determine whether a record is **eligible** to be classified.
- **Postconditions** determine whether the classification operation **completed correctly**.
- **Idempotency** does not authorize overwriting an existing conflicting classification.

**Already-`UNRECORDED` records — Project Owner clarification (C6).** `APPROVED — PROJECT OWNER (LIMITED SCOPE)`

**Approval.** The Project Owner has explicitly approved **Option A — Idempotent No-op** for already-`UNRECORDED` enumerated legacy FinancialContract records.

**Approval date.** To be recorded by the Project Owner. This revision was prepared on 2026-11-18; that preparation date is not asserted as the approval date.

**Scope.** This approval applies only to the already-`UNRECORDED` eligibility/no-op ambiguity recorded as unresolved in Revision 1.4. It does not ratify PD-5 as a whole, does not ratify PD-9, and does not authorize implementation.

For a FinancialContract record whose ID is explicitly included in the formally approved and enumerated PD-5 classification list:

| State | `price_source` | `source_group_price_id` | `original_group_amount` | `override_reason` | Required outcome |
|---|---|---|---|---|---|
| **Eligible for initial classification** | NULL | NULL | NULL | NULL | Eligible for the permitted classification operation |
| **Already correctly classified — idempotent no-op** | `UNRECORDED` | NULL | NULL | NULL | Successful no-op; no database update; no field change; zero rows changed for that record; not an integrity failure |
| **Integrity failure** | Any other non-NULL value | Any non-NULL value | Any non-NULL value | Any non-NULL value | Integrity failure; no silent correction, overwrite, inference, fabrication, or normalization |

1. **Eligible for initial classification:** `price_source IS NULL` and all three provenance fields are NULL.
2. **Already correctly classified — idempotent no-op:** `price_source = UNRECORDED` and all three provenance fields remain NULL. Do not update the record. Do not change any field. Report zero rows changed for that record. Do not treat this valid state as an integrity failure.
3. **Integrity failure:** `price_source` contains any other non-NULL value, or any of the three provenance fields is non-NULL. A record not included in the approved enumeration is not eligible; a missing record is an integrity failure. Never silently correct, overwrite, infer, fabricate, or normalize conflicting values.

**Idempotency.** Idempotency means both:

1. Re-running the operation against a correctly classified record succeeds as a no-op.
2. A rerun changes zero rows.

**Preserved constraint.** No other FinancialContract field may be modified. This approval does not approve a database constraint, trigger, cutover marker, or other technical enforcement mechanism.

**PD-5 classification versus historical backfill — boundary clarification (C2).** `PROPOSED — NOT RATIFIED`

- `Historical contract backfill = NOT AUTHORIZED` remains in force.
- The proposed PD-5 operation is limited to **provenance metadata classification** for explicitly enumerated legacy FinancialContract IDs.
- It must not be interpreted as, and does not authorize:
  1. FinancialContract historical reconstruction.
  2. Financial amount or currency backfill.
  3. Historical pricing reconstruction.
  4. Modification of financial facts or relationships.
  5. Permission for general historical backfill.
- The fourteen boundaries above remain in force exactly in substance and are not weakened by this clarification.

**PD-5 execution evidence (C1).** `UNVERIFIED`

- Production FinancialContract row count.
- Explicitly enumerated and approved FinancialContract IDs.

The five contracts observed in the local development database are not evidence of the production population. Writer inventory and attestation evidence are **not** PD-5 execution evidence; they belong to PD-9 / PO-05.

**Decision:** PARTIALLY APPROVED — LIMITED SCOPE (C6). All other PO-06 elements remain NOT RATIFIED.

---

### PO-07 — PO-DIR-1: Replacement and Retirement Direction

**Authority:** Project Owner
**Priority:** High
**Status:** APPROVED — PROJECT OWNER
**Constitutes:** PD-8 component / separate direction
**Approval date:** Project Owner approval recorded in conversation on 2026-11-18.

**Approved decision.** `APPROVED — PROJECT OWNER`

1. A Group Price may not be retired without a replacement.
2. Retirement of the preceding price and creation/activation of its replacement must constitute one atomic business operation.
3. No temporal coverage gap may exist between the preceding price and its replacement.
4. PD-2 `OPEN_ENDED` remains in force.
5. No `effective_to` field is introduced.

**Boundary.** The preceding price remains eligible until the replacement's inclusive effective date. This is a governance requirement, not an approved technical transaction design.

---

### PO-08 — PO-DIR-2: Superseding a Future Price

**Authority:** Project Owner
**Priority:** High
**Status:** APPROVED — PROJECT OWNER
**Constitutes:** PD-8 component / separate direction
**Approval date:** Project Owner approval recorded in conversation on 2026-11-18.

**Approved decision.** `APPROVED — PROJECT OWNER`

1. A future-dated Group Price superseded before its effective date becomes `SUPERSEDED`.
2. `SUPERSEDED` is terminal.
3. A `SUPERSEDED` price cannot return to `ACTIVE` or `RETIRED`.
4. It is permanently excluded from resolver eligibility.
5. The preceding eligible price continues to govern until the effective date of the valid replacement.
6. Previously created FinancialContracts are not retroactively changed.

**Boundary.** No technical mechanism for enforcing terminal status is approved or invented here.

---

### PD-8 — Approved One-ACTIVE Reconciliation

**Authority:** Project Owner
**Status:** APPROVED — PROJECT OWNER
**Constitutes:** PD-8 consolidation
**Approval date:** Project Owner approval recorded in conversation on 2026-11-18.

**Approved consolidation.** `APPROVED — PROJECT OWNER`

- Exactly one Group Price per Tenant and Group may occupy the `ACTIVE` operational state.
- When a valid future replacement B is created, preceding price A transitions to `RETIRED`, and B becomes `ACTIVE`.
- A remains temporally eligible until B's `effective_from`.
- B must not be selected by the resolver before its effective date.
- At and after B's inclusive effective date, B becomes the resolver-selected price, assuming no later valid replacement.
- A future price superseded before its effective date transitions to terminal `SUPERSEDED` and is permanently excluded from resolver eligibility.
- Resolver eligibility is based on the approved effective-date rules, not merely the operational status.
- The resolver considers eligible `ACTIVE` and `RETIRED` records and excludes `SUPERSEDED` records.
- The temporal coverage must remain continuous.
- PD-2 `OPEN_ENDED` remains unchanged.
- No `effective_to` is introduced.

**Illustrative example (not a new governance decision).** A is effective from 2026-01-01 and is `ACTIVE`. B is created with `effective_from = 2026-03-01`; A becomes `RETIRED`, B becomes `ACTIVE`. The resolver selects A for dates before 2026-03-01 and B from 2026-03-01 onward (assuming no later valid replacement). If C is created before 2026-03-01 with a later effective date, B becomes terminal `SUPERSEDED` and is never selected; A continues to govern until C's inclusive effective date. This example is illustrative only.

---

### PO-09 — PD-9: Transition Strategy Selection

**Authority:** Project Owner
**Priority:** Critical
**Status:** OWNER DECISION REQUIRED
**Constitutes:** PD-9 component

**Issue.** PD-9 requires a selection among the transition strategies established in Revision 15 (Option A temporary default, Option B permanent default, Option C nullable column, Option D expand/contract with attested drain and enumerated classification, Option E trigger or DB-controlled cutover marker). None is selected by this register.

**Proposed constraints on the selection.** `PROPOSED — NOT RATIFIED`

- The selection must satisfy PO-04 (no server default unless an exception is ratified).
- The selection must satisfy PO-05 (fail-closed business requirement) and its stage semantics.
- Option A is conditionally dependent on PO-04 being amended.
- Option D remains attestation-based and does not prove writer identity.
- Option E requires a separate Project Owner decision authorizing a trigger or cutover marker; it is not an existing project precedent.
- No option is approved by this register.

**Decision:** NOT RATIFIED. No option selected.

---

## 6. Architecture Board Decision Register

### AB-01 — F-01: Group-to-Finance Integration Boundary

**Authority:** Architecture Board
**Priority:** Critical
**Status:** ARCHITECTURE BOARD DECISION REQUIRED

The Group Pricing integration with Finance remains unresolved. The alternatives below are presented neutrally (M1); no option is characterized as necessarily preserving or violating a boundary. `PROPOSED — NOT RATIFIED`

| Option | Description | Governance consideration |
|---|---|---|
| A | Group-side adapter using a Finance port | May preserve the Finance boundary if an explicit integration contract is ratified; the Architecture Board must evaluate this |
| B | Finance directly reads Group data | Requires explicit evaluation of bounded-context ownership and dependency direction |
| C | Client supplies the amount | Requires a trusted and governed amount source |
| D | Manual operator entry | Human-entered value; does not independently verify the Group price |

F-01 does not block existing authorized Finance V1 operations. It is a prerequisite for a new Group-to-Finance integration.

**Decision:** NOT RATIFIED.

---

## 7. Migration Governance Decision Register

### MG-01 — PD-7: Migration Dependency and Execution Strategy

**Authority:** Migration Governance
**Priority:** Critical
**Status:** MIGRATION GOVERNANCE DECISION REQUIRED

**Known technical baseline from the inspected local environment (historical observation, not re-verified in Revision 1.6).** `REPORTED`

- 48 migration files.
- One Alembic head: `x1y2z3a4b5c6`.
- Inspected development database revision: `v5e6f7a8b9c0`.
- Exact pending revisions relative to that revision: `w1a2b3c4d5e6` and `x1y2z3a4b5c6`.
- `transaction_per_migration` is not configured as enabled; the Alembic default (`False`) applies.
- Two historical migrations use `autocommit_block` (`a1b2c3d4e5f7` and `d3e8b5f1a902`).
- Whole-chain atomicity must not be assumed.
- The deployment runbook records a stale head (`a98ef970128f`) and an inaccurate "transactional per revision" statement; both are documentation defects relevant to migration governance.

**Proposed governance decisions.** `PROPOSED — NOT RATIFIED`

1. Migration dependency ordering.
2. Revision-by-revision execution safeguards.
3. Backup and recovery requirements.
4. Pre-migration and post-migration verification.
5. Failure recovery and rollback procedures.
6. Interaction with the PD-8 lifecycle schema.
7. Interaction with PD-9 provenance transition stages.
8. Production execution authorization and evidence.
9. Migration recovery test strategy (M2 — owned by Migration Governance, not Technical Design Governance).

**Dependency.** PD-8 governance closure supplies approved lifecycle semantics for migration content. PD-9 remains unresolved and continues to constrain provenance-related migration content. PD-7 sequencing governance may be reviewed independently; migration content depends on PD-8 and PD-9.

**Decision:** NOT RATIFIED.

---

## 8. Technical Design Governance Work Items

These are implementation design questions, not independent governance decisions. They are `PROPOSED — NOT RATIFIED` as work items, and they do not authorize implementation.

**PD-8 note.** PD-8 governance closure (PO-01, PO-02, PO-07, PO-08, one-ACTIVE reconciliation) supplies approved business requirements for items 1–5 below. The technical design work items remain **NOT APPROVED** and unresolved. Approval of a business rule does not complete its technical design item.

1. Tenant timezone read source.
2. Computation of tenant-local "today".
3. Duplicate `effective_from` enforcement mechanism.
4. Deterministic resolver behavior.
5. Midnight boundary behavior and testing.
6. Application-level validation and error mapping, including rejection of `UNRECORDED` at the approved creation path (F5 — technical detail of PO-05).
7. Constraint-specific database conflict handling.
8. SQLAlchemy transaction rollback behavior after integrity errors.
9. Actual ORM and SQLite schema parity.
10. Runtime verification of PostgreSQL constraint diagnostics.
11. Technical verification method for the PO-05 attestation evidence (F5) — the sufficiency of the evidence remains a Project Owner obligation.
12. Technical verification method for the PO-06 classification audit and idempotency assertions, including the S4 controlled classification/validation mechanism (C3 — unresolved; no database constraint, trigger, or cutover marker is approved).

**Ownership corrections (M2):**

- **Writer inventory and attestation evidence** are Project Owner operational evidence obligations under PD-9 / PO-05, not Technical Design Governance decisions.
- **Migration recovery test strategy** belongs to PD-7 / MG-01.
- Technical Design Governance may define technical verification details but must not assume authority over the underlying governance decisions.

---

## 9. Corrected Dependency Model

> **F2 / F4 correction.** A register item **constitutes** a consolidated decision. It does not depend on the decision it constitutes. The table separates ratification prerequisites from execution prerequisites and downstream gates. All entries remain `PROPOSED — NOT RATIFIED` unless marked approved.

| Register item | Constitutes | Prerequisite to ratification | Prerequisite to execution | Downstream gate |
|---|---|---|---|---|
| PO-01 RETIRED meaning — **APPROVED — PROJECT OWNER** | PD-8 component | None | None | PD-8 consolidation (satisfied) |
| PO-02 Effective-date semantics — **APPROVED — PROJECT OWNER** | PD-8 component | None | None | Resolver design; PD-8 consolidation (satisfied) |
| PO-07 PO-DIR-1 — **APPROVED — PROJECT OWNER** | PD-8 component / separate direction | None | None | PD-8 consolidation (satisfied) |
| PO-08 PO-DIR-2 — **APPROVED — PROJECT OWNER** | PD-8 component / separate direction | None | None | PD-8 consolidation (satisfied) |
| One-ACTIVE reconciliation — **APPROVED — PROJECT OWNER** | PD-8 consolidation | None | None | PD-8 governance closure (satisfied) |
| PO-03 Provenance vocabulary | PD-9 component | None (legacy-classification permission depends on PD-5) | None | PD-9 consolidation |
| PO-04 No-server-default | PD-9 component | None | None | Transition design; PD-9 consolidation |
| PO-05 Fail-closed requirement | PD-9 component | None | **PD-9 S3 attestation evidence:** complete writer inventory + Project Owner attestation that no old writer remains active (Technical Design Governance defines the verification method; it does not determine sufficiency) | Migration design; PD-9 consolidation |
| PO-09 Transition strategy | PD-9 component | None; Option A conditional on a PO-04 exception | None | PD-9 transition-strategy approval |
| PO-06 Legacy classification boundary | PD-5 | None | **PD-5 execution evidence:** production FinancialContract row count + explicitly enumerated and approved FinancialContract IDs | Classification execution |
| AB-01 F-01 | F-01 | None | None | New Group → Finance integration design |
| MG-01 PD-7 | PD-7 | None for sequencing | PD-8 + PD-9 for migration content | Migration authorization |

**Dependency rules.**

- PD-8 governance closure conditions are satisfied: PO-01, PO-02, PO-07, and PO-08 are ratified and the one-ACTIVE reconciliation is accepted. PD-8 is **CLOSED — GOVERNANCE**. This closure does not approve technical design, schema, migration, or implementation, and does not close PD-5, PD-7, PD-9, or F-01.
- The general PD-9 provenance vocabulary (PO-03) is independently ratifiable. Only the **legacy-classification permission** depends on PD-5.
- PD-5 execution evidence and PD-9 attestation evidence are distinct. PD-5 execution requires the production row count and the enumerated/approved IDs (PO-06). PD-9 S3 execution requires the complete writer inventory and the Project Owner attestation (PO-05).
- Production evidence is required for **classification execution**, not for ratifying the classification boundary (PO-06).
- PD-7 sequencing governance may be reviewed independently; migration content depends on PD-8 and PD-9.
- A component must not be described as depending on the consolidated decision it constitutes.
- Consolidation: PD-8 is closed at the governance level. PD-9 business rules are ratified when PO-03, PO-04, and PO-05 are ratified; PD-9 also requires PO-09 before its transition-strategy state is approved.

---

## 10. Review Sequence

The sequence is `PROPOSED — NOT RATIFIED` and is aligned with the corrected dependency model (F2/F4). No phase authorizes the next.

**Phase 1 — Project Owner**

- PD-8 components: PO-01, PO-02, PO-07, PO-08 — **COMPLETE (APPROVED — PROJECT OWNER)**. PD-8 consolidation — **COMPLETE (CLOSED — GOVERNANCE)**.
- PD-9 components: PO-03, PO-04, PO-05, PO-09 (any order; PO-09 Option A requires a PO-04 exception first).
- PD-5: PO-06 (independent; execution later requires the PD-5 production evidence in §9).

**Phase 2 — Architecture Board**

- AB-01 (F-01).

**Phase 3 — Migration Governance**

- MG-01 (PD-7).

**Phase 4 — Technical Design Governance**

- Resolve the work items in §8 using only ratified business and architecture decisions.

**Phase 5 — Separate Implementation Authorization**

- Obtain explicit implementation authorization.
- Define scope, environment, rollback, and verification controls before any implementation.

Completing the PD-8 portion of Phase 1 does not authorize Phase 2 or any later phase.

---

## 11. Decision Count Reconciliation

**Counting method.** Counts are reported by category and are not required to be equal. A register item is a ratifiable component. A consolidated decision is a governance decision label that components constitute. Ratification prerequisites are prior authority decisions. Execution prerequisites are evidence or environmental conditions required to perform an authorized action. `PROPOSED — NOT RATIFIED` applies to the register items that remain proposed, not to the counting method.

| Category | Count | Notes |
|---|---|---|
| Register items | **11** | PO-01…PO-09, AB-01, MG-01 |
| Consolidated governance decision labels | **7** | PD-5, PD-8, PD-9, PO-DIR-1, PO-DIR-2, F-01, PD-7. Labels are not a disjoint partition: PD-8 includes PO-DIR-1/PO-DIR-2 as constituent directions. |
| Approved register items (full) | **4** | PO-01, PO-02, PO-07, PO-08 |
| Partially approved register items | **1** | PO-06 (C6 limited scope only) |
| Prerequisite-free ratification items (total) | **10** | All register items except PO-09 |
| Conditionally dependent ratification items | **1** | PO-09 (Option A requires a PO-04 exception; other options are ratifiable) |
| Evidence-dependent execution items | **2** | PD-5: PO-06 (production row count + enumerated/approved IDs); PD-9 S3: PO-05 (complete writer inventory + Project Owner attestation) |
| Closed consolidated decisions | **1** | PD-8 |
| Implementation-authorized items | **0** | — |

**Counting rationale (PD-8 vs PO-07/PO-08).** PO-07 and PO-08 are both (a) approved directions mapped to PO-DIR-1 and PO-DIR-2 and (b) constituents of PD-8. The seven consolidated labels are therefore not a disjoint partition. To avoid double-counting the same approvals, the closed-decision count is the number of **consolidated decisions recorded as closed on a disjoint basis**: PD-8 = 1. PO-DIR-1 and PO-DIR-2 are not counted as two additional closed consolidated decisions because their approvals are already counted within the PD-8 closure. If the counting basis were "separately ratified direction labels," the count would be 3 (PD-8, PO-DIR-1, PO-DIR-2); this register does not use that basis for the closed-decision total. The register-item count remains 11, the consolidated-label count remains 7, the implementation-authorized count remains 0, and the evidence-dependent execution count remains 2.

**Closed-decision scope.** PD-8 is the only newly closed consolidated decision. PD-5, PD-9, PD-7, and F-01 are not closed. PD-8 closure is governance-only.

**Mapping.** PD-8 = PO-01 + PO-02 (+ PO-07/PO-08 as constituent directions) + one-ACTIVE reconciliation; PD-9 = PO-03 + PO-04 + PO-05 + PO-09; PD-5 = PO-06; PO-DIR-1 = PO-07; PO-DIR-2 = PO-08; F-01 = AB-01; PD-7 = MG-01.

No numerical equality is forced between the 11 register items and the 7 consolidated labels, nor between the 10 prerequisite-free items and the 2 evidence-dependent execution items. The categories answer different questions.

---

## 12. Remaining Open Questions

**Project Owner**

1. Provenance vocabulary ratification (PO-03).
2. No-server-default rule and any Option A exception (PO-04).
3. Fail-closed business requirement (PO-05).
4. Legacy classification boundary and PD-5 execution evidence (PO-06); the already-`UNRECORDED` eligibility/no-op ambiguity is resolved by C6, but the remaining PO-06 elements are open.
5. Transition strategy selection (PO-09).
6. PD-9 S3 writer inventory and Project Owner attestation evidence sufficiency (PO-05 operational obligation).

**Architecture Board**

7. F-01 integration boundary (AB-01).

**Migration Governance**

8. PD-7 sequencing, recovery, and execution-evidence policy (MG-01).

**Technical Design Governance**

9. The twelve work items in §8.

**Unverified evidence**

10. PD-5 execution evidence: production FinancialContract row count and explicitly enumerated/approved IDs.
11. PD-9 attestation evidence: production writer inventory and deployment topology, with the Project Owner attestation that no old writer remains active.
12. Actual ORM/SQLite schema parity and runtime psycopg diagnostics behavior.

PO-01, PO-02, PO-07, and PO-08 are no longer listed as open; they are `APPROVED — PROJECT OWNER`.

---

## 13. Final Governance Status

**PD-8 — CLOSED (GOVERNANCE).** The closure basis is the explicit Project Owner approval of PO-01, PO-02, PO-07, PO-08, and the one-ACTIVE reconciliation.

**PD-8 closure scope.** PD-8 governance closure does **not** mean:

- Technical Design approved.
- Database schema approved.
- Migration strategy or migration content approved.
- Implementation authorized.
- Runtime behavior verified.
- Any code, database, or migration change has been performed.

**PD-9 lifecycle states.** `PROPOSED — NOT RATIFIED` as a status model; no state is satisfied.

| State | Status | Meaning |
|---|---|---|
| 1. Business Rules Ratified | **NOT RATIFIED** | PO-03, PO-04, PO-05 pending |
| 2. Transition Strategy Approved | **NOT APPROVED** | PO-09 open; no option selected |
| 3. Technical Design Approved | **NOT APPROVED** | §8 work items unresolved |
| 4. Implementation Authorized | **NOT AUTHORIZED** | Separate gate |

**PD-9 is NOT CLOSED.** Ratifying the business rules does not approve a transition strategy; approving a transition strategy does not approve technical design; approving technical design does not authorize implementation.

**Decision status.**

- PD-8: **CLOSED — GOVERNANCE**.
- PD-5: **PARTIALLY APPROVED — LIMITED SCOPE (C6); NOT FULLY RATIFIED**.
- PD-9: **NOT CLOSED**.
- PD-7: **NOT RATIFIED**.
- F-01: **NOT RATIFIED**.
- Technical Design: **NOT APPROVED**.
- Implementation: **NOT AUTHORIZED**.
- Overall readiness: **C — NOT READY**.

**Implementation authorization: NOT AUTHORIZED — GOVERNANCE DECISIONS AND TECHNICAL DESIGN REMAIN SEPARATE GATES.**

This register is a decision-preparation document only. No existing ADR is reopened. No schema, code, database, migration, or test change is authorized.

---

## 14. Read-only Integrity Confirmation

**Historical/reported observations carried forward from Revision 1.5 (not re-verified in Revision 1.6).** These values are preserved as reported observations from the earlier revision. No database, migration, or runtime command was executed for Revision 1.6, so they are not independently re-verified here.

| Item | Reported in Revision 1.5 | Re-verified in Revision 1.6? |
|---|---|---|
| Branch | `feat/frontend-ux-01` | No — carried forward |
| HEAD | `dd509a66496f87e53b186161bb4ee54ac4557c60` | No — carried forward |
| `git status` entries at Revision 1.5 creation | 249 (167 modified, 82 untracked) | No — carried forward |
| Migration files | 48 | No — carried forward |
| Alembic heads | `x1y2z3a4b5c6` | No — carried forward |
| Inspected DB revision | `v5e6f7a8b9c0` | No — carried forward |
| `financial_contracts` rows | 5 | No — carried forward |
| Schema or data mutation | none | No — carried forward |

**Revision 1.6 document-integrity statement.** The following checks were actually performed for this document:

- `GROUP_PRICING_GOVERNANCE_DECISION_REGISTER_REVISION_1.5.md` was not modified. Its SHA-256 before this document was created was `18ca1900e3378a47bf18ef7793e41c420a4b6596c7ddcdf4df20909758305c15`; the same hash was re-verified after creation.
- The earlier revision files were not modified by this task.
- Only `GROUP_PRICING_GOVERNANCE_DECISION_REGISTER_REVISION_1.6.md` was created.
- No ADR, application code, test, configuration, database, or migration file was modified.
- No database, migration, or runtime operation was executed.

**Verification limitations.** A per-file SHA-256 manifest of all pre-existing modified files was not produced; the check was a Git status comparison plus the Revision 1.5 hash. The database and migration observations above are historical reports, not independent verifications for Revision 1.6.

**Inspected database environment (reported in Revision 1.5, not re-inspected).** Local Docker container `edunova-postgres` (PostgreSQL 17), database `edunova`, application `.env` marker `DEBUG=True`. This is a local development database, not production. No credentials or DSNs are reproduced.

---

**END OF GROUP PRICING GOVERNANCE DECISION REGISTER — REVISION 1.6**

**PD-8 is `CLOSED — GOVERNANCE` only. PO-01, PO-02, PO-07, PO-08, the one-ACTIVE reconciliation, and C6 are `APPROVED — PROJECT OWNER`. All other items remain `PROPOSED — NOT RATIFIED`. PD-5, PD-9, PD-7, F-01, Technical Design, and Implementation remain open or not approved as stated. No ADR is reopened. No implementation is authorized. Overall readiness remains C — NOT READY.**
