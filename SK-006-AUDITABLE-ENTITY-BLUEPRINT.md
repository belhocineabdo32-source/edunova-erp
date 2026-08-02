# SK-006 — AuditableEntity Architecture Blueprint

**Status:** Blueprint Draft

**Date:** 2026-07-30

**Version:** 1.0

---

## Repository Audit

### Timestamp Fields

| Field | ORM Models (`app/models/`) | BC Tables (`infra/persistence/`) | Domain Entities | Inconsistency |
|---|---|---|---|---|
| `created_at` | Present on all 15+ models via `TimestampMixin` | Present on all BC tables (`DateTime(timezone=True)`) | `AdmissionNote`, `WorkflowDefinition`, `AssessmentRecommendation` — ad-hoc | 3 domain entities define it ad-hoc; none inherit from a shared base |
| `updated_at` | Present on all models via `TimestampMixin` | Present on most BC tables | `WorkflowDefinition` only | Missing from domain entities that aren't the Workflow BC |
| `deleted_at` | **None** | **None** | **None** | Soft delete not yet supported |

### Actor Fields

| Field | ORM Models | BC Tables | Domain Entities | Type | Issue |
|---|---|---|---|---|---|
| `created_by` | Present via `AuditMixin` | Present on 6+ tables (`String(36)`) | `AdmissionNote.created_by: str` | `str \| None` | Not `UserId`; inconsistent default (empty string vs None) |
| `updated_by` | Present via `AuditMixin` | Present on 6+ tables (`String(36)`) | **None** in domain | `str \| None` | Not `UserId`; never set in domain code |
| `authorized_by` | N/A | Finance tables (`String(255)`) | `Refund`, `FinancialDiscount`, `CreditTransfer`, `CashSession` events | `str` | Not `UserId`; required (not nullable); no domain abstraction |
| `audited_by` | N/A | Finance tables | `CashSession.audit(audited_by: str)` | `str` | Passed as method parameter, not stored on entity |

### AuditMixin (ORM Layer)

**Location:** `app/shared/database/base.py:36-45`

```python
class AuditMixin:
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    updated_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
```

**Used by:** `BaseModel` which is the base for all old ORM models (User, Student, Teacher, etc.). The newer BC tables (Program, Assessment, Group, Finance, etc.) define their own columns independently — they **do not** use `AuditMixin`.

### TimestampMixin (ORM Layer)

**Location:** `app/shared/database/base.py:23-33`

```python
class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

**Issues:**
- Uses `datetime.utcnow` (naive) instead of `datetime.now(timezone.utc)` (timezone-aware)
- BC Core tables use `DateTime(timezone=True)` with timezone-aware lambdas — **inconsistent**

### Duplication Summary

1. **3 domain entities** define `created_at` ad-hoc (`AdmissionNote`, `WorkflowDefinition`, `AssessmentRecommendation`) — no shared base
2. **2 timestamp implementations** — naive (`TimestampMixin`) vs timezone-aware (all BC Core tables)
3. **4 actor trackers** — `created_by`, `updated_by`, `authorized_by`, `audited_by` — all as `str`, none as `UserId`
4. **2 created_by defaults** — `None` (ORM AuditMixin) vs `""` (AdmissionNote, Finance tables)
5. **Zero soft delete support** — no `deleted_at`/`deleted_by` anywhere

---

## Design Goals

| Requirement | Priority |
|---|---|
| Created timestamp (`created_at`) | **Required** |
| Last modified timestamp (`updated_at`) | **Required** |
| Created by UserId (`created_by: UserId \| None`) | **Required** |
| Updated by UserId (`updated_by: UserId \| None`) | **Required** |
| Optional soft delete (`deleted_at`, `deleted_by`) | **Future** |
| Support `SystemIdentity` | **Required** |
| Support `AnonymousIdentity` | **Required** |
| Background job compatibility | **Required** |
| Event sourcing compatibility | **Desirable** |
| No SQLAlchemy dependency | **Required** |
| No FastAPI dependency | **Required** |
| Immutable where appropriate | **Required** |
| Thread-safe | **Required** |

---

## Candidate Designs

### Option A — Inheritable Mixin (`AuditableEntity` base class)

```
Domain Layer:
  ┌─────────────────────────────────────┐
  │  Entity (Shared Kernel)             │
  │    id: IdT                          │
  └──────────────────┬──────────────────┘
                     │
  ┌──────────────────▼──────────────────┐
  │  AuditableEntity (Shared Kernel)    │
  │    created_at: datetime             │
  │    updated_at: datetime             │
  │    created_by: UserId | None        │
  │    updated_by: UserId | None        │
  │    _touch() method                  │
  └──────────────────┬──────────────────┘
                     │
  ┌──────────────────▼──────────────────┐
  │  MyDomainEntity                     │
  │    (business fields)                │
  └─────────────────────────────────────┘
```

**Approach:** New abstract base class between `Entity` and concrete entities. Entities that need audit fields inherit from `AuditableEntity` instead of `Entity`. Aggregate roots that need audit get a parallel `AuditableAggregateRoot`.

```python
@dataclass
class AuditableEntity(Entity[IdT]):
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: UserId | None = None
    updated_by: UserId | None = None

    def _touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)
```

**Pros:**
- Simple inheritance — entities just change their base class
- `_touch()` available to all subclasses for `updated_at` refresh
- Works with both `Entity` and `AggregateRoot` via parallel hierarchies

**Cons:**
- Forces all fields on every entity that inherits — violates ISP for entities that need only `created_at` but not `updated_by`
- Diamond inheritance problem if another mixin is added later
- Parallel `AuditableAggregateRoot` adds hierarchy complexity
- Tight coupling between base class layout and all subclasses

---

### Option B — Embedded Value Object (`AuditInfo`)

```
┌──────────────────────────────────────┐
│  MyDomainEntity                      │
│    id: MyId                          │
│    audit_info: AuditInfo             │  ← Value Object
│    (business fields)                 │
└──────────────────────────────────────┘

┌──────────────────────────────────────┐
│  AuditInfo (Value Object, frozen)    │
│    created_at: datetime              │
│    updated_at: datetime | None       │
│    created_by: UserId | None         │
│    updated_by: UserId | None         │
│    deleted_at: datetime | None       │
│    deleted_by: UserId | None         │
│                                      │
│    factory: create() → new entity    │
│    touch(by: UserId) → updated copy  │
│    delete(by: UserId) → deleted copy │
└──────────────────────────────────────┘
```

**Approach:** `AuditInfo` is a frozen `@dataclass` Value Object in the Shared Kernel. Entities that need auditing compose an `AuditInfo` field. The VO is immutable — updates produce new instances (functional updates).

```python
@dataclass(frozen=True)
class AuditInfo:
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = None
    created_by: UserId | None = None
    updated_by: UserId | None = None
    deleted_at: datetime | None = None
    deleted_by: UserId | None = None

    def touch(self, by: UserId | None = None) -> AuditInfo:
        return dataclasses.replace(
            self,
            updated_at=datetime.now(timezone.utc),
            updated_by=by,
        )

    def mark_deleted(self, by: UserId | None = None) -> AuditInfo:
        return dataclasses.replace(
            self,
            deleted_at=datetime.now(timezone.utc),
            deleted_by=by,
        )
```

**Pros:**
- Composition over inheritance — opt-in per entity
- Immutable by design — thread-safe
- Framework-independent
- Future-proof: soft delete fields are built-in without affecting entities
- Works equally well with `Entity` and `AggregateRoot`
- Testable in isolation

**Cons:**
- Each entity that wants auditing must declare `audit_info: AuditInfo` explicitly
- Domain services/policies must access `entity.audit_info` rather than top-level fields
- Entity `__init__` gains an extra parameter

---

### Option C — Granular Composition (`CreationInfo` + `ModificationInfo`)

```
┌──────────────────────────────────────┐
│  MyDomainEntity                      │
│    id: MyId                          │
│    created: CreationInfo             │
│    modified: ModificationInfo | None │
└──────────────────────────────────────┘
```

**Approach:** Split audit into two VOs — one for creation (immutable after creation), one for modification (updated on each change). Entities that need only creation tracking (e.g., `AdmissionNote`) use only `CreationInfo`.

**Pros:**
- Maximum granularity — entities pick exactly what they need
- Clear separation of concerns

**Cons:**
- Two VOs instead of one — more files, more imports
- Entities that need both (most aggregates) must manage two fields
- Over-engineered for the current use case — the codebase consistently pairs create/update fields

---

### Option D — Adapter/Decorator Pattern

**Approach:** Keep entities audit-agnostic. Use an application-layer decorator that captures `ICurrentUser` before handler execution and writes audit data after. Audit data stored externally (separate audit table or log).

**Pros:**
- Entities stay completely pure — zero audit concerns
- Full audit trail capability (before/after snapshots)
- Event sourcing compatible

**Cons:**
- Cannot retrieve `created_by`/`created_at` from the entity itself — requires secondary query
- Over-engineered for simple field tracking
- violates the requirement that audit info lives on the entity
- `created_by` is domain-relevant (admission notes, financial authorization) — hiding it in a separate log breaks the Ubiquitous Language

---

## Interaction Analysis

### With Identifier (`UserId`, `PersonId`)

| Option | Interaction | Verdict |
|---|---|---|
| A (Inheritance) | Fields typed as `UserId \| None`. Import from `identifier.py` | ✅ Natural |
| B (AuditInfo) | VO fields typed as `UserId \| None`. Import from `identifier.py` | ✅ Natural |
| C (Granular) | Same as B — two VOs | ✅ Natural |
| D (Adapter) | No direct interaction — audit stored externally | ✅ but `created_by` retrievable only via query |

### With ICurrentUser

| Option | Interaction | Verdict |
|---|---|---|
| A | Handler passes `current_user.user_id` to entity constructor/touch | ✅ Phase 2 integration |
| B | `AuditInfo.create()` accepts `current_user: ICurrentUser` or `user_id: UserId \| None` | ✅ Explicit, clean |
| C | Same as B | ✅ |
| D | Decorator reads `ICurrentUser` from DI — no entity interaction | ✅ But entity has no audit fields |

### With Domain Events

| Option | Interaction | Verdict |
|---|---|---|
| A | Events carry audit fields only if entity does. No direct coupling | ✅ |
| B | Event can reference `entity.audit_info` for who performed the operation | ✅ Clean |
| C | Same as B | ✅ |
| D | Events carry operation info independently | ✅ |

### With Repositories

| Option | Interaction | Verdict |
|---|---|---|
| A | Mapper reads/writes audit fields from entity to row | ✅ Direct mapping |
| B | Mapper reads `entity.audit_info.created_at` → `row["created_at"]` | ✅ One level of indirection |
| C | Mapper reads `entity.created.created_at` | ✅ Two levels of indirection |
| D | No audit fields on entity — mapper unaffected | ✅ But secondary storage needed |

### With SQLAlchemy (Infrastructure)

All options: Domain entities remain SQLAlchemy-unaware. The mapper layer handles conversion. No domain change.

### With Application Handlers

| Scenario | A | B | C | D |
|---|---|---|---|---|
| Create entity with audit | Constructor sets fields | `AuditInfo.create()` → assign | `CreationInfo()` → assign | Decorator writes after handler |
| Update entity touch | `entity._touch(current_user.user_id)` | `entity.audit_info = entity.audit_info.touch(user_id)` | `entity.modified = entity.modified.touch(user_id)` | Decorator writes second row |
| Read created_by | `entity.created_by` | `entity.audit_info.created_by` | `entity.created.created_by` | Secondary query |

### With Finance BC (authorized_by)

Finance BC uses `authorized_by: str` on `Refund`, `FinancialDiscount`, `CreditTransfer`, and `CashSession.audit()`. Under Option B, these would migrate to `audit_info: AuditInfo` where `authorized_by` maps to `AuditInfo.created_by`.

### With Workflow BC (`created_at`, `updated_at`)

WorkflowDefinition currently defines `created_at` and `updated_at` as ad-hoc fields with `_touch()`. Under Option B, these become `audit_info: AuditInfo`, and `_touch()` becomes `self.audit_info = self.audit_info.touch(by=user_id)`.

---

## Architecture Decision

### Recommendation: Option B — `AuditInfo` Value Object (Composition)

**Rationale:**

1. **Composition over inheritance** — DDD favors Value Objects over base class taxonomies for cross-cutting concerns. Audit metadata is a classic Value Object: defined by its attributes, interchangeable when values match, no identity.

2. **Framework independence** — `AuditInfo` lives in `app/domains/shared/audit_info.py`. Zero imports from SQLAlchemy, FastAPI, or JWT. Pure Python dataclass.

3. **Immutable by default** — Frozen dataclass makes audit info thread-safe. Updates produce new instances via `dataclasses.replace()` — no mutator methods.

4. **Opt-in per entity** — `AdmissionNote` can declare `audit_info: AuditInfo` without carrying `updated_at`/`deleted_at` overhead. `BillingAccount` can declare `audit_info` with full fields. No ISP violation.

5. **Future-ready** — Soft delete fields (`deleted_at`, `deleted_by`) live in `AuditInfo` without affecting entity schema. Entities that don't need soft delete simply ignore them.

6. **Mapper-friendly** — One level of indirection (`entity.audit_info.created_at`) is a minor cost for clear separation of concerns.

7. **Parallel hierarchy not needed** — Unlike Option A, no need for `AuditableEntity` + `AuditableAggregateRoot`. Both `Entity` and `AggregateRoot` simply add `audit_info: AuditInfo = field(default_factory=AuditInfo.create)`.

### Rejected Options

| Option | Reason |
|---|---|
| A (Inheritance) | ISP violation; forces audit fields on entities that don't need them; diamond inheritance risk; two parallel hierarchies needed |
| C (Granular) | Over-engineered — codebase consistently pairs create/update fields; no entity today needs `created_at` without `updated_at` |
| D (Adapter) | Entity cannot answer "who created this?" without external query; violates Ubiquitous Language for admission notes and financial authorizations |

---

## Recommended Model

### `app/domains/shared/audit_info.py`

```python
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.shared.identifier import UserId


@dataclass(frozen=True)
class AuditInfo:
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = None
    created_by: UserId | None = None
    updated_by: UserId | None = None
    deleted_at: datetime | None = None
    deleted_by: UserId | None = None

    @staticmethod
    def create(by: UserId | None = None) -> AuditInfo:
        now = datetime.now(timezone.utc)
        return AuditInfo(created_at=now, created_by=by)

    def touch(self, by: UserId | None = None) -> AuditInfo:
        return AuditInfo(
            created_at=self.created_at,
            updated_at=datetime.now(timezone.utc),
            created_by=self.created_by,
            updated_by=by,
            deleted_at=self.deleted_at,
            deleted_by=self.deleted_by,
        )

    def mark_deleted(self, by: UserId | None = None) -> AuditInfo:
        return AuditInfo(
            created_at=self.created_at,
            updated_at=datetime.now(timezone.utc),
            created_by=self.created_by,
            updated_by=self.updated_by,
            deleted_at=datetime.now(timezone.utc),
            deleted_by=by,
        )
```

### Usage Pattern — Entity

```python
@dataclass(kw_only=True)
class AdmissionNote(Entity[UUID]):
    content: str = ""
    audit_info: AuditInfo = field(default_factory=AuditInfo.create)

    # before: created_by: str = "", created_at: datetime | None = None
```

### Usage Pattern — AggregateRoot

```python
@dataclass(kw_only=True)
class Lesson(AggregateRoot[str]):
    group_id: str
    audit_info: AuditInfo = field(default_factory=AuditInfo.create)

    def begin(self, teacher_name: str, by: UserId | None = None) -> None:
        self._increment_version()
        self.audit_info = self.audit_info.touch(by=by)
        self.record_event(LessonStarted(...))
```

### Infrastructure Mapping

```python
# in mapper:
row["created_at"] = entity.audit_info.created_at
row["updated_at"] = entity.audit_info.updated_at
row["created_by"] = str(entity.audit_info.created_by) if entity.audit_info.created_by else None
row["updated_by"] = str(entity.audit_info.updated_by) if entity.audit_info.updated_by else None

# reverse:
created_by = UserId(row["created_by"]) if row.get("created_by") else None
updated_by = UserId(row["updated_by"]) if row.get("updated_by") else None
audit_info = AuditInfo(
    created_at=row["created_at"],
    updated_at=row.get("updated_at"),
    created_by=created_by,
    updated_by=updated_by,
)
```

### Shared Kernel Exports

```python
# app/domains/shared/__init__.py
from app.domains.shared.audit_info import AuditInfo

__all__ = [
    ...
    "AuditInfo",
    ...
]
```

---

## Migration Strategy

### Phase 1 — Create AuditInfo (SK-006A)

- Create `app/domains/shared/audit_info.py` with frozen `AuditInfo` VO
- Export from `__init__.py`
- Write unit tests (creation, touch, mark_deleted, immutability, equality)
- No existing code modified. Zero breaking changes.
- **Duration:** ~1 session

### Phase 2 — Pilot Migration (AdmissionNote)

- Migrate `AdmissionNote.created_by: str` → `AdmissionNote.audit_info: AuditInfo`
- Update `AdmissionRequest.add_note()` parameter from `created_by: str` to `by: UserId | None`
- Update mappers and repository
- Update test expectations
- Validate backward compatibility
- **Duration:** ~1 session

### Phase 3 — Aggregate Migrations

- Migrate WorkflowDefinition: replace ad-hoc `created_at`/`updated_at`/`_touch()` → `audit_info`
- Migrate AssessmentRecommendation: replace ad-hoc `created_at` → `audit_info`
- Migrate Finance BC entities: `authorized_by: str` → `audit_info` (created_by tracks the authorizer)
- Migrate CashSession.audit(): `audited_by: str` parameter → `audit_info.touch(by=user_id)`
- Update all mappers, repositories, tests
- **Duration:** ~2–3 sessions per BC

### Phase 4 — ORM AuditMixin Retirement

- Once all domain entities use `AuditInfo`, update `BaseModel` to derive audit columns from the mapper, not from ORM mixin
- Remove or deprecate `AuditMixin` and `TimestampMixin` in `app/shared/database/base.py`
- **Duration:** ~1 session

### Phase 5 — Soft Delete

- Add `mark_deleted()` calls to aggregate methods that represent deletion/cancellation
- Update mappers to write `deleted_at`/`deleted_by` columns
- No schema change needed for BCs that already have the columns (none currently do — requires migration)
- **Duration:** Per-BC adoption + DB migration

### Coexistence Strategy

`AuditMixin` and `AuditInfo` can coexist indefinitely:
- Old ORM models (`BaseModel` subclasses) continue using `AuditMixin`
- New BC aggregates use `AuditInfo` in domain, mapped to identical columns
- When old models are migrated, `AuditMixin` is removed from that model's inheritance

---

## Affected Components

| Component | Phase | Change |
|---|---|---|
| `app/domains/shared/` | 1 | New `audit_info.py` + `__init__.py` export |
| `app/domains/admission/entities/admission_note.py` | 2 | `created_by: str` → `audit_info: AuditInfo` |
| `app/domains/admission/entities/admission_request.py` | 2 | `add_note(created_by: str)` → `add_note(by: UserId \| None)` |
| `app/domains/admission/events/admission_note_added.py` | 2 | Update event payload |
| `app/infrastructure/persistence/admission/admission_mapper.py` | 2 | Read/write `AuditInfo` ↔ row columns |
| `app/infrastructure/persistence/admission/admission_table.py` | 2 | No schema change (columns already exist) |
| `app/domains/workflow/entities/workflow_definition.py` | 3 | Replace `created_at`/`updated_at` with `audit_info` |
| `app/domains/assessment/entities/assessment_recommendation.py` | 3 | Replace `created_at` with `audit_info` |
| `app/domains/finance/entities/refund.py` | 3 | `authorized_by: str` → `audit_info` |
| `app/domains/finance/entities/financial_discount.py` | 3 | Same |
| `app/domains/finance/entities/credit_transfer.py` | 3 | Same |
| `app/domains/finance/aggregates/cash_session.py` | 3 | `audit(audited_by: str)` → `audit(by: UserId \| None)` |
| `app/infrastructure/persistence/finance/billing_account_mapper.py` | 3 | Read/write `AuditInfo` |
| `app/infrastructure/persistence/finance/cash_session_mapper.py` | 3 | Read/write `AuditInfo` |
| `app/application/` (all BCs) | 2–3 | Handlers pass `current_user.user_id` to entity methods |
| `app/shared/database/base.py` | 4 | Deprecate `AuditMixin`/`TimestampMixin` |
| Tests (all BCs) | 2–3 | Update expectations to use `AuditInfo` |
| `PROJECT_STATUS.yaml` | 1 | Add `audit_info` entry |
| `HANDOFF.md` | 1 | Update |
| `CHANGELOG.md` | 1 | Add SK-006 entry |

---

## Risk Assessment

| Risk | Severity | Mitigation |
|---|---|---|
| **AdmissionNote migration breaks test assertions** | Low | AdmissionNote is a child entity in one BC (Admission). Tests primarily construct it via `add_note()` which is migrated in the same phase. |
| **Finance authorization business logic coupled to `authorized_by: str`** | Medium | Finance validation checks `authorized_by` for non-empty in `issue_refund()`, `apply_discount()`, `transfer_credit()`. Migration must preserve the non-empty check against `audit_info.created_by`. |
| **WorkflowDefinition._touch() called in multiple methods** | Low | Replace `self._touch()` with `self.audit_info = self.audit_info.touch()`. Same behavior, different implementation. |
| **ORM AuditMixin/TimestampMixin still used by legacy models** | Low (accepted) | Old ORM models (User, Role, Permission, Student, Teacher, etc.) are not in the Core Domain freeze boundary. They can stay on the old mixin indefinitely. |
| **Soft delete column doesn't exist in current DB schema** | Low (future) | Soft delete is Phase 5 — requires a DB migration. No urgency. |
| **Time zone inconsistency** | Medium | Domain `AuditInfo` uses `datetime.now(timezone.utc)` (timezone-aware). Some `TimestampMixin` columns use `datetime.utcnow` (naive). Migration Phase 4 should align all persistence to timezone-aware. |
| **Thread safety of `default_factory`** | None | `AuditInfo.create()` is a pure function. `datetime.now(timezone.utc)` is thread-safe. Frozen dataclass prevents mutation race conditions. |

---

## Quality Gates

| Gate | Status |
|---|---|
| DDD | ✅ `AuditInfo` is a Value Object in the Ubiquitous Language. Composed into entities that need it. No audit concerns leak into entities that don't. |
| Clean Architecture | ✅ Domain depends only on Shared Kernel (`UserId`, `datetime`). No infrastructure, framework, or persistence dependency. |
| SOLID | ✅ SRP: audit concerns isolated to `AuditInfo`. OCP: new audit fields don't change entity schema. LSP: `AuditInfo` is a standalone VO. ISP: entities opt-in rather than inherit. DIP: domain defines the abstraction; infrastructure maps it. |
| Dependency Inversion | ✅ `AuditInfo` in Shared Kernel; mappers in Infrastructure depend on it, not the reverse. |
| Framework Independence | ✅ Zero imports from SQLAlchemy, FastAPI, pydantic, JWT. Pure `@dataclass(frozen=True)`. |
| Production Ready | ✅ Tested independently of entities. No breaking changes during introduction (Phase 1). Incremental migration per BC. |
| Immutable | ✅ Frozen dataclass. Updates produce new instances. |
| Thread-safe | ✅ No mutable state. No global singletons. |

---

## Implementation Plan

### Phase 1 — Foundation (SK-006A)

```
Files to create:
  - app/domains/shared/audit_info.py
  - tests/domains/shared/test_audit_info.py

Files to modify:
  - app/domains/shared/__init__.py

Tests:
  - AuditInfo.create() creates with now and by
  - AuditInfo.touch() produces updated copy, preserves created_at
  - AuditInfo.mark_deleted() sets deleted_at/deleted_by
  - AuditInfo is immutable (FrozenInstanceError on setattr)
  - AuditInfo equality (same values == equal)
  - AuditInfo thread safety (concurrent touch operations)
  - AuditInfo with UserId, with None

No BC modified.
No infrastructure modified.
Zero breaking changes.
```

### Phase 2 — Pilot Migration (AdmissionNote)

```
Files to modify:
  - app/domains/admission/entities/admission_note.py
  - app/domains/admission/entities/admission_request.py
  - app/domains/admission/events/
  - app/application/admission/commands.py
  - app/application/admission/handlers.py
  - app/application/admission/dtos.py
  - app/infrastructure/persistence/admission/admission_mapper.py
  - tests/domains/admission/test_admission_domain.py
  - tests/application/admission/test_admission_application.py
  - tests/infrastructure/admission/test_repository.py
```

### Phase 3 — Aggregate Migrations

Per-BC migration following the same pattern. Suggested order:
1. Assessment BC (AssessmentRecommendation)
2. Workflow BC (WorkflowDefinition)
3. Finance BC (Refund, FinancialDiscount, CreditTransfer, CashSession)

### Phase 4 — Legacy Mixin Retirement

### Phase 5 — Soft Delete

---

## Recommendation

**Option B (`AuditInfo` Value Object) is recommended for SK-006.**

It satisfies all design goals:
- ✅ Created/updated timestamps
- ✅ Created/updated by `UserId` (not `str`)
- ✅ Future soft delete support
- ✅ `SystemIdentity` and `AnonymousIdentity` compatible (via `UserId | None`)
- ✅ Background job compatibility
- ✅ Event sourcing compatible (AuditInfo is immutable, can be stored in event payload)
- ✅ No SQLAlchemy, FastAPI, or JWT dependency
- ✅ Immutable, thread-safe
- ✅ Incremental migration with zero breaking changes

**Blueprint Approved.**
