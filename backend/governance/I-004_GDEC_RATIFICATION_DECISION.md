# G-DEC Ratification Decision — Genericity & Configuration Governance

**Document Type:** Governance Ratification Decision Record
**Scope:** G-DEC-1 through G-DEC-5 — Entitlement Unit Type, Unit Quantity, Financial Basis, Pricing Ownership Scope, Pricing Effective Dating
**Status:** RATIFIED
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED, Effective Date 2026-09-15)
**Implementation Authorization:** NOT GRANTED — This document does NOT authorize implementation
**Created:** 2026-09-19
**Revision:** 1.0

**This document is a governance ratification decision record.** It records the Project Owner's explicit decisions on G-DEC-1 through G-DEC-5 and constitutes formal ratification under the established governance authority model. It does not implement anything. It does not modify source code, tests, migrations, or existing governance documents.

---

## 1. Metadata

| Field | Value |
|-------|-------|
| Document type | Governance Ratification Decision Record |
| Scope | G-DEC-1 through G-DEC-5 — Genericity & Configuration Governance |
| Decision authority | Project Owner — Operative Architecture Authority |
| Authority basis | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED, Effective Date 2026-09-15) |
| Implementation authorization | NOT GRANTED — This document does NOT authorize implementation |
| Status | RATIFIED |
| Source proposal | `I-004_GDEC_GENERICITY_CONFIGURATION_GOVERNANCE_PROPOSAL.md` (Revision 2.1) |
| Source review | `EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` (Revision 2) |
| Project Owner Decision Set | COMPLETE |
| Impact & Consistency Review | PASS |
| G-DEC Ratification | RATIFIED — under Governance Authority Decision |
| Files modified by this document | None |

---

## 2. Authority Basis

This ratification is issued under the EduNova Governance Authority Model established by `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED, Effective Date 2026-09-15).

That decision established:

- **Project Owner = Operative Architecture Authority** for EduNova
- Project Owner may approve architecture decisions within EduNova scope
- Project Owner may ratify governance/design decisions unless explicitly delegated
- Project Owner may issue separate Implementation Authorization Acts
- Implementation authorization is NOT implied by architecture approval or governance ratification

**This ratification is issued by the Project Owner in the capacity of Operative Architecture Authority.**

The Project Owner's explicit decisions on G-DEC-1 through G-DEC-5 constitute formal ratification under the established governance authority model.

---

## 3. Ratification Status

| Status Element | Value |
|----------------|-------|
| Project Owner Decision Set | COMPLETE |
| Impact & Consistency Review | PASS |
| G-DEC Ratification | RATIFIED |

**The Project Owner Decision Set has passed Impact & Consistency Review.** All five G-DEC decisions are consistent with existing ratified governance, preserve ownership boundaries, and do not conflict with SD-026-C, ADR-046, ADR-047, or the Finance baseline.

**G-DEC Ratification is EFFECTIVE.** The Project Owner's explicit decisions constitute formal ratification under the Governance Authority Decision. No separate ratification approval mechanism is required.

---

## 4. Recorded Decisions

### 4.1 G-DEC-1: Entitlement Unit Type Configurability

| Field | Value |
|-------|-------|
| Decision | G-DEC-1 = C |
| Selected Option | Unit type is CONFIGURABLE per Group |
| Decision Meaning | Each Group may configure its own entitlement unit type (e.g., lesson, session, module, period, class). The entitlement unit type is not fixed universally. |
| Scope | Entitlement configuration — unit type abstraction |
| Ownership Implication | Group configures unit type for its institution; Enrollment owns entitlement lifecycle; Finance owns monetary truth |
| Preserved Boundaries | Group = pricing/config owner; Enrollment = entitlement owner; Finance = monetary truth owner |
| Downstream Implications | Informs G-DEC-3 (Financial Basis definition); does not mandate any specific unit type taxonomy |
| Explicit Non-Decisions | Does NOT rename LessonEntitlement; does NOT decide unit type taxonomy; does NOT decide entitlement lifecycle changes |

### 4.2 G-DEC-2: Entitlement Unit Quantity Configurability

| Field | Value |
|-------|-------|
| Decision | G-DEC-2 = B |
| Selected Option | Unit quantity is CONFIGURABLE per Group |
| Decision Meaning | Each Group may configure its own entitlement unit quantity (e.g., 8 lessons, 4 sessions, 12 modules). The unit quantity is not fixed universally. |
| Scope | Entitlement configuration — unit quantity abstraction |
| Ownership Implication | Group configures unit quantity for its institution; Enrollment owns entitlement lifecycle; Finance owns monetary truth |
| Preserved Boundaries | Group = pricing/config owner; Enrollment = entitlement owner; Finance = monetary truth owner |
| Downstream Implications | Informs G-DEC-3 (Financial Basis definition); does not mandate any specific quantity |
| Explicit Non-Decisions | Does NOT decide fractional units; does NOT decide minimum payment threshold; does NOT decide entitlement lifecycle changes |

### 4.3 G-DEC-3: Financial Basis Concept Adoption

| Field | Value |
|-------|-------|
| Decision | G-DEC-3 = A |
| Selected Option | Financial Basis IS adopted as a governed concept |
| Decision Meaning | Financial Basis is adopted as a governed cross-BC concept. Its detailed structure, ownership boundaries within the concept, lifecycle, and delivery semantics require subsequent governance. |
| Scope | Cross-BC governance — pricing/entitlement relationship |
| Ownership Implication | Group provides/configures the governed pricing inputs that inform the Financial Basis; detailed ownership boundaries within the Financial Basis concept remain subject to subsequent governance; Finance records monetary facts; Enrollment owns entitlement truth; Financial Basis is a cross-BC governed concept |
| Preserved Boundaries | Group = pricing/config owner; Finance = monetary truth owner; Enrollment = entitlement owner; Financial Basis must NOT become Finance-owned entitlement logic |
| Downstream Implications | Informs G-DEC-4 (pricing ownership scope) and G-DEC-5 (effective dating/versioning); Financial Basis definition will require further governance for detailed structure |
| Explicit Non-Decisions | Does NOT decide Financial Basis detailed structure; does NOT decide proportional calculation; does NOT reinterpret SD-026-C; does NOT make Finance derive entitlement quantity |

### 4.4 G-DEC-4: Pricing Configuration Ownership Scope

| Field | Value |
|-------|-------|
| Decision | G-DEC-4 = B |
| Selected Option | Group owns the business pricing inputs: Amount, Unit Type, Unit Quantity |
| Decision Meaning | Group's operational pricing ownership (ADR-044) encompasses monetary price configuration, unit type configuration, and unit quantity configuration. Versioning, Effective Dating, and Audit Metadata are handled as separate configuration-governance concerns. |
| Scope | Pricing configuration ownership scope clarification |
| Ownership Implication | Group owns amount, unit type, unit quantity; versioning/effective dating/audit metadata are separate governance concerns (not ownership transfers) |
| Preserved Boundaries | Group = pricing/config owner (scope clarified); Finance = monetary truth owner; Enrollment = entitlement owner; NO ownership transfers |
| Downstream Implications | Versioning/effective dating governance (G-DEC-5) addresses the metadata lifecycle separately |
| Explicit Non-Decisions | Does NOT transfer ownership to Enrollment, Finance, Program, or new BC; does NOT decide versioning/effective dating details |

### 4.5 G-DEC-5: Pricing Effective Dating and Versioning

| Field | Value |
|-------|-------|
| Decision | G-DEC-5 = A |
| Selected Option | Pricing Configuration IS effective-dated AND versioned |
| Decision Meaning | Pricing configuration has both: (1) version history answering "what changed?" and (2) effective start/end dates answering "when does this configuration apply?" |
| Scope | Pricing configuration lifecycle — versioning and effective applicability |
| Ownership Implication | Group owns the business pricing configuration; versioning and effective-dating lifecycle semantics are governed separately; Enrollment consumes pricing information; Finance records monetary facts at time of payment |
| Preserved Boundaries | Group = pricing/config owner; Finance = monetary truth owner; Enrollment = entitlement owner |
| Downstream Implications | PriceSnapshot (BD-009, ADR-020 D6) becomes relevant for implementation; effective dating supports non-retroactive price changes |
| Explicit Non-Decisions | Does NOT decide PriceSnapshot implementation details; does NOT decide version retention policy; does NOT decide effective dating granularity |

---

## 5. Authoritative Boundaries

The following boundaries are FIXED and must NOT be altered by this ratification:

| # | Boundary | Status |
|---|----------|--------|
| 1 | Group remains the owner of operational pricing configuration | PRESERVED |
| 2 | Enrollment remains the owner of entitlement truth/lifecycle | PRESERVED |
| 3 | Finance remains the owner of monetary/financial truth | PRESERVED |
| 4 | Financial Basis must NOT become Finance-owned entitlement logic | PRESERVED |
| 5 | Payment amount must NOT mathematically derive lesson/session quantity | PRESERVED (SD-026-C) |
| 6 | SD-026-C remains unchanged | PRESERVED |
| 7 | Proportional calculation remains unresolved | NOT DECIDED |
| 8 | SD-026-D remains unresolved | NOT DECIDED |
| 9 | I-004 sufficiency predicate remains unresolved/blocked | NOT DECIDED |
| 10 | I-004 implementation remains NOT AUTHORIZED | NOT AUTHORIZED |

---

## 6. Dependency Semantics

The following dependency relationships are preserved:

```
G-DEC-1 ──informing──┐
                     ├──→ G-DEC-3
G-DEC-2 ──informing──┘

G-DEC-3 ──informing──→ G-DEC-4

G-DEC-3 ──informing──┐
                     ├──→ G-DEC-5
G-DEC-4 ──informing──┘
```

**No mandatory prerequisite exists among G-DEC-1 through G-DEC-5. The relationships shown above are informing relationships only.**

The downstream governance path remains separate:

```
G-DEC / Pricing Governance
       │
       ├──→ separate proportional calculation governance
       │
       └──→ SD-026-D governance
                    ↓
             sufficiency governance
                    ↓
                  I-004
```

---

## 7. Preserved Ratified Decisions

| Decision | Source | Status |
|----------|--------|--------|
| Finance owns monetary truth | FIN-001/FIN-002 | PRESERVED |
| BillingAccount is Finance aggregate root | FIN-001/FIN-002/FIN-003 | PRESERVED |
| CashSession is Finance aggregate root | FIN-001/FIN-002/FIN-003 | PRESERVED |
| Ledger is SSoT | FIN-001/FIN-002/FIN-003 | PRESERVED |
| Study Contract belongs to Enrollment | FIN-001 | PRESERVED |
| Enrollment owns LessonEntitlement | ADR-046 | PRESERVED |
| Group owns operational pricing | ADR-044 | PRESERVED |
| SD-026-A: Group provides session-config input | ADR-047 | PRESERVED |
| SD-026-B: No universal formula | ADR-047 | PRESERVED |
| SD-026-C: Payment does not derive session count | ADR-047 | PRESERVED WITHOUT REINTERPRETATION |
| SD-026-D: Partial payment deferred | ADR-047 | PRESERVED |
| ADR-047 R-1 through R-10 | ADR-047 | PRESERVED |
| Gate 1 principle | Gate 1 | PRESERVED |
| Integration Contract Governance | Integration Contract | PRESERVED |
| I-004 Decision 0: Path B | I-004 | PRESERVED |
| I-004 implementation NOT AUTHORIZED | I-004 | PRESERVED |

---

## 8. Affected Governance Artifacts

The following governance artifacts may require follow-up alignment with the G-DEC ratification:

| Artifact | Impact | Action Required |
|----------|--------|-----------------|
| `I-004_GDEC_GENERICITY_CONFIGURATION_GOVERNANCE_PROPOSAL.md` | Source proposal | Status update to reflect ratification |
| `EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` | Source review | G-DEC decisions now resolved; review may reference ratification |
| `I-004_SD026-D_PARTIAL_PAYMENT_GOVERNANCE_PROPOSAL.md` | SD-026-D proposal | Financial Basis adoption may inform SD-026-D discussion; no change required now |
| ADR-044 | Group pricing ownership | Scope clarified by G-DEC-4; may require future alignment note |
| ADR-046 | LessonEntitlement ownership | Unit type configurability decided; entity naming remains separate |
| ADR-047 | Fee-to-entitlement mapping | Financial Basis adopted; mapping may reference governed concept |
| `STUDY_DUES_BUSINESS_TRUTH.md` | Business truth document | MAS-specific values remain illustrative; may require classification update |
| `FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md` | V1.1 reconciliation | Historical document; no change required |

**This document does NOT automatically edit the above artifacts.** Follow-up alignment is a separate governance action.

---

## 9. Follow-up Governance Decisions

The following governance decisions remain unresolved and are informed by but not resolved by this ratification:

### 9.1 Proportional Calculation (PC-DEC)

| # | Decision | Status | Informed By |
|---|----------|--------|-------------|
| PC-DEC-1 | Is proportional calculation the governed model? | [C] UNRATIFIED | G-DEC-3 (Financial Basis) |
| PC-DEC-2 | Is proportional calculation compatible with SD-026-C? | [D] OPEN | G-DEC-3 (Financial Basis) |
| PC-DEC-3 | How are fractional units handled? | [D] OPEN | G-DEC-1/2 (unit type/quantity) |
| PC-DEC-4 | What is the minimum payment threshold? | [D] OPEN | G-DEC-1/2 (unit type/quantity) |

### 9.2 Partial Payment / SD-026-D (PP-DEC)

| # | Decision | Status | Informed By |
|---|----------|--------|-------------|
| PP-DEC-1 | SD-026-D: Partial payment governance model (A/B/C) | [D] DEFERRED | G-DEC-3 (Financial Basis) |
| PP-DEC-2 | If Model B: What are the conditions? | [D] OPEN | PP-DEC-1 |
| PP-DEC-3 | If Model C: What is the bridging condition? | [D] OPEN | PP-DEC-1 |

### 9.3 Sufficiency Predicate / I-004

| # | Decision | Status | Informed By |
|---|----------|--------|-------------|
| I-004-D1 | What is the sufficiency predicate? | [D] BLOCKED | SD-026-D |
| I-004-IA | Is I-004 implementation authorized? | NOT AUTHORIZED | I-004-D1 |

### 9.4 Entitlement Lifecycle (EL-DEC)

| # | Decision | Status | Informed By |
|---|----------|--------|-------------|
| EL-DEC-1 | Is carry-over governed per institution or universally? | [D] OPEN | G-DEC-1/2 (unit type/quantity) |
| EL-DEC-2 | Is carry-over governed per unit type? | [D] OPEN | G-DEC-1 (unit type) |
| EL-DEC-3 | Is there a maximum carry-over limit? | [D] OPEN | G-DEC-1/2 |
| EL-DEC-4 | Are existing entitlements affected by price changes? | [D] OPEN | G-DEC-5 (effective dating) |

### 9.5 Naming (NM-DEC)

| # | Decision | Status | Informed By |
|---|----------|--------|-------------|
| NM-DEC-1 | Should "LessonEntitlement" be renamed? | [D] OPEN | G-DEC-1 (unit type configurability) |
| NM-DEC-2 | Should "Study Dues" be renamed? | [D] OPEN | — |
| NM-DEC-3 | Should "Study Fee" be renamed? | [D] OPEN | — |

---

## 10. Implementation Authorization

| Aspect | Status |
|--------|--------|
| I-004 implementation | NOT AUTHORIZED |
| Code changes | NOT AUTHORIZED |
| Database migrations | NOT AUTHORIZED |
| Test changes | NOT AUTHORIZED |
| Pricing implementation | NOT AUTHORIZED |
| Financial Basis implementation | NOT AUTHORIZED |

**Implementation authorization is NOT implied by this ratification.** Per the Governance Authority Decision: "Implementation authorization is NOT implied by architecture approval or governance ratification. A decision that is ratified or approved does not authorize implementation. Implementation requires a separate, explicit authorization act."

---

## 11. Governance Integrity Check

| Check | Result |
|-------|--------|
| No ownership boundary was transferred | ✅ VERIFIED — Group, Finance, Enrollment ownership preserved |
| No financial/entitlement semantics were invented | ✅ VERIFIED — Financial Basis is a cross-BC governed concept; Finance does not derive entitlement |
| No proportional formula was selected | ✅ VERIFIED — Proportional calculation remains unresolved |
| No SD-026-D model was selected | ✅ VERIFIED — SD-026-D remains deferred |
| No implementation was authorized | ✅ VERIFIED — Implementation authorization NOT GRANTED |
| No frozen Finance baseline was reopened | ✅ VERIFIED — BillingAccount/CashSession/Ledger unchanged |
| SD-026-C unchanged | ✅ VERIFIED — "Payment amount does NOT derive session count" preserved |
| ADR-046 unchanged | ✅ VERIFIED — Enrollment owns LessonEntitlement preserved |
| ADR-047 unchanged | ✅ VERIFIED — R-1 through R-10 preserved |
| ADR-044 preserved | ✅ VERIFIED — Group owns operational pricing; scope clarified by G-DEC-4 |
| I-004 Path B preserved | ✅ VERIFIED — Path B remains selected |
| I-004 NOT AUTHORIZED | ✅ VERIFIED — Implementation not authorized |

---

## 12. Final Governance Status

| Element | Status |
|---------|--------|
| G-DEC Ratification | RATIFIED |
| Project Owner Decision Set | COMPLETE |
| Impact & Consistency Review | PASS |
| Implementation Authorization | NOT GRANTED |
| Proportional Calculation | UNRESOLVED |
| SD-026-D | UNRESOLVED |
| I-004 Sufficiency Predicate | BLOCKED |
| I-004 Implementation | NOT AUTHORIZED |

---

**Document version:** Revision 1.0
**Author:** hawiyat-composer v2.0
**Date:** 2026-09-19
**Status:** RATIFIED
**Decision Authority:** Project Owner — Operative Architecture Authority
**Implementation Authorization:** NOT GRANTED
**Files modified:** NONE
**Code modified:** NONE
**Tests modified:** NONE
**Migrations modified:** NONE
**Existing governance artifacts modified:** NONE
