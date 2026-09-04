# EDUNOVA ERP — ENGINEERING AUTHORIZATION — ACT-12 BULK ATOMIC ATTENDANCE SAVE

**Date:** 2026-08-24 · **Class:** ENGINEERING AUTHORIZATION (not a product ruling)
**Gate discharged:** `EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` implementation order item 12 — "ACT-01 + engineering authorization"
**Scope:** One additive endpoint shape in a ratified context (ADR-032). No business rule, no vocabulary, no actor change, no schema change.

---

## 1. Why an authorization is needed at all

ACT-12 adds an **endpoint shape** to a context that is already ratified (ADR-032, BCMP-005). The master plan records that as advisable to authorize because a new route in a certified bounded context is the natural place for an unratified rule to enter unnoticed. The authorization exists to state, on the record, what this act does **not** decide.

It is an engineering authorization, not a product ruling: no NOT_DECIDED item is resolved, and no owner involvement is required. The plan classifies ACT-12 as READY with **no owner decision** (spec item 5: "**None.** A-6 records the current per-student loop as MISSING functionality, honestly disclosed. Atomicity is a data-integrity property, not a business rule.").

## 2. What is authorized

A **bulk record endpoint** that accepts the attendance roster for **one learning session** and commits it in a **single unit of work**, placed beside the existing per-record route in `backend/app/api/v1/attendance.py`. The existing `POST /attendance` route stays, unchanged, for compatibility.

| Property | Authorized value |
|---|---|
| Anchor | The **session**, taken from the route path — attendance stays anchored to sessions (A-2, ADR-032). The batch cannot span sessions. |
| Permission | `attendance.record` — the **same** gate as the single-record route. No new permission code. |
| Actor model | Unchanged. Reception/Admission records; **Teacher is refused with 403** (A-1, ATTENDANCE_ACTOR_GOVERNANCE_DECISION). |
| Invariants | Exactly the five already enforced by `_AttendanceRecordValidator` (ADR-032 §4.4), applied to **every** entry, with the same code→status mapping (404 / 409 / 422 / 400). |
| Atomicity | All-or-nothing. A failure anywhere in the roster leaves **zero** rows written. |
| Writer | Unchanged. The DDD attendance repositories remain the single writer of the attendance-owned tables. |

## 3. What this act explicitly does NOT introduce

This is the operative half of the authorization.

- **No attendance correction, under any name.** A-3 records corrections as *rejected vocabulary*, OUT_OF_SCOPE under ADR-032. The bulk route therefore **must not** overwrite an already-recorded value. An entry whose `(enrollment, session)` pair already has a record is a **CONFLICT (409)**, exactly as the single-record route treats it — and, because the batch is atomic, the whole batch is refused. A bulk route that silently updated an existing row would implement correction under another name; that is the specific failure this authorization forbids.
- **No new state, transition or lifecycle.** `AttendanceRecord` has no lifecycle (ADR-032 §5). Nothing here adds one.
- **No threshold, no justified-absence handling, no aggregate.** A-5 is NOT_DECIDED and sits in the `POLICY_UNDEFINED` register. The route returns the records it wrote and nothing derived from them.
- **No change to who may record.** No permission code is added, removed or re-gated.
- **No schema or migration change.** No column, no index, no table. The existing `uq_attendance_per_enrollment_session` constraint keeps its dual-enforcement role.
- **No new status vocabulary.** The four statuses already accepted by the single-record route are the only ones accepted.

## 4. Why this introduces no business rule

Atomicity is a property of *how* a write is committed, not of *what* the write means. Every entry in a batch is accepted or refused by the same predicates that already govern the single-record route, in the same order, with the same status codes. The set of rosters the system will accept is therefore **unchanged**; only the number of partially-written outcomes changes — from "possible" to "impossible".

The honest disclosure that A-6 records ("current save is a per-student loop") describes a defect in delivery, not a decision about the product. Removing it takes nothing away from the owner's remaining choices.

## 5. Residual risk, and how it is contained

| Risk | Containment |
|---|---|
| The bulk route becomes an edit path (A-3 violation) | Duplicate `(enrollment, session)` is a 409 for the whole batch. Pinned by a re-save test asserting nothing changed. |
| Non-atomic behaviour behind a bulk-shaped route — worse than the honest loop | Pinned by a mid-roster failure test asserting **zero** rows written. |
| The batch is used to record for another tenant | The repositories stay tenant-scoped (ID-008A F4). Pinned by a tenant-isolation test. |
| Teacher gains a recording path through the new shape | Same `attendance.record` gate. Pinned by a Teacher-403 test. |

## 6. Authorization

**ACT-12 IS AUTHORIZED TO PROCEED** within the scope of §2 and the prohibitions of §3.

Any deviation — in particular, any behaviour that updates an already-recorded attendance value, any new permission code, any derived figure, or any non-atomic commit path — is **outside this authorization** and requires a fresh one.

```
CLASS                        = ENGINEERING AUTHORIZATION
OWNER DECISION REQUIRED      = NONE
NOT_DECIDED ITEMS RESOLVED   = NONE
BUSINESS RULES INTRODUCED    = NONE
VOCABULARY INTRODUCED        = NONE
PERMISSION CODES INTRODUCED  = NONE
SCHEMA / MIGRATION CHANGE    = NONE
ACTOR MODEL CHANGE           = NONE
EXISTING ROUTES REMOVED      = NONE
AUTHORIZED                   = YES
```
