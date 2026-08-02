# Identity Bounded Context — Domain Event Catalog

**Version:** 1.0  
**Date:** 2026-07-31  
**Status:** FROZEN (part of ASR-001 Architecture Baseline)

---

## Event Inventory

| # | Event | Aggregate | Publisher Method | Version | Past-Tense | Expected Consumers |
|---|-------|-----------|------------------|---------|------------|-------------------|
| 1 | `UserCreated` | User | `User.create()` | 1 | ✅ | Admission, Finance, Teaching, Assessment |
| 2 | `UserActivated` | User | `User.activate()` | 1 | ✅ | Admission, Finance |
| 3 | `UserDisabled` | User | `User.disable()` | 1 | ✅ | Admission, Finance |
| 4 | `UserReactivated` | User | `User.reactivate()` | 1 | ✅ | Admission, Finance |
| 5 | `UserLocked` | User | `User.lock()` | 1 | ✅ | Admission, Finance |
| 6 | `UserUnlocked` | User | `User.unlock()` | 1 | ✅ | Admission, Finance |
| 7 | `UserTerminated` | User | `User.terminate()` | 1 | ✅ | Admission, Finance |
| 8 | `PasswordChanged` | User | `User.change_password()` | 1 | ✅ | Security audit log |
| 9 | `RoleAssigned` | RoleAssignment | `RoleAssignment.create()` | 1 | ✅ | Teaching, Assessment, Finance |
| 10 | `RoleRevoked` | RoleAssignment | `RoleAssignment.revoke()` | 1 | ✅ | Teaching, Assessment, Finance |
| 11 | `SessionCreated` | Session | `Session.create()` | 1 | ✅ | Audit, Security monitoring |
| 12 | `SessionRevoked` | Session | `Session.revoke()` | 1 | ✅ | Audit, Security monitoring |
| 13 | `SessionExpired` | Session | `Session.expire()` | 1 | ✅ | Audit, Security monitoring |

**Total: 13 events**

---

## Verification Checklist

| Criterion | Status | Notes |
|-----------|--------|-------|
| Past-tense naming | ✅ PASS | All 13 events use past tense |
| Single publisher per event | ✅ PASS | Each event emitted from exactly one aggregate method |
| Aggregate identified | ✅ PASS | `aggregate_type` field in every event |
| Version included | ✅ PASS | All extend frozen `DomainEvent` base (version=1) |
| Expected consumers documented | ✅ PASS | ADR-026 Section 10 + this catalog |
| No duplicate semantics | ✅ PASS | `UserDisabled` ≠ `UserLocked`; `SessionRevoked` ≠ `SessionExpired` |
| No missing lifecycle event | ✅ PASS | All User status transitions covered; Session revocation + expiry covered; RoleAssignment creation + revocation covered |

---

## Event Payloads

### UserCreated
```python
@dataclass(frozen=True, kw_only=True)
class UserCreated(DomainEvent):
    user_id: str
    email: str
    username: str | None = None
    person_id: str | None = None
```

### UserActivated
```python
@dataclass(frozen=True, kw_only=True)
class UserActivated(DomainEvent):
    user_id: str
```

### UserDisabled
```python
@dataclass(frozen=True, kw_only=True)
class UserDisabled(DomainEvent):
    user_id: str
    reason: str | None = None
```

### UserReactivated
```python
@dataclass(frozen=True, kw_only=True)
class UserReactivated(DomainEvent):
    user_id: str
```

### UserLocked
```python
@dataclass(frozen=True, kw_only=True)
class UserLocked(DomainEvent):
    user_id: str
    reason: str | None = None
```

### UserUnlocked
```python
@dataclass(frozen=True, kw_only=True)
class UserUnlocked(DomainEvent):
    user_id: str
```

### UserTerminated
```python
@dataclass(frozen=True, kw_only=True)
class UserTerminated(DomainEvent):
    user_id: str
    reason: str | None = None
```

### PasswordChanged
```python
@dataclass(frozen=True, kw_only=True)
class PasswordChanged(DomainEvent):
    user_id: str
    password_version: int
```

### RoleAssigned
```python
@dataclass(frozen=True, kw_only=True)
class RoleAssigned(DomainEvent):
    assignment_id: str
    user_id: str
    role_id: str
```

### RoleRevoked
```python
@dataclass(frozen=True, kw_only=True)
class RoleRevoked(DomainEvent):
    assignment_id: str
    user_id: str
    role_id: str
```

### SessionCreated
```python
@dataclass(frozen=True, kw_only=True)
class SessionCreated(DomainEvent):
    session_id: str
    user_id: str
    issued_at: datetime
    expires_at: datetime
```

### SessionRevoked
```python
@dataclass(frozen=True, kw_only=True)
class SessionRevoked(DomainEvent):
    session_id: str
    user_id: str
```

### SessionExpired
```python
@dataclass(frozen=True, kw_only=True)
class SessionExpired(DomainEvent):
    session_id: str
    user_id: str
```

---

## Consumer Mapping (ADR-026 §10)

Identity **publishes** the above events. Other BCs consume via Anti-Corruption Layer.

Identity **consumes no business events** from other BCs — it remains a dependency root with no inbound event coupling.

| Event | Consumers (Expected) |
|-------|---------------------|
| `UserCreated` | Admission (Person linkage), Finance (BillingAccount creation), Teaching (Teacher setup), Assessment (Student enrollment) |
| `UserActivated` | Admission (pipeline progression), Finance (account activation) |
| `UserDisabled` | Admission (contact suspension), Finance (billing hold) |
| `UserReactivated` | Admission, Finance |
| `UserLocked` | Admission, Finance |
| `UserUnlocked` | Admission, Finance |
| `UserTerminated` | Admission (archive), Finance (account closure) |
| `PasswordChanged` | Security audit log (append-only) |
| `RoleAssigned` | Teaching (teacher permissions), Assessment (student access), Finance (role-based approvals) |
| `RoleRevoked` | Teaching, Assessment, Finance |
| `SessionCreated` | Audit trail, Security monitoring |
| `SessionRevoked` | Audit trail, Security monitoring |
| `SessionExpired` | Audit trail, Security monitoring |

---

## Governance

- This catalog is **FROZEN** as part of ASR-001 Architecture Baseline.
- New events require: Repository Audit → Architecture Proposal → ADR → Architecture Review → Implementation → Regression → Documentation → Certification.
- Per ADR-025, no Shared Kernel expansion for event types — Identity owns its event catalog.
- Per ADR-026, Identity publishes; other BCs consume via ACL.

---

*Generated as part of ASR-001 Architecture Stabilization Review — Review 3: Domain Event Audit*