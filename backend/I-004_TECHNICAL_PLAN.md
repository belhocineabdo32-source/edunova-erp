# I-004 TECHNICAL PLAN — REVISION 1

**Integration:** Finance → Enrollment (PaymentRecorded → LessonEntitlement Creation)
**Date:** 2026-09-14
**Revision:** 1
**Status:** PLAN — REVISION 1 — GOVERNANCE FOUNDATION APPROVED; SUFFICIENCY CONDITION BLOCKING
**Implementation Authorization:** NOT GRANTED

---

## 1. Executive Summary

I-004 governs the **Finance → Enrollment** integration: how authoritative financial facts from Finance BC propagate to Enrollment BC, where Enrollment evaluates governed entitlement-creation rules.

**Governance state:**

| Artifact | Status |
|----------|--------|
| Gate 1 principle | **APPROVED** |
| Integration Contract Governance | **APPROVED** |
| Exact sufficiency condition | **OPEN / BLOCKING** |
| I-004 implementation authorization | **NOT GRANTED** |

**What exists in the repository:** A `PaymentRecordedConsumer` stub (I-002), registered in `cross_bc_wiring.py`, with a hardcoded session-count fallback. The `PaymentRecorded` event already carries `enrollment_id` (event_version 2). The cross-BC plumbing (Outbox → CrossBCEventRouter → InboxProcessor → Consumer) is operational.

**Semantic model (corrected):** PaymentRecorded is a **triggering financial fact**, not an unconditional command to create entitlement. The flow is:

> Finance establishes an authoritative financial fact
>   ↓
> Enrollment receives/obtains the fact
>   ↓
> Enrollment evaluates the governed entitlement rule
>   ↓
> If the governed sufficiency condition is satisfied:
>   ↓
> Enrollment creates/updates LessonEntitlement

**Remaining blocker:** The exact sufficiency condition for standard paid entitlement creation is **OPEN**. This is the sole governance blocker. Gate 1 and Integration Contract Governance are APPROVED.

---

## 2. I-004 Scope Discovery

### 2.1 How I-004 Was Identified

The I-001 → I-002 → I-003 integration track follows the Study Dues entitlement lifecycle:

| Integration | Scope | Status |
|-------------|-------|--------|
| I-001 | Transactional Outbox infrastructure | COMPLETED |
| I-002 | LessonEntitlement domain + PaymentRecordedConsumer stub | COMPLETED |
| I-003 | Attendance → Enrollment (AttendanceRecorded → consumption) | COMPLETED / CERTIFIED |
| **I-004** | **Finance → Enrollment (PaymentRecorded → entitlement evaluation)** | **SUFFICIENCY CONDITION BLOCKING** |

The governance chain that establishes I-004 as the next integration:

1. ADR-046 (RATIFIED): Enrollment owns LessonEntitlement
2. ADR-047 (RATIFIED): Fee → LessonEntitlement mapping (SD-026-A/B/C approved, SD-026-D deferred)
3. `STUDY_DUES_BUSINESS_TRUTH.md`: 43 business rules
4. `STUDY_DUES_ARCHITECTURE_REVIEW.md`: Boundary analysis
5. `STUDY_DUES_ARCHITECTURE_OWNERSHIP_ANALYSIS.md`: Ownership classification
6. `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md`: Finance → Enrollment analysis
7. `STUDY_DUES_FINANCE_TO_ENROLLMENT_GATE1_BOARD_DECISION_PROPOSAL.md`: Gate 1 principle — **APPROVED**
8. `STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md`: Cross-boundary analysis
9. `STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md`: Contract decisions — **APPROVED** (business-level semantics)

### 2.2 Why This Is Next

- I-003 completed the Attendance → Enrollment integration (entitlement consumption)
- The natural complement is Finance → Enrollment (entitlement creation trigger)
- The governance chain has progressed through Board approval for business-level semantics
- The exact sufficiency condition remains OPEN
- The PaymentRecordedConsumer stub was created in I-002 specifically to establish the plumbing for this integration

---

## 3. Repository Baseline

### 3.1 Existing Bounded Contexts

| BC | Domain Root | Key Entities |
|----|-------------|--------------|
| Finance | FinancialContract, Invoice, Payment | PaymentRecorded event (event_version 2) |
| Enrollment | Enrollment, LessonEntitlement | LessonEntitlement entity (I-002) |
| Attendance | AttendanceRecord, LearningSession | AttendanceRecorded event (I-003) |
| Group | Group | Session configuration input |
| Program | Program, Curriculum, Level | Academic configuration |
| Students | Student, Guardian | Student identity |
| Assessment | Assessment, AssessmentResult | Assessment lifecycle |
| Identity | User, Role, Session | Authentication/authorization |

### 3.2 Existing Cross-BC Integrations

| Integration | Producer | Event | Consumer | Status |
|-------------|----------|-------|----------|--------|
| I-002 | Finance | PaymentRecorded | PaymentRecordedConsumer | Registered, stub implementation |
| I-003 | Attendance | AttendanceRecorded | AttendanceFactConsumer | COMPLETED / CERTIFIED |

### 3.3 Current PaymentRecordedConsumer State

**File:** `app/application/enrollment/payment_recorded_consumer.py`

**What exists:**
- `PaymentRecordedConsumer` class with `process()` and `_handle()` methods
- `PaymentRecordedPayload` dataclass for typed event extraction
- `GroupSessionCountResolver` stub interface (returns hardcoded 8)
- `create_enrollment_consumer()` factory for CrossBCEventRouter
- Registered in `cross_bc_wiring.py` as `"PaymentRecorded" → create_enrollment_consumer`

**What is a stub (implementation debt):**
- `GroupSessionCountResolver.resolve()` returns hardcoded `8` — this is SD-002 business example, non-normative. MUST NOT be treated as the universal rule.
- No Group session-configuration lookup
- No sufficiency condition validation
- No payment amount consideration
- No invoice state check
- No handling of multiple PaymentRecorded events for the same enrollment

**What the stub currently does unconditionally:**
```python
# Current stub behavior (MUST be corrected):
existing = self._entitlement_repo.get_by_enrollment_id(payload.enrollment_id)
if existing is not None:
    return  # idempotent skip — only one entitlement per enrollment
# ...
entitlement = LessonEntitlement.create(enrollment_id=payload.enrollment_id, total_lessons=total_lessons)
self._entitlement_repo.add(entitlement)
```

**What this assumes (that governance has NOT established):**
- One event = one new entitlement
- Hardcoded 8 lessons
- No sufficiency condition check
- No invoice state validation

### 3.4 Current PaymentRecorded Event Contract

**File:** `app/domains/finance/events/payment_recorded.py`

```python
@dataclass(frozen=True, kw_only=True)
class PaymentRecorded(DomainEvent):
    payment_id: str
    tenant_id: str
    invoice_id: str
    enrollment_id: str
    amount: Decimal
    method: str
    reference: str | None
    paid_at: datetime
    event_version: int = 2
```

---

## 4. Governance Traceability

### 4.1 RATIFIED / APPROVED BUSINESS GOVERNANCE (Level 1 — Fixed)

| Decision | Source | Status | Consequence |
|----------|--------|--------|-------------|
| Enrollment owns LessonEntitlement | ADR-046 | **RATIFIED** | Fixed |
| Enrollment owns Entitlement Balance | ADR-046 | **RATIFIED** | Fixed |
| Enrollment owns Entitlement Consumption | ADR-046 | **RATIFIED** | Fixed |
| Finance owns Monetary Truth | ADR-035 | **FROZEN** | Fixed |
| Fee → Entitlement mapping (Group input, Enrollment rule, no universal formula) | ADR-047 | **RATIFIED** | Fixed |
| SD-026-A: Group provides session-configuration input; Enrollment owns/applies the entitlement-creation rule | ADR-047 | **APPROVED** | Fixed |
| SD-026-B: No universal mathematical formula converting payment amount to session count | ADR-047 | **APPROVED** | Fixed |
| SD-026-C: Payment amount confirms financial basis; does NOT mathematically derive session count | ADR-047 | **APPROVED** | Fixed |
| SD-026-D: 15 deferred sub-cases | ADR-047 | **APPROVED DEFERMENT** | Out of scope |
| PRESENT/LATE consume entitlement | SD-015 | **CONFIRMED** | Fixed |
| EXCUSED preserves entitlement | SD-016 | **CONFIRMED** | Fixed |
| Financial debt does not automatically block attendance | SD-028 | **CONFIRMED** | Fixed |
| Payment creates lesson entitlement (business trigger) | SD-012 | **CONFIRMED** | Fixed |
| Prepayment is allowed and creates entitlement | SD-009, SD-019 | **CONFIRMED** | Fixed |
| Entitlement scoped to subject enrollment | SD-013, SD-014 | **CONFIRMED** | Fixed |
| Attendance owns attendance records and statuses | ADR-032 | **APPROVED** | Fixed |

### 4.2 APPROVED INTEGRATION CONTRACT GOVERNANCE (Level 2 — Fixed)

| Decision | Source | Status | Consequence |
|----------|--------|--------|-------------|
| Gate 1: "Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules." | Gate 1 Board Decision | **APPROVED** | Fixed |
| Finance → Enrollment: Finance supplies authoritative financial facts required by Enrollment to evaluate the governed entitlement-creation condition | Integration Contract Decision Proposal §5.2 | **APPROVED** | Fixed |
| Finance facts cross boundary: payment existence, enrollment association, applicable invoice financial state | Integration Contract Decision Proposal §5.2 | **APPROVED** | Fixed |
| Attendance → Enrollment: attendance status + session identity + enrollment identity | Integration Contract Decision Proposal §5.3 | **APPROVED** | Fixed (I-003) |
| Corrections: corrected attendance state supersedes previously applicable state | Integration Contract Decision Proposal §5.4 | **APPROVED** | Fixed (I-003) |
| Enrollment → Finance: not required for V1 | Integration Contract Decision Proposal §5.5 | **APPROVED** | Fixed |
| Business-level correlation: enrollment identity, subject enrollment identity, learning session identity | Integration Contract Decision Proposal §9 | **APPROVED** | Fixed |
| Business-level ordering: financial fact must exist before standard paid entitlement creation | Integration Contract Decision Proposal §10 | **APPROVED** | Fixed |
| Business-level duplicates: must not create duplicate truth | Integration Contract Decision Proposal §11 | **APPROVED** | Fixed |
| Business-level consistency: authoritative facts and governed consequences must not remain permanently divergent | Integration Contract Decision Proposal §12 | **APPROVED** | Fixed |
| Business-level failure: failure to propagate must not result in permanent divergence; invariant preservation and recoverability required | Integration Contract Decision Proposal §13 | **APPROVED** | Fixed |

### 4.3 OPEN BUSINESS RULES / SUFFICIENCY CONDITIONS (Level 3 — Blocking)

| Decision | Source | Status | Consequence |
|----------|--------|--------|-------------|
| **Exact sufficiency condition for standard paid entitlement creation** | Integration Contract Decision Proposal §16.3 | **OPEN / BLOCKING** | Must not be inferred; separate governance required |
| How Group session-configuration integrates with entitlement creation | ADR-047 SD-026-A (approved principle, no implementation) | **OPEN (technical)** | Dependent on sufficiency condition |
| What happens if multiple legitimate PaymentRecorded facts relate to the same Enrollment | Not governed | **OPEN** | Must not assume one event = one new entitlement |
| Invoice state interpretation for sufficiency | Available financial fact approved; sufficiency interpretation OPEN | **OPEN** | Available fact ≠ sufficiency decision |

### 4.4 DEFERRED / FUTURE GOVERNANCE (Level 4 — Out of Scope)

| Decision | Source | Status | Consequence |
|----------|--------|--------|-------------|
| Payment reversal → entitlement effect | ADR-047 SD-026-D | **DEFERRED** | Out of scope |
| Refund → entitlement effect | ADR-047 SD-026-D | **DEFERRED** | Out of scope |
| Invoice cancellation → entitlement effect | Future governance | **DEFERRED** | Out of scope |
| Partial payment sufficiency condition | ADR-047 SD-026-D | **DEFERRED** | Out of scope |
| Prepayment entitlement quantity | ADR-047 SD-026-D | **DEFERRED** | Out of scope |
| SD-017 — Unjustified ABSENT behavior | Separate governance | **OPEN** | Separate gate |
| SD-034 — Subject-change price difference | Separate governance | **GOVERNANCE REQUIRED** | Separate gate |
| Billing Account | SD-038 | **DEFERRED** | Out of scope |
| Payment Allocation | SD-040 | **DEFERRED** | Out of scope |
| Entitlement expiration / validity | Not decided | **NOT DECIDED** | Future governance |

---

## 5. Business Contract Status

### 5.1 Contract 1 — Finance → Enrollment

**Status: BUSINESS-LEVEL SEMANTICS APPROVED**

The Integration Contract Governance Decision Proposal §5.2 has been approved. The approved business-level contract:

| Aspect | Approved Position | Level |
|--------|-------------------|-------|
| Which Finance facts cross the boundary | Payment existence, enrollment association, applicable invoice financial state | LEVEL 2 — APPROVED |
| What is the semantic meaning | Finance supplies authoritative financial facts forming the financial basis for Enrollment's entitlement evaluation; these facts do not themselves define sufficiency | LEVEL 2 — APPROVED |
| When does the fact become relevant | When a payment is recorded or modified in Finance against an invoice associated with the enrollment | LEVEL 2 — APPROVED |

**What remains OPEN (not approved, not inferred):**

| Aspect | Status | Reason |
|--------|--------|--------|
| Exact sufficiency condition for standard paid entitlement creation | **OPEN / BLOCKING** | Integration Contract Decision Proposal §16.3 explicitly recommends DO NOT APPROVE — remains subject to separate governance |
| Partial payment sufficiency | **DEFERRED** (SD-026-D) | ADR-047 approved deferral |
| Prepayment entitlement quantity | **DEFERRED** (SD-026-D) | ADR-047 approved deferral |
| Refund/reversal/cancellation effects | **DEFERRED** | Future governance |

### 5.2 Contract 2 — Attendance → Enrollment

**Status: COMPLETED (I-003)**

### 5.3 Contract 3 — Enrollment → Finance

**Status: NOT REQUIRED for V1 governance** (approved per Integration Contract Decision Proposal §5.5)

---

## 6. Ownership Analysis

### 6.1 I-004 Ownership Boundaries

| Aspect | Owner | Boundary |
|--------|-------|----------|
| Payment recording | Finance | Authoritative source for payment existence |
| Financial obligation | Finance | Authoritative source for monetary truth |
| Monetary truth | Finance | Authoritative — ADR-035 FROZEN |
| Entitlement creation | Enrollment | Authoritative source for entitlement state |
| Entitlement balance | Enrollment | Authoritative source for entitlement balance |
| Entitlement consumption | Enrollment | Authoritative — via AttendanceConsequence |
| Session configuration | Group | Authoritative source for session-configuration input |
| Attendance consumption | Attendance → Enrollment | Authoritative for attendance facts → consumption decision |

### 6.2 Data Crossing Boundaries (Approved)

| Data | From | To | Purpose | Status |
|------|------|----|---------|--------|
| Payment existence | Finance | Enrollment | Triggering financial fact for entitlement evaluation | APPROVED |
| Enrollment identity | Finance (via FinancialContract.enrollment_id) | Enrollment | Correlation | APPROVED |
| Payment identity | Finance | Enrollment | Traceability | APPROVED |
| Invoice financial state | Finance | Enrollment | Available financial fact for evaluation | APPROVED (available fact) |

**Critical distinction:** Invoice financial state crosses the boundary as an **available financial fact**. Whether and how this fact contributes to the **sufficiency condition** is OPEN. The approved contract says the fact is available; it does not prescribe how Enrollment interprets it.

### 6.3 Data That MUST NOT Cross

| Data | Reason |
|------|--------|
| Payment amount as session-count determinant | ADR-047 B1: no universal price→session formula |
| Monetary amounts as entitlement quantity | Finance boundary (ADR-035) |
| Invoice internal state machine logic | Finance boundary |
| Refund mechanics | DEFERRED |

---

## 7. Source-of-Truth Matrix

| Concept | Owner | Producer | Consumer | Mutable by Consumer? |
|---------|-------|----------|----------|---------------------|
| Payment existence | Finance | Finance (PaymentRecorded) | Enrollment (entitlement evaluation) | NO |
| Payment amount | Finance | Finance | — (not consumed by I-004) | NO |
| Invoice state | Finance | Finance | Enrollment (read-only available fact) | NO |
| Financial obligation | Finance | Finance | — | NO |
| Entitlement existence | Enrollment | Enrollment | Finance (informational, V1 not required) | NO |
| Entitlement balance | Enrollment | Enrollment | — | NO |
| Entitlement consumption | Enrollment | Enrollment (via AttendanceConsequence) | — | NO |
| Session count | Group | Group | Enrollment (entitlement-creation rule input) | NO |

---

## 8. Event Contract

### 8.1 Current PaymentRecorded Contract

| Field | Type | Purpose | Status |
|-------|------|---------|--------|
| `payment_id` | `str` | Payment identity (traceability) | EXISTS |
| `tenant_id` | `str` | Tenant isolation | EXISTS |
| `invoice_id` | `str` | Invoice correlation | EXISTS |
| `enrollment_id` | `str` | Enrollment correlation | EXISTS (added I-002, event_version 2) |
| `amount` | `Decimal` | Payment amount | EXISTS (not consumed by I-004) |
| `method` | `str` | Payment method | EXISTS (not consumed by I-004) |
| `reference` | `str | None` | External reference | EXISTS (not consumed by I-004) |
| `paid_at` | `datetime` | Payment timestamp | EXISTS |
| `event_version` | `int = 2` | Schema version | EXISTS |

### 8.2 What I-004 Requires from the Event (Approved)

For the standard paid-entitlement path, I-004 requires:
- Payment existence (payment_id) — triggering financial fact
- Enrollment association (enrollment_id) — correlation
- Tenant context (tenant_id) — isolation
- Invoice association (invoice_id) — available financial fact

**No event contract changes are required.** The existing PaymentRecorded event (event_version 2) carries all approved fields.

### 8.3 Forbidden Payload Additions

- No payment amount as session-count determinant (ADR-047 B1)
- No derived entitlement quantity in the event
- No financial obligation amounts
- No sufficiency condition result in the event

---

## 9. Transaction Model

### 9.1 Producer Side (Finance BC)

```
RecordPayment command
    ↓
Payment entity mutation
    +
    OutboxEntry (PaymentRecorded)
    ↓
Single DB transaction (Finance)
    ↓
Post-commit: OutboxProcessor picks up entry
```

**Status: IMPLEMENTED** (I-001/BCMP-008)

### 9.2 Consumer Side (Enrollment BC)

```
CrossBCEventRouter delivers PaymentRecorded
    ↓
InboxProcessor.process_atomically()
    ↓
PaymentRecordedConsumer._handle()
    ↓
Enrollment evaluates governed entitlement rule
    ↓
If sufficiency condition satisfied:
    ↓
    LessonEntitlement creation/update
    +
    InboxProcessedFact record
    ↓
Single DB transaction (Enrollment)
```

**Status: STUB IMPLEMENTED** (I-002). Needs:
- Sufficiency condition evaluation (OPEN)
- Group session-configuration integration
- Proper handling of multiple PaymentRecorded events for same enrollment
- Proper error handling

### 9.3 Invariants

- No distributed transaction
- No cross-BC transaction
- Producer and consumer transactions are distinct
- Consumer atomicity: inbox + entitlement evaluation + creation in one transaction
- Finance remains sole owner of monetary truth
- Enrollment remains sole owner of entitlement truth

---

## 10. Idempotency Model

| Aspect | Mechanism | Status |
|--------|-----------|--------|
| Event identity | `event_id` (UUID from DomainEvent) | IMPLEMENTED |
| Duplicate detection | InboxProcessor checks `inbox_processed_facts` | IMPLEMENTED |
| Consumer identity | `CONSUMER_ID = "enrollment-payment-recorded"` | IMPLEMENTED |
| Idempotency key | `event_id` | IMPLEMENTED |
| Persistent processing state | `inbox_processed_facts` table | IMPLEMENTED |

### 10.1 What Happens When Same Event Arrives Twice

1. InboxProcessor checks `inbox_processed_facts` for `event_id`
2. If found: silently returns (idempotent skip)
3. If not found: processes event, creates inbox record, commits atomically

**Status: IMPLEMENTED** (I-001/InboxProcessor)

### 10.2 Multiple Legitimate PaymentRecorded Events for Same Enrollment

**THIS IS AN OPEN BUSINESS QUESTION.**

The current stub assumes `get_by_enrollment_id()` returns one entitlement and skips if one exists. Governance has NOT established:

- Whether multiple payments for the same enrollment should create multiple entitlements
- Whether multiple payments should update an existing entitlement's total_lessons
- Whether the first payment creates the entitlement and subsequent payments are informational
- How prepayment + additional payment interacts

**What must NOT be assumed:**
- One event = one new entitlement
- One enrollment = one entitlement forever
- Payment amount determines entitlement quantity

**What must be determined by the sufficiency condition governance:**
- How multiple PaymentRecorded facts for the same enrollment are interpreted
- Whether each fact is independently evaluated or whether they are accumulated

### 10.3 What Happens When Different Event Carries Older State Revision

Not applicable for I-004. PaymentRecorded is a fact (payment exists), not a state revision. Corrections are governed by separate contracts (refund/reversal — DEFERRED).

---

## 11. Ordering Model

### 11.1 Business-Level Ordering Requirements (Approved)

| Requirement | Classification | Status |
|-------------|---------------|--------|
| Financial fact must exist before standard paid entitlement can be created | Business invariant (SD-012, ADR-047) | **APPROVED** (Integration Contract Decision Proposal §10) |
| Earlier payment facts must arrive before later ones | Not a business invariant for V1 | NOT DECIDED |

### 11.2 Technical Ordering

- FIFO is not required for correctness
- Version-based reconciliation not needed (payment is a fact, not a state)
- Idempotency handles duplicates regardless of order

---

## 12. Correction Model

### 12.1 Current Status

Payment correction semantics (refund, reversal, invoice cancellation) are **DEFERRED**:

| Scenario | Status | Source |
|----------|--------|--------|
| Payment reversal → entitlement effect | DEFERRED | ADR-047 SD-026-D |
| Refund → entitlement effect | DEFERRED | ADR-047 SD-026-D |
| Invoice cancellation → entitlement effect | DEFERRED | Future governance |

### 12.2 What I-004 Does NOT Govern

I-004 governs only the entitlement evaluation triggered by PaymentRecorded. Correction semantics are a separate governance gate.

---

## 13. Failure / Recovery Model

### 13.1 Current Infrastructure Behavior

| Component | Behavior | Status |
|-----------|----------|--------|
| OutboxProcessor | PENDING → PUBLISHED or FAILED | IMPLEMENTED |
| CrossBCEventRouter | Routes to registered consumer | IMPLEMENTED |
| InboxProcessor | Idempotent processing with atomic commit | IMPLEMENTED |
| Failed outbox entries | Stay FAILED, no auto-retry | IMPLEMENTED |

### 13.2 What I-004 Requires (Approved)

- Failure to propagate payment fact must not result in permanent divergence — **APPROVED** (Integration Contract Decision Proposal §13)
- Invariant preservation and recoverability required — **APPROVED**
- Recovery mechanism remains LEVEL 3 (Technical Design)

---

## 14. Concurrency Model

### 14.1 Shared Aggregates

| Aggregate | Concurrent Access Risk | Mitigation |
|-----------|----------------------|------------|
| LessonEntitlement | Multiple PaymentRecorded for same enrollment | OPEN — governed by sufficiency condition |
| InboxProcessedFact | Concurrent processing of same event | Unique constraint on `event_id` + consumer_id |

### 14.2 Optimistic Concurrency

- LessonEntitlement uses `_version` field for optimistic locking (I-002)
- Not relevant for I-004 initial creation (no concurrent update risk)
- Becomes relevant if multiple payments can update an existing entitlement

---

## 15. Tenant Isolation

| Aspect | Mechanism | Status |
|--------|-----------|--------|
| Tenant propagation | `tenant_id` in PaymentRecorded event | IMPLEMENTED |
| Tenant-scoped lookup | `_scoped()` pattern in repositories | IMPLEMENTED |
| Cross-tenant rejection | tenant_id from fact, not client-supplied | IMPLEMENTED |
| Consumer session isolation | Own DB session per consumer invocation | IMPLEMENTED |

---

## 16. Persistence Design

### 16.1 Existing Tables

| Table | BC | Purpose |
|-------|-----|---------|
| `lesson_entitlements` | Enrollment | Entitlement state |
| `inbox_processed_facts` | Infrastructure | Idempotency state |
| `outbox_entries` | Infrastructure | Event publication |

### 16.2 What I-004 May Require (Pending Sufficiency Condition)

| Table | Purpose | Status |
|-------|---------|--------|
| Group session-configuration lookup | Resolve total_lessons from Group config | OPEN (dependent on sufficiency condition) |
| Invoice state interpretation | How Enrollment uses available invoice financial fact | OPEN (sufficiency interpretation) |

### 16.3 What I-004 Does NOT Require

- New Finance tables
- New Enrollment tables (unless sufficiency condition requires new validation state)
- Schema changes to existing tables

---

## 17. Migration Design

### 17.1 Current Migration Head

`x1y2z3a4b5c6` (I-003 attendance consequences)

### 17.2 I-004 Migration Requirements

**TBD** — dependent on sufficiency condition decisions. Possible scenarios:

1. **No migration needed** if I-004 completes the existing stub without new persistence
2. **Additive migration** if sufficiency condition requires new validation state or Group integration tables

### 17.3 Migration Head Test Chain

19 migration head test files currently assert `x1y2z3a4b5c6`. Any new migration must update these files.

---

## 18. API / Application Impact

### 18.1 What I-004 Does NOT Require

- New API endpoints
- Changes to Finance API
- Changes to Enrollment API
- New application commands
- New application queries

### 18.2 What I-004 May Require

- Updates to `PaymentRecordedConsumer._handle()` (replace stub with sufficiency evaluation)
- Updates to `GroupSessionCountResolver` (replace stub with Group integration)
- Updates to `cross_bc_wiring.py` if factory signature changes

---

## 19. Test Strategy

### 19.1 Test Matrix

| Category | Description | Priority |
|----------|-------------|----------|
| A | PaymentRecorded → entitlement evaluation (happy path, sufficiency satisfied) | P0 |
| B | Idempotent processing (duplicate event_id) | P0 |
| C | Sufficiency condition NOT satisfied → no entitlement created | P0 |
| D | Group session-configuration resolution | P0 |
| E | Tenant isolation (cross-tenant rejection) | P0 |
| F | Multiple PaymentRecorded for same enrollment | P0 |
| G | Payment for non-existent enrollment | P1 |
| H | Payment with CANCELLED invoice state | P1 |
| I | CrossBCEventRouter delivery | P1 |
| J | InboxProcessor idempotency | P1 |
| K | Consumer transaction atomicity | P1 |
| L | Failure atomicity (entitlement evaluation + inbox in same tx) | P1 |
| M | Outbox lifecycle (PENDING → PUBLISHED) | P2 |
| N | Regression: I-002 tests still pass | P0 |
| O | Regression: I-003 tests still pass | P0 |
| P | Regression: Full enrollment domain tests | P0 |

### 19.2 Test Baseline

| Scope | Current | Target |
|-------|---------|--------|
| I-003 certification | 90/90 | 90/90 (no change) |
| I-002 regression | 120/120 | 120/120 (no change) |
| Attendance + Enrollment domain | 113/113 | 113/113 (no change) |

---

## 20. Non-Goals

The following are explicitly OUT OF SCOPE for I-004:

| Item | Reason |
|------|--------|
| Payment reversal → entitlement effect | DEFERRED (SD-026-D) |
| Refund → entitlement effect | DEFERRED (SD-026-D) |
| Invoice cancellation → entitlement effect | DEFERRED |
| Partial payment sufficiency condition | DEFERRED (SD-026-D) |
| Prepayment entitlement quantity | DEFERRED (SD-026-D) |
| SD-017 — Unjustified ABSENT behavior | OPEN (separate governance) |
| SD-034 — Subject-change price difference | GOVERNANCE REQUIRED |
| Billing Account | DEFERRED (SD-038) |
| Payment Allocation | DEFERRED (SD-040) |
| Entitlement expiration / validity | NOT DECIDED |
| Multiple subjects from one payment | NOT DECIDED (SD-010) |
| Enrollment → Finance contract | NOT REQUIRED for V1 |
| Group domain modernization | Separate workstream |
| Finance v1.1 Refunds | Separate governance (ADR-040) |
| Document Engine | Separate governance (ADR-045) |
| Payment amount → lesson count derivation | FORBIDDEN (ADR-047 B1) |

---

## 21. Open Questions

| # | Question | Status | Blocking? |
|---|----------|--------|-----------|
| 1 | **What is the exact sufficiency condition for standard paid entitlement creation?** | **OPEN** | **YES — BLOCKING** |
| 2 | How does Group session-configuration integrate with entitlement creation? | OPEN (technical) | YES (dependent on #1) |
| 3 | What happens when multiple legitimate PaymentRecorded facts relate to the same Enrollment? | OPEN (business) | YES (dependent on #1) |
| 4 | How does invoice state contribute to the sufficiency condition? | OPEN (interpretation) | YES (dependent on #1) |
| 5 | What happens when payment arrives but enrollment doesn't exist? | OPEN (error handling) | NO |
| 6 | What happens when enrollment exists but payment is insufficient? | OPEN (governance) | NO (V1) |
| 7 | Should partial payment create partial entitlement? | DEFERRED (SD-026-D) | NO (V1) |
| 8 | How does prepayment interact with entitlement quantity? | DEFERRED (SD-026-D) | NO (V1) |

---

## 22. Governance Decisions Required

### 22.1 Before Implementation Can Proceed

| # | Decision | Authority | Status |
|---|----------|-----------|--------|
| 1 | Gate 1 principle approval | Architecture Board | **APPROVED** |
| 2 | Integration Contract business-level semantics | Architecture Board | **APPROVED** |
| 3 | **Exact sufficiency condition specification** | **Product Owner / Board** | **OPEN / BLOCKING** |
| 4 | I-004 implementation authorization | Architecture Board | **NOT GRANTED** |

### 22.2 After Implementation (Future Gates)

| # | Decision | Authority | Status |
|---|----------|-----------|--------|
| 5 | Refund → entitlement effect | Board | DEFERRED |
| 6 | Reversal → entitlement effect | Board | DEFERRED |
| 7 | Cancellation → entitlement effect | Board | DEFERRED |
| 8 | Partial payment behavior | Board | DEFERRED |

---

## 23. I-003 Preservation Rule

The following I-003 architecture is PRESERVED and must not be weakened:

| Principle | Evidence |
|-----------|----------|
| Attendance owns attendance truth | AttendanceRecord entity in attendance domain |
| Enrollment owns LessonEntitlement | LessonEntitlement entity in enrollment domain |
| AttendanceConsequence is Enrollment reconciliation state | Entity in enrollment domain |
| Transactional Outbox is producer durability mechanism | OutboxEntry pattern |
| CrossBCEventRouter is cross-BC delivery mechanism | Registered consumers |
| InboxProcessor provides consumer idempotency | InboxProcessedFact pattern |
| Producer and consumer transactions are distinct | Separate DB sessions |
| No distributed transaction | Single-transaction pattern per side |
| No synchronous cross-BC coupling | Async outbox pattern |

---

## 24. Implementation Sequence

**THIS SEQUENCE IS CONDITIONAL. Steps P3+ may not proceed without sufficiency condition ratification and I-004 implementation authorization.**

### Phase 0: Sufficiency Condition Governance (BLOCKING)

| Step | Description | Owner | Status |
|------|-------------|-------|--------|
| G-1 | Gate 1 principle approved | Architecture Board | **DONE** |
| G-2 | Integration Contract business-level semantics approved | Architecture Board | **DONE** |
| G-3 | **Exact sufficiency condition specified and ratified** | **Product Owner / Board** | **OPEN — BLOCKING** |
| G-4 | I-004 implementation authorized | Architecture Board | **NOT GRANTED** |

### Phase 1: Repository Verification (P1) — May proceed after G-3

| Step | Description | Dependency |
|------|-------------|------------|
| P1-1 | Verify PaymentRecorded event contract matches governance decisions | G-1, G-2 |
| P1-2 | Verify PaymentRecordedConsumer stub state | — |
| P1-3 | Verify Group session-configuration availability | G-3 |
| P1-4 | Verify current migration head | — |

### Phase 2: Contract Verification (P2) — May proceed after G-3

| Step | Description | Dependency |
|------|-------------|------------|
| P2-1 | Verify PaymentRecorded carries all approved fields | P1-1 |
| P2-2 | Verify cross-BC wiring registration | P1-2 |
| P2-3 | Verify InboxProcessor idempotency | — |

### Phase 3: Consumer Design (P3) — Requires G-3 + G-4

| Step | Description | Dependency |
|------|-------------|------------|
| P3-1 | Design sufficiency condition evaluation logic | G-3 |
| P3-2 | Design GroupSessionCountResolver integration | G-3, P3-1 |
| P3-3 | Design multiple-payment handling for same enrollment | G-3, P3-1 |
| P3-4 | Implement proper error handling | P3-1 |
| P3-5 | Update PaymentRecordedConsumer._handle() | P3-1, P3-2, P3-3, P3-4 |

### Phase 4: Integration Wiring (P4) — Requires G-3 + G-4

| Step | Description | Dependency |
|------|-------------|------------|
| P4-1 | Update create_enrollment_consumer() factory if needed | P3-5 |
| P4-2 | Verify cross_bc_wiring.py registration | P4-1 |
| P4-3 | End-to-end integration test | P4-2 |

### Phase 5: Tests (P5) — Requires G-3 + G-4

| Step | Description | Dependency |
|------|-------------|------------|
| P5-1 | Write I-004 specific tests (matrix §19) | P3-5 |
| P5-2 | Run I-002 regression (120/120) | P5-1 |
| P5-3 | Run I-003 regression (90/90) | P5-1 |
| P5-4 | Run Attendance + Enrollment domain regression (113/113) | P5-1 |
| P5-5 | Run full suite regression | P5-2, P5-3, P5-4 |

### Phase 6: Certification (P6) — Requires G-3 + G-4

| Step | Description | Dependency |
|------|-------------|------------|
| P6-1 | Static analysis (ruff, mypy) | P5-5 |
| P6-2 | Migration verification | P4-2 |
| P6-3 | Architecture certification | P6-1, P6-2 |
| P6-4 | Produce I-004 certification report | P6-3 |

---

## 25. Acceptance Criteria

| # | Criterion | Measurement |
|---|-----------|-------------|
| 1 | Sufficiency condition ratified by governance | Governance artifact |
| 2 | I-004 implementation authorized by Architecture Board | Authorization record |
| 3 | PaymentRecordedConsumer properly implements sufficiency evaluation | Code review |
| 4 | GroupSessionCountResolver implemented | Code review |
| 5 | Multiple-payment handling matches governance decision | Code review |
| 6 | All I-004 tests pass | pytest output |
| 7 | I-002 regression passes (120/120) | pytest output |
| 8 | I-003 regression passes (90/90) | pytest output |
| 9 | Attendance + Enrollment domain regression passes (113/113) | pytest output |
| 10 | No new pre-existing failures | Full suite comparison |
| 11 | Static analysis clean (ruff, mypy) | Tool output |
| 12 | No cross-BC boundary violations | Architecture review |
| 13 | No distributed transactions | Code review |
| 14 | Idempotency verified | Test evidence |
| 15 | Tenant isolation verified | Test evidence |
| 16 | Finance monetary truth not mutated by Enrollment | Code review |
| 17 | No invented business rules | Governance traceability |

---

## 26. Architecture Certification Criteria

| # | Criterion | Evidence Required |
|---|-----------|-------------------|
| 1 | Finance remains sole owner of monetary truth | Code review |
| 2 | Enrollment remains sole owner of entitlement truth | Code review |
| 3 | No cross-BC repository access | Import analysis |
| 4 | No synchronous BC-to-BC call | Call graph analysis |
| 5 | Producer mutation + outbox atomic | Transaction analysis |
| 6 | Consumer inbox + entitlement evaluation atomic | Transaction analysis |
| 7 | Duplicate facts handled idempotently | Test evidence |
| 8 | Tenant isolation preserved | Test evidence |
| 9 | ADR-047 boundary invariants preserved (no price→session formula) | Governance review |
| 10 | No invented business rules | Governance traceability |
| 11 | Sufficiency condition matches ratified governance | Governance traceability |
| 12 | PaymentRecorded treated as triggering fact, not unconditional command | Code review |

---

## 27. Final Status

**PLAN — REVISION 1 — GOVERNANCE FOUNDATION APPROVED; SUFFICIENCY CONDITION BLOCKING**

### Corrected Governance State

| Gate | Status |
|------|--------|
| Gate 1: "Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules." | **APPROVED** |
| Integration Contract business-level semantics (Q1–Q11) | **APPROVED** |
| **Exact sufficiency condition for standard paid entitlement creation** | **OPEN / BLOCKING** |
| I-004 implementation authorization | **NOT GRANTED** |

### What Has Been Approved

1. The governance foundation is complete: Gate 1 and Integration Contract Governance are APPROVED
2. The ownership model is fixed: Finance owns monetary truth, Enrollment owns entitlement truth
3. The business-level contract is approved: payment existence, enrollment association, invoice financial state cross the boundary
4. The semantic model is approved: PaymentRecorded is a triggering financial fact, not an unconditional command
5. The invariants are approved: duplicates must not cause duplicate truth; failure must not cause permanent divergence

### What Remains BLOCKING

The **exact sufficiency condition** for standard paid entitlement creation is OPEN. This is the sole governance blocker.

**What must be determined:**
- Under what precise conditions does a PaymentRecorded fact result in LessonEntitlement creation?
- How does invoice state contribute to the sufficiency evaluation?
- How are multiple PaymentRecorded facts for the same enrollment interpreted?
- How does Group session-configuration integrate with the entitlement-creation rule?

**What must NOT be invented in the technical plan:**
- The sufficiency condition itself
- Payment amount → lesson count derivation (FORBIDDEN by ADR-047 B1)
- Partial payment behavior (DEFERRED by SD-026-D)
- Prepayment quantity rules (DEFERRED by SD-026-D)

---

**Document version:** 1.0 (Revision 1)
**Author:** hawiyat-composer v2.0
**Date:** 2026-09-14
**Status:** PLAN — REVISION 1 — GOVERNANCE FOUNDATION APPROVED; SUFFICIENCY CONDITION BLOCKING
**Next action:** Ratify the exact sufficiency condition for standard paid entitlement creation, then grant I-004 implementation authorization.
