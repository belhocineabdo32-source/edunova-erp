# EduNova Governance Authority Decision

**Document Type:** Governance Authority Decision
**Scope:** EduNova Governance Authority
**Status:** RATIFIED / ESTABLISHED
**Effective Date:** 2026-09-15
**Decision Authority:** Project Owner
**Implementation Authorization:** NOT GRANTED by this document

**This document establishes the governance authority model for EduNova. It does not implement anything. It does not modify source code, tests, or migrations. It does not reopen or invalidate any historical decision.**

---

## 1. Metadata

| Field | Value |
|-------|-------|
| Document type | Governance Authority Decision |
| Scope | EduNova Governance Authority |
| Status | RATIFIED / ESTABLISHED |
| Effective date | 2026-09-15 |
| Decision authority | Project Owner |
| Implementation authorization | NOT GRANTED by this document |
| Source proposal | `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION_PROPOSAL.md` |
| Source analysis | `backend/governance/EDUNOVA_ARCHITECTURE_GOVERNANCE_AUTHORITY_CLARIFICATION.md` |
| Files modified by this document | None |

---

## 2. Authority Decision

**The Project Owner is hereby established as the Operative Architecture Authority for EduNova.**

This decision resolves the governance authority ambiguity identified in the Governance Authority Clarification and selects Option B from the Governance Authority Decision Proposal.

The following authorities are established:

| Authority | Established To |
|-----------|---------------|
| Architecture decision approval | Project Owner |
| Governance/design ratification | Project Owner |
| Implementation authorization | Project Owner (separate act required) |
| Certification | Project Owner (separate act required) |

**Project Owner may approve architecture decisions within EduNova scope.** This includes ADRs, integration contracts, sufficiency conditions, and architecture path decisions.

**Project Owner may ratify governance/design decisions unless explicitly delegated.** This includes design proposals, identifier decisions, mapping decisions, and technical design ratifications.

**Project Owner may issue separate Implementation Authorization Acts.** Implementation authorization is a distinct governance act, separate from architecture approval and governance ratification.

**Implementation authorization is NOT implied by architecture approval or governance ratification.** A decision that is ratified or approved does not authorize implementation. Implementation requires a separate, explicit authorization act.

---

## 3. Architecture Authority Scope

The Project Owner's architecture authority extends to:

| Decision Type | Scope | Examples |
|---------------|-------|----------|
| **Architecture Decision Records (ADRs)** | Approve, ratify, or reject ADRs | ADR-046, ADR-047, future ADRs |
| **Architecture Decision Proposals** | Receive and decide proposals submitted for architecture approval | Gate 1 Proposal, Integration Contract Proposal, SD-026 Proposal |
| **Integration Contract Governance** | Approve business-level integration contract semantics | Finance → Enrollment integration, cross-boundary contracts |
| **Architecture-level business/technical governance** | Decide architecture-level governance questions | Ownership boundaries, integration principles, sufficiency conditions |
| **Sufficiency Governance decisions** | Decide sufficiency conditions and related governance paths | I-004 Decision 0, sufficiency predicate |
| **Architecture path decisions** | Decide governance paths requiring architecture authority | I-004 Decision 0 (Path A or Path B) |

---

## 4. Governance Ratification

The Project Owner's ratification authority extends to:

| Decision Type | Scope | Examples |
|---------------|-------|----------|
| **Design proposals** | Ratify or reject design proposals | Teacher Assignment Design, Educational Segment Design, Subject Token Design |
| **Identifier decisions** | Ratify identifier/format decisions | Student reference format, Group code format, Subject canonical token |
| **Mapping decisions** | Ratify mapping/import decisions | MAS Registration Import Mapping, Registration UX decisions |
| **Technical design ratifications** | Ratify technical designs for implementation readiness | ADR-044 Phase 2 Technical Design, ADR-045 Technical Design |

**Ratification is based on the Project Owner's explicit review and approval.** Proposal writing does not constitute ratification. Every PROPOSED/OPEN item remains exactly that until the Project Owner approves it.

---

## 5. Implementation Authorization

**Governance Decision ≠ Implementation Authorization.**

The following separation is explicitly preserved:

```
Governance Decision (approval/ratification)
    ↓
    Does NOT imply
    ↓
Implementation Authorization
```

Any implementation requires a separate, explicit Implementation Authorization Act issued by the Project Owner. This act must:

- Reference the governance decision it builds upon
- Define the exact scope of implementation authorized
- Define what is NOT authorized
- Be explicitly issued — not inferred from governance approval

**Examples of the existing pattern:**
- GOV-11 Teacher Assignment API Slice: separate Implementation Authorization Act after ratification
- GOV-12 Documentation Synchronization: separate Authorization Act
- I-002/I-003: separate certification after implementation

---

## 6. Certification Authority

**Certification authority is assigned to the Project Owner under this governance model.**

The repository evidence does not establish a separate certification authority. The I-004 governance flow references "Certification" as a post-implementation step, but does not define who certifies.

Under this governance model, the Project Owner is the authority responsible for:

- Certifying that implementation conforms to the ratified governance decisions
- Certifying that implementation is complete
- Approving certification reports

Certification is a separate governance act from implementation authorization.

---

## 7. Architecture Board Interpretation

**This decision is forward-looking.** It does not retroactively rewrite or invalidate historical documents.

Existing references to "Architecture Board" in governance documents (ADR-046, ADR-047, Gate 1, Integration Contract, SD-026, I-004 Technical Plan) are not retroactively altered.

**From the effective date of this decision, where an architecture decision requires the operative architecture authority, that authority is the Project Owner** unless a future formal delegation establishes a different authority.

This means:

| Document | Historical Reference | Forward-Looking Interpretation |
|----------|---------------------|-------------------------------|
| ADR-046 | "Architecture Board Decision" / "APPROVED" | Historical record preserved; Project Owner is the operative architecture authority for future decisions |
| ADR-047 | "RATIFIED — ARCHITECTURE BOARD APPROVED" | Historical record preserved; Project Owner is the operative architecture authority for future decisions |
| Gate 1 | "Target: Architecture Board" | Historical record preserved; Project Owner is the operative architecture authority for future decisions |
| Integration Contract | "Target: Architecture Board" | Historical record preserved; Project Owner is the operative architecture authority for future decisions |
| SD-026 | "Architecture Board Decision Proposal" | Historical record preserved; Project Owner is the operative architecture authority for future decisions |
| I-004 | "Architecture Board" in governance chain | Historical record preserved; Project Owner is the operative architecture authority for I-004 Decision 0 and subsequent decisions |

**No historical document is rewritten by this interpretation.**

---

## 8. Delegation

**Delegation is possible only through an explicit formal delegation instrument.**

A valid delegation instrument must define:

| Element | Required |
|---------|----------|
| Delegate | Who is delegated authority |
| Delegator | Who grants the delegation (Project Owner) |
| Scope | What decisions fall within the delegation |
| Limits | What constraints apply |
| Effective date | When the delegation takes effect |
| Revocation/modification conditions | How the delegation can be changed or revoked |

**No delegation is established by this document.** The Project Owner retains all authorities defined in this decision unless a future formal delegation instrument explicitly transfers specific authorities.

---

## 9. Historical Decisions

**This decision does NOT reopen, invalidate, or alter:**

| Decision | Status | Effect of This Decision |
|----------|--------|------------------------|
| ADR-046 (Lesson Entitlement Ownership) | RATIFIED | Preserved — not reopened |
| ADR-047 (Fee → Lesson Entitlement Mapping) | RATIFIED | Preserved — not reopened |
| ADR-035 (Finance Monetary Truth) | FROZEN | Preserved — not reopened |
| Gate 1 (Finance → Enrollment Integration Principle) | APPROVED | Preserved — not reopened |
| Integration Contract Governance | APPROVED | Preserved — not reopened |
| I-002 (Lesson Entitlement Implementation) | Completed | Preserved — not reopened |
| I-003 (Attendance Consequences Implementation) | Completed | Preserved — not reopened |
| All previously ratified EDUNOVA governance decisions | RATIFIED | Preserved — not reopened |

**This decision is forward-looking.** It establishes the authority model for future decisions. It does not retroactively question the authority under which historical decisions were made.

---

## 10. I-004 Impact

| Element | Status |
|---------|--------|
| I-004 Decision 0 | PENDING |
| Path A | NOT SELECTED |
| Path B | NOT SELECTED |
| Sufficiency Predicate | BLOCKED |
| SD-026-D | DEFERRED |
| I-004 Implementation | NOT AUTHORIZED |

**This decision establishes WHO may make the future I-004 Decision 0, but does NOT make that decision.**

Under this governance model, the Project Owner is the operative architecture authority who may decide I-004 Decision 0 (Path A or Path B). The decision itself remains PENDING.

---

## 11. Decision Record

| Field | Value |
|-------|-------|
| **Decision** | Option B — Project Owner as Operative Architecture Authority |
| **Authority** | Project Owner |
| **Effective date** | 2026-09-15 |
| **Scope** | EduNova governance authority model |
| **Architecture authority** | Project Owner |
| **Ratification authority** | Project Owner |
| **Implementation authorization** | Project Owner (separate act required) |
| **Certification authority** | Project Owner |
| **Delegation** | Not established; possible through future formal instrument |
| **Separation preserved** | Governance Decision ≠ Implementation Authorization ≠ Certification |

---

## 12. Non-Decisions

This decision explicitly preserves the following as NOT DECIDED:

| Non-Decision | Status |
|-------------|--------|
| I-004 Path A/B decision | NOT MADE |
| Sufficiency Predicate decision | NOT MADE |
| SD-026-D resolution | NOT RESOLVED |
| I-004 implementation authorization | NOT GRANTED |
| Architecture Board establishment | No new Architecture Board established |
| Delegation | No delegation established |
| Modification to ADR-046 | NOT PERMITTED (RATIFIED) |
| Modification to ADR-047 | NOT PERMITTED (RATIFIED) |
| Modification to ADR-035 | NOT PERMITTED (FROZEN) |
| Modification to Gate 1 | NOT PERMITTED (APPROVED) |
| Modification to Integration Contract Governance | NOT PERMITTED (APPROVED) |
| Modification to I-002 | NOT PERMITTED |
| Modification to I-003 | NOT PERMITTED |

---

## 13. Final Status

**Governance Authority Model: ESTABLISHED — OPTION B**

**Project Owner: OPERATIVE ARCHITECTURE AUTHORITY**

**I-004 Decision 0: PENDING**

**I-004 Implementation: NOT AUTHORIZED**

| Element | Status |
|---------|--------|
| Governance authority model | ESTABLISHED — OPTION B |
| Project Owner | OPERATIVE ARCHITECTURE AUTHORITY |
| Architecture authority | Project Owner |
| Ratification authority | Project Owner |
| Implementation authorization | Project Owner (separate act required) |
| Certification authority | Project Owner |
| I-004 Decision 0 | PENDING |
| I-004 Path A | NOT SELECTED |
| I-004 Path B | NOT SELECTED |
| I-004 Sufficiency Predicate | BLOCKED |
| I-004 Implementation | NOT AUTHORIZED |

---

**Document version:** 1.0
**Author:** hawiyat-composer v2.0
**Date:** 2026-09-15
**Status:** RATIFIED / ESTABLISHED
**Decision authority:** Project Owner
**Source proposal:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION_PROPOSAL.md`
**Source analysis:** `backend/governance/EDUNOVA_ARCHITECTURE_GOVERNANCE_AUTHORITY_CLARIFICATION.md`
**Next action:** Project Owner may now exercise operative architecture authority for future governance decisions, including I-004 Decision 0.
