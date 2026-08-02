# ADR-025 — Shared Kernel API Freeze

**Status:** APPROVED
**Date:** 2026-07-31

---

## Decision Summary

The Shared Kernel has completed the full architecture lifecycle — Architecture Blueprint, Foundation, Pilot, Rollout, Regression, Documentation, and Certification — across every core Shared Kernel component. The public API is formally **frozen** effective immediately after Shared Kernel v1.1 certification.

The objective is architectural stability. Future development shall focus on business capabilities rather than continued expansion of the Shared Kernel.

**Result:** Shared Kernel — **API FROZEN**
**Platform Status:** Ready for Identity & Access Management Program

## Context

The Shared Kernel has completed certification across all eight components:

- SK-001 — DomainEventDispatcher
- SK-002 — Guard Clauses
- SK-003 — StronglyTypedId
- SK-004 — ICurrentUser
- SK-005 — ConcurrencyToken
- SK-006 — AuditInfo
- SK-007 — IIdGenerator
- SK-008 — IReadRepository

The APIs have demonstrated:

- Production readiness
- Backward compatibility
- Framework independence
- Regression stability

Therefore further public API expansion becomes high risk to the certified core and the consuming Bounded Contexts.

## Decision

Effective immediately after Shared Kernel v1.1, the public API of the Shared Kernel is **frozen**.

## Frozen Components

The following components are covered by this freeze:

- **Identifiers** (StronglyTypedId — SK-003)
- **AuditInfo** (SK-006)
- **ConcurrencyToken** (SK-005)
- **ICurrentUser** (SK-004)
- **IReadRepository** (SK-008)
- **IIdGenerator** (SK-007)
- **Guard** (SK-002)
- **DomainEventDispatcher** (SK-001)

## Public API

The following are considered stable contracts:

- Public classes
- Public interfaces
- Public abstract base classes
- Public methods
- Public properties
- Public exports
- Type parameters
- Method signatures
- Inheritance contracts
- Behavioral contracts

## Allowed Changes

The following remain allowed without changing the frozen API:

- Bug fixes
- Performance improvements
- Documentation improvements
- Internal refactoring
- Additional unit tests
- Additional regression tests
- Internal implementation optimization
- Infrastructure optimization
- Dependency upgrades

## Prohibited Changes

Do **NOT**:

- Add public methods
- Remove public methods
- Rename public methods
- Change method signatures
- Change generic parameters
- Change inheritance contracts
- Change public exports
- Introduce breaking behavior
- Add framework dependencies
- Expand interfaces
- Change semantic behavior

## New Shared Kernel Features

No new Shared Kernel component may be introduced unless **ALL** of the following conditions are satisfied:

1. Repository Audit completed.
2. Architecture Blueprint approved.
3. ADR approved.
4. Architectural Review approved.
5. Business justification documented.

Without all five conditions: **Reject the proposal.**

## Public API Modification Process

Every future modification to the frozen public API requires, in order:

1. Repository Audit
2. Architecture Proposal
3. ADR
4. Architecture Review
5. Implementation
6. Regression
7. Documentation
8. Certification

## Exception Process

Any proposal to modify the frozen public API or to introduce a new Shared Kernel component must follow the **Public API Modification Process** above and satisfy the **New Shared Kernel Features** conditions. Proposals failing any mandatory condition are rejected. Approved modifications do not weaken this freeze — each modification is a bounded, reviewed exception, and the freeze remains in effect for everything else.

## Non-Goals

This ADR does **NOT** freeze:

- Infrastructure
- Application layer
- Bounded Context implementations
- Repository implementations
- Persistence optimizations
- Internal algorithms
- Private helper methods
- Test code
- Documentation

## Backward Compatibility

Backward compatibility is mandatory. Breaking changes require:

- A new major architecture version, **or**
- An explicit migration plan approved through ADR.

## Architectural Principles

The following principles are preserved and protected by this freeze:

- DDD
- Clean Architecture
- SOLID
- ISP
- DIP
- Framework Independence
- Composition over inheritance
- Immutability
- Incremental migration
- Repository-first evolution

## Consequences

### Positive

- Stable foundation
- Predictable APIs
- Lower regression risk
- Independent BC evolution
- Reduced architectural churn
- Simpler onboarding
- Long-term maintainability

### Trade-offs

- Higher bar for API evolution
- Additional ADR process
- Occasional adapter layers
- Intentional conservatism

## Next Program

**Shared Kernel Program — STATUS: COMPLETE.**

Future architecture focus: **Identity & Access Management**.

No additional Shared Kernel work unless approved by ADR.
