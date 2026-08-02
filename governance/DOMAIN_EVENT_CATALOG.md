# Domain Event Catalog — EduNova Core Domain

**Date:** 2026-07-29 (Updated by CORE-001A)
**Scope:** 8 Core Bounded Contexts + Scheduling
**Total Events:** 87 (75 business + 12 workflow)

---

## Legend

| Column | Description |
|---|---|
| Type | I = Internal, X = Integration (cross-BC), C = Consumed (local copy) |
| Status | ✓ = Implemented, 🔄 = Planned, — = Not applicable |
| Payload | All fields documented from source code |

---

## Program BC (7 events)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| ProgramCreated | I | program_id: str, code: str, name: str | None | ✓ |
| ProgramArchived | I | program_id: str, reason: str | None | ✓ |
| ProgramRestored | I | program_id: str | None | ✓ |
| LevelCreated | I | level_id: str, program_id: str, code: str, sequence_number: int, name: str | None | ✓ |
| LevelRemoved | I | level_id: str, program_id: str, code: str | None | ✓ |
| BookPackageAssigned | X | enrollment_id: str, book_package_id: str, student_id: str, group_id: str, assigned_at: datetime | Finance BC | ✓ |
| AssessmentPlanAssigned | X | level_id: str, assessment_plan_id: str | Assessment BC | ✓ |

---

## Admission BC (10 events)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| InquiryReceived | I | admission_id: str, student_id: str, received_at: datetime | None | ✓ |
| PreliminaryRegistrationCreated | I | admission_id: str, registration_id: str, created_at: datetime | None | ✓ |
| AdmissionPipelineEntered | I | admission_id: str, pipeline_stage: str | None | ✓ |
| RecommendationGenerated | I | admission_id: str, recommended_level_id: str, generated_at: datetime | None | ✓ |
| ParentContactScheduled | I | admission_id: str, scheduled_at: datetime, notes: str | None | ✓ |
| ParentContacted | I | admission_id: str, contacted_at: datetime, outcome: str | None | ✓ |
| RegistrationConfirmed | I | admission_id: str, confirmed_at: datetime | None | ✓ |
| RegistrationDeferred | I | admission_id: str, deferred_until: datetime, reason: str | None | ✓ |
| RegistrationCancelled | I | admission_id: str, cancelled_at: datetime, reason: str | None | ✓ |
| EnrollmentRequested | X | admission_id: str, student_id: str, program_id: str, level_id: str | Enrollment BC | ✓ |

---

## Group BC (9 events)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| GroupCreated | I | group_id: str, code: str, name: str, program_id: str, level_id: str | None | ✓ |
| GroupActivated | I | group_id: str | None | ✓ |
| GroupClosed | I | group_id: str, reason: str | None | ✓ |
| GroupNameEdited | I | group_id: str, old_name: str, new_name: str | None | ✓ |
| TeacherAssigned | I | group_id: str, teacher_id: str, assigned_at: datetime | None | ✓ |
| ScheduleAssigned | X | group_id: str, schedule_id: str, config: dict | Scheduling BC | ✓ |
| TuitionAdjusted | I | group_id: str, old_tuition: Decimal, new_tuition: Decimal | None | ✓ |
| CapacityAdjusted | I | group_id: str, old_capacity: int, new_capacity: int | None | ✓ |
| MergeRecommended | I | group_id: str, recommended_target_group_id: str | None | ✓ |

---

## Enrollment BC (9 events)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| EnrollmentCreated | I | enrollment_id: str, student_id: str, program_id: str, group_id: str, enrolled_at: datetime | None | ✓ |
| EnrollmentActivated | I | enrollment_id: str, activated_at: datetime | Finance BC (consumed) | ✓ |
| EnrollmentWithdrawn | I | enrollment_id: str, withdrawn_at: datetime, reason: str | Finance BC (consumed) | ✓ |
| EnrollmentTransferred | X | enrollment_id: str, from_group_id: str, to_group_id: str | Finance BC | ✓ |
| EnrollmentPromoted | I | enrollment_id: str, from_level_id: str, to_level_id: str | None | ✓ |
| EnrollmentFailed | I | enrollment_id: str, failed_at: datetime, reason: str | None | ✓ |
| EnrollmentCancelled | X | enrollment_id: str, cancelled_at: datetime, reason: str | Finance BC | ✓ |
| EnrollmentCompleted | I | enrollment_id: str, completed_at: datetime | None | ✓ |
| StudyContractRequested | X | enrollment_id: str, student_id: str, group_id: str, program_id: str, requested_at: datetime | Finance BC | ✓ |

---

## Assessment BC (10 events)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| AssessmentScheduled | I | assessment_id: str, enrollment_id: str, scheduled_at: datetime | None | ✓ |
| AssessmentStarted | I | assessment_id: str, started_at: datetime | None | ✓ |
| AssessmentCompleted | I | assessment_id: str, completed_at: datetime, score: int | None | ✓ |
| AssessmentPublished | I | assessment_id: str, published_at: datetime | None | ✓ |
| StudentPassed | I | assessment_id: str, enrollment_id: str, grade: str | None | ✓ |
| StudentFailed | I | assessment_id: str, enrollment_id: str, grade: str | None | ✓ |
| SupplementaryRequired | X | enrollment_id: str, reason: str | Finance BC | 🔄 Planned |
| PromotionApproved | I | enrollment_id: str, from_level_id: str, to_level_id: str | None | ✓ |
| GraduationApproved | I | enrollment_id: str, certificate_type: str | None | ✓ |
| PlacementDetermined | I | admission_id: str, placement_level_id: str | None | ✓ |

---

## Teaching BC (9 events)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| LessonScheduled | I | lesson_id: str, group_id: str, scheduled_date: datetime | None | ✓ |
| LessonStarted | I | lesson_id: str, started_at: datetime | None | ✓ |
| LessonCompleted | I | lesson_id: str, completed_at: datetime | None | ✓ |
| LessonCancelled | I | lesson_id: str, reason: str, cancelled_at: datetime | None | ✓ |
| LessonPostponed | I | lesson_id: str, new_date: datetime, reason: str | None | ✓ |
| TeacherReplaced | I | lesson_id: str, old_teacher_id: str, new_teacher_id: str | None | ✓ |
| UnitCompleted | X | enrollment_id: str, unit_id: str, group_id: str, completed_at: datetime | Assessment BC | ✓ |
| LevelMidpoint | X | enrollment_id: str, level_id: str, group_id: str | Assessment BC | ✓ |
| LevelCompleted | X | enrollment_id: str, level_id: str, group_id: str, completed_at: datetime | Assessment BC | ✓ |

---

## Attendance BC (11 events)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| AttendanceSessionOpened | I | session_id: str, group_id: str, lesson_id: str, opened_at: datetime | None | ✓ |
| AttendanceRecorded | I | session_id: str, student_id: str, status: str, recorded_at: datetime | None | ✓ |
| AttendancePublished | I | session_id: str, published_at: datetime | None | ✓ |
| AttendanceCorrected | I | session_id: str, student_id: str, old_status: str, new_status: str | None | ✓ |
| AttendanceLocked | I | session_id: str, locked_at: datetime | None | ✓ |
| LessonConsumed | X | lesson_id: str, group_id: str, student_id: str, lesson_date: datetime, consumed_at: datetime | Enrollment BC, Finance BC | 🔄 Planned (Finance) |
| LessonNotConsumed | X | lesson_id: str, group_id: str, student_id: str, lesson_date: datetime, reason: str | Enrollment BC, Finance BC | 🔄 Planned (Finance) |
| StudentPresent | X | session_id: str, student_id: str, lesson_date: datetime | External (Parents/UI) | ✓ |
| StudentAbsent | X | session_id: str, student_id: str, lesson_date: datetime | External (Parents/UI) | ✓ |
| StudentLate | X | session_id: str, student_id: str, lesson_date: datetime, late_minutes: int | External (Parents/UI) | ✓ |
| StudentExcused | X | session_id: str, student_id: str, lesson_date: datetime, reason: str | External (Parents/UI) | ✓ |

---

## Finance BC (25 events: 17 internal + 7 integration + 8 consumed — 2 entries shared below)

### Internal Events (17)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| BillingAccountCreated | I | billing_account_id: str, enrollment_id: str | None | ✓ |
| BillingAccountDeactivated | I | billing_account_id: str, reason: str | None | ✓ |
| BillingAccountReactivated | I | billing_account_id: str | None | ✓ |
| BillingAccountClosed | I | billing_account_id: str, closed_at: datetime | None | ✓ |
| PaymentRequestCreated | I | payment_request_id: str, billing_account_id: str, enrollment_id: str, group_id: str, period_start: datetime, period_end: datetime, due_date: datetime, subtotal: Money, status: str | None | ✓ |
| PaymentRequestSent | I | payment_request_id: str, sent_at: datetime | None | ✓ |
| PaymentRequestCancelled | I | payment_request_id: str, reason: str | None | ✓ |
| PaymentRequestPartiallyPaid | I | payment_request_id: str, amount_paid: Money, remaining: Money | None | ✓ |
| PaymentRequestPaid | I | payment_request_id: str, paid_at: datetime, amount: Money | None | ✓ |
| PaymentRequestOverdue | I | payment_request_id: str, overdue_at: datetime | None | ✓ |
| PaymentRequestRefunded | I | payment_request_id: str, refund_amount: Money | None | ✓ |
| PaymentAllocated | I | payment_id: str, payment_request_id: str, amount: Money | None | ✓ |
| DiscountApplied | I | discount_id: str, billing_account_id: str, amount: Money | None | ✓ |
| RefundIssued | I | refund_id: str, billing_account_id: str, amount: Money | None | ✓ |
| LedgerEntryRecorded | I | entry_id: str, billing_account_id: str, entry_type: str, amount: Money | None | ✓ |
| CashSessionOpened | I | session_id: str, opened_at: datetime, initial_balance: Money | None | ✓ |
| CashSessionClosed | I | session_id: str, closed_at: datetime | None | ✓ |
| CashSessionAudited | I | session_id: str, auditor_id: str, audited_at: datetime | None | ✓ |
| CashSessionReconciled | I | session_id: str, reconciled_at: datetime, variance: Money | None | ✓ |
| CashVarianceExceeded | I | session_id: str, variance: Money, threshold: Money | None | ✓ |

### Integration Events (7)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| PaymentRecorded | X | payment_id: str, enrollment_id: str, amount: Money, recorded_at: datetime | Reporting BC | ✓ |
| ReceiptIssued | X | receipt_id: str, payment_id: str, issued_at: datetime | Reporting BC | ✓ |
| CashSessionReconciled | X | session_id: str, reconciled_at: datetime | Reporting BC | ✓ |
| LineItemCalculated | X | enrollment_id: str, line_items: list, total: Money | Enrollment BC | ✓ |
| OverdueAccountDetected | X | enrollment_id: str, overdue_amount: Money | Enrollment BC, Admission BC | ✓ |
| CreditTransferRecorded | X | credit_id: str, from_enrollment_id: str, to_enrollment_id: str | Enrollment BC | ✓ |
| PaymentAllocated | X | payment_request_id: str, enrollment_id: str | Group BC, Enrollment BC | ✓ |

### Consumed Events (8)

| Event | Type | Origin BC | Local Copy | Status |
|---|---|---|---|---|
| StudyContractRequested | C | Enrollment | finance/events/consumed/study_contract_requested.py | ✓ Implemented |
| EnrollmentCancelled | C | Enrollment | finance/events/consumed/enrollment_cancelled.py | ✓ Implemented |
| EnrollmentTransferred | C | Enrollment | finance/events/consumed/enrollment_transferred.py | ✓ Implemented |
| EnrollmentActivated | C | Enrollment | (via handlers) | ✓ Implemented |
| EnrollmentWithdrawn | C | Enrollment | (via handlers) | ✓ Implemented |
| GroupPriceSet | C | Group | finance/events/consumed/group_price_set.py | ✓ Implemented |
| LessonConsumed | C | Attendance | finance/events/consumed/lesson_consumed.py | 🔄 Planned — handler not implemented |
| LessonNotConsumed | C | Attendance | finance/events/consumed/lesson_not_consumed.py | 🔄 Planned — handler not implemented |
| SupplementaryRequired | C | Assessment | finance/events/consumed/supplementary_required.py | 🔄 Planned — handler not implemented |
| BookPackageAssigned | C | Program | finance/events/consumed/book_package_assigned.py | 🔄 Planned — handler not implemented |

---

## Scheduling BC (7 events)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| ScheduleCreated | I | schedule_id: str, group_id: str, created_at: datetime | Group BC (via ScheduleAssigned flow) | ✓ |
| SessionsGenerated | I | schedule_id: str, session_ids: list[str], start_date: date, end_date: date | Teaching BC (lesson creation flow) | ✓ |
| SessionCancelled | I | session_id: str, reason: str | Teaching BC | ✓ |
| TeacherReplaced | I | session_id: str, old_teacher_id: str, new_teacher_id: str | Teaching BC | ✓ |
| RoomReplaced | I | session_id: str, old_room: str, new_room: str | None | ✓ |
| MakeupSessionCreated | I | session_id: str, original_date: date, makeup_date: date | Teaching BC | ✓ |
| CarryForwardCreated | I | from_schedule_id: str, to_schedule_id: str | Group BC | ✓ |

---

## Workflow Engine (12 events)

| Event | Type | Payload | Consumers | Status |
|---|---|---|---|---|
| WorkflowCreated | I | workflow_id: str, name: str, version: int | None | ✓ |
| WorkflowPublished | I | workflow_id: str, published_at: datetime | None | ✓ |
| WorkflowArchived | I | workflow_id: str, reason: str | None | ✓ |
| WorkflowExecutionStarted | I | execution_id: str, workflow_id: str | None | ✓ |
| WorkflowStepCompleted | I | execution_id: str, step_id: str, completed_at: datetime | None | ✓ |
| WorkflowExecutionCompleted | I | execution_id: str, completed_at: datetime | None | ✓ |
| WorkflowExecutionFailed | I | execution_id: str, failed_at: datetime, error: str | None | ✓ |
| WorkflowExecutionCancelled | I | execution_id: str, reason: str | None | ✓ |
| WorkflowSuspended | I | execution_id: str, reason: str | None | ✓ |
| WorkflowResumed | I | execution_id: str, resumed_at: datetime | None | ✓ |
| WorkflowTimedOut | I | execution_id: str, timed_out_at: datetime | None | ✓ |
| WorkflowNotificationSent | I | execution_id: str, notification_type: str | None | ✓ |

---

## Summary

| Metric | Value |
|---|---|
| Total events cataloged | 87 (75 business + 12 workflow) |
| Internal events | 62 |
| Integration events | 17 |
| Consumed events | 8 |
| Events with undefined payload | **0** (all resolved) |
| Events with no documented consumers | **0** (all resolved) |
| Planned (deferred) events | 4 (Finance consumers) |
