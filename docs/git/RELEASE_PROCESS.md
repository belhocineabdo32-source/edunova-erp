# Release Process — EduNova ERP

**Core Domain:** v1.0.1 FROZEN per ADR-021

---

## Release Gates

Every release must pass all gates before publishing:

```
Architecture Gate
    ↓
Governance Gate
    ↓
Quality Gate
    ↓
Testing Gate
    ↓
Documentation Gate
    ↓
Certification Gate
    ↓
Release Notes → Git Tag → GitHub Release
```

### Gate Details

| Gate | Checks | Who |
|---|---|---|
| Architecture | Boundary integrity, no cross-BC imports, ADR compliance | Architecture Review |
| Governance | Ownership consistent, deferred items documented, ADRs current | Governance Review |
| Quality | Ruff 0 errors, mypy 0 errors, no circular imports | CI |
| Testing | All domain + app + infra tests pass | CI |
| Documentation | Specs, ADRs, traceability, changelog all current | Documentation Review |
| Certification | Formal certification audit (see CORE-001/001A process) | Certification Audit |

## Release Steps

### 1. Create Release Branch (Git Flow only)

```bash
git checkout develop
git checkout -b release/v1.x.x
```

### 2. Run Release Checklist

- [ ] All tests pass: `pytest tests/ -q`
- [ ] Lint clean: `ruff check app/`
- [ ] Types clean: `mypy app/`
- [ ] No circular imports
- [ ] CHANGELOG.md updated
- [ ] Version bumped in PROJECT_STATUS.yaml
- [ ] Release notes drafted

### 3. Certification Gate

Run certification checklist for any Core Domain modification.

### 4. Create Git Tag

```bash
git tag -s v1.x.x -m "EduNova ERP v1.x.x"
git push origin v1.x.x
```

### 5. Publish GitHub Release

- Title: `EduNova ERP v1.x.x`
- Description: Release notes summary
- Attach: Release notes document

### 6. Merge (Git Flow only)

```bash
git checkout main
git merge --no-ff release/v1.x.x
git tag -s v1.x.x
git push origin main --tags
```

## Hotfix Process

```bash
git checkout main
git checkout -b hotfix/issue-description
# fix + commit
git push origin hotfix/issue-description
# PR → merge commit → tag
```

## Current Release

| Version | Date | Status | Notes |
|---|---|---|---|
| v1.0.1 | 2026-07-29 | CERTIFIED | Core Domain frozen baseline |
