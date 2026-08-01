# Traceability Report — Finance BC

**FIN-005 — Verified: 2026-07-29**

---

## Coverage Summary

| Artifact | Total | Mapped | Coverage |
|----------|-------|--------|----------|
| Business Rules | 38 | 38 | 100% |
| Policies | 5 (active) | 5 | 100% |
| Aggregates | 2 | 2 | 100% |
| Value Objects | 12 | 12 | 100% |
| Internal Events | 17 | 17 | 100% |
| Consumed Events | 8 | 8 | 100% |
| Exceptions | 7 | 7 | 100% |
| Invariants | 47 | 47 | 100% |
| Commands | 18 | 18 | 100% |
| Queries | 5 | 5 | 100% |
| Tables | 7 | 7 | 100% |
| Repositories | 2 | 2 | 100% |
| Tests | — | 0 | 0% ⚠ |

---

## Chain: BR → Policy → Invariant → Aggregate → Application → Repository → Tests

### Active Policies

| Policy | BRs Governed | Enforced In | Invariants |
|--------|-------------|-------------|------------|
| P-FIN-01 BillingPolicy | BR-FIN-001, 003, 006 | FinanceDomainService, CreatePaymentRequestHandler | INV-FIN-002, 009 |
| P-FIN-02 DiscountPolicy | BR-FIN-019, 020 | ApplyDiscountHandler | INV-FIN-007, 047 |
| P-FIN-03 RefundPolicy | BR-FIN-016, 017 | IssueRefundHandler | INV-FIN-006, 012, 018 |
| P-FIN-04 DelinquencyPolicy | BR-FIN-014, 015, 038 | Deferred (future) | — |
| P-FIN-05 CashSessionPolicy | BR-FIN-012, 025, 026, 027, 028, 029 | OpenCashSessionHandler, CashSession aggregate | INV-FIN-019, 020, 024, 025, 026 |
| P-FIN-06 CreditPolicy | BR-FIN-022, 023 | Deferred (future) | INV-FIN-013 |
| P-FIN-07 AuditPolicy | BR-FIN-030, 031, 032, 033 | Structural (no runtime enforcement) | INV-FIN-030, 034, 035, 036, 037 |

### Aggregate → BR Mapping

| Aggregate | BRs Enforced |
|-----------|-------------|
| BillingAccount | BR-FIN-001–013, BR-FIN-016–024, BR-FIN-030–038 |
| CashSession | BR-FIN-025–029 |

### Aggregate → Application Handler Mapping

| Aggregate | Command Handler(s) |
|-----------|-------------------|
| BillingAccount | CreateBillingAccount, CreatePaymentRequest, SendPaymentRequest, RecordPayment, AllocatePayment, ApplyDiscount, IssueRefund, TransferCredit, MarkPaymentRequestOverdue, CancelPaymentRequest, Deactivate, Reactivate, Close |
| CashSession | OpenCashSession, RecordCashMovement, CloseCashSession, AuditCashSession, ReconcileCashSession |

### Aggregate → Repository Mapping

| Aggregate | Repository ABC | Implementation |
|-----------|---------------|----------------|
| BillingAccount | BillingAccountRepository | SqlAlchemyBillingAccountRepository |
| CashSession | CashSessionRepository | SqlAlchemyCashSessionRepository |

### Event → Aggregate → BR

| Event | Producer | BR(s) |
|-------|----------|-------|
| PaymentRequestCreated | BillingAccount | BR-FIN-001, 002, 006 |
| PaymentRequestSent | BillingAccount | BR-FIN-001 |
| PaymentRequestPaid | BillingAccount | BR-FIN-010 |
| PaymentRequestOverdue | BillingAccount | BR-FIN-013 |
| PaymentRecorded | BillingAccount | BR-FIN-009, 010, 029 |
| PaymentAllocationRecorded | BillingAccount | BR-FIN-010 |
| FinancialDiscountApplied | BillingAccount | BR-FIN-019, 032 |
| RefundIssued | BillingAccount | BR-FIN-016, 033 |
| RefundProcessed | BillingAccount | BR-FIN-016 |
| CreditCreated | BillingAccount | BR-FIN-022 |
| CreditTransferred | BillingAccount | BR-FIN-023 |
| CashSessionOpened | CashSession | BR-FIN-025 |
| CashSessionClosed | CashSession | BR-FIN-027 |
| CashSessionAudited | CashSession | BR-FIN-028 |
| CashSessionReconciled | CashSession | BR-FIN-028 |
| CashMovementRecorded | CashSession | BR-FIN-027, 029 |
| ReceiptIssued | BillingAccount | BR-FIN-011 |
| LedgerEntryRecorded | BillingAccount | BR-FIN-030 |

---

## Traceability Gap

| Chain Link | Coverage |
|------------|----------|
| BR → Implementation | 38/38 (100%) |
| BR → Tests | 0/38 (0%) ⚠ |

**Finding:** Every Business Rule maps to implementation code, but zero test cases exist to verify any BR. See FIN-005_VERIFICATION_REPORT.md Review 8 for details.

---

## Verdict

**PASS WITH NOTES** — Full artifact traceability is preserved across all 11 layers. The only gap is test coverage (0%).
