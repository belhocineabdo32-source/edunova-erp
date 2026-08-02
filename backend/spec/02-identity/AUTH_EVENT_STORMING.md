# Identity & RBAC — Event Storming

**AUTH-001 — Date: 2026-07-30**

---

## Domain Events

| Event | Trigger | Producer | Consumers | Notes |
|---|---|---|---|---|
| UserRegistered | Self-registration or admin provisioning | Identity BC | Notifications, Audit | Contains user_id, email, registration_method |
| UserVerified | Email/phone verification complete | Identity BC | Notifications | verification_method (email/sms) |
| UserActivated | Account enabled | Identity BC | Notifications, Audit | admin_id if activated by admin |
| UserSuspended | Admin suspension or security event | Identity BC | All BCs | Suspended users lose all access |
| UserReactivated | Admin restores suspended account | Identity BC | Notifications | |
| UserTerminated | Account permanently deleted | Identity BC | All BCs (GDPR cleanup) | |
| UserLocked | Auto-lock after max failed attempts | Identity BC | Notifications | max_attempts, lockout_duration |
| UserUnlocked | Manual unlock by admin | Identity BC | Audit | |
| PasswordChanged | User changes password | Identity BC | Notifications | Requires notification (security) |
| PasswordReset | Password reset flow completed | Identity BC | Notifications | reset_method (email/sms) |
| UserLoggedIn | Successful authentication | Identity BC | Audit | Contains IP, device, auth_method |
| UserLoggedOut | User initiates logout | Identity BC | Audit | |
| SessionExpired | Session TTL reached | Identity BC | Audit | |
| SessionRevoked | Force logout by admin | Identity BC | Audit | revoking_admin_id |
| MFAEnabled | User activates MFA | Identity BC | Audit | mfa_method (totp/sms) |
| MFADisabled | User deactivates MFA | Identity BC | Audit | |
| RoleAssigned | Role granted to user | Identity BC | Audit | Contains role_id, scope, assigned_by |
| RoleRevoked | Role removed from user | Identity BC | Audit | |
| PermissionGranted | Direct permission added | Identity BC | Audit | For permission-based overrides |
| PermissionRevoked | Direct permission removed | Identity BC | Audit | |
| TemporaryRoleExpired | Auto-expiry of temporary role | Identity BC | Audit | System-triggered |
| DelegatedRoleAssigned | Role delegated by another user | Identity BC | Audit | delegator_id, expiry |
| DelegatedRoleRevoked | Delegation cancelled | Identity BC | Audit | |
| LoginFailed | Failed authentication attempt | Identity BC | Audit | reason (wrong_password, locked, etc.) |
| BruteForceDetected | Multiple rapid failed attempts | Identity BC | Audit, Sys Admin | source_ip, attempt_count |

## Commands

| Command | Handler | Events Raised |
|---|---|---|
| RegisterUser | RegisterUserHandler | UserRegistered |
| VerifyUser | VerifyUserHandler | UserVerified |
| ActivateUser | ActivateUserHandler | UserActivated |
| SuspendUser | SuspendUserHandler | UserSuspended |
| ReactivateUser | ReactivateUserHandler | UserReactivated |
| TerminateUser | TerminateUserHandler | UserTerminated |
| LockUser | LockUserHandler (auto) | UserLocked |
| UnlockUser | UnlockUserHandler | UserUnlocked |
| ChangePassword | ChangePasswordHandler | PasswordChanged |
| ResetPassword | ResetPasswordHandler | PasswordReset |
| Login | LoginHandler | UserLoggedIn, LoginFailed |
| Logout | LogoutHandler | UserLoggedOut |
| RevokeSession | RevokeSessionHandler | SessionRevoked |
| EnableMFA | EnableMFAHandler | MFAEnabled |
| DisableMFA | DisableMFAHandler | MFADisabled |
| AssignRole | AssignRoleHandler | RoleAssigned |
| RevokeRole | RevokeRoleHandler | RoleRevoked |
| DelegateRole | DelegateRoleHandler | DelegatedRoleAssigned |
| CheckPermission | CheckPermissionHandler (query) | None (read-only) |

## Policies

| Policy | Trigger | Action |
|---|---|---|
| AccountLockoutPolicy | LoginFailed count > threshold | Raise LockUser command |
| PasswordExpiryPolicy | PasswordChanged time > max_age | Require password change on next login |
| TemporaryRoleExpiryPolicy | TemporaryRole assignment time > duration | Raise TemporaryRoleExpired event |
| SessionTimeoutPolicy | Session idle time > max_idle | Raise SessionExpired event |
| BruteForcePolicy | LoginFailed from same IP > rate_limit | Raise BruteForceDetected event |
| AuditLogPolicy | Any identity event | Write to audit log |

## Bounded Context Integration

```
Identity BC ──── UserRegistered ──────► Notifications (welcome email)
Identity BC ──── UserSuspended ───────► All BCs (invalidate tokens/cache)
Identity BC ──── UserTerminated ──────► All BCs (GDPR cleanup)
Identity BC ──── RoleAssigned ────────► Audit (compliance log)
Identity BC ──── RoleRevoked ─────────► Audit (compliance log)
Identity BC ──── PasswordChanged ─────► Notifications (security alert)
```

## Event Flow Diagram

```
RegisterUser ──► UserRegistered ──► Notifications: welcome email
                                 ──► Audit: user_created

Login ─────────► UserLoggedIn ────► Audit: login_recorded
LoginFailed ───► LoginFailed ─────► Audit: failed_attempt
                                     │
                        AccountLockoutPolicy
                                     │
                                     ▼
                                  LockUser ──► UserLocked ──► Notifications: account_locked

ChangePassword ► PasswordChanged ─► Notifications: password_changed
                                 ──► Audit: password_change

AssignRole ────► RoleAssigned ────► Audit: role_assigned
                                 ──► (future) Permissions: invalidate cache

SessionExpired ► SessionExpired ──► Audit: session_expired
```
