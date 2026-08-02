# GOV-003 — Repository First Development

**Status:** ACCEPTED

**Version:** 1.0

**Category:** Project Governance

---

## Purpose

Ensure every implementation starts from the actual repository state rather than assumptions.

The repository is the authoritative source for architecture, implementation status, documentation, and project evolution.

---

## Core Principle

> Never implement first.
>
> Always inspect first.

Every development task MUST begin with a Repository Audit.

---

## Development Workflow

Every task MUST follow this sequence:

```
Receive Task
      │
      ▼
Repository Audit
      │
      ▼
Context Validation
      │
      ▼
Architecture Review
      │
      ▼
Gap Analysis
      │
      ▼
Implementation Plan
      │
      ▼
Implementation
      │
      ▼
Testing
      │
      ▼
Documentation Update
      │
      ▼
Certification
```

Implementation MUST NEVER skip any phase.

---

## Repository Audit

Before writing code, inspect:

### Project Status

- README.md
- PROJECT_STATUS.yaml
- HANDOFF.md
- CHANGELOG.md

### Governance

- docs/governance/
- docs/adr/

### Architecture

- docs/architecture/

### Verification

- verification/

### Existing Code

Search for existing abstractions, utilities, interfaces, implementations, helpers, and extension points. Never duplicate an existing implementation.

---

## Gap Analysis

Before implementing, classify each component:

- Existing
- Needs Extension
- Needs Refactoring
- Missing

Never assume a component is missing. Always verify.

---

## Reuse Strategy

```
Reuse
  ↓
Extend
  ↓
Refactor
  ↓
Create New
```

Creating a new component is always the last option.

---

## Architectural Integrity

The implementation MUST respect:

- Existing ADRs
- Certified Components
- Bounded Context boundaries
- Shared Kernel ownership
- Clean Architecture
- DDD

---

## Forbidden

Never:

- Duplicate functionality
- Replace certified code
- Ignore existing abstractions
- Move business logic between layers
- Break backward compatibility

---

## Mandatory Search Checklist

Search before implementation:

- Similar classes
- Similar interfaces
- Existing services
- Existing utilities
- Existing Value Objects
- Existing Domain Events
- Existing repositories
- Existing tests

Only after completing the search may implementation begin.

---

## Documentation Synchronization

If implementation changes the project state:

- PROJECT_STATUS.yaml
- HANDOFF.md
- CHANGELOG.md
- Verification Report
- ADR (if required)

Documentation is part of the implementation.

---

## Final Verification

Before certification verify:

- Architecture
- Code Quality
- Tests
- Documentation
- Backward Compatibility
- No Duplication
- No Governance Violations

---

## Definition of Done

A task is complete only if:

- Repository audited
- Architecture reviewed
- Existing implementation reused when possible
- Code implemented
- Tests passing
- Documentation updated
- Project status synchronized
- Certification report generated

---

## AI Operating Rule

The AI must behave as an architecture reviewer before behaving as a programmer.

It must understand the repository before changing the repository.

Repository understanding is mandatory.

Implementation without repository understanding is considered a governance violation.
