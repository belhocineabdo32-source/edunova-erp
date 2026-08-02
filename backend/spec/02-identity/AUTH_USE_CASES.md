# Identity & RBAC — Use Cases

**AUTH-001 — Date: 2026-07-30**

---

## Authentication Use Cases

| ID | Use Case | Primary Actor | Description |
|---|---|---|---|
| UC-AUTH-01 | Login with Email & Password | All users | Authenticate using registered email and password |
| UC-AUTH-02 | Login with Username | All users | Authenticate using username (legacy support) |
| UC-AUTH-03 | Login with Phone & OTP | Student, Parent | Authenticate using SMS one-time code |
| UC-AUTH-04 | Login with SSO | Employee, Teacher | Authenticate via Google Workspace / Azure AD |
| UC-AUTH-05 | Login with Magic Link | Student, Parent | Passwordless login via email link |
| UC-AUTH-06 | Multi-Factor Authentication | Admin, Director | Require TOTP or SMS code after primary auth |
| UC-AUTH-07 | Logout | All users | Terminate active session |
| UC-AUTH-08 | Force Logout | Sys Admin | Terminate another user's session |
| UC-AUTH-09 | Lock Account | System | Auto-lock after repeated failed attempts |
| UC-AUTH-10 | Unlock Account | Sys Admin | Manually unlock a locked account |
| UC-AUTH-11 | Request Password Reset | All users | Request password reset email/link |
| UC-AUTH-12 | Reset Password | All users | Set new password using reset token |
| UC-AUTH-13 | Change Password | All users | Change current password (requires old password) |
| UC-AUTH-14 | Register New User | Self, Admin | Create new user account |
| UC-AUTH-15 | Verify Email | All users | Confirm email ownership via verification link |
| UC-AUTH-16 | Enable MFA | All users | Set up TOTP or phone MFA |
| UC-AUTH-17 | Disable MFA | All users, Sys Admin | Remove MFA (requires confirmation) |
| UC-AUTH-18 | Recover Account | All users | Identity verification + account recovery flow |

## Authorization Use Cases

| ID | Use Case | Primary Actor | Description |
|---|---|---|---|
| UC-AUTH-20 | Assign Role | Sys Admin, Academic Manager | Grant a role to a user within a scope |
| UC-AUTH-21 | Revoke Role | Sys Admin, Academic Manager | Remove a role from a user |
| UC-AUTH-22 | View User Roles | Sys Admin, User | List roles assigned to a user |
| UC-AUTH-23 | Create Role | Sys Admin, Super Admin | Define a new role with permissions |
| UC-AUTH-24 | Update Role | Sys Admin, Super Admin | Modify role permissions |
| UC-AUTH-25 | Delete Role | Sys Admin, Super Admin | Remove a role definition |
| UC-AUTH-26 | Assign Temporary Role | Sys Admin, Academic Manager | Grant a role with expiration |
| UC-AUTH-27 | Delegate Role | User (authorized) | Temporarily grant own role to another user |
| UC-AUTH-28 | Check Permission | System | Verify user has permission for action on resource |
| UC-AUTH-29 | View Effective Permissions | User | See all permissions granted via assigned roles |
| UC-AUTH-30 | Inherit Role | System | Auto-assign derived role (e.g., super-admin inherits all) |

## User Management Use Cases

| ID | Use Case | Primary Actor | Description |
|---|---|---|---|
| UC-AUTH-40 | Provision User | Sys Admin | Create user account with roles |
| UC-AUTH-41 | Deactivate User | Sys Admin | Suspend user account |
| UC-AUTH-42 | Reactivate User | Sys Admin | Restore suspended account |
| UC-AUTH-43 | Delete User | Super Admin | Permanently remove user (GDPR) |
| UC-AUTH-44 | Merge Users | Super Admin | Merge duplicate user records |
| UC-AUTH-45 | View User Profile | User, Sys Admin | View own or others' profile |
| UC-AUTH-46 | Update User Profile | User | Update name, email, phone |
| UC-AUTH-47 | List Users by Scope | Sys Admin, Academic Manager | Filter users by school, role, status |
| UC-AUTH-48 | Bulk Import Users | Sys Admin | CSV import of user accounts |
| UC-AUTH-49 | Link Person Identities | Sys Admin | Link multiple user accounts to one person |

## Session Use Cases

| ID | Use Case | Primary Actor | Description |
|---|---|---|---|
| UC-AUTH-60 | View Active Sessions | User | See own active sessions with device info |
| UC-AUTH-61 | Revoke Session | User | Terminate a specific active session |
| UC-AUTH-62 | Revoke All Sessions | User, Sys Admin | Terminate all sessions for a user |
| UC-AUTH-63 | Remember Me | User | Extend session duration on trusted device |
| UC-AUTH-64 | Session Expiry | System | Automatically expire idle session |

## Audit Use Cases

| ID | Use Case | Primary Actor | Description |
|---|---|---|---|
| UC-AUTH-70 | View Audit Log | Sys Admin, Super Admin | Browse security events with filters |
| UC-AUTH-71 | Export Audit Log | Sys Admin, Super Admin | Download audit log for compliance |
| UC-AUTH-72 | Configure Audit Retention | Super Admin | Set audit log retention period |

## Out of Scope (v1.0)

| Use Case | Reason | Target |
|---|---|---|
| SSO/OAuth/LDAP integration | Complex, requires external system integration | v1.1 |
| MFA enforcement | Optional per school policy | v1.1 |
| Passwordless login | Requires email/phone delivery infrastructure | v1.1 |
| Device tracking | Requires device fingerprinting | v1.1 |
| IP restrictions | Network-level configuration | v1.1 |
| Bulk import | Admin UI feature | v1.1 |
