# EduNova Governance Authority Model — Decision Proposal

**Document Type:** Governance Decision Proposal
**Scope:** EduNova Governance Authority
**Status:** PROPOSAL — REQUIRES AUTHORITY DECISION
**Decision Authority:** TO BE DETERMINED
**Implementation Authorization:** NOT GRANTED

**This document proposes clarification of the governance authority model. It does not itself ratify or establish an authority.**

---

## 1. Metadata

| Field | Value |
|-------|-------|
| Document type | Governance Decision Proposal |
| Scope | EduNova Governance Authority |
| Status | PROPOSAL — REQUIRES AUTHORITY DECISION |
| Decision authority | TO BE DETERMINED |
| Implementation authorization | NOT GRANTED |
| Files modified by this document | None |
| Source analysis | `backend/governance/EDUNOVA_ARCHITECTURE_GOVERNANCE_AUTHORITY_CLARIFICATION.md` |

**This document proposes clarification of the governance authority model. It does not itself ratify or establish an authority.**

---

## 2. Problem Statement

The EduNova repository references two distinct authority concepts in its governance documents:

1. **Architecture Board** — referenced as the decision authority in architecture-level governance decisions (ADR-046, ADR-047, Gate 1, Integration Contract, SD-026, I-004)
2. **Project Owner** — explicitly referenced as the ratification authority in several design-level governance decisions (EDUNOVA Teacher Assignment Identifier Ratification, Registration UX D1 Ratification, Subject Token Ratification, MAS Registration Import Mapping, Educational Segment Technical Design)

The repository does not establish the relationship between these two authority references. It is not clear from the existing governance documents whether:

- The Architecture Board and Project Owner are the same authority
- The Architecture Board is a subset of or delegates from the Project Owner
- The Architecture Board and Project Owner are independent authorities
- The Architecture Board exists as a constituted body at all

This ambiguity must be resolved before future governance decisions (including I-004 Decision 0) are treated as formally authoritative.

---

## 3. Evidence Summary

| Authority Reference | Repository Evidence | Context | Explicitly Defined? |
|---------------------|--------------------|---------|----|
| **Architecture Board** | ADR-046 §19: "Architecture Board Decision" / "RATIFIED — ARCHITECTURE BOARD APPROVED" | Architecture decision (Enrollment owns Lesson Entitlement) | NO — Board not constituted; no membership, procedure, or quorum defined |
| **Architecture Board** | ADR-047 header: "RATIFIED — ARCHITECTURE BOARD APPROVED" / "Architecture Board has been presented with a Board Decision Proposal" | Architecture decision (Fee → Lesson Entitlement Mapping) | NO — same pattern as ADR-046 |
| **Architecture Board** | Gate 1 Proposal: "Target: Architecture Board" / "The Architecture Board is asked to decide" | Integration governance principle | NO — proposal targets Board; Board not defined |
| **Architecture Board** | Integration Contract Proposal: "Target: Architecture Board" / "for Architecture Board approval" | Integration contract semantics | NO — same pattern |
| **Architecture Board** | SD-026 Proposal: "Document Type: Governance — Architecture Board Decision Proposal" / "presents four governance decisions to the Architecture Board" | Fee → entitlement governance | NO — proposal assumes Board exists |
| **Architecture Board** | I-004 Technical Plan: "Architecture Board" listed as authority for Gate 1 approval, Integration Contract approval, I-004 implementation authorization | I-004 governance chain | NO — references Board; Board not defined |
| **Project Owner** | Teacher Assignment Identifier Ratification: "Following the project owner's explicit review and approval, four identifier decisions are promoted from RECOMMENDED/OPEN to RATIFIED" / "Owner: Project owner" | Identifier design ratification | YES — Project Owner explicitly named as ratification authority |
| **Project Owner** | Registration UX D1 Ratification: "Owner: Project owner — this ratification is based on the owner's approval of the D1 decision" | Registration UX ratification | YES — same pattern |
| **Project Owner** | Subject Token Ratification: "Owner: Project owner — this ratification is based on the owner's approval of the Subject Token decision" | Subject token ratification | YES — same pattern |
| **Project Owner** | MAS Registration Import Mapping Proposal: "Nothing in this document is ratified by writing it. Every PROPOSED/OPEN item stays exactly that until the project owner approves it" | Import mapping proposal | YES — explicit statement that proposal writing does not constitute ratification |
| **Project Owner** | Educational Segment Technical Design: "The project owner explicitly approved exactly six decisions, promoted below from PROPOSED/OPEN to RATIFIED" / "REQUIRES EXPLICIT RATIFICATION for the project owner — never silently ratified" | Educational segment design | YES — explicit owner ratification |
| **Owner** | GOV-12: "GOV-04 through GOV-10 each need a decision the owner withheld" | Documentation synchronization | YES — "owner" referenced as withholding authority |
| **Implementation Authorization** | GOV-11: "Status: AUTHORIZED — implementation of the slice defined in §4 may proceed" | Teacher assignment API slice | YES — separate authorization act established; authority not explicitly named |

---

## 4. Governance Gap

**"Architecture Board is referenced as a governance authority"** does not establish that **"Architecture Board is operationally constituted and authorized to issue decisions."**

The repository evidence shows:
- "Architecture Board" appears as the target authority in Board Decision Proposals and in ratified ADRs
- No repository document defines who constitutes the Architecture Board, how it reaches decisions, or what its scope of authority is

**"Project Owner is referenced as a ratification authority"** does not by itself establish that **"Project Owner holds all architecture decision authority."**

The repository evidence shows:
- "Project Owner" appears as the explicit ratification authority in multiple EDUNOVA design-level decisions
- No repository document states that the Project Owner also exercises Architecture Board functions

**The missing governance definition is the relationship and scope of authority.**

The repository contains two authority references that are never reconciled:
- Architecture Board (architecture-level decisions)
- Project Owner (design-level ratifications)

Until this relationship is formally defined, the authority basis for future governance decisions remains ambiguous.

---

## 5. Decision Required

The authority decision must establish:

1. **Who exercises architecture decision authority** — the Architecture Board, the Project Owner, or a delegated authority
2. **Whether the Architecture Board exists as a formally constituted authority** — if so, its membership, decision procedure, quorum, and scope
3. **Whether the Project Owner exercises architecture authority when no separate Board exists** — if so, how "Architecture Board" in existing documents is to be interpreted
4. **If delegation exists, how it is defined** — the delegation instrument, scope, limits, and relationship to the Project Owner
5. **Which authority can:**
   - Approve architecture decisions (ADRs, integration contracts, sufficiency conditions)
   - Ratify governance decisions (design proposals, identifier decisions, mapping decisions)
   - Authorize implementation (separate authorization acts)
   - Certify completion (implementation certification)

**This document does not decide these items.** It proposes that they be decided.

---

## 6. Governance Model Options

The following three options are presented without ranking or recommendation.

### Option A — Formally Constituted Architecture Board

A formally constituted Architecture Board exists and issues Architecture Decisions.

**Board constitution:** A charter or constitution document defines the Board as a formal authority within the project governance structure.

**Membership:** The constitution defines who serves on the Board, how members are appointed, and how membership changes.

**Scope:** The constitution defines the Board's scope of authority — which decisions fall within its jurisdiction (e.g., ADRs, integration contracts, sufficiency conditions) and which do not (e.g., product decisions, operational decisions).

**Decision mechanism:** The constitution defines how the Board reaches decisions — vote, consensus, or other mechanism.

**Quorum:** The constitution defines quorum requirements for valid Board decisions.

**Delegation:** The constitution defines whether and how the Board can delegate authority.

**Relationship to Project Owner:** The constitution defines the relationship between the Board and the Project Owner — whether the Board is independent, advisory, or subordinate.

**Implications for future decisions:** "Architecture Board APPROVED" in governance documents would refer to a defined body with known authority. The authority basis for decisions such as ADR-046, ADR-047, and I-004 Decision 0 would be unambiguous.

### Option B — Project Owner as Operative Architecture Authority

The Project Owner explicitly exercises architecture decision authority. "Architecture Board" in existing documents is interpreted as a reference to the Project Owner's architecture decision authority.

**Project Owner authority:** The Project Owner is formally recognized as the operative authority for architecture decisions, governance ratifications, and implementation authorizations.

**Clarification of "Architecture Board":** Existing references to "Architecture Board" in ADR-046, ADR-047, Gate 1, Integration Contract, SD-026, and I-004 are interpreted as references to the Project Owner's architecture decision authority.

**Scope:** The Project Owner's scope includes architecture decisions, governance ratifications, and implementation authorizations — unless explicitly delegated.

**Approval/ratification mechanism:** The Project Owner approves or ratifies decisions through the mechanisms already evidenced in the repository (written instruction, explicit review and approval).

**Implementation authorization:** Implementation authorization remains a separate governance act, issued by the Project Owner after ratification.

**Implications for future decisions:** "Architecture Board APPROVED" and "Project Owner approved" would refer to the same authority. The authority basis for decisions would be unambiguous under this model.

**Important:** This document does not state that this is already the case. It describes the model that would apply if the Project Owner formally adopts this authority definition.

### Option C — Delegated Architecture Authority

A delegated architecture authority is explicitly established — someone or some body delegated by the Project Owner to make architecture decisions within defined scope.

**Delegation instrument:** A formal delegation document defines the delegated authority — who is delegated, from whom, within what scope, and subject to what limits.

**Scope:** The delegation defines which decisions fall within the delegated authority's jurisdiction (e.g., technical architecture decisions) and which remain with the Project Owner (e.g., product direction, business model).

**Limits:** The delegation defines constraints — maximum scope, required escalation, revocability.

**Delegation instrument requirements:** The delegation must be explicit, dated, and referenced in governance decisions issued under it.

**Decision-record requirements:** Governance decisions issued by the delegated authority reference the delegation as their authority basis.

**Relationship to Project Owner:** The delegated authority operates under the Project Owner's authority. The Project Owner retains the ability to revoke or modify the delegation.

**Implications for future decisions:** "Architecture Board" in governance documents would refer to the delegated authority. Decisions would reference the delegation as their authority basis.

**Important:** This document does not state that delegation currently exists. It describes the model that would apply if the Project Owner formally establishes a delegation.

---

## 7. Authority Responsibility Matrix

| Responsibility | Option A | Option B | Option C |
|----------------|----------|----------|----------|
| **Architecture decision** | Defined Board | Project Owner | Delegated authority |
| **Governance ratification** | To be defined in Board constitution | Project Owner (or as explicitly delegated) | To be defined in delegation instrument |
| **Implementation authorization** | Separate act (authority to be defined) | Separate act by Project Owner | Separate act by delegated authority or Project Owner |
| **Certification authority** | To be defined in Board constitution | To be defined by Project Owner | To be defined in delegation instrument |
| **Delegation** | Defined in Board constitution | N/A or explicitly defined | Explicitly defined in delegation instrument |
| **Record authority** | Board decision record | Owner decision record | Delegated authority record referencing delegation |

---

## 8. Historical Decision Treatment

**This proposal does NOT reopen, invalidate, or alter:**

- ADR-046 (Lesson Entitlement Ownership — RATIFIED)
- ADR-047 (Fee → Lesson Entitlement Mapping — RATIFIED)
- ADR-035 (Finance Monetary Truth — FROZEN)
- Gate 1 (Finance → Enrollment Integration Principle — APPROVED)
- Integration Contract Governance (APPROVED)
- I-002 (Lesson Entitlement Implementation — completed with certification)
- I-003 (Attendance Consequences Implementation — completed with certification)
- Any previously ratified governance decision

**Previous decisions remain in their current status.** This proposal does not retroactively question the authority under which those decisions were made.

**The purpose of this proposal is forward-looking:** future authority should be made explicit so that future decisions (including I-004 Decision 0) have an unambiguous authority basis.

---

## 9. I-004 Impact

| Element | Status |
|---------|--------|
| I-004 Decision 0 | PENDING |
| Path A | NOT SELECTED |
| Path B | NOT SELECTED |
| Sufficiency Predicate | BLOCKED |
| SD-026-D | DEFERRED |
| I-004 Implementation | NOT AUTHORIZED |

The authority model must be clarified before a future Architecture Board decision can be treated as formally authoritative. If the Board's authority is not established, a decision labeled "Architecture Board APPROVED" may lack a clear authority basis.

This does not mean I-004 is blocked by this proposal — it means the authority under which I-004 Decision 0 will be issued requires formal definition.

---

## 10. Decision Record Template

```
Decision:     [TO BE DECIDED]

Authority Model:
              [OPTION A / OPTION B / OPTION C — TO BE DECIDED]

Architecture Decision Authority:
              [TO BE DEFINED]

Governance Ratification Authority:
              [TO BE DEFINED]

Implementation Authorization Authority:
              [TO BE DEFINED]

Certification Authority:
              [TO BE DEFINED]

Relationship between Architecture Board and Project Owner:
              [TO BE DEFINED]

Effective Date:
              [TO BE DEFINED]
```

**These fields are intentionally blank.** They record the decision surface for the appropriate project authority.

---

## 11. Non-Decisions

This proposal explicitly preserves the following as NOT DECIDED:

| Non-Decision | Status |
|-------------|--------|
| Architecture Board constitution | NOT ESTABLISHED by this proposal |
| Project Owner architecture authority | NOT ESTABLISHED by this proposal |
| Delegation | NOT ESTABLISHED by this proposal |
| I-004 Path A/B decision | NOT MADE |
| Sufficiency Predicate decision | NOT MADE |
| SD-026-D resolution | NOT RESOLVED |
| I-004 implementation authorization | NOT GRANTED |
| Modification to ADR-046 | NOT PERMITTED (RATIFIED) |
| Modification to ADR-047 | NOT PERMITTED (RATIFIED) |
| Modification to ADR-035 | NOT PERMITTED (FROZEN) |
| Modification to Gate 1 | NOT PERMITTED (APPROVED) |
| Modification to Integration Contract Governance | NOT PERMITTED (APPROVED) |
| Modification to I-002 | NOT PERMITTED |
| Modification to I-003 | NOT PERMITTED |

---

## 12. Required Authority Action

The appropriate project authority must formally decide the governance authority model before future Architecture Board decisions are treated as formally authoritative.

This decision proposal identifies the governance gap, presents the evidence, describes the options, and provides a decision record template. It does not select an option or prescribe a substantive architecture choice.

The decision is for the appropriate project authority to make.

---

## 13. Final Status

**Governance Authority Model: PROPOSED — REQUIRES AUTHORITY DECISION**

**I-004 Decision 0: PENDING**

**I-004 Implementation: NOT AUTHORIZED**

| Element | Status |
|---------|--------|
| Governance authority model | PROPOSED — REQUIRES AUTHORITY DECISION |
| Option A (Constituted Board) | NOT SELECTED |
| Option B (Project Owner) | NOT SELECTED |
| Option C (Delegated Authority) | NOT SELECTED |
| I-004 Decision 0 | PENDING |
| I-004 Path A | NOT SELECTED |
| I-004 Path B | NOT SELECTED |
| I-004 Sufficiency Predicate | BLOCKED |
| I-004 Implementation | NOT AUTHORIZED |

---

**Document version:** 1.0
**Author:** hawiyat-composer v2.0
**Date:** 2026-09-15
**Status:** PROPOSAL — REQUIRES AUTHORITY DECISION
**Source analysis:** `backend/governance/EDUNOVA_ARCHITECTURE_GOVERNANCE_AUTHORITY_CLARIFICATION.md`
**Previous documents:** I-004 Sufficiency Condition Governance Decision Proposal, Revision 2; I-004 Decision 0 Path Analysis; I-004 Decision 0 Board Decision; EduNova Architecture Governance Authority Clarification
**Next action:** Appropriate project authority decides the governance authority model.
