# Authentication Runbook

**Document:** Authentication Operational Runbook

**Program:** EduNova ERP

**Bounded Context:** Identity

**Version:** 1.0

**Status:** APPROVED

**Applies To:**

- ID-005 Authentication Core
- ID-006 Presentation Adapter
- Production Operations

---

# Purpose

This document describes the operational procedures for running,
maintaining and securing the Identity authentication subsystem.

This is an operational document.

It does NOT describe implementation details.

---

# Components

Authentication consists of:

- Password Verification
- Password Hashing
- JWT Access Tokens
- Refresh Tokens
- Session Management
- Token Rotation
- Session Revocation

---

# Architecture

```
Client
│
▼
Authentication Service
│
├── Password Verifier
├── JWT Issuer
├── JWT Validator
├── Session Service
└── Refresh Rotation
│
▼
Identity Persistence
```

---

# Operational Parameters

| Parameter | Value | Source of Truth |
|-----------|-------|-----------------|
| Password hash algorithm | Argon2id (pwdlib) | `IPasswordHasher` / `Argon2Hasher` |
| JWT algorithm | HS256 (symmetric) | `PyJwtTokenIssuer` / `PyJwtTokenValidator` |
| Access token TTL | 30 minutes | `JwtConfig.access_token_ttl_minutes` |
| Refresh token TTL | 7 days | `JwtConfig.refresh_token_ttl_days` |
| Session TTL | 7 days (configurable) | `SessionLifetimePolicy.session_ttl_days` |
| Refresh token persistence | SHA-256 digest only | Sessions table `refresh_token_hash` |
| Key rotation window | Current `secret_key` + all `verification_keys` accepted | `JwtConfig.verification_keys` |

All TTL values are configuration-driven. Confirm the deployed values
against environment configuration before performing maintenance.

---

# Production Deployment

## Pre-Deployment Checklist

1. Verify JWT `secret_key` is provisioned via a secure secret store.
   Never commit or log the signing key.
2. Confirm `JwtConfig` TTL values match the approved operational policy.
3. Confirm database migrations for the Sessions table are applied.
4. Confirm password hashing parameters (Argon2id) meet the current
   organizational baseline.
5. Verify alerting and logging endpoints are reachable (see Monitoring).

## Deployment Steps

1. Deploy the application build with zero-downtime rollout
   (rolling deployment; the Authentication Service is stateless).
2. Run the authentication smoke tests:
   - Login with a known valid credential succeeds.
   - Login with an invalid password fails with the generic
     "invalid credentials" message.
   - Access token is rejected after expiry.
   - Refresh token rotates: old session revoked, new session active.
   - Logout revokes the active session.
3. Confirm `SessionCreated` / `SessionRevoked` events appear in the
   audit stream.
4. Mark the deployment green only when all smoke tests pass.

## Rollback Procedure

1. Revert to the previous release using the standard release process.
2. No data migration is required — the authentication store is
   backward compatible; sessions remain valid until TTL expiry.
3. Re-run the authentication smoke tests after rollback.

---

# Key Rotation

## Rotation Procedure

The validator accepts the current `secret_key` OR any key listed in
`verification_keys`, allowing overlapping validity during rotation.

1. Generate a new random HS256 key (minimum 256-bit entropy).
2. Add the current `secret_key` to `verification_keys`.
3. Promote the new key to `secret_key`.
4. Deploy the configuration change (no application restart order
   requirement; validator reads both keys).
5. Keep the old key in `verification_keys` for a grace period
   covering the maximum remaining token lifetime (refresh TTL +
   access TTL).
6. After the grace period, remove the old key from `verification_keys`.
7. Rotate again before the stored key material approaches its
   retirement age.

## Rotation Rules

- Never reuse a retired key.
- Never leave the old key as `secret_key` and the new key only in
  `verification_keys`.
- If compromise is suspected, follow the Incident Response procedure
  below instead of a planned rotation.

---

# Monitoring

## Metrics

- Login success / failure rates (per tenant, per IP).
- Refresh success / failure rates (elevated failures may indicate
  token replay or rotation bugs).
- Active session count and session revocation rate.
- Token issuance latency.
- Failed password verification attempts (lockout thresholds).

## Logs / Events

- `SessionCreated` — session opened.
- `SessionRevoked` — session closed (logout or rotation).
- `SessionExpired` — TTL elapsed without revocation.
- Audit entries must never contain: plaintext passwords, raw refresh
  tokens, or password hashes.

## Alerts

- Alert on abnormal login failure spikes (possible credential stuffing
  or brute force).
- Alert on refresh replay detections (presented refresh token already
  revoked by rotation).
- Alert on any JWT configuration change (secret rotation, TTL changes).
- Alert on Authentication Service error rate above threshold.

---

# Incident Response

## Suspected Secret Compromise

1. Immediately generate and promote a new `secret_key` (see Key
   Rotation), keeping the compromised key accepted only long enough
   to avoid a full logout storm — then remove it promptly.
2. Revoke all active sessions: run session revocation for affected
   users; if broad compromise is suspected, revoke all sessions and
   require re-login.
3. Force password reset for affected users.
4. Investigate the audit stream for the exposure window.
5. Document the incident per the incident management process.

## Brute Force / Credential Stuffing

1. Confirm lockout thresholds are enforced (account locked state
   blocks authentication per domain invariants).
2. Block offending source IPs at the edge.
3. Review login failure logs for the attack window.
4. Require affected accounts to re-authenticate after lockout expiry.

## Replay Attack on Refresh Tokens

1. A reused refresh token fails because its session was revoked on
   rotation — this is expected and safe.
2. If replays cluster on one account, revoke that user's sessions and
   force re-login.

## Degraded Service

1. Authentication Service is stateless — restart any unhealthy replica.
2. Verify Identity Persistence is reachable (session lookup depends on
   it).
3. If persistence is unavailable, token validation of unexpired access
   tokens continues (stateless), but refresh and revocation fail.

---

# Maintenance

## Routine Maintenance

- Review Argon2id parameters against the current baseline; run
  `needs_rehash()` detection and rehash on next successful login when
  parameters are stale.
- Review session store growth; expired sessions should be purged
  according to retention policy.
- Review `verification_keys` — remove retired keys on schedule.
- Confirm TTL configuration still matches the security policy.

## Session Housekeeping

- Expired sessions: TTL elapsed without revocation → `SessionExpired`,
  then purge per retention policy.
- Revoked sessions: retained for audit until retention expiry.

---

# Escalation

| Severity | Condition | Action |
|----------|-----------|--------|
| SEV-1 | Confirmed secret compromise | Immediate rotation + mass session revocation + incident process |
| SEV-2 | Brute force attack in progress | Block sources, enforce lockout, incident process |
| SEV-3 | Elevated refresh failures | Investigate rotation/replay logs |
| SEV-4 | Configuration drift | Review config against this runbook |

---

# Related Documents

- `verification/ID-005_IMPLEMENTATION_REPORT.md` — Authentication Core
  implementation report (CERTIFIED).
- `docs/architecture/identity/application-matrix.md` — Identity
  application contracts.
- `docs/architecture/identity/domain-events.md` — Identity event
  catalog (`SessionCreated`, `SessionRevoked`, `SessionExpired`).
- `docs/architecture/adr/ADR-026-identity-bounded-context.md` —
  Identity bounded context decision.
