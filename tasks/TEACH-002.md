# TEACH-002: Teaching BC Blueprint Stabilization

| Field | Value |
|---|---|
| **Task** | TEACH-002 |
| **Title** | Teaching BC Blueprint Stabilization |
| **Status** | COMPLETED |
| **Domain** | Teaching BC |
| **Classification** | Core Domain |
| **Priority** | HIGH |
| **Dependencies** | TEACH-001 (Architecture Review) |
| **Next Task** | TEACH-003 (Teaching BC Verification) |

## Description

Freeze the Teaching BC blueprint. Produce the final implementation-ready specification. All components become frozen: Business Rules, Aggregate, Entities, Value Objects, Policies, Domain Events, Lifecycle, Cross-Domain Interactions.

**No code implementation. No legacy refactoring.** Blueprint stabilization only.

## Deliverables

- [x] `edunova-blueprint/docs/teaching/TEACHING_DOMAIN_SPEC.md` — Complete domain specification (13 sections)
- [x] `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` — 9 events with full metadata (version, type, payload, ordering, idempotency)
- [x] `edunova-blueprint/governance/TEACHING_POLICY_CATALOG.md` — 3 policies with parameters, defaults, validation, business rules
- [x] `edunova-blueprint/governance/TEACHING_STATE_MACHINE.md` — Certified state machine: 5 states, 6 allowed transitions, 5 forbidden, state invariants, actor permissions, transition matrix
- [x] `edunova-blueprint/governance/TEACHING_KPI_SPECIFICATION.md` — 12 operational KPIs with formula, target, frequency, drill-down, alert thresholds
- [x] `edunova-blueprint/governance/TEACHING_LEGACY_MIGRATION_PLAN.md` — Full migration: architecture comparison, component disposition, 4-phase strategy, file-by-file migration, risk assessment
- [x] `edunova-erp/tasks/TEACH-002.md` — Task record with stabilization summary
- [x] Update PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md

## Blueprint Freeze Summary

| Component | Status | Details |
|---|---|---|
| Business Rules | FROZEN | 15 BRs (BR-TEA-01 to BR-TEA-15) |
| Aggregate | FROZEN | Lesson (flat, standalone, no child entities) |
| Entities | FROZEN | None (Lesson is standalone aggregate; TeacherNote = scalar field) |
| Value Objects | FROZEN | LessonStatus (5-state enum), LessonNumber (frozen dataclass) |
| Domain Events | FROZEN | 9 events (6 internal + 3 integration) |
| Policies | FROZEN | 3 config policies |
| Lifecycle | FROZEN | 5 states, 6 allowed transitions, 5 forbidden |
| Cross-Domain | FROZEN | Reads Group BC; emits to Assessment BC |
| KPIs | SPECIFIED | 12 operational KPIs |

## Migration Strategy

4-phase approach:
1. **Scaffold** — Create new Lesson aggregate, VOs, events, policies, repository alongside legacy
2. **Wire Domain** — Write domain tests, verify transitions and milestone detection
3. **Remove Legacy** — Archive legacy code, promote new code to canonical path
4. **Integration** — Wire application layer commands/queries, cross-domain validation, event publishing

## Next: TEACH-003 (Verification)

Write unit tests, integration tests, and acceptance tests for the frozen Teaching BC blueprint.
