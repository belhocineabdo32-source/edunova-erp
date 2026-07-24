# Student Lifecycle

Version: 1.0

Status: Draft

Author: EduNova Team

---

# Purpose

This document describes the complete lifecycle of a student inside EduNova ERP.

EduNova does not manage students as records.

EduNova manages the student's educational journey.

---

# Main Principle

A Student is a person.

An Enrollment is the student's participation in a learning program.

Therefore:

One Student

↓

Many Enrollments

↓

Many Groups

↓

Many Sessions

↓

Many Payments

↓

Many Evaluations

---

# Student Journey

Prospect

↓

Placement Test (Optional)

↓

Registration

↓

Enrollment

↓

Group Assignment

↓

Learning

↓

Attendance

↓

Evaluation

↓

Level Completion

↓

Promotion

↓

Graduation

↓

Alumni

---

# Phase 1 — Prospect

The student has not yet registered.

Possible sources:

- Walk-in
- Phone Call
- Facebook
- Website
- Referral

Generated Event

prospect.created

---

# Phase 2 — Placement Test

Optional.

Purpose:

Determine the student's level.

Possible Results

A1

A2

B1

B2

C1

Generated Event

placement.completed

---

# Phase 3 — Registration

Student personal information is created.

Creates:

Student

Generated Event

student.created

Timeline

Student Registered

---

# Phase 4 — Enrollment

Enrollment represents joining a specific learning program.

Creates

Enrollment

Links

Student

↓

Subject

↓

Program

↓

Level

↓

Group

Enrollment has

Start Date

Expected End Date

Status

Generated Event

student.enrolled

---

# Phase 5 — Group Assignment

Student joins one group.

A student may change groups later.

Generated Event

group.assigned

---

# Phase 6 — Learning

Student attends sessions.

Session records:

Teacher

Room

Date

Duration

Attendance

Homework

---

# Phase 7 — Attendance

Attendance is recorded per session.

Possible Status

Present

Absent

Late

Excused

Generated Event

attendance.recorded

---

# Phase 8 — Evaluation

Evaluation may include

Exam

Quiz

Teacher Assessment

Speaking Test

Writing Test

Generated Event

evaluation.completed

---

# Phase 9 — Level Completion

The student successfully finishes the current level.

Generated Event

level.completed

---

# Phase 10 — Promotion

Student moves to another level.

Example

A1

↓

A2

Generated Event

student.promoted

Creates

New Enrollment

or

Updates current Enrollment

Decision depends on academy configuration.

---

# Phase 11 — Graduation

Student finishes the final level.

Status

Graduated

Generated Event

student.graduated

---

# Phase 12 — Alumni

Student remains in database.

Can register again later.

History is preserved forever.

---

# Student Status

Prospect

Registered

Active

Paused

Completed

Graduated

Dropped

Archived

---

# Enrollment Status

Pending

Active

Paused

Completed

Cancelled

Transferred

---

# Business Rules

A Student may have multiple enrollments.

Only one active enrollment is allowed for the same subject.

A student may study multiple subjects simultaneously.

Example

English

French

German

Each subject has its own enrollment.

---

# Workflow

Student Registration

↓

Placement Test

↓

Enrollment

↓

Payment

↓

Group Assignment

↓

Learning

↓

Evaluation

↓

Promotion

↓

Graduation

---

# Timeline Example

Ahmed Registered

Ahmed Assigned to Group A

Ahmed Paid Invoice #124

Ahmed Changed Teacher

Ahmed Passed Level A1

Ahmed Promoted to A2

Ahmed Graduated

---

# Events

student.created

student.enrolled

group.assigned

attendance.recorded

evaluation.completed

level.completed

student.promoted

student.graduated

payment.received

teacher.changed

---

# Related Modules

Identity

Students

Academics

Groups

Attendance

Finance

Workflow

Timeline

Notifications

Reports