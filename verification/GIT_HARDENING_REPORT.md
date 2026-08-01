# GIT-001 — Git Repository Hardening & GitHub Governance

**Date:** 2026-07-29
**Scope:** Repository governance, branching strategy, CI/CD, release management

---

## Summary

| Category | Status |
|---|---|
| Files Created | 15 |
| Files Updated | 4 |
| Application code modified | 0 |
| Core Domain impact | None (frozen at v1.0.1) |

---

## Created Files (15)

### docs/git/ (5)

| File | Purpose |
|---|---|
| `docs/git/GIT_WORKFLOW.md` | Daily workflow, branch model, migration path |
| `docs/git/BRANCHING_STRATEGY.md` | GitHub Flow (current), Git Flow (future), branch protection rules |
| `docs/git/RELEASE_PROCESS.md` | Release gates, step-by-step process, hotfix procedure |
| `docs/git/VERSIONING_POLICY.md` | Semver policy (MAJOR.MINOR.PATCH), allowed changes per version |
| `docs/git/CONTRIBUTING.md` | Quick start, commit conventions, PR process, code standards |

### .github/ (8)

| File | Purpose |
|---|---|
| `.github/CODEOWNERS` | File-level ownership per area (domain, app, infra, docs, etc.) |
| `.github/PULL_REQUEST_TEMPLATE.md` | PR template with business motivation, architecture impact, checklist |
| `.github/ISSUE_TEMPLATE/bug.yml` | Bug report with BC, severity, reproduction steps |
| `.github/ISSUE_TEMPLATE/feature.yml` | Feature request with scope, acceptance criteria |
| `.github/ISSUE_TEMPLATE/architecture.yml` | ADR proposal with impact, review checklist |
| `.github/workflows/ci.yml` | CI pipeline: format → lint → types → unit tests → integration tests → architecture validation → build |
| `.github/workflows/release.yml` | Release workflow: triggered on `v*` tags → lint → types → tests → GitHub Release |
| `.github/workflows/docs.yml` | Docs validation: link checking, changelog verification, ADR_INDEX check |

### ADR (1)

| File | Purpose |
|---|---|
| `ADR-021-Core-Domain-Freeze-Policy.md` | Standalone ADR-021 document (scope, allowed/forbidden changes, RFC process) |

## Updated Files (4)

| File | Changes |
|---|---|
| `README.md` | Added badges, branching info, version reference, CI status, contributing link |
| `PROJECT_STATUS.yaml` | Added git_hardening section with deliverables and GIT-001 task |
| `HANDOFF.md` | Added GIT-001 completion entry |
| `CHANGELOG.md` | Added GIT-001 section |

## Branch Strategy

**Current:** GitHub Flow (single maintainer)
```
main ────●────────●────────●────────●
           \      / \      / \      /
feature/    ●──●    ●──●    ●──●
```

**Future:** Git Flow (multi-maintainer) — migration path documented in `BRANCHING_STRATEGY.md`.

### Merge Strategy

| Branch | Strategy |
|---|---|
| feature/* → main | Squash merge |
| release/* → main | Merge commit |
| hotfix/* → main | Merge commit |

## Branch Protection (Recommended GitHub Settings)

| Setting | main branch |
|---|---|
| Require PRs | ✓ |
| Require passing CI | ✓ |
| Require branch up-to-date | ✓ |
| Require conversation resolution | ✓ |
| Prevent direct pushes | ✓ |
| Prevent force pushes | ✓ |
| Prevent deletion | ✓ |
| Require linear history | ✓ |
| Require signed tags | ✓ |

## CI Pipeline Order

```
Formatting
↓
Lint
↓
Type Checking
↓
Unit Tests
↓
Integration Tests
↓
Architecture Validation
↓
Build
```

Pipeline fails on any failed stage.

## Release Process

```
Architecture Gate → Governance Gate → Quality Gate → Testing Gate → Documentation Gate → Certification Gate → Release Notes → Git Tag → GitHub Release
```

## Recommended GitHub Settings

1. Enable branch protection rules for `main` (see above)
2. Enable signed tag verification
3. Require CI status checks to pass before merging
4. Require CODEOWNERS approval for sensitive paths
5. Set `main` as default branch
6. Enable auto-merge for trusted PRs (optional)

## Verification

| Check | Result |
|---|---|
| No repository file conflicts | ✓ |
| No documentation conflicts | ✓ |
| No broken internal links | ✓ |
| No duplicate policies | ✓ |
| No missing references | ✓ |
| Application source code unchanged | ✓ (0 files modified) |
