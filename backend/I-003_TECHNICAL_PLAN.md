# I-003 ATTENDANCE → ENROLLMENT
# INTEGRATION TECHNICAL PLAN

**Date:** 2026-09-14
**Status:** PLAN — REVISION 1 — FOR ARCHITECTURE REVIEW
**Scope:** Attendance → Enrollment cross-BC fact propagation and entitlement consequence

---

## 1. EXECUTIVE SUMMARY

I-003 establishes the Attendance → Enrollment integration, completing the
second cross-BC fact propagation path in the EduNova ERP. Attendance emits
authoritative attendance facts; Enrollment interprets them and applies the
entitlement consequence (consumed_lessons increment/decrement).

The integration follows the I-002 architectural pattern exactly:

    Attendance COMMIT (state + outbox)
        → OutboxProcessor
        → CrossBCEventRouter
        → AttendanceFactConsumer (own Enrollment transaction)
        → InboxProcessor (idempotency)
        → AttendanceConsequence (per-record state tracking)
        → LessonEntitlement reconciliation

**Key revision from initial plan:** A single global version counter on
LessonEntitlement is insufficient for per-attendance-record stale-fact
rejection. The revised design introduces `AttendanceConsequence` — an
Enrollment-owned entity that tracks the processing state for each
individual attendance record. This enables correct multi-session,
multi-correction, out-of-order fact handling without cross-BC queries.

No distributed transaction. No synchronous cross-BC call. No cross-BC
repository access. Business consequence belongs to Enrollment.

---

## 2. REPOSITORY BASELINE

### 2.1 Attendance Domain (verified)

```
app/domains/attendance/
    entities/
        attendance_record.py    — AttendanceRecord aggregate
                                  Fields: id, tenant_id, enrollment_id,
                                  session_id, status, notes, recorded_at
                                  Emits: AttendanceRecorded on create()
                                  Optimistic concurrency: _version (from DB)
        learning_session.py     — LearningSession aggregate
                                  Fields: id, tenant_id, group_id, starts_at,
                                  duration_minutes, room, lesson, homework, notes
    events/
        attendance_recorded.py  — AttendanceRecorded(DomainEvent)
                                  Fields: attendance_id, tenant_id, enrollment_id,
                                  session_id, status, recorded_at, recorded_by
    value_objects/
        attendance_status.py    — AttendanceStatus(PRESENT, LATE, ABSENT, EXCUSED)
    repositories/
        attendance_record_repository.py — ABC: add, update, remove, list_by_tenant,
                                          list_by_enrollment, get_by_enrollment_session
```

**Verified persistence:**
- Table: `attendance_records` with `version INTEGER NOT NULL`
- Unique constraint: `(enrollment_id, session_id)` — one record per pair
- Optimistic concurrency: `UPDATE ... WHERE version = base_version`
  raises `ConflictError` on mismatch
- Mapper restores `_version` and `_base_version` from DB row

### 2.2 Enrollment Domain (I-002, verified)

```
app/domains/enrollment/
    entities/
        lesson_entitlement.py   — LessonEntitlement aggregate
                                  Fields: id, enrollment_id, total_lessons,
                                  consumed_lessons (=0), created_at, updated_at
                                  Optimistic concurrency: _version (from DB)
                                  Unique constraint: (enrollment_id)
    repositories/
        lesson_entitlement_repository.py — ABC: add, get_by_id,
                                           get_by_enrollment_id, update,
                                           list_by_enrollment
```

**Verified persistence:**
- Table: `lesson_entitlements` with `version INTEGER NOT NULL DEFAULT 1`
- Unique constraint: `(enrollment_id)` — one entitlement per enrollment
- Optimistic concurrency: `UPDATE ... WHERE version = _version`
  raises `ConflictError` on mismatch
- `consumed_lessons` defaults to 0; no consumption logic exists yet

### 2.3 Infrastructure (I-001/I-002, verified)

```
app/infrastructure/messaging/
    cross_bc_event_router.py    — register(event_type, factory),
                                  has_consumer(event_type),
                                  route(entry, session_factory)
                                  Opens new session per consumer invocation.
                                  Commits on success, rolls back on failure.
    cross_bc_wiring.py          — configure_cross_bc_router()
                                  Currently registers: PaymentRecorded
    outbox_processor.py         — process_batch(): polls PENDING entries,
                                  routes via router if consumer exists,
                                  marks PUBLISHED on success,
                                  marks FAILED on failure
    outbox_event_publisher.py   — publish(): creates OutboxEntry from DomainEvent,
                                  adds to outbox repository (same transaction)
    inbox_processor.py          — process_atomically(): checks is_duplicate(event_id),
                                  calls business_handler, records processed
                                  Corrections are NOT duplicates (different event_id)

app/domains/shared/
    domain_event.py             — DomainEvent: event_id(UUID), occurred_at,
                                  aggregate_id, aggregate_type, event_version(int=1),
                                  correlation_id, causation_id
    outbox/outbox_entry.py      — OutboxEntry: status=PENDING→PUBLISHED|FAILED
                                  from_domain_event() serializes event to payload
```

### 2.4 Outbox Lifecycle (verified against actual code)

**Status transitions (actual):**

```
PENDING → PUBLISHED   (on successful route/publish + mark_published)
PENDING → FAILED      (on exception + mark_failed, retry_count++)
```

**Critical finding:** `get_pending()` only returns `status == PENDING`.
FAILED entries are NOT automatically retried. They require manual recovery
or a separate requeue process. The InboxProcessor guarantees that reprocessing
a FAILED entry is safe (idempotent by event_id).

**Producer transaction flow (verified):**
1. Handler creates business state + emits domain events
2. DomainEventDispatcher writes events to OutboxEventPublisher (same tx)
3. UoW.commit() — business state + outbox entries atomically committed

**Consumer transaction flow (verified):**
1. OutboxProcessor polls PENDING entries
2. CrossBCEventRouter.route() opens NEW session via session_factory
3. Consumer factory creates consumer with its own repositories
4. InboxProcessor.process_atomically() → business_handler → record_processed
5. Session.commit() — entitlement + inbox atomically committed
6. OutboxProcessor marks entry PUBLISHED in producer session

**On consumer failure (verified):**
1. CrossBCEventRouter catches exception → session.rollback()
2. Exception propagates to OutboxProcessor
3. OutboxProcessor marks entry as FAILED (NOT PENDING)
4. Entry requires manual recovery or requeue

---

## 3. GOVERNANCE INPUTS

| # | Decision | Source | Status |
|---|----------|--------|--------|
| G-1 | Enrollment BC owns Lesson Entitlement | ADR-046 RATIFIED | DECIDED |
| G-2 | Attendance BC owns attendance truth | ADR-032 | DECIDED |
| G-3 | Finance BC owns monetary/financial truth | ADR-035 | DECIDED |
| G-4 | Attendance MUST NOT directly mutate Lesson Entitlement | ADR-046 §12 | DECIDED |
| G-5 | Enrollment interprets attendance facts | ADR-046/SD-015 | DECIDED |
| G-6 | PRESENT→consumes, LATE→consumes, EXCUSED→preserves, ABSENT→does not consume | SD-015 approved | DECIDED |
| G-7 | SD-017 (unjustified ABSENT policy) remains OPEN | Explicit constraint | OPEN |
| G-8 | Corrections = reconciliation of authoritative state | Governance §8 | DECIDED |
| G-9 | I-002 pattern: Outbox → Router → Consumer (own tx) | I-002 ratified | DECIDED |
| G-10 | No distributed transaction | Architecture constraint | DECIDED |
| G-11 | No synchronous consumer invocation from producer | Architecture constraint | DECIDED |
| G-12 | No cross-BC repository access | Architecture constraint | DECIDED |
| G-13 | Consumer-side consequence belongs to consumer BC | Architecture constraint | DECIDED |
| G-14 | Durable facts, retry, replay, failure recovery required | Architecture constraint | DECIDED |
| G-15 | Contract envelopes preserve identity, scope, source, type, version, time, state | I-002 precedent | DECIDED |
| G-16 | Event versioning follows existing DomainEvent convention | Governance §16 | DECIDED |

**Finance ownership note:** The previous plan cited "ADR-045" for Finance
ownership. ADR-045 governs the Document Engine. Finance BC ownership is
governed by ADR-035. The correct reference is ADR-035.

---

## 4. APPROVED BUSINESS CONTRACT

### 4.1 Normal Attendance (initial record)

| Attendance Status | State Category | Entitlement Consequence |
|-------------------|---------------|------------------------|
| PRESENT | CONSUMING | consumed_lessons += 1 |
| LATE | CONSUMING | consumed_lessons += 1 |
| EXCUSED | NON-CONSUMING | no change |
| ABSENT | NON-CONSUMING | no change |

### 4.2 Attendance Correction (state reconciliation)

The corrected authoritative state supersedes the previous state.
The consumer determines the consequence by comparing:

    previously applied authoritative state
        +
    newly received authoritative attendance state
        ↓
    reconcile entitlement consequence

| Transition | From Category | To Category | Consequence |
|------------|--------------|-------------|-------------|
| PRESENT → EXCUSED | CONSUMING | NON-CONSUMING | consumed_lessons -= 1 |
| EXCUSED → PRESENT | NON-CONSUMING | CONSUMING | consumed_lessons += 1 |
| PRESENT → ABSENT | CONSUMING | NON-CONSUMING | consumed_lessons -= 1 |
| ABSENT → PRESENT | NON-CONSUMING | CONSUMING | consumed_lessons += 1 |
| LATE → EXCUSED | CONSUMING | NON-CONSUMING | consumed_lessons -= 1 |
| EXCUSED → LATE | NON-CONSUMING | CONSUMING | consumed_lessons += 1 |
| LATE → ABSENT | CONSUMING | NON-CONSUMING | consumed_lessons -= 1 |
| ABSENT → LATE | NON-CONSUMING | CONSUMING | consumed_lessons += 1 |
| PRESENT → LATE | CONSUMING | CONSUMING | no change |
| LATE → PRESENT | CONSUMING | CONSUMING | no change |
| EXCUSED → ABSENT | NON-CONSUMING | NON-CONSUMING | no change |
| ABSENT → EXCUSED | NON-CONSUMING | NON-CONSUMING | no change |

This is a technical consequence model derived from the approved business
semantics (G-6). Not a new business policy.

### 4.3 SD-017 Clarification

I-003 implements the already-approved consequence that ABSENT does not
consume entitlement (G-6).

I-003 does NOT define the unresolved business policy for unjustified
absence (SD-017). No additional entitlement freezing, blocking,
expiration, or penalty behavior is inferred from SD-017.

---

## 5. BC OWNERSHIP MATRIX

| Concept | Owner BC | Notes |
|---------|----------|-------|
| Attendance record (state, status, truth) | Attendance | ADR-032, authoritative |
| Attendance fact (event, contract) | Attendance | Producer-side |
| Learning session (schedule) | Attendance | Scheduling row |
| LessonEntitlement (lifecycle, balance) | Enrollment | ADR-046 |
| consumed_lessons (balance) | Enrollment | Derived from attendance facts |
| AttendanceConsequence (per-record state) | Enrollment | NEW — consumer-side state tracking |
| Entitlement consequence interpretation | Enrollment | Consumer-side |
| Idempotency (inbox) | Enrollment | Consumer-side |
| Outbox (durable fact) | Attendance | Producer-side |

---

## 6. ATTENDANCE FACT MODEL

### 6.1 Event Type

**AttendanceRecorded** — the same event type used for initial records.
Corrections emit a NEW AttendanceRecorded event with a DIFFERENT event_id.
This follows the InboxProcessor design: "Corrections are NOT duplicates."

### 6.2 Event Fields

```python
@dataclass(frozen=True, kw_only=True)
class AttendanceRecorded(DomainEvent):
    attendance_id: str
    tenant_id: str
    enrollment_id: str
    session_id: str
    status: str                # current (corrected) status
    previous_status: str | None  # null = initial record; set on correction
    recorded_at: str
    recorded_by: str | None = None
    version: int = 1           # attendance record revision (producer-side)
```

### 6.3 Why previous_status Is Included

The consumer tracks `last_applied_status` per attendance record in
`AttendanceConsequence`. The `previous_status` field makes the event
self-describing and serves as a secondary validation that the consumer's
stored state matches the producer's expected state. If there is a
mismatch, the event is stale.

The primary staleness check is `event.version > consequence.last_version`.
The `previous_status` provides an additional consistency check and
improves debuggability.

### 6.4 Fact Semantics

The event communicates: "The authoritative attendance state for
(enrollment_id, session_id) is now STATUS, at revision VERSION."

The Enrollment consumer interprets this fact and reconciles the
entitlement consequence using its own per-record state.

---

## 7. VERSION MODEL

Three distinct version concepts exist. They MUST NOT be conflated.

### 7.1 DomainEvent.event_version

| Aspect | Value |
|--------|-------|
| Meaning | Event CONTRACT / SCHEMA version |
| Scope | Per event type (AttendanceRecorded v1) |
| Persisted in | outbox_entries.event_version, inbox_processed_facts |
| Value for I-003 | Always 1 (AttendanceRecorded v1) |
| Incremented when | Event schema changes (new fields, breaking changes) |

### 7.2 AttendanceRecord.version (producer-side revision)

| Aspect | Value |
|--------|-------|
| Meaning | Producer aggregate STATE revision |
| Scope | Per attendance record (enrollment_id, session_id) |
| Persisted in | attendance_records.version (DB column) |
| Value for I-003 | Starts at 1, increments on each correction |
| Incremented when | AttendanceRecord.update_status() is called |
| Used for | Stale-fact rejection in consumer |

### 7.3 LessonEntitlement.version (Enrollment-side optimistic concurrency)

| Aspect | Value |
|--------|-------|
| Meaning | Enrollment aggregate OPTIMISTIC CONCURRENCY token |
| Scope | Per LessonEntitlement (enrollment_id) |
| Persisted in | lesson_entitlements.version (DB column) |
| Value for I-003 | Starts at 1, incremented on each update |
| Incremented when | consumed_lessons changes |
| Used for | Conflict detection on concurrent entitlement updates |

### 7.4 Separation Requirement

- `event_version` is NOT the attendance record revision
- `AttendanceRecord.version` is NOT the LessonEntitlement version
- Each version serves a different purpose and lives in a different BC
- The consumer uses `AttendanceRecord.version` (from event payload) to
  reject stale facts, but does NOT write to the Attendance BC
- The consumer uses `LessonEntitlement.version` (from DB) for optimistic
  concurrency on entitlement updates

---

## 8. RECONCILIATION STATE MODEL

### 8.1 Problem

A single global `last_consumed_version` on LessonEntitlement cannot handle:

    Enrollment E1:
        Session S1: Attendance v1 → PRESENT → consume
        Session S2: Attendance v1 → PRESENT → must ALSO consume

A single `last_consumed_version = 1` would incorrectly reject the
second event (same version number, different attendance record).

### 8.2 Solution: AttendanceConsequence

An Enrollment-owned entity that tracks the processing state for each
individual attendance record. This entity lives ENTIRELY within the
Enrollment BC. It does NOT query the Attendance repository.

```python
@dataclass(kw_only=True)
class AttendanceConsequence(Entity[AttendanceConsequenceId]):
    """Per-attendance-record reconciliation state (Enrollment-owned).

    Tracks what the Enrollment BC has applied for each individual
    attendance record. Enables:
    - Per-record stale-fact rejection (version check)
    - State-transition-based consequence computation
    - Multi-session independence
    - Out-of-order fact handling

    This entity does NOT query the Attendance BC. It relies entirely
    on the event payload and its own persisted state.
    """

    attendance_id: str       # identity of the attendance record
    enrollment_id: str       # FK correlation (same as LessonEntitlement)
    session_id: str          # FK correlation (from event)
    last_applied_status: str # last status applied by consumer
    last_version: int        # last attendance revision processed
```

### 8.3 Persistence

New table in the Enrollment BC:

```sql
CREATE TABLE attendance_consequences (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    attendance_id VARCHAR(36) NOT NULL,
    enrollment_id VARCHAR(36) NOT NULL,
    session_id VARCHAR(36) NOT NULL,
    last_applied_status VARCHAR(20) NOT NULL,
    last_version INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    UNIQUE (tenant_id, attendance_id)
);

CREATE INDEX ix_attendance_consequences_enrollment
    ON attendance_consequences (tenant_id, enrollment_id);
```

**Ownership:** Enrollment BC. No Attendance BC queries.
**Scope:** One row per attendance record per tenant.
**Uniqueness:** `(tenant_id, attendance_id)` — one consequence per record.

### 8.4 Consumer Lookup

The consumer queries AttendanceConsequence by `attendance_id`:

1. **No consequence found** → initial record → compute from status
2. **Consequence found, version < event.version** → correction → reconcile
3. **Consequence found, version == event.version** → duplicate → skip
4. **Consequence found, version > event.version** → stale → reject

No cross-BC query. All data is in the Enrollment BC.

---

## 9. NORMAL FLOW

```
1. Teacher records attendance for a session
   ↓
2. RecordAttendanceHandler.handle(RecordAttendanceCommand)
   ↓
3. _AttendanceRecordValidator.validate()
   (enrollment ACTIVE, group match, no duplicate)
   ↓
4. AttendanceRecord.create()
   Emits AttendanceRecorded:
     previous_status = null
     version = 1
   ↓
5. DomainEventDispatcher.dispatch()
   Writes AttendanceRecorded to OutboxEventPublisher
   (same transaction as attendance state)
   ↓
6. UoW.commit()
   Atomic: attendance state + outbox entry
   ↓
7. OutboxProcessor polls PENDING entries
   ↓
8. CrossBCEventRouter.route("AttendanceRecorded", factory)
   Opens new Enrollment session
   ↓
9. create_attendance_consumer(session) → _process_fact
   ↓
10. InboxProcessor.process_atomically(fact, handler)
    ↓
11. Consumer: load AttendanceConsequence by attendance_id
    Not found → initial record
    ↓
12. Consumer: compute consequence from status
    PRESENT/LATE → consumed_lessons += 1
    EXCUSED/ABSENT → no change
    ↓
13. Consumer: upsert AttendanceConsequence
    (attendance_id, enrollment_id, session_id,
     last_applied_status, last_version)
    ↓
14. Consumer: update LessonEntitlement.consumed_lessons
    Increment version for optimistic concurrency
    ↓
15. InboxProcessor: record_processed(event_id, consumer_id)
    ↓
16. Session.commit()
    Atomic: consequence + entitlement + inbox
```

---

## 10. CORRECTION FLOW

```
1. Admin corrects attendance (PRESENT → EXCUSED)
   ↓
2. UpdateAttendanceHandler.handle(UpdateAttendanceCommand)
   ↓
3. Load existing AttendanceRecord
   (enrollment_id, session_id unique constraint)
   ↓
4. Store previous_status = record.status
   ↓
5. Update record.status = EXCUSED
   record._increment_version()  (version: N → N+1)
   ↓
6. Emit new AttendanceRecorded event:
     NEW event_id (different from original)
     status = EXCUSED
     previous_status = PRESENT
     version = N+1
   ↓
7. DomainEventDispatcher.dispatch()
   Writes correction event to outbox
   (same transaction as corrected state)
   ↓
8. UoW.commit()
   Atomic: corrected state + outbox entry
   ↓
9. OutboxProcessor → CrossBCEventRouter → AttendanceFactConsumer
   ↓
10. InboxProcessor: new event_id → NOT duplicate → process
    ↓
11. Consumer: load AttendanceConsequence by attendance_id
    Found with last_version = N
    ↓
12. Consumer: version check
    event.version (N+1) > consequence.last_version (N) → current
    ↓
13. Consumer: state-transition reconciliation
    last_applied_status = PRESENT (CONSUMING)
    incoming status = EXCUSED (NON-CONSUMING)
    CONSUMING → NON-CONSUMING → release one
    consumed_lessons -= 1
    ↓
14. Consumer: update AttendanceConsequence
    last_applied_status = EXCUSED
    last_version = N+1
    ↓
15. Consumer: update LessonEntitlement
    consumed_lessons decremented
    version incremented
    ↓
16. Session.commit()
```

---

## 11. MULTIPLE SESSION MODEL

### Scenario A: Two Sessions, Both PRESENT

```
E1 / S1 / A1 v1 PRESENT
E1 / S2 / A2 v1 PRESENT
```

Processing:
1. A1 v1: no consequence → PRESENT (CONSUMING) → consume → consumed=1
2. A2 v1: no consequence → PRESENT (CONSUMING) → consume → consumed=2

**Result: consumed_lessons = 2** ✓

Each attendance record has its own AttendanceConsequence. They are
independent. Version 1 for A1 and version 1 for A2 are tracked
separately.

### Scenario B: Correction + Second Session

```
E1 / S1 / A1 v1 PRESENT
E1 / S1 / A1 v2 EXCUSED  (correction)
E1 / S2 / A2 v1 PRESENT
```

Processing:
1. A1 v1: no consequence → PRESENT → consume → consumed=1
2. A1 v2: consequence(v1, PRESENT) → EXCUSED (CONSUMING→NON-CONSUMING) → release → consumed=0
3. A2 v1: no consequence → PRESENT → consume → consumed=1

**Result: consumed_lessons = 1** ✓

### Scenario C: Second Session Before Correction

```
E1 / S1 / A1 v1 PRESENT
E1 / S2 / A2 v1 PRESENT
E1 / S1 / A1 v2 EXCUSED  (correction arrives later)
```

Processing:
1. A1 v1: no consequence → PRESENT → consume → consumed=1
2. A2 v1: no consequence → PRESENT → consume → consumed=2
3. A1 v2: consequence(v1, PRESENT) → EXCUSED (CONSUMING→NON-CONSUMING) → release → consumed=1

**Result: consumed_lessons = 1** ✓

Correctness does NOT depend on FIFO delivery across different
attendance records. Each record is independently tracked.

---

## 12. OUT-OF-ORDER MODEL

### 12.1 Same Record, Out-of-Order Correction

Events for A1:
```
A1 v1 PRESENT
A1 v2 EXCUSED
```

Delivery order: v2 first, then v1.

Processing:
1. A1 v2 arrives: no consequence → EXCUSED (NON-CONSUMING) → no change → consumed=0
   Store: consequence(A1, v2, EXCUSED)
2. A1 v1 arrives: consequence exists, version=2 > event.version=1 → STALE → reject

**Result: consumed_lessons = 0, A1 state = EXCUSED** ✓

### 12.2 Three Versions, Middle Out of Order

Events for A1:
```
A1 v1 PRESENT
A1 v2 EXCUSED
A1 v3 PRESENT
```

Delivery order: v1, v3, v2.

Processing:
1. A1 v1: no consequence → PRESENT → consume → consumed=1
   Store: consequence(A1, v1, PRESENT)
2. A1 v3: consequence(v1, PRESENT) → PRESENT (CONSUMING→CONSUMING) → no change
   version 3 > 1 → current
   Store: consequence(A1, v3, PRESENT)
3. A1 v2: consequence(v3, PRESENT) → version 2 < 3 → STALE → reject

**Result: consumed_lessons = 1, A1 state = PRESENT** ✓

v2 cannot undo the authoritative state represented by v3 because
v3 has a higher revision number. The consumer tracks the highest
version processed per attendance record.

### 12.3 Ordering as Optimization

FIFO delivery is NOT required for correctness. It is useful as an
optimization: with FIFO, fewer stale facts are delivered and rejected.
But correctness is guaranteed regardless of delivery order.

---

## 13. IDEMPOTENCY

### 13.1 Duplicate Fact Identity (same event_id)

- Same event_id delivered twice
- InboxProcessor.is_duplicate() returns True
- Business handler NOT called
- No entitlement consequence
- **Mechanism:** InboxProcessor event_id check

### 13.2 Stale Fact Revision (different event_id, older version)

- Different event_id (not a duplicate)
- Same attendance_id, but version < consequence.last_version
- Consumer rejects as stale
- No entitlement consequence
- **Mechanism:** AttendanceConsequence version check

### 13.3 Current Fact (different event_id, newer version)

- Different event_id (not a duplicate)
- Same attendance_id, version > consequence.last_version
- Consumer processes and reconciles
- **Mechanism:** State-transition reconciliation

### 13.4 Cooperation

The two mechanisms are independent and complementary:

| Scenario | event_id match? | version check | Result |
|----------|----------------|---------------|--------|
| Same fact twice | YES | N/A | Inbox suppresses |
| Correction after original | NO | v2 > v1 | Process and reconcile |
| Old fact after correction | NO | v1 < v2 | Reject as stale |
| Same correction twice | YES | N/A | Inbox suppresses |

### 13.5 Retry After Consumer Transaction Failure

1. Consumer session rolls back (no entitlement change, no inbox record)
2. Outbox entry marked FAILED (not PENDING)
3. Manual recovery or requeue required to retry
4. On retry: InboxProcessor checks event_id → not processed → reprocess
5. No duplicate consequence

### 13.6 Inbox MUST NOT Become Entitlement Balance Owner

The inbox records (event_id, consumer_id) — it tracks WHAT was processed,
not the entitlement balance. The balance is owned by LessonEntitlement.
The per-record state is owned by AttendanceConsequence.

---

## 14. OUTBOX BOUNDARY

### 14.1 Producer Side (Attendance)

| Component | Role | Verified |
|-----------|------|----------|
| RecordAttendanceHandler | Creates AttendanceRecord, emits AttendanceRecorded | ✓ |
| UpdateAttendanceHandler | Updates AttendanceRecord, emits corrected AttendanceRecorded | NEW |
| DomainEventDispatcher | Pulls events, writes to OutboxEventPublisher | ✓ |
| OutboxEventPublisher | Persists event to outbox table (same transaction) | ✓ |
| UoW.commit() | Atomic: attendance state + outbox entry | ✓ |

**Already in place:** RecordAttendanceHandler calls
`self._dispatcher.dispatch(self._uow, self._event_publisher, record)`.
The outbox integration works automatically when OutboxEventPublisher
is injected. I-003 adds UpdateAttendanceHandler following the same pattern.

### 14.2 Outbox Entry Lifecycle (verified)

```
Created:    status=PENDING, retry_count=0
Success:    status=PUBLISHED, published_at=now
Failure:    status=FAILED, failure_reason=err, retry_count++
```

**FAILED entries are dead-lettered.** `get_pending()` only returns
PENDING. Recovery requires explicit requeue. This is the actual behavior
of the I-001/I-002 implementation.

---

## 15. ROUTER BOUNDARY

### 15.1 Registration

In `cross_bc_wiring.py`:

```python
# I-003: AttendanceRecorded → Enrollment BC
router.register("AttendanceRecorded", create_attendance_consumer)
```

### 15.2 Routing (verified)

CrossBCEventRouter.route() handles AttendanceRecorded identically
to PaymentRecorded:
- Looks up consumer factory by event_type="AttendanceRecorded"
- Opens new session via session_factory
- Creates consumer via factory
- Invokes consumer with IncomingFact
- Commits on success, rolls back on failure

**No router changes required.** The router is already generic.

---

## 16. INBOX BOUNDARY

### 16.1 Consumer Identity

```python
CONSUMER_ID = "enrollment-attendance-recorded"
```

Different from I-002's `CONSUMER_ID = "enrollment-payment-recorded"`.

### 16.2 Inbox Record

Each processed event (initial or correction) is recorded with:
- event_id (unique per fact)
- consumer_id = "enrollment-attendance-recorded"
- tenant_id

### 16.3 Inbox Scope

The inbox prevents duplicate business consequences. It does NOT
track entitlement balance or per-record state. Those are owned by
LessonEntitlement and AttendanceConsequence respectively.

---

## 17. CONSUMER TRANSACTION

```
Consumer Session (Enrollment BC, own transaction)
    ↓
InboxProcessor.is_duplicate(fact)
    ↓ (not duplicate)
Load AttendanceConsequence by attendance_id
    ↓
    ├─ Not found → initial record
    ├─ Found, version < event.version → correction → reconcile
    ├─ Found, version == event.version → duplicate → skip
    └─ Found, version > event.version → stale → reject
    ↓ (process)
Compute consequence:
    CONSUMING → CONSUMING = no change
    NON-CONSUMING → NON-CONSUMING = no change
    NON-CONSUMING → CONSUMING = consume one
    CONSUMING → NON-CONSUMING = release one
    ↓
Load LessonEntitlement by enrollment_id
    ↓
Update consumed_lessons (if delta != 0)
Increment LessonEntitlement._version
    ↓
Upsert AttendanceConsequence
    (last_applied_status, last_version)
    ↓
InboxProcessor.record_processed(fact)
    ↓
Session.commit()
Atomic: consequence + entitlement + inbox
```

---

## 18. CONCURRENCY

### 18.1 Same Attendance Record / Correction

Two corrections for the same (enrollment, session) cannot happen
concurrently because:
1. Unique constraint: `(enrollment_id, session_id)` on attendance_records
2. The Attendance BC serializes writes via DB constraint
3. Corrections update the existing record (not create new ones)
4. Optimistic concurrency on AttendanceRecord.version prevents lost updates

### 18.2 Same Enrollment / Different Sessions

Two attendance facts for the same enrollment but different sessions
CAN arrive concurrently. The consumer processes them independently:
- Each updates its own AttendanceConsequence (independent rows)
- Each updates consumed_lessons (counter on shared LessonEntitlement)
- Optimistic concurrency on LessonEntitlement.version detects conflicts

### 18.3 Concurrent Updates to LessonEntitlement

If two consumers process attendance facts for the same enrollment
concurrently:
- Both read consumed_lessons = N
- Both compute their consequence
- First commit succeeds (version check passes)
- Second commit fails (version mismatch → ConflictError)
- The OutboxProcessor marks the entry FAILED
- Manual recovery required, then retry succeeds

**This is the actual behavior.** The ConflictError propagates through
the router, the outbox entry is marked FAILED, and recovery is required.

### 18.4 Mitigation

For I-003 minimum scope, concurrent corrections to the same enrollment
are rare (different sessions, same time window). The ConflictError
is a safe failure mode — no data corruption, no silent over-consumption.
Recovery is manual but correct.

---

## 19. FAILURE / RETRY / REPLAY

### 19.1 Producer Transaction Failure

- Attendance state + outbox entry both rolled back
- No fact emitted → no consumer invoked
- Teacher must re-submit attendance
- **Verified:** UoW.rollback() prevents partial writes

### 19.2 Outbox Publication Failure (router not configured)

- `_publish_entry()` fails
- OutboxProcessor marks entry as FAILED
- Entry requires manual recovery
- **Verified:** mark_failed() sets status=FAILED, retry_count++

### 19.3 Consumer Transaction Failure

1. CrossBCEventRouter catches exception → session.rollback()
2. Consumer state (consequence, entitlement, inbox) rolled back
3. Exception propagates to OutboxProcessor
4. OutboxProcessor marks entry as FAILED (NOT PENDING)
5. Entry requires manual recovery or requeue
6. On reprocessing: InboxProcessor checks event_id → not processed → reprocess
7. **Verified:** route() rolls back on exception, OutboxProcessor marks FAILED

### 19.4 Idempotent Retry

- InboxProcessor guarantees that reprocessing the same event_id
  produces exactly one business consequence
- The consumer must be safe to call multiple times with the same fact
- **Verified:** InboxProcessor.process_atomically() checks is_duplicate first

### 19.5 Replay

- OutboxProcessor only processes PENDING entries
- PUBLISHED entries are never reprocessed
- Replay requires creating a new outbox entry (not in scope for I-003)
- **Verified:** get_pending() filters status == PENDING

---

## 20. REQUIRED CODE CHANGES

### 20.1 Attendance Domain

| File | Change | Classification |
|------|--------|---------------|
| `domains/attendance/events/attendance_recorded.py` | Add `previous_status: str \| None = None` and `version: int = 1` | Event extension |
| `domains/attendance/entities/attendance_record.py` | Add `update_status(new_status)` method that sets previous_status, increments version, emits new AttendanceRecorded | Correction support |

### 20.2 Attendance Application

| File | Change | Classification |
|------|--------|---------------|
| `application/attendance/handlers.py` | Add `UpdateAttendanceHandler` for corrections | New handler |
| `application/attendance/commands.py` | Add `UpdateAttendanceCommand` | New command |

### 20.3 Enrollment Domain

| File | Change | Classification |
|------|--------|---------------|
| `domains/enrollment/entities/lesson_entitlement.py` | Add `consume_lesson()` and `release_lesson()` methods | Consumption support |
| `domains/enrollment/entities/attendance_consequence.py` | **NEW** — AttendanceConsequence entity | New entity |
| `domains/enrollment/repositories/attendance_consequence_repository.py` | **NEW** — ABC: add, get_by_attendance_id, update | New repository |

### 20.4 Enrollment Application

| File | Change | Classification |
|------|--------|---------------|
| `application/enrollment/attendance_fact_consumer.py` | **NEW** — AttendanceFactConsumer + factory | New consumer |

### 20.5 Infrastructure

| File | Change | Classification |
|------|--------|---------------|
| `infrastructure/messaging/cross_bc_wiring.py` | Register "AttendanceRecorded" → create_attendance_consumer | Router registration |
| `infrastructure/persistence/enrollment/attendance_consequence_table.py` | **NEW** — table definition | New table |
| `infrastructure/persistence/enrollment/attendance_consequence_mapper.py` | **NEW** — domain ↔ storage mapping | New mapper |
| `infrastructure/persistence/enrollment/attendance_consequence_repository.py` | **NEW** — SqlAlchemy implementation | New repository |

### 20.6 Database

| File | Change | Classification |
|------|--------|---------------|
| `alembic/versions/xxxx_i003_attendance_consequence.py` | **NEW** — creates attendance_consequences table | New migration |

---

## 21. REQUIRED DATABASE CHANGES

### 21.1 New Table: attendance_consequences

```sql
CREATE TABLE attendance_consequences (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    attendance_id VARCHAR(36) NOT NULL,
    enrollment_id VARCHAR(36) NOT NULL,
    session_id VARCHAR(36) NOT NULL,
    last_applied_status VARCHAR(20) NOT NULL,
    last_version INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    UNIQUE (tenant_id, attendance_id)
);

CREATE INDEX ix_attendance_consequences_tenant_enrollment
    ON attendance_consequences (tenant_id, enrollment_id);
```

Additive only. No existing table altered. Follows ADR-028 precedent.

### 21.2 No Changes to Existing Tables

- `lesson_entitlements` — no schema change (consumed_lessons already exists)
- `attendance_records` — no schema change (version already exists)

---

## 22. TEST MATRIX

### 22.1 Basic Attendance

| Test | Input | Expected |
|------|-------|----------|
| PRESENT creates consumption | A1 v1 PRESENT | consumed += 1 |
| LATE creates consumption | A1 v1 LATE | consumed += 1 |
| EXCUSED preserves entitlement | A1 v1 EXCUSED | consumed += 0 |
| ABSENT preserves entitlement | A1 v1 ABSENT | consumed += 0 |

### 22.2 Multiple Sessions

| Test | Input | Expected |
|------|-------|----------|
| Two sessions, both PRESENT | A1 v1 PRESENT, A2 v1 PRESENT | consumed = 2 |
| Two sessions, one correction | A1 v1 PRESENT, A1 v2 EXCUSED, A2 v1 PRESENT | consumed = 1 |
| Correction arrives after second session | A1 v1 PRESENT, A2 v1 PRESENT, A1 v2 EXCUSED | consumed = 1 |

### 22.3 Corrections (All 12 Transitions)

| Test | From → To | Expected |
|------|-----------|----------|
| PRESENT → EXCUSED | CONSUMING → NON-CONSUMING | consumed -= 1 |
| EXCUSED → PRESENT | NON-CONSUMING → CONSUMING | consumed += 1 |
| PRESENT → ABSENT | CONSUMING → NON-CONSUMING | consumed -= 1 |
| ABSENT → PRESENT | NON-CONSUMING → CONSUMING | consumed += 1 |
| LATE → EXCUSED | CONSUMING → NON-CONSUMING | consumed -= 1 |
| EXCUSED → LATE | NON-CONSUMING → CONSUMING | consumed += 1 |
| LATE → ABSENT | CONSUMING → NON-CONSUMING | consumed -= 1 |
| ABSENT → LATE | NON-CONSUMING → CONSUMING | consumed += 1 |
| PRESENT → LATE | CONSUMING → CONSUMING | no change |
| LATE → PRESENT | CONSUMING → CONSUMING | no change |
| EXCUSED → ABSENT | NON-CONSUMING → NON-CONSUMING | no change |
| ABSENT → EXCUSED | NON-CONSUMING → NON-CONSUMING | no change |

### 22.4 Idempotency

| Test | Input | Expected |
|------|-------|----------|
| Duplicate event_id | A1 v1 PRESENT, A1 v1 PRESENT | consumed = 1 (inbox suppresses) |
| Duplicate correction | A1 v2 EXCUSED, A1 v2 EXCUSED | released = 1 (inbox suppresses) |

### 22.5 Stale / Out-of-Order

| Test | Delivery Order | Expected |
|------|---------------|----------|
| v2 before v1 | A1 v2 EXCUSED, A1 v1 PRESENT | consumed = 0, state = EXCUSED |
| v1 → v3 → v2 | A1 v1 PRESENT, A1 v3 PRESENT, A1 v2 EXCUSED | consumed = 1, state = PRESENT |
| Two sessions, each v1 | A1 v1 PRESENT, A2 v1 PRESENT | consumed = 2 (independent) |

### 22.6 Failure

| Test | Scenario | Expected |
|------|----------|----------|
| Producer rollback | UoW fails before commit | no outbox entry, no attendance state |
| Consumer failure | Consumer raises exception | outbox entry = FAILED, no entitlement change |
| Retry after requeue | Requeued FAILED entry reprocessed | inbox suppresses if already processed |

### 22.7 Architecture

| Test | Assertion |
|------|-----------|
| No synchronous cross-BC invocation | RecordAttendanceHandler has no Enrollment imports |
| No cross-BC repository access | AttendanceFactConsumer has no Attendance repo imports |
| Separate consumer transaction | Consumer session ≠ producer session |
| Inbox + consequence + entitlement atomicity | All three committed or all rolled back |
| Tenant isolation | All queries scoped by tenant_id |
| Router boundary | CrossBCEventRouter has no domain imports |

---

## 23. ARCHITECTURE CERTIFICATION GATES

| Gate | Description |
|------|-------------|
| A. Transaction boundary proof | Producer: state + outbox = ONE tx. Consumer: inbox + consequence + entitlement = ONE tx. |
| B. Failure atomicity | Consumer failure → rollback, outbox entry marked FAILED |
| C. Idempotency | Same event_id → exactly one business consequence |
| D. Stale fact rejection | Version-based rejection via AttendanceConsequence |
| E. Outbox delivery boundary | Attendance handler has no Enrollment imports |
| F. Router boundary | Router has no domain imports |
| G. Entitlement consequence rule | CONSUMING → consume, NON-CONSUMING → preserve |
| H. Per-record state tracking | AttendanceConsequence enables multi-session correctness |

---

## 24. IMPLEMENTATION SEQUENCE

| Phase | Work | Depends On |
|-------|------|-----------|
| 1 | Add `previous_status` and `version` to AttendanceRecorded event | None |
| 2 | Add `update_status()` to AttendanceRecord entity | Phase 1 |
| 3 | Create AttendanceConsequence entity + repository | None |
| 4 | Add `consume_lesson()` and `release_lesson()` to LessonEntitlement | None |
| 5 | Create migration for attendance_consequences table | Phase 3 |
| 6 | Create AttendanceFactConsumer + factory (I-002 pattern) | Phases 3, 4 |
| 7 | Register AttendanceRecorded in cross_bc_wiring.py | Phase 6 |
| 8 | Add UpdateAttendanceCommand + handler for corrections | Phase 2 |
| 9 | Write domain tests | Phases 1-4 |
| 10 | Write consumer tests | Phases 6-7 |
| 11 | Write architecture certification tests | Phases 6-8 |
| 12 | Run full regression suite | All phases |
| 13 | Certification gate | Phase 12 |

---

## 25. NON-DECISIONS

| Item | Status | Rationale |
|------|--------|-----------|
| SD-017 (unjustified ABSENT policy) | **OPEN** | Governance constraint — do not define policy |
| SD-034 subject-change pricing | **OUT OF SCOPE** | Not in I-003 |
| SD-026-D | **OUT OF SCOPE** | Not in I-003 |
| GD-1 | **OUT OF SCOPE** | Not in I-003 |
| Carry-over (SD-022/SD-023) | **OUT OF SCOPE** | Deferred |
| Group-change transfer (SD-031) | **OUT OF SCOPE** | Deferred |
| Subject-change transfer (SD-033) | **OUT OF SCOPE** | Deferred |
| Broker selection | **NON-DECISION** | No broker changes required |
| New BC creation | **NON-DECISION** | No new BC needed |
| LessonEntitlement ownership redesign | **NON-DECISION** | ADR-046 stands |
| Consumption limit (consumed ≤ total) | **RECOMMENDED** | See §26 Risks |

---

## 26. RISKS

| Risk | Severity | Mitigation |
|------|----------|------------|
| Stale facts overwrite corrections | HIGH | Version-based rejection via AttendanceConsequence |
| Concurrent entitlement updates | MEDIUM | ConflictError → FAILED entry → manual recovery |
| Consumer failure → no auto-retry | MEDIUM | Outbox marks FAILED; manual requeue required |
| Outbox entry lost on producer crash | LOW | Outbox pattern guarantees durability |
| Migration adds new table | LOW | Additive only, no existing table altered |
| consumed_lessons > total_lessons | LOW | Guard recommended in consumer; classification: RECOMMENDED |

### Consumption Limit

The guard `consumed_lessons ≤ total_lessons` is RECOMMENDED but NOT
required for I-003 minimum scope. If implemented, it belongs in the
Enrollment consumer as a domain invariant on LessonEntitlement. It is
NOT a new business rule — it is a technical guard on the existing
ADR-046 entitlement model. Classification: **RECOMMENDED**.

---

## 27. ROLLBACK / SAFETY

| Constraint | Description |
|------------|-------------|
| Migration reversible | `downgrade()` drops attendance_consequences table |
| No data loss | New table only; existing tables untouched |
| Consumer failure → entry FAILED | No silent data loss; manual recovery available |
| No silent consumption | Consumer only decrements if consumed_lessons > 0 |
| No over-consumption | consumed_lessons bounded by available records |
| Attendance correction is idempotent | Same correction event_id → no double release |
| Optimistic concurrency | ConflictError on concurrent entitlement updates |

---

## 28. IMPLEMENTATION READINESS

### Governance Status

| Question | Answer |
|----------|--------|
| Is existing governance sufficient? | **YES** — all business rules approved |
| What is already decided? | Attendance semantics, correction model, integration pattern, BC ownership |
| What remains technically OPEN? | SD-017 (does not block), consumption limit guard (RECOMMENDED) |
| Blocking issues in repository? | **NONE** |

### What I-003 Requires

| Change | Scope |
|--------|-------|
| AttendanceRecorded event extension | 2 fields (previous_status, version) |
| AttendanceRecord.update_status() | 1 method |
| AttendanceConsequence entity + repo | 1 new entity, 1 new table |
| LessonEntitlement consume/release | 2 methods |
| AttendanceFactConsumer + factory | 1 new file |
| UpdateAttendanceCommand + handler | 1 new command |
| cross_bc_wiring registration | 1 line |
| Migration | 1 additive table |

### Recommendation

**PLAN STATUS: REVISION 1 — FOR ARCHITECTURE REVIEW**

Implementation is NOT authorized. The plan is awaiting Architecture Review.

---

## REVISION 1 CHANGES

| # | Section | Change | Reason |
|---|---------|--------|--------|
| 1 | §8 Reconciliation State Model | Replaced single `last_consumed_version` with `AttendanceConsequence` entity | Per-attendance-record state tracking required for multi-session correctness |
| 2 | §7 Version Model | Separated three version concepts: event_version, AttendanceRecord.version, LessonEntitlement.version | Versions were conflated in initial plan |
| 3 | §4.2 Correction Model | Introduced CONSUMING/NON-CONSUMING categories and state-transition delta | Previous plan used message-based arithmetic; revised uses state reconciliation |
| 4 | §11 Multiple Session Model | Added explicit scenarios A/B/C proving multi-session correctness | Initial plan did not prove multi-session correctness |
| 5 | §12 Out-of-Order Model | Added scenarios proving correctness without FIFO dependency | Initial plan assumed FIFO delivery |
| 6 | §13.2-13.3 | Distinguished duplicate fact identity from stale fact revision | Initial plan conflated the two mechanisms |
| 7 | §26 Risks | Resolved consumption limit contradiction; classified as RECOMMENDED | Initial plan had contradictory scope claims |
| 8 | §3 Governance | Corrected Finance ownership from ADR-045 to ADR-035 | ADR-045 governs Document Engine, not Finance |
| 9 | §4.3 SD-017 | Clarified I-003 implements ABSENT consequence only, not SD-017 policy | Precise wording required |
| 10 | §14.2 Outbox Lifecycle | Verified actual PENDING→FAILED transition; documented dead-lettering | Initial plan assumed "outbox remains PENDING" which is incorrect |
| 11 | §18 Concurrency | Documented ConflictError → FAILED entry behavior | Initial plan assumed simple retry; actual behavior is dead-lettering |
| 12 | §22 Test Matrix | Expanded to 7 categories with explicit test cases | Initial plan had insufficient test coverage |
| 13 | §21 Database Changes | Replaced `last_consumed_version` column with new `attendance_consequences` table | Per-record state requires separate entity |
| 14 | Document Status | Changed to "PLAN — REVISION 1 — FOR ARCHITECTURE REVIEW" | Plan is not approved for implementation |

---

## FINAL SAFETY CHECK

- [x] No production code modified
- [x] No migration modified
- [x] No tests modified
- [x] No unrelated refactor
- [x] No new business rule invented
- [x] ADR-045 not modified
- [x] Finance ownership reference corrected (ADR-035)
- [x] SD-017 remains OPEN
- [x] ABSENT remains non-consuming
- [x] LessonEntitlement remains owned by Enrollment
- [x] Attendance remains owner of attendance truth
- [x] Finance remains owner of monetary truth
- [x] No synchronous Attendance → Enrollment call
- [x] No distributed transaction
- [x] No cross-BC repository access
- [x] Correctness does not depend on FIFO
- [x] event_version separated from aggregate revision
- [x] Attendance revision separated from Enrollment version
- [x] No single global last_consumed_version
- [x] Per-attendance reconciliation state exists (AttendanceConsequence)
- [x] Multiple sessions with version=1 work correctly
- [x] Out-of-order facts are handled
- [x] Duplicate event_id is handled
- [x] Correction is reconciliation, not message-based arithmetic
- [x] Consumption-limit contradiction resolved (RECOMMENDED)
- [x] Retry semantics verified against actual I-002 code
- [x] Concurrency behavior verified (ConflictError → FAILED)
- [x] I-003 is NOT implemented
- [x] Document status = PLAN — REVISION 1 — FOR ARCHITECTURE REVIEW
