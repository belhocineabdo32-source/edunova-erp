# EDUNOVA V1 COMPLETION AUDIT

Date: 2026-09-10

## 1. Executive Summary

EduNova has a substantial implemented foundation and the core
operational student journey is functional.

The current project should NOT be treated as requiring a rewrite.

The remaining work must be executed incrementally using the existing
Product Truth V4, ratified ADRs, governance decisions, and current
implementation.

Current overall assessment:

YELLOW — substantial CURRENT PILOT capability exists, with remaining
P1 work, governance decisions, and deferred/future capabilities.

## 2. Current Architecture

Primary academic chain:

Subject
→ Program
→ Curriculum
→ Level
→ Scope
→ Group
→ Enrollment
→ Student

Operational chain:

Admission
→ Student
→ Enrollment
→ Group
→ Teacher
→ Schedule/Lesson
→ Learning Session
→ Attendance
→ Assessment
→ Finance AR

Finance V1:

Contract
→ Invoice
→ Payment
→ Refund recording

The system uses tenant isolation, permission-driven RBAC, domain /
application / infrastructure separation, API boundaries, and frontend
workspaces.

## 3. Completed / CLOSED Capabilities

The following are already treated as CLOSED:

- CAP-01 Student Search SQL pagination
- CAP-02 Enrollment + Learning Session SQL pagination
- CAP-03 Academic Year = NO FEATURE
- CAP-04 Group Occupancy
- ACT-22 Atomicity repair
- ACT-16 realistic demo data
- R-1 Vite proxy repair
- R-2 Academic Selector Integrity
- R-2.3 Academic Selector Audit
- ACT-01 Admission single intake
- Guardian backend browse/list
- Guardian full-list UX
- ENR-LIFE-01 Pause / Resume
- ENR-LIFE-02 Transfer readiness
- ENR-LIFE-03 Enrollment terminal lifecycle
- GROUP-LIFE-01 Group lifecycle
- admission.decide governance audit
- PILOT-HARDENING-F4
- PILOT-HARDENING-F3
- PILOT-HARDENING-F1

## 4. Subject / Academic Catalog

Status: IMPLEMENTED / STABLE

Implemented:

- Subject
- Program
- Curriculum
- Level
- authoritative Program → Subject relationship
- inactive-record handling
- academic selector filtering
- tenant isolation
- Academic Catalog APIs

Important rule:

Do NOT infer Subject from Program name.

Legacy NULL Program.subject_id values must not be auto-backfilled.

Remaining concerns:

- explicit administrative mapping of legacy programs with NULL
  subject_id
- Scope dimension remains unresolved where governance requires it

## 5. Enrollment

Status: IMPLEMENTED

Implemented:

- creation
- activation
- pause
- resume
- group assignment
- active group move
- terminal transfer
- completed
- withdrawn
- failed
- promoted
- cancelled
- history
- tenant isolation
- version guards
- events
- frontend lifecycle UX

Important:

PROMOTED does not automatically create a successor Enrollment.

TRANSFER does not automatically create a destination Enrollment.

## 6. Groups

Status: IMPLEMENTED

Lifecycle:

PLANNING
→ OPEN
→ ACTIVE
→ PAUSED
→ COMPLETED
→ ARCHIVED

Implemented:

- lifecycle transitions
- occupancy
- roster
- teacher assignment
- academic compatibility
- delete restrictions
- terminal immutability

Do not automatically cascade Group termination into Enrollment.

## 7. Teachers

Status: PARTIAL

Implemented:

- teacher records
- teacher assignment to groups
- assignment history
- teacher-related academic context

Remaining:

- Teacher Workspace
- My Groups
- My Students
- My Schedule

These depend partly on unresolved Principal → Teacher identity
governance.

Do not invent ownership semantics.

## 8. Schedule / Lessons / Sessions

Status: PARTIAL / INTERIM

Current operational chain:

Group
→ Schedule / Lessons
→ Learning Session
→ Attendance

Implemented:

- group schedule view
- lessons
- learning sessions
- session creation
- session context
- attendance integration
- F3 Group → New Session
- F4 Schedule/Lesson → Attendance context handoff

F3:

Group
→ New Session
→ Group preselected
→ Create
→ Attendance
→ Created session selected

F4:

Lesson
→ Attendance
→ group + date + time
→ exact session matching
→ preselect only when exactly one match exists

Do NOT guess when zero or multiple sessions match.

Remaining / deferred:

- recurrence engine
- complete holiday engine
- room/resource scheduling
- conflict engine
- complete make-up session policy
- automatic session generation

Do not invent these rules.

## 9. Attendance

Status: IMPLEMENTED

Implemented:

- session selection
- group context
- roster resolution
- PRESENT
- LATE
- ABSENT
- EXCUSED
- bulk attendance
- atomic save
- duplicate protection
- attendance history
- tenant isolation
- permission enforcement

Current authorized operational actor includes Reception /
authorized operator.

Teacher attendance recording is not automatically authorized.

## 10. Assessment / Progress

Status: IMPLEMENTED / PARTIAL

Implemented:

- assessment
- grades
- progress
- student/enrollment context

Remaining:

- undefined placement thresholds
- undefined level override policy

Do not invent placement thresholds.

Assessment is not the same thing as Placement.

## 11. Finance AR

Status: PARTIAL

Current V1 target:

Contract
→ Invoice
→ Payment
→ Refund recording

Current implemented foundation:

- Financial Contract
- Invoice
- Payment
- refund recording

Remaining CURRENT/FUTURE classification must be handled carefully.

Historical / future concepts include:

- payer model
- Billing Account
- payment allocation
- discounts
- receipts
- installment/billing cadence
- cash register
- cash movement
- expenses
- treasury
- payroll
- general accounting

Do not implement these merely because they existed in historical
requirements.

Billing cadence and related rules are NOT_DEFINED unless explicitly
ratified.

## 12. Documents / Reports

Status: IMPLEMENTED / PARTIAL

Existing document/report infrastructure should be reused.

Do not create a replacement reporting engine.

Remaining gaps should be identified only where they block CURRENT
PILOT workflows.

## 13. Security / Multi-tenancy

Status: IMPLEMENTED FOUNDATION / CONTINUOUS VERIFICATION

Implemented:

- tenant-scoped repositories
- backend authorization
- permission-driven RBAC
- cross-tenant protection in relevant capabilities

Remaining:

- canonical role decisions
- Principal → Teacher relationship
- scope dimension

Do not change RBAC without explicit authorization.

## 14. UX / Operational Workflow

Recent pilot hardening:

F4 CLOSED
F3 CLOSED
F1 CLOSED

Current core journey is substantially usable.

Remaining known governance issue:

Reception can create an Enrollment where authorized, but does not
automatically have enrollments.update.

This affects whether Reception can complete:

Create Enrollment
→ Assign Group
→ Activate

Do NOT solve this automatically.

This is a governance decision.

## 15. P0

No confirmed P0 blocker has been established by the current audits.

## 16. P1

Known P1 areas include:

- remaining Finance AR completeness where explicitly defined
- Schedule interim hardening where explicitly authorized
- operational workflow gaps not already closed
- governance-dependent Reception Enrollment workflow

## 17. P2

Examples:

- cosmetic raw IDs
- minor navigation friction
- non-critical presentation improvements
- scale improvements around bounded session queries

Do not prioritize these over CURRENT business blockers.

## 18. Governance Decisions Required

Known governance-sensitive areas:

- Reception enrollments.update
- canonical roles
- Principal → Teacher
- Scope dimension
- placement thresholds
- level override
- billing cadence
- payer model
- payment allocation
- discount policy
- terminal group assignment policy where still unresolved

Do not implement these by guessing.

## 19. Future / Deferred

Explicitly future or deferred:

- Operations Center
- Teacher Portal / full Teacher Workspace
- mobile application
- AI features
- communication platform
- SaaS expansion
- external portals
- full LMS
- full HR
- full Payroll
- full Accounting
- Treasury
- advanced billing
- payment allocation
- full scheduling engine

## 20. End-to-End Pilot Journey

Target:

Guardian / Inquiry
→ Admission
→ Student
→ Placement
→ Enrollment
→ Group
→ Teacher
→ Schedule
→ Learning Session
→ Attendance
→ Assessment
→ Finance AR
→ Documents / Reports

Current assessment:

The majority of the chain is implemented and the major recent
workflow seams F1/F3/F4 have been hardened.

## 21. Recommended Next Execution Strategy

Do NOT perform a giant rewrite.

Use vertical slices:

Audit
→ One implementation slice
→ Focused tests
→ Typecheck
→ Git verification
→ PASS
→ Next slice

Priority:

1. Resolve governance decisions that block CURRENT workflows.
2. Complete CURRENT Finance AR behavior that is explicitly defined.
3. Harden remaining CURRENT Schedule/Session workflow.
4. Complete CURRENT Assessment/Progress gaps.
5. Complete Documents/Reports where required.
6. Perform final security and tenant audit.
7. Execute final end-to-end acceptance journey.

## 22. FIRST IMPLEMENTATION SLICE

Before selecting the first implementation slice, the Owner must review
the current remaining capability matrix.

The next implementation must NOT be selected by guessing.

Recommended technical priority:

CURRENT Finance AR completeness OR another confirmed P1 CURRENT
blocker.

Governance-dependent work must first receive an Owner Decision.

## 23. Final Classification

CURRENT PILOT:

SUBSTANTIAL IMPLEMENTED FOUNDATION

Overall:

YELLOW

Project strategy:

Incremental vertical completion.

No rewrite.

No uncontrolled scope expansion.

No invented business rules.
