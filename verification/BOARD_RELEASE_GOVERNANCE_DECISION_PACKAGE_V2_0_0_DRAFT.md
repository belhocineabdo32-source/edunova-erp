# EduNova — Board Release Governance Decision Package — v2.0.0 (DRAFT)

**READ-ONLY PREPARATION — NO RELEASE AUTHORIZED BY THIS PACKAGE**

- **Subject:** EduNova v2.0.0 Major Release (containing the certified Teaching Event Contract v2 change)
- **Prepared by:** Release Governance Agent (preparation only — NOT the Board, NOT a decision)
- **Baseline:** HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (branch `chore/tech-003-repository-hygiene`)
- **Mode:** zero mutations — expected files changed: **ZERO**. Sole purpose: present the exact decisions the Board must make.
- **Evidence classification:** [CERTIFIED EVIDENCE] repository-verified · [BOARD DECISION REQUIRED] no repository resolution exists · [RECOMMENDATION] proposed, not policy · [OPEN QUESTION] not established.

---

## 1. Subject

**EduNova v2.0.0 Major Release** — the first MAJOR release under the current governance chain, containing the already-certified Teaching Event Contract v2 (integration-event contract change).

## 2. Certified Basis

| Element | Status | Artifact |
|---|---|---|
| RFC | COMPLETE | `verification/RFC-001_TEACHING_EVENT_CONTRACT_V2.md` |
| Architecture Review | APPROVED WITH CONDITIONS | `verification/ARCHITECTURE_REVIEW_RFC001_TEACHING_EVENT_V2.md` |
| ADR | ARB-RATIFIED | `docs/architecture/adr/ADR-042-teaching-event-contract-v2.md` |
| ARB ratification | RATIFIED (C-1/C-2) | `verification/ADR_042_BOARD_RATIFICATION.md` |
| TEACH-002 | V2 RE-FROZEN | `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md` |
| Independent certification | **CERTIFIED WITH FINDINGS** | `verification/INDEPENDENT_RELEASE_CERTIFICATION_RFC001_TEACHING_EVENT_V2.md` |

## 3. Release Version

**v2.0.0** — policy-derived [CERTIFIED EVIDENCE]:
- VERSIONING_POLICY.md Core Domain table: "1.x Minor (backward-compatible capabilities)" / "**2.0 Major (breaking changes — RFC required)**"
- Tag format `v<MAJOR>.<MINOR>.<PATCH>`; current release v1.0.1 → Major = 2.0.0
- MAJOR classification established for integration-event contract changes

This is repository evidence, not a general SemVer assumption. The **execution** of the version assignment remains a release act (not performed).

## 4. Release Classification

**MAJOR** — established [CERTIFIED EVIDENCE]: VERSIONING_POLICY.md lists "Integration event contract changes" under Major (2.0); ADR-021 corroborates.

## 5. Certification

**CERTIFIED WITH FINDINGS** — findings F-01/F-02/F-03 informational, F-04 non-blocking; **zero blockers** [CERTIFIED EVIDENCE]. No repository policy requires closing non-blocking findings before release (verified: no findings-closure or waiver requirement exists in VERSIONING_POLICY, ADR-021, ADR-028, or the Constitution) → **CERTIFICATION SUFFICIENT — FINDINGS NON-BLOCKING** [CERTIFIED EVIDENCE].

## 6. Remaining Board Decisions

### RQ-1 — Release Authorization Authority

**Evidence:** the Constitution names the Architecture Board (ARB) as the governance body (it ratified the Constitution, ADR-040/041/042) but **no explicit "release authority" is defined** anywhere [CERTIFIED EVIDENCE]. VERSIONING_POLICY terminates its chain at "Release" without naming an authority. No release-manager role exists in the repository.

**Status: BOARD DECISION REQUIRED** — the Board must name the release authority (the ARB is the only governance body with precedent; but that is inference, not certified policy).

### RQ-2 — Release Authorization Artifact

**Evidence:** no Major-release authorization artifact precedent exists; v1.0.0/v1.0.1 predate the Constitution (2026-08-06) and ADR-021 (2026-07-29) [CERTIFIED EVIDENCE]. The closest precedent family is the ADR ratification chain (IARB review artifact + Board decision artifact).

**Status: BOARD DECISION REQUIRED** — no canonical artifact is established.
**[RECOMMENDATION]** Candidate format (labeled recommendation, not policy): a `verification/RELEASE_2_0_0_BOARD_AUTHORIZATION.md` artifact recording: version, classification, certification basis, decision, findings acknowledgement, signing mechanism, release boundary — following the ADR_042_BOARD_RATIFICATION precedent structure.

### RQ-3 — Signed Release Mechanism

**Evidence:** VERSIONING_POLICY requires "All release tags must be signed" [CERTIFIED EVIDENCE — policy text]. However:
- No signing technology (GPG/SSH/other) is documented [CERTIFIED EVIDENCE — grep]
- No key ownership/identity documented [CERTIFIED EVIDENCE]
- No verification procedure or CI tag verification exists [CERTIFIED EVIDENCE — ci.yml has no signing]
- The only "signing key" references in the repository are JWT `SECRET_KEY` (HS256 application tokens) — unrelated to git tags [CERTIFIED EVIDENCE]
- Historical tags: v1.0.1 = annotated unsigned; v1.0.0 = lightweight; finance-v1.0-certified = annotated unsigned [CERTIFIED EVIDENCE — tag objects inspected]

**Status: BOARD DECISION REQUIRED** — the Board must choose the signing technology, key ownership, and verification procedure. Historical unsigned practice is a compliance gap, not a precedent to copy. The Board may not select a mechanism silently — this package does not choose one.

### RQ-4 — CERTIFIED WITH FINDINGS

**Evidence:** no findings-closure requirement before release exists [CERTIFIED EVIDENCE — grep across VERSIONING_POLICY, ADR-021, ADR-028, Constitution].

**Status: RESOLVED** — **CERTIFICATION SUFFICIENT — FINDINGS NON-BLOCKING**. F-01…F-04 remain open (not closed by this package); they do not gate release authorization.

### RQ-5 — Release Documentation

**Evidence:** no release-notes requirements are defined in policy [CERTIFIED EVIDENCE]. The v1.0.1 precedent has 4 sections: Summary, Changes, Certification Status, Files Changed/Added [CERTIFIED EVIDENCE].

**Status: PARTIALLY RESOLVED** — the v1.0.1 format is the precedent; whether the Board requires additional sections (e.g., R-01 acknowledgement, C-1/C-2 statement) is **BOARD DECISION REQUIRED**.

## 7. Decision Matrix

| Question | Repository Evidence | Status | Recommendation |
|---|---|---|---|
| Release version | VERSIONING_POLICY Core table ("2.0 Major"); tag format; current v1.0.1 | **RESOLVED: v2.0.0** | — |
| Release authority | No explicit authority named; ARB is the only governance body with precedent | **BOARD DECISION REQUIRED** | Name ARB as release authority (recommendation, not policy) |
| Authorization artifact | No Major-release precedent; ADR-ratification chain is closest family | **BOARD DECISION REQUIRED** | `verification/RELEASE_2_0_0_BOARD_AUTHORIZATION.md` (candidate format) |
| Signing mechanism | Policy: "must be signed"; technology/key/verification undocumented; historical tags unsigned | **BOARD DECISION REQUIRED** | Board selects technology + key + verification; do not copy unsigned history |
| Certification findings | No closure requirement; F-01…F-04 non-blocking | **RESOLVED — CERTIFICATION SUFFICIENT** | Findings stay open; acknowledge in release docs |
| Release documentation | No policy requirement; v1.0.1 4-section precedent | **PARTIALLY RESOLVED** | Follow v1.0.1 format; Board confirms additions |

## 8. Board Decisions Required (summary)

1. **Release authority** — who authorizes v2.0.0 (RQ-1)
2. **Authorization artifact** — what artifact records the decision (RQ-2)
3. **Signed-tag mechanism** — technology, key ownership, verification procedure (RQ-3)
4. **Release documentation scope** — confirm v1.0.1 format + any additions (RQ-5)
5. **Findings acknowledgement** — explicit acknowledgement of F-01…F-04 (and R-01) in the release decision (recommended; Board confirms)

## 9. R-01

Preserved as **historical governance-sequence non-conformance** [CERTIFIED EVIDENCE — ADR-042 §2/§15, RFC-001 §5, ARB ratification]. **Not retroactively authorized by any release decision.** **[RECOMMENDATION]** the Board release decision should explicitly acknowledge R-01 as a disclosed process note — consistent with the ARB ratification act. Board confirms.

## 10. C-1 / C-2

Remain **OPEN** — future architectural conditions [CERTIFIED EVIDENCE — ADR-042 §9]. No release impact; not closed by this package.

## 11. Recommendations (clearly labeled — NOT policy)

- R-1: ARB as release authority (only governance body with precedent)
- R-2: `verification/RELEASE_2_0_0_BOARD_AUTHORIZATION.md` candidate artifact
- R-3: signed-tag technology selection must be a Board decision; if GPG is chosen, key ownership + verification must be documented in the release runbook
- R-4: release notes follow the v1.0.1 4-section precedent + R-01 acknowledgement
- R-5: findings F-01…F-04 acknowledged in the release decision, not closed

## 12. Open Questions

- OQ-1: Release authority identity (BOARD DECISION REQUIRED)
- OQ-2: Authorization artifact format (BOARD DECISION REQUIRED)
- OQ-3: Signing technology/key/verification (BOARD DECISION REQUIRED)
- OQ-4: Release-notes additional sections (BOARD DECISION REQUIRED)

## 13. Release Boundary

**No release is authorized by this package.** It is preparation for the Board decision. The release (when authorized) requires: Board decision → release notes → signed tag (mechanism per Board) → publication — all outside this act.

---

**This package is READ-ONLY preparation. Expected files changed: ZERO. No decision is made by this document.**
