# Architecture Decision Record (ADR) Index

**Updated:** 2026-08-01 (ADR-027)
**Scope:** EduNova Core Domain

---

## Registered ADRs

| ADR | Title | Status | Date |
|---|---|---|---|---|---|
| ADR-020 | Cross-BC Ownership Conflict Resolution | FINAL | 2026-07-29 |
| ADR-021 | Core Domain Freeze Policy | ACCEPTED | 2026-07-29 |
| ADR-023 | Repository First Development (GOV-003) | ACCEPTED | 2026-07-30 |
| ADR-024 | Strongly Typed Identifier Strategy | ACCEPTED | 2026-07-30 |
| ADR-025 | Shared Kernel API Freeze | APPROVED | 2026-07-31 |
| ADR-026 | Identity Bounded Context | APPROVED | 2026-07-31 |
| ADR-027 | Identity Tenant Strategy | APPROVED | 2026-08-01 |

## ADR-020 — Conflict Resolutions

| ID | Conflict | Resolution | Status |
|---|---|---|---|
| C1 | Unit/Lesson definition vs progress | Split: Definition (Program) + Progress (Teaching) | RESOLVED |
| C2 | Teaching progress vs Group current position | Event flow formalized | RESOLVED |
| C3 | Level completion (BR-056) cross-domain | Cross-domain policy in Workflow Engine | RESOLVED |
| C4 | Student Progress split | CurriculumProgress + AcademicPerformance + AssessmentResult | RESOLVED |
| C5 | Schedule config → execution | GroupScheduleConfigured event defined | RESOLVED |
| C6 | Workflow definition ownership | Engine owns sequencing; Domains own step handlers | RESOLVED |
| C7 | Assessment domain missing spec | ASSESSMENT_DOMAIN_SPEC.md created | RESOLVED |
| C8 | Price snapshot for billing | Deferred — documented | DEFERRED (v1.1) |
| C9 | Enrollment cancellation → refund | Deferred — documented | DEFERRED (v1.1) |
| C10 | Assessment configuration split | Three-way split documented | RESOLVED |

## ADR-021 — Core Domain Freeze Policy

**Status:** ACCEPTED
**Date:** 2026-07-29

The Core Domain (8 BCs) is frozen at v1.0.1 CERTIFIED. Future development must occur around, not inside, the Core Domain. See `release/CORE_DOMAIN_v1.0.1_RELEASE_NOTES.md` for allowed vs. forbidden changes.

## ADR-022 — CORE-001A Certification Note Resolutions

| ID | Title | Status | Date |
|---|---|---|---|
| ADR-022-N1 | Boundary review docs for missing BCs | RESOLVED — docs created | 2026-07-29 |
| ADR-022-N2 | Governance event catalog payload gap | RESOLVED — catalog updated | 2026-07-29 |
| ADR-022-N3 | Scheduling events consumers | RESOLVED — consumers documented | 2026-07-29 |
| ADR-022-N4 | Finance consumed events (Planned) | DEFERRED — documented v1.1 | 2026-07-29 |
| ADR-022-N5 | BR-001–007 numbering collision | ACCEPTED RISK — per-BC prefixes in code | 2026-07-29 |
| ADR-022-N6 | Shared kernel DomainEvent metadata | CLOSED — metadata already present | 2026-07-29 |
| ADR-022-N7 | Unified cross-BC traceability | RESOLVED — TRACEABILITY_INDEX.md created | 2026-07-29 |
| ADR-022-N8 | C8/C9 deferred features | DEFERRED — confirmed for v1.1 | 2026-07-29 |

## ADR-023 — Repository First Development (GOV-003)

**Status:** ACCEPTED
**Date:** 2026-07-30

Every development task must begin with a Repository Audit before any implementation. All phases (audit → validation → review → gap analysis → plan → implement → test → documentation → certification) are mandatory. Never implement before inspecting. See `governance/GOV-003-REPOSITORY-FIRST-DEVELOPMENT.md` for the full policy.

## ADR-024 — Strongly Typed Identifier Strategy

**Status:** ACCEPTED
**Date:** 2026-07-30

All 12 aggregate roots use `AggregateRoot[str]` with plain UUID strings. Introduces generic `Identifier[T]` base class in the Shared Kernel. Each aggregate gets a concrete one-line subclass (ProgramId, EnrollmentId, GroupId, AssessmentId, LessonId, etc.). Foundation phase (SK-003A) creates the base class + concrete IDs with zero BC changes. Framework integrations (Pydantic, SQLAlchemy, JSON) deferred. See `ADR-024-Strongly-Typed-Identifier-Strategy.md`.

## ADR-025 — Shared Kernel API Freeze

**Status:** APPROVED
**Date:** 2026-07-31

The Shared Kernel public API is frozen effective immediately after Shared Kernel v1.1 certification. Covers Identifiers/StronglyTypedId, AuditInfo, ConcurrencyToken, ICurrentUser, IReadRepository, IIdGenerator, Guard, and DomainEventDispatcher. Bug fixes, performance/documentation improvements, internal refactoring, tests, infrastructure optimization, and dependency upgrades remain allowed. New components or public API modifications require the full process (Repository Audit → Architecture Proposal → ADR → Architecture Review → Implementation → Regression → Documentation → Certification). Breaking changes require a new major architecture version or an ADR-approved migration plan. Shared Kernel Program STATUS: COMPLETE — future focus: Identity & Access Management. See `docs/architecture/adr/ADR-025-shared-kernel-api-freeze.md`.

## ADR-026 — Identity Bounded Context

**Status:** APPROVED
**Date:** 2026-07-31

Defines the architectural boundaries of the Identity Bounded Context (Core Domain). Identity owns User, Role, RoleAssignment, Session, Credential, Authentication, Authorization, Permission policies, and the identity lifecycle. Identity does NOT own business role concepts (Person, Student, Teacher, Parent, Employee, etc.) — it references them through identifiers only. Dependency rules: other contexts depend on Identity; Identity never depends on another context (no cyclic dependencies). Integration via Identifiers, Domain Events, and Application Services — never direct Aggregate references; other contexts consume identity info through `ICurrentUser`, Identity queries, and events via ACL. Repositories owned by Identity only: `IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository`, `ISessionRepository`. Shared Kernel reuse limited to the 8 frozen components — no expansion (ADR-025); Identity-specific IDs stay local. Future features (OAuth2, OIDC, MFA, Device Trust, External Login Providers) remain inside Identity. Identity shall never become CRM/HR/Student Information/Personnel/Admissions. Next step: ID-002 Identity Domain Foundation. See `docs/architecture/adr/ADR-026-identity-bounded-context.md`.

## ADR-027 — Identity Tenant Strategy

**Status:** APPROVED
**Date:** 2026-08-01

Defines the tenant strategy for the Identity Bounded Context, resolving the TECH-002 architectural gap (10 live business routers still require `school_id` tenant scoping, which the certified identity adapter cannot yet supply). Ratifies **Option B — Global users; tenant membership expressed solely by `RoleAssignment(User × Tenant × Role)`**. Tenant = School (1:1, discovery A2). User is a global principal; a user may hold active role assignments in many tenants; cross-school identity is anchored by `person_id` (Admission BC, ADR-021). Email is globally unique (supersedes ID-001 D10/R6 per-tenant email assumption). No BC owns the School aggregate — Identity owns only the `TenantId` reference (Identity-local ID, ADR-025); a future School/Tenant BC is deferred. Roles are tenant-scoped by default (null tenant ⇒ system/global role, BR-AUTHZ-06/07, BR-ROLE-02); the `PermissionCode` catalog is global (ID-001 D3). JWT carries a `tenant_id` claim (active tenant) with a tenant-switch endpoint that re-issues the token (Option A + C); server-side resolution rejected. Sessions are global per principal and tracked per device — not per tenant. BCs resolve tenant context ambiently from `ICurrentUser.tenant_id` (frozen SK-004) — no direct Identity queries, the direct successor to legacy `school_id` scoping. Authorization impact (ID-007): active tenant is the evaluation scope; effective permissions are resolved per (user, active tenant); new contracts `IRoleAssignmentRepository.list_active_by_user_and_tenant`, tenant-parameterized `GetUserPermissions`/`CheckPermission`, `POST /tenants/switch`, `ListUserTenants`. Anti-corruption: Identity references Tenant/School by identifier with zero School data duplication. Governance only — zero code/schema/API changes. **Next: ID-007 — Authorization Engine.** See `docs/architecture/adr/ADR-027-identity-tenant-strategy.md`.

## Domain Ownership Summary

*(Refer to DOMAIN_OWNERSHIP_MATRIX.md for full details.)*
