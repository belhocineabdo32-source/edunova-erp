# EduNova ERP — Release v2.0.0 — Board Authorization

**RELEASE AUTHORIZATION DECISION — RECORDED (2026-08-12)**

| | |
|---|---|
| **Release** | EduNova ERP **v2.0.0** |
| **Classification** | **MAJOR** (integration event contract change — VERSIONING_POLICY.md) |
| **Certification** | **CERTIFIED WITH FINDINGS** (independent certification, 2026-08-12) |
| **Authority** | **ARB / Architecture Board** |
| **Baseline** | HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (branch `chore/tech-003-repository-hygiene`) |
| **Mode** | Governance recording act — no release execution, no tag, no signing, no publication |

**Evidence classification:** [CERTIFIED EVIDENCE] repository-verified · [BOARD DECISION] this decision · [RECOMMENDATION] proposed · [OPEN QUESTION] not established · [IMPLEMENTATION REQUIREMENT] applies at release execution.

---

## 1. BOARD DECISION (recorded verbatim)

The Architecture Board has decided:

1. **Release authority = ARB / Architecture Board.** [BOARD DECISION]
2. **Authorization artifact = `verification/RELEASE_2_0_0_BOARD_AUTHORIZATION.md`** (this document). [BOARD DECISION]
3. **The v2.0.0 release tag MUST be cryptographically signed.** [BOARD DECISION]
4. **Signing technology, key ownership, identity, and verification procedure must be explicitly documented before release execution.** [BOARD DECISION — [OPEN QUESTION] for technology/mechanism; see §5]
5. **Release documentation uses the v1.0.1 release-note structure as baseline**, augmented with v2.0.0 governance/certification information. [BOARD DECISION]
6. **R-01 and F-01…F-04 are acknowledged and remain open/non-blocking.** [BOARD DECISION]
7. **No release execution occurs in this act.** [BOARD DECISION]

## 2. CERTIFIED BASIS

| Element | Status | Artifact |
|---|---|---|
| RFC-001 | COMPLETE | `verification/RFC-001_TEACHING_EVENT_CONTRACT_V2.md` |
| Architecture Review | APPROVED WITH CONDITIONS | `verification/ARCHITECTURE_REVIEW_RFC001_TEACHING_EVENT_V2.md` |
| ADR-042 | ARB-RATIFIED | `docs/architecture/adr/ADR-042-teaching-event-contract-v2.md` |
| ARB ratification | RATIFIED (C-1/C-2) | `verification/ADR_042_BOARD_RATIFICATION.md` |
| TEACH-002 | V2 RE-FROZEN | `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` |
| Independent certification | **CERTIFIED WITH FINDINGS** | `verification/INDEPENDENT_RELEASE_CERTIFICATION_RFC001_TEACHING_EVENT_V2.md` |
| Board decision package | prepared | `verification/BOARD_RELEASE_GOVERNANCE_DECISION_PACKAGE_V2_0_0_DRAFT.md` |

[CERTIFIED EVIDENCE — all artifacts verified present]

## 3. RELEASE VERSION

**v2.0.0** — policy-derived [CERTIFIED EVIDENCE]:
- VERSIONING_POLICY.md Core Domain table: "1.x Minor" / "**2.0 Major (breaking changes — RFC required)**"
- Tag format `v<MAJOR>.<MINOR>.<PATCH>`; current product release v1.0.1
- Integration-event contract change = MAJOR classification

**Recording this decision does not change product SemVer.** The version is authorized for a future release; the release does not exist yet. [BOARD DECISION — no release execution]

## 4. CERTIFICATION FINDINGS & CONDITIONS

| # | Finding | Class | Status |
|---|---|---|---|
| F-01 | R-01 historical governance-sequence non-conformance | INFORMATIONAL | **ACKNOWLEDGED — OPEN** |
| F-02 | C-1/C-2 future architectural conditions | INFORMATIONAL | **ACKNOWLEDGED — OPEN** |
| F-03 | `tenant_id=""` pre-enrichment default | INFORMATIONAL | **ACKNOWLEDGED — OPEN** |
| F-04 | No API-level event-observation test | NON-BLOCKING | **ACKNOWLEDGED — OPEN** |

[CERTIFIED EVIDENCE — certification report findings; [BOARD DECISION] — acknowledged, not closed]

**R-01:** historical governance-sequence non-conformance — implementation preceded the formal RFC → Architecture Review → ADR chain. **Acknowledged, not closed, no retroactive authorization.** [CERTIFIED EVIDENCE — ADR-042 §2/§15, RFC-001 §5, ARB ratification]

**C-1 / C-2:** future architectural conditions — durable-transport replay semantics (C-1) and future-consumer catalog adoption (C-2). **Remain OPEN.** [CERTIFIED EVIDENCE — ADR-042 §9]

## 5. SIGNING REQUIREMENT

- The v2.0.0 release tag **MUST be cryptographically signed**. [BOARD DECISION]
- **Signing technology, key ownership, identity, and verification procedure must be explicitly documented before release execution.** [BOARD DECISION — [IMPLEMENTATION REQUIREMENT] at release execution]
- Current repository state: no git-tag signing technology/key/verification procedure is documented (the only signing-key references are JWT `SECRET_KEY`, unrelated to git tags); historical tags (v1.0.0 lightweight, v1.0.1 annotated) are unsigned — a compliance gap, not a precedent. [CERTIFIED EVIDENCE]
- **The signing mechanism is an execution prerequisite, not yet satisfied.** No technology (GPG/SSH/other) is selected by this act. [OPEN QUESTION — technology to be documented and verified before release execution]
- No repository convention requires a separate signing-governance artifact beyond this authorization; the signing documentation may be recorded at release execution (e.g., in the release runbook). [RECOMMENDATION — no separate artifact identified in repository]

## 6. DOCUMENTATION REQUIREMENT

- Release notes baseline: **v1.0.1 structure** (Summary, Changes, Certification Status, Files Changed/Added), **augmented with v2.0.0 governance/certification information** (chain summary, certification decision, findings acknowledgement, R-01 note, C-1/C-2 statement). [BOARD DECISION]
- **Final release notes are NOT created in this act.** [BOARD DECISION — release execution]

## 7. RELEASE BOUNDARY

**No release execution occurs in this act.** This authorization:
- does NOT create the v2.0.0 tag;
- does NOT sign anything;
- does NOT publish anything;
- does NOT change product SemVer (v1.0.1 remains the current product release; 10.74.0 remains the project tracking scale).

**Release execution remains NOT PERFORMED.** The release exists only as an authorized target. [BOARD DECISION]

## 8. RELEASE EXECUTION PREREQUISITES (for the future release act)

1. **Signing mechanism documented and verified** — technology, key ownership, identity, verification procedure (per Board decision 4; not yet satisfied). [IMPLEMENTATION REQUIREMENT]
2. **Release notes** — v1.0.1 structure + v2.0.0 governance/certification augmentation (per Board decision 5). [IMPLEMENTATION REQUIREMENT]
3. **Signed tag creation** — v2.0.0 tag, cryptographically signed (per Board decision 3). [IMPLEMENTATION REQUIREMENT]
4. **State synchronization** — PROJECT_STATUS / HANDOFF / CHANGELOG at release execution (per established convention; not performed in this act). [IMPLEMENTATION REQUIREMENT]

---

**BOARD RELEASE GOVERNANCE DECISION — RECORDED. Release execution NOT performed.**
