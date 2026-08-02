# Identity & RBAC — Business Rules

**AUTH-001 — Date: 2026-07-30**

---

## Identity Rules

| ID | Rule | Category | Enforcement |
|---|---|---|---|
| BR-ID-001 | A User must have exactly one primary email address | Data integrity | Domain invariant |
| BR-ID-002 | Email addresses must be unique within a tenant (school) | Uniqueness | Domain invariant |
| BR-ID-003 | A User must have a password meeting the configured complexity policy | Security | Domain invariant |
| BR-ID-004 | A User account must be verified within 24 hours of registration | Lifecycle | Policy (expiry) |
| BR-ID-005 | A User account is ACTIVATED only after email verification | Lifecycle | State machine |
| BR-ID-006 | A User account can be in exactly one state: PENDING, ACTIVE, SUSPENDED, LOCKED, TERMINATED | Lifecycle | State machine |
| BR-ID-007 | A SUSPENDED or LOCKED user cannot authenticate | Security | Domain invariant |
| BR-ID-008 | A TERMINATED user record must be anonymized after GDPR grace period | Compliance | Policy |
| BR-ID-009 | A Person can have multiple User accounts across different schools | Identity | Domain invariant |
| BR-ID-010 | A Person can have multiple User accounts within the same school only if the roles are distinct | Identity | Domain rule |

## Authentication Rules

| ID | Rule | Category | Enforcement |
|---|---|---|---|
| BR-AUTH-01 | Authentication requires valid credentials (email/password, OTP, etc.) | Security | Domain invariant |
| BR-AUTH-02 | After N consecutive failed login attempts, the account is locked for M minutes | Security | Policy (configurable) |
| BR-AUTH-03 | Passwords must be stored using a strong, salted one-way hash | Security | Domain invariant |
| BR-AUTH-04 | Password reset tokens expire after 1 hour | Security | Policy |
| BR-AUTH-05 | A user cannot reuse any of the last K passwords | Security | Policy (configurable) |
| BR-AUTH-06 | Passwords must expire after D days | Security | Policy (configurable) |
| BR-AUTH-07 | Password must meet minimum complexity: length ≥ 8, must contain uppercase, lowercase, digit, special char | Security | Policy (configurable) |
| BR-AUTH-08 | MFA must be enabled for Super Administrator accounts | Security | Domain rule |
| BR-AUTH-09 | MFA verification code is valid for 30 seconds (TOTP) or 5 minutes (SMS) | Security | Policy |
| BR-AUTH-10 | Concurrent sessions are allowed up to C devices | Session | Policy (configurable) |
| BR-AUTH-11 | An idle session expires after M minutes of inactivity | Session | Policy (configurable) |
| BR-AUTH-12 | A session has a maximum lifetime of L hours regardless of activity | Session | Policy (configurable) |
| BR-AUTH-13 | Rate limiting: max R login attempts per minute per IP address | Security | Policy (configurable) |

## Authorization Rules

| ID | Rule | Category | Enforcement |
|---|---|---|---|
| BR-AUTHZ-01 | Access to any operation requires an authenticated user | Security | Domain invariant |
| BR-AUTHZ-02 | A user's effective permissions are the union of all permissions from all assigned roles | Authorization | Domain invariant |
| BR-AUTHZ-03 | Permission check evaluates: Module + Action + Resource + Scope | Authorization | Domain invariant |
| BR-AUTHZ-04 | A user must have ALL required permissions to perform an action (AND logic) | Authorization | Domain invariant |
| BR-AUTHZ-05 | Multiple roles are supported concurrently — all role permissions are additive | Authorization | Domain invariant |
| BR-AUTHZ-06 | Role definitions are scoped to a school (tenant) | Authorization | Domain invariant |
| BR-AUTHZ-07 | Super Administrator role spans all schools and bypasses permission checks | Authorization | Domain rule |
| BR-AUTHZ-08 | A role can inherit permissions from another role | Authorization | Domain rule |
| BR-AUTHZ-09 | Temporary roles expire automatically — the system MUST revoke at expiry | Authorization | Policy (scheduled) |
| BR-AUTHZ-10 | A delegated role expires when the delegator's role changes or is revoked | Authorization | Domain invariant |

## Role Management Rules

| ID | Rule | Category | Enforcement |
|---|---|---|---|
| BR-ROLE-01 | A role has a unique name within a school | Uniqueness | Domain invariant |
| BR-ROLE-02 | System roles (admin, super_admin) cannot be deleted | Integrity | Domain invariant |
| BR-ROLE-03 | A user can be assigned multiple roles within the same scope | Flexibility | Domain invariant |
| BR-ROLE-04 | Role assignment requires the assigner to have the MANAGE_ROLES permission | Security | Domain invariant |
| BR-ROLE-05 | A user cannot assign a role they do not themselves possess | Security | Domain rule |
| BR-ROLE-06 | Default roles are automatically assigned on user registration | Lifecycle | Policy |

## Audit Rules

| ID | Rule | Category | Enforcement |
|---|---|---|---|
| BR-AUDIT-01 | All authentication events MUST be logged | Compliance | Domain invariant |
| BR-AUDIT-02 | All authorization changes (role/permission assignments) MUST be logged | Compliance | Domain invariant |
| BR-AUDIT-03 | Audit logs are append-only and cannot be modified or deleted | Compliance | Infrastructure invariant |
| BR-AUDIT-04 | Audit logs must include: timestamp, actor_id, action, resource, outcome, IP address | Compliance | Domain invariant |
| BR-AUDIT-05 | Audit logs must be retained for a minimum of 365 days | Compliance | Policy |
