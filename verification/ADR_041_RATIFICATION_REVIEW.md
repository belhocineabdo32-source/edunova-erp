# ADR-041 — RT-1…RT-9 RATIFICATION REVIEW

## Independent Architecture Certification Board (IARB) — Read-Only Governance Act

- **Baseline:** HEAD `a7672b66fc85657e89cc757c9b51be06ec5cfc1b` (unchanged); PROJECT_STATUS **10.69.0** (ADR-041 registered)
- **Subject:** ADR-041 Teacher Domain Modernization Strategy — STATUS **APPROVED WITH RATIFICATION ITEMS** (Option A — in-place modernization; RT-1…RT-8 UNKNOWN / BOARD DECISION REQUIRED; RT-9 CONFIRMED)
- **Mode:** zero mutations — no code/schema/migrations/tests/API/seed/ADR/register changes, no commits. Sole deliverable: this document.
- **Standard:** every item classified **CONFIRMED / BOARD DECISION REQUIRED / DEFERRED / NOT APPLICABLE**. Business policy is NEVER confirmed by the existence of an implementation pattern elsewhere; architecture evidence and business policy are kept distinct.

---

## 1. EVIDENCE INVENTORY (independently re-verified this session)

| # | Source | What was re-checked | Result |
|---|---|---|---|
| E-01 | `docs/architecture/adr/ADR-041-teacher-domain-modernization.md` | All 21 sections; §20 matrix; §19 contract | Read in full; consistent with Phase-0 |
| E-02 | `verification/TEACHER_BCMP_PHASE0_DISCOVERY.md` | 20 sections; §6 delete semantics; §15 P-set; §16 risks; §18 matrix | Read in full; claims consistent with code/PG |
| E-03 | `app/api/v1/teachers.py` | Router + `_TeacherAnchor`: provisioning (3 rows), delete (business only), update (anchor is_active), tenant probes | Re-read; matches Phase-0 §5/§6/§7 |
| E-04 | `app/models/teacher.py` + `app/models/user.py` | 9-col teachers (no tenant_id/version/is_active); 12-col users (sentinel, school_id FK, profile) | Re-verified |
| E-05 | Live PG (dev, read-only) | teachers 9 cols/0 rows; users 12/1; schools 14/1; identity_users status col; identity_credentials is_active; assignments revoked_at/valid_until | Re-probed |
| E-06 | Identity domain `app/domains/identity/entities/user.py` | UserStatus PENDING/ACTIVE/SUSPENDED/LOCKED/TERMINATED + transition map; `disable()` → SUSPENDED + credential deactivation + `UserDisabled` event | **NEW: full disable machinery verified** |
| E-07 | Identity app layer `app/application/identity/commands.py` + `handlers.py` | **`DeactivateUserCommand` + `DeactivateUserHandler` EXIST (application layer)** — `user.disable()`; `RevokeRoleCommand` + handler exist | **NEW** |
| E-08 | Identity API `app/api/v1/identity/users.py` + `roles.py` | users.py exposes create/get/activate (NO deactivate endpoint); roles.py exposes `/revoke` (role assignment revoke) | **NEW: disable NOT API-exposed; revoke IS exposed** |
| E-09 | Login gate `app/infrastructure/identity/authentication_service.py` | `_authenticate`: gates on credential.is_active + locked + `user.status != ACTIVE`; identity tables only; sentinel never consulted | Re-verified (Phase-0 §4) |
| E-10 | Seed `backend/scripts/seed_identity_roles.py` | teachers.view/create/update/delete: super_admin + School Admin; Teacher = view only; forward comment "deactivation replaces delete" with teachers.delete preserved | Re-verified |
| E-11 | Precedents `app/api/v1/classes.py`, `app/api/v1/students.py` | classes: DELETE un-routed → 405; lifecycle = PUT `is_active` boolean (ADR-039 §5); students: ACTIVE↔INACTIVE with deactivate guard (ADR-037 §5); no delete permission on either (pruned at release hardening) | **NEW: two certified deactivation precedents** |
| E-12 | ADR-027/028/038/039 + TECH-003/004 reports | Identity authority; additive-only §12; additive tenant_id backfill=school_id + version + ix; single-head; contract preservation | Cross-checked |
| E-13 | Migration history | teachers/users/schools byte-original (`ff5db1e83255`); identity tables (`b7e5c2a94d31`); BCMP-009…012 mirrors never applied to teachers; single head `b14c2d3e4f5a` | Re-verified |
| E-14 | Dependency graph | 0 FK consumers of teachers (lessons snapshot strings); teachers→users→schools FKs only; 5 model consumers | Re-verified (Phase-0 §9) |
| E-15 | Teacher tests | 5 anchor + 13 authz + seed tests; no lifecycle-policy tests | Re-verified (Phase-0 §12) |

**New evidence since Phase-0 (E-06/E-07/E-08/E-11):** the Identity mapping machinery is not merely *columns* — it is **application-layer commands with handlers** (disable → SUSPENDED + credentials deactivated + `UserDisabled` event; role revoke) — but the **disable path is not exposed at the API boundary** (users.py has no deactivate route), while **role revoke IS exposed** (`POST /identity/roles/{...}/revoke`). TERMINATED exists in the domain transition map but **no command reaches it**. Two certified BC precedents (classes ADR-039 R-1; students ADR-037 §5) use **DELETE→405 + boolean `is_active` deactivation with NO state machine and NO delete permission**.

---

## 2. INDEPENDENT FINDINGS

- **F-01 (architecture, verified):** every mapping ingredient needed by any RT-1…RT-3 outcome already exists in Identity (SUSPENDED disable command+handler+event; credential deactivation; role revoke command+endpoint; status transition map incl. TERMINATED). The gap is exposure (disable endpoint) and policy, not machinery.
- **F-02 (architecture, verified):** the certified BC pattern for termination in this program = **no DELETE surface** (classes 405; students no delete permission; finance zero delete surface; ADR-035/039 discipline) — termination expressed as boolean lifecycle via update. Teacher is the last BC with a routed DELETE + delete permission (preserved deliberately, seed comment).
- **F-03 (architecture, verified):** login is fully gated by Identity (status ACTIVE + credential active). Any mapping that sets SUSPENDED/TERMINATED or deactivates credentials **immediately** blocks authentication — the mapping is executable today.
- **F-04 (architecture, verified):** `users.is_active` (anchor) is read by NO authentication path — it is reporting-only today (Phase-0 R-03); Identity status is the only auth-relevant signal.
- **F-05 (evidence boundary):** none of the above establishes the *business policy* for Teacher termination — no business rule, requirement, or ratified decision states what a school means by "removing" a teacher. ADR-037/039 precedents were ratified FOR students/classes on their own evidence (E-2/E-10), not for Teacher.
- **F-06 (scope):** ADR-041 §19 defines 13 implementation acceptance criteria + §7 tenant target + §8 aggregate; non-goals (§18) explicitly exclude Universal Person/Scheduling/Workflow/teaching-advisor/infrastructure. Scope is implementation-ready except the lifecycle-dependent sub-parts (anchor treatment, reporting source, permission delta) which are explicitly delegated to RT-1…RT-7.

---

## 3. RT-1 — DELETE VS DEACTIVATION

**Question:** should Teacher termination be hard DELETE, soft deactivation, or another explicit lifecycle operation?

**Evidence:**
- Current behavior (verified): DELETE removes teacher + anchor rows; Identity untouched; principal stays ACTIVE with live Teacher perms (t004 smoke; E-03/E-05).
- Machinery (E-06/E-07/E-08): disable (SUSPENDED + credentials off) exists app-layer, not API-exposed; revoke exposed; TERMINATED domain-only.
- Precedent (E-11): classes/students = deactivation via update, no DELETE — **architecture precedent only, ratified for those BCs**.

**Classification: BOARD POLICY DECISION REQUIRED.** No repository artifact states Teacher termination policy. The precedent (E-11) and machinery (E-06) support feasibility of every option; they do not ratify the business choice.

**Architectural constraints that apply REGARDLESS of policy (ratified by this review):**
1. Identity status must never become inconsistent with the ratified business state (no silent partial mapping).
2. Any mapping must use the ratified Identity seams (disable/revoke/status) — no new ad-hoc identity state.
3. The API contract (2 paths/5 methods) changes only if the ratified policy requires it (ADR-041 §15).
4. No state machine beyond a single ratified lifecycle expression (boolean or ratified mapping) — ADR-041 §8/§12.

## 4. RT-2 — POST-DELETE AUTHENTICATION

**Question:** after Teacher business termination, may the Identity principal still authenticate?

**Evidence:**
- Today (verified): YES — principal ACTIVE, credentials valid, login gate passes (E-03/E-09; t004 smoke).
- Identity lifecycle conventions (E-06/E-09): authentication is controlled by status + credential state; SUSPENDED/TERMINATED or inactive credentials block login immediately.
- No Teacher-specific policy exists (no business rule; no ADR).

**Classification: BOARD POLICY DECISION REQUIRED.** Two self-consistent tuples exist and are both implementable: (deactivation → NO auth) and (hard-delete business rows → auth persists as today). The architecture does not prefer one; the choice is the Board's, and it MUST be made jointly with RT-1 (the mapping defines the outcome).

## 5. RT-3 — ROLE SURVIVAL

**Question:** does the Teacher role/membership survive Teacher termination?

**Evidence:**
- Today (verified): YES — assignment untouched (E-03); principal retains Teacher perms (view codes on Teacher role, E-10).
- Membership model (E-06/E-08/E-12): `identity_role_assignments` with `revoked_at`/`valid_until`; `RevokeRoleCommand` + `/revoke` endpoint exposed — membership end is fully implemented.
- No Teacher-specific policy exists.

**Classification: BOARD POLICY DECISION REQUIRED.** If RT-1 ratifies deactivation with revocation, the revoke seam is ready; if RT-1 ratifies principal survival, membership persistence is the status quo. The role question is the second axis of the RT-1 mapping — must be decided jointly with RT-1/RT-2 (the trio defines the complete termination tuple).

## 6. RT-4 — PROFILE OWNERSHIP

**Question:** where does Teacher profile data (first/last/phone/email/is_active reporting) ultimately belong?

**Evidence (field by field):**
- first_name/last_name/phone: live on legacy `users` anchor; **Identity models NO profile columns** (identity_users: email/username/status/audit only — E-05/E-12); no other carrier exists.
- email: dual-carried (anchor unique + identity_users unique) — Identity is authoritative for auth; the anchor copy is a legacy uniqueness mirror (Phase-0 R-02).
- school association: `users.school_id` FK → schools.id (tenant anchor, ADR-027) — Identity holds membership tenant_id separately (assignment).
- credential data: Identity only (E-09).
- Universal Person: **REJECTED** (BCMP-006; ADR-026 boundary — Identity references business roles by identifier only; no new abstraction authorized).

**Architecture sub-finding (CONFIRMED):** with Universal Person rejected and Identity modeling no profile, **Teacher BC is the only authorized carrier for Teacher profile fields** — moving profile columns to `teachers` (additive) is the sole architecture-available ownership outcome. Identity extension would require a NEW authorization (it is not currently a ratified carrier).

**Business-semantics sub-finding (BOARD POLICY DECISION REQUIRED):** whether the school-visible profile should remain on the anchor (status quo), move to `teachers` (additive mirror — the architecture-available option), or await a future Identity profile extension (new ADR) is a business/architecture-policy decision. This review records: the architecture CAN establish the only authorized carrier (Teacher BC); the business choice of WHEN/HOW (RT-4 final) remains the Board's.

**Classification: BOARD DECISION REQUIRED** (with the architecture sub-finding above recorded; anchor treatment follows).

## 7. RT-5 — REACTIVATION

**Question:** if terminated/deactivated, can a Teacher return — and what becomes active?

**Evidence:**
- Today: no deactivation exists; the only "reactivation" is PUT `is_active=true` on the anchor — a reporting-only flag with no identity effect (E-03/E-09; Phase-0 §7).
- Machinery: SUSPENDED→ACTIVE is a ratified transition; credentials can be re-activated; revoked assignment can be re-assigned or `valid_until` extended (E-06/E-07/E-08). Re-provisioning path (Create→Activate→AssignRole) exists and is idempotency-safe (dup gates).
- No repository precedent for a Teacher re-join policy.

**Classification: BOARD POLICY DECISION REQUIRED.** The axes (business row return / identity activation / role restoration / credential restoration) must be chosen explicitly; the machinery supports any combination. **No state machine is created by this review or by ADR-041** — reactivation semantics are a policy tuple (RT-5), not a design.

## 8. RT-6 — is_active REPORTING SOURCE

**Question:** what is authoritative for Teacher activity reporting?

**Evidence:**
- Today (verified): API reports `is_active` from the anchor (`users.is_active`); login reads Identity status/credentials only — **two disconnected signals; no single authoritative source exists** (E-03/E-09; Phase-0 R-03).
- Certified BC pattern: classes/students report `is_active` from THEIR OWN table (boolean lifecycle) — E-11.
- Identity status (SUSPENDED etc.) is auth-relevant but currently invisible to the Teacher API.

**Classification: BOARD DECISION REQUIRED — with recorded dependency: RT-6 depends on RT-1/RT-2/RT-3** (the reporting source can only be fixed once the termination mapping is decided: business `is_active` mirror vs derived from Identity status vs both-synchronized). No new status model is created; the review records the dependency, it does not resolve it.

## 9. RT-7 — PERMISSION DELTAS

**Evidence (current permissions, E-10):** teachers.view/create/update/delete — super_admin + School Admin; Teacher role = view only. Claim-based authz (TECH-003) is lifecycle-agnostic: it gates on codes in the claim snapshot, independent of how lifecycle is expressed.

**Architectural necessity (CONFIRMED): modernization itself (tenant_id/version/aggregate/layering) requires NO permission change.** No delta is technically required — recorded **NO CHANGE EVIDENCE-BASED**.

**Contingent business authorization policy (BOARD DECISION REQUIRED, dependent on RT-1):** if deactivation replaces delete, the certified pattern (classes/students/finance — zero delete surface) suggests retiring `teachers.delete` (the seed already carries the forward comment "deactivation replaces delete", with the code preserved only until deactivation exists). That retirement is a business authorization decision contingent on RT-1 — not an architectural necessity.

**Classification: CONFIRMED** (no architectural delta; no change evidence-based) **+ contingent delta = BOARD DECISION REQUIRED under RT-1** (recorded, not resolved).

## 10. RT-8 — MODERNIZATION SCOPE

**Evidence:** ADR-041 §6 boundary, §7 tenant target (additive tenant_id + version + tenant index, backfill from school_id-derived tenant), §8 single aggregate, §15 API compatibility, §16 migration strategy, §18 non-goals, §19 thirteen-item implementation contract. Scope explicitly bounded: teachers additive modernization; non-goals exclude Universal Person/Scheduling/Workflow/teaching-advisor/unrelated BCs/infrastructure.

**Classification: CONFIRMED — scope is sufficiently defined for implementation** (architecture deliverables §7/§8/§16/§19 are concrete and evidence-backed). **Recorded dependencies:** anchor treatment sub-scope follows RT-4; lifecycle behavior follows RT-1/RT-2/RT-3/RT-5; reporting follows RT-6; permission delta follows RT-7. The scope does NOT expand into any forbidden area (verified against §18).

## 11. RT-9 — ADDITIVE MIGRATION GUARD

**Independent verification:**
- ADR-028 §12 additive-only discipline (E-12) ✓
- ADR-038/039 precedent: additive tenant_id backfill=school_id + version + ix + single head (E-12) ✓
- teachers byte-original schema; no triggers/generated columns/exotic constraints; FKs only (E-05/E-13) ✓
- Backfill safety: tenant value unambiguous per row via `users.school_id` (certified join scope — E-03) ✓
- No destructive first migration; existing FKs preserved (teachers→users, users→schools) ✓
- Single Alembic head `b14c2d3e4f5a`; roundtrip (upgrade/verify/downgrade/verify) required at implementation (ADR-041 §16/§19.10) ✓

**Classification: CONFIRMED — architectural discipline, not a business-policy decision.** Unchanged from ADR-041; independently re-verified.

---

## 12. CROSS-CONSISTENCY REVIEW

| Pair | Test | Result |
|---|---|---|
| RT-1 ↔ RT-2 | Deactivation ⇒ SUSPENDED blocks login (E-09) → RT-2 = NO auth; hard-delete ⇒ status quo → RT-2 = auth persists. Both tuples self-consistent | **COHERENT** (tuple must be decided jointly) |
| RT-2 ↔ RT-3 | Auth-blocking (status/credentials) and membership are independent seams; revoke machinery exists regardless | **COHERENT** |
| RT-3 ↔ RT-5 | Role revoked (revoked_at) ⇒ reactivation = re-assign/extend valid_until (machinery exists); role kept ⇒ reactivation = status restore only | **COHERENT** |
| RT-4 ↔ RT-8 | Anchor treatment is a sub-scope of RT-8; RT-8 explicitly records the dependency on RT-4 | **COHERENT** (dependency recorded, not assumed) |
| RT-6 ↔ RT-1/2/3 | Reporting source fixed only after termination mapping; dependency recorded | **COHERENT** (dependency recorded) |
| RT-7 ↔ lifecycle | Delete-permission delta contingent on RT-1; no architectural necessity | **COHERENT** |
| RT-9 ↔ all | Additive schema (tenant_id/version) is orthogonal to runtime lifecycle mapping; compatible with every RT-1…RT-8 outcome | **COHERENT — no contradiction** |

**No contradictions found.** Two dependencies are explicit (RT-6→RT-1/2/3; RT-8→RT-4) and one contingency (RT-7→RT-1). None was resolved by assumption — each is recorded as a decision dependency.

---

## 13. DECISION MATRIX

| RT | Question | Evidence | Classification | Dependency |
|---|---|---|---|---|
| RT-1 | DELETE vs deactivation | E-03 (current hard delete), E-06/07/08 (disable/revoke/TERMINATED machinery), E-11 (classes/students precedent — precedent only, not Teacher policy) | **BOARD DECISION REQUIRED** | — |
| RT-2 | Post-delete authentication | E-09 (login gate), E-06 (disable blocks auth), t004 smoke (today YES) | **BOARD DECISION REQUIRED** | RT-1 (joint tuple) |
| RT-3 | Role survival | E-08 (revoke endpoint), E-10 (Teacher perms), E-06 (valid_until/revoked_at) | **BOARD DECISION REQUIRED** | RT-1/RT-2 (joint tuple) |
| RT-4 | Profile ownership | E-05 (Identity models no profile), ADR-026 (no Person), E-03 (anchor carries profile) | **BOARD DECISION REQUIRED** (architecture sub-finding: Teacher BC = only authorized carrier; Identity extension = new authorization) | RT-8 (anchor treatment) |
| RT-5 | Reactivation | E-06 (SUSPENDED→ACTIVE), E-08 (re-assign), E-07 (re-provision path) — machinery only | **BOARD DECISION REQUIRED** | RT-1/RT-2/RT-3 (tuple) |
| RT-6 | is_active reporting source | E-03/E-09 (two-flag divergence), E-11 (certified BC pattern = table-owned boolean) | **BOARD DECISION REQUIRED** | RT-1/RT-2/RT-3 |
| RT-7 | Permission deltas | E-10 (4 codes), TECH-003 (claim authz, lifecycle-agnostic) | **CONFIRMED** — no architectural delta, NO CHANGE evidence-based; contingent delete-code delta = BOARD DECISION REQUIRED under RT-1 | RT-1 (contingent) |
| RT-8 | Modernization scope | ADR-041 §6/§7/§8/§15/§16/§18/§19; E-04/E-13 (byte-original, additive-able) | **CONFIRMED** — scope defined; no expansion into forbidden areas | RT-4 (anchor sub-scope) |
| RT-9 | Additive migration guard | E-12 (ADR-028 §12, ADR-038/039), E-13 (single head), E-05 (backfill unambiguous) | **CONFIRMED** — architecture discipline | none |

**Exact classifications:** CONFIRMED ×3 (RT-7 architecture, RT-8, RT-9) · BOARD DECISION REQUIRED ×6 (RT-1…RT-6) · DEFERRED ×0 · NOT APPLICABLE ×0.

---

## 14. IMPLEMENTATION GATE

**ADR-041 is: RATIFIED WITH REMAINING POLICY ITEMS — implementation BLOCKED.**

- Architecture ratified: Option A (in-place modernization), tenant target, single aggregate, additive migration guard (RT-9), scope definition (RT-8), no architectural permission delta (RT-7) — all evidence-backed and consistent.
- Policy unresolved: RT-1…RT-6 (six Board decisions) — termination tuple (DELETE/deactivation × auth × role), profile ownership, reactivation, reporting source.
- **Critical:** Option A being architecturally preferred does NOT authorize implementation. RT-1…RT-6 remain policy decisions; implementation remains **NOT AUTHORIZED**.
- The review confirms the machinery exists to execute ANY ratified tuple (E-06/E-07/E-08) — the Board's ratification is the only missing input, plus (for the disable path) an API exposure decision for `DeactivateUserCommand` at implementation time (recorded as an implementation-scope item, NOT a policy invention).

---

## 15. FINAL VERDICT

```
ADR-041 — RT-1…RT-9 RATIFICATION REVIEW

Decision matrix:          CONFIRMED x3 (RT-7 architecture, RT-8 scope,
                          RT-9 additive guard)
                          BOARD DECISION REQUIRED x6 (RT-1..RT-6)
                          DEFERRED x0 · NOT APPLICABLE x0
Cross-consistency:        COHERENT — no contradictions; dependencies
                          recorded (RT-6 -> RT-1/2/3; RT-8 -> RT-4;
                          RT-7 -> RT-1)
Implementation gate:      RATIFIED WITH REMAINING POLICY ITEMS
                          (RT-1..RT-6 = Board policy decisions)
Implementation:           NOT AUTHORIZED
BCMP-013 Scheduling:      NOT AUTHORIZED
ADR-041 status:           APPROVED WITH RATIFICATION ITEMS (unchanged;
                          NOT FROZEN — 6 of 9 items unresolved)
ADR-040:                  FROZEN, untouched
Registers:                untouched (10.69.0)
HEAD:                     a7672b6 unchanged · commits 0 · code/tests/
                          schema/migrations/API/seed untouched
Sole artifact:            verification/ADR_041_RATIFICATION_REVIEW.md

✓ ADR-041 RATIFIED WITH REMAINING ITEMS
Implementation remains NOT AUTHORIZED.
```

**Exact Board decisions required before implementation eligibility (the RT-1…RT-6 tuple):**
1. **RT-1** — termination operation for Teacher (deactivation per certified BC pattern vs hard-delete status quo vs other explicit operation).
2. **RT-2** — post-termination authentication (each RT-1 outcome has an executable identity mapping — verified).
3. **RT-3** — Teacher role/membership survival (revoke seam verified exposed).
4. **RT-4** — profile ownership timing/manner (architecture: Teacher BC is the only authorized carrier today; Identity extension requires a new authorization).
5. **RT-5** — reactivation axes (business/status/role/credential — machinery verified for all).
6. **RT-6** — authoritative is_active reporting source (single source after RT-1…RT-3).

This review NEVER claims implementation authorization. A separate Board act must ratify RT-1…RT-6 and issue the explicit implementation authorization.
