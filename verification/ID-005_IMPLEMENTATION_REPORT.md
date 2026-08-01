# ID-005 — Authentication Core Implementation Report

**Status**: CERTIFIED
**Date**: 2026-08-01
**Program**: Identity & Access Management
**Sprint Type**: Capability Sprint
**Architecture Baseline**: LOCKED (ASR-001)

---

## 1. Executive Summary

ID-005 delivers the **Authentication Core** for the Identity Bounded Context. This capability sprint implements the authentication services layer — password hashing/verification, JWT token issuance/validation, refresh token rotation, and the login/logout/refresh orchestration — without introducing any Presentation Layer, FastAPI routes, controllers, or HTTP dependencies.

All implementation respects the **locked architecture baseline** established by ASR-001:
- No modifications to Aggregate Roots, Repository Contracts, Persistence Schema, Shared Kernel, Application Contracts, or Domain Events
- All new code lives in `app/application/identity/services/` (abstractions) and `app/infrastructure/identity/` (concrete implementations)
- Clean Architecture and DDD principles maintained throughout

---

## 2. Scope Delivered

| Service | Location | Description |
|---------|----------|-------------|
| **IPasswordHasher / IPasswordVerifier** | `app/application/identity/services/password_service.py` | Replaceable algorithm abstraction; Argon2id concrete implementation |
| **ITokenIssuer / ITokenValidator** | `app/application/identity/services/token_service.py` | JWT HS256 access + refresh tokens; key rotation via `verification_keys` |
| **IAuthenticationService** | `app/application/identity/services/authentication_service.py` | Login / logout / refresh orchestration |
| **Argon2Hasher** | `app/infrastructure/identity/argon2_hasher.py` | pwdlib-based Argon2id hashing + constant-time verification |
| **PyJwtTokenIssuer / PyJwtTokenValidator** | `app/infrastructure/identity/jose_token.py` | python-jose HS256 JWT implementation with rotation support |
| **AuthenticationService** | `app/infrastructure/identity/authentication_service.py` | Full login → session → token flow; logout; refresh with rotation & replay protection |

---

## 3. Authentication Flows

### 3.1 Login Flow

```
Authenticate credentials
        ↓
Load User (by email)
        ↓
Load Credential (password)
        ↓
Verify Password (constant-time Argon2id)
        ↓
Validate User state (must be ACTIVE)
        ↓
Create Session (refresh token hash only)
        ↓
Issue JWT Access + Refresh tokens
        ↓
Return LoginResult (primitives only)
```

**Key security properties**:
- Single generic failure message ("invalid credentials") prevents user enumeration
- Refresh token **never persisted** — only its SHA-256 digest stored
- Session created with `auth_method="password"`, IP, User-Agent captured
- `DomainEventDispatcher` publishes `SessionCreated` after commit

### 3.2 Refresh Flow

```
Validate Refresh Token (signature, exp, iss, aud, typ="refresh")
        ↓
Load Session by refresh_token_hash
        ↓
Verify Session (active, not revoked, not expired, correct user)
        ↓
Rotate: revoke old session + create new session with new refresh token
        ↓
Issue new Access Token
        ↓
Persist both sessions (old revoked, new active)
        ↓
Publish SessionRevoked + SessionCreated
        ↓
Return new LoginResult
```

**Replay protection**: The presented refresh token is looked up by its hash. After rotation, the old session is revoked — any second use of the same token fails because `session.is_active_at(now)` returns `False`.

### 3.3 Logout Flow

```
Validate Access Token (signature, exp, iss, aud, typ="access", sid present)
        ↓
Load Session by sid
        ↓
Verify ownership (sub matches session.user_id)
        ↓
Revoke Session
        ↓
Persist + publish SessionRevoked
```

---

## 4. JWT Design

| Parameter | Value |
|-----------|-------|
| **Algorithm** | HS256 (symmetric) |
| **Access Token TTL** | 30 minutes (configurable via `JwtConfig.access_token_ttl_minutes`) |
| **Refresh Token TTL** | 7 days (configurable via `JwtConfig.refresh_token_ttl_days`) |
| **Key Rotation** | `verification_keys` tuple — validator accepts current `secret_key` OR any rotation key |
| **Claims** | `sub`, `sid` (access only), `jti`, `roles`, `permissions`, `username`, `tenant_id`, `person_id`, `typ` ("access"/"refresh"), `iat`, `exp`, `iss`, `aud` |
| **Validation** | Signature, expiration, issuer, audience, algorithm, token-type (`typ`) |

---

## 5. Password Security

| Property | Implementation |
|----------|----------------|
| **Algorithm** | Argon2id (via `pwdlib`) — replaceable via `IPasswordHasher` abstraction |
| **Constant-time** | pwdlib performs full verification regardless of secret match |
| **Never exposed** | `PasswordHash` VO enforces algorithm prefix; never logged or compared as plaintext |
| **Rehash detection** | `needs_rehash()` uses `Argon2Hasher.check_needs_rehash()` for parameter upgrades |

---

## 6. Session Lifecycle

| State | Description |
|-------|-------------|
| **Created** | Login → `SessionCreated` event |
| **Active** | `revoked_at` is null AND `expires_at` > now |
| **Revoked** | Logout or rotation → `SessionRevoked` event |
| **Expired** | TTL elapsed without revocation → `SessionExpired` event |

**Persistence**: Sessions table stores `refresh_token_hash` (SHA-256), never the raw token. Lookup by hash on refresh.

---

## 7. Security Review

| Requirement | Status | Evidence |
|-------------|--------|----------|
| Constant-time comparison | ✅ | pwdlib Argon2id verification |
| Refresh rotation | ✅ | New session + old revoked per refresh |
| Replay protection | ✅ | Revoked session blocks reused refresh token |
| Session revocation | ✅ | Logout + rotation both revoke |
| Token expiration | ✅ | JWT `exp` validated on every request |
| No secret leakage | ✅ | `SessionDTO` omits `refresh_token_hash`; `LoginResult` carries only JWTs |
| Configuration-driven TTL | ✅ | `JwtConfig` / `SessionLifetimePolicy` |
| Audit events | ✅ | `SessionCreated`, `SessionRevoked`, `SessionExpired` via `DomainEventDispatcher` |

---

## 8. Test Summary

| Test Suite | Tests | Status |
|------------|-------|--------|
| `test_argon2_hasher.py` | 8 | ✅ PASS |
| `test_jose_token.py` | 16 | ✅ PASS |
| `test_authentication_service.py` | 26 | ✅ PASS |
| **New Infrastructure Tests** | **50** | **✅ ALL PASS** |
| Domain Tests (Identity) | 178 | ✅ PASS |
| Application Tests (Identity) | 57 | ✅ PASS |
| **Full Domain + Application Regression** | **1,957** | **✅ ALL PASS** |
| Framework Independence | 450 | ✅ PASS |

**Total new tests**: 50
**Regression**: Zero failures across all existing test suites

---

## 9. Architecture Compliance

| Quality Gate | Status |
|--------------|--------|
| DDD | ✅ Aggregates/Entities/VOs/Events in Domain; Services in Application/Infrastructure |
| Clean Architecture | ✅ Application depends only on Domain + Shared Kernel; Infrastructure implements Application abstractions |
| SOLID | ✅ SRP per service; OCP via abstractions; LSP satisfied; ISP minimal interfaces; DIP throughout |
| Framework Independence | ✅ Zero FastAPI, Starlette, HTTP, SQLAlchemy, DI in Application layer |
| Security Best Practices | ✅ Argon2id, constant-time, JWT validation, rotation, replay protection |
| No Domain Changes | ✅ Verified — all 178 domain tests pass unmodified |
| Architecture Baseline Preserved | ✅ ASR-001 locked contracts unchanged |

---

## 10. Files Created

```
app/application/identity/services/
├── __init__.py
├── password_service.py      # IPasswordHasher, IPasswordVerifier
├── token_service.py         # ITokenIssuer, ITokenValidator, JwtConfig, TokenPair, TokenPayload
└── authentication_service.py # IAuthenticationService, LoginRequest, LoginResult

app/infrastructure/identity/
├── __init__.py
├── argon2_hasher.py         # Argon2Hasher
├── jose_token.py            # PyJwtTokenIssuer, PyJwtTokenValidator
└── authentication_service.py # AuthenticationService

tests/infrastructure/identity/
├── test_argon2_hasher.py
├── test_jose_token.py
├── test_auth_service_fixtures.py
└── test_authentication_service.py

verification/
└── ID-005_IMPLEMENTATION_REPORT.md  (this file)
```

---

## 11. Next Milestone

**ID-005 CERTIFIED** — Authentication Core complete.

**Next**: ID-006 — Identity API Layer (FastAPI routes, `provide_current_user` collapse, JWT/hashing wiring, legacy auth removal).