# I-004 Decision 0 — Sufficiency Governance Path

**Document Type:** Governance Decision Record
**Scope:** I-004 Sufficiency Governance
**Decision:** Decision 0
**Decision Authority:** Project Owner — Operative Architecture Authority
**Status:** DECIDED — PATH B SELECTED (2026-09-20)
**Implementation Authorization:** NOT GRANTED — Decision 0 does NOT authorize implementation

**This document is a governance decision record.** It records the decision surface for Decision 0 and the Project Owner's selection of Path B (2026-09-20). It does not implement anything. It does not modify source code, tests, migrations, or existing governance documents.

---

## 1. Metadata

| Field | Value |
|-------|-------|
| Document type | Governance Decision Record |
| Scope | I-004 Sufficiency Governance |
| Decision | Decision 0 — Sufficiency Governance Path |
| Decision authority | Project Owner — Operative Architecture Authority |
| Authority basis | `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15) |
| Implementation authorization | NOT GRANTED — Decision 0 does NOT authorize implementation |
| Status | DECIDED — PATH B SELECTED (2026-09-20) |
| Governing inputs | I-004 Sufficiency Condition Governance Decision Proposal, Revision 2; I-004 Decision 0 Path Analysis |
| Files modified by this document | None |

---

## 2. Authority Basis

This decision is issued under the EduNova Governance Authority Model established by `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED, Effective Date 2026-09-15).

That decision established:

- **Project Owner = Operative Architecture Authority** for EduNova
- Project Owner may approve architecture decisions within EduNova scope
- Project Owner may ratify governance/design decisions unless explicitly delegated
- Project Owner may issue separate Implementation Authorization Acts
- Implementation authorization is NOT implied by architecture approval or governance ratification

**This decision is issued by the Project Owner in the capacity of Operative Architecture Authority.**

Historical governance documents that reference "Architecture Board" are not rewritten or invalidated by this decision. The operative authority for this future decision is the Project Owner under the established governance authority model.

---

## 3. Governance Preconditions

The following governance facts are fixed and must not be changed by this decision:

### 3.1 Fixed Decisions

| Decision | Source | Status |
|----------|--------|--------|
| Enrollment owns LessonEntitlement | ADR-046 | RATIFIED |
| Finance owns Monetary Truth | ADR-035 | FROZEN |
| Group provides session-configuration input | ADR-047 / SD-026-A | APPROVED |
| No universal price→session formula | ADR-047 / SD-026-B | APPROVED |
| Payment amount confirms financial basis; does NOT derive session count | ADR-047 / SD-026-C | APPROVED |
| 15 deferred sub-cases (partial payment, discount, refund, prepayment allocation, bonus, trial, manual, cancellation effect, etc.) | ADR-047 / SD-026-D | APPROVED DEFERMENT |
| Gate 1: Finance supplies financial facts; Enrollment determines entitlement state | Gate 1 Decision | APPROVED |
| Finance facts cross boundary: payment existence, enrollment association, applicable invoice financial state | Integration Contract Decision §5.2 | APPROVED |
| Duplicate facts must not cause duplicate truth | Integration Contract Decision §11 | APPROVED |
| Failure to propagate must not cause permanent divergence | Integration Contract Decision §13 | APPROVED |

### 3.2 Key Governance Principles

| Principle | Source |
|-----------|--------|
| Finance supplies authoritative financial facts | Gate 1, Integration Contract |
| Enrollment determines entitlement state according to governed rules | Gate 1 |
| PaymentRecorded does NOT automatically imply entitlement creation | Gate 1 (INV-03) |
| Finance financial facts ≠ Sufficiency predicate ≠ Entitlement decision ≠ Implementation authorization | Gate 1, Integration Contract, Sufficiency Governance Proposal |

### 3.3 What Remains Open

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

## 4. Decision 0 Question

> **Should EduNova resolve the I-004 Sufficiency Condition independently while SD-026-D remains deferred (Path A), or should EduNova resolve the relevant SD-026-D dependency first and then return to Sufficiency Governance (Path B)?**

This is a governance meta-decision. It does not itself:

- Define the sufficiency predicate
- Resolve SD-026-D
- Decide partial-payment treatment
- Authorize implementation
- Modify Finance/Enrollment ownership
- Modify any historical ADR or governance decision

It determines the governance sequence within which the sufficiency condition will be defined.

Decision 1 (Sufficiency Predicate) is BLOCKED until Decision 0 is resolved.

---

## 5. Path A — Resolve Sufficiency While SD-026-D Remains Deferred

**Description:** Sufficiency may be governed while SD-026-D remains deferred, provided the predicate genuinely does not determine partial-payment behavior.

**What Path A permits:**

- The sufficiency predicate is defined without first resolving SD-026-D
- Partial payment remains OUTSIDE CURRENT SUFFICIENCY DECISION
- The predicate governs only cases whose treatment can be determined without resolving any deferred SD-026-D sub-case

**What Path A requires:**

- Partial payment must remain OUTSIDE CURRENT SUFFICIENCY DECISION — not SUFFICIENT, not NOT SUFFICIENT
- No predicate may silently decide partial-payment sufficiency
- Invoice cancellation treatment cannot be implicitly resolved
- No concrete invoice-state restriction may be used to implicitly resolve deferred cases

**Path A ineligible models (per Sufficiency Governance Proposal, Revision 2):**

All four candidate models — Alpha, Beta, Gamma, Delta — are NOT ELIGIBLE under Path A because each determines sufficiency for cases whose treatment remains deferred under SD-026-D.

**What remains unresolved under Path A:**

- Partial-payment treatment remains deferred
- Invoice cancellation → entitlement effect remains deferred
- The sufficiency predicate may be narrower than operationally ideal
- A theoretical alternative predicate must be defined by the Project Owner

**Implementation status under Path A:**

I-004 implementation remains unauthorized until the sufficiency predicate is defined, all required downstream governance decisions are formally approved, and implementation authorization is separately granted.

---

## 6. Path B — Resolve SD-026-D First, Then Resolve Sufficiency

**Description:** The relevant SD-026-D governance dependency is resolved before the sufficiency predicate is defined.

**What Path B requires:**

- SD-026-D partial-payment sub-case is resolved through a governance artifact before the sufficiency predicate is defined
- This is a governance sequence, not an automatic resolution — choosing Path B does NOT itself resolve SD-026-D
- The Project Owner must issue a separate governance decision for SD-026-D resolution

**What Path B permits:**

- After SD-026-D resolution, the sufficiency predicate can incorporate that governance result
- After the relevant SD-026-D sub-case(s) are formally resolved, the affected models may become eligible for consideration, subject to the remaining governance constraints and any other unresolved SD-026-D sub-cases on which their predicates depend
- The predicate may be more operationally complete, covering more cases

**What remains unresolved even after SD-026-D resolution under Path B:**

- Invoice cancellation → entitlement effect (unless separately resolved)
- Discount → entitlement effect (deferred, SD-026-D)
- Refund → entitlement effect (deferred, SD-026-D)
- Reversal → entitlement effect (deferred, SD-026-D)
- Multi-period prepayment quantity/allocation (deferred, SD-026-D)
- Bonus / trial / manual entitlement paths (deferred, SD-026-D)
- Multiple payment handling (OPEN, not addressed by SD-026-D)
- Existing entitlement outcome (OPEN, not addressed by SD-026-D)

**Implementation status under Path B:**

I-004 implementation remains unauthorized until SD-026-D is resolved, the sufficiency predicate is defined, all required downstream governance decisions are formally approved, and implementation authorization is separately granted.

---

## 7. Comparison

| Dimension | Path A | Path B |
|-----------|--------|--------|
| **Prerequisite governance** | Decision 0 only | Decision 0 + SD-026-D resolution |
| **SD-026-D status during sufficiency governance** | Remains deferred | Resolved before sufficiency governance |
| **Partial payment treatment** | OUTSIDE CURRENT SUFFICIENCY DECISION | Determined by SD-026-D resolution |
| **Invoice cancellation treatment** | Must not be implicitly resolved | May be incorporated if separately resolved |
| **Candidate model eligibility** | All four models (Alpha/Beta/Gamma/Delta) NOT ELIGIBLE | Affected models may become eligible after SD-026-D resolution, subject to remaining constraints |
| **Sufficiency predicate scope** | May be narrower (governs fewer cases) | May be broader (covers more cases) |
| **Additional governance work** | Define alternative predicate that preserves deferral | Resolve SD-026-D partial-payment sub-case (separate governance artifact) |
| **Implementation authorization** | NOT GRANTED — requires later governance gates | NOT GRANTED — requires later governance gates |

---

## 8. Decision Surface

The Project Owner must decide:

**Decision 0:**

> **Path A or Path B?**

### If Path A is selected:

Subsequent governance requirements:

1. Define a sufficiency predicate that genuinely leaves deferred cases outside the current decision domain
2. Decide invoice-state role in sufficiency
3. Decide payment-amount role in sufficiency
4. Decide Group configuration role in sufficiency
5. Decide multiple-payment handling
6. Decide existing-entitlement outcome
7. Grant I-004 implementation authorization (separate act)

### If Path B is selected:

Subsequent governance requirements:

1. Resolve SD-026-D partial-payment sub-case (separate governance artifact)
2. Define the sufficiency predicate incorporating SD-026-D resolution
3. Decide invoice-state role in sufficiency
4. Decide payment-amount role in sufficiency
5. Decide Group configuration role in sufficiency
6. Decide multiple-payment handling
7. Decide existing-entitlement outcome
8. Consider whether additional SD-026-D sub-cases should be resolved
9. Grant I-004 implementation authorization (separate act)

---

## 9. Non-Decisions

This decision record explicitly preserves the following as NOT DECIDED:

| Non-Decision | Status |
|-------------|--------|
| Sufficiency Predicate | NOT DECIDED |
| SD-026-D partial-payment treatment | DEFERRED |
| Invoice cancellation → entitlement effect | DEFERRED (SD-026-D) |
| Discount → entitlement effect | DEFERRED (SD-026-D) |
| Refund → entitlement effect | DEFERRED (SD-026-D) |
| Reversal → entitlement effect | DEFERRED (SD-026-D) |
| Multi-period prepayment quantity/allocation | DEFERRED (SD-026-D) |
| Bonus / trial / manual entitlement paths | DEFERRED (SD-026-D) |
| Multiple payment handling | OPEN (not addressed by SD-026-D) |
| Existing entitlement outcome | OPEN (not addressed by SD-026-D) |
| Universal amount → lesson formula | NOT PERMITTED (SD-026-B) |
| PaymentRecorded automatically implies entitlement creation | NOT ASSUMED |
| I-004 implementation authorization | NOT GRANTED |
| Changes to ADR-046 | NOT PERMITTED (RATIFIED) |
| Changes to ADR-047 | NOT PERMITTED (RATIFIED) |
| Changes to ADR-035 | NOT PERMITTED (FROZEN) |
| Changes to Gate 1 | NOT PERMITTED (APPROVED) |
| Changes to Integration Contract Governance | NOT PERMITTED (APPROVED) |

**Finance remains sole owner of monetary truth.** **Enrollment remains sole owner of entitlement truth.** This decision does not alter either ownership boundary.

---

## 10. Decision Record

```
Decision 0:       PATH B — SELECTED

Decision Authority: Project Owner — Operative Architecture Authority

Authority Basis:    EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md
                    (RATIFIED / ESTABLISHED 2026-09-15)

Decision Date:      2026-09-20

Rationale:          SD-026-D partial-payment governance dependency must be
                    resolved before the sufficiency predicate is defined.
                    This establishes the governance sequence; it does not
                    itself resolve SD-026-D.

Implementation Authorization: NOT GRANTED
```

---

## 11. Final Status

**I-004 Decision 0 = PATH B SELECTED (2026-09-20)**

**Path A = NOT SELECTED**

**Path B = SELECTED**

**Sufficiency Predicate = BLOCKED (awaiting SD-026-D resolution)**

**SD-026-D = DEFERRED (not resolved by this decision)**

**Implementation = NOT AUTHORIZED**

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
- It does NOT resolve any SD-026-D sub-case other than establishing that SD-026-D must be resolved first.

| Element | Status |
|---------|--------|
| Decision 0 | **PATH B SELECTED (2026-09-20)** |
| Path A | NOT SELECTED |
| Path B | **SELECTED** |
| Sufficiency Predicate (Decision 1) | BLOCKED (awaiting SD-026-D resolution) |
| SD-026-D | DEFERRED (not resolved by this decision) |
| I-004 Implementation | NOT AUTHORIZED |
| This decision record | DECIDED — PATH B SELECTED |

---

**Document version:** 1.1
**Author:** hawiyat-composer v2.0 (original); governance documentation update 2026-09-20
**Date:** 2026-09-15 (original); 2026-09-20 (Decision 0 recorded)
**Status:** DECIDED — PATH B SELECTED
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`
**Historical reference:** `backend/governance/I-004_DECISION_0_BOARD_DECISION.md` (created pre-authority-model; preserved as historical record)
**Previous documents:** I-004 Sufficiency Condition Governance Decision Proposal, Revision 2; I-004 Decision 0 Path Analysis
**Next action:** Project Owner resolves SD-026-D partial-payment sub-case through a governance artifact, then proceeds with sufficiency predicate definition (Decision 1).
