# Git Workflow — EduNova ERP

**Current:** GitHub Flow (single maintainer)
**Core Domain Frozen at v1.0.1** — see ADR-021.

---

## Overview

EduNova ERP uses **GitHub Flow** with feature branches and mainline development.

| Aspect | Choice |
|---|---|
| Strategy | GitHub Flow |
| Default Branch | `main` |
| Protected | Yes (see BRANCHING_STRATEGY.md) |
| Tags | Signed semver (`v1.0.1`, `v1.1.0`, `v2.0.0`) |
| CI | GitHub Actions (see `.github/workflows/ci.yml`) |

## Branch Model

```
main ────●────────●────────●────────●
           \      / \      / \      /
feature/    ●──●    ●──●    ●──●
hotfix/                      ●──●
```

## Daily Workflow

1. Create branch from `main`: `feature/your-feature-name`
2. Commit with clear messages
3. Push and open Pull Request
4. CI runs automatically
5. Request review (CODEOWNERS)
6. Squash merge to `main`
7. Delete feature branch

## Core Domain Freeze

The Core Domain (8 BCs at v1.0.1) is frozen per ADR-021. Any modification follows:

```
RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release
```

## Migration Path (Future Multi-Maintainer)

If the team grows beyond one maintainer, migrate to **Git Flow**:

```
main ─────●────────────●────────────●
develop ──●──●──●──●────●──●──●──●────
feature/      ●──●  ●──●
release/                    ●──●
hotfix/  ●──●
```

See `BRANCHING_STRATEGY.md` for details.
