# Identity & RBAC — Glossary

**AUTH-001 — Date: 2026-07-30**

---

| Term | Definition | Example |
|---|---|---|
| **User** | A digital identity that can authenticate and perform actions within the system. Represents a person's access. | `john.doe@example.com` |
| **Person** | A real human being who may have multiple User accounts across different schools or roles. | John Doe (Teacher + Parent) |
| **Identity** | The combination of credentials and attributes that uniquely identifies a User. | Email + password hash |
| **Role** | A named collection of Permissions. Assigned to Users to grant capabilities. | `teacher`, `accountant`, `admin` |
| **Permission** | A discrete capability to perform an action on a resource. | `finance.payment.create` |
| **Scope** | The boundary within which a Permission applies. | School, Campus, Academic Year |
| **Session** | An authenticated user's active connection. Tracks login state, device, IP. | JWT token + refresh token |
| **Authentication** | The process of verifying a User's identity. | Login with email + password |
| **Authorization** | The process of determining whether an authenticated User is allowed to perform an action. | Role check on payment creation |
| **MFA** | Multi-Factor Authentication — requires two or more verification methods. | Password + TOTP code |
| **TOTP** | Time-based One-Time Password. | Google Authenticator code |
| **SSO** | Single Sign-On — authenticate once across multiple systems. | Login via Google Workspace |
| **LDAP** | Lightweight Directory Access Protocol — enterprise user directory. | Active Directory integration |
| **OAuth** | Open standard for token-based authentication and authorization. | Login with Google/GitHub |
| **Tenant** | A logical isolation boundary. In EduNova, each School is a Tenant. | School A, School B |
| **Account Lockout** | Temporary suspension of a User account after repeated failed login attempts. | 5 failed attempts → 15 min lockout |
| **Passwordless** | Authentication without a password, using a magic link or one-time code. | Email magic link |
| **Audit Log** | Immutable record of security-relevant events. | Login, logout, role change, permission change |
| **Delegated Role** | A Role temporarily granted to a User by another authorized User. | Substitute teacher role |
| **Inherited Role** | A Role automatically assigned based on another Role. | `super-admin` inherits all permissions |
| **Default Role** | A Role automatically assigned to new Users upon registration. | `student` or `parent` |
| **Principal** | The authenticated user identity used for authorization decisions. | Current logged-in User |
| **Claim** | A piece of information about a User carried in the security context. | `school_id`, `role`, `tenant` |
| **Resource** | The object or data being accessed. | Payment record, Enrollment, Lesson |
| **Action** | The operation being performed on a Resource. | Create, Read, Update, Delete, Approve |
