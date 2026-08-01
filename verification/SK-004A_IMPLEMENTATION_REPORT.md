# SK-004A Implementation Report

**Task:** SK-004A — ICurrentUser Foundation

**Status:** CERTIFIED

**Date:** 2026-07-30

---

## Scope

- **ICurrentUser** (ABC) — abstract interface for the currently authenticated user
- **AnonymousIdentity** — frozen dataclass representing unauthenticated access
- **SystemIdentity** — frozen dataclass representing system/background execution

## Files Created

| File | Purpose |
|---|---|
| `app/domains/shared/current_user.py` | ICurrentUser ABC, AnonymousIdentity, SystemIdentity |
| `tests/domains/shared/test_current_user.py` | 24 unit tests |

## Files Modified

| File | Change |
|---|---|
| `app/domains/shared/__init__.py` | Added ICurrentUser, AnonymousIdentity, SystemIdentity imports and exports |

## Interface Contract

| Property | Type | Description |
|---|---|---|
| `user_id` | `UserId \| None` | Authenticated user's ID, or None |
| `person_id` | `PersonId \| None` | Associated person record, or None |
| `username` | `str \| None` | Login name, or None |
| `roles` | `frozenset[RoleId]` | Assigned roles |
| `permissions` | `frozenset[str]` | Effective permission names |
| `tenant_id` | `str \| None` | Tenant/school identifier |
| `is_authenticated` | `bool` | True if real user authenticated |
| `is_system` | `bool` | True if system/background execution |
| `has_permission(permission)` | `bool` | Permission check |
| `has_role(role)` | `bool` | Role check |

## Concrete Implementations

| Class | Key Behavior |
|---|---|
| `AnonymousIdentity` | `is_authenticated=False`, `is_system=False`, all checks return False |
| `SystemIdentity` | `is_system=True`, `username="system"`, `has_permission()` returns True, `has_role()` returns True |

## Quality Gates

| Gate | Status |
|---|---|
| DDD | ✓ Interface in Shared Kernel; no BC modified |
| Clean Architecture | ✓ Framework independent; no FastAPI, no JWT, no auth |
| SOLID | ✓ I (ISP): lean interface; D (DIP): domain depends on abstraction |
| Framework Independence | ✓ Zero external dependencies beyond stdlib |
| Immutable | ✓ Frozen dataclasses (AnonymousIdentity, SystemIdentity) |
| Thread-safe | ✓ Frozen immutable objects — no mutation possible |
| Async-safe | ✓ No ContextVar, no thread-local, no global singleton |
| Backward Compatible | ✓ Zero breaking changes — no existing code modified |
| Zero BC Changes | ✓ No domain, application, or infrastructure modified |

## Test Results

- **24 new tests:** All passing
- **Shared Kernel:** 120/120 passing (48 identifier + 24 guard + 24 id_generator + 24 current_user)
- **Full regression:** 1081/1081 passing (domain + application)

Test coverage:
- ✓ AnonymousIdentity default and custom behavior
- ✓ SystemIdentity default and custom behavior
- ✓ Authentication state (`is_authenticated`)
- ✓ Role evaluation (`has_role`)
- ✓ Permission evaluation (`has_permission`)
- ✓ Equality (`==`, `!=`, `hash`)
- ✓ Immutability (`FrozenInstanceError` on mutation)
- ✓ Polymorphic dispatch through `ICurrentUser`

## Architecture Compliance

- **Phase 1 of SK-004 migration strategy** completed per blueprint
- `AnonymousIdentity` and `SystemIdentity` are framework-independent
- No infrastructure, no FastAPI, no authentication logic introduced
- Ready for Phase 2 (Infrastructure + DI) and Phase 3 (Audit Fields Migration)
