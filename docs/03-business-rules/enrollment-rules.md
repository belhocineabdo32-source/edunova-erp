# Enrollment Business Rules

Version: 1.0

Status: Approved

Owner: EduNova Team

Domain: Enrollment

Last Updated: 2026-07-22

---

# Purpose

This document defines all business rules governing the Enrollment Domain.

Every Enrollment Service, Workflow, API, Validation, and Test must comply with these rules.

---

# BR-0001

Title

A Student may have multiple Enrollments.

Description

A student can study more than one subject simultaneously.

Example

Ahmed

English

French

Mathematics

Three active enrollments are allowed.

---

# BR-0002

Title

Only one active Enrollment per Subject.

Description

A student cannot have two active enrollments for the same subject.

Allowed

Ahmed

English → Active

French → Active

Rejected

Ahmed

English → Active

English → Active

Exception

The previous enrollment must first become

Completed

Cancelled

Transferred

Archived

---

# BR-0003

Title

Every Enrollment belongs to exactly one Student.

Description

Enrollment cannot exist without a Student.

Deletion of Student is prohibited while enrollments exist.

---

# BR-0004

Title

Every Enrollment belongs to exactly one Subject.

Description

Changing the Subject after activation is prohibited.

If a student changes subject

A new Enrollment must be created.

---

# BR-0005

Title

Every Enrollment belongs to exactly one Program.

Description

Program changes are only allowed before activation.

After activation

Create a new Enrollment if necessary.

---

# BR-0006

Title

Every Enrollment belongs to one active Group.

Description

Students always study inside Groups.

An Enrollment without a Group is allowed only while waiting for placement.

---

# BR-0007

Title

Late Enrollment is allowed.

Description

Students may join a Group after the learning process has started.

Business decision belongs to academy policy.

---

# BR-0008

Title

Group Transfer preserves history.

Description

Changing Group never deletes previous records.

History includes

Attendance

Timeline

Teacher Assignments

Progress

Reports

---

# BR-0009

Title

Enrollment owns Academic Progress.

Description

Progress belongs to Enrollment.

Never to Student.

---

# BR-0010

Title

Enrollment owns Attendance.

Description

Attendance always belongs to Enrollment.

Attendance history is immutable.

---

# BR-0011

Title

Enrollment owns Evaluations.

Description

All evaluations belong to the Enrollment.

Exam history is permanent.

---

# BR-0012

Title

Enrollment owns one Financial Contract.

Description

Financial information never belongs directly to Student.

Each Enrollment has one active Financial Contract.

---

# BR-0013

Title

Enrollment may be Paused.

Description

Pause does not remove

Attendance

Payments

Timeline

History

Progress

Enrollment status changes only.

---

# BR-0014

Title

Paused Enrollment may Resume.

Description

Learning continues from the previous state.

History is preserved.

---

# BR-0015

Title

Enrollment Completion preserves history.

Description

Completed enrollments remain searchable forever.

Deletion is prohibited.

---

# BR-0016

Title

Enrollment Cancellation never deletes financial information.

Description

Invoices

Payments

Contracts

remain permanent.

---

# BR-0017

Title

Teacher Replacement does not affect Enrollment identity.

Description

Teacher Assignments may change.

Enrollment ID never changes.

---

# BR-0018

Title

Changing Group does not affect Financial Contract.

Description

Unless academy pricing policy explicitly requires recalculation.

---

# BR-0019

Title

Enrollment Timeline is immutable.

Description

Timeline events cannot be deleted.

Corrections generate new events.

---

# BR-0020

Title

Enrollment is the Aggregate Root.

Description

The following entities belong to Enrollment.

Attendance

Progress

Evaluations

Teacher Assignment

Group Assignment

Financial Contract

Timeline

Workflow

No external module may modify these entities directly.

Changes must occur through Enrollment business operations.

---

# Business Operations

Allowed Operations

Register Student

Enroll Student

Assign Group

Transfer Group

Assign Teacher

Replace Teacher

Pause Enrollment

Resume Enrollment

Complete Enrollment

Graduate Student

Cancel Enrollment

Generate Contract

Receive Payment

Generate Certificate

---

# Forbidden Operations

Create Attendance directly.

Delete Enrollment.

Delete Financial Contract.

Delete Timeline.

Create Payment without Contract.

Create Attendance without Session.

Create Enrollment without Student.

Create Enrollment without Subject.

---

# Events

student.enrolled

group.assigned

group.transferred

teacher.assigned

teacher.replaced

attendance.recorded

progress.updated

evaluation.completed

payment.received

contract.generated

enrollment.paused

enrollment.resumed

enrollment.completed

student.graduated

---

# Related Documents

01-business/02-enrollment-lifecycle.md

01-business/03-group-lifecycle.md

01-business/04-teacher-lifecycle.md

01-business/05-financial-contract-lifecycle.md

02-architecture/domain-model.md