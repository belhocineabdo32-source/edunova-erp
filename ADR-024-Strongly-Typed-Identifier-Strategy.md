# ADR-024 — Strongly Typed Identifier Strategy

**Status:** ACCEPTED
**Date:** 2026-07-30

## Context

All 12 aggregate roots use `AggregateRoot[str]` with plain UUID strings as identifiers. 30+ child entities use a mix of `Entity[str]` and `Entity[UUID]`. Four ad-hoc VO-based IDs exist (SessionId, WorkflowId, StepId, TransitionId). There is no type-level distinction between a PersonId, EnrollmentId, or ProgramId — they are all `str`.

## Decision

Introduce a generic `Identifier[T]` base class in the Shared Kernel. Each aggregate root and entity gets a concrete one-line subclass. The base class provides equality, hashing, string coercion, and validation hooks. Framework integrations (Pydantic, SQLAlchemy, JSON) are deferred to future phases.

## Rationale

- Fits existing `Entity[IdT]` pattern — migrating to `Entity[EnrollmentId]` is evolutionary
- Single source of truth for all ID behavior
- Minimal boilerplate: one line per concrete ID
- Backward compatible: `str` and `Identifier[str]` coexist during migration

## Migration

Incremental, 5 phases. Phase 1 (SK-003A) creates the foundation with zero BC changes. Phase 2 (SK-003B) migrates a pilot BC. Phases 3–5 complete the rollout.

## Status

ACCEPTED — foundation implementation in progress.
