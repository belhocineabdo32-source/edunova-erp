# TD-07-A-FINALIZATION — Group Pricing Technical Design Governance Finalization

**Document type:** Technical Design Governance Document
**Status:** PROPOSED FOR REVIEW — NOT APPROVED
**Version:** 1.0
**Prepared:** 2026-11-18
**Authority exercised by this document:** None
**Technical design approval:** NOT APPROVED
**Evidence verification:** NOT COMPLETED
**Implementation authorization:** NOT AUTHORIZED
**R1.6:** UNCHANGED

> This document consolidates design directions recorded during the governance discussion and performs a source-grounded consistency review. It does not approve technical design, authorize implementation, authorize schema or migration work, or modify any ADR, code, database, or existing governance document.

---

## 1. Document Control

| Field | Value |
|---|---|
| Document | TD-07-A-FINALIZATION |
| Title | Group Pricing Technical Design Governance Finalization |
| Document type | Technical Design Governance Document |
| Version | 1.0 |
| Status | `PROPOSED FOR REVIEW` |
| Design directions | `SELECTED DESIGN DIRECTION` (conversation-recorded) |
| Technical design | `NOT APPROVED` |
| Evidence verification | `NOT COMPLETED` |
| Implementation authorization | `NOT AUTHORIZED` |
| Source basis | Conversation-recorded contract selections; repository evidence where explicitly cited |
| Repository baseline | Branch `feat/frontend-ux-01`; HEAD `dd509a66496f87e53b186161bb4ee54ac4557c60` |
| R1.6 source | `GROUP_PRICING_GOVERNANCE_DECISION_REGISTER_REVISION_1.6.md` — present, unchanged |
| Recommended location | `governance/TD-07-A-FINALIZATION.md` (existing project-wide governance directory) |
| Formal approval record | None found for TD-07-A |
| ADR number | Not assigned; this is not an ADR |

**Evidence labels used in this document**

| Label | Meaning |
|---|---|
| `[REPO-VERIFIED]` | Directly verified in a repository file (path cited). |
| `[CONVERSATION-RECORDED]` | Recorded in the governance discussion that commissioned this document; not independently repository-verified. |
| `[NOT FOUND]` | Searched for and not present in the repository. |
| `[UNVERIFIED]` | Not established by available evidence. |
| `SELECTED DESIGN DIRECTION` | A direction selected in the governance discussion; not approved. |
| `PROPOSED FOR REVIEW` | Submitted for future review; no approval implied. |
| `TECHNICAL DESIGN APPROVED` | Requires a separate explicit approval act. Not present. |
| `EVIDENCE VERIFIED` | Requires independent verification. Not present. |
| `IMPLEMENTATION AUTHORIZED` | Requires a separate explicit authorization act. Not present. |

---

## 2. Purpose and Scope

### 2.1 Purpose

This document:

1. Consolidates the design directions selected for Contracts 1.5 through 4.5.
2. Records the proposed responsibilities and open issues for each contract.
3. Performs a structured cross-contract consistency review.
4. Establishes a traceability view between the recorded directions, repository evidence, open questions, and required approval gates.
5. States, without ambiguity, that no technical design approval or implementation authorization exists.

### 2.2 In scope

- The contract selections summarized in §5.
- Source-grounded consistency review of the interaction between those contracts.
- Identification of unresolved decisions and evidence gaps.
- Definition of the approval gates that must precede any technical design approval or implementation.

### 2.3 Out of scope

- Implementation of any kind.
- Application code, configuration, tests, database schema, data, or migrations.
- Production operations.
- Modification of R1.6, any ADR, or any previously approved governance decision.
- Ratification or approval of any selected direction.
- Inventing missing TD-07, TD-07-A, TD-01–TD-06, or CR-11–CR-16 content.

### 2.4 Core design question

How should a long-running, externally observable operation be persisted, owned, executed, recovered, evidenced, monitored, and closed while preserving business-data integrity and avoiding duplicate or partial effects?

---

## 3. Governance Status and Restrictions

### 3.1 Status distinctions (mandatory)

| Status | Meaning | Current application to TD-07-A |
|---|---|---|
| `SELECTED DESIGN DIRECTION` | A direction chosen in the governance discussion. | Applies to Contracts 1.5–4.5 as recorded in §5. |
| `PROPOSED FOR REVIEW` | The consolidated package is submitted for review. | Applies to this document. |
| `TECHNICAL DESIGN APPROVED` | A separate, explicit approval act has approved the technical design. | **NOT PRESENT.** |
| `EVIDENCE VERIFIED` | Evidence has been independently verified. | **NOT COMPLETED.** |
| `IMPLEMENTATION AUTHORIZED` | A separate, explicit implementation authorization act exists. | **NOT PRESENT.** |

### 3.2 What the selections do not constitute

The selections in §5 do **not** constitute:

- Final Technical Design Approval.
- Architecture Board approval.
- Implementation authorization.
- Database or migration authorization.
- Schema approval.
- Production operations authorization.
- Evidence verification.
- Ratification of any ADR or prior governance decision.

### 3.3 Restrictions applied while preparing this document

- No implementation.
- No application source modification.
- No database schema or data modification.
- No migration creation or execution.
- No modification of R1.6, ADR-045, ADR-046, or any approved governance decision.
- No production operation.
- No test execution.
- No Git state change (commit, stage, stash, reset, checkout).
- No reformatting or cleanup of unrelated files.

### 3.4 Authority context

`[REPO-VERIFIED]` The repository governance model establishes that architecture approval, governance/design ratification, and implementation authorization are distinct acts, and that implementation authorization is not implied by architecture approval or governance ratification: `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` lines 32–51 and 85–99.

`[REPO-VERIFIED]` The ADR-045 Technical Design Ratification annex is an example of the required separation: technical design ratified while implementation, migrations, and APIs remained not authorized: `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN_RATIFICATION.md` lines 1–23 and 68–71.

No equivalent approval record for TD-07-A was found. `[NOT FOUND]`

---

## 4. Source Documents and Evidence

### 4.1 Documents sought

| Sought document | Expected role | Result | Notes |
|---|---|---|---|
| TD-07 | Original technical design baseline | **NOT FOUND** | No file name or content match in the repository. |
| TD-07-A (prior version) | Prior finalization or annex | **NOT FOUND** | This document is the first TD-07-A artifact identified. |
| TD-01 through TD-06 | Predecessor technical designs | **NOT FOUND** | No file name or content match. |
| CR-11 through CR-16 (TD-07 change requests) | Original change-request requirements | **NOT FOUND** | See §4.3 — repository CR-11/CR-13 references are a different series. |
| Formal TD-07 approval record | Approval evidence | **NOT FOUND** | No approval act located. |
| TD-07 evidence pack / test results | Evidence verification | **NOT FOUND** | No TD-07-specific evidence located. |

### 4.2 Repository evidence located

| Evidence ID | Document / artifact | Path | Status | Relevance |
|---|---|---|---|---|
| E1 | Group Pricing Governance Decision Register R1.6 | `GROUP_PRICING_GOVERNANCE_DECISION_REGISTER_REVISION_1.6.md` | `[REPO-VERIFIED]` | Governance baseline; PD-8 closed at governance level; PD-7, PD-9 open; implementation not authorized. Contains no TD-07 content. |
| E2 | ADR-035 Finance domain modernization | `docs/architecture/adr/ADR-035-finance-domain-modernization.md` | `[REPO-VERIFIED]` | UoW owns commit; repositories commit-free (line 235). Finance ownership baseline. |
| E3 | ADR-040 Finance v1.1 refunds | `docs/architecture/adr/ADR-040-finance-v1-1-refunds.md` | `[REPO-VERIFIED]` | Idempotency-key precedent; reference-only FKs; duplicate-submission handling (lines 116, 188, 201). |
| E4 | ADR-044 configuration-driven academic model | `docs/architecture/adr/ADR-044-configuration-driven-academic-model.md` | `[REPO-VERIFIED]` | Group owns operational pricing (governance baseline). |
| E5 | ADR-046 Lesson Entitlement ownership | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | `[REPO-VERIFIED]` | Enrollment ownership boundary. |
| E6 | ADR-047 Fee → Lesson Entitlement mapping | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | `[REPO-VERIFIED]` | No universal price-to-lesson formula. |
| E7 | Persistence Guidelines | `governance/PERSISTENCE_GUIDELINES.md` | `[REPO-VERIFIED]` | Transaction ownership and flow (§4.1–4.3); outbox section (§8.1–8.2) is stale relative to implemented outbox. |
| E8 | Golden Aggregate Guidelines | `governance/GOLDEN_AGGREGATE_GUIDELINES.md` | `[REPO-VERIFIED]` | Aggregate/repository/event integrity conventions. |
| E9 | BCMP Constitution | `docs/governance/BCMP_CONSTITUTION.md` | `[REPO-VERIFIED]` | Phase/gate model; migration rules; governance registration rules. |
| E10 | Governance Authority Decision | `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` | `[REPO-VERIFIED]` | Ratification and implementation authorization are separate. |
| E11 | ADR-045 Technical Design Ratification | `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN_RATIFICATION.md` | `[REPO-VERIFIED]` | Technical design ratification precedent; implementation remains not authorized. |
| E12 | Transactional Outbox implementation | `backend/app/application/transactional_publisher.py`; `backend/app/application/domain_event_dispatcher.py`; `backend/app/infrastructure/messaging/outbox_processor.py`; `backend/app/infrastructure/persistence/outbox/outbox_tables.py`; `backend/alembic/versions/v5e6f7a8b9c0_outbox_inbox_foundation.py` | `[REPO-VERIFIED]` | Outbox entries commit atomically with business state; processor publishes after commit. TD-009 referenced in code. |
| E13 | I-007-C1 Operation 2 Evidence Clarification | `backend/governance/I-007-C1_OPERATION_2_EVIDENCE_CLARIFICATION.md` | `[REPO-VERIFIED]` | Evidence-clarification precedent; implementation not authorized. Different scope; not TD-07 evidence. |
| E14 | Operation Journal / Manifest / Fencing / Lease / Evidence Package | — | **NOT FOUND** | No implementation or design artifact found for these concepts. |
| E15 | TD-07 / TD-07-A / TD-01–TD-06 / CR-11–CR-16 | — | **NOT FOUND** | See §4.1 and §4.3. |

### 4.3 CR-11 through CR-16 — non-conflation warning

`[REPO-VERIFIED]` Repository references to “CR-11” and “CR-13” occur in unrelated governance records: for example, `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` (receipt policy and registration-wizard payment), `verification/EDUNOVA_ADMISSION_V2_RECONCILIATION_REPORT.md`, and `governance/FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md` (pricing model).

These are **not** the TD-07 CR-11 through CR-16 change requests. No TD-07 CR series was found. This document does not map, reuse, or reinterpret those unrelated CR identifiers. `[NOT FOUND]` / `[UNVERIFIED]`

### 4.4 Evidence status

- The contract selections are `[CONVERSATION-RECORDED]`.
- General architecture claims are `[REPO-VERIFIED]` only where a path and line are cited.
- TD-07-specific implementation, tests, evidence packs, approvals, and requirements are `[NOT FOUND]` or `[UNVERIFIED]`.
- No TD-07 evidence verification has been performed. `EVIDENCE VERIFIED` is not claimed.

---

## 5. Consolidated Contracts 1.5–4.5

> **All contracts below are `SELECTED DESIGN DIRECTION` and `PROPOSED FOR REVIEW`. They are `[CONVERSATION-RECORDED]`. They are not approved technical design.**

### 5.1 Contract 1.5 — Persistence Boundary

| Field | Content |
|---|---|
| Selected direction | **Option B — Separate Logical Components, Shared Persistence** |
| Operation Journal | Stores current operation state. |
| Audit History | Stores transition history. |
| Storage | Separate PostgreSQL tables. |
| Atomicity | Journal state update and Audit Transition insertion succeed or roll back together in the Journal transaction. |
| Authority | Audit History cannot independently change operation state. |
| Outbox | Transactional Outbox remains within the Business Transaction. |
| Failure logging | Infrastructure Failure Logging uses an independent path. |
| Open issues | Database permissions and operational append-only enforcement; independent logging durability; Journal and Business Database reconciliation. |

**Note.** The contract does not state whether the “Journal transaction” is the same physical transaction as the “Business Transaction.” See F-07-01.

### 5.2 Contract 2.1 — Operation Ownership Model

| Field | Content |
|---|---|
| Selected direction | **Option C — Lease + Fencing Token + Database State Versioning** |
| Lease | Defines ownership duration. |
| `owner_id` | Identifies the Worker. |
| `fencing_token` | Changes on ownership transfer. |
| `version` | Detects concurrent state changes. |
| Atomicity | Token validation and protected writes must be atomic. |
| State Machine | Validates transitions. |

### 5.3 Contract 2.2 — Lease Lifecycle and Ownership Transfer

| Field | Content |
|---|---|
| Selected direction | **Option C — Renewable Lease + Explicit Ownership Transfer Protocol** |
| Lease | Renewable. |
| Fencing Token | Changes on ownership transfer. |
| Audit | Every transfer is recorded in Audit History. |
| Expiration | Lease expiration does not permit blind resumption. |
| Reconciliation | Reconciliation is required before a new owner resumes. |
| Open issues | Lease duration; renewal interval; grace period; clock skew; renewal failure behavior; old Worker invalidation; ownership transfer criteria. |

### 5.4 Contract 2.3 — Worker Failure and Recovery Ownership

| Field | Content |
|---|---|
| Selected direction | **Option C — Controlled Automatic Recovery with Explicit Authorization Rules** |
| Proposed flow | 1. Detect Lease expiration. 2. Fence off the old Worker. 3. Inspect Operation Journal. 4. Reconcile Business Database against Manifest. 5. Classify operation state. 6. Permit automatic recovery only under explicitly approved conditions. 7. Send unresolved cases to Manual Recovery. |
| Open issue | The “explicitly approved conditions” are not enumerated in the contract. See F-07-06. |

### 5.5 Contract 3.1 — Reconciliation Evidence Requirements

| Field | Content |
|---|---|
| Selected direction | **Option C — Journal + Database + Immutable Manifest + Evidence Package** |
| Evidence sources | Operation Journal; Business Database; Immutable Manifest; Versioned Evidence Package. |
| Minimum fields | `operation_id`; `manifest_id` and `manifest_hash`; `attempt_id`; operation timestamps; eligible, changed, and unchanged record counts; postcondition verification results; exceptions and conflicts; evidence source and verification method. |

### 5.6 Contract 3.2 — Postcondition Verification Rules

| Field | Content |
|---|---|
| Selected direction | **Option C — Full Scope + Record-Level + Invariant Verification** |
| Level 1 | Scope Verification. |
| Level 2 | Record-Level Verification. |
| Level 3 | Invariant Verification. |
| Outcomes | `COMMITTED`; `RETRY ELIGIBLE`; `RECOVERY REQUIRED`. |
| Rule | A matching record count alone is insufficient to prove successful completion. |

### 5.7 Contract 3.3 — Missing or Conflicting Evidence Policy

| Field | Content |
|---|---|
| Selected direction | **Option C — Evidence Classification + Bounded Reconciliation + Fail-Closed** |
| Classifications | `COMPLETE`; `INCOMPLETE`; `CONFLICTING`; `UNVERIFIABLE`. |
| Rule | Bounded read-only evidence recollection. |
| Rule | No Business Writes during reconciliation. |
| Rule | No Manifest modification. |
| Rule | No Fencing Token bypass. |
| Rule | Unresolved evidence issues lead to `RECOVERY REQUIRED`. |

### 5.8 Contract 3.4 — Evidence Retention, Integrity & Auditability

| Field | Content |
|---|---|
| Selected direction | **Option C — Immutable Evidence + Integrity Verification + Controlled Retention** |
| Control | Versioned immutable evidence packages. |
| Control | SHA-256 integrity verification. |
| Control | Separate creation, reading, and administration permissions. |
| Control | Controlled retention and deletion. |
| Control | Access and export audit records. |
| Open issues | Retention periods and infrastructure-level protection remain open. |

### 5.9 Contract 4.1 — Operational Monitoring & Alerting

| Field | Content |
|---|---|
| Selected direction | **Option C — State-Aware Monitoring + Evidence-Linked Alerts** |
| Monitors | Operation state; Lease lifecycle; Worker health; Recovery attempts; Evidence integrity; Alert and escalation status. |
| Boundary | Monitoring cannot independently modify Business State or grant Recovery Authorization. |

### 5.10 Contract 4.2 — Alert Severity & Escalation Policy

| Field | Content |
|---|---|
| Selected direction | **Option C — Risk-Based Severity + State-Aware Escalation** |
| Severity depends on | Business data integrity risk; Operation certainty; Recovery state; Evidence completeness. |
| Critical cases | Unknown Commit Outcome; Manifest mismatch; Evidence conflict; `RECOVERY REQUIRED`. |
| Open issues | Role permissions and response-time thresholds remain open. |

### 5.11 Contract 4.3 — Monitoring Data & Operational Metrics

| Field | Content |
|---|---|
| Selected direction | **Option C — State-Aware Operational Metrics** |
| Metric groups | Operation Metrics; Lease Metrics; Worker Metrics; Recovery Metrics; Evidence Metrics; Alert Metrics. |
| Rule | Metrics are not substitutes for Audit Evidence. |
| Constraint | No production thresholds are invented in this document. |

### 5.12 Contract 4.4 — Monitoring Failure & Observability Degradation

| Field | Content |
|---|---|
| Selected direction | **Option C — Degraded Observability Protocol** |
| States | `MONITORING_DEGRADED`; `ALERTING_DEGRADED`; `OBSERVABILITY_UNAVAILABLE`. |
| Rule | Detect monitoring and alerting failures. |
| Rule | Record observability gaps. |
| Rule | Prevent sensitive automatic recovery when required safety conditions cannot be verified. |
| Rule | Reconcile missed events after recovery. |

### 5.13 Contract 4.5 — Incident Lifecycle & Closure Governance

| Field | Content |
|---|---|
| Selected direction | **Option C — Evidence-Gated Incident Lifecycle** |
| Lifecycle | `OPEN → ACKNOWLEDGED → INVESTIGATING → RESOLVED → CLOSED` |
| Closure requires | Documented root cause or explanation; recorded corrective actions; linked Evidence Package; verified data integrity where applicable; no unresolved Recovery Attempt; recorded closure authority and timestamp. |
| Boundary | Incident Lifecycle must remain distinct from Operation Lifecycle. |
| Open issue | The closure authority is not named. See F-07-11. |

---

## 6. Cross-Contract Architecture and Responsibility Boundaries

### 6.1 Responsibility matrix

| Component | Owns | Must not do | Persistence / transaction expectation |
|---|---|---|---|
| Business Transaction | Business state changes and the Transactional Outbox within the producer transaction | Commit journal or audit state independently of its own boundary without a defined protocol | Atomic with outbox per E12; relationship to Journal transaction unresolved (F-07-01). |
| Operation Journal | Current operation state | Be independently mutated by Audit History | Same transaction as Audit Transition (Contract 1.5). |
| Audit History | Transition history | Change operation state | Append-oriented; append-only enforcement open. |
| Transactional Outbox | Reliable event publication after commit | Serve as the operation journal or evidence package | Commits with business state (E12). |
| Infrastructure Failure Logging | Independent failure records | Be treated as the sole durable evidence of operation state | Independent path; durability open. |
| Immutable Manifest | The expected effect set and reconciliation baseline | Be modified during reconciliation | Immutable; creation/verification mechanism open. |
| Evidence Package | Versioned reconciliation evidence | Replace Audit History | Versioned, hashed, retained; retention open. |
| Monitoring / Alerting | Observation, metrics, alerts | Modify business state or grant recovery authorization | Read-only with respect to state. |
| Incident Governance | Incident lifecycle and closure | Be conflated with Operation Lifecycle | Evidence-gated closure. |
| Worker | Execution under a lease and fencing token | Write without atomic token/version validation | Atomic conditional write required; mechanism open. |

### 6.2 Boundary summary

1. **Business state and operation state are distinct.** The Business Transaction owns business effects; the Operation Journal owns operation state; Audit History owns transition history.
2. **The outbox is not the journal.** The outbox exists to publish domain events atomically with business state. It is not a recovery journal, manifest, or evidence package.
3. **Recovery is evidence-driven.** Recovery classification depends on Journal + Business Database + immutable Manifest + Evidence Package, not on record counts alone.
4. **Monitoring is read-only.** Monitoring observes and alerts; it cannot authorize recovery or mutate business state.
5. **Incidents are distinct from operations.** An incident may span multiple operations or recovery attempts; closure is evidence-gated.
6. **Approval is distinct from execution.** A selected direction is not an approved technical design, and an approved technical design is not an implementation authorization.

---

## 7. Consistency Review

### 7.1 Method

The review covers the fourteen mandated areas. Each finding records a description, affected contracts, evidence/source reference, risk, recommendation, and status (`OPEN` / `RESOLVED` / `UNVERIFIED`). Because the original TD-07/TD-07-A requirements and the TD-07 CR-11–CR-16 series were not found, findings that depend on those originals are marked accordingly.

### 7.2 Findings

#### F-07-01 — Journal transaction vs Business Transaction ownership

- **Description:** Contract 1.5 requires Journal state and Audit Transition to succeed or roll back together “in the Journal transaction,” and places the Outbox “within the Business Transaction.” It does not state whether these are the same physical database transaction. If they are separate, a business commit can exist without a journal commit (or vice versa), creating a dual-write window.
- **Affected contracts:** 1.5, 2.1, 3.1.
- **Evidence / source reference:** Contract 1.5 `[CONVERSATION-RECORDED]`; `governance/PERSISTENCE_GUIDELINES.md` §4.1–4.3 `[REPO-VERIFIED]`; `docs/architecture/adr/ADR-035-finance-domain-modernization.md` line 235 `[REPO-VERIFIED]`; outbox commit path `backend/app/application/domain_event_dispatcher.py` lines 46–58 `[REPO-VERIFIED]`.
- **Risk:** HIGH — inconsistent business/operation state; lost or misleading recovery evidence.
- **Recommendation:** At technical design review, state explicitly whether one transaction covers business state + journal + audit + outbox, or define a documented reconciliation/compensation protocol. Do not assume.
- **Status:** OPEN.

#### F-07-02 — Audit History vs Operation Journal responsibilities

- **Description:** The Journal stores current state; Audit History stores transitions; Audit History cannot independently change operation state. Append-only enforcement, permissions, and tamper evidence are open. No Journal or Audit table was found in the repository.
- **Affected contracts:** 1.5, 2.2.
- **Evidence / source reference:** Contract 1.5 `[CONVERSATION-RECORDED]`; E14 `[NOT FOUND]`.
- **Risk:** MEDIUM-HIGH — history tampering or divergence between current state and transition history.
- **Recommendation:** Define append-only permissions and a verification method; include audit writes in the same transaction boundary as journal writes; require a tamper-evidence control.
- **Status:** OPEN / UNVERIFIED.

#### F-07-03 — Transactional Outbox boundaries

- **Description:** The outbox is implemented and commits with business state. Contract 1.5 correctly keeps it within the Business Transaction. However, `PERSISTENCE_GUIDELINES.md` §8.2 still describes the outbox as “Future (Production),” which is stale relative to the implementation. The outbox must not be conflated with Journal or Manifest durability.
- **Affected contracts:** 1.5, 3.3, 4.1.
- **Evidence / source reference:** E12 `[REPO-VERIFIED]`; `governance/PERSISTENCE_GUIDELINES.md` lines 227–256 `[REPO-VERIFIED]`.
- **Risk:** MEDIUM — documentation inconsistency; incorrect assumptions about what the outbox guarantees.
- **Recommendation:** Record the documentation drift for later correction; keep outbox semantics distinct from operation recovery; do not use the outbox as the journal.
- **Status:** OPEN (documentation inconsistency; outbox implementation itself verified).

#### F-07-04 — Worker ownership and Fencing Token enforcement

- **Description:** Contract 2.1 requires token validation and protected writes to be atomic, but does not specify the mechanism (single-statement conditional update, row lock, compare-and-swap, or equivalent). No fencing/lease implementation was found.
- **Affected contracts:** 2.1, 2.2, 2.3.
- **Evidence / source reference:** Contract 2.1 `[CONVERSATION-RECORDED]`; E14 `[NOT FOUND]`.
- **Risk:** CRITICAL — a stale Worker could write after a transfer, producing duplicate or conflicting effects.
- **Recommendation:** Specify an atomic enforcement mechanism and require proof (test or formal argument) at technical design review. The mechanism is not approved here.
- **Status:** OPEN / UNVERIFIED.

#### F-07-05 — Lease expiration and ownership transfer

- **Description:** Lease duration, renewal interval, grace period, clock skew, renewal-failure behavior, old-Worker invalidation, and transfer criteria are all open. The contract states that expiration does not permit blind resumption and that reconciliation is required.
- **Affected contracts:** 2.1, 2.2, 2.3.
- **Evidence / source reference:** Contract 2.2 open issues `[CONVERSATION-RECORDED]`; E14 `[NOT FOUND]`.
- **Risk:** HIGH — split-brain, duplicate execution, or prolonged outage.
- **Recommendation:** Approve the parameters and the clock source; define the transfer protocol; test expiration, renewal failure, and transfer races. Do not invent values here.
- **Status:** OPEN.

#### F-07-06 — Automatic Recovery authorization

- **Description:** Contract 2.3 permits automatic recovery “only under explicitly approved conditions,” but the conditions are not enumerated. Contract 4.4 prevents sensitive automatic recovery when safety conditions cannot be verified, but does not define those conditions either.
- **Affected contracts:** 2.3, 3.3, 4.4.
- **Evidence / source reference:** Contracts 2.3 and 4.4 `[CONVERSATION-RECORDED]`; E14 `[NOT FOUND]`.
- **Risk:** HIGH — unsafe automatic recovery.
- **Recommendation:** Enumerate the conditions, require a named authorization, and default to Manual Recovery when any condition is unmet.
- **Status:** OPEN.

#### F-07-07 — Unknown Commit Outcome handling

- **Description:** “Unknown Commit Outcome” is listed as a critical alert class, and Contract 3.2 states that a matching record count is insufficient to prove success. However, the procedure for classifying an unknown outcome and the evidence required to resolve it are not defined. A blind retry could duplicate effects.
- **Affected contracts:** 3.2, 3.3, 4.2.
- **Evidence / source reference:** Contracts 3.2, 3.3, 4.2 `[CONVERSATION-RECORDED]`; ADR-040 idempotency precedent `[REPO-VERIFIED]` (different domain).
- **Risk:** CRITICAL — duplicate business effects.
- **Recommendation:** Define the unknown-outcome classification, require evidence-based reconciliation, and prohibit blind retry. Do not treat this as resolved by idempotency keys alone.
- **Status:** OPEN.

#### F-07-08 — Manifest immutability and reconciliation

- **Description:** The design requires an immutable Manifest and SHA-256 integrity, but does not define who creates it, when, where it is stored, how it is versioned, or how non-modification is enforced.
- **Affected contracts:** 3.1, 3.3, 3.4.
- **Evidence / source reference:** Contracts 3.1 and 3.4 `[CONVERSATION-RECORDED]`; E14 `[NOT FOUND]`.
- **Risk:** HIGH — tampering or unverifiable recovery baseline.
- **Recommendation:** Define manifest creation authority, hash computation, storage, versioning, and read-time verification; include `manifest_id` and `manifest_hash` in every evidence package.
- **Status:** OPEN / UNVERIFIED.

#### F-07-09 — Evidence integrity and retention

- **Description:** The design requires immutable evidence packages, SHA-256 verification, separated permissions, and controlled retention. Retention periods and infrastructure-level protection remain open. No evidence-package implementation was found.
- **Affected contracts:** 3.1, 3.4.
- **Evidence / source reference:** Contract 3.4 `[CONVERSATION-RECORDED]`; E14 `[NOT FOUND]`.
- **Risk:** MEDIUM-HIGH — evidence loss, compliance failure, or inability to reconstruct a recovery decision.
- **Recommendation:** Approve a retention policy, define deletion authorization and audit, and verify hashes at read. Do not invent retention periods.
- **Status:** OPEN.

#### F-07-10 — Monitoring independence

- **Description:** Contract 4.1 states that monitoring cannot independently modify Business State or grant Recovery Authorization. Contract 4.4 requires preventing sensitive automatic recovery when safety conditions cannot be verified. The principle is stated, but the degraded-mode operational rules and the exact read-only boundary are not defined.
- **Affected contracts:** 4.1, 4.2, 4.4.
- **Evidence / source reference:** Contracts 4.1 and 4.4 `[CONVERSATION-RECORDED]`.
- **Risk:** MEDIUM — monitoring blind spots, or recovery blocked without a defined fallback.
- **Recommendation:** Define the degraded states, the read-only monitoring boundary, and the fail-closed recovery rules.
- **Status:** OPEN (principle stated; operational rules open).

#### F-07-11 — Incident escalation and closure authority

- **Description:** Contract 4.5 requires a “recorded closure authority and timestamp,” but the authority is not named. Contract 4.2 leaves role permissions and response-time thresholds open.
- **Affected contracts:** 4.2, 4.5.
- **Evidence / source reference:** Contracts 4.2 and 4.5 `[CONVERSATION-RECORDED]`.
- **Risk:** MEDIUM — unclear accountability and inconsistent closure decisions.
- **Recommendation:** Name the closure authority and escalation roles in the technical design. Do not invent role names or thresholds here.
- **Status:** OPEN.

#### F-07-12 — Atomicity and controlled chunking

- **Description:** “Controlled chunking” appears in the review scope but is not defined in Contracts 1.5–4.5. Atomicity is required for journal and audit writes, but chunk boundaries, chunk commit behavior, and partial-chunk recovery are unspecified.
- **Affected contracts:** 1.5, 2.1, 3.2.
- **Evidence / source reference:** Review scope and contracts `[CONVERSATION-RECORDED]`; E14 `[NOT FOUND]`.
- **Risk:** HIGH — partial application, inconsistent evidence, or performance-driven atomicity violations.
- **Recommendation:** Define chunk size, boundaries, idempotency, and failure recovery; state whether chunks commit independently and how the manifest covers them.
- **Status:** OPEN / UNVERIFIED.

#### F-07-13 — Migration recovery boundaries

- **Description:** TD-07 operation recovery must not be conflated with schema migration recovery. R1.6 records PD-7 (migration dependency and execution strategy) as NOT RATIFIED, and no migration content is approved. BCMP migration rules require reversible, roundtripped, single-head migrations.
- **Affected contracts:** 1.5, 3.1, 3.3; PD-7 / MG-01.
- **Evidence / source reference:** E1 R1.6 §13 `[REPO-VERIFIED]`; `docs/governance/BCMP_CONSTITUTION.md` §6 `[REPO-VERIFIED]`.
- **Risk:** MEDIUM — applying an operation-recovery model to migration recovery, or assuming migration authorization from this document.
- **Recommendation:** Keep the two recovery domains separate. Migration recovery remains governed by PD-7 / MG-01 and is not addressed by TD-07-A.
- **Status:** OPEN (boundary clarified; PD-7 remains open).

#### F-07-14 — Separation of technical design approval from implementation authorization

- **Description:** This document consolidates selected directions. It does not approve technical design or authorize implementation. The repository governance model and the ADR-045 ratification precedent both require separate acts.
- **Affected contracts:** All.
- **Evidence / source reference:** E10 lines 32–51 and 85–99 `[REPO-VERIFIED]`; E11 lines 1–23 and 68–71 `[REPO-VERIFIED]`; E9 phases/gates `[REPO-VERIFIED]`.
- **Risk:** HIGH — selections could be mistaken for approval or readiness.
- **Recommendation:** Require explicit TD-07-A technical design review and ratification, followed by a separate implementation authorization act. Record both.
- **Status:** RESOLVED (governance principle) — TD-07-A approval remains OPEN.

#### F-07-15 — Source traceability gap

- **Description:** The original TD-07, TD-07-A, TD-01–TD-06, and TD-07 CR-11–CR-16 documents were not found. The contract selections cannot be mapped to authoritative original requirements, and no TD-07 evidence pack or approval record exists in the repository.
- **Affected contracts:** All.
- **Evidence / source reference:** §4.1 and §4.3 `[NOT FOUND]`; E15 `[NOT FOUND]`.
- **Risk:** HIGH — the consolidated package cannot be verified against its original requirements.
- **Recommendation:** Before technical design approval, locate or reconstruct the authoritative TD-07/TD-07-A requirements and the CR-11–CR-16 series, or formally ratify this document as the replacement baseline.
- **Status:** UNVERIFIED.

### 7.3 Consistency conclusion

The individual selections are not mutually contradictory on their face. That is **not** a finding of integrated consistency. The review leaves critical interaction questions open, including the Journal/Business transaction boundary (F-07-01), atomic fencing enforcement (F-07-04), unknown-outcome handling (F-07-07), manifest authority (F-07-08), and the source traceability gap (F-07-15). The design is **not** declared consistent as an integrated whole.

---

## 8. Risks and Open Decisions

### 8.1 Consolidated risks

| Risk ID | Risk | Affected contracts | Severity | Finding | Mitigation direction |
|---|---|---|---|---|---|
| R-07-01 | Business commit without journal commit, or vice versa | 1.5, 2.1, 3.1 | HIGH | F-07-01 | Define transaction boundary or reconciliation protocol. |
| R-07-02 | Audit history tampering or drift | 1.5, 2.2 | MEDIUM-HIGH | F-07-02 | Append-only permissions, tamper evidence, same transaction. |
| R-07-03 | Outbox semantics mistaken for recovery durability | 1.5, 3.3, 4.1 | MEDIUM | F-07-03 | Keep outbox and journal distinct; correct documentation drift. |
| R-07-04 | Stale Worker writes after transfer | 2.1, 2.2, 2.3 | CRITICAL | F-07-04 | Atomic fencing-token + version enforcement. |
| R-07-05 | Split-brain or duplicate execution during lease transfer | 2.1, 2.2, 2.3 | HIGH | F-07-05 | Parameterize lease; define transfer protocol; test races. |
| R-07-06 | Unsafe automatic recovery | 2.3, 3.3, 4.4 | HIGH | F-07-06 | Enumerate conditions; default to manual. |
| R-07-07 | Duplicate effects after an unknown commit outcome | 3.2, 3.3, 4.2 | CRITICAL | F-07-07 | Evidence-based reconciliation; no blind retry. |
| R-07-08 | Manifest tampering or unverifiable baseline | 3.1, 3.3, 3.4 | HIGH | F-07-08 | Creation authority, hashing, storage, read verification. |
| R-07-09 | Evidence loss or compliance failure | 3.1, 3.4 | MEDIUM-HIGH | F-07-09 | Retention policy and deletion controls. |
| R-07-10 | Monitoring blind spot or recovery blocked | 4.1, 4.2, 4.4 | MEDIUM | F-07-10 | Degraded-mode rules and read-only boundary. |
| R-07-11 | Unclear closure accountability | 4.2, 4.5 | MEDIUM | F-07-11 | Name closure authority and escalation roles. |
| R-07-12 | Partial chunk application | 1.5, 2.1, 3.2 | HIGH | F-07-12 | Define chunk boundaries and idempotency. |
| R-07-13 | Operation recovery conflated with migration recovery | 1.5, 3.1, 3.3; PD-7 | MEDIUM | F-07-13 | Keep domains separate; PD-7 governs migrations. |
| R-07-14 | Selections mistaken for approval | All | HIGH | F-07-14 | Explicit approval and authorization gates. |
| R-07-15 | Requirements cannot be traced to originals | All | HIGH | F-07-15 | Recover or ratify the authoritative baseline. |

### 8.2 Open decisions

| Decision | Question | Proposed authority | Gate | Status |
|---|---|---|---|---|
| D-07-01 | Is the Journal transaction the same as the Business Transaction? | Technical design review; Project Owner ratification | G1/G2 | OPEN |
| D-07-02 | What is the atomic fencing-token enforcement mechanism? | Technical design review | G1/G2 | OPEN |
| D-07-03 | What are the lease duration, renewal, grace, clock source, and transfer criteria? | Technical design review; Project Owner ratification | G1/G2 | OPEN |
| D-07-04 | What conditions permit automatic recovery? | Project Owner (operative architecture authority) | G2 | OPEN |
| D-07-05 | How is an Unknown Commit Outcome classified and resolved? | Technical design review; Project Owner ratification | G1/G2 | OPEN |
| D-07-06 | Who creates and verifies the immutable Manifest? | Technical design review | G1/G2 | OPEN |
| D-07-07 | What evidence retention periods apply? | Project Owner; operational policy | G2/G6 | OPEN |
| D-07-08 | Who is the incident closure authority? | Project Owner | G2 | OPEN |
| D-07-09 | What are the controlled-chunking rules? | Technical design review | G1/G2 | OPEN |
| D-07-10 | Are TD-07/TD-07-A/CR-11–CR-16 recoverable, or is this document the replacement baseline? | Project Owner | G0/G1 | OPEN / UNVERIFIED |
| D-07-11 | Is TD-07-A technically approved? | Project Owner | G2 | NOT APPROVED |
| D-07-12 | Is implementation authorized? | Project Owner | G5 | NOT AUTHORIZED |

**Note on authority.** `[REPO-VERIFIED]` The repository governance model establishes the Project Owner as the operative architecture authority, with technical design ratification and implementation authorization as separate acts (`backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` lines 32–51, 79, 85–99). No authority is exercised by this document.

---

## 9. Traceability Matrix

### 9.1 Original requirement traceability

| Sought requirement source | Expected content | Result | Consequence |
|---|---|---|---|
| TD-07 | Original technical design requirements | **NOT FOUND** | Original requirements cannot be mapped. |
| TD-07-A (prior) | Prior finalization requirements | **NOT FOUND** | No prior finalization baseline exists in the repository. |
| TD-01–TD-06 | Predecessor designs | **NOT FOUND** | No predecessor mapping is possible. |
| CR-11–CR-16 (TD-07) | Change-request requirements | **NOT FOUND** | The TD-07 CR series cannot be mapped. |
| TD-07 approval / evidence pack | Approval and verification evidence | **NOT FOUND** | No evidence verification is possible. |

`[NOT FOUND]` / `[UNVERIFIED]` — the traceability matrix below maps the conversation-recorded contract topics, not authoritative original requirements.

### 9.2 Contract traceability

| Contract | Selected direction | Requirement source | Supporting repository evidence | Open questions | Approval gate | Evidence status |
|---|---|---|---|---|---|---|
| 1.5 Persistence Boundary | Option B — Separate Logical Components, Shared Persistence | `[CONVERSATION-RECORDED]` | E2, E7, E12 | Journal vs Business transaction; permissions; append-only; logging durability; reconciliation | G1, G2 | `[UNVERIFIED]` |
| 2.1 Operation Ownership | Option C — Lease + Fencing Token + Versioning | `[CONVERSATION-RECORDED]` | None specific (E14 NOT FOUND) | Atomic token validation; state-machine validation | G1, G2 | `[UNVERIFIED]` |
| 2.2 Lease Lifecycle | Option C — Renewable Lease + Explicit Transfer | `[CONVERSATION-RECORDED]` | None specific (E14 NOT FOUND) | Duration; renewal; grace; clock skew; failure; invalidation; transfer criteria | G1, G2 | `[UNVERIFIED]` |
| 2.3 Worker Failure & Recovery | Option C — Controlled Automatic Recovery | `[CONVERSATION-RECORDED]` | None specific (E14 NOT FOUND) | Explicit recovery conditions; manual fallback | G1, G2 | `[UNVERIFIED]` |
| 3.1 Reconciliation Evidence | Option C — Journal + Database + Manifest + Evidence Package | `[CONVERSATION-RECORDED]` | E2, E3 (general transaction/idempotency only) | Manifest authority; evidence fields; verification method | G1, G2 | `[UNVERIFIED]` |
| 3.2 Postcondition Verification | Option C — Scope + Record + Invariant | `[CONVERSATION-RECORDED]` | None specific | Unknown outcome; count insufficiency; invariant definitions | G1, G2 | `[UNVERIFIED]` |
| 3.3 Missing/Conflicting Evidence | Option C — Classify + Bounded Reconciliation + Fail-Closed | `[CONVERSATION-RECORDED]` | None specific | Bounded recollection; no-write enforcement; escalation to RECOVERY REQUIRED | G1, G2 | `[UNVERIFIED]` |
| 3.4 Evidence Retention | Option C — Immutable + Integrity + Controlled Retention | `[CONVERSATION-RECORDED]` | None specific | Retention periods; infrastructure protection; permissions | G1, G2, G6 | `[UNVERIFIED]` |
| 4.1 Operational Monitoring | Option C — State-Aware Monitoring + Evidence-Linked Alerts | `[CONVERSATION-RECORDED]` | None specific | Read-only boundary; evidence linkage | G1, G2 | `[UNVERIFIED]` |
| 4.2 Alert Severity | Option C — Risk-Based Severity + State-Aware Escalation | `[CONVERSATION-RECORDED]` | None specific | Role permissions; response thresholds | G1, G2 | `[UNVERIFIED]` |
| 4.3 Monitoring Metrics | Option C — State-Aware Operational Metrics | `[CONVERSATION-RECORDED]` | None specific | Metric definitions; no production thresholds | G1, G2 | `[UNVERIFIED]` |
| 4.4 Monitoring Failure | Option C — Degraded Observability Protocol | `[CONVERSATION-RECORDED]` | None specific | Degraded states; fail-closed recovery; missed-event reconciliation | G1, G2 | `[UNVERIFIED]` |
| 4.5 Incident Lifecycle | Option C — Evidence-Gated Incident Lifecycle | `[CONVERSATION-RECORDED]` | None specific | Closure authority; evidence linkage; separation from operation lifecycle | G1, G2 | `[UNVERIFIED]` |

### 9.3 Evidence index

| ID | Evidence | Path | Verification status |
|---|---|---|---|
| E1 | R1.6 governance register | `GROUP_PRICING_GOVERNANCE_DECISION_REGISTER_REVISION_1.6.md` | `[REPO-VERIFIED]` |
| E2 | ADR-035 Finance | `docs/architecture/adr/ADR-035-finance-domain-modernization.md` | `[REPO-VERIFIED]` |
| E3 | ADR-040 Refunds | `docs/architecture/adr/ADR-040-finance-v1-1-refunds.md` | `[REPO-VERIFIED]` |
| E4 | ADR-044 | `docs/architecture/adr/ADR-044-configuration-driven-academic-model.md` | `[REPO-VERIFIED]` |
| E5 | ADR-046 | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | `[REPO-VERIFIED]` |
| E6 | ADR-047 | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | `[REPO-VERIFIED]` |
| E7 | Persistence Guidelines | `governance/PERSISTENCE_GUIDELINES.md` | `[REPO-VERIFIED]` |
| E8 | Golden Aggregate Guidelines | `governance/GOLDEN_AGGREGATE_GUIDELINES.md` | `[REPO-VERIFIED]` |
| E9 | BCMP Constitution | `docs/governance/BCMP_CONSTITUTION.md` | `[REPO-VERIFIED]` |
| E10 | Governance Authority Decision | `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` | `[REPO-VERIFIED]` |
| E11 | ADR-045 TD Ratification | `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN_RATIFICATION.md` | `[REPO-VERIFIED]` |
| E12 | Outbox implementation | `backend/app/application/transactional_publisher.py`; `backend/app/application/domain_event_dispatcher.py`; `backend/app/infrastructure/messaging/outbox_processor.py`; `backend/app/infrastructure/persistence/outbox/outbox_tables.py`; `backend/alembic/versions/v5e6f7a8b9c0_outbox_inbox_foundation.py` | `[REPO-VERIFIED]` |
| E13 | I-007-C1 evidence clarification | `backend/governance/I-007-C1_OPERATION_2_EVIDENCE_CLARIFICATION.md` | `[REPO-VERIFIED]`; different scope |
| E14 | Operation Journal / Manifest / Fencing / Lease / Evidence Package | — | `[NOT FOUND]` |
| E15 | TD-07 / TD-07-A / TD-01–TD-06 / CR-11–CR-16 | — | `[NOT FOUND]` |

---

## 10. Required Approval Gates

| Gate | Name | Purpose | Required authority | Current status |
|---|---|---|---|---|
| G0 | Source-baseline resolution | Locate or formally replace the missing TD-07/TD-07-A/CR series | Project Owner | OPEN — sources NOT FOUND |
| G1 | Technical design review | Review Contracts 1.5–4.5, findings, open decisions | Technical Design Governance review | NOT COMPLETED |
| G2 | Technical design ratification | Explicit approval of the technical design | Project Owner (operative architecture authority) | NOT APPROVED |
| G3 | Schema / database design approval | Approve any future schema design | Project Owner / separate design gate | NOT APPROVED |
| G4 | Migration strategy and content | Approve migration strategy and migration content | Migration Governance (PD-7 / MG-01) | NOT RATIFIED (per R1.6) |
| G5 | Implementation authorization | Authorize implementation | Project Owner (separate act) | NOT AUTHORIZED |
| G6 | Production operations authorization | Authorize production use/operations | Project Owner / operations authority | NOT GRANTED |
| G7 | Evidence verification | Independently verify design and runtime evidence | Independent review | NOT COMPLETED |

**Gate rules.** `[REPO-VERIFIED]` The BCMP Constitution requires phase-by-phase evidence and does not allow a phase to advance without its required evidence (`docs/governance/BCMP_CONSTITUTION.md` §3–§4). The governance authority decision separates ratification from implementation authorization (`backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` lines 85–99). No gate above is satisfied by this document.

---

## 11. Implementation Authorization Restrictions

This document does **not** authorize:

- Application code or configuration changes.
- Test changes or test execution.
- Database schema changes.
- Database data changes.
- Migration creation, execution, or modification.
- Deployment or production operations.
- Infrastructure or monitoring changes.
- Any modification of R1.6, ADR-045, ADR-046, or any approved governance decision.

**No implementation is authorized.** A selected design direction is not an approved technical design. A technical design ratification would not itself authorize implementation; a separate implementation authorization act is required. `[REPO-VERIFIED — E10, E11]`

**R1.6 status.** `[REPO-VERIFIED]` R1.6 remains unchanged: PD-8 is `CLOSED — GOVERNANCE`; PD-5 is partially approved only within C6's limited scope; PD-9 is `NOT CLOSED`; PD-7 and F-01 are `NOT RATIFIED`; Technical Design is `NOT APPROVED`; Implementation is `NOT AUTHORIZED`; overall readiness is `C — NOT READY`.

---

## 12. Final Governance Status

| Dimension | Status |
|---|---|
| Design directions (Contracts 1.5–4.5) | `SELECTED / PROPOSED FOR REVIEW` |
| Technical design | `NOT APPROVED` |
| Evidence verification | `NOT COMPLETED` |
| Implementation | `NOT AUTHORIZED` |
| R1.6 | `UNCHANGED` |
| TD-07 / TD-07-A / TD-01–TD-06 / CR-11–CR-16 source documents | `NOT FOUND` |
| Integrated consistency | `NOT ESTABLISHED` |

**Conclusion.** TD-07-A-FINALIZATION consolidates the conversation-recorded design directions and records a source-grounded consistency review. It does not approve technical design, does not verify evidence, does not authorize implementation, and does not modify R1.6 or any prior governance decision. The missing original TD-07/TD-07-A/CR sources mean the package cannot yet be traced to authoritative requirements; that gap must be closed before any technical design approval.

---

## Appendix A — Files Inspected

| Path | Purpose |
|---|---|
| `GROUP_PRICING_GOVERNANCE_DECISION_REGISTER_REVISION_1.6.md` | Governance baseline and status cross-reference |
| `docs/architecture/adr/ADR-035-finance-domain-modernization.md` | Transaction/UoW ownership |
| `docs/architecture/adr/ADR-040-finance-v1-1-refunds.md` | Idempotency and reference-only FK precedent |
| `docs/architecture/adr/ADR-044-configuration-driven-academic-model.md` | Group pricing ownership |
| `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | Enrollment ownership |
| `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | Fee/entitlement boundary |
| `governance/PERSISTENCE_GUIDELINES.md` | Transaction ownership and outbox guidance |
| `governance/GOLDEN_AGGREGATE_GUIDELINES.md` | Aggregate/repository conventions |
| `docs/governance/BCMP_CONSTITUTION.md` | Phase/gate and migration rules |
| `docs/governance/BCMP_EXECUTION_STANDARD.md` | Execution and review standard |
| `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` | Authority separation |
| `governance/EDUNOVA_ADR_045_TECHNICAL_DESIGN_RATIFICATION.md` | Technical design ratification precedent |
| `backend/app/application/transactional_publisher.py` | Outbox capability marker |
| `backend/app/application/domain_event_dispatcher.py` | Business + outbox commit path |
| `backend/app/infrastructure/messaging/outbox_processor.py` | Post-commit publishing |
| `backend/app/infrastructure/persistence/outbox/outbox_tables.py` | Outbox/inbox schema |
| `backend/alembic/versions/v5e6f7a8b9c0_outbox_inbox_foundation.py` | Outbox migration |
| `backend/governance/I-007-C1_OPERATION_2_EVIDENCE_CLARIFICATION.md` | Evidence clarification precedent (different scope) |
| Repository-wide filename and content search for TD-07, TD-07-A, TD-01–TD-06, CR-11–CR-16 | Source verification — all `NOT FOUND` |

## Appendix B — Document Integrity

- R1.6 SHA-256 before this document was created: `d8c696d110363cbfd4131cfbe5e17d4342eba68131d240ec15c71f2f94078650`.
- R1.6 SHA-256 after this document was created: re-verified identical.
- Only this document was created; no other file was created, modified, or deleted by this task.
- No code, test, configuration, database, schema, or migration was modified.
- No database, migration, or runtime operation was executed.
- Verification limitation: no per-file SHA-256 manifest of all pre-existing modified files was produced; the check was a Git status comparison plus the R1.6 hash.

---

**END OF TD-07-A-FINALIZATION**

**Design directions: SELECTED / PROPOSED FOR REVIEW. Technical design: NOT APPROVED. Evidence verification: NOT COMPLETED. Implementation: NOT AUTHORIZED. R1.6: UNCHANGED.**
