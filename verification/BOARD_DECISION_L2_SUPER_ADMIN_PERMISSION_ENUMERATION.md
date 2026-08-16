# EDUNOVA ERP — BOARD DECISION — L-2 SUPER_ADMIN PERMISSION ENUMERATION REMEDIATION

**Mode:** GOVERNANCE / DECISION ONLY — no implementation, no code changes, no database changes, no migration, no release, no tag, no version change.
**Date:** 2026-08-14
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · ADR-043 ARB-RATIFIED · Frontend Pilot MVP SIGNED OFF · J1–J4 PASS · Teaching v2/TEACH-002/ADR-042 frozen

---

## 1. Context Recap

L-2 (recorded NON-BLOCKING at pilot sign-off): super_admin's canonical permission enumeration (informational role list returned by `/users/me`) does not include `groups.view`, `teaching.view`, `attendance.view`, `enrollments.view`. The permission-aware frontend navigation — which correctly renders only backend-reported permissions — therefore hides Groups, Lessons, Attendance, and enrollment-dependent navigation for super_admin, even though the backend's server-side authorization (BR-AUTHZ-07 bypass) remains authoritative and intact for super_admin.

## 2. Governance Analysis (15-point evaluation)

| # | Dimension | Finding |
|---|---|---|
| 1 | **Business value** | Positive, narrow: the super_admin pilot experience becomes complete (all 5 nav items) without any behavior change for other roles. The pilot's principal persona regains the screens it can already use at the API level. |
| 2 | **Scope containment** | Fully bounded: one seed spec list (`scripts/seed_identity_roles.py` `BASELINE_ROLES["super_admin"]`) + the existing convergent reconciliation (`_reconcile_permissions`, idempotent, data rows only). |
| 3 | **Security impact** | None. Server-side authorization is authoritative and unchanged; super_admin already bypasses every policy. The enumeration only becomes *accurate* — it grants nothing new. |
| 4 | **Authorization impact** | None. Check-time semantics (policies.py `is_super_admin` bypass) untouched; the change is in the informational enumeration only. |
| 5 | **Tenant-isolation impact** | None. Permission enumeration is tenant-independent; server-side tenant resolution and scoped repositories unchanged. |
| 6 | **API impact** | None to API surface/contract. `/users/me` already returns the permissions array; its contents for super_admin become complete. |
| 7 | **Database/migration impact** | **No migration, no schema change.** The 4 codes are existing `PermissionCode` values already used by the School Admin (and partially Teacher) role specs. The seed's convergent reconcile adds `identity_role_permissions` rows for super_admin — data rows on an existing table. (Implementation step: re-run the existing seed against the target environment.) |
| 8 | **Regression risk** | Low. The seed is convergent/idempotent and already prunes obsolete codes via the same mechanism (BCMP-015 precedent). Targeted identity seed tests + the full backend suite (2,542) are the required gate. |
| 9 | **Testing requirements** | (a) Targeted tests: super_admin canonical spec contains the 4 codes; reconciliation adds them without touching role attributes or pruning legitimate codes. (b) Full backend suite stays 2,542 green (or + new tests). (c) Live verification: `/users/me` for a super_admin reports all 4 codes; frontend nav renders all 5 items (browser check). |
| 10 | **Compatibility with ADR-043** | Fully compatible. ADR-043 mandates the frontend render backend-reported permissions — the frontend already does; the correction makes the backend's report complete for super_admin. No frontend change needed. |
| 11 | **Compatibility with Pilot Sign-off** | Compatible. The sign-off recorded L-2 as non-blocking and required separate Board authorization for remediation — this decision provides it, without reopening any sign-off criterion. |
| 12 | **Compatibility with v2.0.0 freeze** | Compatible. No release, tag, or version change; v2.0.0 remains `f0793947`. The change lives in an uncommitted seed script working-tree state (post-v2.0.0 development), as with all pilot work. |
| 13 | **Compatibility with Teaching v2 / TEACH-002 / ADR-042** | Compatible. Nothing in the teaching event contract, TEACH-002, or ADR-042 is touched. |
| 14 | **New BCMP created?** | **No.** This is an identity/authorization-seed consistency correction, not a new business capability or bounded context. |
| 15 | **Bounded remediation vs new capability** | **Bounded remediation.** Exactly 4 existing permission codes added to one existing role's canonical enumeration; zero new definitions, roles, semantics, or capabilities. |

## 3. Formal Decision Matrix

| Criterion | Evaluation | Verdict |
|---|---|---|
| Change surface = super_admin canonical enumeration only | YES (one list in one seed spec) | PASS |
| No new permission code | YES (all 4 codes pre-exist; used by School Admin/Teacher specs) | PASS |
| No new role / role semantics change | YES (`is_system=True` super_admin unchanged) | PASS |
| No new business capability / BCMP | YES | PASS |
| No domain contract change | YES | PASS |
| No tenant-isolation change | YES | PASS |
| No JWT semantics change | YES | PASS |
| No authorization-semantics change (bypass intact) | YES (BR-AUTHZ-07 untouched) | PASS |
| No frontend permission-logic change | YES | PASS |
| No School Admin account creation / manual permission edits | YES | PASS |
| No unrelated role modification | YES (reconciliation is per-role; others untouched) | PASS |
| No Teaching v2 / TEACH-002 / ADR-042 change | YES | PASS |
| No Reports / Scheduling / Workflow / Finance / Assessment / GroupPriceSet / C8 / Finance v1.2 / teaching-advisor / Universal Person / BCMP-016 | YES | PASS |
| No migration / schema change (unless unexpectedly required → STOP) | YES (data rows only; STOP condition recorded) | PASS |
| v2.0.0 / release / tag unchanged | YES | PASS |

**Matrix result: 15/15 PASS.**

## 4. Board Decision

# BOARD DECISION = OPTION A / PASS — AUTHORIZE BOUNDED L-2 REMEDIATION

Subject to the following explicit constraints (CONDITIONAL constraints hardening the PASS):

- **C1** — Modify ONLY the `super_admin` canonical `permissions` list in `scripts/seed_identity_roles.py`, adding exactly: `groups.view`, `teaching.view`, `attendance.view`, `enrollments.view`.
- **C2** — Effectuate via the existing convergent seed reconciliation (idempotent; data rows on the existing `identity_role_permissions` table). No manual DB permission edits; no new School Admin account.
- **C3** — Zero changes to permission definitions, role semantics, authorization architecture, domain contracts, tenant isolation, JWT semantics, frontend permission logic, or database schema.
- **C4** — Verification gate: targeted seed tests + full backend suite green + live `/users/me` evidence for super_admin showing all 4 codes + browser nav showing all 5 items.
- **C5** — STOP CONDITION: if implementation discovers that a migration, schema change, domain-model change, new permission definition, role-semantics change, authorization-architecture change, API-contract change, new capability, or new BCMP is required — STOP immediately and return to Board governance. Nothing beyond the canonical super_admin permission enumeration may be changed.

## 5. Next Act (stated separately — NOT performed in this act)

**"Bounded L-2 implementation + tests"** — implement C1–C2 under constraints C3–C5, execute the C4 verification gate, and record evidence. No release, no tag, no version change.

## 6. Final State (this act)

| Item | State |
|---|---|
| BOARD DECISION | **OPTION A / PASS** (15/15 matrix; conditions C1–C5) |
| L-2 IMPLEMENTATION | **NOT PERFORMED** (next act: "Bounded L-2 implementation + tests") |
| FRONTEND | **UNCHANGED** |
| BACKEND | **UNCHANGED** |
| DATABASE | **UNCHANGED** |
| ADR-043 | **ARB-RATIFIED** |
| FRONTEND PILOT | **SIGNED OFF** |
| RELEASE / TAG / v2.0.0 | **UNCHANGED** (`f0793947`) |
| TEACHING v2 | **FROZEN** |

**STOP.** Decision recorded; implementation proceeds only in the separately stated next act.
