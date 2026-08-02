# Versioning Policy — EduNova ERP

**Semantic Versioning:** vMAJOR.MINOR.PATCH

---

## Version Components

| Component | Example | When to Bump |
|---|---|---|
| MAJOR | 2.0.0 | Breaking architecture, boundary redesign, aggregate redesign, ownership changes, breaking contract changes |
| MINOR | 1.1.0 | Backward-compatible business capabilities, new events, new handlers |
| PATCH | 1.0.1 | Bug fixes, security fixes, documentation, tests, infrastructure optimizations, observability |

## Core Domain Version

| Version | Status | Date |
|---|---|---|
| 1.0.0 | CERTIFIED WITH NOTES | 2026-07-29 |
| 1.0.1 | CERTIFIED | 2026-07-29 |
| 1.0.x | Patch (frozen — docs, bugfixes, tests, security, infra only) |
| 1.x | Minor (backward-compatible capabilities) |
| 2.0 | Major (breaking changes — RFC required) |

## Allowed Changes Per Version

### Patch (1.0.x)

- Critical production bug fixes
- Security fixes
- Performance improvements
- Documentation updates
- Additional tests
- Infrastructure optimizations
- Observability improvements

**Constraint:** Business behavior unchanged.

### Minor (1.x)

- Backward-compatible business capabilities
- New domain events
- New handlers
- New integrations (outside Core Domain)

**Constraint:** No breaking changes to existing contracts, aggregates, or boundaries.

### Major (2.0)

- Aggregate redesign
- Boundary modifications
- Ownership transfer
- Integration event contract changes
- Business rule changes
- Invariant changes
- Ubiquitous language modifications

**Process:** RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release

## Tag Format

```
v<MAJOR>.<MINOR>.<PATCH>
```

Examples: `v1.0.1`, `v1.1.0`, `v2.0.0`

All release tags must be **signed**.

## Release Naming

```
EduNova ERP v<MAJOR>.<MINOR>.<PATCH>
```

Examples:
- `EduNova ERP v1.0.1` — Core Domain certified release
- `EduNova ERP v1.1.0` — Backward-compatible feature release
- `EduNova ERP v2.0.0` — Architecture redesign release
