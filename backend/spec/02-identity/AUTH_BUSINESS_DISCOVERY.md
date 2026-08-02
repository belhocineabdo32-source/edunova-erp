# Identity & RBAC — Business Discovery

**AUTH-001 — Date: 2026-07-30**
**Status: DRAFT — Business Discovery**
**Domain Classification: Platform Domain**

---

## Executive Summary

Identity & RBAC is the first Platform Domain for EduNova ERP. It will provide authentication, authorization, user management, role-based access control, and security auditing for all Bounded Contexts.

The Core Domain (8 BCs, v1.0.1 CERTIFIED) depends on Identity for access control. All future BCs (Notifications, CRM, Portals) will depend on Identity as their authentication provider.

## Discovery Scope

| Area | Covered |
|---|---|
| Authentication | Username, Email, Phone, SSO, LDAP, OAuth, Passwordless, MFA, Recovery, Lockout |
| Authorization | RBAC + Permission-based hybrid model |
| Users | 11 user types identified |
| Roles | Multi-role, temporary, inherited, delegated, default |
| Permissions | Module + Action + Resource + Scope granularity |
| Sessions | Concurrent, expiration, device tracking, revocation |
| Security | Account lockout, brute force protection, rate limiting, IP restrictions, trusted devices |
| Audit | Full event audit trail |
| Identity Events | 13+ business events identified |

## Key Findings

1. **Identity is a Platform Domain** — it serves every other BC. It must be designed for high availability and low latency.
2. **Multi-identity is required** — a single person can be Teacher + Parent, Employee + Student, etc. The system must support identity aggregation.
3. **Multi-tenancy is implicit** — every school is a tenant. Roles and permissions are scoped per school. Users can belong to multiple schools.
4. **Hybrid authorization model** — RBAC for coarse-grained access, permission-based for fine-grained control, attribute-based for data-level scoping.
5. **No existing identity system** — the current codebase has hardcoded auth logic in `app/core/security.py`. This must be migrated.

## Business Questions Answered

| Question | Answer |
|---|---|
| Who are the users? | 11 types: Student, Parent, Teacher, Employee, Receptionist, Accountant, Academic Manager, Director, System Admin, Super Admin, Guest |
| Can one person have multiple identities? | Yes — Teacher + Parent, Employee + Student, Admin + Teacher |
| What auth methods? | Email + password (primary), SSO/OAuth/LDAP (enterprise), Phone (SMS), Passwordless (magic link) |
| Authorization model? | Hybrid: RBAC (roles) + Permission-based (actions) + Attribute-based (scope) |
| Can users have multiple roles? | Yes — concurrent roles with precedence rules |
| Session management? | Concurrent sessions allowed, configurable expiration, device tracking, forced logout |
| Password policy? | Configurable complexity, expiration, history, recovery |

## Existing Code Analysis

The current codebase has authentication logic in:
- `app/core/security.py` — JWT creation, password hashing, token verification
- `app/core/responses/__init__.py` — Response helpers
- `app/shared/` — Base repository patterns

This is tightly coupled to the API layer and uses a simple username/password model. The Identity BC will replace this with a proper domain-driven design.

## Interaction Map

```
Identity BC
    │
    ├──► Program BC — authorize program management
    ├──► Admission BC — authenticate admission staff
    ├──► Group BC — authorize group operations
    ├──► Enrollment BC — authorize enrollment actions
    ├──► Teaching BC — authenticate teachers
    ├──► Attendance BC — authorize attendance recording
    ├──► Assessment BC — authorize assessment management
    ├──► Finance BC — authorize financial operations
    ├──► Scheduling BC — authorize schedule management
    ├──► Notifications BC — identify notification recipients
    ├──► CRM BC — authenticate CRM users
    └──► Portals — authenticate parent/student portal access
```

## Risks

| Risk | Severity | Mitigation |
|---|---|---|
| New Platform Domain must serve all BCs simultaneously | High | Design identity as a standalone BC with clear ACL boundaries |
| Multi-identity (one person, many roles) adds complexity | Medium | Identity aggregation pattern — single person record linked to multiple user profiles |
| Migration from existing hardcoded auth | High | Phased rollout: new Identity BC alongside existing auth, then cutover |
| SSO/LDAP integration is complex | Medium | Deferred to v1.1 — start with email + password |
| MFA adds UX friction | Low | Optional, configurable per school |
