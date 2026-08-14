# EduNova — Board Release Signing & Pipeline Decision — v2.0.0 (RECORDED)

**BOARD DECISION — RECORDED (2026-08-12) — governance recording act; no release execution**

| | |
|---|---|
| **Subject** | Release signing & pipeline governance for EduNova ERP v2.0.0 |
| **Decision basis** | `verification/BOARD_SIGNING_RELEASE_PIPELINE_DECISION_PACKAGE_V2_0_0_DRAFT.md` (D-1…D-5 evidence) |
| **Authority** | ARB / Architecture Board |
| **Baseline** | HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (branch `chore/tech-003-repository-hygiene`) |
| **Mode** | Zero mutations to code/tests/events/schema/API/CI/release — the decision is recorded; no key, tag, signing, or publication |

**Classification discipline:** [BOARD DECISION] ratified decisions · [CERTIFIED EVIDENCE] repository facts · [RECOMMENDATION] non-policy · [IMPLEMENTATION REQUIREMENT] conditional execution obligations · [OPEN QUESTION] unresolved.

---

## BOARD DECISION (recorded verbatim)

### D-1 — Signing Technology

**RATIFIED — GPG/OpenPGP.** [BOARD DECISION]

Evidence basis: VERSIONING_POLICY requires signed tags; GIT-001 recommends GitHub signed-tag verification; no prior technology established; annotated-tag precedent compatible with GPG. [CERTIFIED EVIDENCE]

### D-2 — Key Ownership

**RATIFIED — dedicated release-signing key controlled by the ARB-designated release authority. Private key must never be committed or stored in the repository.** [BOARD DECISION]

Evidence basis: no org key existed; no key-ownership policy existed; single-maintainer branching is context only. [CERTIFIED EVIDENCE]

### D-3 — Signing Identity

**RATIFIED — dedicated EduNova release identity.** [BOARD DECISION]

Evidence basis: historical tagger identity (`belhocineabdo32-source <belhocineabdo32@gmail.com>`) is public metadata only, not the release identity. [CERTIFIED EVIDENCE]

### D-4 — Public-Key Attestation

**RATIFIED — repository-controlled public-key attestation with documented verification procedure.** [BOARD DECISION]

Evidence basis: no attestation mechanism previously documented. [CERTIFIED EVIDENCE]

### D-5 — Release Pipeline

**RATIFIED — release.yml must execute the full repository-standard test suite before v2.0.0 publication, aligned with ci.yml.** [BOARD DECISION]

Evidence basis: release.yml currently runs only `backend/tests/domains/ backend/tests/application/`; ci.yml runs the full suite `pytest tests/ -q --tb=short`; certification baseline = 2,534 tests. [CERTIFIED EVIDENCE]

### Additional Constraints (recorded)

- v2.0.0 remains the authorized target version. [BOARD DECISION]
- Certification remains **CERTIFIED WITH FINDINGS** — F-01…F-04 remain open and are not closed. [BOARD DECISION + CERTIFIED EVIDENCE]
- R-01 remains historical and is not retroactively authorized. [BOARD DECISION + CERTIFIED EVIDENCE]
- C-1/C-2 remain open future conditions. [BOARD DECISION + CERTIFIED EVIDENCE]
- **No release execution occurs in this decision act.** [BOARD DECISION]
- **No private key is committed.** [BOARD DECISION]

---

## IMPLEMENTATION REQUIREMENTS (conditional — apply at release execution, per Board choices)

| Item | Requirement |
|---|---|
| D-1 GPG | Release runbook documents the GPG tag-signing procedure (technology per Board). [IMPLEMENTATION REQUIREMENT — conditional] |
| D-2 dedicated key | Release authority provisions the key outside the repository; private key never committed/stored in repo. [IMPLEMENTATION REQUIREMENT — conditional] |
| D-3 identity | Dedicated EduNova release identity bound to the signing key. [IMPLEMENTATION REQUIREMENT — conditional] |
| D-4 attestation | Repository-controlled public key published with a documented verification procedure (e.g., `git tag -v` expected result). [IMPLEMENTATION REQUIREMENT — conditional] |
| D-5 pipeline | release.yml updated to execute the full repository-standard suite (`pytest tests/ -q --tb=short` or equivalent) before v2.0.0 publication, aligned with ci.yml — a separate, Board-authorized CI change, **NOT performed in this act**. [IMPLEMENTATION REQUIREMENT — conditional] |

---

## RELEASE BOUNDARY

**No release execution occurs in this act.** Not performed: release notes, signing, tag creation, GitHub Release, publication. Release state: Signing = DECIDED (GPG) but NOT EXECUTED; Release Notes = NOT CREATED; Tag = NOT CREATED; GitHub Release = NOT CREATED.

---

**BOARD RELEASE SIGNING & PIPELINE DECISION — RECORDED. Release execution NOT performed.**
