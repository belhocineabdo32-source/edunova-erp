# ID-003 Implementation Report

**Task:** ID-003 — Identity Persistence Foundation

**Status:** CERTIFIED

**Date:** 2026-07-31

---

## Governance

- **GOV-001:** Read `ID-001_IAM_BLUEPRINT.md`, including phased legacy-auth migration obligations.
- **GOV-002:** Preserved ADR-025 and ADR-026 boundaries. Identity remains a dependency root; no domain module imports SQLAlchemy.
- **GOV-003:** Reused Program, Teaching, and Finance SQLAlchemy Core table, mapper, repository, concurrency, and isolated SQLite-test conventions.
- **GOV-004:** Audited the repository, selected `identity_*` table names with the user to avoid legacy `users`/`roles` collisions, implemented, verified, and synchronized documentation.

## Scope

Implemented only Identity persistence. No application handlers, commands, queries, DI registration, JWT, HTTP, authentication flow, or authorization flow was added.

## Database Schema

| Table | Responsibility | Key constraints |
|---|---|---|
| `identity_users` | User aggregate state | unique email and username; status index; version and audit columns |
| `identity_credentials` | User-owned Credential entities | User FK with CASCADE; password and lockout fields |
| `identity_roles` | Role aggregate state | unique role name; tenant index; version and audit columns |
| `identity_role_permissions` | Role-owned PermissionCode catalog | composite PK (`role_id`, `permission_code`); Role FK CASCADE; permission index |
| `identity_role_assignments` | RoleAssignment aggregate state | User/Role FKs CASCADE; active-lookup indexes; version and audit columns |
| `identity_sessions` | Session aggregate state | User FK CASCADE; unique refresh-token hash; active-session indexes; version and audit columns |

`identity_*` names coexist with the legacy schema created by `ff5db1e83255` until an explicit legacy-removal task.

## Repository Matrix

| Domain contract | Implementation | Persisted aggregate | Notable queries |
|---|---|---|---|
| `IUserRepository` | `SqlAlchemyUserRepository` | User + Credentials | email, username, existence |
| `IRoleRepository` | `SqlAlchemyRoleRepository` | Role + PermissionCodes | name, permission membership |
| `IRoleAssignmentRepository` | `SqlAlchemyRoleAssignmentRepository` | RoleAssignment | by user, active user/role |
| `ISessionRepository` | `SqlAlchemySessionRepository` | Session | refresh-token hash, active user sessions |

All implementations satisfy the ID-002 contracts, reuse `SessionUnitOfWork`, never commit or rollback internally, and provide concrete `update()` methods with `version == _base_token.version` guards. Stale writes raise `ConflictError`.

## Mapping

- SQLAlchemy Core `Table` declarations remain separate from domain aggregates.
- Mapper modules translate typed IDs, value objects, `AuditInfo`, aggregate concurrency tokens, User-owned Credentials, and Role-owned PermissionCodes.
- SQLite drops timezone offsets on reads; persistence mappers restore UTC before rehydrating domain objects.

## Migration Summary

- Revision: `b7e5c2a94d31`
- Parent: `ff5db1e83255`
- Upgrade: creates all six `identity_*` tables, ownership FKs, unique constraints, and indexes.
- Downgrade: removes indexes and tables in FK-safe reverse order.
- Verified on temporary SQLite: upgrade to head, repeat upgrade to head, then downgrade to `ff5db1e83255` while retaining legacy `users`.
- Alembic head: `b7e5c2a94d31`.

## Test Summary

| Suite | Tests | Result |
|---|---:|---|
| User repository, credentials, cascades, UoW | 9/9 | PASS |
| Role repository and permission rows | 6/6 | PASS |
| RoleAssignment repository | 4/4 | PASS |
| Session repository | 4/4 | PASS |
| Alembic migration | 1/1 | PASS |
| **Identity persistence total** | **24/24** | **PASS** |

## Regression Summary

- Identity persistence: **24/24 PASS**
- Domains: **1619/1619 PASS**
- Application: **281/281 PASS**
- Infrastructure, run per BC: **166/166 PASS**
- Integration: **5/5 PASS**
- Framework independence: **450/450 PASS**
- Static analysis: ruff clean; mypy clean for 11 Identity persistence source files.
- Full `pytest -q` stops at six pre-existing collection/import failures: five duplicate `test_repository.py` module basenames and the legacy `payments` metadata collision in `tests/services`. The new Identity tests use unique file names and do not participate in those failures.

## Quality Gates

| Gate | Status |
|---|---|
| DDD preserved | PASS — aggregates remain domain-only; persistence translates at the infrastructure boundary |
| Clean Architecture | PASS — no Application/API/authentication/authorization behavior added |
| Framework independence | PASS — Identity domain scan remains 450/450 |
| Repository contracts | PASS — four ABC implementations verified |
| Optimistic concurrency | PASS — stale-update tests for all aggregates |
| Relationships and cascades | PASS — credentials, permissions, assignments, sessions verified |
| Alembic reversibility | PASS — upgrade/re-upgrade/downgrade tested |
| Regression | PASS — all scoped suites green |

**ID-003 is CERTIFIED.** Next: Identity Application layer.
