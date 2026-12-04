# EduNova Genericity & Configuration Governance Proposal

**Document Type:** Governance Proposal — Genericity & Configuration
**Scope:** Entitlement unit type configurability, unit quantity configurability, Financial Basis concept, pricing configuration ownership, pricing effective dating
**Status:** RATIFIED — G-DEC-1 THROUGH G-DEC-5 (see `I-004_GDEC_RATIFICATION_DECISION.md`)
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`
**Implementation Authorization:** NOT AUTHORIZED
**Created:** 2026-09-18
**Revision:** 2.1

**This document does NOT modify source code, tests, migrations, existing governance decisions, frozen specifications, or implementation state. It is a governance proposal.**

**Layer Classification Convention:**
Every concept in this document is classified as one of:
- **[A] RATIFIED CURRENT ARCHITECTURE** — binding, implemented, certified, or frozen
- **[B] GOVERNANCE PROPOSAL** — presented for decision, not yet ratified
- **[C] BUSINESS DIRECTION / OWNER-EXPRESSED FUTURE MODEL** — owner intent, not ratified
- **[D] OPEN / DEFERRED DECISION** — acknowledged but not yet decided
- **[H] HISTORICAL / SUPERSEDED** — was once current, now superseded by later governance

---

## 1. Executive Summary

### 1.1 Purpose

This proposal presents five governance decisions (G-DEC-1 through G-DEC-5) that determine how EduNova handles pricing configuration and entitlement unit abstraction across institutions. These decisions address governance questions relevant to future multi-institution support.

**Genericity Governance does not resolve the proportional calculation question and does not resolve SD-026-D. It only establishes the configuration/ownership questions that may inform those later governance decisions.**

### 1.2 Why This Proposal Exists

EduNova's ratified governance establishes MAS Académie as the initial reference institution. The Project Owner has expressed business direction that EduNova should support multiple institutions with different educational models, unit types, and pricing structures. However, the current ratified governance does not explicitly define whether "entitlement unit type" and "entitlement unit quantity" are configurable concepts, whether a "Financial Basis" relationship between amount and units should be governed, who owns pricing configuration, or whether pricing should be effective-dated.

This proposal asks the Project Owner to decide these five specific questions.

### 1.3 What This Proposal Does NOT Do

| Explicit Non-Decision | Status | Reason |
|---|---|---|
| Does NOT decide proportional calculation | [C] Owner direction — UNRATIFIED | Separate governance decision |
| Does NOT decide SD-026-D (partial payment) | [D] DEFERRED | Independently deferred governance |
| Does NOT reinterpret SD-026-C | [A] RATIFIED | Must not be reinterpreted |
| Does NOT decide I-004 sufficiency predicate | [D] BLOCKED | Requires SD-026-D first (established by Path B) |
| Does NOT decide fractional units | [D] OPEN | Separate governance question |
| Does NOT decide minimum payment threshold | [D] OPEN | Separate governance question |
| Does NOT rename LessonEntitlement | [A] RATIFIED | Entity naming is separate |
| Does NOT modify Finance architecture | [A] FIXED | BillingAccount/CashSession as SSoT — not reopenable |
| Does NOT authorize implementation | NOT AUTHORIZED | Governance only |

### 1.4 Decision Overview

| Decision | Question | Informed By | Layer |
|---|---|---|---|
| G-DEC-1 | Should Entitlement Unit Type be configurable? | None (independent) | Entitlement |
| G-DEC-2 | Should Entitlement Unit Quantity be configurable? | None (independent) | Entitlement |
| G-DEC-3 | Should "Financial Basis" be adopted as a governed concept? | G-DEC-1, G-DEC-2 inform (NOT mandatory prerequisites) | Pricing Config |
| G-DEC-4 | Who owns Pricing Configuration scope? | G-DEC-3 informs (NOT mandatory prerequisite) | Pricing Config |
| G-DEC-5 | Should pricing configuration be effective-dated / versioned? | G-DEC-3, G-DEC-4 inform (NOT mandatory prerequisites) | Pricing Config |

---

## 2. Scope / Non-Scope

### 2.1 In Scope

| Decision | Description |
|---|---|
| G-DEC-1 | Entitlement unit type configurability |
| G-DEC-2 | Entitlement unit quantity configurability |
| G-DEC-3 | Financial Basis concept adoption |
| G-DEC-4 | Pricing configuration ownership scope |
| G-DEC-5 | Pricing effective dating / versioning |

### 2.2 Explicitly Out of Scope

| Topic | Status | Why Out of Scope |
|---|---|---|
| Proportional calculation model | [C] UNRATIFIED | Separate governance decision |
| SD-026-D (partial payment) | [D] DEFERRED | Independently deferred governance |
| SD-026-C reinterpretation | [A] RATIFIED | Must not be reinterpreted |
| Fractional units | [D] OPEN | Separate governance question |
| Minimum payment threshold | [D] OPEN | Separate governance question |
| I-004 sufficiency predicate | [D] BLOCKED | Requires SD-026-D first |
| I-004 implementation authorization | NOT AUTHORIZED | Requires sufficiency predicate first |
| LessonEntitlement entity renaming | [A] RATIFIED | Entity naming is separate |
| Finance architecture (BillingAccount/CashSession) | [A] FIXED | Not reopenable |
| ADR-035 aggregate question | [H] SUPERSEDED | Already resolved by FIN-001/FIN-002 |
| Pricing implementation structure | NOT AUTHORIZED | Governance only |
| Carry-over governance | [D] OPEN | Separate governance question |
| Naming governance | [D] OPEN | Separate governance question |

---

## 3. Current Ratified Baseline

### 3.1 Finance Core [A]

The Finance bounded context is FIXED:

| Concept | Owner | Layer | Status |
|---|---|---|---|
| BillingAccount (Aggregate Root) | Finance | Finance Core | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| CashSession (Aggregate Root) | Finance | Finance Core | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| Ledger (Single Source of Truth) | Finance | Finance Core | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| PaymentRequest (owned by BillingAccount) | Finance | Finance Core | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| Payment (owned by BillingAccount) | Finance | Finance Core | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| PaymentAllocation (owned by BillingAccount) | Finance | Finance Core | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| Refund, CreditTransfer, FinancialDiscount, LedgerEntry | Finance (BillingAccount) | Finance Core | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| Study Contract ownership | Enrollment | Cross-BC | [A] RATIFIED (FIN-001) |
| Enrollment owns LessonEntitlement | Enrollment | Entitlement | [A] RATIFIED (ADR-046) |
| Group owns operational pricing | Group | Pricing Config | [A] RATIFIED (ADR-044) |

### 3.2 BC Ownership Separation [A]

The following ownership boundaries are FIXED and must NOT be altered by G-DEC decisions:

| BC | Owns | Does NOT Own |
|---|---|---|
| **Group** | Pricing/configuration (amount, unit type, unit quantity) | Monetary truth, entitlement truth |
| **Finance** | Monetary truth and recorded financial facts (BillingAccount, Ledger) | Entitlement quantity, entitlement lifecycle, pricing configuration |
| **Enrollment** | Entitlement truth and entitlement lifecycle (LessonEntitlement) | Monetary truth, pricing configuration |

**This separation is preserved by all G-DEC decisions. No G-DEC decision transfers ownership between BCs.**

### 3.3 ADR-047 Ratified Decisions [A]

| Decision | Status | Multi-Institution Impact |
|---|---|---|
| R-1: Entitlement count from Group config | [A] RATIFIED | PRESERVED — "session" could become "unit type" |
| R-2: Enrollment owns rule; Group provides inputs; Finance provides facts | [A] RATIFIED | PRESERVED |
| R-3: No universal formula | [A] RATIFIED | PRESERVED |
| R-4: Payment confirms basis, does not derive count | [A] RATIFIED | PRESERVED WITHOUT REINTERPRETATION |
| R-5: 1750 DA = 8 lessons is example, not rule | [A] RATIFIED | PRESERVED — generic model treats amounts as configurable |
| R-6: Entitlement count may vary by Group config and period | [A] RATIFIED | PRESERVED |
| R-7: Group change transfers entitlement as-is | [A] RATIFIED | PRESERVED |
| R-8: Subject change transfers applicable entitlement | [A] RATIFIED | PRESERVED |
| R-9: Carry-over is separate from creation | [A] RATIFIED | PRESERVED |
| R-10: Standard paid entitlement requires authoritative financial basis | [A] RATIFIED | PRESERVED |

### 3.4 SD-026 Ratified Decisions [A]

| Decision | Status | Multi-Institution Impact |
|---|---|---|
| SD-026-A: Group provides session-configuration input | [A] APPROVED | PRESERVED — "session" could become "unit type" |
| SD-026-B: No universal price→session formula | [A] APPROVED | PRESERVED — generic model also has no universal formula |
| SD-026-C: Payment amount does not derive session count | [A] APPROVED | PRESERVED WITHOUT REINTERPRETATION |
| SD-026-D: Partial payment deferred | [D] DEFERRED | UNCHANGED — independently deferred |

### 3.5 ADR-044 Ratified Design [A]

Group is designated as the owner of operational pricing (ADR-044, BR-FIN-035). However:
- No group price field exists in the codebase (ADR-030 R-7, ADR-035 §R-7)
- No GroupPriceSet event exists
- Contract amounts are entered manually by the operator
- PriceSnapshot is deferred (BD-009, ADR-020 D6)

**[A] RATIFIED DESIGN, NOT IMPLEMENTED**

### 3.6 Gate 1 Principle [A]

Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules.

### 3.7 Integration Contract [A]

CrossBCEventRouter / InboxProcessor (I-001) for cross-boundary event delivery. PaymentRecordedConsumer (Finance → Enrollment integration).

---

## 4. Genericity Problem Statement

### 4.1 Current Architecture Assumption

The current ratified architecture has a lesson-oriented entitlement model:
- Enrollment owns LessonEntitlement (ADR-046) — the entity is named "LessonEntitlement"
- Current entitlement model is lesson-oriented (ADR-046, I-004)
- "Subject enrollment" is the entitlement anchoring unit (SD-013, SD-014)
- Pricing is expressed as a monetary amount for a subject (1750 DA per subject)
- The relationship between amount and lesson count is determined by Group config (SD-026-A)
- Payment confirms the financial basis but does not derive lesson count (SD-026-C)

**The underlying unit-type abstraction is an open governance question.** The entity name "LessonEntitlement" reflects the current MAS-specific implementation. Whether the unit type is configurable across institutions is what G-DEC-1 addresses. This proposal does NOT rename LessonEntitlement.

### 4.2 Multi-Institution Reality

The Project Owner has expressed business direction that EduNova should support multiple institutions with different educational models:

| Institution | Unit Type | Financial Basis | Billing Period |
|---|---|---|---|
| MAS Language | lesson | 1750 DA ↔ 8 lessons | Monthly |
| Tutoring Center | session | 3000 DA ↔ 4 sessions | Flexible |
| Nursery | period | 25000 DA ↔ 1 period | Monthly |
| Professional Training | module | 50000 DA ↔ 12 modules | Per-course |
| Cooking School | class | 8000 DA ↔ 4 classes | Per-course |

**[C] ILLUSTRATIVE — NOT RATIFIED**

### 4.3 The Gap

The current ratified governance does not explicitly define:

| Gap | Question | Impact |
|---|---|---|
| Unit type configurability | Is "entitlement unit type" a configurable concept? | Determines whether institutions can use different unit types |
| Unit quantity configurability | Is "entitlement unit quantity" a configurable concept? | Determines whether institutions can configure different quantities |
| Financial Basis concept | Should the relationship between amount and units be governed? | Determines whether the amount↔units relationship is a first-class concept |
| Pricing ownership scope | What does Group's operational pricing ownership encompass? | Determines scope of Group pricing configuration |
| Pricing effective dating | Is pricing effective-dated or versioned? | Determines historical price traceability |

---

## 5. G-DEC-1: Entitlement Unit Type Configurability

### 5.1 Business Question

**Should "entitlement unit type" be a configurable concept, or is the current lesson-oriented model sufficient?**

### 5.2 Current Ratified Facts [A]

| Fact | Source |
|---|---|
| Enrollment owns LessonEntitlement | ADR-046 [A] |
| Current entitlement model is LessonEntitlement and is lesson-oriented | ADR-046, I-004 [A] |
| "LessonEntitlement" is the entity name | I-004 [A] |
| SD-026-A: Group provides session-configuration input | ADR-047 [A] |
| SD-026-R5: 1750 DA = 8 lessons is example, not rule | ADR-047 [A] |
| ADR-046 R-6: Entitlement count may vary by Group config and period | ADR-047 [A] |

### 5.3 Governance Gap

The current governance has a lesson-oriented entitlement model. This is consistent with MAS Académie's initial reference implementation. However, if EduNova supports multiple institutions with different unit types (sessions, modules, periods, classes), the question of whether the unit type is configurable becomes relevant.

**This proposal does NOT rename LessonEntitlement.** Entity naming is a separate governance question (NM-DEC-1).

### 5.4 Multi-Institution Implications

| Institution | Current Unit Type | Would Configurable Unit Type Help? |
|---|---|---|
| MAS Language | lesson | NO — lesson is correct |
| Tutoring Center | session | YES — session ≠ lesson |
| Nursery | period | YES — period ≠ lesson |
| Professional Training | module | YES — module ≠ lesson |
| Cooking School | class | YES — class ≠ lesson |

**If unit type is NOT configurable:** EduNova is limited to lesson-based institutions.
**If unit type IS configurable:** EduNova can support any institutional unit type.

### 5.5 BC Ownership Implications

| BC | Current Ownership | Impact |
|---|---|---|
| Finance | BillingAccount, Ledger, monetary truth | NO IMPACT — Finance does not understand unit types |
| Enrollment | LessonEntitlement, entitlement lifecycle | MINOR — Enrollment owns entitlement; unit type configurability is a configuration concern, not an ownership change |
| Group | Operational pricing (ADR-044) | MINOR — Group configures unit type for its institution |
| Program/Subject | Academic structure | MINOR IMPACT — Academic structure may relate to unit type |

### 5.6 Dependencies

| Dependency | Type | Impact |
|---|---|---|
| ADR-046 (LessonEntitlement ownership) | PRESERVED | Enrollment still owns entitlement; entity name may need separate governance |
| ADR-047 R-5 (1750 DA = 8 lessons is example) | PRESERVED | Generic model already treats amounts as configurable |
| SD-026-A (Group provides session-config input) | PRESERVED | Group configures; unit type configurability is orthogonal |
| SD-026-C (Payment does not derive session count) | PRESERVED | Independent of unit type configurability |
| G-DEC-3 (Financial Basis concept) | INFORMING | If Financial Basis is adopted, unit type configurability informs its definition; NOT a prerequisite |

### 5.7 Decision Options [B]

| Option | Description | Implications |
|---|---|---|
| **G-DEC-1-A** | Unit type remains lesson-oriented (current model) | EduNova limited to lesson-based institutions |
| **G-DEC-1-B** | Unit type is CONFIGURABLE per institution | EduNova supports any unit type; governance required for unit type taxonomy |
| **G-DEC-1-C** | Unit type is CONFIGURABLE per Group | Group chooses unit type; governance required for unit type validation |
| **G-DEC-1-D** | DEFER until multi-institution support is needed | No governance action now; revisit when second institution onboarded |

### 5.8 Decision Classification

| Option | Layer | Status |
|---|---|---|
| G-DEC-1-A | Entitlement | [B] GOVERNANCE PROPOSAL |
| G-DEC-1-B | Entitlement | [B] GOVERNANCE PROPOSAL |
| G-DEC-1-C | Entitlement | [B] GOVERNANCE PROPOSAL |
| G-DEC-1-D | Entitlement | [D] DEFERRED |

---

## 6. G-DEC-2: Entitlement Unit Quantity Configurability

### 6.1 Business Question

**Should "entitlement unit quantity" be a configurable concept, or is it fixed per institution?**

### 6.2 Current Ratified Facts [A]

| Fact | Source |
|---|---|
| SD-026-A: Group provides session-configuration input | ADR-047 [A] |
| SD-026-R3: No universal formula | ADR-047 [A] |
| SD-026-R5: 1750 DA = 8 lessons is example, not rule | ADR-047 [A] |
| ADR-046 R-6: Entitlement count may vary by Group config and period | ADR-047 [A] |
| Group owns operational pricing (ADR-044) | ADR-044 [A] |

### 6.3 Governance Gap

The current governance states that Group provides session-configuration input (SD-026-A) and that no universal formula exists (SD-026-R3). However, it does not explicitly define whether the unit quantity is a configurable parameter of the pricing configuration, or whether it is determined at runtime by some other mechanism.

### 6.4 Multi-Institution Implications

| Institution | Unit Quantity | Would Configurable Quantity Help? |
|---|---|---|
| MAS Language | 8 lessons per subject | YES — different groups may have different quantities |
| Tutoring Center | 4 sessions per course | YES — different courses may have different quantities |
| Nursery | 1 period per month | YES — different programs may have different quantities |
| Professional Training | 12 modules per course | YES — different programs may have different quantities |

**If unit quantity is NOT configurable:** EduNova is limited to institutions with a single fixed quantity.
**If unit quantity IS configurable:** Group configures quantity per institution/program/offering.

### 6.5 BC Ownership Implications

| BC | Current Ownership | Impact |
|---|---|---|
| Finance | BillingAccount, monetary truth | NO IMPACT — Finance records monetary amounts, not unit quantities |
| Enrollment | LessonEntitlement, entitlement lifecycle | MINOR — Enrollment applies the quantity in entitlement creation; configurability is a configuration concern |
| Group | Operational pricing (ADR-044) | MINOR — Group configures quantity as part of pricing configuration |
| Program/Subject | Academic structure | MINOR IMPACT — Academic structure may relate to quantity |

### 6.6 Dependencies

| Dependency | Type | Impact |
|---|---|---|
| ADR-046 (LessonEntitlement ownership) | PRESERVED | Enrollment still owns entitlement |
| ADR-047 R-1 (Entitlement count from Group config) | PRESERVED | Group provides; configurability is orthogonal |
| SD-026-A (Group provides session-config input) | PRESERVED | Already ratified that Group provides config |
| SD-026-C (Payment does not derive session count) | PRESERVED | Independent of unit quantity configurability |
| G-DEC-1 (Unit type configurability) | RELATED | If unit type is configurable, unit quantity likely is too; but each is independently decidable |
| G-DEC-3 (Financial Basis concept) | INFORMING | If Financial Basis is adopted, unit quantity informs its definition; NOT a prerequisite |

### 6.7 Decision Options [B]

| Option | Description | Implications |
|---|---|---|
| **G-DEC-2-A** | Unit quantity is FIXED per institution | Each institution has a single unit quantity |
| **G-DEC-2-B** | Unit quantity is CONFIGURABLE per Group | Group configures quantity per offering |
| **G-DEC-2-C** | Unit quantity is CONFIGURABLE per offering | Each offering can have a different quantity |
| **G-DEC-2-D** | DEFER until multi-institution support is needed | No governance action now |

### 6.8 Decision Classification

| Option | Layer | Status |
|---|---|---|
| G-DEC-2-A | Entitlement | [B] GOVERNANCE PROPOSAL |
| G-DEC-2-B | Entitlement | [B] GOVERNANCE PROPOSAL |
| G-DEC-2-C | Entitlement | [B] GOVERNANCE PROPOSAL |
| G-DEC-2-D | Entitlement | [D] DEFERRED |

---

## 7. G-DEC-3: Financial Basis Concept Adoption

### 7.1 Business Question

**Should "Financial Basis" — the configured relationship between a monetary amount and an entitlement quantity for a specific institution/offering/period — be adopted as a governed concept?**

### 7.2 Current Ratified Facts [A]

| Fact | Source |
|---|---|
| Finance records monetary amounts via BillingAccount | FIN-001/FIN-002/FIN-003 [A] |
| Payment confirms financial basis, does not derive count | SD-026-C [A] |
| Group provides session-configuration input | SD-026-A [A] |
| No universal formula exists | SD-026-R3 [A] |
| 1750 DA = 8 lessons is example, not rule | SD-026-R5 [A] |
| Finance understands monetary truth only | Finance BC [A] |
| Finance does NOT understand what monetary amounts pay for | Finance BC [A] |

### 7.3 Governance Gap

The current governance treats the relationship between monetary amounts and entitlement quantities as implicit — determined by Group configuration but not explicitly governed as a first-class concept. This creates ambiguity about:

- Whether the amount↔units relationship is a governed entity
- Who owns the relationship
- Whether the relationship is versioned or effective-dated
- How the relationship is communicated across BCs

### 7.4 Financial Basis Decomposition

The Financial Basis concept decomposes into sub-concepts:

| Sub-Concept | Possible Owner | Current Source | Layer |
|---|---|---|---|
| **Pricing configuration** (amount ↔ unit type, unit quantity) | Group (ADR-044) | ADR-044 | Pricing Config |
| **Financial fact** (payment recorded, amount paid) | Finance (BillingAccount) | FIN-001/FIN-002 | Finance Core |
| **Entitlement basis** (unit type, unit quantity, enrollment reference) | Enrollment (ADR-046) | ADR-046 | Entitlement |
| **Mapping rule** (how financial facts translate to entitlement) | Enrollment (ADR-047) | ADR-047 | Entitlement |
| **Cross-BC reference/contract** (how Finance facts reach Enrollment) | Governed by Integration Contract | Integration Contract Governance | Cross-BC |

### 7.5 Financial Basis Boundary Preservation [A]

**The Financial Basis, if adopted, must NOT cause Finance to derive entitlement quantity.** Finance continues to record monetary facts only. The Financial Basis is a cross-BC concept where:

- **Group** configures the pricing/configuration (amount, unit type, unit quantity)
- **Finance** records monetary truth (payment amount, payment status)
- **Enrollment** owns entitlement truth (entitlement quantity, entitlement lifecycle)

**Financial Basis must NOT reinterpret SD-026-C.** Payment amount does NOT mathematically derive session/lesson count. The Financial Basis describes the configured relationship; Finance does not compute entitlement from payment.

### 7.6 Multi-Institution Implications

| Institution | Financial Basis | Would Adoption Help? |
|---|---|---|
| MAS Language | 1750 DA ↔ 8 lessons per subject | YES — formalizes implicit relationship |
| Tutoring Center | 3000 DA ↔ 4 sessions per course | YES — different basis per offering |
| Nursery | 25000 DA ↔ 1 period per month | YES — different unit type and quantity |
| Professional Training | 50000 DA ↔ 12 modules per course | YES — different unit type and quantity |

**If Financial Basis is NOT adopted:** The amount↔units relationship remains implicit and ungoverned.
**If Financial Basis IS adopted:** The relationship becomes a first-class governed concept with clear ownership and lifecycle.

### 7.7 BC Ownership Implications

| BC | Current Ownership | Impact |
|---|---|---|
| Finance | BillingAccount, monetary truth | NO OWNERSHIP CHANGE — Finance continues to record monetary amounts; Financial Basis does NOT give Finance entitlement authority |
| Enrollment | LessonEntitlement, entitlement lifecycle | NO OWNERSHIP CHANGE — Enrollment continues to own entitlement; Financial Basis does NOT change Enrollment ownership |
| Group | Operational pricing (ADR-044) | NO OWNERSHIP CHANGE — Group continues to own operational pricing; Financial Basis formalizes what Group configures |
| Cross-BC | Integration Contract | MINOR — Financial Basis is communicated across BCs via existing Integration Contract |

### 7.8 Dependencies

| Dependency | Type | Impact |
|---|---|---|
| G-DEC-1 (Unit type configurability) | INFORMING | G-DEC-1 informs the definition of Financial Basis; NOT a mandatory prerequisite — Financial Basis can be discussed/adopted at conceptual level without deciding final unit taxonomy |
| G-DEC-2 (Unit quantity configurability) | INFORMING | G-DEC-2 informs the definition of Financial Basis; NOT a mandatory prerequisite |
| ADR-047 R-2 (Enrollment owns rule; Group provides inputs; Finance provides facts) | PRESERVED | Financial Basis does not change ownership |
| SD-026-C (Payment does not derive session count) | PRESERVED | Financial Basis must NOT reinterpret SD-026-C |
| Gate 1 (Finance supplies facts; Enrollment determines entitlement) | PRESERVED | Financial Basis is a cross-BC concept governed by Gate 1 |

### 7.9 Decision Options [B]

| Option | Description | Implications |
|---|---|---|
| **G-DEC-3-A** | Financial Basis IS adopted as a governed concept | First-class concept; ownership, lifecycle, and cross-BC delivery governed |
| **G-DEC-3-B** | Financial Basis is NOT adopted; pricing remains implicit | No governance action; amount↔units relationship remains implicit |
| **G-DEC-3-C** | Financial Basis is adopted as a DOCUMENTED pattern, not a governed entity | Documented cross-BC pattern; no formal ownership or lifecycle |
| **G-DEC-3-D** | DEFER until multi-institution support is needed | No governance action now |

### 7.10 Decision Classification

| Option | Layer | Status |
|---|---|---|
| G-DEC-3-A | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-3-B | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-3-C | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-3-D | Pricing Config | [D] DEFERRED |

---

## 8. G-DEC-4: Pricing Configuration Ownership Scope

### 8.1 Business Question

**What does Group's operational pricing ownership encompass, while preserving: Group = operational pricing owner, Finance = monetary truth, Enrollment = entitlement truth?**

### 8.2 Current Ratified Facts [A]

| Fact | Source |
|---|---|
| Group owns operational pricing | ADR-044 [A] |
| Finance owns monetary truth (BillingAccount, Ledger) | FIN-001/FIN-002 [A] |
| Enrollment owns entitlement truth (LessonEntitlement) | ADR-046 [A] |
| No group price field exists in codebase | ADR-030 R-7, ADR-035 §R-7 [A] |
| Contract amounts entered manually by operator | Current implementation [A] |
| PriceSnapshot deferred | BD-009, ADR-020 D6 [D] |

### 8.3 Governance Gap

Group is designated as the owner of operational pricing (ADR-044), but the current governance does not define the scope of that ownership:

- Does "operational pricing" include monetary price configuration? YES (already ratified)
- Does "operational pricing" include unit type configuration? UNDECIDED
- Does "operational pricing" include unit quantity configuration? UNDECIDED
- Does "operational pricing" include applicability/version metadata? UNDECIDED

**G-DEC-4 clarifies the SCOPE of Group's existing ownership.** It does NOT transfer ownership to Enrollment, Finance, Program, or a new BC. Any ownership transfer would require a separate governance decision.

### 8.4 Scope Analysis

The pricing configuration concept has dimensions whose scope归属 may be clarified:

| Dimension | Current Owner | Scope Question |
|---|---|---|
| **Monetary amount** (what the customer pays) | Group (ADR-044) | Already within Group scope — RATIFIED |
| **Unit type** (what the amount covers) | Group (ADR-044) / Enrollment (applies it) | Is unit type configuration within Group scope? |
| **Unit quantity** (how many units the amount covers) | Group (ADR-044) / Enrollment (applies it) | Is unit quantity configuration within Group scope? |
| **Effective dates** (when the pricing applies) | UNDECIDED | Is effective dating within Group scope? |
| **Version history** (what changed and when) | UNDECIDED | Is versioning within Group scope? |

### 8.5 Multi-Institution Implications

| Institution | Pricing Complexity | Scope Implication |
|---|---|---|
| MAS Language | Simple: amount per subject | Group scope = amount only; straightforward |
| Tutoring Center | Medium: amount per course with different quantities | Group scope should include quantity |
| Nursery | Simple: amount per period | Group scope = amount + period type |
| Professional Training | Complex: amount per module with module grouping | Group scope should include module configuration |

### 8.6 BC Ownership Implications

| BC | Current Ownership | Impact |
|---|---|---|
| Finance | BillingAccount, monetary truth | NO CHANGE — Finance continues to record monetary amounts |
| Enrollment | LessonEntitlement, entitlement lifecycle | NO CHANGE — Enrollment continues to own entitlement; consumes pricing configuration |
| Group | Operational pricing (ADR-044) | SCOPE CLARIFICATION — Group's existing ownership scope is defined |

### 8.7 Dependencies

| Dependency | Type | Impact |
|---|---|---|
| ADR-044 (Group owns operational pricing) | PRESERVED | Ownership principle preserved; scope to be defined |
| G-DEC-3 (Financial Basis concept) | INFORMING | If Financial Basis is adopted, scope of Group configuration informs; NOT a prerequisite |
| Gate 1 (Finance supplies facts; Enrollment determines entitlement) | PRESERVED | Pricing configuration is a Group concept; Finance and Enrollment consume |
| PriceSnapshot (BD-009, ADR-020 D6) | RELATED | If pricing is effective-dated, PriceSnapshot becomes relevant |

### 8.8 Decision Options [B]

| Option | Description | Implications |
|---|---|---|
| **G-DEC-4-A** | Group scope = ALL pricing configuration (amount, unit type, unit quantity, effective dates, versioning) | Consistent with ADR-044; Group is single configuration owner for all pricing dimensions |
| **G-DEC-4-B** | Group scope = amount + unit type + unit quantity; effective dating/versioning governed separately | Group owns configuration content; metadata lifecycle governed separately |
| **G-DEC-4-C** | Group scope = amount only; unit type/quantity determined by Enrollment or Program | Narrower Group scope; requires separate governance for unit configuration |
| **G-DEC-4-D** | DEFER until multi-institution support is needed | No governance action now |

**Note:** Options B and C do NOT transfer ownership. They clarify what falls within Group's existing operational pricing scope vs. what requires separate governance. Any ownership transfer would require a separate governance decision.

### 8.9 Decision Classification

| Option | Layer | Status |
|---|---|---|
| G-DEC-4-A | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-4-B | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-4-C | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-4-D | Pricing Config | [D] DEFERRED |

---

## 9. G-DEC-5: Pricing Effective Dating and Versioning

### 9.1 Business Question

**Should pricing configuration be effective-dated and/or versioned?**

### 9.2 Current Ratified Facts [A]

| Fact | Source |
|---|---|
| PriceSnapshot deferred | BD-009, ADR-020 D6 [D] |
| BD-009: Price changes are not retroactive | BD-009 [A] |
| Group owns operational pricing | ADR-044 [A] |
| No group price field exists in codebase | ADR-030 R-7 [A] |

### 9.3 Governance Gap

The current governance defers PriceSnapshot (BD-009, ADR-020 D6) and does not explicitly define whether pricing configuration is effective-dated or versioned.

**Two distinct concepts:**

| Concept | Question | Purpose |
|---|---|---|
| **Version history** | What changed? | Answers "what was the previous configuration?" — audit trail |
| **Effective dating** | When does this configuration apply? | Answers "which configuration is active for a given date?" — applicability |

A configuration may be versioned without using explicit start/end validity periods. Versioning and effective dating are independent decisions.

### 9.4 Multi-Institution Implications

| Institution | Pricing Change Frequency | Versioning Need | Effective Dating Need |
|---|---|---|---|
| MAS Language | Low (annual) | LOW | LOW |
| Tutoring Center | Medium (quarterly) | MEDIUM | MEDIUM |
| Nursery | Low (annual) | LOW | LOW |
| Professional Training | High (per-course) | HIGH | HIGH |

**Versioning:** If pricing is versioned, each change is recorded; "what changed?" is answerable.
**Effective dating:** If pricing is effective-dated, each configuration has validity period; "when does this apply?" is answerable.

### 9.5 BC Ownership Implications

| BC | Current Ownership | Impact |
|---|---|---|
| Finance | BillingAccount, monetary truth | MINOR — Finance records monetary amounts at time of payment; effective dating is a Group concern |
| Enrollment | LessonEntitlement, entitlement lifecycle | SIGNIFICANT — Enrollment needs to know which pricing configuration applies to existing entitlements |
| Group | Operational pricing (ADR-044) | SIGNIFICANT — Group manages pricing configuration lifecycle |

### 9.6 Dependencies

| Dependency | Type | Impact |
|---|---|---|
| G-DEC-3 (Financial Basis concept) | INFORMING | If Financial Basis is adopted, versioning/effective dating is part of its lifecycle; NOT a prerequisite |
| G-DEC-4 (Pricing ownership scope) | INFORMING | Scope defines who manages versioning/effective dates; NOT a prerequisite |
| BD-009 (Price changes not retroactive) | PRESERVED | Effective dating supports non-retroactive changes |
| PriceSnapshot (BD-009, ADR-020 D6) | RELATED | PriceSnapshot becomes relevant if pricing is effective-dated |

### 9.7 Decision Options [B]

| Option | Description | Implications |
|---|---|---|
| **G-DEC-5-A** | Pricing IS effective-dated (start/end dates) AND versioned | Full traceability: "what changed?" and "when does this apply?" |
| **G-DEC-5-B** | Pricing IS versioned but NOT effective-dated | Version history answers "what changed?"; no explicit validity period |
| **G-DEC-5-C** | Pricing IS effective-dated but NOT versioned | Validity periods answer "when does this apply?"; no change history |
| **G-DEC-5-D** | Pricing is NEITHER effective-dated NOR versioned | No explicit pricing history or applicability mechanism is governed by this decision; changes may apply immediately according to the governing pricing rules |
| **G-DEC-5-E** | DEFER until multi-institution support is needed | No governance action now |

### 9.8 Decision Classification

| Option | Layer | Status |
|---|---|---|
| G-DEC-5-A | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-5-B | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-5-C | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-5-D | Pricing Config | [B] GOVERNANCE PROPOSAL |
| G-DEC-5-E | Pricing Config | [D] DEFERRED |

---

## 10. BC Ownership Analysis

### 10.1 Ownership Impact Matrix

| G-DEC | Finance Impact | Enrollment Impact | Group Impact | Cross-BC Impact |
|---|---|---|---|---|
| G-DEC-1 (Unit type) | NONE | NO OWNERSHIP CHANGE | Configures unit type | NONE |
| G-DEC-2 (Unit quantity) | NONE | NO OWNERSHIP CHANGE | Configures quantity | NONE |
| G-DEC-3 (Financial Basis) | NO OWNERSHIP CHANGE | NO OWNERSHIP CHANGE | NO OWNERSHIP CHANGE | Financial Basis bridges BCs |
| G-DEC-4 (Pricing scope) | NO OWNERSHIP CHANGE | NO OWNERSHIP CHANGE | SCOPE CLARIFICATION | Ownership clarity |
| G-DEC-5 (Effective dating) | Records at payment time | Consumes pricing info | Manages lifecycle | Version communication |

### 10.2 Ownership Preservation

All five G-DEC decisions preserve the existing ownership principles:

| Principle | Preserved By |
|---|---|
| Finance owns monetary truth (BillingAccount, Ledger) | G-DEC-1 through G-DEC-5 do NOT change Finance ownership |
| Enrollment owns entitlement truth (LessonEntitlement) | G-DEC-1 through G-DEC-5 do NOT change Enrollment ownership |
| Group owns operational pricing (ADR-044) | G-DEC-4 clarifies scope of Group ownership; does NOT transfer ownership |
| Gate 1: Finance supplies facts; Enrollment determines entitlement | G-DEC-3 Financial Basis bridges Finance and Enrollment via Gate 1 |

### 10.3 BC Boundary Preservation

All five G-DEC decisions preserve BC boundaries:

| BC Boundary | Preserved By |
|---|---|
| Finance → Enrollment: financial facts via Integration Contract | G-DEC-3 Financial Basis is a cross-BC concept, not a Finance ownership change |
| Enrollment → Finance: entitlement state is Enrollment-owned | G-DEC-1/2/3 do NOT change Enrollment ownership |
| Group → Finance/Enrollment: pricing configuration | G-DEC-4 clarifies Group scope; Finance and Enrollment consume |

---

## 11. Dependency Analysis

### 11.1 Decision Dependencies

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

### 11.2 Independent Decisions

| Decision | Independent? | Reason |
|---|---|---|
| G-DEC-1 (Unit type) | YES | No dependencies on other G-DEC decisions |
| G-DEC-2 (Unit quantity) | YES | No dependencies on other G-DEC decisions |
| G-DEC-3 (Financial Basis) | PARTIALLY | G-DEC-1 and G-DEC-2 inform but are NOT mandatory prerequisites — Financial Basis can be discussed/adopted at conceptual level without deciding final unit taxonomy |
| G-DEC-4 (Pricing scope) | PARTIALLY | G-DEC-3 informs but is NOT a mandatory prerequisite |
| G-DEC-5 (Effective dating) | PARTIALLY | G-DEC-3 and G-DEC-4 inform but are NOT mandatory prerequisites |

### 11.3 Downstream Dependencies

These decisions are SEPARATE from G-DEC and are NOT part of this proposal:

| Downstream Decision | Depends On | Status |
|---|---|---|
| Proportional calculation model | Separate governance question | [C] UNRATIFIED |
| SD-026-D (partial payment) | Independent deferred governance | [D] DEFERRED — NOT dependent on proportional calculation |
| I-004 sufficiency predicate | SD-026-D | [D] BLOCKED |
| I-004 implementation | Sufficiency predicate | NOT AUTHORIZED |

**SD-026-D is independently deferred governance.** Proportional calculation is a separate governance question. They are related because proportional calculation may affect one possible partial-payment model, but neither is automatically established as a prerequisite of the other. Model C (partial payment establishes a financial fact but does not itself determine entitlement sufficiency) remains possible without proportional entitlement.

---

## 12. Impact on ADR-047

### 12.1 ADR-047 Preservation

All five G-DEC decisions preserve ADR-047 ratified decisions:

| ADR-047 Decision | Status | G-DEC Impact |
|---|---|---|
| R-1: Entitlement count from Group config | PRESERVED | G-DEC-1/2 do not change this; Group configures unit type/quantity |
| R-2: Enrollment owns rule; Group provides inputs; Finance provides facts | PRESERVED | G-DEC-3 Financial Basis does not change ownership |
| R-3: No universal formula | PRESERVED | G-DEC-1/2/3 do not introduce a universal formula |
| R-4: Payment confirms basis, does not derive count | PRESERVED WITHOUT REINTERPRETATION | G-DEC-3 does not change SD-026-C |
| R-5: 1750 DA = 8 lessons is example, not rule | PRESERVED | G-DEC-1/2/3 treat amounts as configurable |
| R-6: Entitlement count may vary by Group config and period | PRESERVED | G-DEC-1/2/3 support this |
| R-7: Group change transfers entitlement as-is | PRESERVED | G-DEC decisions do not change this |
| R-8: Subject change transfers applicable entitlement | PRESERVED | G-DEC decisions do not change this |
| R-9: Carry-over is separate from creation | PRESERVED | G-DEC decisions do not change this |
| R-10: Standard paid entitlement requires authoritative financial basis | PRESERVED | G-DEC-3 Financial Basis supports this |

### 12.2 ADR-047 Does NOT Require Revision

Any configuration changes resulting from G-DEC decisions are future governance actions that do NOT modify ADR-047.

---

## 13. Impact on SD-026-D

### 13.1 SD-026-D Current State

| Aspect | Status |
|---|---|
| SD-026-D: Partial payment treatment deferred | [D] DEFERRED — independently deferred governance |
| I-004 Decision 0: PATH B selected | [A] DECIDED |
| Three models presented: A, B, C | [B] PROPOSALS |

### 13.2 G-DEC Impact on SD-026-D

| G-DEC | Impact on SD-026-D |
|---|---|
| G-DEC-1 (Unit type) | MINOR — unit type configurability affects how partial payment entitlement is expressed |
| G-DEC-2 (Unit quantity) | MINOR — unit quantity configurability affects how partial payment entitlement is calculated |
| G-DEC-3 (Financial Basis) | INFORMING — Financial Basis may inform how monetary amounts map to entitlement units; partial payment may use this mapping |
| G-DEC-4 (Pricing scope) | MINOR — scope clarity helps define who governs partial payment behavior |
| G-DEC-5 (Effective dating) | MINOR — effective dating affects which pricing applies to partial payments |

### 13.3 SD-026-D Remains Deferred

G-DEC decisions do NOT resolve SD-026-D. SD-026-D is independently deferred governance. Proportional calculation is a separate governance question that may affect one possible partial-payment model, but neither is a prerequisite of the other.

Model C (partial payment establishes a financial fact but does not itself determine entitlement sufficiency) remains possible without proportional entitlement.

---

## 14. Impact on I-004

### 14.1 I-004 Current State

| Aspect | Status |
|---|---|
| I-004 Decision 0: PATH B selected | [A] DECIDED |
| SD-026-D remains unresolved | [D] DEFERRED |
| Sufficiency predicate blocked | [D] BLOCKED |
| I-004 implementation NOT AUTHORIZED | NOT AUTHORIZED |

### 14.2 G-DEC Impact on I-004

| G-DEC | Impact on I-004 |
|---|---|
| G-DEC-1 (Unit type) | MINOR — unit type configurability affects how entitlement is expressed |
| G-DEC-2 (Unit quantity) | MINOR — unit quantity configurability affects how entitlement is calculated |
| G-DEC-3 (Financial Basis) | INFORMING — Financial Basis may inform the sufficiency equation |
| G-DEC-4 (Pricing scope) | MINOR — scope clarity helps define who governs sufficiency |
| G-DEC-5 (Effective dating) | MINOR — effective dating affects which pricing applies |

### 14.3 I-004 Remains Not Authorized

G-DEC decisions do NOT authorize I-004 implementation. I-004 requires sufficiency predicate decision first, which requires SD-026-D resolution. SD-026-D is independently deferred governance. None of these are part of this proposal.

---

## 15. Explicit Non-Decisions

This proposal explicitly DOES NOT decide:

| Topic | Status | Reason |
|---|---|---|
| Proportional calculation model | [C] UNRATIFIED | Separate governance decision |
| Fractional units | [D] OPEN | Separate governance question |
| Minimum payment threshold | [D] OPEN | Separate governance question |
| SD-026-D (partial payment) | [D] DEFERRED | Independently deferred governance |
| SD-026-C reinterpretation | [A] RATIFIED | Must not be reinterpreted |
| I-004 sufficiency predicate | [D] BLOCKED | Requires SD-026-D first |
| I-004 implementation authorization | NOT AUTHORIZED | Requires sufficiency predicate first |
| LessonEntitlement entity renaming | [A] RATIFIED | Entity naming is separate |
| Finance architecture (BillingAccount/CashSession) | [A] FIXED | Not reopenable |
| ADR-035 aggregate question | [H] SUPERSEDED | Already resolved by FIN-001/FIN-002 |
| Carry-over governance | [D] OPEN | Separate governance question |
| Naming governance | [D] OPEN | Separate governance question |
| Code changes | NOT AUTHORIZED | Governance only |
| Test changes | NOT AUTHORIZED | Governance only |
| Migration changes | NOT AUTHORIZED | Governance only |

---

## 16. Project Owner Decision Surface

The Project Owner — Operative Architecture Authority is asked to decide on the following. The dependency map (Section 11) shows which decisions inform others.

### 16.1 G-DEC-1: Entitlement Unit Type Configurability

| # | Question | Options |
|---|---|---|
| G-DEC-1 | Should Entitlement Unit Type be a configurable concept? | A: Lesson-oriented (current model) / B: Configurable per institution / C: Configurable per Group / D: Defer |

**Independent** — no prerequisites.

### 16.2 G-DEC-2: Entitlement Unit Quantity Configurability

| # | Question | Options |
|---|---|---|
| G-DEC-2 | Should Entitlement Unit Quantity be a configurable concept? | A: Fixed per institution / B: Configurable per Group / C: Configurable per offering / D: Defer |

**Independent** — no prerequisites.

### 16.3 G-DEC-3: Financial Basis Concept Adoption

| # | Question | Options |
|---|---|---|
| G-DEC-3 | Should "Financial Basis" be adopted as a governed concept? | A: Adopted as governed concept / B: Not adopted / C: Adopted as documented pattern / D: Defer |

**Informed by:** G-DEC-1, G-DEC-2 (NOT mandatory prerequisites — Financial Basis can be discussed/adopted at conceptual level without deciding final unit taxonomy).

### 16.4 G-DEC-4: Pricing Configuration Ownership Scope

| # | Question | Options |
|---|---|---|
| G-DEC-4 | What does Group's operational pricing ownership scope encompass? | A: All (amount, type, quantity, dates, versioning) / B: Content (amount, type, quantity); metadata separate / C: Amount only; type/quantity separate / D: Defer |

**Informed by:** G-DEC-3 (NOT mandatory prerequisite). **Does NOT transfer ownership** — clarifies scope of Group's existing ADR-044 ownership.

### 16.5 G-DEC-5: Pricing Effective Dating and Versioning

| # | Question | Options |
|---|---|---|
| G-DEC-5 | Should pricing configuration be effective-dated and/or versioned? | A: Effective-dated AND versioned / B: Versioned only / C: Effective-dated only / D: Neither / E: Defer |

**Informed by:** G-DEC-3, G-DEC-4 (NOT mandatory prerequisites).

---

## 17. Final Governance Status

| Decision | Layer | Selected Option | Meaning | Informed By | Status |
|---|---|---|---|---|---|
| G-DEC-1 | Entitlement | C | Group-configurable unit type | None (independent) | [A] RATIFIED |
| G-DEC-2 | Entitlement | B | Group-configurable unit quantity | None (independent) | [A] RATIFIED |
| G-DEC-3 | Pricing Config | A | Financial Basis governed cross-BC concept | G-DEC-1, G-DEC-2 inform | [A] RATIFIED |
| G-DEC-4 | Pricing Config | B | Group owns amount + unit type + unit quantity; metadata separate | G-DEC-3 informs | [A] RATIFIED |
| G-DEC-5 | Pricing Config | A | Effective-dated AND versioned | G-DEC-3, G-DEC-4 inform | [A] RATIFIED |

### Preserved Ratified Decisions

| Decision | Source | Status |
|---|---|---|
| Finance owns monetary truth | FIN-001/FIN-002 | [A] PRESERVED |
| BillingAccount is Finance aggregate root | FIN-001/FIN-002/FIN-003 | [A] PRESERVED |
| CashSession is Finance aggregate root | FIN-001/FIN-002/FIN-003 | [A] PRESERVED |
| Ledger is SSoT | FIN-001/FIN-002/FIN-003 | [A] PRESERVED |
| Study Contract belongs to Enrollment | FIN-001 | [A] PRESERVED |
| Enrollment owns LessonEntitlement | ADR-046 | [A] PRESERVED |
| Group owns operational pricing | ADR-044 | [A] PRESERVED |
| SD-026-A: Group provides session-config input | ADR-047 | [A] PRESERVED |
| SD-026-B: No universal formula | ADR-047 | [A] PRESERVED |
| SD-026-C: Payment does not derive session count | ADR-047 | [A] PRESERVED WITHOUT REINTERPRETATION |
| SD-026-D: Partial payment deferred | ADR-047 | [D] PRESERVED — independently deferred |
| ADR-047 R-1 through R-10 | ADR-047 | [A] PRESERVED |
| Gate 1 principle | Gate 1 | [A] PRESERVED |
| Integration Contract Governance | Integration Contract | [A] PRESERVED |
| I-004 Decision 0: Path B | I-004 | [A] PRESERVED |
| I-004 implementation NOT AUTHORIZED | I-004 | NOT AUTHORIZED |

### Remaining Governance Decisions

| Category | Count | Critical |
|---|---|---|
| ~~Genericity & Configuration (G-DEC)~~ | ~~5~~ | ~~G-DEC-3 (Financial Basis)~~ — **RATIFIED** |
| Proportional Calculation (PC-DEC) | 4 | PC-DEC-2 (SD-026-C compatibility) |
| Entitlement Lifecycle (EL-DEC) | 4 | EL-DEC-1 (carry-over governance) |
| Naming (NM-DEC) | 3 | None critical |
| Partial Payment (PP-DEC) | 3 | PP-DEC-1 (SD-026-D model) |
| I-004 | 2 | I-004-D1 (sufficiency predicate) |
| **TOTAL** | **16 remaining** | **4 critical** |

### Acceptance Criteria

| Criterion | Status |
|---|---|
| Addresses G-DEC-1 through G-DEC-5 | ✅ Sections 5-9 |
| Does NOT decide proportional calculation | ✅ Section 15 |
| Does NOT decide SD-026-D | ✅ Section 15 |
| Does NOT reinterpret SD-026-C | ✅ Sections 7.5, 15 |
| Does NOT decide I-004 sufficiency | ✅ Section 15 |
| Does NOT rename LessonEntitlement | ✅ Sections 5.3, 15 |
| Does NOT authorize implementation | ✅ Throughout |
| Preserves Finance baseline (BillingAccount/CashSession) | ✅ Section 3 |
| Preserves Group pricing ownership (ADR-044) | ✅ Sections 8, 10 |
| Preserves ADR-046 (Enrollment entitlement ownership) | ✅ Section 12 |
| Preserves ADR-047 (R-1 through R-10) | ✅ Section 12 |
| Preserves SD-026-C exactly | ✅ Sections 7.5, 12 |
| Preserves I-004 Path B | ✅ Section 14 |
| Preserves I-004 NOT AUTHORIZED | ✅ Section 14 |
| SD-026-D NOT dependent on proportional calculation | ✅ Sections 11.3, 13.3 |
| I-004 dependency chain corrected | ✅ Section 11.1 |
| G-DEC-3 NOT dependent on G-DEC-1/2 as prerequisites | ✅ Sections 7.8, 11.2 |
| G-DEC-4 does NOT reopen ownership | ✅ Sections 8.3, 8.8 |
| G-DEC-5 separates versioning from effective dating | ✅ Section 9.3 |
| Financial Basis boundary preserved | ✅ Section 7.5 |
| No code changes | ✅ |
| No test changes | ✅ |
| No migration changes | ✅ |
| No frozen artifact changes | ✅ |
| No governance decision made | ✅ |
| No new implementation authorized | ✅ |

---

**Document version:** Revision 2.1
**Author:** hawiyat-composer v2.0
**Date:** 2026-09-18
**Status:** RATIFIED — G-DEC-1 THROUGH G-DEC-5 (see `I-004_GDEC_RATIFICATION_DECISION.md`)
**Decision Authority:** Project Owner — Operative Architecture Authority
**Implementation Authorization:** NOT AUTHORIZED
**Files modified:** NONE
**Code modified:** NONE
**Tests modified:** NONE
**Migrations modified:** NONE
**Existing governance artifacts modified:** NONE
