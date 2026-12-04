# ADR-047 — Fee → Lesson Entitlement Mapping

**Status:** RATIFIED — ARCHITECTURE BOARD APPROVED
**Date:** 2026-09-14
**Mode:** GOVERNANCE / ARCHITECTURE DECISION DOCUMENT ONLY — NO IMPLEMENTATION
**Prerequisites:** ADR-046 (RATIFIED), ADR-044 (RATIFIED), ADR-035 (FROZEN), STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md (BOARD-READY AFTER HARDENING), STUDY_DUES_SD026_BOARD_DECISION_PROPOSAL.md
**Note:** ADR-045 (Generic Document & Report Generation Engine) is an existing, unrelated ADR. It is not modified by this document.

---

## 1. Context

ADR-046 has been ratified. Enrollment BC owns Lesson Entitlement and its lifecycle. Finance BC owns Monetary Truth. Group BC owns Operational Pricing Configuration.

The SD-026 governance analysis has been completed and hardened. The Architecture Board has been presented with a Board Decision Proposal containing four governance decisions (SD-026-A through SD-026-D).

This ADR formally records the Architecture Board's decision on the Fee → Lesson Entitlement Mapping — the governed rule that determines how payment translates into entitlement session count.

---

## 2. Decision Question

**What business rule governs the relationship between financial obligation/payment and lesson entitlement?**

Specifically:

- **SD-026-A:** What is the source/input for the entitlement session count?
- **SD-026-B:** Should there be a universal mathematical formula converting payment amount to session count?
- **SD-026-C:** Does payment amount mathematically determine entitlement count?
- **SD-026-D:** Which sub-cases are explicitly deferred to future governance gates?

---

## 3. Established Business Truth

The following business truths are CONFIRMED and are NOT reopened by this ADR.

| ID | Rule | Status |
|---|---|---|
| SD-001 | Normal study fee = 1750 DA per subject (business example) | CONFIRMED — NOT a universal formula |
| SD-002 | Normal entitlement = 8 lessons (business example) | CONFIRMED — NOT a universal rule |
| SD-009 | Prepayment is allowed | CONFIRMED |
| SD-012 | Standard paid entitlement requires authoritative financial basis | CONFIRMED |
| SD-013 | Entitlement is scoped to the relevant subject enrollment | CONFIRMED |
| SD-014 | Entitlement is per-subject, not student-global | CONFIRMED |
| SD-019 | Prepayment creates entitlement | CONFIRMED |
| SD-020 | Prepayment may cover multiple periods | CONFIRMED |
| SD-021 | Prepayment amount examples are non-normative | CONFIRMED |
| SD-022 | Unused entitlement carries over | CONFIRMED |
| SD-023 | Carry-over across periods | CONFIRMED |
| SD-024 | Session counts vary by period | CONFIRMED |
| SD-031 | Group change transfers entitlement | CONFIRMED |
| SD-033 | Subject change transfers applicable entitlement | CONFIRMED |

**The 1750 DA = 8 lessons relationship** is a BUSINESS EXAMPLE from MAS Academy's operational model. It is NOT a universal mathematical formula, NOT a pricing rule, NOT an entitlement rule, and NOT a governed invariant. Different Groups may have different session counts and prices.

---

## 4. Decision

### 4.1 SD-026-A — Source of Entitlement Count

**Decision: A1 — APPROVED**

The source/input for standard paid entitlement count is the applicable Group session-configuration input for the relevant offering/period, while Enrollment owns and applies the entitlement-creation rule.

**Boundary:**

| Role | Bounded Context |
|---|---|
| Configuration input provider | Group |
| Financial fact provider | Finance |
| Entitlement rule owner/applier | Enrollment |

Group provides configuration inputs. Finance establishes authoritative financial facts. Enrollment owns and applies the governed entitlement-creation rule.

### 4.2 SD-026-B — Universal Price → Session Formula

**Decision: B1 — APPROVED**

There is NO universal mathematical formula converting payment amount into lesson-session count.

The historical 1750 DA = 8 lessons relationship is NOT a universal governed formula. Entitlement count comes from Group configuration input, not from a mathematical derivation of payment amount.

### 4.3 SD-026-C — Role of Payment Amount

**Decision: C1 — APPROVED**

Payment amount does NOT mathematically derive entitlement session count.

Finance establishes the authoritative financial basis/fact. Enrollment determines entitlement according to the governed rule and applicable Group configuration inputs. Payment amount confirms the financial basis; it does not mathematically derive the session count.

### 4.4 SD-026-D — Explicitly Deferred Cases

**Decision: D1 — APPROVED DEFERMENT**

The following remain explicitly OPEN / DEFERRED and are NOT resolved by ADR-047. They are deferred to future governance gates.

---

## 5. Ownership / Boundary

### 5.1 Ownership Preserved by This ADR

| Bounded Context | Authoritative For | Source |
|---|---|---|
| **Enrollment** | Lesson Entitlement, Entitlement Balance, Entitlement Consumption, Carry-Over, Entitlement-creation rule, Enrollment lifecycle, Group Assignment, Subject Enrollment | ADR-046 (RATIFIED) |
| **Finance** | FinancialContract, Invoice, Payment, Refund, Monetary Truth, Financial Settlement, Financial Obligation | ADR-035 (FROZEN) |
| **Group / Academic Configuration** | Operational Pricing Configuration Inputs, Session Configuration for offering/period, Level, Subject, Book Requirements | ADR-044 (RATIFIED) |
| **Attendance** | LearningSession, AttendanceRecord, Attendance Statuses (PRESENT/LATE/ABSENT/EXCUSED) | ADR-032 (APPROVED) |
| **Books** | BookProduct, BookPackage, Book Configuration, Book Catalog, Operational Purchase History | ADR-044 (RATIFIED) |

### 5.2 Conceptual Boundary — Ratified

```
GROUP
  provides configuration inputs:
    - applicable session count for the offering/period
    - operational price for the offering/period
         │
         ▼
FINANCE
  establishes authoritative financial facts:
    - financial obligation
    - payment existence
    - payment amount
    - payment → enrollment association
         │
         ▼
ENROLLMENT
  owns and applies the governed entitlement-creation rule:
    - reads Group configuration inputs
    - receives financial fact from Finance
    - creates lesson entitlement with session count
    - manages entitlement lifecycle
         │
         ▼
LESSON ENTITLEMENT
  - session count for subject enrollment
  - consumed by attendance
  - carried over across periods
  - transferred on group/subject change
```

### 5.3 What This Boundary Means

| Concept | Provider/Owner | Role |
|---|---|---|
| Group session count | Group | Configuration input |
| Group operational price | Group | Configuration input |
| Financial obligation | Finance | Authoritative financial fact |
| Payment existence | Finance | Authoritative financial fact |
| Payment amount | Finance | Authoritative financial fact |
| Entitlement-creation rule | Enrollment | Owned and applied |
| Entitlement session count | Enrollment | Created by applying the rule |
| Entitlement balance | Enrollment | Maintained by Enrollment |
| Entitlement consumption | Enrollment | Applied on attendance events |

### 5.4 What This Boundary Does NOT Mean

| Incorrect Formulation | Why It Is Wrong |
|---|---|
| "Group owns the payment-to-session mapping" | Group provides inputs; Enrollment owns the rule |
| "Group determines entitlement count" | Group provides session configuration input; Enrollment applies the rule |
| "Payment amount determines sessions" | Payment confirms financial basis; entitlement count comes from configuration input |
| "Finance computes entitlement" | Finance owns monetary truth, not session counts |
| "Price determines sessions" | Group provides price as configuration input; entitlement count comes from session configuration |

---

## 6. Business Rules Ratified

The following business rules are RATIFIED by this ADR:

| Rule | Description |
|---|---|
| **R-1** | The entitlement count for a standard paid subject enrollment is determined using the applicable Group session-configuration input for the relevant offering/period. |
| **R-2** | Enrollment owns and applies the entitlement-creation rule. Group provides configuration inputs. Finance establishes authoritative financial facts. |
| **R-3** | There is no universal mathematical formula converting payment amount to entitlement session count. |
| **R-4** | Payment amount confirms the financial basis for standard paid entitlement creation. It does not mathematically derive the session count. |
| **R-5** | The 1750 DA = 8 lessons relationship is a business example, not a universal governed formula. |
| **R-6** | Entitlement count may vary by Group configuration input and period. |
| **R-7** | Group change transfers existing entitlement as-is (SD-031). The entitlement-creation rule is not re-applied on group change. |
| **R-8** | Subject change transfers the applicable remaining entitlement according to the governed subject-change rules; the entitlement-creation rule is not re-applied (SD-033). |
| **R-9** | Carry-over is separate from entitlement creation (SD-022, SD-023). Carry-over does not re-apply the entitlement-creation rule. |
| **R-10** | Standard paid entitlement requires an authoritative financial basis from Finance (SD-012). |

---

## 7. Explicit Non-Decisions

This ADR explicitly DOES NOT decide the following. Each is called out to prevent accidental resolution.

### 7.1 Business Rules — NOT Decided

| # | Non-Decision | Status |
|---|---|---|
| ND-1 | Partial payment → entitlement behavior | OPEN — deferred to V1.1 governance gate |
| ND-2 | Discount → entitlement effect | OPEN — deferred to V1.1 governance gate |
| ND-3 | Refund → entitlement effect | OPEN — deferred to V1.1 governance gate (after ADR-040 refund semantics are clear) |
| ND-4 | Multi-period prepayment entitlement quantity/allocation | NOT DECIDED — requires future governance decision |
| ND-5 | Bonus entitlement paths | NOT DECIDED — non-standard entitlement path; requires future governance |
| ND-6 | Trial / free entitlement paths | NOT DECIDED — non-standard entitlement path; requires future governance |
| ND-7 | Manual entitlement adjustment paths | NOT DECIDED — non-standard entitlement path; requires future governance |
| ND-8 | Carry-over limits / mechanics (where still unresolved) | OPEN — exact limits/mechanics remain subject to future governance decision under Enrollment ownership |
| ND-9 | Minimum payment threshold for entitlement | OPEN — requires future governance decision |
| ND-10 | Unjustified absence → entitlement behavior | OPEN (SD-017) |
| ND-11 | Variable-session period charging rule | OPEN (SD-025) |
| ND-12 | Subject-change price-difference calculation | GOVERNANCE REQUIRED (SD-034) |
| ND-13 | GD-1 billing cadence / period mechanics | UNRESOLVED |
| ND-14 | Billing Account interaction with entitlement | DEFERRED (SD-038) |
| ND-15 | Payment Allocation interaction with entitlement | DEFERRED (SD-040) |
| ND-16 | Entitlement expiration or validity period | NOT DECIDED |
| ND-17 | Entitlement for a period with zero sessions | NOT DECIDED |
| ND-18 | Entitlement when student is newly enrolled mid-period | NOT DECIDED |
| ND-19 | Entitlement when enrollment is cancelled mid-period | NOT DECIDED |
| ND-20 | Entitlement when Group configuration changes mid-period | NOT DECIDED |
| ND-21 | Entitlement when student transfers groups mid-period | NOT DECIDED |
| ND-22 | Entitlement when payment is reversed | NOT DECIDED |
| ND-23 | Entitlement when invoice is cancelled | NOT DECIDED |
| ND-24 | Entitlement for multiple subjects from single payment | NOT DECIDED (SD-010 DEFERRED) |

### 7.2 Technical Implementation — NOT Decided

| # | Non-Decision |
|---|---|
| ND-25 | Database schema or aggregate design |
| ND-26 | Repository design |
| ND-27 | API design |
| ND-28 | Command design |
| ND-29 | Event design / payloads |
| ND-30 | Integration mechanism (sync/async, broker, outbox/inbox) |
| ND-31 | Transaction choreography |
| ND-32 | Retry or idempotency implementation |
| ND-33 | Migration strategy |
| ND-34 | UI design |
| ND-35 | Reporting implementation |

---

## 8. Consequences

### 8.1 Positive Consequences

| Consequence | Explanation |
|---|---|
| No universal price/session formula | Avoids hard-coding 1750 DA = 8 lessons or any fixed rate |
| Preserves BC boundaries | Group provides inputs, Finance provides facts, Enrollment owns the rule |
| Per-Group flexibility | Different Groups can have different session counts and prices |
| Monetary truth stays in Finance | Finance does not compute session counts |
| Entitlement truth stays in Enrollment | Enrollment owns the complete entitlement lifecycle |
| Supports future evolution | New pricing models and Group types can be added without changing the governance model |
| Consistent with MAS evidence | Reflects the actual MAS business model |

### 8.2 Constraints

| Constraint | Status |
|---|---|
| Partial payment requires governance | OPEN — future gate |
| Prepayment allocation requires governance | NOT DECIDED — future gate |
| Discount effect requires governance | OPEN — future gate |
| Refund effect requires governance | OPEN — future gate |
| Non-standard entitlement paths require governance | NOT DECIDED — future gate |
| Billing Account expansion remains separate | DEFERRED (SD-038) |
| Payment Allocation expansion remains separate | DEFERRED (SD-040) |

---

## 9. Relationship to ADR-044

ADR-044 (RATIFIED) establishes that Group owns Operational Pricing Configuration.

ADR-047 is fully compatible with ADR-044:

- ADR-047 uses Group's operational configuration as the input source for entitlement count — this is within ADR-044's boundary
- ADR-047 does NOT transfer any pricing/configuration authority from Group to Enrollment or Finance
- ADR-047 does NOT weaken Group's ownership of operational pricing/configuration

ADR-044 remains the authoritative decision for Group operational pricing/configuration ownership.

---

## 10. Relationship to ADR-046

ADR-046 (RATIFIED) establishes that Enrollment BC owns Lesson Entitlement and its lifecycle.

ADR-047 is fully compatible with ADR-046:

- ADR-047 specifies HOW Enrollment creates entitlement (using Group configuration inputs and Finance financial facts) — this is within ADR-046's ownership boundary
- ADR-047 does NOT transfer entitlement ownership from Enrollment to Group or Finance
- ADR-047 does NOT weaken Enrollment's ownership of entitlement, entitlement balance, consumption, carry-over, or transfer semantics

ADR-046 remains the authoritative decision for Lesson Entitlement ownership.

---

## 11. Relationship to Gate 1

The Gate 1 governance proposal establishes the proposed principle that:

> **Finance establishes authoritative financial facts.**
> **Enrollment determines entitlement state according to governed rules.**

ADR-047 does not ratify or replace the Gate 1 decision. It records the independently ratified SD-026 decisions and adds the approved configuration-input rule for entitlement creation.

> **Group provides configuration inputs (session count, operational price).**
> **Finance establishes the authoritative financial fact (payment).**
> **Enrollment owns and applies the entitlement-creation rule.**

Gate 1 remains a separate governance decision and must be formally approved before the Integration Contract Governance gate proceeds.

---

## 12. Deferred Governance

The following governance items are explicitly deferred by this ADR. They are NOT rejected — they are recognized as requiring future governance decisions.

| Item | Status | Disposition |
|---|---|---|
| Partial payment → entitlement | OPEN | DEFER to V1.1 governance gate |
| Discount → entitlement | OPEN | DEFER to V1.1 governance gate |
| Refund → entitlement | OPEN | DEFER to V1.1 governance gate |
| Multi-period prepayment allocation | NOT DECIDED | DEFER to future governance gate |
| Bonus entitlement paths | NOT DECIDED | DEFER to future governance |
| Trial / free entitlement paths | NOT DECIDED | DEFER to future governance |
| Manual adjustment paths | NOT DECIDED | DEFER to future governance |
| Carry-over limits/mechanics | OPEN | DEFER — exact limits/mechanics remain subject to future governance decision under Enrollment ownership |
| Minimum payment threshold | OPEN | DEFER to future governance |
| Unjustified absence behavior | OPEN (SD-017) | DEFER to SD-017 governance gate |
| Variable-session period charging | OPEN (SD-025) | DEFER to SD-025 governance gate |
| Subject-change price difference | GOVERNANCE REQUIRED (SD-034) | DEFER to separate governance track |
| GD-1 billing cadence | UNRESOLVED | DEFER to GD-1 governance gate |
| Billing Account | DEFERRED (SD-038) | Remains DEFERRED |
| Payment Allocation | DEFERRED (SD-040) | Remains DEFERRED |

---

## 13. Implementation Boundary

This ADR is a GOVERNANCE decision document only. It does NOT define:

- Database schema or aggregate design
- Repository design
- API design
- Command design
- Event design or payloads
- Integration mechanism (sync/async, broker, outbox/inbox)
- Transaction choreography
- Retry or idempotency implementation
- Migration strategy
- UI design
- Reporting implementation

These belong to downstream governance and implementation decisions.

---

## 14. Board Decision Record

| Decision | Board Verdict | Date |
|---|---|---|
| SD-026-A — Source of Entitlement Count | **A1 — APPROVED** | 2026-09-14 |
| SD-026-B — Universal Price → Session Formula | **B1 — APPROVED** (no universal formula) | 2026-09-14 |
| SD-026-C — Role of Payment Amount | **C1 — APPROVED** (payment confirms basis, does not derive count) | 2026-09-14 |
| SD-026-D — Explicitly Deferred Cases | **D1 — APPROVED DEFERMENT** | 2026-09-14 |

**Source proposal:** `governance/STUDY_DUES_SD026_BOARD_DECISION_PROPOSAL.md`

**Source analysis:** `governance/STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md`

---

## 15. Final Status

```
╔══════════════════════════════════════════════════════════════════════════╗
║                                                                        ║
║   ADR-047 — RATIFIED — ARCHITECTURE BOARD APPROVED                     ║
║   Fee → Lesson Entitlement Mapping                                     ║
║   Date: 2026-09-14                                                     ║
║                                                                        ║
║   Board Decisions:                                                     ║
║   SD-026-A = A1 APPROVED — Group config input; Enrollment owns rule   ║
║   SD-026-B = B1 APPROVED — No universal price/session formula         ║
║   SD-026-C = C1 APPROVED — Payment confirms basis, not count          ║
║   SD-026-D = D1 APPROVED — Deferred cases acknowledged                ║
║                                                                        ║
║   Boundary:                                                            ║
║   Group = configuration input provider                                 ║
║   Finance = financial fact provider                                    ║
║   Enrollment = entitlement rule owner/applier                          ║
║                                                                        ║
║   ADR-046: UNCHANGED — Enrollment owns Lesson Entitlement             ║
║   ADR-044: UNCHANGED — Group owns operational pricing/config          ║
║   ADR-035: UNCHANGED — Finance owns monetary truth                    ║
║                                                                        ║
║   No implementation authorized                                         ║
║   No code modified                                                     ║
║                                                                        ║
╚══════════════════════════════════════════════════════════════════════════╝
```
