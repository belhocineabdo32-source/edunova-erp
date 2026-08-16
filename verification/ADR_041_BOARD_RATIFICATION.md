# ADR-041 — BOARD RATIFICATION DECISION: RT-1…RT-6

## Architecture Review Board — Formal Policy Decision — Governance Act (2026-08-11)

- **Baseline:** HEAD `a7672b66fc85657e89cc757c9b51be06ec5cfc1b` (unchanged); PROJECT_STATUS 10.69.0 (unchanged by this act)
- **Subject:** ADR-041 Teacher Domain Modernization Strategy — APPROVED WITH RATIFICATION ITEMS; IARB ratification review (`verification/ADR_041_RATIFICATION_REVIEW.md`) classified RT-1…RT-6 **BOARD DECISION REQUIRED**, RT-7/RT-8 **CONFIRMED**, RT-9 **CONFIRMED**
- **Mode:** governance only — no code/tests/schema/migrations/API/seed/Constitution changes, no commits; ADR-040 untouched; registers untouched (10.69.0 — FROZEN-state register finalization is a separate governance act)
- **Source of truth:** ADR-041 · TEACHER_BCMP_PHASE0_DISCOVERY.md · ADR_041_RATIFICATION_REVIEW.md · TECH-004 audit/implementation/certification · ADR-027/028 · existing Identity lifecycle machinery (re-verified) · certified BC lifecycle precedents (classes ADR-039 R-1; students ADR-037 §5)
- **Rule:** no policy invented from general architectural assumptions — every decision cites repository evidence; architecture evidence and business policy remain distinct.

---

## EVIDENCE BASIS (re-verified, cited as E-IDs from the ratification review)

| E-ID | Evidence |
|---|---|
| E-03 | Teacher router/anchor: current DELETE = hard-delete teacher+anchor, identity untouched; PUT updates anchor `is_active` |
| E-06 | Identity domain: UserStatus PENDING/ACTIVE/SUSPENDED/LOCKED/TERMINATED; ratified transitions incl. ACTIVE→SUSPENDED and SUSPENDED→ACTIVE; `disable()` → SUSPENDED + credential deactivation + `UserDisabled` event; `User.activate()`; `Credential.activate()`/`deactivate()` symmetric |
| E-07 | Identity app layer: `DeactivateUserCommand` + `DeactivateUserHandler` exist (application-layer, wired); `ActivateUserCommand` handler exists |
| E-08 | Identity API: `ActivateUserCommand`/role `/revoke` exposed; disable path not API-exposed (internal invocation possible — Teacher router already injects identity handlers) |
| E-09 | Login gate: blocks unless `user.status == ACTIVE` AND credential active AND not locked; identity tables only |
| E-10 | Seed: teachers.view/create/update/delete (super_admin + School Admin; Teacher = view only); forward comment **"deactivation replaces delete"** — `teachers.delete` preserved only until deactivation exists |
| E-11 | Certified precedents: classes (ADR-039 R-1) DELETE un-routed → 405, lifecycle = PUT `is_active` boolean; students (ADR-037 §5) ACTIVE↔INACTIVE; both zero delete permission |
| E-13 | Migration history: teachers/users/schools byte-original; single head `b14c2d3e4f5a` |
| R-01 | Phase-0 §6/R-16: verified defect — hard DELETE leaves orphan ACTIVE principal with live Teacher permissions |
| R-02/R-03 | Phase-0 §16: dual unique email mirror; two-flag `is_active` divergence (anchor flag reporting-only) |
| P-5 | Phase-0 §15: lessons snapshot strings preserve history regardless of Teacher row deletion — history is not at risk |

---

## DECISION 1 — RT-1: TEACHER TERMINATION OPERATION

**Decision: B. DEACTIVATION** — Teacher termination is a deactivation (business `is_active` → false via the update path); **no hard DELETE of business rows**; the DELETE surface is retired per the certified pattern (un-routed → 405) as the ratified-policy-required API change (ADR-041 §15).

- **Evidence basis:** E-11 (the program's certified termination pattern is uniformly deactivation: classes 405 + boolean; students ACTIVE↔INACTIVE; finance zero delete surface); E-10 (the governing seed artifact carries "deactivation replaces delete" — `teachers.delete` was deliberately preserved only until deactivation exists; that condition is now met); R-01 (hard delete is the defect source — orphan ACTIVE principal); P-5 (history is preserved by lessons snapshot strings regardless — deactivation does not lose history).
- **Policy rationale:** a school's "remove teacher" action is an operational staff-lifecycle change, not data destruction; the certified platform convention is termination-with-history; deactivation is reversible (consistent with RT-5) and closes R-01.
- **Implementation consequence:** PUT `is_active=false` becomes the termination operation (mapped to Identity per RT-2); DELETE un-routed → 405 (classes precedent); `teachers.delete` permission retired (completes the RT-7 contingency — seed comment); no row deletion anywhere in the termination path.
- **Dependency:** RT-2, RT-3, RT-5, RT-6, RT-7 (contingency now resolved).

## DECISION 2 — RT-2: IDENTITY AUTHENTICATION AFTER TERMINATION

**Decision: B. SUSPENDED** — on Teacher deactivation, the Identity principal transitions ACTIVE → SUSPENDED via the existing `DeactivateUserCommand` machinery (status SUSPENDED + credentials deactivated + `UserDisabled` event).

- **Evidence basis:** E-06/E-07 (the disable machinery exists, is application-layer-wired, and emits the certified event; SUSPENDED→ACTIVE is a ratified transition); E-09 (login is gated on status ACTIVE + credential active — SUSPENDED blocks authentication immediately and completely); TERMINATED is terminal and unreachable by any command today (choosing it would require new machinery and preclude same-record reactivation).
- **Policy rationale:** closes R-01 with zero ambiguity (no orphan with live permissions — the status gate precedes any authorization); preserves the principal record (audit continuity, email uniqueness); reversible by design (consistent with RT-5).
- **Implementation consequence:** the termination operation atomically invokes the business update + the disable path (the Teacher router already injects identity handlers — E-08 precedent; `DeactivateUserHandler` injection or Identity API exposure is an implementation-scope wiring decision, not new policy).
- **Dependency:** RT-1 (trigger), RT-5 (reverse), RT-6.

## DECISION 3 — RT-3: TEACHER ROLE / MEMBERSHIP

**Decision: A. PRESERVE** — the Teacher role/membership survives deactivation. It is **inert while SUSPENDED** (no authentication → no claim snapshot → no permission exercise) and returns automatically on reactivation.

- **Evidence basis:** E-09 (the authentication gate precedes authorization — a SUSPENDED principal cannot reach any permission); E-10 (Teacher role carries view-only codes — least privilege even if reachable); E-06/E-08 (revoke machinery exists but is not required).
- **Policy rationale:** preservation has zero security exposure because the status gate precedes permissions; revocation would force re-assignment on every return (RT-5) with no security gain and higher operational error surface; preservation is the only choice consistent with same-record reactivation (RT-3 ↔ RT-5 coherence).
- **Implementation consequence:** no revoke call in the termination path; reactivation = status restore only (membership never left — no re-assignment needed); `identity_role_assignments` untouched by the Teacher lifecycle.
- **Dependency:** RT-2 (status is the gate), RT-5.

## DECISION 4 — RT-4: PROFILE OWNERSHIP

**Decision: A. Teacher BC owns the business/profile representation** (employee fields + profile fields first/last/phone/email + `is_active`) as the authoritative carrier on the `teachers` table (additive). Identity remains authoritative for **authentication identity** (email/username/status/credentials/roles/membership — ADR-027). The legacy `users` row is retained as **IDENTITY/LEGACY ANCHOR** (identity FK + tenant path + legacy mirrors) during the transition; anchor retirement/replacement is evaluated at implementation under the RT-8 sub-scope (ADR-041 §6 — no anchor deletion in the first implementation step).

- **Evidence basis:** ratification review §6 architecture sub-finding (Universal Person rejected — BCMP-006/ADR-026; Identity models no profile columns — E-05; Teacher BC is the only authorized carrier); Phase-0 §8 field table (first/last/phone/is_active have no identity carrier); ADR-026 boundary (Identity never becomes personnel/CRM).
- **Policy rationale:** business profile is business data owned by the business context; Identity stays identity (ADR-026); the anchor is a transition artifact, retained until the additive replacement is proven safe — contract preservation (TECH-004) is never broken mid-flight.
- **Implementation consequence:** additive profile columns on `teachers` (or aggregate mapping) + response mapping re-pointed to the Teacher BC carrier; anchor copies remain as legacy mirrors during the transition (R-02 dual-unique email risk mitigated by Identity authority — email uniqueness remains Identity's); no `users` schema change; no anchor deletion in step one.
- **Dependency:** RT-8 (anchor sub-scope), RT-6.

## DECISION 5 — RT-5: REACTIVATION

**Decision: Reactivation is ALLOWED, SAME-RECORD** (no re-provisioning). Explicit axes:

| Axis | Behavior |
|---|---|
| Allowed? | YES — a deactivated Teacher may return (SUSPENDED→ACTIVE is a ratified transition; school staff leave/return is a normal operation) |
| Business row | Same record: `is_active` → true; no new row, no new employee_code |
| Identity status | SUSPENDED → ACTIVE via the existing activation path |
| Credentials | Same credential restored active (`Credential.activate()` — symmetric seam verified E-06); no forced password reset (no evidence of a reset-on-return policy; the same operator action that deactivated restores) |
| Teacher role | Preserved (RT-3) — no re-assignment; perms return automatically once ACTIVE |
| Same-record vs re-provisioning | **SAME-RECORD**; Create→Activate→AssignRole remains the path for NEW teachers only |

- **Evidence basis:** E-06 (SUSPENDED→ACTIVE ratified; `User.activate()`; `Credential.activate()`/`deactivate()` symmetric); E-03 (PUT already carries `is_active` — the trigger surface exists); E-07 (activation handler wired; router injection precedent).
- **Policy rationale:** deactivation was ratified as reversible (RT-1/RT-2); same-record reactivation preserves audit continuity, email uniqueness, and employee_code identity; re-provisioning would fragment history for zero benefit.
- **Implementation consequence:** PUT `is_active=true` atomically restores business flag + Identity status + credential; single operation, single writer; no state machine beyond the ratified boolean + the two Identity transitions (SUSPENDED→ACTIVE is domain-ratified).
- **Dependency:** RT-1/RT-2/RT-3 (the tuple), RT-6.

## DECISION 6 — RT-6: is_active REPORTING SOURCE

**Decision: the authoritative reporting source is the Teacher BC `is_active` boolean on the `teachers` table** (certified BC pattern — table-owned boolean). Identity status is **not** a reporting source; it is the authentication gate, mapped from the same operation. **Single-writer rule:** the termination/reactivation operations are the single writers of both the business boolean and the Identity mapping (atomic mapping — no divergence window). The legacy anchor flag (`users.is_active`) is **retired from reporting** (no longer read by the Teacher API).

- **Evidence basis:** E-11 (certified pattern: classes/students report table-owned boolean); R-03 (two-flag divergence verified — anchor flag is reporting-only today, login reads identity only); RT-1/RT-2/RT-5 mapping (one operation drives both states).
- **Policy rationale:** one operation, one business truth, one identity gate — closes R-03 by construction; the atomic single-writer rule makes divergence impossible, not merely unlikely.
- **Implementation consequence:** `TeacherResponse.is_active` reads `teachers.is_active`; the same PUT operation writes the business boolean AND invokes the Identity transition; `users.is_active` ceases to be consulted for reporting (retired from the response mapping); no new status model.
- **Dependency:** RT-1/RT-2/RT-3, RT-4.

---

## CROSS-CONSISTENCY VERIFICATION

| Pair | Test | Result |
|---|---|---|
| RT-1 ↔ RT-2 | Deactivation (business false) → SUSPENDED: one operation, two mapped states; login blocked (E-09); R-01 closed | **CONSISTENT** |
| RT-2 ↔ RT-3 | SUSPENDED principal + preserved role = inert membership (status gate precedes authorization — E-09); no reachable perms | **CONSISTENT** |
| RT-3 ↔ RT-5 | Preserved role + same-record reactivation = perms return automatically on SUSPENDED→ACTIVE; no re-assignment; no contradiction with revoke machinery (unused by design) | **CONSISTENT** |
| RT-4 ↔ RT-8 | Teacher BC owns profile → anchor profile columns become legacy mirrors; RT-8 anchor sub-scope (retirement evaluation at implementation) recorded, not assumed; no anchor deletion in step one | **CONSISTENT** (dependency recorded) |
| RT-6 ↔ RT-1/2/3 | Reporting = business boolean (operation truth); identity status = mapped gate; single-writer rule aligns all three | **CONSISTENT** |

**No contradictions found.** The six decisions form one coherent tuple: **termination = business deactivation ↔ SUSPENDED ↔ inert preserved role; return = same-record reactivation ↔ ACTIVE ↔ automatic role restore; reporting = business boolean; identity = gate.**

---

## IMPLEMENTATION GATE

**ADR-041 is now FULLY RATIFIED → FROZEN.**

- RT-1…RT-6: **explicitly decided by this Board act** (above), mutually consistent.
- RT-7: CONFIRMED (ratification review) + contingency resolved — `teachers.delete` retired at implementation (RT-1 consequence, seed comment honored).
- RT-8: CONFIRMED (scope defined; anchor sub-scope = implementation evaluation under RT-4).
- RT-9: CONFIRMED (additive migration guard).
- **Implementation: ELIGIBLE FOR A SEPARATE AUTHORIZATION — NOT AUTHORIZED BY THIS ACT.**
- BCMP-013 Scheduling: **NOT AUTHORIZED**.

---

## GOVERNANCE INTEGRITY

| Check | Result |
|---|---|
| HEAD | `a7672b6` — unchanged |
| Commits | 0 |
| Code/tests/schema/migrations/API/seed | untouched |
| ADR-040 (FROZEN) | untouched |
| Constitution | untouched |
| Registers | untouched (10.69.0 — FROZEN-state register finalization is a separate governance act; POST-BCMP-014 precedent: decision records land in registers only at an authorized register act) |
| ADR-041 | Status cell + Precedes cell updated to FROZEN; §22 closing appended; original decision text preserved verbatim |
| Sole new artifact | `verification/ADR_041_BOARD_RATIFICATION.md` |

---

# FINAL VERDICT

```
ADR-041 — BOARD RATIFICATION DECISION: RT-1…RT-6

RT-1  Teacher termination operation   = DEACTIVATION (B)          — DECIDED
RT-2  Identity after termination      = SUSPENDED (B)             — DECIDED
RT-3  Teacher role/membership         = PRESERVE, inert (A)       — DECIDED
RT-4  Profile ownership               = Teacher BC (A); anchor    — DECIDED
                                       retained as IDENTITY/LEGACY
                                       ANCHOR during transition
RT-5  Reactivation                    = ALLOWED, SAME-RECORD      — DECIDED
                                       (business + status ACTIVE +
                                       credential restore; role
                                       preserved; no re-provision)
RT-6  is_active reporting source      = Teacher BC boolean;       — DECIDED
                                       identity status = gate;
                                       single-writer operations

Cross-consistency:   CONSISTENT — no contradictions
ADR-041 status:      FULLY RATIFIED → FROZEN
Implementation:      ELIGIBLE FOR SEPARATE AUTHORIZATION
                     (NOT AUTHORIZED by this act)
BCMP-013 Scheduling: NOT AUTHORIZED
Registers:           untouched (10.69.0)

✓ ADR-041 FULLY RATIFIED — FROZEN
Implementation Authorization eligible as a separate Board act.
```
