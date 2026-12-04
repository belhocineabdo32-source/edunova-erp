# Study Dues Business Truth

**Document Type:** Governance — Business Truth Reconstruction
**Date:** 2026-09-13
**Mode:** READ / AUDIT / RECONCILIATION ONLY — NO CODE IMPLEMENTATION
**Status:** PROPOSED → PENDING BOARD RATIFICATION
**Authority:** Source Hierarchy — MAS Academy Business Discussions + Repository Evidence

---

## 1. Purpose

This document reconstructs the MAS Academy business truth for Study Dues / Study Fees / Lesson Entitlement / Payment / Outstanding from:

1. The owner's established business facts (provided in the mandate) — **authoritative business evidence**
2. The repository's governance documents (Product Truth V4, ADRs, reconciliations) — **formal governance record**
3. The repository's codebase evidence (what is and is not implemented) — **technical reality**

**Critical principle:** Owner/MAS business evidence IS authoritative. The absence of a rule from repository ADRs does not make the business truth "unsupported." It means the formal governance record is pending.

**Every rule uses TWO classification dimensions:**

1. **BUSINESS TRUTH STATUS** — whether the business fact is established:
   - **CONFIRMED** — established from owner/MAS business evidence (conversation, mandate)
   - **PRODUCT VISION** — part of the original MAS design, preserved as business direction
   - **OPEN** — not established by any source; requires owner decision
   - **CONFLICT** — contradiction found between sources

2. **FORMAL GOVERNANCE STATUS** — whether the rule has been ratified in the repository:
   - **RATIFIED** — explicitly confirmed by ADRs or governance documents
   - **RATIFICATION NEEDED** — business truth is established but formal governance recording is pending
   - **GOVERNANCE REQUIRED** — requires a new ADR or governance decision
   - **DEFERRED** — known but intentionally not yet ratified for V1
   - **IMPLEMENTED** — what the code actually does

3. **[C] MAS-SPECIFIC BUSINESS EXAMPLES** — concrete values/examples that are MAS-specific, not universal rules:
   - **[C] MAS-specific business example** — values such as 1750 DA, 8 lessons, 3500 DA, 7000 DA, 1000 DA, 6 sessions, etc. are MAS-specific concrete examples, not universal hard-coded values

**Critical distinction:** A rule can be CONFIRMED as business truth while still needing RATIFICATION NEEDED for formal governance. Owner/MAS business evidence IS authoritative — absence from repository ADRs does not make the business truth "unsupported."

**MAS-specific example distinction:** Concrete values (amounts, counts, periods) from MAS business discussions are classified as [C] MAS-specific business examples. The universal RULE may be ratified, but the specific VALUES are MAS-specific and must NOT be treated as hard-coded universal defaults.

---

## 2. Scope

This document covers the complete lifecycle of study fees:

**Business truth is established.** The owner's MAS business evidence — including the 1750 DA study fee, 8-lesson entitlement, prepayment, carry-over, and attendance consumption model — IS authoritative. These are not "unsupported" claims; they are confirmed business facts from the MAS Academy operational model.

**Formal governance recording is pending.** The repository's ADRs and governance documents have not yet recorded all confirmed business rules. This is a governance gap, not a business truth gap.

**This document uses a two-dimension classification** (Business Truth Status × Formal Governance Status) to make this distinction explicit throughout.

```
Financial Obligation (study fee / study dues)
    ↓
Payment (prepayment / payment / partial)
    ↓
Lesson Entitlement / Credit
    ↓
Attendance Consumption
    ↓
Outstanding / Balance
```

It does NOT cover:
- Book Sales (separate governance)
- Teacher compensation
- General Ledger / Accounting
- Recurring billing automation (GD-1 deferred)

---

## 3. Business Actors

| Actor | Role | Relationship |
|---|---|---|
| **Student** | The learner | Enrolled in Subject(s), attends lessons |
| **Guardian** | Academic/communication contact | Named on Student record; NOT automatically a financial entity |
| **Billing Account / Payer** | Financial responsibility holder | May cover one or multiple Students; NOT the same as Guardian |
| **Staff / Administrator** | Manages enrollments, records payments, overrides attendance | Uses the ERP system |

**Key invariant:** Student ≠ Payer. Guardian ≠ Billing Account. A Billing Account may cover multiple Students (family).

---

## 4. Terminology

| Term | Definition | Source |
|---|---|---|
| **Study Fee / Study Dues** | The financial obligation for a student's academic enrollment in a subject | MAS business discussion |
| **Financial Obligation** | The formal record of what is owed (study fee, books, materials) | MAS business discussion |
| **Lesson Entitlement / Credit** | The number of lessons a student is entitled to attend, based on payment | MAS business discussion |
| **Attendance Consumption** | The act of using lesson entitlement through actual attendance | MAS business discussion |
| **Outstanding / Balance** | Remaining financial obligation after payments; or remaining entitlement after attendance | MAS business discussion |
| **Prepayment** | Payment made before the lesson cycle begins; creates entitlement | MAS business discussion |
| **Carry-over** | Unused entitlement carried forward when a period ends before entitlement is exhausted | MAS business discussion |
| **Justified Absence** | Absence where entitlement remains unchanged (excused) | MAS business discussion |

---

## 5. Study Fee Business Model

### SD-001: Normal Study Fee

**Rule:** The normal study fee is **1750 DA per subject** in the normal case.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**[C] MAS-specific business example:** The 1750 DA value is a MAS-specific concrete example, not a universal rule. Prices may differ by subject, level, or period. This value must NOT be treated as a hard-coded universal price.

**Evidence:** The 1750 DA amount appears in the MAS business discussions as the normal price for one subject (corresponding to 8 lessons). It also appears in `EDUNOVA_PRODUCT_TRUTH_V3.md` as an example in the "change (الفكة)" discussion: *"A student pays 2000 DA against 1750 DA due."*

**Repository status:** NOT IMPLEMENTED. No fee amount is stored in the database. The `FinancialContract.base_amount` is entered manually by the operator. No study fee table exists.

### SD-002: Normal Entitlement

**Rule:** The normal entitlement is **8 lessons per subject** (corresponding to 1750 DA).

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**[C] MAS-specific business example:** The 8-lesson value is a MAS-specific concrete example, not a universal rule. Lesson counts may differ by subject, level, or period. This value must NOT be treated as a hard-coded universal entitlement count.

**Evidence:** The owner states this as a business fact. The 8-lesson entitlement is a confirmed MAS business rule. Formal governance recording in the repository is pending.

**Repository status:** NOT IMPLEMENTED. No lesson credit / entitlement / balance concept exists anywhere in the codebase.

### SD-003: Multiple Subjects

**Rule:** A student may study multiple subjects. Two subjects = 2 × 1750 DA = 3500 DA.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFICATION NEEDED

**[C] MAS-specific business example:** The 3500 DA calculation (2 × 1750 DA) is a MAS-specific concrete example using MAS-specific values. The universal rule is that fees are per-subject and scale with subject count; the specific amounts are not universal.

**Evidence:** Owner states this. The enrollment model supports multiple subjects per student (one enrollment per subject). No fee calculation logic exists.

**Repository status:** IMPLEMENTED TECHNICAL BEHAVIOR — enrollment supports multiple subjects. Fee calculation is manual.

### SD-004: Fee is Per-Subject, Not Per-Student

**Rule:** The study fee applies per subject enrollment, not per student. A student with two subjects has two separate financial obligations.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFICATION NEEDED

**Evidence:** Implied by SD-003 and the enrollment model (one enrollment per subject). The current `FinancialContract` is anchored to a single enrollment.

**Repository status:** IMPLEMENTED TECHNICAL BEHAVIOR — one contract per enrollment.

---

## 6. Financial Obligation

### SD-005: Financial Obligation Belongs to Enrollment

**Rule:** The financial obligation is anchored to the enrollment. Finance consumes the enrollment reference; Finance does not own the enrollment.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED - ADR-035 (FROZEN).

**Evidence:** ADR-035 (FROZEN): `FinancialContract` is anchored by `enrollment_id` (NOT NULL FK). Multiple governance documents confirm: *"The financial obligation belongs to the enrollment (F-2)."*

**Repository status:** IMPLEMENTED — `FinancialContract.enrollment_id` is the FK anchor.

### SD-006: Financial Obligation Includes Study Fee + Books

**Rule:** The financial obligation should include the study fee (tuition) AND books/materials.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**Evidence:** Owner states books are associated with Level/Subject and create financial obligations. This is a confirmed MAS business rule. The boundary remains: Books own catalog/configuration/purchase-history; Finance owns monetary obligation/invoice/payment/financial truth. Books must NOT become a second payment/ledger system.

**Repository status:** NOT IMPLEMENTED. Book Sale → Finance bridge does not exist.

### SD-007: One Contract Per Enrollment

**Rule:** Each enrollment has one financial contract. The contract contains the total amount (base - discount + fee).

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED - ADR-035.

**Evidence:** ADR-035: one contract per enrollment (I-5). Enforced in code.

**Repository status:** IMPLEMENTED — backend enforces uniqueness.

---

## 7. Payment

### SD-008: Payment is Against an Invoice

**Rule:** Payments are recorded against invoices. Each payment reduces the invoice balance.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED - ADR-035 (FROZEN).

**Evidence:** ADR-035 (FROZEN): Payment → Invoice → Contract chain.

**Repository status:** IMPLEMENTED — `Payment.invoice_id` FK, balance tracking.

### SD-009: Prepayment is Allowed

**Rule:** A guardian/payer may pay more than the current obligation. Prepayment creates or maintains an entitlement/credit.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**Evidence:** Owner states prepayment is allowed. Product Truth V4 mentions "prepayment" as part of the original billing model. The current V1 implementation REJECTS overpayment: *"amount≤balance (overpayment REJECTED 400)"* per the Finance Deep Product Audit — this is an intentional V1 simplification, not a business truth contradiction.

**Repository status:** NOT IMPLEMENTED — overpayment is blocked (V1 intentional).

### SD-010: Payment May Cover Multiple Obligations

**Rule:** A single payment may cover obligations for multiple children (siblings) under the same Billing Account.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** DEFERRED — known but intentionally not yet implemented for V1.

**[C] MAS-specific business example:** The "10,000 DZD" reference is a MAS-specific concrete example. The universal rule is that a single payment may cover multiple obligations; the specific amount is MAS-specific.

**Evidence:** Owner states this. Product Truth V4 confirms: *"A single payment (e.g., 10,000 DZD) was designed to be allocated across siblings' contracts."* The business fact is established; implementation of PaymentAllocation is deferred. Do NOT implement PaymentAllocation yet.

**Repository status:** NOT IMPLEMENTED — each payment is against one invoice.

### SD-011: Payment Methods

**Rule:** Payments support CASH, CHEQUE, CARD, BANK_TRANSFER, ONLINE, WALLET.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED - ADR-035 (FROZEN).

**Evidence:** ADR-035 (FROZEN): 6 payment methods in vocabulary freeze.

**Repository status:** IMPLEMENTED.

---

## 8. Lesson Entitlement / Credit

### SD-012: Payment Creates Lesson Entitlement

**Rule:** When a guardian/payer pays (or prepays), the student receives lesson entitlement — the right to attend a certain number of lessons.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**Evidence:** Owner states this as business fact. The entitlement model (payment → entitlement) is a confirmed MAS business rule. Formal governance recording is pending.

**Repository status:** NOT IMPLEMENTED — no entitlement, credit, or balance concept exists.

### SD-013: Entitlement Scope Per Subject Enrollment

**Rule:** The entitlement applies per subject enrollment — each subject enrollment carries its own 8-lesson entitlement (SD-002 defines the normal cycle/quantity; SD-013 defines the scope).

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**[C] MAS-specific business example:** The 8-lesson reference here inherits the MAS-specific classification from SD-002. The universal rule is per-subject entitlement scope; the specific lesson count is a MAS-specific value.

**Evidence:** Owner states this. Distinct from SD-002 (normal cycle/quantity = 8 lessons) — SD-013 states that each subject enrollment carries its own entitlement, not a student-global pool.

### SD-014: Entitlement is Per-Subject

**Rule:** Lesson entitlement is tied to a specific subject enrollment, not to the student globally.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**Evidence:** Implied by the enrollment model (one enrollment per subject). Confirmed by owner.

---

## 9. Attendance Consumption

### SD-015: Attendance Consumes Entitlement

**Rule:** When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**Evidence:** Owner states this. The consumption model (attendance consumes entitlement) is a confirmed MAS business rule. Formal governance recording is pending.

**Repository status:** NOT IMPLEMENTED — attendance records are standalone (enrollment_id + session_id + status). No entitlement deduction.

### SD-016: Excused Absence Preserves Entitlement

**Rule:** When a student's absence is marked as EXCUSED (justified), their lesson entitlement remains unchanged. Only PRESENT and LATE consume entitlement.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**Evidence:** Owner explicitly states justified/excused absence preserves entitlement. This is a confirmed MAS business rule.

### SD-017: Unjustified Absence — Entitlement Behavior

**Rule:** When a student is ABSENT (not excused), the entitlement behavior is not yet explicitly defined by the available business evidence.

**Business Truth:** OPEN — requires explicit owner decision on whether unjustified absence consumes entitlement.
**Formal Governance:** OPEN — requires governance decision.

**Evidence:** The available business evidence confirms that justified/excused absence preserves entitlement (SD-016) and that attendance (PRESENT/LATE) consumes entitlement (SD-015). The behavior for unjustified (non-excused) ABSENT is not explicitly stated in the available sources. This is an intentional separation — attendance status semantics are distinct from entitlement-consumption policy.

**Note:** Do NOT generalize SD-016 to cover every absence type. Keep attendance status semantics separate from entitlement-consumption policy.

### SD-018: Attendance Status Model

**Rule:** The attendance status model is: PRESENT, LATE, ABSENT, EXCUSED.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED - ADR-032.

**Evidence:** ADR-032 (ratified): AttendanceStatus enum.

**Repository status:** IMPLEMENTED — PG enum, API, UI all support these 4 statuses.

---

## 10. Prepayment

### SD-019: Prepayment Creates Entitlement

**Rule:** A payment made before the lesson cycle begins creates lesson entitlement. The entitlement equals the number of lessons the payment covers.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFICATION NEEDED

**Evidence:** Owner states this. The current V1 implementation has no concept of prepayment — overpayment is rejected (V1 intentional). Formal governance recording is pending.

### SD-020: Prepayment May Cover Multiple Periods

**Rule:** A guardian may pay for two periods in advance.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFICATION NEEDED

**Evidence:** Owner states this. Formal governance recording is pending.

### SD-021: Prepayment Amount Examples

**Rule:** Examples such as 3500 DA (two subjects × 1750 DA) or 7000 DA (four subjects × 1750 DA) are non-normative business examples, not universal formulas.

**Business Truth:** CONFIRMED — these are established business examples from MAS discussions.
**Formal Governance:** RATIFICATION NEEDED — examples must not be turned into universal formulas until the fee → entitlement mapping (SD-026) is ratified.

**[C] MAS-specific business examples:** The 3500 DA and 7000 DA values are MAS-specific concrete examples using MAS-specific amounts. These must NOT be treated as universal prepayment formulas or hard-coded price points.

**Evidence:** Owner provides these as illustrative examples. Do NOT convert examples into normative rules. The 1750 DA amount is a normal-case example, not a universal price.

---

## 11. Carry-Over

### SD-022: Unused Entitlement Carries Over

**Rule:** At the end of an academic period, if the student has not used all their lesson entitlement, the unused portion carries forward.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**Evidence:** Owner states this. Carry-over is a confirmed MAS business rule. Formal governance recording is pending.

**Repository status:** NOT IMPLEMENTED — no entitlement balance or carry-over concept exists.

### SD-023: Carry-Over Across Periods

**Rule:** If a student has 3 unused lessons at the end of August, they start September with 3 carried-over lessons plus any new entitlement.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**[C] MAS-specific business example:** The "3 unused lessons" and "August/September" references are MAS-specific concrete examples illustrating the carry-over concept. The universal rule is that unused entitlement carries forward; the specific numbers and months are not universal.

**Evidence:** Owner's description. Confirmed by owner.

---

## 12. Variable Session Periods

### SD-024: Session Counts Vary by Period

**Rule:** The number of sessions in a period may vary. For example, August may have only 6 sessions instead of 8.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFICATION NEEDED

**[C] MAS-specific business example:** The "6 sessions in August" and "8 sessions" references are MAS-specific concrete examples. The universal rule is that session counts may vary by period; the specific numbers and months are not universal.

**Evidence:** Owner states this. Session-count variability is a confirmed business fact. No governance document confirms specific periods or session counts.

### SD-025: Variable-Session Periods and Charging

**Rule:** The exact charging/pricing rule for variable-session periods (e.g., August with 6 sessions) is not yet formally defined.

**Business Truth:** OPEN — requires explicit owner decision on the exact charging rule.
**Formal Governance:** OPEN — requires governance decision.

**[C] MAS-specific business example:** The "August with 6 sessions" reference is a MAS-specific concrete example (inheriting classification from SD-024). The universal rule is that variable-session charging requires governance; the specific months and session counts are MAS-specific.

**Evidence:** The MAS business evidence establishes that session counts may vary (SD-024), and that a guardian may pay for 6 sessions in a reduced month while a full-month payment can leave a remaining balance that carries forward. However, the exact fixed-vs-per-session charging model is not explicitly confirmed. Do NOT infer a universal fixed monthly fee from the available evidence.

### SD-026: Fee → Entitlement Mapping

**Rule:** The exact mathematical relationship between payment amount and entitlement count is not yet formally defined.

**Business Truth:** OPEN — requires explicit owner decision on the mapping mechanism.
**Formal Governance:** OPEN — requires governance decision.

**[C] MAS-specific business example:** The "1750 DA corresponds to 8 lessons" reference is a MAS-specific concrete example (inheriting classification from SD-001 and SD-002). Do NOT derive a universal formula from MAS-specific values.

**Evidence:** The MAS business evidence establishes a normal example: 1750 DA corresponds to 8 lessons (SD-001, SD-002). Payment creates entitlement (SD-012). However, the exact formula (if any) linking payment amount to entitlement count is not explicitly confirmed. Do NOT introduce a formula such as `payment_amount / 1750 * 8` unless explicitly ratified later.

---

## 13. Outstanding / Debt

### SD-027: Outstanding Financial Balance

**Rule:** When the financial obligation exceeds payments made, the difference is an outstanding balance.

**Business Truth:** CONFIRMED
**Formal Governance:** GOVERNANCE REQUIRED — blocked by GD-1 (billing cadence). Overdue/ageing/grace-period semantics are OPEN.

**Evidence:** Owner states this. The Finance BTR reconciliation confirms outstanding is BLOCKED by GD-1 (billing cadence). The current V1 has no outstanding figure.

**Repository status:** NOT IMPLEMENTED — blocked by GD-1. Frontend derives "outstanding" client-side from invoice balances, but this is a display-only approximation.

### SD-028: Outstanding Does Not Block Attendance

**Rule:** Outstanding financial debt does NOT automatically prevent a student from attending lessons. Financial status and administrative attendance permission are separate concepts.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFICATION NEEDED

**Evidence:** Owner states this explicitly. Financial outstanding and administrative attendance permission remain distinct — no financial blocking rule is introduced.

**Repository status:** IMPLEMENTED TECHNICAL BEHAVIOR — attendance has no financial gate. The `AttendanceWorkspace` does not check payment status.

### SD-029: Administrative Blocking is Separate

**Rule:** An administrator may block a student from attending for administrative reasons (not financial). This is a separate permission/concern.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFICATION NEEDED

**Evidence:** Owner states this. Formal governance recording is pending.

**Repository status:** NOT IMPLEMENTED — no administrative block concept exists.

---

## 14. Justified Absence

### SD-030: Justified Absence Preserves Entitlement — traceability reference to SD-016

**Rule:** When a student's absence is marked as EXCUSED (justified), their lesson entitlement remains unchanged. Only PRESENT and LATE consume entitlement.

**Business Truth:** CONFIRMED. SD-030 is a duplicate traceability reference; canonical definition is SD-016 (Excused Absence Preserves Entitlement). SD-030 is retained solely for cross-reference with the justified-absence policy context.
**Formal Governance:** RATIFICATION NEEDED — covered by the same governance recording as SD-016.

**Evidence:** Owner states this. Same evidence as SD-016.

**Repository status:** NOT IMPLEMENTED — no entitlement to preserve.

---

## 15. Group Change

### SD-031: Group Change Transfers Entitlement

**Rule:** When a student changes groups (within the same subject), the remaining entitlement/balance moves with the student as-is.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFICATION NEEDED

**Evidence:** Owner states this. Technical ownership and transfer mechanism remain OPEN — no implementation decision is made here.

**Repository status:** Group transfer mechanics are supported (`POST /enrollments/{id}/transfer-group` → terminal `TRANSFERRED` status). However, no entitlement transfers because entitlement does not exist.

### SD-032: Group Transfer Preserves Enrollment

**Rule:** Group change is a transfer of the enrollment's group assignment, not a new enrollment.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED - ADR-029.

**Evidence:** ADR-029 (ratified): `GroupChanged` event, `GroupAssignment` append-only history.

**Repository status:** IMPLEMENTED — `GroupAssignment` history preserved.

---

## 16. Subject Change

### SD-033: Subject Change Transfers Applicable Entitlement

**Rule:** When a student changes subjects, the applicable remaining entitlement is transferred to the new subject.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFICATION NEEDED

**Evidence:** Owner states this. Technical implementation mechanism remains OPEN — no implementation decision is made here.

### SD-034: Subject Change May Require Price Difference Payment

**Rule:** If the new subject has a different study fee, the student/guardian pays the difference.

**Business Truth:** CONFIRMED
**Formal Governance:** GOVERNANCE REQUIRED — exact calculation mechanism is OPEN; exact pricing source/owner is OPEN unless already ratified elsewhere.

**Evidence:** Owner states this. Do NOT invent a pricing formula. The exact calculation mechanism (how the difference is computed) and pricing source remain OPEN.

### SD-035: Subject Change is Enrollment-Level

**Rule:** Changing subjects means creating a new enrollment (one enrollment per subject) and potentially ending the old one.

**Business Truth:** CONFIRMED
**Formal Governance:** IMPLEMENTED - current V1 technical behavior.

**Evidence:** The enrollment model has one enrollment per subject. Subject change = new enrollment + withdrawal from old.

**Repository status:** IMPLEMENTED — `EnrollmentCancelled` / `EnrollmentWithdrawn` for old; `EnrollmentCreated` for new.

---

## 17. Guardian vs Billing Account vs Student

### SD-036: Student ≠ Payer

**Rule:** The student is the learner, not the financial customer. The student is not automatically the payer.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED - ADR-037, OD-8.

**Evidence:** Product Truth V4: *"The student is not the customer; the payer is the Family / Billing Account."* ADR-037: OD-8 (no payer on student).

**Repository status:** IMPLEMENTED — no payer field on students. However, no BillingAccount exists either.

### SD-037: Guardian ≠ Billing Account

**Rule:** The guardian is an academic/communication contact, not a financial entity. Guardian and Billing Account must not be treated as the same concept.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED - ADR-037.

**Evidence:** ADR-037: guardian = two text columns (`guardian_name`, `guardian_phone`). No financial role. Finance BTR reconciliation: *"Guardian is NOT a financial entity."*

**Repository status:** IMPLEMENTED — guardian is free-text on students; no financial connection.

### SD-038: Billing Account Covers Multiple Students

**Rule:** A single Billing Account / Family Account may be financially responsible for multiple students (siblings).

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** DEFERRED — known but intentionally not yet implemented for V1.

**Evidence:** Owner states this. Product Truth V4 confirms. ADR-035 rejected the island BillingAccount implementation but preserved the concept as future target. The business fact is established; implementation is deferred.

**Repository status:** NOT IMPLEMENTED — no BillingAccount entity.

---

## 18. Multiple Children / Family Payments

### SD-039: Family Financial Responsibility

**Rule:** A family may have multiple children studying different subjects at different levels. The Billing Account covers all of them.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** DEFERRED — known but intentionally not yet implemented for V1.

**Evidence:** Owner states this. Product Truth V4 confirms. The business fact is established; implementation is deferred.

**Repository status:** NOT IMPLEMENTED — no family grouping.

### SD-040: Single Payment May Cover Multiple Children

**Rule:** A single payment may be allocated across obligations for multiple children.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** DEFERRED — known but intentionally not yet implemented for V1.

**Evidence:** Owner states this. Product Truth V4 confirms. ADR-035 rejected PaymentAllocation as island fiction; the business fact is established; implementation is deferred.

**Repository status:** NOT IMPLEMENTED — each payment is against one invoice.

---

## 19. Books and Study Obligations

### SD-041: Books Create Financial Obligations

**Rule:** Books are associated with academic Level/Subject and can create financial obligations for the student/family.

**Business Truth:** CONFIRMED — established from owner/MAS business evidence.
**Formal Governance:** RATIFICATION NEEDED — not yet recorded in repository ADRs.

**Evidence:** Owner states this. The boundary remains: Books own catalog/configuration/purchase-history; Finance owns monetary obligation/invoice/payment/financial truth. ADR-044 establishes book configuration but STOPPED Book Sales pending governance decisions.

**Repository status:** NOT IMPLEMENTED — no Book Sale, no Finance bridge.

### SD-042: Book Purchase History Must Be Preserved

**Rule:** Level 2 purchase must NOT overwrite Level 1 purchase. Historical purchase context must be preserved.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED (direction) - ADR-044 Q12.

**Evidence:** ADR-044 Q12 (ratified): *"Level-2 book purchase never overwrites Level-1 purchase history."*

**Repository status:** NOT IMPLEMENTED — no Book Purchase History entity.

### SD-043: Book Price is an Example, Not Universal

**Rule:** The 1000 DA book price example from business discussions is not a universal hard-coded price. Pricing belongs to the Group (operational pricing owner) per ADR-044.

**Business Truth:** CONFIRMED
**Formal Governance:** RATIFIED - ADR-044.

**[C] MAS-specific business example:** The 1000 DA book price is a MAS-specific concrete example. This must NOT be treated as a universal book price.

**Evidence:** Owner explicitly states this. ADR-044: *"Group owns operational pricing; Finance consumes."*

**Repository status:** IMPLEMENTED — no book pricing in the codebase (by design).

---

## 20. Business Rules Matrix

| ID | Rule | Business Truth | Formal Governance | Repository |
|---|---|---|---|---|
| SD-001 | Normal study fee = 1750 DA/subject [C] MAS-specific example | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-002 | Normal entitlement = 8 lessons [C] MAS-specific example | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-003 | Multiple subjects supported | CONFIRMED | RATIFICATION NEEDED | Implemented (enrollment model) |
| SD-004 | Fee is per-subject, not per-student | CONFIRMED | RATIFICATION NEEDED | Implemented (one contract per enrollment) |
| SD-005 | Financial obligation belongs to enrollment | CONFIRMED | RATIFIED | Implemented (ADR-035) |
| SD-006 | Obligation includes study fee + books | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-007 | One contract per enrollment | CONFIRMED | RATIFIED | Implemented (ADR-035) |
| SD-008 | Payment against invoice | CONFIRMED | RATIFIED | Implemented (ADR-035) |
| SD-009 | Prepayment allowed | CONFIRMED | RATIFICATION NEEDED | Blocked (overpayment rejected) |
| SD-010 | Payment may cover multiple obligations | CONFIRMED | DEFERRED | Not implemented |
| SD-011 | 6 payment methods | CONFIRMED | RATIFIED | Implemented |
| SD-012 | Payment creates lesson entitlement | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-013 | Entitlement scope per subject enrollment | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-014 | Entitlement is per-subject | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-015 | Attendance consumes entitlement | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-016 | Excused absence preserves entitlement | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-017 | Unjustified absence — behavior OPEN | OPEN | OPEN | Not implemented |
| SD-018 | Attendance statuses: PRESENT/LATE/ABSENT/EXCUSED | CONFIRMED | RATIFIED | Implemented (ADR-032) |
| SD-019 | Prepayment creates entitlement | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-020 | Prepayment may cover multiple periods | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-021 | Prepayment amount examples (non-normative) | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-022 | Unused entitlement carries over | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-023 | Carry-over across periods | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-024 | Session counts vary by period | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-025 | Variable-session charging rule | OPEN | OPEN | Not implemented |
| SD-026 | Fee → entitlement mapping | OPEN | OPEN | Not implemented |
| SD-027 | Outstanding financial balance exists | CONFIRMED | GOVERNANCE REQUIRED | Not implemented (GD-1 blocks) |
| SD-028 | Outstanding does not block attendance | CONFIRMED | RATIFICATION NEEDED | Implemented (no financial gate) |
| SD-029 | Administrative blocking is separate | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-030 | Justified absence preserves (ref → SD-016) | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-031 | Group change transfers entitlement | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-032 | Group transfer preserves enrollment | CONFIRMED | RATIFIED | Implemented (ADR-029) |
| SD-033 | Subject change transfers applicable entitlement | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-034 | Subject change may require price difference | CONFIRMED | GOVERNANCE REQUIRED | Not implemented |
| SD-035 | Subject change = new enrollment | CONFIRMED | IMPLEMENTED | Implemented |
| SD-036 | Student ≠ Payer | CONFIRMED | RATIFIED | Implemented (no payer field) |
| SD-037 | Guardian ≠ Billing Account | CONFIRMED | RATIFIED | Implemented (free-text only) |
| SD-038 | Billing Account covers multiple students | CONFIRMED | DEFERRED | Not implemented |
| SD-039 | Family financial responsibility | CONFIRMED | DEFERRED | Not implemented |
| SD-040 | Single payment may cover multiple children | CONFIRMED | DEFERRED | Not implemented |
| SD-041 | Books create financial obligations | CONFIRMED | RATIFICATION NEEDED | Not implemented |
| SD-042 | Book purchase history preserved | CONFIRMED | RATIFIED (direction) | Not implemented |
| SD-043 | Book price is example, not universal | CONFIRMED | RATIFIED | Implemented (no pricing) |

---

## 21. Classification Summary

### Business Truth Status

| Status | Count | Description |
|---|---|---|
| **CONFIRMED** | 40 | Established from owner/MAS business evidence |
| **OPEN** | 3 | Not yet established; requires owner decision |
| **CONFLICT** | 0 | No contradictions found |

### Formal Governance Status

| Status | Count | Description |
|---|---|---|
| **RATIFIED** | 10 | Confirmed by ADRs or governance documents (SD-005, SD-007, SD-008, SD-011, SD-018, SD-032, SD-036, SD-037, SD-042 direction, SD-043) |
| **RATIFICATION NEEDED** | 23 | Business truth established; formal governance recording pending |
| **GOVERNANCE REQUIRED** | 2 | Requires new ADR or Board ruling (SD-027, SD-034) |
| **DEFERRED** | 4 | Known but intentionally not yet implemented for V1 (SD-010, SD-038, SD-039, SD-040) |
| **IMPLEMENTED** | 1 | Already implemented in current V1 codebase (SD-035) |
| **OPEN** | 3 | Formal governance undecided (SD-017, SD-025, SD-026) |

**Total: 43 unique rule IDs

### Key Insight

Business truth is established for 40 of 43 rules. The owner's MAS business evidence IS authoritative — the core Study Dues entitlement model (payment creates entitlement, attendance consumes, carry-over, justified absence preserves) is CONFIRMED from owner/MAS business evidence.

**Business truth is established. Formal governance ratification has not yet been recorded in the repository for 22 rules.**

---

## 22. Rules Requiring Formal Governance Ratification (23 rules)

These rules have CONFIRMED business truth from owner/MAS evidence but need formal governance recording in the repository (ADRs or equivalent). The business truth is established — the formal governance record is pending.

| ID | Rule | Business Truth | Formal Governance |
|---|---|---|---|
| SD-001 | Normal study fee = 1750 DA/subject [C] MAS-specific example | CONFIRMED | RATIFICATION NEEDED |
| SD-002 | Normal entitlement = 8 lessons [C] MAS-specific example | CONFIRMED | RATIFICATION NEEDED |
| SD-003 | Multiple subjects supported | CONFIRMED | RATIFICATION NEEDED |
| SD-004 | Fee is per-subject, not per-student | CONFIRMED | RATIFICATION NEEDED |
| SD-006 | Obligation includes study fee + books | CONFIRMED | RATIFICATION NEEDED |
| SD-009 | Prepayment allowed | CONFIRMED | RATIFICATION NEEDED |
| SD-012 | Payment creates lesson entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-013 | Entitlement scope per subject enrollment | CONFIRMED | RATIFICATION NEEDED |
| SD-014 | Entitlement is per-subject | CONFIRMED | RATIFICATION NEEDED |
| SD-015 | Attendance consumes entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-016 | Excused absence preserves entitlement (canonical) | CONFIRMED | RATIFICATION NEEDED |
| SD-019 | Prepayment creates entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-020 | Prepayment may cover multiple periods | CONFIRMED | RATIFICATION NEEDED |
| SD-021 | Prepayment amount examples (non-normative) | CONFIRMED | RATIFICATION NEEDED |
| SD-022 | Unused entitlement carries over | CONFIRMED | RATIFICATION NEEDED |
| SD-023 | Carry-over across periods | CONFIRMED | RATIFICATION NEEDED |
| SD-024 | Session counts vary by period | CONFIRMED | RATIFICATION NEEDED |
| SD-028 | Outstanding does not block attendance | CONFIRMED | RATIFICATION NEEDED |
| SD-029 | Administrative blocking is separate | CONFIRMED | RATIFICATION NEEDED |
| SD-030 | Justified absence preserves (ref → SD-016) | CONFIRMED | RATIFICATION NEEDED |
| SD-031 | Group change transfers entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-033 | Subject change transfers applicable entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-041 | Books create financial obligations | CONFIRMED | RATIFICATION NEEDED |

---

## 23. Rules Requiring Governance Decisions (4 rules)

These rules need a new governance decision (ADR or Board ruling) before they can be implemented.

| ID | Rule | Business Truth | Formal Governance |
|---|---|---|---|
| SD-025 | Variable-session charging rule | OPEN | OPEN |
| SD-026 | Fee → entitlement mapping | OPEN | OPEN |
| SD-027 | Outstanding financial balance exists | CONFIRMED | GOVERNANCE REQUIRED (blocked by GD-1) |
| SD-034 | Subject change may require price difference | CONFIRMED | GOVERNANCE REQUIRED (calculation mechanism OPEN) |

---

## 24. DEFERRED Concepts (4 rules)

These rules are confirmed business truth but have been intentionally deferred for V1 implementation.

| ID | Rule | Business Truth | Formal Governance |
|---|---|---|---|
| SD-010 | Payment may cover multiple obligations | CONFIRMED | DEFERRED |
| SD-038 | Billing Account covers multiple students | CONFIRMED | DEFERRED |
| SD-039 | Family financial responsibility | CONFIRMED | DEFERRED |
| SD-040 | Single payment may cover multiple children | CONFIRMED | DEFERRED |

---

## 25. OPEN Rules (3 rules)

These rules have not yet been established as business truth from any source.

| ID | Rule | Business Truth | Formal Governance |
|---|---|---|---|
| SD-017 | Unjustified absence — entitlement behavior | OPEN | OPEN |
| SD-025 | Variable-session charging rule | OPEN | OPEN |
| SD-026 | Fee → entitlement mapping | OPEN | OPEN |

---

## 26. Formal Governance = IMPLEMENTED (1 rule)

This rule's formal governance status is IMPLEMENTED — it describes current V1 technical behavior rather than a governance ruling.

| ID | Rule | Business Truth | Formal Governance |
|---|---|---|---|
| SD-035 | Subject change = new enrollment | CONFIRMED | IMPLEMENTED |

Note: SD-032, SD-036, SD-037 are also implemented in the codebase but carry Formal Governance = RATIFIED (ADR-029, ADR-037) in the matrix, as their governing authority is a ratified ADR rather than descriptive current behavior.

---

## 27. CONFLICTS

| ID | Conflict | Resolution |
|---|---|---|
| SD-009 | Owner says prepayment is allowed; V1 blocks overpayment | NOT a conflict — V1 is intentionally narrow; prepayment is deferred to V1.1 |
| SD-027 | Owner says outstanding exists; V1 has no outstanding figure | NOT a conflict — V1 is intentionally narrow; outstanding is blocked by GD-1 |

---

## 28. Source Traceability

| Source | Classification | Used For |
|---|---|---|
| Owner's business facts (mandate) | CONFIRMED (authoritative business evidence) | SD-001 through SD-043 (primary source) |
| Product Truth V4 | PRODUCT VISION (Tier T4) | Billing Account, Payment Allocation, carry-over |
| ADR-035 (FROZEN) | RATIFIED | Financial obligation, contract, invoice, payment |
| ADR-037 (FROZEN) | RATIFIED | Student ≠ Payer, Guardian ≠ Billing Account |
| ADR-044 (RATIFIED) | RATIFIED | Book purchase history, pricing ownership |
| Finance BTR Reconciliation | PROPOSED (this session) | Status classifications |
| Finance Deep Product Audit | T3 — Historical | Outstanding blocked by GD-1 |
| Repository codebase | IMPLEMENTED / NOT IMPLEMENTED | What actually exists |

---

## 29. Explicit Non-Goals

This document does NOT:

- Implement any code
- Create any database tables
- Add any API endpoints
- Modify any existing entities
- Create a BillingAccount entity
- Implement PaymentAllocation
- Implement lesson entitlement/credit/balance
- Implement Book Sales
- Implement pricing logic
- Implement prepaid lesson cycles
- Resolve GD-1 (billing cadence)
- Resolve the [C] MAS-specific 8-lesson cycle question (MAS-specific example, not universal)
- Resolve the 20-day freeze question (not found in evidence)

---

## 30. Governance Decisions Required

Before any V1.1 implementation begins, the Board must decide:

| # | Decision | Impact |
|---|---|---|
| 1 | Is the [C] MAS-specific 1750 DA / 8-lesson model formally ratified? (These are MAS-specific business examples, not universal values.) | Determines fee structure |
| 2 | Does payment create lesson entitlement? | Core of the Study Dues model |
| 3 | How is entitlement consumed through attendance? | Requires Attendance domain changes |
| 4 | What is the behavior for unjustified absence? | SD-017 is OPEN |
| 5 | Does unused entitlement carry over? | Requires entitlement balance tracking |
| 6 | Is prepayment allowed in V1.1? | Requires FinancialContract changes |
| 7 | Does the Billing Account model need to be restored? | Major architectural decision |
| 8 | Is GD-1 (billing cadence) resolved? | Blocks outstanding, entitlement, carry-over |
| 9 | What is the variable-session charging rule? | SD-025 is OPEN |
| 10 | What is the fee → entitlement mapping mechanism? | SD-026 is OPEN |
| 11 | Does group change transfer entitlement? | Requires entitlement + group assignment coordination |
| 12 | Does subject change require price difference calculation? | Requires fee comparison across subjects |
