# Family-Level Financial Responsibility — Governance Decision Proposal (Draft)

## 1. Document Control

| Field | Value |
|---|---|
| Document Type | Governance Decision **Proposal — DRAFT** (analytical selections only) |
| Title | Family-Level Financial Responsibility — Analytical Selections and Preserved Distinctions |
| Status | **DRAFT — NOT RATIFIED — NOT REGISTERED — NO GOVERNANCE DECISION ID** |
| Created | 2026-10-31 |
| Revision | 1.0 |
| Ratification | **NONE.** This document ratifies nothing and creates no delegation or authority. |
| Technical Design | **NOT AUTHORIZED** |
| Implementation | **NOT AUTHORIZED** |
| Companion document | `backend/governance/FAMILY_LEVEL_FINANCIAL_RESPONSIBILITY_GOVERNANCE_REVIEW.md` (GOVERNANCE REVIEW — NOT A RATIFIED DECISION) |

**Provenance note.** The task instruction referred to an existing file named `FAMILY_LEVEL_FINANCIAL_RESPONSIBILITY_GOVERNANCE_DECISION_PROPOSAL_DRAFT`. **No such file existed in the repository** at the time of this write; a repository-wide search found only `backend/governance/FAMILY_LEVEL_FINANCIAL_RESPONSIBILITY_GOVERNANCE_REVIEW.md`. This document is therefore created at that name under `backend/governance/`, and the existing review document is left unmodified.

**Statement classes used here**

| Class | Meaning |
|---|---|
| **PO DIRECTION** | Documented Project Owner business direction. Not formally ratified. |
| **ANALYTICAL SELECTION** | A choice discussed by the Project Owner as a working direction. Not ratified, not an approved proposal. |
| **SOURCE** | A fact from a cited repository source, with that source's own status. |
| **OPEN** | Unresolved. Not answered here. |

---

## 2. Purpose and Scope

**2.1 Purpose.** Record the analytical choices discussed for family-level financial responsibility, and preserve every existing distinction, status and open question that surrounds them.

**2.2 Scope.** Business-level documentation only. No ratification, no policy instrument, no technical design, no data model, no API, no workflow.

**2.3 Relationship to existing governance.** This draft adds nothing to the ratified baseline. Where a statement below touches a ratified rule, the rule is cited and left unchanged.

---

## 3. Source Register

| # | Source | Status stated in the source | Use here |
|---|---|---|---|
| S1 | `governance/STUDY_DUES_BUSINESS_TRUTH.md` §7, §17, §18, §24 | Document: "PROPOSED → PENDING BOARD RATIFICATION"; per-rule status recorded | SD-010, SD-036 to SD-040 wording and status |
| S2 | `docs/architecture/adr/ADR-037-students-domain-modernization.md` §18 | "APPROVED → FROZEN" | SD-036 / SD-037 authority |
| S3 | `backend/governance/I-004_SD026-D_DECISION_RECORD.md` §6.3, §9 | "DECIDED — FIVE DECISIONS RECORDED" | Allocation-driven principle; complete Payment Allocation policy NOT DECIDED |
| S4 | `backend/governance/I-004_GQ_PE1_DECISION_RECORD.md` §9.4, §16 | "RATIFIED / DECIDED BY PROJECT OWNER" | PC-DEC-3; Monetary Remainder definition |
| S5 | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | "RATIFIED — ARCHITECTURE BOARD APPROVED" | Enrollment owns Lesson Entitlement; Finance owns monetary truth |
| S6 | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | "RATIFIED — ARCHITECTURE BOARD APPROVED" | Finance establishes the financial basis; Enrollment determines entitlement |
| S7 | `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` §9 | "RATIFIED / ESTABLISHED" | Authority model; Integration Contract Governance APPROVED |
| S8 | `backend/governance/FAMILY_LEVEL_FINANCIAL_RESPONSIBILITY_GOVERNANCE_REVIEW.md` | "GOVERNANCE REVIEW — NOT A RATIFIED DECISION" | Baseline, definitions, and the eight open questions carried forward in §6 |

---

## 4. Analytical Selections

All five rows are **ANALYTICAL SELECTIONS**. None is ratified.

| Subject | Analytical selection | Class |
|---|---|---|
| Family financial responsibility | Shared family financial responsibility | ANALYTICAL SELECTION |
| Payment distribution | One payment may be distributed among multiple children / obligations | ANALYTICAL SELECTION |
| Allocation authority | Project Owner retains policy authority; operational authority must be governed separately | ANALYTICAL SELECTION |
| Partial allocation | Allowed; the remainder stays as general family-level credit | ANALYTICAL SELECTION |
| Allocation correction | Requires approval | ANALYTICAL SELECTION |

**4.1 Reading of these selections (ANALYSIS).**
- Row 3 deliberately splits policy authority from operational authority. It selects nothing about which roles may operate allocations; that question remains OPEN (§6, item 1).
- Row 5 states that correction requires approval. It does not identify who approves, what evidence is required, or whether a correction is a reversal or a re-allocation. Those remain OPEN.
- Rows 2 and 4 describe business intent. They do not lift the DEFERRED status of SD-038, SD-039 or SD-040, and they do not decide the complete Payment Allocation policy (§5).
- None of the five rows authorizes any calculation, any Financial Contribution, or any Lesson Entitlement.

---

## 5. Preserved Distinctions and Statuses

These are recorded as they stand. None is changed by this draft.

| Item | Position | Class |
|---|---|---|
| Student ≠ Payer | **SD-036 — RATIFIED** (S1 §17; authority S2) | SOURCE |
| Guardian ≠ Billing Account | **SD-037 — RATIFIED** (S1 §17; authority S2) | SOURCE |
| Billing Account covers multiple students | **SD-038 — DEFERRED** | SOURCE |
| Family financial responsibility | **SD-039 — DEFERRED** | SOURCE |
| Single payment may cover multiple children | **SD-040 — DEFERRED** | SOURCE |
| Payment may cover multiple obligations | **SD-010 — DEFERRED** | SOURCE |
| Allocation-driven principle | **DECIDED** — SD-026-D-3: Enrollment evaluates the contribution allocated by Finance to the relevant Financial Basis; no undifferentiated aggregate of student or family payments (S3 §6.3) | SOURCE |
| Complete Payment Allocation policy | **NOT DECIDED** (S3 §9) | SOURCE |
| Finance | Owns monetary truth and financial allocation (S5, S6, S7; S3 §7.1) | SOURCE |
| Enrollment | Owns Study Contract and Lesson Entitlement (S5, S6) | SOURCE |
| Allocation and entitlement | **Allocation does not automatically create Lesson Entitlement.** An allocation is a financial fact; entitlement creation is governed separately by ADR-046, ADR-047, GQ-PE-1 and the Sufficiency Predicate | SOURCE |
| PC-DEC-3 | RATIFIED — unchanged (S4 §16) | SOURCE |
| Identity Anchor D — ENROLLMENT / SUBJECT | RATIFIED — unchanged | SOURCE |

**5.1 Conceptual distinctions preserved.**

| Concept | What it is | Governing position |
|---|---|---|
| **Family-Level Unallocated Credit** | Money recorded in the family financial account and not yet allocated to a specific student obligation | PO DIRECTION only; term is descriptive |
| **Payment Allocation** | A financial allocation associating an amount with a particular obligation; Finance-owned | SD-026-D-3 principle DECIDED; complete policy NOT DECIDED; SD-040 DEFERRED |
| **Monetary Remainder** | An Enrollment computation result under PC-DEC-3, arising where complete units are extracted | PC-DEC-3 RATIFIED (S4) |

> **Family-Level Unallocated Credit is distinct from Payment Allocation and from Monetary Remainder.** The three are not combined, aggregated or equated by this draft.

**5.2 Project Owner business direction — status preserved exactly.**

> **PROJECT OWNER BUSINESS DIRECTION — DOCUMENTED, NOT FORMALLY RATIFIED**

- Direction: *"When a family payment is received without identifying a child or a specific financial obligation, the entire amount remains general family-level credit until management decides its allocation."*
- This status is unchanged from the companion review (S8 §5). It is not converted into an approved proposal or a ratified decision here.

---

## 6. Open Questions Carried Forward

These remain **OPEN**. This draft answers none of them.

**6.1 Family-level questions (unchanged, from S8 §9).**

| # | Question |
|---|---|
| 1 | Which management roles may authorize or execute allocations? |
| 2 | Can an allocation be partial? |
| 3 | Can one payment be allocated across multiple students and multiple obligations? |
| 4 | Can an allocation be reversed, corrected, or transferred to another student's obligation? |
| 5 | What approval evidence and audit trail are required? |
| 6 | How should refunds be treated after partial allocation? |
| 7 | How should the financial records distinguish unallocated family credit from allocated amounts? |
| 8 | What happens when the family has multiple Billing Accounts or changes its responsible payer? |

**6.2 Interaction with the §4 selections (ANALYSIS).** Selections 4 and 5 state *what* is permitted in principle (partial allocation; corrections need approval). They do not answer questions 1, 4 or 5, which govern *who* and *with what evidence*. No question above is thereby closed.

---

## 7. Status and Restrictions

- This document issues **no ratification**.
- The five §4 selections are **ANALYTICAL SELECTIONS**, not approved proposals.
- The Project Owner business direction retains **PROJECT OWNER BUSINESS DIRECTION — DOCUMENTED, NOT FORMALLY RATIFIED**.
- SD-038, SD-039, SD-040 and SD-010 remain **DEFERRED**; SD-036 and SD-037 remain **RATIFIED** and unchanged.
- ADR-046 and ADR-047 remain RATIFIED. Integration Contract Governance remains APPROVED. PC-DEC-3 and Identity Anchor D are unchanged.
- No governance decision ID is created. No ADR is created or modified. ADR-045 is untouched.
- No dependency-map, register or project-status change is made.
- Technical Design is **NOT AUTHORIZED**. Implementation is **NOT AUTHORIZED**.

**Explicit exclusions.** This draft does not ratify SD-038, SD-039, SD-040 or SD-010; does not decide the complete Payment Allocation policy; does not authorize any allocation operation; does not establish that an allocation creates entitlement; and does not reopen Monetary Remainder Aggregation.

---

## 8. Next Governance Step

Any of the following requires a separate, explicit Project Owner authorization. None is begun here:
- a decision whether the §4 selections become an approved proposal;
- governance answers to the §6.1 questions;
- a decision on SD-038, SD-039, SD-040 and SD-010.

**Final status: DOCUMENTATION ONLY — GOVERNANCE ANALYSIS — NO RATIFICATION — NO DELEGATION — NO TECHNICAL DESIGN AUTHORIZATION — NO IMPLEMENTATION AUTHORIZATION**
