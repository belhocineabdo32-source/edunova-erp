# I-004 Architecture Board Decision 0 — Sufficiency Governance Path

**Document Type:** Architecture Board Decision
**Scope:** I-004 Sufficiency Governance
**Decision:** Decision 0
**Decision Authority:** Architecture Board
**Implementation Authorization:** NOT GRANTED — Decision 0 does NOT authorize implementation
**Status:** BOARD DECISION — PATH B SELECTED (2026-09-20)

**This document is a governance decision record.** It records the decision surface for Decision 0. Decision 0 = PATH B was selected by the Project Owner on 2026-09-20. It does not implement anything. It does not modify source code, tests, migrations, or existing governance documents.

---

## 1. Metadata

| Field | Value |
|-------|-------|
| Document type | Architecture Board Decision |
| Scope | I-004 Sufficiency Governance |
| Decision | Decision 0 — Sufficiency Governance Path |
| Decision authority | Architecture Board |
| Implementation authorization | NOT GRANTED — Decision 0 does NOT authorize implementation |
| Status | BOARD DECISION — PATH B SELECTED (2026-09-20) |
| Governing inputs | I-004 Sufficiency Condition Governance Decision Proposal, Revision 2; I-004 Decision 0 Path Analysis |
| Files modified by this document | None |

---

## 2. Governance Preconditions

The following governance facts are fixed and must not be changed by this decision:

| Decision | Source | Status |
|----------|--------|--------|
| Enrollment owns LessonEntitlement | ADR-046 | RATIFIED |
| Finance owns Monetary Truth | ADR-035 | FROZEN |
| Group provides session-configuration input | ADR-047 / SD-026-A | APPROVED |
| No universal price→session formula | ADR-047 / SD-026-B | APPROVED |
| Payment amount confirms financial basis; does NOT derive session count | ADR-047 / SD-026-C | APPROVED |
| 15 deferred sub-cases (partial payment, discount, refund, prepayment allocation, bonus, trial, manual, cancellation effect, etc.) | ADR-047 / SD-026-D | APPROVED DEFERMENT |
| Gate 1: Finance supplies financial facts; Enrollment determines entitlement state | Gate 1 Board Decision | APPROVED |
| Finance facts cross boundary: payment existence, enrollment association, applicable invoice financial state | Integration Contract Decision Proposal §5.2 | APPROVED |
| Duplicate facts must not cause duplicate truth | Integration Contract Decision Proposal §11 | APPROVED |
| Failure to propagate must not cause permanent divergence | Integration Contract Decision Proposal §13 | APPROVED |

**What remains open:**

| Question | Status |
|----------|--------|
| Under what exact conditions are Finance facts sufficient for entitlement creation? | **OPEN / BLOCKING** |
| How does invoice financial state participate in sufficiency? | **OPEN** |
| How are multiple PaymentRecorded events for the same enrollment handled? | **OPEN** |
| What is the relationship between Group session configuration and the sufficiency decision? | **OPEN** |
| What happens when an existing entitlement is already present? | **OPEN** |
| Can the sufficiency condition be finalized without resolving SD-026-D? | **OPEN / BLOCKING** |

**I-004 implementation remains NOT AUTHORIZED.**

**The exact sufficiency condition remains OPEN and is the subject of I-004.**

---

## 3. Decision 0 Question

> **Should the Architecture Board resolve the Sufficiency Condition independently now (Path A), or resolve SD-026-D first and then return to Sufficiency (Path B)?**

This is a governance meta-decision. It does not itself define the sufficiency condition. It determines the governance sequence within which the sufficiency condition will be defined.

Decision 1 (Sufficiency Predicate) is BLOCKED until Decision 0 is resolved.

---

## 4. Decision Options

### Path A — Resolve Sufficiency While SD-026-D Remains Deferred

**Facts established by the Sufficiency Governance Proposal, Revision 2:**

- Sufficiency may be defined while SD-026-D remains deferred, provided the predicate genuinely does not determine partial-payment behavior.
- Deferred cases (including partial payment and invoice cancellation) must remain OUTSIDE CURRENT SUFFICIENCY DECISION — not SUFFICIENT, not NOT SUFFICIENT.
- Model Alpha is NOT ELIGIBLE under Path A (PaymentRecorded includes partial payments; resolves SD-026-D).
- Model Beta is NOT ELIGIBLE under Path A (`NOT CANCELLED` evaluates CANCELLED as NOT SUFFICIENT, resolving a deferred case; includes PARTIALLY_PAID as qualifying, resolving partial-payment sufficiency; any restriction to exclude PARTIALLY_PAID evaluates it as NOT SUFFICIENT, also resolving SD-026-D).
- Model Gamma is NOT ELIGIBLE under Path A (PaymentRecorded includes partial payments; resolves SD-026-D).
- Model Delta is NOT ELIGIBLE under Path A (invoice state = PAID evaluates PARTIALLY_PAID as NOT SUFFICIENT; resolves SD-026-D).
- No concrete invoice-state restriction may be used to implicitly resolve deferred cases.
- A theoretical alternative predicate may be defined that genuinely leaves deferred cases outside the current decision domain.

### Path B — Resolve SD-026-D First, Then Resolve Sufficiency

**Facts established by the Sufficiency Governance Proposal, Revision 2:**

- The relevant SD-026-D governance dependency (partial payment → entitlement behavior) is resolved before the sufficiency predicate is defined.
- Resolving one SD-026-D sub-case does not automatically resolve every other deferred sub-case (discount, refund, reversal, cancellation effect, multi-period prepayment quantity, bonus, trial, manual remain deferred unless separately decided).
- After SD-026-D resolution, the sufficiency predicate can incorporate that governance result.
- After the relevant SD-026-D sub-case(s) are formally resolved, the affected models may become eligible for consideration, subject to the remaining governance constraints and any other unresolved SD-026-D sub-cases on which their predicates depend.
- Choosing Path B does NOT itself resolve SD-026-D — it establishes the prerequisite that SD-026-D must be resolved first.

---

## 5. Decision Record

| Decision | Status |
|----------|--------|
| **Decision 0** | **PATH B SELECTED (2026-09-20)** |
| Path A | NOT SELECTED |
| Path B | **SELECTED** |
| Sufficiency Predicate (Decision 1) | BLOCKED (awaiting SD-026-D resolution) |
| SD-026-D | DEFERRED (not resolved by this decision) |
| Implementation | NOT AUTHORIZED |

---

## 6. Required Board Decision

**Board Decision:**

> **PATH B — SELECTED (2026-09-20)**

Possible values:

| Value | Meaning |
|-------|---------|
| PATH A — APPROVED | Board selects Path A; sufficiency governance proceeds while SD-026-D remains deferred |
| **PATH B — APPROVED** | **Board selects Path B; SD-026-D governance precedes sufficiency governance** |
| DEFERRED — FURTHER GOVERNANCE REQUIRED | Board has not yet decided; decision surface recorded; governance work pending |

This is NOT a recommendation. It records that the Project Owner selected Path B on 2026-09-20.

---

## 7. Consequences of Each Decision

### 7.1 Path A Consequences

If the Board selects Path A:

- Sufficiency governance proceeds while SD-026-D remains deferred.
- The predicate must preserve the deferred decision domain — partial payment and invoice cancellation must remain OUTSIDE CURRENT SUFFICIENCY DECISION.
- The predicate may be narrower than operationally ideal, covering fewer cases than would be covered under Path B.
- I-004 implementation remains unauthorized until the sufficiency predicate is defined, all required downstream governance decisions are formally approved, and implementation authorization is separately granted.

### 7.2 Path B Consequences

If the Board selects Path B:

- SD-026-D governance work precedes sufficiency governance.
- The Board must resolve the partial payment → entitlement sub-case (and potentially other deferred sub-cases) through a governance artifact before the sufficiency predicate can be defined.
- Sufficiency later incorporates whatever governance result is formally approved.
- I-004 implementation remains unauthorized until SD-026-D is resolved, the sufficiency predicate is defined, all required downstream governance decisions are formally approved, and implementation authorization is separately granted.

---

## 8. Non-Decisions

This decision record explicitly preserves the following as NOT DECIDED:

| Non-Decision | Status |
|-------------|--------|
| Implementation authorization | NOT GRANTED |
| Universal amount → lesson formula | NOT PERMITTED (SD-026-B) |
| PaymentRecorded automatically implies entitlement creation | NOT ASSUMED |
| Partial-payment treatment | DEFERRED (SD-026-D) |
| Refund → entitlement effect | DEFERRED (SD-026-D) |
| Reversal → entitlement effect | DEFERRED (SD-026-D) |
| Discount → entitlement effect | DEFERRED (SD-026-D) |
| Invoice cancellation → entitlement effect | DEFERRED (SD-026-D) |
| Multi-period prepayment quantity/allocation | DEFERRED (SD-026-D) |
| Bonus / trial / manual entitlement paths | DEFERRED (SD-026-D) |
| Multiple payment handling | OPEN (not addressed by SD-026-D) |
| Existing entitlement outcome | OPEN (not addressed by SD-026-D) |
| SD-034 subject-change price difference | GOVERNANCE REQUIRED (separate gate) |
| GD-1 billing cadence | UNRESOLVED |
| Billing Account (SD-038) | DEFERRED |
| Payment Allocation (SD-040) | DEFERRED |
| Changes to ADR-046 | NOT PERMITTED (RATIFIED) |
| Changes to ADR-047 | NOT PERMITTED (RATIFIED) |
| Changes to ADR-035 | NOT PERMITTED (FROZEN) |
| Changes to Integration Contract Governance | NOT PERMITTED (APPROVED) |

**Finance remains sole owner of monetary truth.** **Enrollment remains sole owner of entitlement truth.** This decision does not alter either ownership boundary.

---

## 9. Next Governance Step

After Architecture Board Decision 0 is formally resolved, proceed only with the governance work belonging to the selected path. Do not begin I-004 implementation until the Sufficiency Condition and all required downstream governance decisions are formally approved and implementation authorization is separately granted.

---

## 10. Final Status

**Decision 0 = PATH B SELECTED (2026-09-20).** This document records the decision surface. The Project Owner selected Path B.

### What Decision 0 = PATH B means

- SD-026-D partial-payment governance dependency must be resolved before the sufficiency predicate is defined.
- This is a governance sequencing decision. It does NOT resolve SD-026-D itself.
- The Project Owner must issue a separate governance artifact to resolve the SD-026-D partial-payment sub-case.

### What Decision 0 = PATH B does NOT mean

- It does NOT ratify or resolve SD-026-D. SD-026-D remains DEFERRED.
- It does NOT define the sufficiency predicate. Decision 1 remains BLOCKED.
- It does NOT authorize I-004 implementation. Implementation remains NOT AUTHORIZED.
- It does NOT alter Finance/Enrollment ownership boundaries.
- It does NOT modify any historical ADR or governance decision.

| Element | Status |
|---------|--------|
| Decision 0 | **PATH B SELECTED (2026-09-20)** |
| Path A | NOT SELECTED |
| Path B | **SELECTED** |
| Sufficiency Predicate | BLOCKED (awaiting SD-026-D resolution) |
| SD-026-D | DEFERRED (not resolved by this decision) |
| I-004 Implementation | NOT AUTHORIZED |
| This decision record | DECIDED — PATH B SELECTED |

---

**Document version:** 1.1
**Author:** hawiyat-composer v2.0 (original); governance documentation update 2026-09-20
**Date:** 2026-09-15 (original); 2026-09-20 (Decision 0 recorded)
**Status:** BOARD DECISION — PATH B SELECTED
**Previous documents:** I-004 Sufficiency Condition Governance Decision Proposal, Revision 2; I-004 Decision 0 Path Analysis
**Next action:** Project Owner resolves SD-026-D partial-payment sub-case through a governance artifact, then proceeds with sufficiency predicate definition (Decision 1).
