# EduNova Architecture Governance Authority Clarification

**Document Type:** Governance Authority Clarification
**Scope:** EduNova Governance
**Status:** ANALYSIS — AUTHORITY MODEL CLARIFICATION
**Decision Authority:** TO BE DETERMINED FROM EXISTING GOVERNANCE
**Implementation Authorization:** NOT GRANTED

**This document is GOVERNANCE ANALYSIS ONLY.** It does not make any I-004 decision. It does not select Path A or Path B. It does not authorize I-004 implementation. It does not modify any existing governance artifact, source code, test, or migration.

---

## 1. Metadata

| Field | Value |
|-------|-------|
| Document type | Governance Authority Clarification |
| Scope | EduNova Governance |
| Status | ANALYSIS — AUTHORITY MODEL CLARIFICATION |
| Decision authority | TO BE DETERMINED FROM EXISTING GOVERNANCE |
| Implementation authorization | NOT GRANTED |
| Files modified by this document | None |
| Evidence sources | Existing governance artifacts in `governance/` and `backend/` directories |

---

## 2. Evidence From Existing Governance

### 2.1 ADR-046 — Lesson Entitlement Ownership

- **Document:** `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md`
- **Section:** §19 Architecture Board Decision
- **Stated authority:** "Architecture Board Decision"
- **Stated decision mechanism:** Status recorded as "APPROVED". Decision text: "Enrollment BC owns Lesson Entitlement and its lifecycle." Footer: "ADR-046 RATIFIED — ARCHITECTURE BOARD APPROVED."
- **Observation:** The document does not define who constitutes the Architecture Board, how decisions are made, or what quorum applies. It records that the Board approved the decision.

### 2.2 ADR-047 — Fee → Lesson Entitlement Mapping

- **Document:** `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md`
- **Section:** Header and §1 Context
- **Stated authority:** "RATIFIED — ARCHITECTURE BOARD APPROVED"
- **Stated decision mechanism:** "The Architecture Board has been presented with a Board Decision Proposal containing four governance decisions (SD-026-A through SD-026-D)." "This ADR formally records the Architecture Board's decision."
- **Observation:** Same pattern as ADR-046. Board is referenced as the decision authority. No membership, procedure, or quorum is defined.

### 2.3 Gate 1 Board Decision Proposal

- **Document:** `governance/STUDY_DUES_FINANCE_TO_ENROLLMENT_GATE1_BOARD_DECISION_PROPOSAL.md`
- **Section:** Header (Target field), §Decision section
- **Stated authority:** "Target: Architecture Board"
- **Stated decision mechanism:** "The Architecture Board is asked to decide:" followed by a formal resolution text.
- **Observation:** The document is structured as a proposal TO the Architecture Board. The Board is the intended decision-maker. No definition of the Board itself.

### 2.4 Integration Contract Decision Proposal

- **Document:** `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md`
- **Section:** Header (Target field), §Decision section
- **Stated authority:** "Target: Architecture Board"
- **Stated decision mechanism:** "This proposal converts that analysis into explicit business-level contract decisions for Architecture Board approval." "The Architecture Board is asked to decide:"
- **Observation:** Same pattern. Board is the target authority. No Board constitution defined.

### 2.5 SD-026 Board Decision Proposal

- **Document:** `governance/STUDY_DUES_SD026_BOARD_DECISION_PROPOSAL.md`
- **Section:** Header, §15 Proposed Architecture Board Resolution
- **Stated authority:** "Document Type: Governance — Architecture Board Decision Proposal"
- **Stated decision mechanism:** "This Board Decision Proposal presents four governance decisions to the Architecture Board." §15 provides a formal resolution template.
- **Observation:** Proposal structure assumes Board exists and can receive proposals. No Board constitution.

### 2.6 EDUNOVA Teacher Assignment Ratification

- **Document:** `governance/EDUNOVA_TEACHER_ASSIGNMENT_RATIFICATION.md`
- **Section:** Header, Scope
- **Stated authority:** "Status: RATIFIED (decisions R1–R14) — governance only; implementation NOT authorized"
- **Stated decision mechanism:** Ratification act with explicit decision-by-decision promotion from PROPOSED to RATIFIED.
- **Observation:** No mention of "Architecture Board" in this document. Ratification appears to be performed by an unspecified authority.

### 2.7 EDUNOVA Teacher Assignment Identifier Ratification

- **Document:** `governance/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_RATIFICATION.md`
- **Section:** Header, Correction Act note
- **Stated authority:** "Following the project owner's explicit review and approval, four identifier decisions are promoted from RECOMMENDED/OPEN to RATIFIED"
- **Stated decision mechanism:** "Owner: Project owner — this ratification is based on the owner's approval."
- **Observation:** **This document explicitly attributes ratification authority to the "project owner."** The project owner's approval is the basis for ratification.

### 2.8 EDUNOVA Registration UX D1 Subject Ratification

- **Document:** `governance/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION.md`
- **Section:** Header
- **Stated authority:** "Owner: Project owner — this ratification is based on the owner's approval of the D1 decision."
- **Stated decision mechanism:** "The project owner now explicitly ratifies this decision."
- **Observation:** Same pattern. Project owner is the ratifying authority.

### 2.9 EDUNOVA Subject Token Ratification

- **Document:** `governance/EDUNOVA_SUBJECT_TOKEN_RATIFICATION.md`
- **Section:** Header
- **Stated authority:** "Owner: Project owner — this ratification is based on the owner's approval of the Subject Token decision."
- **Observation:** Consistent pattern. Project owner = ratification authority.

### 2.10 EDUNOVA MAS Registration Import Mapping Proposal

- **Document:** `governance/EDUNOVA_MAS_REGISTRATION_IMPORT_MAPPING_PROPOSAL.md`
- **Section:** Header note
- **Stated authority:** "Nothing in this document is ratified by writing it. Every PROPOSED/OPEN item stays exactly that until the project owner approves it."
- **Observation:** Explicitly states that proposal writing does not constitute ratification. Project owner approval is required.

### 2.11 EDUNOVA Educational Segment Technical Design

- **Document:** `governance/EDUNOVA_EDUCATIONAL_SEGMENT_AND_IDENTIFIER_SEQUENCE_TECHNICAL_DESIGN.md`
- **Section:** Ratification note, §E
- **Stated authority:** "The project owner explicitly approved exactly six decisions, promoted below from PROPOSED/OPEN to RATIFIED"
- **Stated decision mechanism:** "Any design decision with multiple technically valid options is presented as Option(s) + Recommendation + Consequences and left OPEN — REQUIRES EXPLICIT RATIFICATION for the project owner — never silently ratified."
- **Observation:** Explicitly distinguishes between proposals (which do not ratify) and project owner approval (which does). No mention of Architecture Board in this context.

### 2.12 EDUNOVA GOV-12 Documentation Synchronization Authorization Act

- **Document:** `governance/EDUNOVA_GOV_12_DOCUMENTATION_SYNCHRONIZATION_AUTHORIZATION_ACT.md`
- **Section:** §2
- **Stated authority:** "GOV-04, GOV-05, GOV-06, GOV-07, GOV-08, GOV-09 and GOV-10 each need a decision the owner withheld"
- **Observation:** References "owner" as the authority whose decision is required. Distinguishes between acts that can be performed on "architecture's authority" (no owner decision outstanding) and those requiring owner decision.

### 2.13 EDUNOVA GOV-11 Implementation Authorization Act

- **Document:** `governance/EDUNOVA_GOV_11_TEACHER_ASSIGNMENT_API_SLICE_IMPLEMENTATION_AUTHORIZATION_ACT.md`
- **Section:** Header, §1
- **Stated authority:** "Status: AUTHORIZED — implementation of the slice defined in §4 may proceed"
- **Stated decision mechanism:** "This act grants permission to build a slice over them and names the gate that slice uses."
- **Observation:** Implementation authorization is a separate governance act from ratification. The act itself does not specify who authorized it beyond the act's existence.

### 2.14 I-004 Technical Plan

- **Document:** `backend/I-004_TECHNICAL_PLAN.md`
- **Section:** Governance chain tables
- **Stated authority:** "Architecture Board" is listed as the authority for Gate 1 approval, Integration Contract approval, and I-004 implementation authorization.
- **Observation:** Consistent with other documents. Board is the referenced authority. No Board constitution.

---

## 3. Current Authority Model

| Role / Authority | Explicitly established? | Evidence | Responsibility |
|------------------|------------------------|----------|----------------|
| **Project Owner** | YES — explicitly referenced in multiple ratification documents | EDUNOVATeacher Assignment Identifier Ratification, Registration UX D1 Ratification, Subject Token Ratification, MAS Registration Import Mapping Proposal, Educational Segment Technical Design | Approves/ratifies design decisions; withholds or grants approval; basis for ratification acts |
| **Architecture Board** | REFERENCED but NOT FORMALLY CONSTITUTED | ADR-046 §19, ADR-047 header, Gate 1 Proposal, Integration Contract Proposal, SD-026 Proposal, I-004 Technical Plan | Receives Board Decision Proposals; issues approval/ratification decisions on architecture matters |
| **Architecture Decision authority** | AMBIGUOUS — see §4 below | ADR-046 says "Architecture Board Decision"; EDUNOVA ratification documents say "project owner" | Unclear whether Board and Project Owner are the same, different, or overlapping |
| **Governance approval authority** | SPLIT — see §4 below | Some documents attribute approval to "Architecture Board"; others attribute ratification to "project owner" | Unclear which authority is operative for which decisions |
| **Technical implementation authority** | YES — explicitly established as separate act | EDUNOVA GOV-11 Implementation Authorization Act, I-004 Technical Plan ("implementation NOT authorized") | Separate authorization act required after ratification; distinct from governance approval |
| **Certification authority** | NOT EXPLICITLY ESTABLISHED | No document explicitly defines who certifies implementation completeness | Referenced in I-004 flow ("Certification") but authority not defined |

---

## 4. Architecture Board Reality Check

Answering only from repository evidence:

| Question | Answer | Evidence |
|----------|--------|----------|
| **Is an Architecture Board explicitly established as a formal authority?** | REFERENCED as authority, but NOT FORMALLY CONSTITUTED in any repository document | ADR-046, ADR-047, Gate 1 Proposal, SD-026 Proposal all reference "Architecture Board" as the decision target. No document defines the Board itself. |
| **Is its membership defined?** | NOT EXPLICITLY ESTABLISHED | No repository document lists Board members, roles, or composition. |
| **Is its decision procedure defined?** | NOT EXPLICITLY ESTABLISHED | No repository document describes how the Board reaches decisions (vote, consensus, single-authority delegation). |
| **Is quorum defined?** | NOT EXPLICITLY ESTABLISHED | No repository document mentions quorum. |
| **Is delegation defined?** | NOT EXPLICITLY ESTABLISHED | No repository document describes delegation of Board authority. |
| **Is approval/ratification authority explicitly assigned?** | PARTIALLY — see below | ADR-046/047 say "Architecture Board APPROVED." EDUNOVA ratification documents say "project owner" approved. The relationship is not defined. |
| **Is there a distinction between Project Owner approval and Architecture Board approval?** | NOT EXPLICITLY DEFINED | Some documents use "Architecture Board" (ADR-046, ADR-047, Gate 1, SD-026, I-004). Others use "project owner" (EDUNOVA ratifications). No document explains the relationship between these two authorities. |

### 4.1 The Core Ambiguity

Two distinct authority references exist in the repository:

**Authority Reference A: "Architecture Board"**
- Used in: ADR-046, ADR-047, Gate 1 Proposal, Integration Contract Proposal, SD-026 Proposal, I-004 Technical Plan
- Context: Architecture-level decisions (ownership, integration contracts, sufficiency conditions)
- Pattern: Proposals are submitted TO the Board; Board issues decisions

**Authority Reference B: "Project Owner"**
- Used in: EDUNOVA Teacher Assignment Identifier Ratification, Registration UX D1 Ratification, Subject Token Ratification, MAS Registration Import Mapping Proposal, Educational Segment Technical Design, GOV-12
- Context: Design-level decisions (identifiers, registration UX, subject tokens, import mapping)
- Pattern: Project owner explicitly approves; ratification is based on owner's approval

**These two references are never reconciled in any repository document.** It is not established whether:
- The Architecture Board IS the Project Owner (same person/body, different titles)
- The Architecture Board is a subset of or delegates from the Project Owner
- The Architecture Board and Project Owner are independent authorities
- The Architecture Board does not exist as a constituted body and "Architecture Board" is a conceptual reference to whoever exercises architecture authority

---

## 5. Existing Ratified Decisions

This section is historical/evidentiary only. No decision is reopened or altered.

### 5.1 ADR-046 — Lesson Entitlement Ownership

- **Authority described:** "Architecture Board Decision"
- **Status:** "APPROVED" / "RATIFIED — ARCHITECTURE BOARD APPROVED"
- **Decision mechanism:** Not described beyond "Architecture Board approved"

### 5.2 ADR-047 — Fee → Lesson Entitlement Mapping

- **Authority described:** "Architecture Board" received Board Decision Proposal; Board decided
- **Status:** "RATIFIED — ARCHITECTURE BOARD APPROVED"
- **Decision mechanism:** Not described beyond "Architecture Board approved"

### 5.3 Gate 1 — Finance → Enrollment Integration Principle

- **Authority described:** "Target: Architecture Board" in proposal; "Architecture Board approved" in references
- **Status:** "APPROVED"
- **Decision mechanism:** Not described beyond "Architecture Board approved"

### 5.4 Integration Contract Governance

- **Authority described:** "Target: Architecture Board" in proposal; "Architecture Board approved" in references
- **Status:** "APPROVED"
- **Decision mechanism:** Not described beyond "Architecture Board approved"

### 5.5 EDUNOVA Teacher Assignment Ratification (R1–R14)

- **Authority described:** Not attributed to "Architecture Board"
- **Status:** "RATIFIED"
- **Decision mechanism:** Ratification act with explicit decision-by-decision promotion. No authority explicitly named in the document header.

### 5.6 EDUNOVA Teacher Assignment Identifier Ratification

- **Authority described:** "Following the project owner's explicit review and approval"
- **Status:** "RATIFIED"
- **Decision mechanism:** "Owner: Project owner — this ratification is based on the owner's approval."

### 5.7 EDUNOVA Registration UX D1 Subject Ratification

- **Authority described:** "Owner: Project owner — this ratification is based on the owner's approval"
- **Status:** "RATIFIED"
- **Decision mechanism:** "The project owner now explicitly ratifies this decision."

### 5.8 I-002 and I-003

- **Authority described:** Implementation reports reference certification and verification but do not explicitly name the authorizing authority beyond the governance chain.
- **Status:** Completed with certification reports
- **Decision mechanism:** Not explicitly defined in the certification documents

---

## 6. Governance Gap

### 6.1 What Is Established

- "Architecture Board" is referenced as a governance authority in architecture-level decisions (ADR-046, ADR-047, Gate 1, Integration Contract, SD-026, I-004)
- "Project Owner" is referenced as the ratification authority in design-level decisions (EDUNOVA ratifications)
- Implementation authorization is explicitly established as a separate governance act (GOV-11 pattern)
- Ratification and implementation authorization are explicitly distinct

### 6.2 What Is NOT Established

- **Who constitutes the Architecture Board** — no membership, composition, or definition
- **How the Architecture Board makes decisions** — no procedure, vote, or consensus mechanism
- **The relationship between Architecture Board and Project Owner** — no document reconciles these two authority references
- **Whether the Architecture Board is a real constituted body** — it is referenced as an authority but never defined as an organization

### 6.3 The Gap

There is a difference between:

**"Architecture Board is referenced as a governance authority"**

and:

**"Architecture Board is operationally constituted and authorized to issue decisions"**

The repository evidence establishes the first. It does not establish the second.

This means that when a document says "Architecture Board APPROVED" (as ADR-046 and ADR-047 do), it is not clear from the repository alone:
- Who actually exercised that authority
- Whether that authority was properly constituted
- Whether the same authority would be available for future decisions (such as I-004 Decision 0)

---

## 7. Decision Authority Options

The following possible governance models are described WITHOUT recommendation or ranking.

### Option A: Formally Constituted Architecture Board

A formally constituted Architecture Board exists and issues Architecture Decisions.

- **Required authority definition:** Board membership, decision procedure, quorum, delegation rules, relationship to Project Owner
- **Effect on decision records:** "Architecture Board APPROVED" would refer to a defined body with known authority
- **Implications for I-004:** Decision 0 would be issued by the constituted Board; the decision's authority would be unambiguous
- **What must be formally established:** Board charter or constitution defining membership, procedure, and scope of authority

### Option B: Project Owner Exercises Architecture Decision Authority

Project Owner exercises Architecture Decision authority when no separate Board is constituted.

- **Required authority definition:** Statement that "Architecture Board" in governance documents refers to the Project Owner's architecture decision authority
- **Effect on decision records:** "Architecture Board APPROVED" and "Project Owner approved" would refer to the same authority
- **Implications for I-004:** Decision 0 would be issued by the Project Owner; the authority would be unambiguous if this model is adopted
- **What must be formally established:** Explicit statement that the Project Owner is the operative authority for architecture decisions, and that "Architecture Board" is a conceptual reference to that authority

### Option C: Delegated Architecture Authority

A delegated architecture authority is explicitly established — someone or some body delegated by the Project Owner to make architecture decisions within defined scope.

- **Required authority definition:** Delegation instrument defining scope, limits, relationship to Project Owner
- **Effect on decision records:** "Architecture Board" would refer to the delegated authority; decisions would reference the delegation
- **Implications for I-004:** Decision 0 would be issued by the delegated authority; the delegation's scope would determine whether Decision 0 falls within it
- **What must be formally established:** Delegation document defining the delegated authority's scope and limits

---

## 8. I-004 Impact

| Element | Status |
|---------|--------|
| I-004 Decision 0 | PENDING |
| Path A | NOT SELECTED |
| Path B | NOT SELECTED |
| Sufficiency Predicate | BLOCKED |
| SD-026-D | DEFERRED |
| Implementation | NOT AUTHORIZED |

This governance authority clarification must be resolved before treating a future Architecture Board decision as formally authoritative. If the Board's authority is not established, a decision labeled "Architecture Board APPROVED" may lack a clear basis.

This does not mean previous decisions are invalid — it means the authority model requires formal clarification to ensure future decisions (including I-004 Decision 0) have an unambiguous authority basis.

---

## 9. Governance Non-Decisions

This document explicitly preserves the following as NOT DECIDED:

| Non-Decision | Status |
|-------------|--------|
| Change to ADR-046 | NOT PERMITTED (RATIFIED) |
| Change to ADR-047 | NOT PERMITTED (RATIFIED) |
| Change to ADR-035 | NOT PERMITTED (FROZEN) |
| Change to Gate 1 | NOT PERMITTED (APPROVED) |
| Change to Integration Contract Governance | NOT PERMITTED (APPROVED) |
| Change to I-002 | NOT PERMITTED |
| Change to I-003 | NOT PERMITTED |
| Implementation authorization | NOT GRANTED |
| Path A/B selection | NOT MADE |
| SD-026-D resolution | NOT RESOLVED |
| Sufficiency Predicate resolution | NOT RESOLVED |
| Architecture Board constitution | NOT ESTABLISHED BY THIS DOCUMENT |
| Project Owner authority definition | NOT ESTABLISHED BY THIS DOCUMENT |

---

## 10. Required Governance Action

This document does not prescribe a substantive architecture choice. It identifies a governance gap: the authority model used by EduNova governance documents requires formal clarification.

The gap is:

- "Architecture Board" is referenced as a governance authority in architecture-level decisions
- "Project Owner" is referenced as the ratification authority in design-level decisions
- No repository document reconciles these two references or defines the Architecture Board as a constituted body

Before treating a future Architecture Board decision (including I-004 Decision 0) as formally authoritative, the governance authority model itself requires formal clarification. This clarification must establish:

1. Who constitutes the Architecture Board (if it is a separate body from the Project Owner)
2. What authority the Architecture Board exercises
3. How the Architecture Board's authority relates to the Project Owner's authority
4. What decision mechanism the Architecture Board uses

---

## 11. Final Status

**Governance Authority Model: CLARIFICATION REQUIRED**

**I-004 Decision 0: PENDING**

**I-004 Implementation: NOT AUTHORIZED**

| Element | Status |
|---------|--------|
| Governance authority model | CLARIFICATION REQUIRED |
| Architecture Board constitution | NOT EXPLICITLY ESTABLISHED |
| Project Owner authority | EXPLICITLY REFERENCED but not reconciled with Architecture Board |
| I-004 Decision 0 | PENDING |
| I-004 Path A | NOT SELECTED |
| I-004 Path B | NOT SELECTED |
| I-004 Sufficiency Predicate | BLOCKED |
| I-004 Implementation | NOT AUTHORIZED |

---

**Document version:** 1.0
**Author:** hawiyat-composer v2.0
**Date:** 2026-09-15
**Status:** ANALYSIS — AUTHORITY MODEL CLARIFICATION
**Previous documents:** I-004 Sufficiency Condition Governance Decision Proposal, Revision 2; I-004 Decision 0 Path Analysis; I-004 Decision 0 Board Decision
**Next action:** Governance authority model requires formal clarification before I-004 Decision 0 can be treated as formally authoritative.
