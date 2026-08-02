# Branching Strategy — EduNova ERP

**Current Strategy:** GitHub Flow (single maintainer)
**Core Domain:** v1.0.1 FROZEN

---

## Current: GitHub Flow

| Branch | Purpose | Protection |
|---|---|---|
| `main` | Production-ready, always deployable | Full protection (see below) |
| `feature/*` | New work branched from `main` | None |
| `hotfix/*` | Urgent fixes branched from `main` | None |

### Workflow

```
main:   [protected] ───●────────────────●────────
                        \                /
feature/                 ●──●──●──●──●──●
```

### Advantages (Single Maintainer)

- Simple — one long-lived branch
- No release branches needed
- CI validates every PR
- Fast feedback loop

## Future: Git Flow (Multi-Maintainer)

When the team grows beyond one maintainer, migrate to Git Flow.

| Branch | Purpose | Protected |
|---|---|---|
| `main` | Production releases only | Yes |
| `develop` | Integration branch | Yes |
| `feature/*` | Branched from `develop` | No |
| `release/*` | Release candidates from `develop` | Yes |
| `hotfix/*` | Branched from `main` | Yes |

### Workflow

```
main:     ●─────────────●─────────────●
develop:  ●──●──●──●────●──●──●──●────●
feature/       ●──●  ●──●
release/                       ●──●
hotfix:   ●──●
```

### Migration Steps

1. Create `develop` from `main`
2. Switch feature branch base to `develop`
3. Add `release/*` branches for release candidates
4. Update CI to validate all branch types
5. Update CODEOWNERS

## Branch Protection Rules (GitHub Settings)

### `main` branch

| Rule | Required |
|---|---|
| Require pull request before merging | ✓ |
| Require passing CI checks | ✓ |
| Require branch up-to-date | ✓ |
| Require conversation resolution | ✓ |
| Prevent direct pushes | ✓ |
| Prevent force pushes | ✓ |
| Prevent deletion | ✓ |
| Require linear history | ✓ |
| Require signed tags for releases | ✓ |

### Optional (Recommended)

| Rule | Recommended |
|---|---|
| Require signed commits | Yes |
| Restrict push access to CODEOWNERS | Yes |
| Require approval from code owners | Yes |
| Status checks (all CI stages) | Yes |

## Merge Strategy

| Branch Type | Strategy | Rationale |
|---|---|---|
| `feature/*` → `main` | Squash merge | Clean history, single commit per feature |
| `release/*` → `main` | Merge commit | Preserves release context |
| `hotfix/*` → `main` | Merge commit | Preserves fix context |
| Rebase merge | Reject unless justified | Loses review context |
