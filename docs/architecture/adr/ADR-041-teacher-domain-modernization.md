# ADR-041 — Teacher Domain Modernization Strategy

| | |
|---|---|
| **Status** | **APPROVED → FROZEN — 2026-08-11** (drafted PROPOSED; APPROVED WITH RATIFICATION ITEMS 2026-08-11; **RT-1…RT-9 pending ARB ratification** — none confirmed except the evidence-backed architecture discipline RT-9; ARB ratification review to follow as a separate read-only governance act; **IARB ratification review 2026-08-11** — `verification/ADR_041_RATIFICATION_REVIEW.md` — RT-7/RT-8/RT-9 CONFIRMED, RT-1…RT-6 BOARD DECISION REQUIRED; **RT-1…RT-6 CONFIRMED by the Board ratification decision 2026-08-11** — `verification/ADR_041_BOARD_RATIFICATION.md`; ARB decision recorded in §22) |
| **Date** | 2026-08-11 |
| **Governing** | BCMP Constitution v1.0 (FROZEN) — §12 chain (Decision Matrix → ADR → ARB); POST-BCMP-014 ROADMAP DISCOVERY (`verification/POST_BCMP014_ROADMAP_DISCOVERY.md` — selected **TEACHER BC PHASE-0 DISCOVERY** as the next planning milestone, the named successor in the POST-RELEASE decision); ADR-027 (Identity owns authentication/credentials/principal status/roles/tenant membership; Tenancy = School 1:1); ADR-028 §9/§12 (tenant-scoped repos, additive-only schema; Option-D surface exhaustion); ADR-026 (Identity BC boundary — Identity never owns business role concepts); TECH-004 audit/implementation/certification (R-02/INFO-03 — DELETE semantics contract preservation, future deactivation requires an ADR); ADR-038/ADR-039 (in-place additive modernization precedents, the last two Option-D surfaces); ADR-037 (reference implementation pattern) |
| **Sequence** | ADR-040 → ADR-041 (16 → **17 APPROVED**) |
| **Precedes** | Teacher BC modernization implementation — **ELIGIBLE for a separate authorization decision since 2026-08-11; NOT AUTHORIZED** (RT-1…RT-6 CONFIRMED by the Board ratification decision; separate Board implementation authorization still required) |
| **Type** | Domain Modernization (A-additive: live tables + additive columns; no new tables — Option A per Phase-0) |

**Mode: GOVERNANCE ONLY.** This document contains no code, no schema
changes, no migrations, no tests, no API changes, no seed changes, no
CI/deployment changes, no commits. Every decision is justified by the
authoritative Phase-0 input — `verification/TEACHER_BCMP_PHASE0_DISCOVERY.md`
(20 sections; live PG catalog probes; router/anchor/model/migration/
test/seed reads; TECH-004 reports; Identity auth service trace) — plus
ADR-027/028/026, ADR-038/039, TECH-004 Phase-1 audit + implementation +
certification reports, TECH-003 integration, and the live repository
and PostgreSQL. Unsupported points are explicitly marked
**UNKNOWN / BOARD DECISION REQUIRED** and collected as ratification
items RT-1…RT-9. Nothing is fabricated.

---

## 1. Context

Teacher currently consists of (all verified, Phase-0 §1/§2/§9):

- **Legacy `teachers` ORM row** (9 columns: id, user_id FK→users.id
  unique, employee_code unique, specialization, qualification,
  hire_date, salary, created_at, updated_at) — **no tenant_id, no
  version, no is_active**, byte-original from the initial schema
  (`ff5db1e83255`); the ADR-028 tenant/version mirror applied to every
  other legacy table in BCMP-009…012 was never applied to teachers.
- **Legacy `users` anchor row** (12 columns; school_id FK→schools.id
  NOT NULL; profile fields first_name/last_name/email/phone;
  `password_hash` satisfied by the non-verifiable sentinel
  `LEGACY_AUTH_DISABLED_HASH` — **nothing authenticates against it**).
- **Tenant relationship** via `users.school_id` join (certified
  TECH-004 behavior; cross-tenant 403/403/403; list isolated; create
  binds school_id=tenant_id from the `ICurrentUser.tenant_id` claim).
- **Router-scoped `_TeacherAnchor`** (file-scoped class in
  `app/api/v1/teachers.py` — TECH-004 retirement replacement; contract
  preserved exactly).
- **No Teacher aggregate, no domain layer, no application layer.**
- **Identity authoritative** for credentials/status/roles/tenant
  membership (login reads `identity_users`/`identity_credentials`/
  status gate only — Phase-0 §4 verified; Identity models
  PENDING/ACTIVE/SUSPENDED/LOCKED/TERMINATED + `deleted_at`/
  `revoked_at`/`valid_until` lifecycle machinery).
- **Lessons** retain historical snapshot strings (`teacher_id`/
  `teacher_name`) and do **not** FK Teacher (by design — history
  survives teacher deletion; 0 FK consumers of `teachers`; dev rows:
  teachers 0 / users 1 / schools 1 / lessons 0).

## 2. Problem

The Teacher business row is still a legacy table and the tenant
boundary is join-derived through `users.school_id`, while Identity
already owns authentication and lifecycle status.

The current DELETE behavior creates an inconsistent state (verified
live by the t004 PG smoke, Phase-0 §6):

```
DELETE /teachers/{id}
  → teachers row        : DELETED (hard)
  → legacy users row    : DELETED (hard)
  → Identity principal  : SURVIVES — ACTIVE
  → Teacher role        : SURVIVES — usable (live permissions)
  → credentials         : SURVIVES — valid (principal still logs in)
```

The business termination performs **no Identity transition**: the
principal remains ACTIVE with live Teacher permissions after the
business record is gone (R-01; TECH-004 R-02/INFO-03). This ADR does
not prescribe the final policy — it ratifies the architecture and the
mapping requirement (§9/§10).

## 3. Decision Drivers

1. **Identity authority** — Identity owns authentication, credentials,
   principal status, roles, tenant membership, authorization claims
   (ADR-027; verified).
2. **Tenant-by-construction** — every certified BC is tenant-scoped by
   construction; teachers is the last table without it (ADR-028 §9).
3. **Aggregate ownership** — Teacher needs a single business boundary
   with invariants (certified BC pattern).
4. **Version/concurrency safety** — ConflictError-guarded writes are
   the certified standard (ADR-028 §12).
5. **API backward compatibility** — the TECH-004-certified contract
   (2 paths / 5 methods) is preserved.
6. **Minimal additive migration** — ADR-028 §12 additive-only
   discipline; 5× precedent (BCMP-009…012).
7. **No unnecessary BC redesign** — Option D (new BC/schema) rejected.
8. **Lifecycle clarity** — Teacher lifecycle and Identity lifecycle
   must have an explicit mapping before implementation.
9. **Certified regression preservation** — 2,478-test baseline, OpenAPI
   89/118, single Alembic head.
10. **Reversibility** — additive changes are reversible; destructive
    changes are not.

## 4. Options

| Option | Phase-0 score | Summary |
|---|---|---|
| **A — In-place Teacher modernization** | **41** | Additive tenant/version/domain layer on the existing tables + anchor; contract preserved; 5× precedent |
| **B — Preserve current Teacher boundary** | **34** | R-01 orphan-principal gap remains open indefinitely |
| **C — Re-anchor Teacher around Identity/Person** | **32** | Drop legacy users row; Identity sole carrier; `person_id` column exists but is unused — profile ownership unresolved; higher API re-mapping complexity |
| **D — Separate Teacher BC redesign** | **30** | Greenfield schema + data migration; contradicts additive discipline and TECH-004 contract preservation; no evidence of benefit |

**D is rejected:** (a) additive discipline is ratified architecture
(ADR-028 §12 — all 12 BCMP modernizations were additive on live
tables); (b) TECH-004 ratified contract preservation ("preserve
exactly"); (c) Phase-0 evidence shows 0 FK consumers and 0 live rows —
there is no data or coupling pressure that a redesign would fix; (d) a
greenfield rewrite would re-raise tenant/version/event questions that
already have frozen answers. The Phase-0 ranking (A 41 / B 34 / C 32 /
D 30) is retained unchanged — no new evidence emerged to alter it.

## 5. Decision

**OPTION A — IN-PLACE TEACHER MODERNIZATION** is recommended and
ratified as the architecture direction.

**This ADR does NOT authorize implementation.** The recommendation is
conditional on ratification items RT-1…RT-9 (§20). Only after Board
ratification may an explicit IMPLEMENTATION AUTHORIZATION be issued.

## 6. Boundary

**Teacher BC owns:**
- Teacher business representation (employee_code, specialization,
  qualification, hire_date, salary) — already on `teachers`.
- Teacher profile representation (first/last/phone/email/is_active
  reporting) — **ownership pending RT-4** (currently carried by the
  legacy anchor row; Identity does not model them).
- Teacher lifecycle as determined by Board policy (RT-1/RT-5).
- Teacher-specific business invariants (employee_code uniqueness;
  tenant scoping; 1:1 user anchor while the anchor exists).

**Identity owns:**
- authentication, credentials, principal status, roles, tenant
  membership, authorization claims (ADR-027 — unchanged, verified
  authoritative).

**Legacy `users` row is treated as IDENTITY/LEGACY ANCHOR** until
implementation proves a safe retirement/replacement path (RT-4/RT-8).
This ADR does not delete or re-point the anchor.

## 7. Tenant

Target architecture candidate (ratified direction, not implemented):

- **`teachers.tenant_id` additive field** — tenant-by-construction
  mirror per ADR-028 §9/§12 (5× precedent: students, subjects,
  academic_years, classes, finance).
- **`teachers.version`** additive with safe default (certified
  ConflictError pattern).
- **Appropriate tenant index** (`ix_teachers_tenant_id` per precedent).
- **Backfill source:** existing school_id-derived tenant
  (`users.school_id` — the certified join scope) — the tenant value is
  already unambiguous per row.
- **School identity anchor semantics preserved** — `users.school_id`
  FK → `schools.id` stays; schools.id remains the tenant anchor
  (ADR-027 Tenancy = School).

No migration is created here.

## 8. Aggregate

A **single Teacher aggregate** is recommended (certified BC pattern:
aggregate root + invariants + version guard). No invented
sub-aggregates. **No state machine** is authorized unless the Board
ratifies lifecycle requirements (RT-1/RT-5). Profile-fields ownership
(RT-4) determines whether the aggregate carries profile data or
references it.

## 9. Lifecycle / DELETE

**RT-1 / P-1 — DELETE vs deactivation.** This ADR does NOT select the
final business policy. Architectural constraints (evidence-backed):

- Current DELETE behavior is known and certified (hard-delete of
  teacher + anchor; identity untouched — Phase-0 §6).
- Identity status must not become inconsistent: any future mapping
  must keep business lifecycle and Identity lifecycle coherent.
- Teacher lifecycle and Identity lifecycle must have an **explicit
  mapping before implementation** (no implicit coupling).

## 10. Identity Mapping

**RT-2 / P-2 — post-delete authentication**: may a deleted Teacher
authenticate? (Today: YES — verified live.)

**RT-3 / P-3 — Teacher role survival**: does the Teacher role survive
termination? (Today: YES — assignment untouched; Identity has
`revoked_at`/`valid_until` to end membership.)

The ADR distinguishes **Teacher business lifecycle** (business rows +
reporting) from **Identity principal lifecycle** (status, credentials,
membership). They are NOT assumed identical — the mapping is the
Board's decision (RT-1…RT-3). Identity machinery available for mapping
(verified): UserStatus TERMINATED/SUSPENDED/LOCKED + transition map,
`identity_users.deleted_at/deleted_by`, credential `is_active`/
`locked_until`, assignment `revoked_at/valid_until`.

## 11. Profile Ownership

**RT-4 / P-7 — Teacher BC vs Identity ownership of profile fields.**
Phase-0 evidence (§8): Identity models NO profile fields (first/last/
phone/is_active have no identity carrier); the anchor row carries them
purely as the business FK anchor; no FK consumers of teachers; API
compatibility requires only the response mapping seam. Two viable
placements exist (Teacher BC carries profile vs Identity extension) —
**Board decision required**. No Person abstraction is fabricated;
**Universal Person remains rejected/not authorized** (BCMP-006;
ADR-026 boundary — Identity references business roles by identifier
only) unless new evidence changes the roadmap.

## 12. Reactivation

**RT-5 / P-8 — reactivation semantics.** The ADR explicitly
distinguishes: Teacher reactivation (business rows), Identity
activation (status), role restoration (assignment), credential
restoration (credential lifecycle) — each is a separate axis and the
Board decides which the re-join path exercises. **No state machine is
authorized by this ADR alone.**

## 13. Reporting

**RT-6 — authoritative source for `is_active`/reporting.** Verified
divergence (Phase-0 §7/§16 R-03): the API reports `is_active` from the
anchor row (`users.is_active`) while Identity independently holds
status — and no authentication path reads the anchor flag. Constraint:
a single authoritative source for reporting once lifecycle is ratified;
**no new state model is added without Board ratification** (RT-1/RT-5).

## 14. RBAC

Current Teacher permissions (verified in `seed_identity_roles.py`;
canonical 94 matrix; Phase-0 §11):

| Code | super_admin | School Admin | Teacher role |
|---|---|---|---|
| teachers.view | YES | YES | YES |
| teachers.create | YES | YES | — |
| teachers.update | YES | YES | — |
| teachers.delete | YES | YES | — |

- **RT-7 — permission deltas** (UNKNOWN / BOARD DECISION REQUIRED):
  if deactivation replaces delete (RT-1), a candidate delta exists
  (e.g., deactivation via `teachers.update` vs a new code, delete
  retired) — the seed already carries the forward comment
  "deactivation replaces delete" with delete retained. Any change is
  **explicit and implementation-scoped**; no seed modification in this
  phase. Claim-based authz (TECH-003) needs no structural change for
  any option.

## 15. API Compatibility

Target: **preserve the TECH-004-certified API contract** (2 paths /
5 methods: POST/GET/GET{id}/PUT/DELETE on `/teachers/`,
`/teachers/{teacher_id}`) unless a ratified business-policy decision
(RT-1…RT-3) makes a change unavoidable.

- **Do NOT expose tenant_id/version** unless separately justified.
- Maintain: tenant isolation (403 cross-tenant / 404 parity),
  duplicate behavior (409 email/employee-code), authorization
  behavior (401/403), response shape (profile from the anchor or its
  ratified replacement — RT-4).
- No API code changes in this phase.

## 16. Migration Strategy

Architecture candidate only (NOT created):

- **Additive migration** (ADR-028 §12 discipline).
- `tenant_id` backfilled from the existing school_id-derived tenant.
- `version` with a safe default (certified pattern).
- Appropriate tenant index.
- **No destructive drop in the first migration.**
- **Preserve existing FK relationships** (`teachers.user_id` →
  `users.id`; `users.school_id` → `schools.id`).
- **Single Alembic head** (currently `b14c2d3e4f5a`).
- Migration **roundtrip independently verified during implementation**
  (upgrade/verify/downgrade/verify on throwaway PG — certified
  precedent, 5×).

## 17. Events

Whether Teacher modernization requires lifecycle events depends on the
ratified lifecycle policy (RT-1…RT-3/RT-5). No events are invented
here. If lifecycle policy remains unresolved, **event semantics =
BOARD DECISION REQUIRED** (deferred to the ratification/implementation
authorization act). Any future events follow the certified v1 catalog
conventions (tenant-aware, post-commit).

## 18. Non-Goals

Explicitly excluded from this ADR and from any Teacher BCMP cycle
derived from it:

- **Scheduling** (BCMP-013 — NOT AUTHORIZED; reservation intact).
- **Workflow** island (dormant; no owner; retained inert).
- **Finance ledger / double-entry / cash management / payment
  gateway** (ADR-040 §17 rejected; separate ADR if ever evidenced).
- **Universal Person redesign** (rejected BCMP-006; ADR-026 boundary).
- **Unrelated BC modernization** (all 12 BCMPs certified).
- **Teacher-advisor capability** (TECH-002 deferred non-BC note).
- **Arbitrary API redesign** (contract preserved — §15).
- **Infrastructure redesign** (platform: 0 BLOCKING/0 REQUIRED).

## 19. Implementation Contract

Implementation-time acceptance criteria (defined now, NOT executed):

1. **Aggregate invariants** — single Teacher aggregate; employee_code
   uniqueness; 1:1 anchor relationship while the anchor exists (RT-4).
2. **Tenant isolation** — tenant-by-construction; 403 cross-tenant /
   404 parity preserved; list isolation; create binds tenant from
   `ICurrentUser` only.
3. **Version conflict handling** — ConflictError on stale writes
   (certified pattern).
4. **Provisioning parity** — exactly 1 Identity principal + anchor
   treatment per ratified scope (RT-4/RT-8) + 1 Teacher row per POST;
   no duplicate Identity rows.
5. **Duplicate protection** — 409 email (Identity gate) + 409
   employee-code preserved.
6. **Identity mapping** — per RT-1…RT-3 ratification: DELETE executes
   the ratified Identity transition (or the ratified no-op).
7. **Lifecycle semantics** — per RT-1/RT-5/RT-6: no state machine
   beyond Board-ratified behavior; reporting from the single ratified
   source.
8. **RBAC parity** — per RT-7: permissions preserved or the ratified
   delta applied; claim-based authz unchanged.
9. **API compatibility** — 2 paths / 5 methods contract preserved;
   response shape per RT-4; no tenant_id/version exposure.
10. **Migration roundtrip** — additive; single head; upgrade/verify/
    downgrade/verify on throwaway PG; dev DB untouched until runbook
    act.
11. **PostgreSQL smoke** — live PG smoke on scratch (certified
    precedent).
12. **Full regression** — complete pytest suite green (2,478 baseline +
    new); ruff/mypy/compileall/mappers; OpenAPI measured.
13. **Independent certification** — ICB read-only review (BCMP-014R/
    TECH-004R precedent).

Implementation may begin only after all required ratification items
(RT-1…RT-9) are resolved AND a separate implementation authorization
is issued.

## 20. Board Ratification Matrix

| Item | Question | Evidence | Proposed architectural constraint | Board status |
|---|---|---|---|---|
| **RT-1** | DELETE vs deactivation | Phase-0 §6/§15 P-1: current = hard delete business rows, identity untouched (R-01); Identity has TERMINATED/SUSPENDED/deleted_at/revoked_at machinery | DELETE must map to a ratified Identity transition; no inconsistent state; no new state machine without ratification | **UNKNOWN / BOARD DECISION REQUIRED** |
| **RT-2** | Post-delete authentication (may a deleted Teacher authenticate?) | Phase-0 §15 P-2: today YES (verified live — t004 smoke) | Ratified answer binds the identity mapping in RT-1; no gap between business termination and authz state | **UNKNOWN / BOARD DECISION REQUIRED** |
| **RT-3** | Teacher role survival after termination | Phase-0 §15 P-3: today YES (assignment untouched); Identity has revoked_at/valid_until | Role end must be explicit (revoke vs keep) if termination ratified | **UNKNOWN / BOARD DECISION REQUIRED** |
| **RT-4** | Profile ownership (Teacher BC vs Identity) | Phase-0 §8/§11: Identity models no profile; anchor is profile carrier + FK anchor; 0 FK consumers; API seam only | Single owner for first/last/phone/email/is_active reporting; anchor treatment follows; no Person abstraction | **UNKNOWN / BOARD DECISION REQUIRED** |
| **RT-5** | Reactivation semantics | Phase-0 §15 P-8: today is_active flag on anchor is reporting-only; identity status untouched | Re-join path axes (business/status/role/credential) chosen explicitly; no implicit machine | **UNKNOWN / BOARD DECISION REQUIRED** |
| **RT-6** | Authoritative source for is_active/reporting | Phase-0 §16 R-03: two-flag divergence verified (login never reads users.is_active) | Single reporting source after lifecycle ratification; no new state model | **UNKNOWN / BOARD DECISION REQUIRED** |
| **RT-7** | Permission deltas | Phase-0 §11/§14: 4 codes today; seed forward-comment "deactivation replaces delete" | Any delta explicit + implementation-scoped; RBAC architecture unchanged | **UNKNOWN / BOARD DECISION REQUIRED** |
| **RT-8** | Modernization scope | Phase-0 §13/§16: teachers byte-original; anchor treatment open; lessons snapshot strings frozen | Scope = teachers additive modernization; anchor retirement/replacement only if RT-4 evidence supports | **UNKNOWN / BOARD DECISION REQUIRED** |
| **RT-9** | Additive migration guard | Phase-0 §13: byte-original schema, no blocking constraints; ADR-028 §12 additive-only; ADR-038/039 precedent; 5× BCMP-009…012 | Additive-only, single head, no destructive drops, roundtrip-verified, dev DB untouched | **CONFIRMED** (architecture discipline — evidence-backed; not a business policy) |

## 21. Final Decision

```
ADR-041 — Teacher Domain Modernization Strategy

STATUS      = APPROVED WITH RATIFICATION ITEMS
Architecture= OPTION A — IN-PLACE TEACHER MODERNIZATION
Implementation= NOT AUTHORIZED
Scheduling  = BCMP-013 NOT AUTHORIZED
Next step   = BOARD RATIFICATION OF RT-1…RT-9
              (read-only ARB ratification review — ADR_041_RATIFICATION
              precedent: verification/ADR_040_RATIFICATION_REVIEW.md)

Only after RT-1…RT-9 resolution may an explicit IMPLEMENTATION
AUTHORIZATION be issued (Constitution §12).
```


---

## 22. Board Ratification Closing — RT-1…RT-6 CONFIRMED (2026-08-11)

**Original decision text above is preserved verbatim.** This section records the
ratification closing per the IARB ratification review
(`verification/ADR_041_RATIFICATION_REVIEW.md` — RT-7/RT-8/RT-9 CONFIRMED;
RT-1…RT-6 classified BOARD DECISION REQUIRED) and the Board ratification
decision (`verification/ADR_041_BOARD_RATIFICATION.md` — formal policy
decisions, evidence-cited, cross-consistency verified, no contradictions).

| Item | Ratified decision | Status |
|---|---|---|
| RT-1 | Teacher termination = **DEACTIVATION** (business `is_active` → false via update; no hard DELETE; DELETE surface retired → 405 per certified pattern) | **CONFIRMED** |
| RT-2 | Identity on termination = **SUSPENDED** via existing `DeactivateUserCommand` machinery (status + credential deactivation + `UserDisabled` event; login gate blocks immediately) | **CONFIRMED** |
| RT-3 | Teacher role/membership **PRESERVED** (inert while SUSPENDED — status gate precedes authorization; returns automatically on reactivation) | **CONFIRMED** |
| RT-4 | **Teacher BC owns business/profile representation** (additive carrier on `teachers`); Identity authoritative for authentication identity; legacy `users` row = **IDENTITY/LEGACY ANCHOR retained** during transition (retirement evaluated at implementation, RT-8 sub-scope); no anchor deletion in step one | **CONFIRMED** |
| RT-5 | Reactivation = **ALLOWED, SAME-RECORD** (business `is_active` + status ACTIVE + credential restored; role preserved; no re-provisioning; no forced password reset) | **CONFIRMED** |
| RT-6 | Authoritative reporting source = **Teacher BC `is_active` boolean**; Identity status = authentication gate; single-writer operations (atomic mapping); `users.is_active` retired from reporting | **CONFIRMED** |
| RT-7 | No architectural permission delta; **`teachers.delete` retired at implementation** (RT-1 consequence — seed forward comment "deactivation replaces delete" honored) | **CONFIRMED** |
| RT-8 | Scope confirmed (teachers additive modernization; anchor sub-scope follows RT-4) | **CONFIRMED** |
| RT-9 | Additive migration guard (ADR-028 §12; ADR-038/039 precedent; single head; roundtrip-verified) | **CONFIRMED** |

**ADR-041 is FULLY RATIFIED → FROZEN.** Implementation is **ELIGIBLE for a
separate Board authorization — NOT AUTHORIZED** by this ADR or by the
ratification acts. BCMP-013 Scheduling remains **NOT AUTHORIZED**. Register
finalization of the FROZEN state is a separate governance act.
