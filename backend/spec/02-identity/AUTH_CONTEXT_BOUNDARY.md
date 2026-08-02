# Identity & RBAC — Context Boundary

**AUTH-001 — Date: 2026-07-30**
**Domain Classification: Platform Domain**

---

## Boundary Statement

Identity & RBAC is the first Platform Domain of EduNova ERP. It owns all aspects of user identity, authentication, authorization, role management, permission management, session management, and security auditing. Every other Bounded Context depends on Identity for access control decisions.

## In Scope (v1.0)

| Capability | Description |
|---|---|
| User Registration | Self-service and admin-provisioned user creation |
| Email/Phone Verification | Verify user contact information |
| Authentication | Email + password login |
| Password Management | Create, change, reset passwords |
| Session Management | Create, validate, expire, revoke sessions |
| Role Management | Create, read, update, delete roles |
| Permission Management | Define permissions, associate with roles |
| Role Assignment | Assign/revoke roles to/from users |
| Authorization Checks | Query user permissions for access decisions |
| Account Lifecycle | Activate, suspend, reactivate, terminate accounts |
| Account Lockout | Auto-lock on excessive failed attempts |
| Rate Limiting | Prevent brute force attacks |
| Audit Logging | Immutable record of security events |
| User Profile | Basic profile (name, email, phone) |

## Out of Scope (v1.0)

| Capability | Reason | Target |
|---|---|---|
| SSO Integration | Requires external provider integration | v1.1 |
| OAuth Provider | Complex token exchange protocols | v1.1 |
| LDAP/AD Integration | Enterprise directory sync | v1.1 |
| MFA Enforcement | Requires TOTP/SMS infrastructure | v1.1 |
| Passwordless Auth | Magic link delivery infrastructure | v1.1 |
| Device Fingerprinting | Client-side capability needed | v1.1 |
| IP Restrictions | Network-level configuration | v1.1 |
| Bulk User Import | Admin UI feature | v1.1 |
| User Merge/Dedup | Data migration complexity | v1.1 |
| Self-Service Profile | UI feature | v1.1 |

## Owned Aggregates (Proposed)

| Aggregate | Description | Key Entities |
|---|---|---|
| **User** | Core identity aggregate | User, Credentials, Sessions, MFA |
| **Role** | Authorization aggregate | Role, Permissions, Scope |
| **AuditLog** | Immutable event record | AuditEntry |

## Cross-BC Interactions

### Identity BC → Other BCs (Events)

| Event | Consumer(s) | Purpose |
|---|---|---|
| UserRegistered | Notifications BC | Send welcome email |
| UserVerified | Notifications BC | Send verification confirmation |
| UserActivated | Notifications BC | Notify user of activation |
| UserSuspended | All BCs | Invalidate authorization cache |
| UserReactivated | Notifications BC | Notify user of reactivation |
| UserTerminated | All BCs | GDPR data cleanup |
| UserLocked | Notifications BC | Notify user of lockout |
| PasswordChanged | Notifications BC | Security alert |

### Other BCs → Identity BC (Queries)

| Query | Consumer(s) | Purpose |
|---|---|---|
| GetUserPermissions | Any BC | Authorization check |
| ValidateSession | Any BC | Token/Session validation |
| GetUserProfile | Any BC | Get user display info |
| ListUsersByRole | Admin BCs | User management |

### Other BCs → Identity BC (Consumed Events)

| Event | Producer | Purpose |
|---|---|---|
| (Future) StudentEnrolled | Enrollment BC | Auto-provision student user |
| (Future) TeacherAssigned | Group BC | Auto-assign teacher role |
| (Future) EmployeeHired | CRM BC | Auto-provision employee user |

## Architectural Constraints

| Constraint | Rationale |
|---|---|
| Identity BC must NOT import from any other domain BC | Prevents circular dependencies |
| Other BCs must NOT access Identity database tables | Isolation — use Identity queries/events |
| Other BCs must consume Identity events via ACL (local copy) | Prevents coupling |
| Identity BC must be available for every authenticated request | Platform dependency |
| Authorization checks must be fast (< 10ms cacheable) | Performance requirement |
| Audit logs are append-only | Compliance requirement |

## Dependency Diagram

```
Identity BC (Platform)
    │
    │  Events: UserRegistered, UserSuspended, UserTerminated, PasswordChanged, RoleAssigned, ...
    │  Queries: GetUserPermissions, ValidateSession, GetUserProfile
    ▼
┌──────────────────────────────────────────────────────────┐
│                   All Other BCs                          │
│  (Core Domain: Program, Admission, Group, Enrollment,    │
│   Assessment, Teaching, Attendance, Finance)             │
│  (Future: Scheduling, Notifications, CRM, Portals)       │
└──────────────────────────────────────────────────────────┘
```

## Shared Kernel Dependencies

Identity BC will use the same Shared Kernel as all other BCs:

| Shared Type | Usage |
|---|---|
| AggregateRoot[str] | User, Role, AuditLog aggregate base |
| Entity | User, Role, Credential, Session, AuditEntry |
| ValueObject | EmailAddress, Password, PhoneNumber, RoleName, PermissionId, Scope, SessionToken |
| DomainEvent | All identity events extend DomainEvent |
| Repository (ABC) | UserRepository, RoleRepository, AuditLogRepository |
| Result/Failure | Command handler return types |

## Migration Plan

The existing auth logic in `app/core/security.py` will be replaced:

1. Phase 1: Identity BC implemented as new domain (no API)
2. Phase 2: Existing auth refactored to use Identity BC
3. Phase 3: Legacy `app/core/security.py` removed

This phased approach ensures zero downtime during migration.
