# Teacher Lifecycle

Version: 1.0

Status: Draft

Owner: EduNova Team

Last Updated: 2026-07-22

---

# 1. Purpose

This document defines the complete lifecycle of a teacher inside EduNova ERP.

A Teacher is not permanently attached to a Group.

A Teacher is assigned to Groups through Teacher Assignments.

This allows teacher replacement without losing historical information.

---

# 2. Definition

A Teacher is an educational resource.

Teaching responsibilities are represented by Teacher Assignments.

Teacher information and teaching assignments are independent.

---

# 3. Teacher Journey

Candidate

↓

Interview

↓

Hiring

↓

Available

↓

Assigned

↓

Teaching

↓

Replacement (Optional)

↓

Reassignment

↓

Contract End

↓

Inactive

---

# 4. Teacher Profile

Each teacher has

Personal Information

Contact Information

Qualifications

Languages

Subjects

Employment Type

Availability

Documents

Emergency Contact

Bank Information

Payroll Information

---

# 5. Teacher Status

Candidate

Interview

Active

On Leave

Suspended

Inactive

Archived

---

# 6. Teacher Assignment

A Teacher Assignment connects

Teacher

↓

Group

↓

Assignment Period

Teacher Assignment stores

Start Date

End Date

Reason

Assignment Status

Salary Information

Notes

---

# 7. Assignment Status

Scheduled

↓

Active

↓

Completed

↓

Cancelled

---

# 8. Assignment Rules

One Group

↓

One Active Teacher

A teacher may teach multiple groups simultaneously.

A group cannot have two active teachers at the same time.

---

# 9. Teacher Replacement

Replacement may happen at any time.

Reasons

Resignation

Medical Leave

Vacation

Administrative Decision

Performance

Other

Workflow

Close Current Assignment

↓

Calculate Salary

↓

Assign New Teacher

↓

Notify Students

↓

Continue Sessions

---

# 10. Salary Calculation

Salary is calculated from Teacher Assignments.

Each assignment stores

Teaching Period

Teaching Hours

Sessions Delivered

Compensation Rules

Changing teacher never changes historical payroll.

---

# 11. Teaching Sessions

Every Session belongs to

One Teacher Assignment

Not directly to Teacher.

This guarantees historical accuracy.

Example

Session 1

Teacher Ahmed

Session 20

Teacher Sara

Both remain preserved.

---

# 12. Leave Management

Teacher may request

Vacation

Medical Leave

Emergency Leave

During leave

Replacement may be assigned.

---

# 13. Performance

Teacher performance may include

Attendance Rate

Student Satisfaction

Completed Lessons

Exam Results

Retention Rate

Administrative Evaluation

---

# 14. Timeline

Teacher Hired

Teacher Assigned

Teacher Started Teaching

Teacher Replaced

Teacher Returned

Teacher Contract Ended

Teacher Archived

---

# 15. Events

teacher.hired

teacher.assigned

teacher.replaced

teacher.returned

teacher.assignment.completed

teacher.contract.ended

---

# 16. Business Rules

Teachers never own Groups.

Assignments own teaching periods.

Groups always have one active teacher.

Teacher replacement preserves history.

Payroll is based on assignments.

Sessions belong to assignments.

Assignments may overlap only for different groups.

---

# 17. Related Modules

Teachers

Groups

Sessions

Attendance

Finance

Timeline

Workflow

Payroll

Reports