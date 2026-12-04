# Study Dues Architecture Review

**Document Type:** Governance — Architecture Review
**Date:** 2026-09-13
**Mode:** READ / AUDIT / RECONCILIATION ONLY — NO CODE IMPLEMENTATION
**Status:** PROPOSED → PENDING BOARD RATIFICATION
**Prerequisite:** STUDY_DUES_BUSINESS_TRUTH.md (must be ratified first)

---

## 1. Purpose

This document determines ownership, boundaries, and change impact for implementing the Study Dues business model across EduNova's bounded contexts. It answers WHO OWNS each concept, WHO CREATES/MUTATES/READS it, and what changes each bounded context would require.

**Business truth is established.** The owner's MAS business evidence — including the 1750 DA study fee, 8-lesson entitlement, prepayment, carry-over, and attendance consumption model — IS authoritative. These are confirmed business facts from the MAS Academy operational model.

**Architecture ownership decisions are OPEN.** The repository's ADRs and governance documents have not yet decided which bounded context owns lesson entitlement, billing account, or payment allocation. This is an architecture gap, not a business truth gap.

**This document does NOT implement anything.** It is a governance artifact that must be approved before any code is written.

---

## 2. Current Architecture Summary

### Finance BC (ADR-035, FROZEN)

| Entity | Table | Key Fields |
|---|---|---|
| FinancialContract | `financial_contracts` | enrollment_id (NOT NULL FK), base_amount, discount_amount, registration_fee, status |
| Invoice | `invoices` | contract_id (FK), amount, balance, status |
| Payment | `payments` | invoice_id (FK), amount, method, reference |
| Refund | `refunds` | contract_id, invoice_id, amount, reason, idempotency_key |

**Finance owns:** contracts, invoices, payments, refunds, monetary truth.
**Finance does NOT own:** enrollment, attendance, books, academic configuration.

### Enrollment BC

| Entity | Table | Key Fields |
|---|---|---|
| Enrollment | `enrollments` | student_id, subject_id, group_id, status (11 states) |
| GroupAssignment | `group_assignments` (owned) | group_id, assigned_at, ended_at |

**Enrollment owns:** enrollment, group assignments, academic relationship.
**Enrollment does NOT own:** financial facts, attendance, books.

### Attendance BC

| Entity | Table | Key Fields |
|---|---|---|
| LearningSession | `learning_sessions` | group_id, starts_at, duration_minutes |
| AttendanceRecord | `attendance_records` | enrollment_id, session_id, status (PRESENT/LATE/ABSENT/EXCUSED) |

**Attendance owns:** session scheduling, attendance recording.
**Attendance does NOT own:** financial facts, entitlement, credit, balance.

### Books (Configuration)

| Entity | Table | Key Fields |
|---|---|---|
| BookProduct | `book_products` | level_id, source_book_id, name, code |
| BookPackage | `book_packages` | level_id, name, code, items |
| BookPackageItem | `book_package_items` | package_version_id, product_entity_id |

**Books own:** catalog/configuration, book requirements.
**Books do NOT own:** pricing, payment, financial truth.

---

## 3. Bounded Context Responsibility Matrix

### 3.1 FINANCE

| Concept | Owner? | Creates | Mutates | Reads | Events (emits) | Events (consumes) |
|---|---|---|---|---|---|---|
| **Financial Obligation** | YES | On enrollment activation (via `StudyContractRequested`) | — | — | `ContractCreated` | `StudyContractRequested` |
| **Payment** | YES | Operator records payment | — | — | `PaymentRecorded` | — |
| **Payment Allocation** | YES (when ratified) | After payment recorded | — | — | `PaymentAllocated` | `PaymentRecorded` |
| **Outstanding Balance** | YES (derived) | Computed from obligation − payments | — | — | — | — |
| **Billing Account** | YES (when ratified) | Operator creates | Operator updates | — | `BillingAccountCreated` etc. | `UserCreated` (identity) |
| **Invoice** | YES | Auto-issued with contract | — | — | `InvoiceIssued` | — |
| **Refund** | YES | Operator records | — | — | `RefundRecorded` | — |
| **Fee Amount** | YES (operational) | Set at contract creation | — | Group (pricing owner) | — | — |

### 3.2 ENROLLMENT

| Concept | Owner? | Creates | Mutates | Reads | Events (emits) | Events (consumes) |
|---|---|---|---|---|---|---|
| **Student's Academic Enrollment** | YES | Registration/Admission | — | — | `EnrollmentCreated` | — |
| **Study Contract Request** | YES | On activation | — | — | `StudyContractRequested` | — |
| **Group Membership** | YES | Group assignment | — | — | `GroupChanged` | — |
| **Subject Enrollment** | YES | One enrollment per subject | — | — | — | — |

### 3.3 ATTENDANCE

| Concept | Owner? | Creates | Mutates | Reads | Events (emits) | Events (consumes) |
|---|---|---|---|---|---|---|
| **Lesson/Session Occurrence** | YES | Schedule creation | — | — | `LearningSessionCreated` | — |
| **Attendance Record** | YES | Operator records | — | — | `AttendanceRecorded` | — |
| **Attendance Consumption** | NO (not yet defined) | — | — | — | — | — |
| **Justified Absence** | YES (as EXCUSED status) | Operator marks | — | — | `AttendanceRecorded` (status=EXCUSED) | — |

### 3.4 LESSON ENTITLEMENT / CREDIT (NEW — not yet defined)

| Concept | Owner? | Creates | Mutates | Reads | Events (emits) | Events (consumes) |
|---|---|---|---|---|---|---|
| **Lesson Entitlement** | OPEN | — | — | — | — | — |
| **Entitlement Balance** | OPEN | — | — | — | — | — |
| **Entitlement Consumption** | OPEN | — | — | — | — | — |
| **Carry-Over** | OPEN | — | — | — | — | — |

**This is the critical gap.** No bounded context currently owns lesson entitlement. The Business Truth document establishes it as a concept, but no ownership decision has been made.

### 3.5 GROUP / ACADEMIC CONFIGURATION

| Concept | Owner? | Creates | Mutates | Reads | Events (emits) | Events (consumes) |
|---|---|---|---|---|---|---|
| **Operational Pricing** | YES (ADR-044) | — | — | — | — | — |
| **Level** | YES | — | — | — | — | — |
| **Subject** | YES | — | — | — | — | — |
| **Book Requirements** | YES | — | — | — | — | — |

### 3.6 BOOKS

| Concept | Owner? | Creates | Mutates | Reads | Events (emits) | Events (consumes) |
|---|---|---|---|---|---|---|
| **Book Product** | YES | Operator creates | — | — | — | — |
| **Book Package** | YES | Operator creates | — | — | — | — |
| **Purchase History** | YES (when ratified) | On purchase | — | — | — | — |
| **Book Obligation Integration** | NO (not yet defined) | — | — | — | — | — |

---

## 4. Concept Ownership Decisions

### 4.1 Who Owns Lesson Entitlement?

**Business truth is CONFIRMED:** payment creates entitlement, attendance consumes, carry-over exists. The owner's MAS evidence establishes this clearly.

**Architecture ownership is OPEN** — no ADR or governance document has decided which BC owns the entitlement concept. Three viable candidates exist:

**Option A: Finance BC**
- Pro: Financial concept, closely tied to payment
- Con: Finance owns monetary truth; entitlement is an academic/attendance concept; adding entitlement to Finance crosses the boundary into academic operations

**Option B: Attendance BC**
- Pro: Consumption happens through attendance; the attendance record already has the enrollment_id and session_id needed to decrement entitlement
- Con: Attendance is currently financially agnostic; adding entitlement crosses the boundary into financial concepts; Attendance is designed to be a simple recording surface (ADR-032 §5)

**Option C: Enrollment BC**
- Pro: Entitlement is tied to the enrollment (one enrollment per subject); Enrollment already owns the student's academic journey; Enrollment already emits events that Finance consumes
- Con: Enrollment currently has no financial concepts; adding entitlement creates a new responsibility

**Option D: New "Study Dues" BC**
- Pro: Clean separation of concerns
- Con: Introduces a new bounded context without explicit governance justification; violates the principle of minimal BCs

**Status:** OPEN — requires Architecture Decision (ADR). Business truth is established; ownership decision is pending. No recommendation is made — all options have valid trade-offs that the Board/Architecture team must evaluate.

### 4.2 Who Owns Billing Account?

**Option A: Finance BC**
- Pro: Financial concept; Finance owns monetary truth
- Con: Billing Account has identity/family semantics

**Option B: Students BC**
- Pro: Billing Account is about student/family relationships
- Con: Students BC explicitly forbids financial fields (OD-8)

**Option C: Identity BC**
- Pro: Billing Account is about who pays
- Con: Identity is about authentication/authorization, not business entities

**Status:** OPEN — requires Board decision. All three options have valid trade-offs that the Board/Architecture team must evaluate.

### 4.3 Who Owns Book Purchase History?

**Option A: Books BC**
- Pro: It's a book-related transaction
- Con: Books must not own financial truth

**Option B: Finance BC**
- Pro: It has financial implications (price snapshot)
- Con: Finance is about monetary truth, not book operations

**Option C: Enrollment BC**
- Pro: Purchase is tied to the student's enrollment journey
- Con: Enrollment currently has no book concepts

**Status:** OPEN — requires Board decision. All three options have valid trade-offs that the Board/Architecture team must evaluate.

---

## 5. Change Impact Analysis

### 5.1 Finance BC — may require changes

| Area | Current State | Possible Change (depends on ownership decision) | Reason | Governance Status |
|---|---|---|---|---|
| FinancialContract | Flat amount (base - discount + fee) | May need to support entitlement-based amounts | Study fee model requires entitlement tracking | OPEN |
| Invoice | Flat amount, no line items | May need line items for study fee + books | SD-006: obligation includes study fee + books | OPEN |
| Payment | Rejects overpayment | May need to allow prepayment | SD-009: prepayment is allowed | OPEN |
| Payment Allocation | Does not exist | New entity (when ratified) | SD-040: single payment may cover multiple children | DEFERRED |
| Billing Account | Does not exist | New entity (when ratified) | SD-038: family financial responsibility | DEFERRED |
| Outstanding | Blocked by GD-1 | May need to compute outstanding balance | SD-027: outstanding balance exists | BLOCKED by GD-1 |

### 5.2 Enrollment BC — may require changes

| Area | Current State | Possible Change (depends on ownership decision) | Reason | Governance Status |
|---|---|---|---|---|
| Enrollment | No entitlement concept | May need lesson entitlement tracking | SD-012: payment creates entitlement | OPEN |
| GroupAssignment | Append-only history | Entitlement may transfer on group change | SD-031: group change transfers entitlement | OPEN |
| Subject change | New enrollment created | Entitlement transfer + price difference | SD-033, SD-034 | OPEN |

### 5.3 Attendance BC — may require changes

| Area | Current State | Potential Change (conditional on ownership) | Reason | Governance Status |
|---|---|---|---|---|
| AttendanceRecord | Standalone recording | Attendance may consume entitlement (depending on ownership decision) | SD-015: attendance consumes entitlement | OPEN |

### 5.4 Books BC — may require changes

| Area | Current State | Possible Change (depends on ownership decision) | Reason | Governance Status |
|---|---|---|---|---|
| BookProduct | No price | May need optional price (when ratified) | SD-041: books create financial obligations | OPEN |
| BookPackage | No price | May need optional price (when ratified) | Same | OPEN |
| BookPurchaseHistory | Does not exist | New entity | SD-042: purchase history preserved | RATIFIED (direction) |
| Finance bridge | Does not exist | May need new integration | SD-041: books create obligations | OPEN |

### 5.5 Group / Academic Configuration — may require changes

| Area | Current State | Possible Change (depends on ownership decision) | Reason | Governance Status |
|---|---|---|---|---|
| Group pricing | Not implemented | Add operational pricing | ADR-044: Group owns pricing | OPEN |

### 5.6 Workflow — NO CHANGE

The Workflow BC coordinates process/authorization. No changes required for Study Dues.

---

## 6. Event Flow Analysis

### Current Flow (V1 — implemented)

```
Enrollment Activated
    → StudyContractRequested (emitted by Enrollment)
    → FinancialContract Created (consumed by Finance)
    → Invoice Issued (auto with contract)
    → Payment Recorded (operator action)
    → Invoice Settled (when balance = 0)
```

### Illustrative Candidate Flow (V1.1 — NOT RATIFIED)

```
Enrollment Activated
    → StudyContractRequested (emitted by Enrollment)
    → FinancialContract Created (consumed by Finance)
    → Invoice Issued (auto with contract)
    → Payment Recorded (operator action)
    → [Payment Allocated] (if multi-child — DEFERRED)
    → [Lesson Entitlement Created] (depends on ownership decision)
    → Attendance Recorded (operator action)
    → [Entitlement Consumed] (depends on ownership decision)
    → [Carry-Over Computed] (at period end — OPEN)
    → [Outstanding Computed] (by Finance — blocked by GD-1)
```

**This flow is illustrative only and NOT an approved architecture.** The bracketed transitions depend on unresolved governance decisions:
- payment → entitlement (ownership and mechanism TBD)
- allocation → entitlement (DEFERRED)
- attendance → consumption (ownership and mechanism TBD)
- period close → carry-over (OPEN — period definition TBD)
- outstanding balance calculation (blocked by GD-1)

**Key insight:** The Study Dues model requires coordination between Finance, Enrollment, and Attendance BCs. No single BC owns the entire flow. The ownership and event contracts are TBD.

---

## 7. Architectural Constraints

### 7.1 Finance Must NOT Own

- Academic enrollment state
- Attendance state
- Lesson entitlement (if assigned to Enrollment BC)
- Book catalog/configuration
- Student identity

### 7.2 Attendance Must NOT Own

- Financial truth
- Monetary amounts
- Payment state
- Billing Account

### 7.3 Books Must NOT Own

- Payment truth
- Financial obligations
- Invoice lifecycle
- Payment allocation
- Ledger

### 7.4 Enrollment Must NOT Own

- Monetary truth (Finance owns this)
- Attendance records (Attendance owns this)
- Book catalog (Books own this)

### 7.5 No Duplicate Sources of Truth

Each concept must have exactly ONE owner. Other BCs may read/reference but must not create or mutate.

---

## 8. Integration Points

### 8.1 Finance ↔ Enrollment

| Direction | Concept | Mechanism |
|---|---|---|
| Enrollment → Finance | Study contract request | `StudyContractRequested` event |
| Finance → Enrollment | Contract status | Reference only (Finance reads enrollment_id) |
| Finance → Enrollment (V1.1) | Entitlement notification | Event (when ratified) |

### 8.2 Finance ↔ Attendance

| Direction | Concept | Mechanism |
|---|---|---|
| Attendance → Finance (V1.1) | Entitlement consumption | Event (when ratified) |
| Finance → Attendance | None (current) | — |

### 8.3 Finance ↔ Books

| Direction | Concept | Mechanism |
|---|---|---|
| Books → Finance (V1.1) | Book obligation | Event (when ratified) |
| Finance → Books | None (current) | — |

### 8.4 Enrollment ↔ Attendance

| Direction | Concept | Mechanism |
|---|---|---|
| Enrollment → Attendance | Enrollment identity | `enrollment_id` FK |
| Attendance → Enrollment (V1.1) | Entitlement consumption | Event (when ratified) |

---

## 9. Migration Impact

### 9.1 Database Changes That May Be Required (when ratified)

**Note:** Persistence location is TBD after the Lesson Entitlement ownership ADR. No specific columns are prescribed — the rows below identify candidate impact areas only.

| Table | Possible Change (conditional on ownership) | Reason |
|---|---|---|
| (TBD — ownership-dependent) | Persistence location for lesson entitlement | SD-012: entitlement tracking. **Persistence location TBD after Lesson Entitlement ownership ADR.** |
| `financial_contracts` | May need entitlement reference | SD-005: obligation ↔ entitlement link |
| `payments` | May need to remove overpayment rejection | SD-009: prepayment allowed |
| `book_products` | May need optional price field | SD-041: books create obligations |
| New: `billing_accounts` | New table | SD-038: family billing (when ratified) |
| New: `payment_allocations` | New table | SD-040: multi-child allocation (when ratified) |
| New: `book_purchase_history` | New table | SD-042: historical preservation |

### 9.2 No Migration Required for

- Attendance status model (already correct)
- Group assignment history (already correct)
- Financial contract structure (until entitlement is ratified)

---

## 10. Open Architecture Questions

| # | Question | Business Truth | Architecture Decision Required |
|---|---|---|---|
| 1 | Which BC owns Lesson Entitlement? | CONFIRMED (entitlement exists) | YES — Finance vs Enrollment vs Attendance vs new BC |
| 2 | How does entitlement transfer on group change? | CONFIRMED (transfers as-is) | YES — mechanism design |
| 3 | How does entitlement transfer on subject change? | CONFIRMED (transfers + possible difference) | YES — fee comparison + entitlement migration |
| 4 | How is carry-over computed at period end? | CONFIRMED (carry-over exists) | YES — period definition + balance computation |
| 5 | How does prepayment interact with FinancialContract? | CONFIRMED (prepayment allowed) | YES — contract/amount model change |
| 6 | What is the Billing Account entity shape? | CONFIRMED (family billing exists) | YES — entity design + ownership |
| 7 | How does Payment Allocation work? | PRODUCT VISION (deferred) | MAYBE — only if family model is restored |
| 8 | Is GD-1 (billing cadence) resolved? | OPEN (not established) | YES — blocks outstanding, entitlement balance |

---

## 11. Recommended Next Steps

1. **Record formal governance for confirmed business rules** — The owner/MAS business truth is established for 39 of 43 rules. Formal ADR or governance recording is needed for the 20 rules classified as RATIFICATION NEEDED.
2. **Resolve Lesson Entitlement ownership** — Architecture Decision required (Finance vs Enrollment vs Attendance vs new BC)
3. **Resolve GD-1 (billing cadence)** — Board decides monthly vs one-shot (blocks outstanding, entitlement balance computation)
4. **Resolve Billing Account model** — Board decides entity shape and ownership
5. **Then** produce a detailed Technical Design for V1.1
6. **Then** implementation begins

---

## 12. Implementation Status

**NO IMPLEMENTATION AUTHORIZED.**

This document is a governance artifact. No code, no migrations, no schema changes, no API changes, no test changes.

The next implementation phase will only begin after:
1. Formal governance ratification of confirmed business rules (ADR or equivalent)
2. Architecture Decision for Lesson Entitlement ownership
3. Resolution of GD-1 (billing cadence) if entitlement balance computation is needed
4. Explicit approval of both:
   - STUDY_DUES_BUSINESS_TRUTH.md
   - STUDY_DUES_ARCHITECTURE_REVIEW.md
