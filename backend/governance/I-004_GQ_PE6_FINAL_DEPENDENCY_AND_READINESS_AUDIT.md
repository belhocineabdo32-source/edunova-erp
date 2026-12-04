# I-004 — GQ-PE-6 Final Dependency and Readiness Audit

**Document Type:** Governance Audit — Dependency and Readiness
**Status:** **GOVERNANCE AUDIT — NO NEW DECISION — NO RATIFICATION — IMPLEMENTATION NOT AUTHORIZED**
**Decision Authority (for any resulting decision):** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Technical Design Authorization:** **NOT AUTHORIZED**
**Implementation Authorization:** **NOT AUTHORIZED**
**Created:** 2026-11-13
**Revision:** 1.0
**Scope:** GQ-PE-6 — dependency position, lifecycle readiness, Quantity Basis relationship, and the GQ-PE-8 coupling.

---

## 1. Status Declaration

This audit decides nothing. It reads the corpus, separates four decision dimensions that share the label **GQ-PE-6**, states what is ratified, what is open, and what would have to be decided before lifecycle formalization is possible.

Where the corpus does not establish a fact, this document writes **OPEN — NOT GOVERNED**.

---

## 2. The Four Dimensions That Share the "GQ-PE-6" Label

The corpus uses GQ-PE-6 in more than one context. They must not be merged.

| # | Dimension | Question | Status | Source |
|---|---|---|---|---|
| **1** | **Identity Anchor** | What is the governed identity of a Lesson Entitlement? | **DECIDED / RATIFIED BY PROJECT OWNER** — **D — ENROLLMENT / SUBJECT** | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_RECORD.md` (2026-10-08) |
| **2** | **Lifecycle** | After a subsequent qualifying contribution, does entitlement UPDATE, is a NEW entitlement created, or is it REPLACED? | **OPEN** — no decision record exists | `I-004_GQ_PE6_LIFECYCLE_DECISION_PREPARATION.md` |
| **3** | **Quantity Basis** | Is the quantity calculation input the incremental contribution or the accumulated contribution? | **OPEN** — A/B/C **NOT SELECTED** | `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` |
| **4** | **GQ-PE-8** | What is the business meaning of Entitlement Balance? | **DRAFT — NOT RATIFIED** (v0.4 filed) | `I-004_GQ_PE8_ENTITLEMENT_BALANCE_DECISION_PREPARATION.md` |

> **Dimension 1 is ratified and is not reopened by this audit, by D-01…D-07, or by any preparation artifact.**

The Identity Anchor decision establishes **only** the identity anchor. It states in terms that it *"does not establish entitlement cardinality, quantity, balance, consumption, contribution aggregation behavior, carry-over behavior, period identity, Financial Basis version identity, or lifecycle behavior."* It therefore cannot be cited as authority for any of dimensions 2–4.

---

## 3. Dimension 1 — Identity Anchor (ratified baseline, unchanged)

| Field | Value |
|---|---|
| Decision | **D — ENROLLMENT / SUBJECT** |
| Status | **DECIDED / RATIFIED BY PROJECT OWNER** |
| Decision date | 2026-10-08 |
| Implementation / Technical Design | **NOT AUTHORIZED** |
| Explicit non-establishment | cardinality, quantity, balance, consumption, contribution aggregation, carry-over, period identity, Financial Basis version identity, lifecycle |

**Consequence for this audit:** any lifecycle proposal that says "preserve the existing identity" is consistent with dimension 1 but is **not** derived from it. The lifecycle question remains open on its own terms.

---

## 4. Dimension 2 — Lifecycle (OPEN)

### 4.1 The declared alternatives

| Label | Alternative (source wording) |
|---|---|
| **A** | **UPDATE** — *"the original 4 units remain + 4 new units are added"* |
| **B** | **NEW** — *"a NEW 8-unit entitlement is created alongside the 4-unit one"* |
| **C** | **REPLACE** — *"the original 4 units replaced by 8 units"* |

Source: `I-004_GQ_PE6_LIFECYCLE_DECISION_PREPARATION.md` §2.5.

### 4.2 The corpus does not treat the three as exhaustive

§2.6 records that additional coherent models are documented neutrally and **neither recommended, ranked, nor selected**. At least two exist:

- **Model D** (referenced at §9.7) — units of different origins on one object, with the origins **attributable**.
- **Model E — ACCUMULATION-DEFERRED** (§8.8 of the same preparation) — an additional candidate.

### 4.3 UPDATE is itself under-determined

| Sub-reading | Semantic claim | Governing status |
|---|---|---|
| **U-1 — Quantity-Update** | The object's governed **quantity** changes (4 → 8). | presupposes a **mutable total quantity** → `OPEN — NOT GOVERNED` |
| **U-2 — Balance-Update** | The **balance** increases; the original quantity is not restated. | requires a governed balance-update rule → **GQ-PE-8** |
| **U-3 — Additive-Extension** | Original units remain as created; further units are added to the same object. | origins `OPEN — NOT GOVERNED`; approaches **Model D** |

> §9.3: *"The corpus does not select among U-1, U-2, and U-3."*

### 4.4 Numeric coincidence, semantic divergence

Base scenario: payment 1 = 1000 → 4 units; payment 2 = 750 → accumulated 1750.

| Sub-reading | Accumulated basis | Incremental basis |
|---|---|---|
| U-1 | quantity 4 → **8** | quantity 4 → **7** |
| U-2 | balance 4 → **8** | balance 4 → **7** |
| U-3 | units 4 + 4 = **8** | units 4 + 3 = **7** |

All three agree on the total under a given basis; they differ on **what changed**. That difference is exactly what a lifecycle decision must settle.

### 4.5 Lifecycle readiness

# NOT READY

**Exact blockers**

| # | Blocker | Why it blocks |
|---|---|---|
| L-1 | **U-1 / U-2 / U-3 not selected** | "UPDATE" alone does not determine the semantic outcome |
| L-2 | **Mutable total quantity is `OPEN — NOT GOVERNED`** | U-1 requires it; the corpus does not establish it |
| L-3 | **Balance-update rule is `OPEN — NOT GOVERNED`** | U-2 depends on GQ-PE-8, which is a draft |
| L-4 | **Origin attribution is `OPEN — NOT GOVERNED`** | U-3 / Model D distinction undrawn |
| L-5 | **Quantity Basis not selected** | the lifecycle outcome is numeric only under a chosen basis |

**Non-blocking deferred questions** (documented, not blockers): Model E's relationship to the declared alternatives; the treatment of `CANCELLED` within lifecycle (D-4 already makes it disqualifying); whether a lifecycle change emits a distinct event (technical, not semantic).

---

## 5. Dimension 3 — Quantity Basis (OPEN)

### 5.1 The three options

| Option | Meaning | Formula |
|---|---|---|
| **A — INCREMENTAL** | Calculation for a subsequent contribution uses the newly allocated contribution independently | `N_A = Σ uᵢ`; `R_A = Σ rᵢ` (remainder **not** converted) |
| **B — ACCUMULATED** | Calculation uses the accumulated allocated contribution for the relevant Financial Basis | `N_B = floor(Σcᵢ / UV)`; `R_B = (Σcᵢ) mod UV` |
| **C — GOVERNED HYBRID** | A governed policy determines when incremental and when accumulated applies | not defined; the hybrid rule must be specified by the decision-maker |

Status: **A, B, C NOT SELECTED.**

### 5.2 Relationships the corpus establishes

| Fact | Source | Status |
|---|---|---|
| `N_B − N_A = k` and `R_A − R_B = k·UV` where `k = floor(Σrᵢ / UV)` | QB prep §1.3 | derived, **not ratified** |
| Option A's remainder may equal or exceed one Unit Value | QB prep §1.3, Q-QB-40 | `OPEN — NOT GOVERNED` |
| MP-1 **supports B's premise** but does **not require B** | QB prep §12 | established |
| Consumption does not affect the accumulated contribution | Q-QB-12 | **GOVERNED — NO** |
| Cross-version accumulation, and which UV applies | Q-QB-17/18/19 | `OPEN — NOT GOVERNED` |

### 5.3 Is Option B "implied" by precedent?

**No.** MP-1 accumulates the *financial fact*; it is silent on the *calculation input* (Q-QB-01, Q-QB-06). C-4's wording *"from the Accumulated Contribution"* favours accumulated, but whether C-4 is permissive, mandating, or exclusionary is recorded at **Q-QB-04** as `OPEN — NOT GOVERNED`.

**Option B has not been selected by inference, and this audit does not select it.**

---

## 6. The GQ-PE-8 Relationship — Direction and Strength

### 6.1 What the dependency map establishes

| Edge | Type | Direction | Evidence |
|---|---|---|---|
| Q-06 (GQ-PE-6) → Q-08 (GQ-PE-8) | **SOFT** | `Q-06 → Q-08. The reverse is not evidenced.` | Map §7.1 SOFT-1 |
| GQ-PE-8 → SD-022 / SD-031 / SD-033 | **HARD** | declared dependencies | Map §6.1 HARD-1 |
| GQ-PE-8 → GQ-PE-1 | satisfied | RATIFIED | Map row 312 |
| GQ-PE-6 → GQ-PE-8 | **not declared** | — | Map §C, §D |

### 6.2 Explicit answers the map already gives

- **C. Does GQ-PE-6 depend on Entitlement Balance semantics?** *"NO dependency in that direction is established."*
- **D. Does GQ-PE-8 need to precede GQ-PE-6?** *"NO. The sources do not establish that ordering."*

### 6.3 Classification

| Relationship | Strength | Consequence |
|---|---|---|
| GQ-PE-6 lifecycle → GQ-PE-8 balance semantics | **SOFT** | GQ-PE-6 supplies the mechanism by which a balance may change |
| GQ-PE-8 → SD-022 / SD-031 / SD-033 | **HARD** | GQ-PE-8 cannot be ratified first |
| GQ-PE-6 lifecycle ↔ Quantity Basis | **logical**, not in the map | lifecycle is numeric only under a chosen basis |
| GQ-PE-6 lifecycle ↔ Identity Anchor | **none** | anchor ratified; lifecycle separate |

### 6.4 Which GQ-PE-8 subquestions genuinely need GQ-PE-6

| GQ-PE-8 element | Needs GQ-PE-6 result? | Why |
|---|---|---|
| "Subsequent contribution may increase the balance" | **YES** | the mechanism is the lifecycle outcome |
| Balance arithmetic (`Remaining = Total − Consumed − Transfer Out`) | **NO** | arithmetic is independent of how the total arose |
| Carry-over (SD-022/023) | **NO** | period mechanics |
| Group change (SD-031) | **NO** | identity/anchor behavior |
| Subject change (SD-033) | **NO** | transfer semantics |
| Overconsumption | **PARTIALLY** | depends on whether recalculation is downward-capable (D-04) |

> **Neither question may be declared closed by closing the other. GQ-PE-6 can close without GQ-PE-8 only if the balance-update rule it implies is explicitly deferred; GQ-PE-8 can close without GQ-PE-6 only if its "subsequent contribution" element remains explicitly open.**

---

## 7. UPDATE Semantic Analysis (D-02)

The Project Owner approved UPDATE in conversation (see `I-004_CONVERSATION_APPROVED_DECISIONS_REGISTER.md` D-02). This section tests that approval against the corpus.

| Test | Result |
|---|---|
| Does UPDATE conflict with the Identity Anchor? | **No.** Preserving identity is consistent with D — ENROLLMENT / SUBJECT. |
| Does the approved wording match the source's gloss of alternative A? | **No — see conflict C-01.** The gloss is additive (U-3 flavour); the approval is recalculation (U-1 flavour). |
| Does UPDATE require a property the corpus lacks? | **Yes — U-1 requires a mutable total quantity, `OPEN — NOT GOVERNED`.** |
| Could UPDATE be read as U-2 (balance-only)? | Yes, but then the update rule is GQ-PE-8, which is not ratified. |
| Does D-03 (`UpdatedTotal − PreviouslyConsumed`, never `PreviousTotal + AccumulatedTotal`) fit U-3? | **No.** It excludes additive accumulation of totals, though not necessarily U-3's "original units remain" framing. |
| Does UPDATE settle Quantity Basis? | **No** — but its arithmetic presupposes accumulated input (C-02). |

**Conclusion:** D-02 is a real decision *in conversation* and a **material narrowing** of the lifecycle question. It is not formalization-ready: the U-reading, the mutable-quantity property, and the quantity basis must each be settled or explicitly deferred.

---

## 8. What This Audit Explicitly Does Not Conclude

- It does not claim GQ-PE-6 is decided.
- It does not claim GQ-PE-8 must close first (the map says otherwise).
- It does not claim GQ-PE-6 can close while ignoring balance semantics (its UPDATE reading needs them).
- It does not select a Quantity Basis.
- It does not treat D-02 as ratified.
- It does not reopen the Identity Anchor.

---

## 9. Readiness Summary

| Dimension | Readiness | Blocking items |
|---|---|---|
| Identity Anchor | **RATIFIED — closed** | — |
| Lifecycle (GQ-PE-6) | **NOT READY** | L-1…L-5 |
| Quantity Basis | **NOT READY** | option not selected; Q-QB-17/18/19 open; Q-QB-04 open |
| GQ-PE-8 | **NOT READY** | SD-022/031/033 RATIFICATION NEEDED |
| D-02 formalization | **NOT READY** | U-reading + mutable quantity |

**Revision history**

| Rev | Date | Change |
|---|---|---|
| 1.0 | 2026-11-13 | Initial dependency and readiness audit. |
| 1.1 | 2026-11-13 | **Supplement S-1 appended** — Unit Value Revaluation family checked for dependency. No existing content changed; readiness conclusions unchanged. |

---

## Supplement S-1 — Unit Value Revaluation: Dependency Check

**Appended 2026-11-13 (Rev 1.1). Adds a scope note only; §1–§9 above are unaltered and their readiness conclusions stand.**

### S-1.1 The question checked

Do the conversation-approved Unit Value Revaluation decisions (UVR-01…UVR-03, recorded in `I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md`) create any dependency on GQ-PE-6 lifecycle, or alter this audit's readiness result?

### S-1.2 Result

> **NO EVIDENCE OF DEPENDENCY** in either direction.

| Check | Finding |
|---|---|
| Does UVR depend on GQ-PE-6 lifecycle? | **No source establishes it.** Lifecycle governs identity/quantity on a subsequent contribution; revaluation governs conversion at a consumption attempt |
| Does GQ-PE-6 lifecycle depend on UVR? | **No source establishes it** |
| Does UVR alter the Identity Anchor dimension? | **No** — revaluation is not an identity question |
| Does UVR alter the Quantity Basis dimension? | **No** — but UVR-02's worked example converts a monetary remainder, which overlaps the remainder semantics that separate Option A from Option B (see dependency audit C-13) |
| Does UVR alter the GQ-PE-8 relationship? | **No** — UVR is a separate process; it does not change the `Q-06 → Q-08` soft edge |

### S-1.3 Effect on readiness

**None.** GQ-PE-6 remains **NOT READY** for the reasons in §9 (L-1…L-5). UVR-01…03 neither add blockers nor remove them.

### S-1.4 Scope note

The original audit's scope was the GQ-PE-6 / Quantity Basis / Identity Anchor dimensions. Unit Value Revaluation was outside it. This supplement records a scope expansion, not a correction.
