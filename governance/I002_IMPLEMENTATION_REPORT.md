# I-002 Implementation Report — Finance → Enrollment Integration

**Date:** 2026-09-14
**Status:** COMPLETE
**Scope:** Standard paid-entitlement path only (ADR-047 SD-026-A/B/C)

---

## A. Summary

I-002 establishes the Finance → Enrollment integration for lesson entitlement creation. When a payment is recorded in Finance BC, the Enrollment BC creates a LessonEntitlement for the relevant subject enrollment. The integration uses the transactional outbox pattern (I-001) for reliable cross-BC event delivery and the InboxProcessor for idempotent consumer processing.

**Key governance alignment:**
- ADR-046 (RATIFIED): Enrollment BC owns Lesson Entitlement
- ADR-047 (RATIFIED): SD-026-A/B/C approved — standard paid-entitlement path
- Gate 1 (APPROVED): Finance establishes authoritative financial facts; Enrollment determines entitlement state

---

## B. Files Modified

| File | Phase | Change |
|------|-------|--------|
| `backend/app/domains/finance/events/payment_recorded.py` | P1 | Added `enrollment_id: str` field, `event_version: int = 2` |
| `backend/app/domains/finance/entities/payment.py` | P1 | Added `enrollment_id` parameter to `Payment.create()` |
| `backend/app/application/finance/handlers.py` | P2/P8 | Added `contracts` repo, `_resolve_enrollment_id()`, `payment_recorded_consumer` optional param, `_invoke_enrollment_consumer()` |
| `backend/app/api/v1/finance.py` | P9 | Wired `OutboxEventPublisher`, `InboxProcessor`, `PaymentRecordedConsumer` |
| `backend/app/domains/shared/identifier.py` | P3 | Added `LessonEntitlementId` |
| `backend/tests/domains/finance/test_finance_domain.py` | P1 | Updated `_payment()` helper, added assertions |
| `backend/tests/application/finance/test_finance_application.py` | P2 | Updated all `RecordPaymentHandler()` calls |
| `backend/tests/application/finance/test_refund_application.py` | P2 | Updated all `RecordPaymentHandler()` calls |

---

## C. Files Created

| File | Phase | Purpose |
|------|-------|---------|
| `backend/app/domains/enrollment/entities/lesson_entitlement.py` | P3 | LessonEntitlement entity |
| `backend/app/domains/enrollment/repositories/lesson_entitlement_repository.py` | P4 | Repository ABC |
| `backend/app/infrastructure/persistence/enrollment/lesson_entitlement_table.py` | P6 | SQLAlchemy table definition |
| `backend/app/infrastructure/persistence/enrollment/lesson_entitlement_mapper.py` | P6 | Domain ↔ row mapping |
| `backend/app/infrastructure/persistence/enrollment/lesson_entitlement_repository.py` | P6 | SQLAlchemy repository |
| `backend/app/application/enrollment/payment_recorded_consumer.py` | P7 | Consumer handler |
| `backend/alembic/versions/w1a2b3c4d5e6_i002_lesson_entitlements.py` | P5 | Migration |
| `backend/tests/domains/enrollment/test_lesson_entitlement_domain.py` | P10 | Domain tests |
| `backend/tests/application/enrollment/test_payment_recorded_consumer.py` | P10 | Consumer tests |

---

## D. Architecture Decisions

### D.1 PaymentRecorded v2 (enrichment, not new fact)

The `PaymentRecorded` event gained `enrollment_id: str` and `event_version: 2`. This is event-contract alignment with DOMAIN_EVENT_CATALOG, not a new business fact. The enrichment follows TEACH-002 additive-field convention.

### D.2 Correlation chain

Finance resolves enrollment correlation via: `Payment → Invoice (contract_id NOT NULL) → FinancialContract (enrollment_id NOT NULL)`. The chain is structurally guaranteed by production schema constraints.

### D.3 Atomic outbox persistence

`OutboxEventPublisher` and `SessionUnitOfWork` share the same `db: Session`. Business state + outbox fact committed atomically. No partial publication possible.

### D.4 Synchronous consumer invocation

The `PaymentRecordedConsumer` is invoked synchronously within the same transaction as the payment recording. This is correct for I-002 minimum scope (standard paid-entitlement path). The consumer uses `InboxProcessor` for idempotent processing.

### D.5 Group session count resolver

`GroupSessionCountResolver` is a stub interface returning 8 (SD-002 business example). Full Group BC integration is deferred to a future integration gate.

---

## E. Test Results

| Test Suite | Count | Status |
|------------|-------|--------|
| I-002 domain tests | 10 | ✅ PASSED |
| I-002 consumer tests | 7 | ✅ PASSED |
| Finance domain tests | 30+ | ✅ PASSED |
| Finance application tests | 40+ | ✅ PASSED |
| **Total I-002 + Finance** | **93** | **✅ ALL PASSED** |
| Full domain + application suite | 2632 | ✅ ALL PASSED (4 skipped) |

---

## F. Governance Boundary Verification

| Constraint | Status |
|------------|--------|
| Standard paid-entitlement path only (SD-026-A/B/C) | ✅ Verified |
| No deferred/open paths (SD-026-D, SD-017, SD-034, GD-1) | ✅ Not touched |
| No attendance consumption | ✅ Not in scope |
| No group/subject change transfer | ✅ Not in scope |
| PaymentRecorded is the authoritative fact (no PaymentConfirmed) | ✅ Verified |
| Finance owns monetary truth (ADR-035) | ✅ Preserved |
| Enrollment owns Lesson Entitlement (ADR-046) | ✅ Preserved |
| Group owns configuration inputs (ADR-044) | ✅ Preserved |
| No Application → Infrastructure import leaks | ✅ Verified |

---

## G. Migration

**File:** `alembic/versions/w1a2b3c4d5e6_i002_lesson_entitlements.py`

**Table:** `lesson_entitlements`

| Column | Type | Nullable | Notes |
|--------|------|----------|-------|
| id | String(36) | NO | PK |
| tenant_id | String(36) | NO | ADR-027 |
| enrollment_id | String(36) | NO | SD-013/SD-014 |
| total_lessons | Integer | NO | ADR-047 R-1 |
| consumed_lessons | Integer | NO | Default 0 |
| version | Integer | NO | Optimistic concurrency |
| created_at | DateTime(tz) | NO | Server default |
| updated_at | DateTime(tz) | NO | Server default |

**Constraints:**
- `uq_lesson_entitlements_enrollment_id` — SD-013/SD-014: at most one entitlement per enrollment

**Indexes:**
- `ix_lesson_entitlements_tenant_id`
- `ix_lesson_entitlements_enrollment_id`

**Downgrade:** `op.drop_table("lesson_entitlements")`

---

## H. Known Limitations (Deferred)

| Item | Status | Reference |
|------|--------|-----------|
| Group session count resolver | Stub (returns 8) | ADR-047 R-1, deferred |
| Attendance consumption | Not in scope | SD-015, deferred |
| Group change transfer | Not in scope | SD-031, deferred |
| Subject change transfer | Not in scope | SD-033, deferred |
| Carry-over | Not in scope | SD-022/SD-023, deferred |
| Partial payment behavior | Not in scope | SD-026-D, deferred |
| Discount/refund effects | Not in scope | ND-2/ND-3, deferred |

---

## I. Event Contract

**PaymentRecorded v2 payload:**

```python
@dataclass(frozen=True, kw_only=True)
class PaymentRecorded(DomainEvent):
    payment_id: str
    tenant_id: str
    invoice_id: str
    enrollment_id: str      # NEW in v2 (I-002)
    amount: Decimal
    method: str
    reference: str | None
    paid_at: datetime
    event_version: int = 2  # Bumped from 1 (I-002)
```

---

## J. Do NOT Start I-003

Per the implementation authorization: "Do NOT start I-003 or any other integration automatically." This report concludes I-002. I-003 requires separate authorization.
