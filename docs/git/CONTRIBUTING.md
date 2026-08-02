# Contributing — EduNova ERP

**Core Domain v1.0.1 is FROZEN** per ADR-021. Development occurs around, not inside, the 8 certified BCs.

---

## Quick Start

```bash
git clone https://github.com/belhocineabdo32-source/edunova-blueprint.git
cd edunova-erp
```

## Branching

- Branch from `main`: `git checkout -b feature/your-feature`
- Branch naming: `feature/<description>`, `hotfix/<issue-description>`
- Keep branches short-lived (days, not weeks)

## Committing

- Write clear commit messages
- Reference issues: `fixes #123`
- Keep commits atomic: one logical change per commit

## Pull Requests

1. Push your branch
2. Open PR against `main`
3. Complete the PR template
4. Ensure CI passes
5. Request review from CODEOWNERS
6. Squash merge when approved

## Code Standards

| Standard | Tool | Command |
|---|---|---|
| Formatting | Ruff | `ruff format app/` |
| Lint | Ruff | `ruff check app/` |
| Types | Mypy | `mypy app/` |
| Tests | Pytest | `pytest tests/ -q` |

## Core Domain Changes

Any modification to the frozen Core Domain requires:

```
RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release
```

## Review Criteria

PRs are evaluated on:

- Architectural consistency
- Boundary integrity
- Test coverage
- Documentation completeness
- ADR compliance (if applicable)

## Issue Templates

- Bug: `.github/ISSUE_TEMPLATE/bug.yml`
- Feature: `.github/ISSUE_TEMPLATE/feature.yml`
- Architecture Decision: `.github/ISSUE_TEMPLATE/architecture.yml`
