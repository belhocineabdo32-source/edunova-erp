# TD-07-A — G0 Replacement Baseline Ratification

**Document Type:** Governance Ratification Act
**Workstream:** EduNova Group Pricing Technical Design Governance
**Status:** RATIFIED — G0 SOURCE BASELINE ONLY
**Decision Authority:** Project Owner
**Effective Date:** 2026-11-18 (recorded from the execution context)
**Decision Date:** 2026-11-18
**Ratification Reference:** This act; Project Owner ratification instruction recorded in the governance conversation on 2026-11-18
**Implementation Authorization:** NOT GRANTED
**R1.6:** UNCHANGED

> This act records the Project Owner's ratified decision. It does not modify the ratified baseline, R1.6, any ADR, application code, tests, configuration, database, schema, or migration. It does not approve technical design, complete evidence verification, or authorize implementation.

---

## 1. Authority

This act is issued by the Project Owner under the authority established by:

`backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`

`[REPO-VERIFIED]` That decision establishes the Project Owner as the Operative Architecture Authority and assigns governance/design ratification, technical design ratification, and separate implementation authorization to the Project Owner (lines 32–51, 79, 85–99). It also states that implementation authorization is not implied by architecture approval or governance ratification.

The Project Owner exercises governance/design ratification authority only within the scope explicitly defined below.

---

## 2. Ratification Decision

The Project Owner explicitly ratifies:

`governance/TD-07-A-FINALIZATION.md`

SHA-256:

`8b0346e226b23e4e75f1e4947d94bba0df23938c8f20061231f1f60db13598fc`

as the replacement G0 source baseline for the EduNova Group Pricing Technical Design Governance workstream.

**Hash verification at recording.** `[REPO-VERIFIED]` On 2026-11-18, the SHA-256 of `governance/TD-07-A-FINALIZATION.md` was recomputed and matched the ratified hash exactly. The document remains byte-for-byte unchanged; this act does not alter it.

**Consolidating and replacement-oriented.** The baseline consolidates the conversation-recorded design directions and the repository evidence that exists. It does not claim that the missing original TD-07 documents never existed.

**Reconciliation condition.** If original TD-07 sources are subsequently recovered, they must be reconciled with this baseline under a separate governance decision.

---

## 3. Scope

This ratification establishes the document as the review baseline for:

- Consolidated Contracts 1.5–4.5.
- Findings F-07-01 through F-07-15.
- Open decisions D-07-01 through D-07-09.
- The traceability matrix and documented governance limitations.

The ratified baseline remains `PROPOSED FOR REVIEW` as a technical design. Its designation as the G0 source baseline does not change the technical design status of its contents.

---

## 4. Explicit Exclusions

This act does **NOT**:

- Approve the technical design (G2).
- Complete technical design review (G1).
- Approve database or schema design (G3).
- Ratify migration strategy or migration content (G4).
- Complete evidence verification (G7).
- Authorize implementation (G5).
- Authorize production operations (G6).
- Modify R1.6 or any ADR.
- Resolve the fifteen findings or the outstanding technical decisions.

---

## 5. Preserved Statuses

| Gate / dimension | Status |
|---|---|
| G0 | **CLOSED — SOURCE BASELINE RESOLVED** |
| G1 | NOT COMPLETED |
| G2 | NOT APPROVED |
| G3 | NOT APPROVED |
| G4 | NOT RATIFIED |
| G5 | NOT AUTHORIZED |
| G6 | NOT GRANTED |
| G7 | NOT COMPLETED |
| Overall Group Pricing Readiness | C — NOT READY |
| R1.6 | UNCHANGED |
| Technical Design | NOT APPROVED |
| Evidence Verification | NOT COMPLETED |
| Implementation | NOT AUTHORIZED |

---

## 6. Decision Record

| Field | Content |
|---|---|
| Decision | **Alternative B — Replacement Baseline Ratified** |
| Authority | Project Owner |
| Decision Date | 2026-11-18 |
| Ratification Scope | G0 source baseline only |
| Ratified document | `governance/TD-07-A-FINALIZATION.md` |
| Ratified SHA-256 | `8b0346e226b23e4e75f1e4947d94bba0df23938c8f20061231f1f60db13598fc` |
| Implementation Authorization | **NOT GRANTED** |
| Project Owner Confirmation | Explicit Project Owner ratification instruction recorded in the governance conversation on 2026-11-18; this act is the traceable decision reference. No handwritten or cryptographic signature is asserted. If the Project Owner requires a separate signature, it must be attached as an annex without altering the ratified baseline. |

**Decision authority exercised:** Project Owner.
**Authority exercised by the preparer of this record:** None.

---

## 7. Recording and Verification of G0 Closure

This act is the separate closure act contemplated by `governance/TD-07-A-G0-SOURCE-BASELINE-DECISION.md` §11.

| Closure condition | Result |
|---|---|
| Explicit, traceable Project Owner decision record | **SATISFIED** — this act, recorded 2026-11-18 |
| Replacement baseline explicitly ratified with scope and limitations | **SATISFIED** — §2, §3, §4 |
| Decision states that it does not approve technical design or authorize implementation | **SATISFIED** — §4, §5 |
| Any recovered originals reconciled | **NOT APPLICABLE** — no originals were located |
| G0 status updated by a separate act | **SATISFIED** — this act |
| Downstream statuses remain unchanged unless separately decided | **SATISFIED** — §5 |

**G0 is recorded as `CLOSED — SOURCE BASELINE RESOLVED`.**

**Verification limitation.** Verification at recording consisted of confirming the ratified document's SHA-256 and the authority reference. It did not re-review the contents of `TD-07-A-FINALIZATION.md`, verify its fifteen findings, or verify any evidence pack. No evidence verification is claimed.

---

## 8. Relationship to Prior Records

| Document | Status | Treatment |
|---|---|---|
| `governance/TD-07-A-FINALIZATION.md` | Ratified as the G0 source baseline (hash above) | **Not modified.** Its §10 G0 row remains a historical snapshot; editing it would change the ratified hash. |
| `governance/TD-07-A-G0-SOURCE-BASELINE-DECISION.md` | Historical pre-ratification record | **Not modified.** It recorded `OPEN — AUTHORITY DECISION REQUIRED`; this act supersedes that G0 status for current governance purposes. |
| `GROUP_PRICING_GOVERNANCE_DECISION_REGISTER_REVISION_1.6.md` | Governance register | **Not modified.** |
| ADRs, code, tests, configuration, database, schema, migrations | Unchanged | **Not modified.** |

The prior G0 decision record remains the historical record of the source search and the alternatives evaluation. This act is the authoritative record of the Project Owner's ratification decision and G0 closure.

---

## 9. Downstream Implications

1. **G1 may now begin** as a technical design review of the ratified baseline. G0 closure does not complete G1.
2. **G2 remains NOT APPROVED.** Technical design ratification requires a separate Project Owner act.
3. **G3 remains NOT APPROVED.** Schema and database design require a separate gate.
4. **G4 remains NOT RATIFIED.** PD-7 / MG-01 remain open per R1.6.
5. **G5 remains NOT AUTHORIZED.** Implementation authorization requires a separate act.
6. **G6 remains NOT GRANTED.** Production operations are not authorized.
7. **G7 remains NOT COMPLETED.** Evidence verification is not performed.
8. The fifteen findings and open decisions D-07-01 through D-07-09 remain open.
9. Overall Group Pricing Readiness remains **C — NOT READY**.
10. R1.6 remains **UNCHANGED**.

---

## 10. Integrity Confirmation

| Item | Before | After | Result |
|---|---|---|---|
| Branch | `feat/frontend-ux-01` | `feat/frontend-ux-01` | Unchanged |
| HEAD | `dd509a66496f87e53b186161bb4ee54ac4557c60` | same | Unchanged |
| Git status entries | 252 (167 modified, 85 untracked) | 253 (167 modified, 86 untracked) | Only this act added |
| New file | — | `governance/TD-07-A-G0-REPLACEMENT-BASELINE-RATIFICATION.md` | Authorized |
| `TD-07-A-FINALIZATION.md` SHA-256 | `8b0346e226b23e4e75f1e4947d94bba0df23938c8f20061231f1f60db13598fc` | identical | Unchanged |
| R1.6 SHA-256 | `d8c696d110363cbfd4131cfbe5e17d4342eba68131d240ec15c71f2f94078650` | identical | Unchanged |

- Only this act was created.
- No ADR, application code, test, configuration, database, schema, or migration was modified.
- No database, migration, or runtime operation was executed.
- No Git staging, commit, or push was performed.

**Verification limitation.** No per-file SHA-256 manifest of all pre-existing modified files was produced; the check was a Git status comparison plus the two known hashes.

---

**END OF TD-07-A — G0 REPLACEMENT BASELINE RATIFICATION**

**Status: RATIFIED — G0 SOURCE BASELINE ONLY. G0: CLOSED — SOURCE BASELINE RESOLVED. G1: NOT COMPLETED. G2: NOT APPROVED. G3: NOT APPROVED. G4: NOT RATIFIED. G5: NOT AUTHORIZED. G6: NOT GRANTED. G7: NOT COMPLETED. Overall readiness: C — NOT READY. R1.6: UNCHANGED.**
