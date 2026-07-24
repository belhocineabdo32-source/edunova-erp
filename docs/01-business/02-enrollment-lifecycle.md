# Enrollment Lifecycle

Version: 1.0

Status: Draft

Owner: EduNova Team

Last Updated: 2026-07-22

---

# 1. Purpose

This document defines the complete lifecycle of an enrollment inside EduNova ERP.

Enrollment is the central business entity of the academic system.

A student may have multiple enrollments throughout their educational journey.

Each enrollment represents one learning journey for one subject.

---

# 2. Definition

Enrollment is the student's participation in a specific educational subject.

An enrollment contains everything related to learning.

Examples:

English Enrollment

French Enrollment

German Enrollment

Mathematics Enrollment

Each enrollment is completely independent.

---

# 3. Enrollment Structure

One Enrollment belongs to

Student

↓

Subject

↓

Program

↓

Current Group

↓

Current Teacher

Enrollment owns

Attendance

Progress

Payments

Teacher History

Group History

Evaluations

Timeline

Workflow

Documents

---

# 4. Enrollment States

Draft

↓

Waiting Placement

↓

Waiting Payment

↓

Active

↓

Paused

↓

Completed

↓

Cancelled

↓

Transferred

↓

Graduated

---

# 5. Enrollment Creation

Enrollment may be created

Immediately after registration

or

Later

Examples

A parent registers today.

The student starts next month.

Enrollment remains

Waiting Payment

or

Draft

until activation.

---

# 6. Placement Test

Optional.

Some academies require placement tests.

Some do not.

If required

Workflow

Placement Test

↓

Determine Level

↓

Select Program

↓

Create Enrollment

---

# 7. Subject Selection

A student may study

One subject

or

Several subjects simultaneously.

Example

English

French

Mathematics

Each subject creates a different Enrollment.

---

# 8. Program Selection

Each enrollment belongs to one Program.

Example

Family and Friends

English File

Headway

Les Loustics

The program determines

Available Levels

Teaching Method

Curriculum

Learning Path

---

# 9. Level Assignment

Enrollment always has one current Level.

Example

A1

A2

B1

B2

The level may change during promotion.

---

# 10. Group Assignment

Enrollment belongs to exactly one active Group.

However

The student may move between groups.

Example

Morning Group

↓

Evening Group

↓

Weekend Group

History must be preserved.

---

# 11. Teacher Assignment

Enrollment has one active teacher.

Teacher replacement is allowed.

Example

Teacher Ahmed

↓

Teacher Sara

↓

Teacher Mohamed

Previous assignments remain stored.

Teacher payments are calculated according to assignment periods.

---

# 12. Learning Sessions

Enrollment attends Sessions.

Each Session stores

Teacher

Date

Duration

Room

Attendance

Homework

Notes

---

# 13. Attendance

Attendance belongs to Enrollment.

Possible values

Present

Late

Absent

Excused

Attendance affects

Progress

Reports

Statistics

---

# 14. Financial Contract

Each Enrollment owns its own financial agreement.

Contract includes

Price

Discount

Installments

Payment Schedule

Scholarship

Special Offers

Changing another Enrollment must never affect this contract.

---

# 15. Payments

Payments belong to Enrollment.

Possible payment methods

Cash

Card

Bank Transfer

Online Payment

Multiple payments are allowed.

Installments are allowed.

Late payments are tracked.

---

# 16. Progress Tracking

Progress is calculated independently.

Possible indicators

Completed Lessons

Completed Units

Attendance Rate

Teacher Evaluation

Exam Results

Completion Percentage

---

# 17. Evaluation

Evaluation may contain

Quiz

Exam

Speaking

Listening

Writing

Reading

Teacher Assessment

---

# 18. Pause Enrollment

Enrollment may be paused.

Examples

Medical leave

Travel

Family reasons

Paused enrollments

Do not lose history.

Payments remain preserved.

---

# 19. Resume Enrollment

Paused Enrollment

↓

Resume

↓

Continue learning

Previous progress remains.

---

# 20. Group Transfer

Student changes group.

Old group

↓

History

↓

New group

Attendance history never changes.

---

# 21. Teacher Replacement

Teacher leaves.

Another teacher continues.

Previous sessions remain linked to previous teacher.

Future sessions belong to new teacher.

Payroll is calculated correctly.

---

# 22. Repeat Level

Student may repeat a level.

Progress restarts.

History remains preserved.

Financial policy depends on academy rules.

---

# 23. Promotion

Student finishes current level.

Possible outcomes

Promote

Repeat

Pause

Transfer

Graduate

Promotion creates a new learning stage.

---

# 24. Completion

Enrollment reaches 100%.

Status

Completed

Certificate may be generated.

---

# 25. Graduation

Final level completed.

Enrollment becomes Graduated.

Student remains in the system.

History remains permanent.

---

# 26. Cancellation

Enrollment may be cancelled.

Reasons

Parent Request

Administrative Decision

Non Payment

Other

History must remain.

---

# 27. Timeline

Examples

Enrollment Created

Placement Completed

Payment Received

Teacher Changed

Group Changed

Attendance Recorded

Exam Completed

Promoted

Completed

Graduated

---

# 28. Business Rules

A Student may have multiple active Enrollments.

Each Enrollment belongs to one Subject.

Each Enrollment has one active Teacher.

Each Enrollment has one active Group.

Each Enrollment owns its own Payment Contract.

Attendance belongs to Enrollment.

Progress belongs to Enrollment.

Teacher History belongs to Enrollment.

Group History belongs to Enrollment.

---

# 29. Related Modules

Students

Academics

Teachers

Finance

Attendance

Timeline

Workflow

Notification

Reporting

Certificates