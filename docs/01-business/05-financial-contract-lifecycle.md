# Financial Contract Lifecycle

Version: 1.0

Status: Draft

Owner: EduNova Team

Last Updated: 2026-07-22

---

# 1. Purpose

This document defines the complete lifecycle of a Financial Contract inside EduNova ERP.

A Financial Contract represents the commercial agreement between the educational institution and the student for one Enrollment.

The Financial Contract defines what the student should pay, when payments are due, available discounts, installment plans, and refund policies.

Payments are executions of the Financial Contract.

---

# 2. Definition

One Enrollment

↓

One Financial Contract

↓

One Payment Plan

↓

Many Invoices

↓

Many Payments

The Financial Contract is created automatically when an Enrollment is approved.

---

# 3. Core Principle

Financial information belongs to the Enrollment.

It never belongs directly to the Student.

Example

Ahmed studies:

English

↓

Enrollment A

↓

Contract A

French

↓

Enrollment B

↓

Contract B

Each contract is completely independent.

---

# 4. Contract Components

Every Financial Contract contains

Base Price

Currency

Discount Policy

Scholarship

Registration Fee

Learning Materials Fee

Payment Plan

Installment Rules

Refund Policy

Late Payment Policy

Contract Status

Timeline

Workflow

---

# 5. Contract Creation

A contract is created

Immediately

or

Later

depending on academy configuration.

Possible triggers

Enrollment Approved

↓

Generate Financial Contract

↓

Generate Payment Plan

↓

Generate First Invoice

↓

Wait Payment

---

# 6. Contract Status

Draft

↓

Pending Approval

↓

Active

↓

Paused

↓

Completed

↓

Cancelled

↓

Refunded

↓

Archived

---

# 7. Pricing

The final amount may consist of

Course Price

Registration Fee

Books

Learning Materials

Exams

Certificates

Administrative Fees

Other Charges

The academy decides which items apply.

---

# 8. Discounts

Supported discount types

Percentage

Fixed Amount

Early Registration

Sibling Discount

Employee Discount

Scholarship

Promotional Campaign

Voucher

Each discount must be stored separately.

History must never be lost.

---

# 9. Scholarships

Scholarships may cover

100%

75%

50%

25%

or any custom percentage.

Scholarships affect the final contract value.

---

# 10. Payment Plans

The academy may define

Cash

Monthly

Weekly

Per Session

Custom Installments

Every Payment Plan generates one or more invoices.

---

# 11. Invoices

Invoices are generated automatically.

Each invoice contains

Due Date

Amount

Remaining Balance

Status

Invoice Number

Invoices may be regenerated if the contract changes.

Historical invoices remain preserved.

---

# 12. Payments

Payments are linked to invoices.

Supported payment methods

Cash

Bank Transfer

Card

Online Payment

Wallet

Cheque

Multiple partial payments are supported.

---

# 13. Outstanding Balance

Remaining Balance is calculated automatically.

Contract

↓

Invoices

↓

Payments

↓

Outstanding Balance

---

# 14. Late Payments

Late payments may generate

Reminder

Penalty

Administrative Workflow

Blocking Rules

The academy decides the policy.

---

# 15. Refunds

Refunds may occur

Before Course Starts

During Course

After Cancellation

Refund calculations follow academy policy.

Every refund is auditable.

---

# 16. Contract Modification

The contract may be modified because of

Changing Group

Changing Program

Changing Price

Applying Discount

Removing Discount

Scholarship Approval

Administrative Decision

Every modification creates a new timeline event.

---

# 17. Enrollment Pause

Pausing an Enrollment does not automatically cancel the Financial Contract.

Possible academy policies

Continue Payments

Pause Installments

Recalculate Schedule

The policy is configurable.

---

# 18. Enrollment Cancellation

Cancellation does not delete the Financial Contract.

Possible outcomes

Close Contract

Issue Refund

Generate Outstanding Balance

Archive Contract

History remains permanent.

---

# 19. Repeat Level

When a student repeats a level

The academy may

Reuse Existing Contract

Create New Contract

Charge Difference

Apply Discount

The policy is configurable.

---

# 20. Teacher Change

Changing teacher never affects the Financial Contract.

---

# 21. Group Change

Changing group normally does not affect the Financial Contract.

If group pricing differs

The academy may

Adjust Contract

Generate Adjustment Invoice

Issue Credit Note

This behavior is configurable.

---

# 22. Timeline

Contract Created

Discount Applied

Invoice Generated

Payment Received

Payment Failed

Reminder Sent

Refund Issued

Contract Updated

Contract Closed

---

# 23. Events

contract.created

contract.updated

invoice.generated

payment.received

payment.failed

refund.issued

contract.closed

---

# 24. Business Rules

Each Enrollment owns one Financial Contract.

A Student may have multiple Financial Contracts.

Payments never belong directly to Students.

Invoices belong to Contracts.

Payments belong to Invoices.

Refunds belong to Contracts.

Historical contracts are immutable.

Contracts are never deleted.

---

# 25. Related Modules

Enrollment

Finance

Invoices

Payments

Workflow

Timeline

Notification

Reporting

Audit