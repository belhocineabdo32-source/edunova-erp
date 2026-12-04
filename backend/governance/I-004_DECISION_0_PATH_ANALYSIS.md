# I-004 Decision 0 — Sufficiency Governance Path Analysis

**Document Type:** Governance — Decision Analysis
**Date:** 2026-09-15
**Status:** GOVERNANCE ANALYSIS — DECISION 0
**Scope:** I-004 Sufficiency Governance
**Decision Authority:** Architecture Board
**Implementation Authorization:** NOT GRANTED

**This document is ANALYSIS ONLY.** It does not select Path A or Path B. It does not recommend a governance path. It does not authorize implementation. It does not modify any existing governance artifact, source code, test, or migration.

**Governing source:** I-004 Sufficiency Condition Governance Decision Proposal, Revision 2 (`I-004_SUFFICIENCY_CONDITION_GOVERNANCE_PROPOSAL.md`).

---

## 1. Document Metadata

| Field | Value |
|-------|-------|
| Document type | Governance — Decision Analysis |
| Date | 2026-09-15 |
| Status | GOVERNANCE ANALYSIS — DECISION 0 |
| Scope | I-004 Sufficiency Governance |
| Decision authority | Architecture Board |
| Implementation authorization | NOT GRANTED |
| Governing source | I-004 Sufficiency Condition Governance Decision Proposal, Revision 2 |
| Files modified by this document | None |

---

## 2. Current Governance State

The following governance facts are fixed and must not be changed by this analysis:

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

**The exact sufficiency condition remains OPEN and is the subject of I-004.**

**I-004 implementation remains NOT AUTHORIZED.**

---

## 3. Decision 0

**Decision 0 is the prerequisite governance decision that must be resolved before the sufficiency condition (Decision 1) can be finalized.**

**Question:**

> Should the Architecture Board resolve the sufficiency condition independently now (Path A), or resolve SD-026-D first and then return to sufficiency (Path B)?

This is a governance meta-decision. It does not itself define the sufficiency condition. It determines the governance sequence within which the sufficiency condition will be defined.

**Dependency:**

Decision 1 (Sufficiency Predicate) is BLOCKED until Decision 0 is resolved. The eligible options for Decision 1 depend on which path the Board selects.

---

## 4. Path A Analysis

### 4.1 What Path A Permits

Path A permits the Board to define a sufficiency predicate while SD-026-D remains deferred. The predicate would govern entitlement creation for cases whose treatment can be determined without resolving any deferred SD-026-D sub-case.

Under Path A, partial payment must remain **OUTSIDE CURRENT SUFFICIENCY DECISION** — not SUFFICIENT, not NOT SUFFICIENT.

### 4.2 What Path A Would Require the Board to Define

If the Board chooses Path A, the Board must define:

1. **A sufficiency predicate** whose decision domain excludes cases whose treatment remains unresolved under SD-026-D.
2. **A decision-domain boundary** that explicitly classifies deferred cases (including partial payment) as OUTSIDE CURRENT SUFFICIENCY DECISION.
3. **How the predicate handles invoice cancellation** — any predicate that evaluates CANCELLED as NOT SUFFICIENT resolves the deferred Invoice cancellation → entitlement effect (SD-026-D).
4. **How the predicate handles partial payment** — any predicate that evaluates PARTIALLY_PAID as SUFFICIENT or NOT SUFFICIENT resolves SD-026-D.

### 4.3 What Path A Must Explicitly Avoid Deciding

Under Path A, the predicate must NOT:

- Evaluate PARTIALLY_PAID as SUFFICIENT (resolves SD-026-D: partial payment → sufficient)
- Evaluate PARTIALLY_PAID as NOT SUFFICIENT (resolves SD-026-D: partial payment → insufficient)
- Evaluate CANCELLED as NOT SUFFICIENT (resolves SD-026-D: Invoice cancellation → entitlement effect)
- Use payment amount as a threshold (resolves SD-026-D: introduces threshold rule)
- Treat "PaymentRecorded exists" as automatically sufficient (resolves SD-026-D: any payment including partial → sufficient)

### 4.4 Why Current Models Are NOT ELIGIBLE Under Path A

Revision 2 of the Sufficiency Governance Proposal classifies all four candidate models as NOT ELIGIBLE under Path A:

| Model | Predicate | Why NOT ELIGIBLE under Path A |
|-------|-----------|-------------------------------|
| **Alpha** | PaymentRecorded exists → create | PaymentRecorded includes partial payments. Resolves SD-026-D (partial payment → sufficient). |
| **Beta** | invoice state != CANCELLED → create | Evaluates CANCELLED as NOT SUFFICIENT (resolves deferred cancellation case). Includes PARTIALLY_PAID as qualifying (resolves partial-payment sufficiency). Any restriction to exclude PARTIALLY_PAID evaluates it as NOT SUFFICIENT (also resolves SD-026-D). |
| **Gamma** | PaymentRecorded exists + Group config resolvable → create | PaymentRecorded includes partial payments. Resolves SD-026-D (partial payment → sufficient). |
| **Delta** | invoice state = PAID → create | Evaluates PARTIALLY_PAID as NOT SUFFICIENT. Resolves SD-026-D (partial payment → insufficient). |

### 4.5 Why No Concrete Invoice-State Restriction Should Be Introduced as a Workaround

Any concrete predicate that evaluates specific invoice states as qualifying or disqualifying necessarily determines the treatment of those states. This includes:

- A predicate that lists qualifying states (e.g., "PAID only") evaluates unlisted states as NOT SUFFICIENT
- A predicate that lists disqualifying states (e.g., "NOT CANCELLED") evaluates listed states as NOT SUFFICIENT
- A predicate that excludes specific states (e.g., "NOT CANCELLED AND NOT PARTIALLY_PAID") evaluates excluded states as NOT SUFFICIENT

Each of these resolves deferred SD-026-D sub-cases. No concrete invoice-state restriction can preserve SD-026-D as deferred.

### 4.6 Governance Ambiguity That Would Remain Under Path A

If the Board chooses Path A:

- **Partial payment** remains OUTSIDE CURRENT SUFFICIENCY DECISION — the governance question of whether partial payment creates entitlement is not addressed by this gate
- **Invoice cancellation** remains deferred — the governance question of whether a cancelled invoice disqualifies entitlement is not addressed by this gate
- **The sufficiency predicate may be narrow** — it may cover fewer cases than are operationally needed, leaving additional cases unresolved
- **The predicate must be defined** — Path A does not itself supply a predicate; the Board must define one that genuinely preserves SD-026-D

### 4.7 Theoretical Path-A Predicate

A theoretical Path-A predicate would need to define a decision-domain boundary such that:

```
Financial facts
    ↓
Is the case within the current governed sufficiency domain?
    ↓
    ├── YES → evaluate sufficiency → SUFFICIENT / NOT SUFFICIENT
    │
    └── NO  → OUTSIDE CURRENT SUFFICIENCY DECISION
```

This analysis does not define such a predicate. If the Board chooses Path A, the predicate must be defined through further Board deliberation. The predicate must genuinely leave deferred cases in the second branch — not merely relabel them.

---

## 5. Path B Analysis

### 5.1 What Resolving SD-026-D First Would Clarify

If the Board chooses Path B, SD-026-D is resolved (at least the partial-payment sub-case) before the sufficiency predicate is defined. This would clarify:

- **Whether partial payment creates entitlement** (sufficient / insufficient / conditional)
- **Whether partial payment partially creates entitlement** (e.g., proportional allocation)
- **How partial payment interacts with the sufficiency predicate** — the predicate can incorporate the partial-payment decision

### 5.2 How SD-026-D Resolution Could Affect the Sufficiency Predicate

After SD-026-D is resolved, the sufficiency predicate can be defined without the constraint of preserving partial-payment ambiguity. This means:

- Model Alpha (any payment → create) becomes viable if SD-026-D resolves partial payment → sufficient
- Model Beta (NOT CANCELLED → create) becomes viable if SD-026-D resolves both partial payment and cancellation semantics
- Model Gamma (payment + Group config → create) becomes viable if SD-026-D resolves partial payment → sufficient
- Model Delta (PAID only → create) becomes viable if SD-026-D resolves partial payment → insufficient
- The predicate may be more operationally complete, covering more cases

### 5.3 Why This Creates a Sequential Governance Dependency

Path B establishes a governance sequence:

```
Step 1: Board resolves SD-026-D (partial payment entitlement behavior)
Step 2: SD-026-D resolution becomes a Level 2 governance artifact
Step 3: Sufficiency condition incorporates SD-026-D decision
Step 4: Sufficiency condition can cover partial-payment cases
```

This is a **governance sequence, not an automatic resolution.** Choosing Path B does NOT itself resolve SD-026-D. It establishes the prerequisite that SD-026-D must be resolved first. The Board must still make the substantive partial-payment governance decision.

### 5.4 What Would Remain Unresolved Even After SD-026-D

Even if SD-026-D is resolved under Path B, the following remain unresolved unless separately decided:

- **Invoice cancellation → entitlement effect** — SD-026-D includes this as a deferred sub-case; resolving partial payment does not automatically resolve cancellation
- **Discount → entitlement effect** — deferred (SD-026-D)
- **Refund → entitlement effect** — deferred (SD-026-D)
- **Reversal → entitlement effect** — deferred (SD-026-D)
- **Multi-period prepayment quantity/allocation** — deferred (SD-026-D)
- **Multiple payment handling** — OPEN (not addressed by SD-026-D)
- **Existing entitlement outcome** — OPEN (not addressed by SD-026-D)
- **Group config role in sufficiency** — OPEN (not addressed by SD-026-D)
- **Invoice state role in sufficiency** — still requires Board decision

---

## 6. Dependency Analysis

### 6.1 Dependency Chain

```
SD-026-D (APPROVED DEFERMENT — 15 sub-cases deferred)
    ↓
treatment of partial payment (UNDECIDED)
    ↓
admissible sufficiency predicate (BLOCKED)
    ↓
I-004 standard paid entitlement creation (NOT AUTHORIZED)
```

### 6.2 Dependency vs. Decision vs. Implementation Consequence

| Element | Classification | Detail |
|---------|---------------|--------|
| SD-026-D deferral | **Dependency** | Existing governance constraint; 15 sub-cases deferred including partial payment |
| Partial payment treatment | **Decision** | Must be resolved (Path A: deferred; Path B: resolved first) before sufficiency predicate can be finalized |
| Sufficiency predicate | **Decision** | Blocked by Decision 0; determines when Finance facts are sufficient for entitlement creation |
| I-004 standard paid entitlement creation | **Implementation consequence** | Cannot proceed until sufficiency predicate is defined and Board authorization is granted |
| Invoice cancellation → entitlement effect | **Dependency** | Deferred (SD-026-D); any sufficiency predicate that evaluates CANCELLED resolves this |
| Multiple payment handling | **Decision** | OPEN; not addressed by SD-026-D; must be decided separately |
| Existing entitlement outcome | **Decision** | OPEN; not addressed by SD-026-D; must be decided separately |

---

## 7. Comparison Without Ranking

| Dimension | Path A | Path B |
|-----------|--------|--------|
| **Prerequisite decisions** | Decision 0 only (choose Path A) | Decision 0 (choose Path B) + SD-026-D resolution (partial payment sub-case) |
| **Unresolved governance dependency** | SD-026-D remains deferred; sufficiency predicate must preserve deferral | SD-026-D is resolved before sufficiency predicate is defined |
| **Scope of current decision** | Sufficiency predicate for cases outside SD-026-D deferral | Sufficiency predicate after SD-026-D resolution |
| **Treatment of partial payment** | OUTSIDE CURRENT SUFFICIENCY DECISION | Determined by SD-026-D resolution before sufficiency predicate is defined |
| **Invoice-state implications** | Any predicate that evaluates invoice states as qualifying or disqualifying must avoid resolving deferred cases (including cancellation) | Invoice-state predicate can incorporate SD-026-D resolution; cancellation treatment still requires separate decision unless also resolved |
| **Impact on I-004 implementation authorization** | I-004 remains NOT AUTHORIZED; authorization depends on sufficiency predicate being defined | I-004 remains NOT AUTHORIZED; authorization depends on SD-026-D resolution AND sufficiency predicate being defined |
| **Additional governance work required** | Board must define a sufficiency predicate that genuinely preserves SD-026-D deferral; predicate may be narrow | Board must resolve SD-026-D partial-payment sub-case (requires governance artifact); then define sufficiency predicate |
| **Risks/ambiguities introduced** | Predicate may be too narrow to be operationally useful; may leave too many cases unresolved; requires careful design to avoid implicit SD-026-D resolution | Expands governance scope; may delay sufficiency condition finalization; SD-026-D resolution itself requires governance work; does not resolve all 15 deferred sub-cases |

---

## 8. Board Decision Surface

### 8.1 What the Board Would Need to Decide Under Path A

| # | Decision | Description |
|---|----------|-------------|
| A-1 | **Accept Path A** | Whether it is acceptable to define sufficiency while SD-026-D remains deferred |
| A-2 | **Sufficiency predicate** | What the predicate is — must genuinely leave deferred cases (including partial payment and cancellation) outside the current decision domain |
| A-3 | **Decision-domain boundary** | How partial payment remains OUTSIDE CURRENT SUFFICIENCY DECISION without being implicitly resolved as SUFFICIENT or NOT SUFFICIENT |
| A-4 | **Invoice-state role** | Whether invoice state participates in sufficiency, and how, without resolving deferred cancellation cases |
| A-5 | **Payment amount role** | Whether payment amount participates in sufficiency, and how, without introducing threshold rules |
| A-6 | **Group config role** | Whether Group session-configuration input is part of sufficiency or used after sufficiency |
| A-7 | **Multiple payments** | How multiple legitimate PaymentRecorded events are handled |
| A-8 | **Existing entitlement** | What happens when entitlement already exists |
| A-9 | **Implementation authorization** | Whether to authorize I-004 implementation after predicate is defined |

### 8.2 What the Board Would Need to Decide Under Path B

| # | Decision | Description |
|---|----------|-------------|
| B-1 | **Accept Path B** | Whether SD-026-D must be resolved before the sufficiency predicate |
| B-2 | **SD-026-D partial-payment resolution** | Whether partial payment creates, partially creates, or does not create entitlement (requires governance artifact) |
| B-3 | **Sufficiency predicate** | What the predicate is — can incorporate SD-026-D resolution |
| B-4 | **Invoice-state role** | Whether invoice state participates in sufficiency, and how |
| B-5 | **Payment amount role** | Whether payment amount participates in sufficiency, and how |
| B-6 | **Group config role** | Whether Group session-configuration input is part of sufficiency or used after sufficiency |
| B-7 | **Multiple payments** | How multiple legitimate PaymentRecorded events are handled |
| B-8 | **Existing entitlement** | What happens when entitlement already exists |
| B-9 | **Additional SD-026-D sub-cases** | Whether to resolve additional deferred sub-cases (cancellation, discount, refund, etc.) or leave them deferred |
| B-10 | **Implementation authorization** | Whether to authorize I-004 implementation after predicate is defined |

---

## 9. Non-Decisions

This analysis explicitly preserves the following as NOT DECIDED:

| Non-Decision | Status |
|-------------|--------|
| Implementation authorization | NOT GRANTED |
| Universal amount → lesson formula | NOT PERMITTED (SD-026-B) |
| Every PaymentRecorded creates entitlement | NOT ASSUMED |
| SD-026-D partial payment treatment | DEFERRED (not resolved by this analysis) |
| Refund → entitlement effect | DEFERRED (SD-026-D) |
| Reversal → entitlement effect | DEFERRED (SD-026-D) |
| Discount → entitlement effect | DEFERRED (SD-026-D) |
| Invoice cancellation → entitlement effect | DEFERRED (SD-026-D) |
| SD-034 subject-change price difference | GOVERNANCE REQUIRED (separate gate) |
| GD-1 billing cadence | UNRESOLVED |
| Billing Account (SD-038) | DEFERRED |
| Payment Allocation (SD-040) | DEFERRED |
| Changes to ADR-046 | NOT PERMITTED (RATIFIED) |
| Changes to ADR-047 | NOT PERMITTED (RATIFIED) |
| Changes to ADR-035 | NOT PERMITTED (FROZEN) |
| Changes to Integration Contract Governance | NOT PERMITTED (APPROVED) |

**Finance remains sole owner of monetary truth.** **Enrollment remains sole owner of entitlement truth.** This analysis does not alter either ownership boundary.

---

## 10. Final Status

**Decision 0 remains OPEN.** This document provides the Architecture Board with a neutral decision surface and does not select Path A or Path B.

| Element | Status |
|---------|--------|
| Decision 0 (Path A or Path B) | **OPEN** |
| Decision 1 (Sufficiency Predicate) | **BLOCKED by Decision 0** |
| SD-026-D (Partial Payment) | **DEFERRED** |
| I-004 Implementation Authorization | **NOT GRANTED** |
| This analysis | **NEUTRAL — no path selected** |

---

**Document version:** 1.0
**Author:** hawiyat-composer v2.0
**Date:** 2026-09-15
**Status:** GOVERNANCE ANALYSIS — DECISION 0
**Previous documents:** I-004 Sufficiency Condition Governance Decision Proposal, Revision 2
**Next action:** Architecture Board decides Path A or Path B (Decision 0), then resolves the sufficiency condition (Decisions 1-6).
