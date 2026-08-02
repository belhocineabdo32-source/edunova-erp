# ADR-021 — Core Domain Freeze Policy

**Status:** ACCEPTED
**Date:** 2026-07-29

---

## Context

EduNova Core Domain v1.0.1 has completed:

- Business certification
- Architecture certification
- Governance certification
- Testing certification
- Documentation certification

Result: **Core Domain v1.0.1 — CERTIFIED**

The Core Domain now becomes the architectural baseline of EduNova ERP. Future development should occur around the Core Domain rather than inside it.

## Decision

The Core Domain is frozen starting with:

- **Version:** 1.0.1
- **Status:** CERTIFIED

## Scope

This policy applies to:

- Program BC
- Admission BC
- Group BC
- Enrollment BC
- Assessment BC
- Teaching BC
- Attendance BC
- Finance BC

## Allowed Changes

The following are permitted without changing the major version:

- Critical production bug fixes
- Security fixes
- Performance improvements
- Documentation updates
- Additional tests
- Infrastructure optimizations
- Observability improvements

Provided that: **Business behavior remains unchanged.**

## Forbidden Changes

The following require a formal RFC and architectural review:

- New Aggregates
- Aggregate redesign
- Ownership transfer
- New cross-context dependencies
- Boundary modifications
- Integration event contract changes
- Business rule changes
- Invariant changes
- Ubiquitous language modifications

## Change Process

Any Core modification follows:

```
RFC
↓
Architecture Review
↓
ADR (if required)
↓
Implementation
↓
Testing
↓
Certification
↓
Release
```

## Versioning Policy

| Version | Scope |
|---|---|
| Patch (1.0.x) | Documentation, Bug fixes, Tests, Security, Infrastructure |
| Minor (1.x) | Backward-compatible business capabilities |
| Major (2.0) | Boundary redesign, Aggregate redesign, Ownership changes, Breaking contracts |

## Governance

The Core Domain must remain:

- Dependency acyclic
- Ownership consistent
- Fully traceable
- Fully documented
- Fully tested

Any violation immediately blocks release.

## Compliance

Every release must verify:

- Architecture Gates
- Quality Gates
- Governance Gates
- Test Gates
- Documentation Gates

before publication.

## Consequences

### Advantages

- Stable architecture
- Predictable evolution
- Low regression risk
- Clear ownership
- Long-term maintainability

### Trade-offs

- Slower architectural changes
- Mandatory review process
- Increased governance overhead

These trade-offs are accepted.

## Supersedes

None

## Related ADRs

- ADR-020 — Ownership Resolution
- ADR-021 — Core Domain Freeze Policy (this document)
