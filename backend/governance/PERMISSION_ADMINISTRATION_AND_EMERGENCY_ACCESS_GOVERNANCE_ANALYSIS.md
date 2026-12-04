# Permission Administration & Emergency Access — Governance Analysis

## 1. Document Control

| Field | Value |
|---|---|
| Document Type | Governance Analysis — analytical selections, security boundaries and open questions |
| Title | Permission Administration & Emergency Access |
| Status | **GOVERNANCE ANALYSIS — NOT A RATIFIED DECISION — NOT REGISTERED — NO GOVERNANCE DECISION ID** |
| Workstream status | **DEFERRED / PARKED — DOCUMENTED FOR FUTURE GOVERNANCE WORK** (Project Owner priority direction, 2026-10-31) |
| Created | 2026-10-31 |
| Revision | 1.1 (Rev 1.0 recorded selections 1–8; Rev 1.1 adds selections 9–13 and the workstream deferral) |
| Companion document | `backend/governance/FAMILY_LEVEL_FINANCIAL_RESPONSIBILITY_GOVERNANCE_DECISION_PROPOSAL_DRAFT.md` (same documentation task, Workstream A) |
| Ratification | **NONE.** No delegation is created. No authority is granted. |
| Technical Design | **NOT AUTHORIZED** |
| Implementation | **NOT AUTHORIZED** |

**Statement classes used here**

| Class | Meaning |
|---|---|
| **HISTORICAL REQUIREMENT** | A rule stated in an existing identity specification. Quoted, with the source's own status. |
| **ANALYTICAL SELECTION** | A direction discussed by the Project Owner as a working choice. Not ratified, not approved, not implemented. |
| **ANALYSIS** | An observation by this document. No decision authority. |
| **OPEN** | Unresolved. Not answered here. |

---

## 2. Purpose and Scope

**2.1 Purpose.** Document eight analytical selections on permission administration and emergency access, preserve the security boundaries around them, and keep the unresolved questions unresolved.

**2.2 Scope.** Governance analysis only. No permission model, no data model, no API, no event, no workflow, no UI.

**2.3 What this document is not.** It is not an ADR, not a decision record, and not an approved proposal. It does not create a governance decision ID, and it does not amend any identity specification.

---

## 3. Source Register and Verification

**3.1 Sources inspected**

| # | Source | Status stated in the source | Used for |
|---|---|---|---|
| H1 | `backend/spec/02-identity/AUTH_BUSINESS_RULES.md` | "AUTH-001 — Date: 2026-07-30". **No ratification status is stated.** | Historical identity rules (BR-ID, BR-AUTH, BR-AUTHZ, BR-ROLE, BR-AUDIT) |
| H2 | `backend/spec/02-identity/AUTH_GLOSSARY.md` | "AUTH-001 — Date: 2026-07-30". No ratification status stated. | Definitions: Audit Log ("Immutable record of security-relevant events"), Delegated Role, Role, Permission, Scope |
| H3 | `backend/spec/02-identity/AUTH_USE_CASES.md` | "AUTH-001 — Date: 2026-07-30". No ratification status stated. | UC-AUTH-20/21 (assign/revoke role), UC-AUTH-26 (temporary role), UC-AUTH-27 (delegate role) |
| H4 | `backend/spec/02-identity/AUTH_OPEN_QUESTIONS.md` | "AUTH-001 — Date: 2026-07-30". No ratification status stated. | Q9 (audit retention), A5 (assumption: 1 year), D5 (audit storage) |
| H5 | `backend/spec/02-identity/AUTH_CONTEXT_BOUNDARY.md` | "AUTH-001 — Date: 2026-07-30". No ratification status stated. | Identity BC scope; "Audit logs are append-only" as an architectural constraint |
| H6 | `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` | "RATIFIED / ESTABLISHED" (2026-09-15) | Authority model for §5 item 1 |
| H7 | `verification/EDUNOVA_RBAC_RUNTIME_VERIFICATION.md` | Read-only runtime verification report (2026-08-28) | Confirms runtime authorization denies on absent permissions; not a governance decision |
| H8 | `verification/BOARD_DECISION_L2_SUPER_ADMIN_PERMISSION_ENUMERATION.md` | "GOVERNANCE / DECISION ONLY" (2026-08-14) | Records `BR-AUTHZ-07` super_admin server-side bypass as authoritative and intact |

**3.2 Source verification results (important)**

| Check | Result |
|---|---|
| Existence of rules numbered **AUTH-BR-020, AUTH-BR-021, AUTH-BR-022, AUTH-BR-023** | **NOT FOUND.** No file in the repository contains these identifiers. |
| Actual identity rule numbering | `BR-ID-001…010` (10), `BR-AUTH-01…13` (13), `BR-AUTHZ-01…10` (10), `BR-ROLE-01…06` (6), `BR-AUDIT-01…05` (5). No rule is numbered 020–023 under any prefix. |
| Immutable Audit Log requirement | **VERIFIED.** `BR-AUDIT-03` *(H1)*: "Audit logs are append-only and cannot be modified or deleted — Infrastructure invariant". Corroborated by H2 (Audit Log: "Immutable record of security-relevant events") and H5 ("Audit logs are append-only"). |
| Last Super Admin protection | **NOT FOUND** in any source. The nearest related material is `BR-AUTHZ-07` (super_admin bypasses permission checks) and `BR-ROLE-02` (system roles cannot be deleted). Neither states a last-super-admin rule. |
| A permission-template / user-override model | **NOT FOUND** in any source. |
| Explicit Deny / deny-override semantics | **NOT FOUND** in any source. |
| Any prior Emergency Access governance | **NOT FOUND.** §4 below is the first record of the direction found in this repository. |

Because no `AUTH-BR-02x` identifiers exist, **no historical requirement can be quoted under those numbers.** The historical requirements relevant to this workstream are quoted by their real identifiers in §4.2.

---

## 4. Analytical Selections

All thirteen are **ANALYTICAL SELECTIONS**. None is ratified, approved, delegated or implemented.

### 4.1 The thirteen selections

| # | Subject | Analytical selection |
|---|---|---|
| 1 | **Authority Model** | The Project Owner defines and approves permission policy. Management executes operational tasks within separately governed permissions. Governance authority and operational permission administration must remain distinct. |
| 2 | **Permission Assignment Model** | Permission Templates together with Individual User Overrides. |
| 3 | **Conflict Resolution** | Explicit Deny overrides Grants. A deny must not be bypassed by combining grants from multiple templates or individual additions. |
| 4 | **Emergency Delegation** | The Project Owner may delegate a specifically bounded authority to a manager to issue temporary emergency permissions. |
| 5 | **Delegation Revocation** | Revoking a manager's delegation **immediately** cancels all emergency grants issued under that delegation. Independent permissions from other sources remain unaffected. |
| 6 | **Emergency Permission Scope** | Hybrid model: the Project Owner defines the general list of permissions eligible for emergency delegation, and a narrower scope for each individual delegation; the manager may issue grants only within the intersection of those scopes. |
| 7 | **Emergency Grant Duration** | The Project Owner defines a global maximum duration and a per-delegation maximum duration; the manager chooses each grant's actual duration within both limits. |
| 8 | **Post-Grant Review** | Risk-Based Review: all grants are logged; high-risk grants require mandatory review; lower-risk grants fall under the applicable audit/review policy. Risk classification and review deadlines remain unresolved. |
| 9 | **Critical permission approval** | Critical permissions require prior Project Owner approval before issuance. |
| 10 | **Risk classification basis** | Permission risk classification is based on security and operational impact. |
| 11 | **Review deadlines** | Review deadlines are predefined separately by risk level. |
| 12 | **Missed review deadline** | Missing a mandatory review deadline triggers **Conditional Suspension**. |
| 13 | **Review actions** | Project Owner review actions: **Approve / Resume**, **Revoke**, **Request Explanation**. |

**Selections 9–13 (added Rev 1.1).** These refine the Post-Grant Review selection (item 8) and the Approval boundary. They remain ANALYTICAL SELECTIONS and are recorded without ratification, approval or implementation.
- Item 9 addresses open question 1 (whether critical permissions require prior approval); the selection records the direction, and the question below remains OPEN as a matter of governance because the selection is not ratified.
- Item 11 partially addresses open question 3 (review deadlines) at the level of principle ("predefined separately by risk level"). No actual deadline values exist.
- Item 12 introduces **Conditional Suspension** as a distinct state. It addresses open question 4 (missed deadline) at the level of principle. What "Conditional Suspension" means operationally, and how it interacts with the identity account states `PENDING / ACTIVE / SUSPENDED / LOCKED / TERMINATED` (`BR-ID-006`), is **not specified**.
- Item 13 addresses open question 5 at the level of the action set. How the original audit record is preserved during each action remains governed by `BR-AUDIT-03` (append-only) and is otherwise **OPEN**.

### 4.2 Relation to the historical identity requirements (HISTORICAL vs ANALYSIS)

| Selection | Closest historical requirement | Relationship |
|---|---|---|
| 1 | H6 authority model; `BR-ROLE-04` "Role assignment requires the assigner to have the MANAGE_ROLES permission"; `BR-ROLE-05` "A user cannot assign a role they do not themselves possess" | Consistent in direction. **ANALYSIS:** no historical rule separates governance authority from operational permission administration as a named model; selection 1 refines it. |
| 2 | `BR-AUTHZ-02` / `BR-AUTHZ-05`: effective permissions are the additive union of all role permissions | **ANALYSIS:** templates + overrides is a new structural layer. It is not described in H1. |
| 3 | `BR-AUTHZ-02` / `BR-AUTHZ-05` (additive union); `BR-AUTHZ-04` (AND logic across required permissions) | **CONFLICT — PRESERVED, NOT RESOLVED.** See §6.1. |
| 4 | `UC-AUTH-27` (delegate role), `UC-AUTH-26` (temporary role), `BR-AUTHZ-09`, `BR-AUTHZ-10`, H2 "Delegated Role" | Historical delegation exists for **roles**. **ANALYSIS:** an emergency grant of individual permissions under a bounded, revocable delegation is not described in H1–H5. |
| 5 | `BR-AUTHZ-10` "A delegated role expires when the delegator's role changes or is revoked"; `BR-AUTHZ-09` "Temporary roles expire automatically — the system MUST revoke at expiry" | Consistent in direction (delegator-linked revocation). **ANALYSIS:** "immediately cancels all grants issued under the delegation" is narrower in mechanism and is not stated historically. |
| 6 | None | **ANALYSIS:** no historical scope-intersection rule exists. |
| 7 | `BR-AUTHZ-09` (expiry with revoke-at-expiry) | Expiry principle exists; the two-level maximum is new. |
| 8 | `BR-AUDIT-01/02` (log authentication and authorization changes), `BR-AUDIT-03` (append-only), `BR-AUDIT-04` (required fields), `BR-AUDIT-05` (365-day retention) | Logging obligation exists. **ANALYSIS:** risk-based mandatory review is not described historically. |
| 9 | None | **ANALYSIS:** no historical rule requires prior approval for any permission class. |
| 10 | None | **ANALYSIS:** no risk taxonomy exists in the repository (§7 item 2). |
| 11 | `BR-AUDIT-05` retention is a different obligation | **ANALYSIS:** no historical review-deadline rule. |
| 12 | `BR-ID-006` (exactly one of PENDING / ACTIVE / SUSPENDED / LOCKED / TERMINATED) | **ANALYSIS:** "Conditional Suspension" is not among the historical account states. Whether it is a new state, a property, or a mapping onto SUSPENDED is **OPEN**. |
| 13 | `BR-AUDIT-03` (append-only); `BR-AUDIT-02` (authorization changes must be logged) | Approve / Revoke are authorization changes and would fall under `BR-AUDIT-02`. "Request Explanation" has no historical anchor. |

### 4.3 Confirmations required by the task

- The **Hybrid Scope** model (§4.1 item 6) is **NOT ratified and NOT implemented**.
- **Immediate Cascade Revocation** (§4.1 item 5) is **NOT ratified and NOT implemented**.
- **Risk-Based Review** (§4.1 item 8) is **NOT ratified and NOT implemented**.
- **Critical permission prior approval** (item 9), **risk classification** (item 10), **risk-level review deadlines** (item 11), **Conditional Suspension on a missed deadline** (item 12) and the **three review actions** (item 13) are each **NOT ratified, NOT approved and NOT implemented**.
- **Selection 4 creates no delegation.** It records that the Project Owner *may* delegate a bounded authority; no delegation instrument exists, and none is created here.

---

## 5. Security Boundaries Preserved

These are recorded as boundaries for any future governance act. They are not ratified rules, and nothing here implements them.

| # | Boundary | Historical anchor (HISTORICAL REQUIREMENT) | Status of the boundary |
|---|---|---|---|
| B1 | No self-elevation | `BR-ROLE-05` ("A user cannot assign a role they do not themselves possess") — partial support only | **ANALYSIS:** the historical rule addresses role assignment; self-elevation through individual overrides is not addressed. Boundary preserved, gap recorded. |
| B2 | No re-delegation by the manager | None found | **ANALYSIS:** new boundary, no historical anchor |
| B3 | No permanent permission grants through Emergency Access | `BR-AUTHZ-09` (temporary roles must expire and be revoked) — supports the principle | **ANALYSIS:** applies to roles historically, not to emergency permission grants |
| B4 | No permission-administration authority through emergency grants | `BR-ROLE-04` (MANAGE_ROLES required) — supports the principle | **ANALYSIS** |
| B5 | No expansion beyond the authorized tenant scope | `BR-AUTHZ-03` (Module + Action + Resource + **Scope**); `BR-AUTHZ-06` (roles scoped to a school) | **ANALYSIS:** scope granularity is historical; the emergency-grant application is new |
| B6 | No bypass of Explicit Deny | None found | **ANALYSIS:** new boundary; see §6.1 for the conflict with the additive-union rule |
| B7 | No bypass of protected permissions or Last Super Admin protection | **Last Super Admin protection: NOT FOUND in any source.** `BR-AUTHZ-07` records that super_admin *bypasses permission checks* | **ANALYSIS / EVIDENCE GAP:** the boundary is preserved as direction, but its subject ("Last Super Admin protection") has no repository definition. It cannot be reconciled with `BR-AUTHZ-07` without a governance decision. |
| B8 | Immutable Audit Log remains mandatory | **VERIFIED** — `BR-AUDIT-03` append-only; H2 "Immutable record"; H5 "Audit logs are append-only" | **HISTORICAL REQUIREMENT**, retained unchanged |
| B9 | Revoking a delegation must not restore previously cancelled grants | None found | **ANALYSIS:** new boundary |
| B10 | Revocation must not affect unrelated permissions | `BR-AUTHZ-10` (delegation-linked expiry) — consistent in direction | **ANALYSIS** |

No boundary above authorizes Technical Design or Implementation.

---

## 6. Contradictions and Evidence Gaps — Reported, Not Resolved

### 6.1 Explicit Deny versus the additive-union rules

- **The contradiction.** `BR-AUTHZ-02` states: "A user's effective permissions are the **union of all permissions from all assigned roles**". `BR-AUTHZ-05` states: "Multiple roles are supported concurrently — all role permissions are **additive**". Selection 3 states that Explicit Deny overrides Grants and must not be bypassed by combining grants from multiple templates or individual additions.
- **Under a pure union model, a deny has no representation** — absence and denial are the same thing, so nothing can "override" a grant.
- **This document does not resolve the conflict.** Resolving it would require a governance decision that changes or refines `BR-AUTHZ-02` / `BR-AUTHZ-05`, which is outside this task.
- **Notation for the Project Owner:** selection 3 either refines the historical union model or replaces it. That choice has not been made.

### 6.2 Super Admin bypass versus deny-overrides and Last Super Admin protection

- `BR-AUTHZ-07`: "Super Administrator role spans all schools and bypasses permission checks." `verification/BOARD_DECISION_L2_SUPER_ADMIN_PERMISSION_ENUMERATION.md` records this server-side bypass as "authoritative and intact".
- Selection 3 (deny-overrides) and boundary B7 (Last Super Admin protection) both assume checks that can be evaluated and, in B7's case, protections that can bind. **Whether an Explicit Deny binds super_admin is not decided by any source.** Recorded as **OPEN**.

### 6.3 The `AUTH-BR-02x` identifiers do not exist

- The task referred to AUTH-BR-020 to AUTH-BR-023. **No such rules exist** (§3.2). The rules that come closest are `BR-AUTHZ-09`, `BR-AUTHZ-10`, `BR-ROLE-04`, `BR-ROLE-05` and `BR-AUDIT-01…05`, quoted above.
- **Risk noted:** if an external document cites "AUTH-BR-02x", it refers to numbering that is not in this repository's identity specification. No substitution has been made here.

### 6.4 Audit retention inconsistency in the historical source

- `BR-AUDIT-05`: "Audit logs must be retained for a minimum of **365 days**" (Enforcement: Policy).
- `AUTH_OPEN_QUESTIONS.md` Q9 asks *"How long should audit logs be retained? 90 days? 1 year? Indefinite?"* and is marked **OPEN**; assumption A5 states "Audit log retention = 1 year".
- The rule, the open question and the assumption coexist in the same specification set. **Not resolved here.** Relevant to selection 8, whose review deadlines depend on retention.

### 6.5 No status is stated for the identity specification

- H1–H5 carry "AUTH-001 — Date: 2026-07-30" and **no ratification status**. They are treated here as a specification baseline of unstated authority, **not** as a ratified decision record.
- **Consequence:** even the historical requirements quoted in §4.2 and §5 cannot be asserted to be ratified. Any future governance act should establish their status explicitly.

---

## 7. Open Questions — Preserved

These five remain **OPEN** for the next governance analysis session. None is answered here.

**Note (Rev 1.1).** Selections 9–13 record *directions* that touch questions 1, 3, 4 and 5. Because those selections are ANALYTICAL SELECTIONS and not ratified, **every question below stays OPEN**. A recorded direction is not a governance answer.

| # | Question | Related material |
|---|---|---|
| 1 | Should critical permissions require Project Owner approval before issuance? | Selection 1 (policy vs operational split); selection 9 records the direction "yes" as an analytical selection. No ratified source answers it. |
| 2 | How should permission risk levels (low, medium, high, critical) be classified? | Selection 8 depends on this; selection 10 records "based on security and operational impact" as an analytical selection; no taxonomy or criteria exist in the repository. |
| 3 | What is the deadline for mandatory review? | Selection 8; selection 11 records "predefined separately by risk level" as an analytical selection, with no actual values. `BR-AUDIT-05` retention is a different question (§6.4). |
| 4 | What happens if the review deadline is missed? | Selection 8; selection 12 records **Conditional Suspension** as an analytical selection. Its operational meaning and relation to `BR-ID-006` states are unspecified. No ratified source. |
| 5 | What actions may the Project Owner take during review — revoke, approve, or request an explanation — and how is the original audit record preserved? | Selection 13 records the three actions as an analytical selection. `BR-AUDIT-03` requires append-only records, so any review action must not alter the original entry; the review mechanism that achieves this is **OPEN**. |

---

## 8. Governance Status and Restrictions

- All thirteen **§4.1 selections are analytical selections only.**
- **Workstream status: DEFERRED / PARKED — DOCUMENTED FOR FUTURE GOVERNANCE WORK** (Project Owner priority direction, 2026-10-31). The analysis is preserved as recorded. No further Emergency Access analysis is required in the current delivery phase. All questions in §7 remain preserved for post-launch continuation.
- **No new ratification is issued.** **No delegation is created.** **No new governance authority is granted.**
- **No existing ratified decision is reopened or modified.** ADR-046 and ADR-047 remain **RATIFIED**. Integration Contract Governance remains **APPROVED** (`EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` §9).
- **ADR-045 is unchanged.** Its subject is the Generic Document & Report Generation Engine and it is unrelated to permission administration; it was verified as untouched.
- No ADR, decision record, dependency map, register or project-status file is modified. No governance decision ID is created.
- No source code, test, schema, migration, API, application file or UI is modified. No permission seed is changed.
- **Technical Design Governance has not been authorized.** **Implementation is NOT AUTHORIZED.**

**Explicit exclusions.** This document does not create a permission model, define risk levels, set review deadlines, establish a Last Super Admin rule, resolve the deny/union conflict, define Conditional Suspension operationally, or authorize any emergency access capability.

---

## 9. Next Governance Step

**None in the current delivery phase.** This workstream is DEFERRED / PARKED. Any resumption, and any of the following, requires separate explicit Project Owner authorization:
- a governance decision on the §6.1 deny-versus-union conflict;
- a governance decision establishing or declining "Last Super Admin protection" as a defined rule;
- definition of the permission risk taxonomy, review deadlines, Conditional Suspension semantics and review mechanics (§7 items 2–5);
- a decision whether to issue a delegation instrument under selection 4.

**Final status: DEFERRED / PARKED — DOCUMENTED FOR FUTURE GOVERNANCE WORK — NO RATIFICATION — NO DELEGATION — NO TECHNICAL DESIGN AUTHORIZATION — NO IMPLEMENTATION AUTHORIZATION**
