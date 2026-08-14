# Release Process — EduNova ERP

**Core Domain:** v1.0.1 FROZEN per ADR-021

**Target release:** v2.0.0 (MAJOR — authorized by ARB; see `verification/RELEASE_2_0_0_BOARD_AUTHORIZATION.md` and `verification/RELEASE_2_0_0_SIGNING_PIPELINE_DECISION.md`)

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

## Release Tag Signing (GPG/OpenPGP)

**Board decisions D-1…D-4 ratified (2026-08-12)** — `verification/RELEASE_2_0_0_SIGNING_PIPELINE_DECISION.md`:

- **D-1 — Technology:** GPG/OpenPGP (`git tag -s`).
- **D-2 — Key ownership:** a dedicated release-signing key controlled by the ARB-designated release authority. The **private key is provisioned outside the repository** and must **never be committed or stored in any repository file**.
- **D-3 — Identity:** the tag is signed by the dedicated **EduNova release identity**.
- **D-4 — Public-key attestation:** the public key is attested in the repository (see below) with a documented verification procedure.

### Signing Procedure (release authority)

1. Provision the dedicated release-signing GPG key **outside the repository** (ARB-designated authority; never commit the private key, passphrase, or any secret).
2. Configure the release identity locally (example — values per ARB provisioning):
   ```bash
   git config user.name "EduNova Release"
   git config user.email "release@edunova.example"
   git config user.signingkey <KEY-ID>
   git config commit.gpgsign true
   git config tag.gpgsign true
   ```
3. Create the signed tag:
   ```bash
   git tag -s v2.0.0 -m "EduNova ERP v2.0.0"
   git push origin v2.0.0
   ```

> **Note:** the email/`<KEY-ID>` above are illustrative placeholders. **PUBLIC KEY ATTESTATION PENDING ARB KEY PROVISIONING** — the actual public key, fingerprint, and identity values are supplied by the ARB-designated release authority before release execution.

### Verification Procedure (third party)

1. Obtain the attested public key from the repository attestation location (see below).
2. Import it into the local GPG keyring:
   ```bash
   gpg --import <attested-public-key>
   ```
3. Verify the signed tag:
   ```bash
   git tag -v v2.0.0
   ```
4. **Expected result:** `gpg: Good signature from "EduNova Release ..."` — the tag is authentic.
5. **Failure:** any other result (`Bad signature`, `NO_PUBKEY`, cannot verify) means the tag is NOT verified; do not treat the release as authentic.

### Key Fingerprint / Rotation / Revocation

- The key fingerprint is published at the attestation location once the ARB-designated authority provisions the key. **No fingerprint is fabricated in this document.**
- Rotation/revocation follow the ARB-designated authority's key-management policy; the repository records only the attestation of the current public key.

### Public-Key Attestation Location

- **Attestation location:** `docs/security/EduNova-Release-Public-Key.asc` — the verified EduNova release-signing **public** key (public key only; the private key remains outside the repository with the ARB-designated release authority).
- **Attested key (verified 2026-08-14):**
  - Identity: `EduNova Release <belhocineabdo32@gmail.com>`
  - Fingerprint: `55FC9D1C1691FB77C865E803B9D714B591BD1D03`
  - Type/size: RSA 4096
  - Created: 2026-08-14
  - Expires: 2028-08-13
  - Usage: Sign + Certify ([SC]) — suitable for GPG tag signing
- **Verification procedure (third party):**
  1. `gpg --import docs/security/EduNova-Release-Public-Key.asc`
  2. `gpg --fingerprint EduNova` → expect `55FC9D1C1691FB77C865E803B9D714B591BD1D03`
  3. `git tag -v v2.0.0` → expect `gpg: Good signature from "EduNova Release <belhocineabdo32@gmail.com>"`
- **Status: VERIFIED** — fingerprint/identity/type/dates cross-checked against the authority-supplied key via fresh-keyring GPG import (twice, reproducible).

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
