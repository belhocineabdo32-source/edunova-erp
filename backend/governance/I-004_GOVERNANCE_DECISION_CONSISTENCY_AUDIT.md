# I-004 — Governance Decision Consistency Audit

**Document Type:** Governance Audit — Cross-Document Consistency and Conflict Register
**Status:** **GOVERNANCE AUDIT — NO NEW DECISION — NO RATIFICATION — IMPLEMENTATION NOT AUTHORIZED**
**Decision Authority (for any resulting decision):** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Technical Design Authorization:** **NOT AUTHORIZED**
**Implementation Authorization:** **NOT AUTHORIZED**
**Created:** 2026-11-13
**Revision:** 1.0
**Scope:** Consistency of the I-004 corpus against itself and against the conversation approvals D-01…D-07.

---

## 1. Status Declaration

This audit makes no decision. It records what the corpus says, where it disagrees with itself, where the conversation approvals sit relative to it, and what remains unresolved. Conflicts are **recorded, not reconciled**.

---

## 2. Ratified Baseline (unchanged by this audit)

| Item | Status | Source |
|---|---|---|
| ADR-046 — Enrollment owns Lesson Entitlement lifecycle incl. balance, consumption, carry-over, transfer semantics | **RATIFIED** | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` |
| ADR-047 — Fee → entitlement mapping; SD-026-A/B/C approved; D1 deferment | **RATIFIED** | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` |
| ADR-035 — Finance = AR; monetary truth; 3 tables; event catalog | **FROZEN** | `docs/architecture/adr/ADR-035-finance-domain-modernization.md` |
| ADR-040 — Refund recording (AR extension); entitlement effect **not** governed | **RATIFIED / FROZEN** | `docs/architecture/adr/ADR-040-finance-v1-1-refunds.md` |
| GQ-PE-1 — OPTION A, partial contribution creates entitlement | **RATIFIED** | `I-004_GQ_PE1_DECISION_RECORD.md` |
| GQ-PE-2 — FAMILY 1 | **RATIFIED** | `I-004_GQ_PE2_DECISION_RECORD.md` |
| Identity Anchor — D — ENROLLMENT / SUBJECT | **DECIDED / RATIFIED BY PROJECT OWNER** | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_RECORD.md` |
| SD-026-D D-1…D-4 and MP-1 | **DECIDED** (record status: FIVE DECISIONS RECORDED) | `I-004_SD026-D_DECISION_RECORD.md` |
| PC-DEC-3 — floor with monetary remainder | **RATIFIED** | `I-004_GQ_PE1_DECISION_RECORD.md §16` |
| G-DEC-1…5 | **RATIFIED** | `I-004_GDEC_RATIFICATION_DECISION.md` |

**Not ratified / not selected:** GQ-PE-6 lifecycle; Quantity Basis A/B/C; SP-DEC-1…7 (except SP-DEC-5 resolved); GQ-PE-8; D-01…D-07.

---

## 3. Dependency Graph

```
                    ┌─────────────────────────────┐
                    │ Identity Anchor D           │  RATIFIED
                    │ ENROLLMENT / SUBJECT        │  (does NOT establish
                    └──────────────┬──────────────┘   lifecycle/balance)
                                   │ (no dependency; separate dimension)
                                   ▼
   GQ-PE-1 RATIFIED ──► GQ-PE-6 LIFECYCLE (OPEN)
   MP-1 DECIDED   ──►        │  alternatives A/B/C
   GQ-PE-2 RATIFIED          │  sub-readings U-1/U-2/U-3
   PC-DEC-3 RATIFIED         │
                             ├──► Quantity Basis A/B/C (OPEN)
                             │        │
                             │        └──► Option B arithmetic ⇠ implied by D-03 (C-02)
                             │
                             └──► GQ-PE-8 BALANCE (SOFT, direction Q-06 → Q-08)
                                      │
                                      ├── HARD: SD-022 (RAT. NEEDED)
                                      ├── HARD: SD-031 (RAT. NEEDED)
                                      ├── HARD: SD-033 (RAT. NEEDED)
                                      └── GQ-PE-1 (RATIFIED — satisfied)

   SP-DEC-1..7 (SP-DEC-1 OPEN) ──► D-01 trigger policy (DEPENDENT)
   D-02 (UPDATE) ──► U-1 ⇠ mutable quantity (OPEN)
   D-03 ──► accumulated input ⇠ Option B (NOT SELECTED)
   D-04/D-07 ──► ENTITLEMENT_OVERCONSUMED (UNDEFINED)
   D-05 ──► correction event (NOT IN ADR-035 §7)
   D-06 ──► refund/reversal entitlement effect (DEFERRED)
```

---

## 4. Cross-Document Consistency Matrix

| Domain | Check | Result | Evidence |
|---|---|---|---|
| **Ownership** | Finance owns monetary truth | **CONSISTENT** | ADR-035; ADR-046; SD-026-D D-3 |
| | Enrollment owns entitlement truth | **CONSISTENT** | ADR-046; Identity Anchor |
| | ADR-046 unchanged | **YES** | no later record modifies it |
| | ADR-047 unchanged | **YES** | — |
| | D-05/D-06 keep Finance ownership | **CONSISTENT** | correction/refund are monetary facts |
| **Financial contribution** | Accumulated contribution as the financial fact | **CONSISTENT** | SD-026-D D-1; MP-1 |
| | Allocation as monetary truth | **CONSISTENT** | SD-026-D D-3 |
| | Correction representation | **GAP** | no correction event exists (C-11) |
| | Refund/reversal entitlement effect | **DEFERRED — conflict with D-06** (C-05) | SP proposal :80–81; Integration Contract :151–152, :204 |
| | Financial Basis versioning across accumulation | **OPEN** | Q-QB-17/18/19 (C-09) |
| **Entitlement** | Identity | **RATIFIED** | Anchor record |
| | Lifecycle | **OPEN** | lifecycle prep |
| | Quantity basis | **OPEN** | QB prep |
| | Balance | **DRAFT** | GQ-PE-8 v0.4 |
| | Consumption | **CONFIRMED, RATIFICATION NEEDED** | SD-015 |
| | Consumption history preservation | **CONSISTENT** across D-04, GQ-PE-8 §9 | — |
| | Carry-over | **RATIFICATION NEEDED** | SD-022, SD-023 |
| | Group transfer | **RATIFICATION NEEDED** | SD-031; SD-032 RATIFIED |
| | Subject transfer | **RATIFICATION NEEDED** | SD-033, SD-035 IMPLEMENTED |
| **Sufficiency** | Calculation ≠ Sufficiency ≠ Usability | **CONSISTENT** | C-4/C-6/C-9; SD-026-D D-2 |
| | Re-evaluation triggers | **OPEN — D-01** | SP-DEC-3; SP proposal :216 |
| | Predicate definition | **OPEN** | SP-DEC-1 |
| | Zero calculated units / sufficiency-false | **OPEN** | SP-DEC-6, SP-DEC-7 |
| | Financial remainder | **OPEN** | Q-QB-40..42 |
| **Exception handling** | Downward adjustment | **NEW — D-04** | undefined (C-07) |
| | Overconsumption | **NEW — D-04/D-07** | undefined; duplicated (C-06) |
| | Duplicate events | **GOVERNED** | Inbox/outbox idempotency (I-001); consumer inbox |
| | Duplicate entitlement | **OPEN** | depends on lifecycle |
| | Negative balance | **UNDEFINED** | C-8 has no concept |
| | Failed consumption | **CONSISTENT** | D-01 restates C-4/C-8 separation |

---

## 5. Conflict Register

### C-01 — UPDATE gloss vs approved UPDATE semantics

| Field | Content |
|---|---|
| **Source A** | `I-004_GQ_PE6_LIFECYCLE_DECISION_PREPARATION.md` §2.5 — Alternative **A UPDATE**: *"the original 4 units remain + 4 new units are added"* |
| **Source B** | Project Owner D-02 (2026-11-13) — UPDATE = *"recalculate entitlement quantity from the correct accumulated financial contribution"* |
| **Type** | **Direct** semantic conflict |
| **Impact** | Determines whether UPDATE is U-1 (restated quantity) or U-3 (additive extension). Numerically identical without consumption; different with consumption and different in what is claimed to change |
| **Recommendation** | **New decision** (or explicit clarification) selecting the sub-reading |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-02 — D-03 presupposes an unmade Quantity Basis selection

| Field | Content |
|---|---|
| **Source A** | `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` — Options A/B/C **NOT SELECTED**; Q-QB-07 is *"THIS DECISION"*, undecided |
| **Source B** | Project Owner D-03 — *"quantity determined from the correct accumulated contribution"*; `UpdatedTotal − PreviouslyConsumed` |
| **Type** | **Potential** — the arithmetic is Option B's; the label is not used |
| **Impact** | In the corpus's 1000 + 750 example, Option A gives 7 units, Option B gives 8. D-03 yields 8 |
| **Recommendation** | **Clarify** whether D-03 selects B, or is conditional on B, or is a distinct semantic rule |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-03 — U-1 requires a property the corpus records as ungoverned

| Field | Content |
|---|---|
| **Source A** | Lifecycle prep §9.5 — *"A created entitlement's quantity is mutable"* → `OPEN — NOT GOVERNED`; *"Whether a computed fact becomes a mutable object property"* → `OPEN — NOT GOVERNED` |
| **Source B** | D-02/D-03 — recalculation restates quantity |
| **Type** | **Direct** dependency on an ungoverned concept |
| **Impact** | D-02 cannot be formalized as U-1 without deciding mutability |
| **Recommendation** | **New decision** or restatement as U-2 (balance-only), which routes to GQ-PE-8 |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-04 — D-01 sits downstream of an undecided predicate

| Field | Content |
|---|---|
| **Source A** | `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` — SP-DEC-1 **OPEN — REQUIRES PROJECT OWNER DECISION**; SP-DEC-3 **OPEN — depends on SP-DEC-1**; line 216 lists re-evaluation timing as unresolved |
| **Source B** | Project Owner D-01 — re-evaluation trigger policy |
| **Type** | **Potential / dependency** (not a contradiction) |
| **Impact** | "Re-evaluate Sufficiency" refers to an undefined predicate |
| **Recommendation** | **Preserve** D-01 as a directional approval; formalize after SP-DEC-1 |
| **Authority** | Project Owner |
| **Status** | **DEFERRED** (pending SP-DEC-1) |

### C-05 — D-06 is a scope change against explicit deferral

| Field | Content |
|---|---|
| **Source A** | SP proposal `:80–81` — *"Refunds → entitlement effect \| DEFERRED"*, *"Reversals → entitlement effect \| DEFERRED"*; Integration Contract `:151–152`, `:204` — same, *"entitlement effect is not"* governed |
| **Source B** | Project Owner D-06 — completes refund/reversal into the entitlement lifecycle |
| **Type** | **Direct** scope conflict |
| **Impact** | Formalizing D-06 lifts a documented deferral; doing so silently would rewrite governance |
| **Recommendation** | **Escalate** — explicit Project Owner act naming and lifting the deferral |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-06 — D-04 and D-07 duplicate the overconsumption decision

| Field | Content |
|---|---|
| **Source A** | D-04 — downward adjustment → `ENTITLEMENT_OVERCONSUMED`, no negative balance, suspend consumption, no automatic debt |
| **Source B** | D-07 — the same clauses, restated as a separate decision |
| **Type** | **Direct** duplication |
| **Impact** | Two records with one content create ambiguity about which governs |
| **Recommendation** | **Clarify** — merge into one decision, or define D-07 as the detail clause of D-04 |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-07 — `ENTITLEMENT_OVERCONSUMED` is undefined in the corpus

| Field | Content |
|---|---|
| **Source A** | `I-004_PARTIAL_..._GOVERNANCE.md` C-8 — balance is *"the current number of unconsumed entitlement units"*; no negative/over-consumed concept |
| **Source B** | D-04 / D-07 — introduce the state |
| **Type** | **Potential** — new concept, no contradiction |
| **Impact** | State lifecycle, resolution paths, and interaction with C-10 (outstanding) are unspecified |
| **Recommendation** | **New decision** with a proposed ID |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-08 — Dimension conflation: Identity Anchor vs Lifecycle

| Field | Content |
|---|---|
| **Source A** | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_RECORD.md` — establishes identity anchor **only**; explicitly does not establish lifecycle, quantity, balance |
| **Source B** | D-02 — *"preserve the existing `LessonEntitlement` identity"* (correct) but sits beside lifecycle semantics that the anchor does not govern |
| **Type** | **Apparent** — no contradiction if read carefully |
| **Impact** | A reader could take the ratified anchor as authority for UPDATE |
| **Recommendation** | **Clarify** in any formalization: identity is consistent with the anchor; lifecycle is separately decided |
| **Authority** | Governance author |
| **Status** | **OPEN (documentation hygiene)** |

### C-09 — "Correct accumulated contribution" is undefined across Financial Basis versions

| Field | Content |
|---|---|
| **Source A** | QB prep Q-QB-17 `OPEN — NOT GOVERNED` (does accumulation span a version boundary); Q-QB-18 `OPEN — no single UV applies`; Q-QB-19 `OPEN` |
| **Source B** | D-03 — *"the correct accumulated contribution"* |
| **Type** | **Potential** — undefined term |
| **Impact** | Recalculation across a version boundary is indeterminate |
| **Recommendation** | **New decision** or explicit deferral of cross-version behaviour |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-10 — Option A remainder may be improper

| Field | Content |
|---|---|
| **Source A** | QB prep §1.3 / Q-QB-40 — under Option A, `R_A ≥ UV` in S1, S2, S4, S5, S7; whether PC-DEC-3 requires a proper remainder is `OPEN — NOT GOVERNED`; Q-QB-41, Q-QB-42 open |
| **Source B** | PC-DEC-3 — `R = FC − N·UV` with `0 ≤ R < UV` asserted for a single contribution |
| **Type** | **Potential / historically exposed** |
| **Impact** | If a proper remainder is required, Option A is defective for multi-contribution sequences |
| **Recommendation** | **Clarify** before selecting A (or before rejecting it) |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-11 — No correction event in the ratified Finance catalog

| Field | Content |
|---|---|
| **Source A** | ADR-035 §7 — six ratified events (`ContractCreated`, `ContractActivated`, `ContractCancelled`, `InvoiceIssued`, `PaymentRecorded`, `InvoiceSettled`); ADR-040 adds `RefundRecorded` |
| **Source B** | D-05 — *"independent correction event"* |
| **Type** | **Potential** — new event |
| **Impact** | Requires a new governed event and a Decision Record; not an ADR-035 change |
| **Recommendation** | **New decision** with proposed ID |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-12 — `ABSENT` releases entitlement while SD-017 is OPEN

| Field | Content |
|---|---|
| **Source A** | `STUDY_DUES_BUSINESS_TRUTH.md:654, :779` — **SD-017 Unjustified absence — OPEN / OPEN** |
| **Source B** | `backend/app/domains/enrollment/entities/attendance_consequence.py:31` — `NON_CONSUMING_STATUSES = {EXCUSED, ABSENT}`; the consumer releases entitlement on a consuming→non-consuming correction |
| **Type** | **Direct** — implementation applies an ungoverned policy |
| **Impact** | Existing behaviour has no business-truth standing; may conflict with a future SD-017 decision |
| **Recommendation** | **Preserve as known divergence**; do not treat as approved; do not "fix" in this audit |
| **Authority** | Project Owner |
| **Status** | **OPEN — NOT GOVERNED** |

---

## 6. Provenance Summary

| Category | Count | Items |
|---|---|---|
| Ratified / decided | 10 | listed §2 |
| Conversation-approved, not recorded | 7 | D-01…D-07 |
| Proposed (no ID) | 3 | overconsumption state (C-07), correction event (C-11), U-reading selection (C-01/C-03) |
| Open — not governed | 12+ | SP-DEC-1…7, Q-QB-01…42, lifecycle, quantity basis, cross-version, ABSENT |
| Deferred | 2 | refunds → entitlement effect; reversals → entitlement effect |
| Conflicts recorded | 12 | C-01…C-12 |

---

## 7. Recommended Resolution Sequence

1. **Confirm no conflict requires reopening a ratified decision.** (None does; all conflicts are in the open space.)
2. **Project Owner: decide SP-DEC-1** — the predicate itself. This unblocks D-01 and SP-DEC-2/3/4.
3. **Project Owner: decide the U-reading** (C-01/C-03): U-1, U-2 or U-3, and whether a mutable total quantity is permitted.
4. **Project Owner: decide Quantity Basis** (C-02/C-09/C-10) — or explicitly authorise a hybrid definition first.
5. **Project Owner: decide overconsumption once** (C-06/C-07) — merged decision, proposed ID.
6. **Project Owner: decide whether refunds/reversals are lifted from deferral** (C-05) — explicit scope act.
7. **Project Owner: decide whether a correction event is created** (C-11).
8. **Then** formalize D-02/D-03 against the settled inputs.
9. **GQ-PE-8** proceeds on its own declared dependencies (SD-022/031/033), with its "subsequent contribution" element remaining explicitly open until step 3 lands.

> Steps 2–4 are the critical path. Nothing downstream can be formalized before them.

---

## 8. What This Audit Does Not Do

- Does not reconcile or "fix" any conflict.
- Does not select a Quantity Basis, a lifecycle alternative, or a U-reading.
- Does not ratify D-01…D-07.
- Does not reopen, amend, or reinterpret any ratified decision.
- Does not authorize implementation, schema, events, APIs, tests, or technical design.

**Revision history**

| Rev | Date | Change |
|---|---|---|
| 1.0 | 2026-11-13 | Initial consistency audit; conflict register C-01…C-12. |
| 1.1 | 2026-11-13 | **Supplement S-1 appended** — Unit Value Revaluation family added to the conflict register. No existing conflict or conclusion altered. |
| 1.2 | 2026-11-13 | **Supplement S-2 appended** — C-19…C-22 consistency-correction status recorded. No governance question resolved. |
| 1.3 | 2026-11-13 | **I-006: supplement order corrected** — S-2 moved after S-1. Content byte-identical; ordering only. |

---

## Supplement S-1 — Unit Value Revaluation Family

**Appended 2026-11-13 (Rev 1.1). Adds conflicts C-13…C-18 and a provenance row. §1–§8 above are unaltered; C-01…C-12 stand as recorded.**

### S-1.1 Additional provenance

| Category | Count | Items |
|---|---|---|
| Conversation-approved, not recorded (second family) | 3 | UVR-01, UVR-02, UVR-03 — recorded in `I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md` |

### S-1.2 Conflicts added to the register

The full entries, with sources, impact and recommendations, are in `I-004_UNIT_VALUE_REVALUATION_DEPENDENCY_AUDIT.md §6`. Summary:

| ID | Conflict | Type | Status |
|---|---|---|---|
| **C-13** | UVR-02's worked example converts a **monetary remainder** (700 DA ÷ 400 DA) — an operation left `OPEN` by GQ-IA-25 and Decision Item 2 of the Monetary Remainder Aggregation draft | Potential | OPEN |
| **C-14** | "Revaluation" is undefined; UVR-01 triggers at a **consumption attempt** while PC-DEC-3 calculates on the **Financial Contribution** | Potential | OPEN |
| **C-15** | UVR-03's *"a new Unit Value version may permit a new revaluation"* has no version-transition constraint → double-conversion surface (GQ-IA-07, GQ-IA-12, EL-DEC-4 all OPEN) | Potential | OPEN |
| **C-16** | Two different "re-evaluation" triggers — D-01 (sufficiency) vs UVR-01 (Unit Value) | Apparent | OPEN (hygiene) |
| **C-17** | "Remaining monetary amount" undefined | Potential | OPEN — NOT GOVERNED |
| **C-18** | No governed artifact for a "revaluation result" | Potential | OPEN — NOT GOVERNED |

### S-1.3 Consistency checks for the new family

| Check | Result |
|---|---|
| UVR merged with D-01…D-07 | **No** |
| SD-033 modified or reinterpreted | **No** |
| Quantity Basis selected | **No** |
| Ratified decision reopened | **No** |
| Sufficiency re-evaluation conflated with revaluation | **No** — separation recorded in the UVR register §6 |

### S-1.4 Effect on the resolution sequence

**None on §7's critical path.** PQ-1 → PQ-2 → PQ-3 remain the path for GQ-PE-6. The UVR family has its own critical path (UVR-Q1 → UVR-Q9), recorded in `I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md`.

---

## Supplement S-2 — C-19…C-22 Status (I-005 Corrections)

**Appended 2026-11-13 (Rev 1.2). Reference only. §1–§8 and Supplement S-1 are unaltered.**

### S-2.1 What these entries are

C-19…C-22 arose from the I-005 consistency correction audit. They are **documentation-precision findings**, not new governance conflicts. They are registered in full in:

> `backend/governance/I-004_UNIT_VALUE_REVALUATION_DEPENDENCY_AUDIT.md` — Supplement S-1, §S-1.4

### S-2.2 Status

| ID | Finding | Documentation | Governance question |
|---|---|---|---|
| **C-19** | "Revaluation" was described with an unsupported definition | **Corrected** — operation, input, output and boundaries recorded as OPEN | **Remains OPEN — NOT GOVERNED** |
| **C-20** | Blanket dependency classifications overstated relationships | **Corrected** — individual matrices per decision | **Underlying relationships remain open** |
| **C-21** | Unit Value Version Identity, Financial Basis Version and Version Transition not separated | **Corrected** — three questions A/B/C | **A and C remain OPEN — NOT GOVERNED; B governed only within F1-Q5** |
| **C-22** | Identifier approval sequenced before semantic clarification | **Corrected** — three-stage sequencing | **No question answered** |

### S-2.3 Explicit non-consequences

- No conflict in C-01…C-18 is resolved by C-19…C-22.
- No ratified or conversation-approved decision changed.
- No open question was closed by improving its wording.
- The critical path for GQ-PE-6 (PQ-1 → PQ-2 → PQ-3) is **unchanged**.

### S-2.4 Correction to Supplement S-1.4

Supplement S-1.4 above stated:

> *"The UVR family has its own critical path (UVR-Q1 → UVR-Q9)…"* *(historical wording, retained)*

**That is superseded.** Per C-22 the sequencing is:

> **Stage 1 — semantic clarification (UVR-Q1) → Stage 2 — decision-specific clarification → Stage 3 — identifier governance (UVR-Q9, a recording prerequisite only).**

Identifier approval is **not** on the analytical critical path. Full statement: `I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md` Supplement S-1.
