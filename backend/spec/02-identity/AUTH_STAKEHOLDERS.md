# Identity & RBAC — Stakeholders

**AUTH-001 — Date: 2026-07-30**

---

## User Types

| # | User Type | Description | Auth Method | Typical Roles |
|---|---|---|---|---|
| 1 | **Student** | Enrolled learner accessing coursework, attendance, grades, schedule | Email + password, Passwordless | `student` |
| 2 | **Parent** | Guardian monitoring student progress, payments, attendance | Email + password, Passwordless | `parent` |
| 3 | **Teacher** | Educator delivering lessons, recording attendance, entering grades | Email + password | `teacher` |
| 4 | **Employee** | Non-teaching staff (admin, HR, operations) | Email + password, SSO | `employee` |
| 5 | **Receptionist** | Front desk managing inquiries, walk-ins, registrations | Email + password | `receptionist` |
| 6 | **Accountant** | Finance staff managing billing, payments, refunds, cash | Email + password | `accountant` |
| 7 | **Academic Manager** | Oversees programs, levels, curriculum, academic quality | Email + password, SSO | `academic_manager` |
| 8 | **Director** | School executive with broad oversight | Email + password, SSO, MFA | `director` |
| 9 | **System Administrator** | IT admin managing users, roles, system configuration | Email + password, MFA, SSO | `sys_admin` |
| 10 | **Super Administrator** | Multi-school administrator with global access | Email + password, MFA, SSO | `super_admin` |
| 11 | **Guest** | Unauthenticated or limited-access visitor | None (public access) | `guest` |

## Multi-Identity Scenarios

| Person | Identity 1 | Identity 2 | Notes |
|---|---|---|---|
| John Doe | Teacher at School A | Parent of Student at School A | Same school, different roles |
| Jane Smith | Employee (Accountant) at School A | Student at School B | Different schools |
| Ahmed Ali | System Admin at HQ | Teacher at School A | Different scopes |
| Maria Garcia | Director at School A | Parent at School A | Same school, broad + specific |

## Stakeholder Needs

| Stakeholder | Needs | Pain Points |
|---|---|---|
| Student | Quick login, see my schedule/grades/payments | Forgot password, slow login |
| Parent | Monitor multiple children, pay fees | Managing multiple student links |
| Teacher | Fast attendance entry, grade entry | Switching between classes |
| Accountant | Secure payment processing, audit trail | Permission errors |
| Academic Manager | Curriculum oversight, reports | Access to all programs |
| Director | Dashboard, financial overview | Cross-school reporting |
| Sys Admin | User provisioning, role management | Bulk operations, delegation |
| Super Admin | Global configuration, tenant management | Audit across tenants |
| Guest | Browse public info, inquiry form | No account required |

## User Lifecycle

```
Registration → Verification → Activation → Active → Suspended → Terminated
                                                    ↓
                                              Reactivation
```

| Stage | Description | Trigger |
|---|---|---|
| Registration | Account created | Self-service or admin provisioning |
| Verification | Email/phone confirmed | Verification link or code |
| Activation | Account enabled for login | Verification complete or admin approval |
| Active | Normal operation | Login allowed |
| Suspended | Temporary restriction | Admin action, security event |
| Terminated | Permanent closure | GDPR deletion, account merge |
