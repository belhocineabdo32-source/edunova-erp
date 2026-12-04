
# Monetary Remainder Aggregation — Proposed Decision Record

## 1. Title, Status and Authority

| Field | Value |
|---|---|
| Title | Monetary Remainder Aggregation: Recognition, Classification, Naming and Conversion |
| Status | **DRAFT — NOT RATIFIED — NOT REGISTERED — NO GOVERNANCE IDENTIFIER** |
| Decision authority, when decided | Project Owner — Operative Architecture Authority |
| Drafting authority | Project Owner approval of Phases 2 to 4F (drafting only). Incorporates the review corrections labelled W1–W10, R1–R4 and E1′–E4′, and the Phase 4D-A, 4E, 4E-A and 4E-B corrections. These labels refer to review reports that exist only in conversation; their substance appears in the text of this record. |
| Handling basis | `backend/governance/I-004_MONETARY_REMAINDER_AGGREGATION_QUESTION_BRIEF.md` Rev 1.1 §9. **PROJECT OWNER APPROVED HANDLING.** |
| Technical Design | **NOT AUTHORIZED** |
| Implementation | **NOT AUTHORIZED** |

## 2. Evidence Classes and Scope

**2.1 Evidence classes**

| Class | Meaning |
|---|---|
| **RATIFIED** | Stated in an authoritative decision record whose own status declares ratification, such as GQ-PE1 ("RATIFIED / DECIDED BY PROJECT OWNER") |
| **DECIDED** | Stated in a governance decision record whose own status is "DECIDED" without declaring ratification. The SD-026-D record's status is "DECIDED — FIVE DECISIONS RECORDED", and it states that it *"does not itself ratify these decisions — it documents decisions already made."* This class reflects only how the source describes itself. It does not change the operative authority or the content of any decision. |
| **PROJECT OWNER APPROVED HANDLING (PO-H)** | Handling the Project Owner approved, recorded in Brief Rev 1.1 §9 |
| **MATH** | Follows by exact arithmetic from stated assumptions |
| **ANALYSIS** | Interpretation from review reports that exist only in conversation. **None of them is a repository artifact.** |
| **PROPOSAL** | Proposed but not decided. This includes repository proposals and the content of this draft. |
| **NOT GOVERNED** | No authoritative rule exists |

**2.2 Scope**
- **Decision Item 1:** whether the sum of Monetary Remainders from multiple calculations is recognized. If it is, the item also covers its provenance, conceptual status, financial nature and name.
- **Decision Item 2:** whether a recognized aggregate may be converted into complete units. This is asked only if Item 1 selects 1-B or 1-C. It is limited to the PC-DEC-3 calculation layer.
- **A recording field (Field 7)** for how constituent remainders are treated after any conversion.

**2.3 Exclusions.** This record does not decide any of the following:
- remainder ownership or storage
- accounting or reporting treatment
- usability (GQ-PE-4) or sufficiency
- entitlement lifecycle (UPDATE / NEW / REPLACE) or Entitlement Creation
- caps or overpayment
- expiry or refund
- conversion timing or triggers
- Quantity Basis selection
- the adjudication of P-16
- Financial Basis version boundaries
- the meaning of "entitlement event" in MP-1
- MP-2, MP-3 or MP-4

## 3. Applicability Statement

| Dimension | Statement | Class |
|---|---|---|
| **Mathematical sum** | Any two or more remainder values can be added arithmetically. | MATH |
| **Consistency test** | For each PC-DEC-3 calculation: `complete units × UV + remainder = that calculation's input`. Summed over **all** calculations: `(Σ complete units × UV) + Σ remainders = Σ inputs`. Σ inputs equals the total contribution allocated to the same Financial Basis **only** when the calculations are performed on portions that are separate, non-overlapping **and** collectively exhaustive of that contribution. Non-overlap alone does not establish completeness: if part of the contribution is not included in any calculation, Σ inputs falls short of the total by that amount. | MATH |
| *Illustration* (MAS-specific UV = 218.75 DA) | Separate portions 1000 \| 750: (4 + 3) × 218.75 + (125 + 93.75) = **1750**, which equals the total. Cumulative inputs 1000 then 1750: (4 + 8) × 218.75 + (125 + 0) = **2750 ≠ 1750**, because the first input is counted again inside the second calculation. | MATH |
| **Meaningful aggregate** | In this record, a "meaningful aggregate" is a sum of Monetary Remainders from calculations performed on separate, non-overlapping portions. Each portion is at least one Unit Value. A portion below one Unit Value is a Sub-threshold Financial Contribution, which GQ-PE1 §9.4 keeps distinct from the Monetary Remainder. Its treatment is OPEN and outside this record (§4.11). The test above is used **only** to define the scope of the decision items. It is **not** an accounting, financial-recognition or calculation rule. It does **not** authorize any Quantity Basis option. It does **not** reinterpret PC-DEC-3; it restates PC-DEC-3's formula. | ANALYSIS |
| **Policy permission** | No authoritative source establishes whether calculation on separate portions is permitted. The meaning of "independent entitlement event" in MP-1 is unresolved (§4.6). MP-3 is UNDECIDED (§4.7). Quantity Basis A, B and C are NOT SELECTED (§4.10). | NOT GOVERNED |
| **Operational applicability** | The decision items have practical effect only if a governed calculation approach that calculates on separate portions is adopted. No such approach has been adopted. | ANALYSIS |

This statement does not imply that Quantity Basis A is permitted, that calculating per contribution is authorized, or that Quantity Basis B is selected. It does not interpret MP-1 and does not resolve MP-3.

## 4. Evidence Baseline

**4.1 PC-DEC-3 formula (RATIFIED).** Source: `backend/governance/I-004_GQ_PE1_DECISION_RECORD.md` §16.1:

```
Calculated Entitlement Quantity = floor(Financial Contribution / Unit Value)
Monetary Remainder              = Financial Contribution − (Complete Units × Unit Value)
```

The record states that *"complete units are extracted and the residue is preserved as a Monetary Remainder — no fractional entitlement."*

**4.2 Remainder range of a single calculation (MATH, not a ratified rule).**
- **What follows from the formula:** if the Financial Contribution is non-negative and UV is positive, the §4.1 formula gives `0 ≤ R < UV`. This is a mathematical consequence. It is **not** a separately ratified semantic rule.
- **A preserved discrepancy:** `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` §14.4a and Q-QB-40 record the range as `OPEN — NOT GOVERNED`. `I-004_PC_DEC3_REMAINDER_SEMANTIC_VERIFICATION.md` §9.4 records it as governed for each calculation and claims to supersede the preparation. Neither artifact has decision authority, and this record does not rely on the claim to supersede.
- **Status:** whether the range is a ratified rule remains NOT GOVERNED.

**4.3 Complete units only (RATIFIED).** GQ-PE1 §16.4: *"PC-DEC-3 produces complete units only."*

**4.4 Calculation does not authorize Entitlement Creation (RATIFIED).** GQ-PE1 §6.3: *"Calculation produces the Calculated Entitlement Quantity. It does not authorize Entitlement Creation."* The same section states that Calculation is not the authorization condition.

**4.5 SD-026-D (DECIDED).** `backend/governance/I-004_SD026-D_DECISION_RECORD.md` §6.1–§6.3:
- **D-1:** *"Enrollment subsequently evaluates the accumulated financial contribution under its governed entitlement policy…"*
- **D-2:** *"Accumulated financial contribution may be evaluated by Enrollment's governed entitlement policy, including proportional calculation where institutionally enabled, independently of the Sufficiency Predicate."*
- **D-3:** *"Enrollment does not use an undifferentiated aggregate of student or family payments."*

**4.6 MP-1, full wording (DECIDED).** Same record, §6.5:

> *"Payments allocated to the same Financial Basis are accumulated as a governed financial contribution. Enrollment evaluates the accumulated contribution under the applicable entitlement policy rather than treating each payment as an independent entitlement event."*

- The section's "What this means" list includes *"Each payment is NOT treated as an independent entitlement event."*
- Its "What this does NOT mean" list includes *"MP-2, MP-3, or MP-4 decisions are made (they are not)."*
- No repository source defines "entitlement event", so its meaning is NOT GOVERNED.

**4.7 MP-3 (UNDECIDED).** MP-3 is not a decision. The SD-026-D record (DECIDED) lists *"MP-3 — Multiple Payment Entitlement Quantity | UNDECIDED"* in §9, and repeats this in §11 and §13.

**4.8 MP-1 to MP-4 labels are inconsistent between sources (evidence gap).** `backend/governance/EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` §12.2 (PROPOSAL) lists four open questions, all `[D] OPEN`:
- MP-1: *"Does each payment independently contribute to entitlement?"*
- MP-2: *"Does cumulative payment determine total entitlement?"*
- MP-3: *"Is entitlement created per-payment or per-cumulative-basis?"*
- MP-4: *"Can entitlement exceed the configured unit quantity?"*

The SD-026-D record uses the same labels for different questions: MP-2 is Multiple Payment Sufficiency, MP-3 is Multiple Payment Entitlement Quantity, and MP-4 is Multiple Payment Usability Timing. The two sets are not reconciled here.

**4.9 GQ-IA-25 and P-16 (PO-H).**
- **GQ-IA-25**, from `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` §20.2: *"Is a monetary remainder accumulated across contributions, or only preserved?"* Status: OPEN — NOT GOVERNED.
- **P-16:** its source row is in `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.2: `Financial remainder accumulation | ✅ YES | PC-DEC-3 establishes remainder preservation`. Status: UNRESOLVED — PRESERVED.
- Brief Rev 1.1 §9 (PO-H) retains GQ-IA-25 and preserves P-16. It states that the approval *"Retains `GQ-IA-25` as the aggregation question"* and does not answer it.

**4.10 Quantity Basis (PROPOSAL; decision preparation).** From `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md`. All three options are NOT SELECTED:
- **A:** *"The quantity calculation for a subsequent contribution uses the newly allocated contribution independently."*
- **B:** *"The quantity calculation uses the accumulated allocated contribution applicable to the relevant Financial Basis."*
- **C:** *"A governed policy explicitly determines when calculation uses incremental contribution and when it uses accumulated contribution."*

The same artifact records three related questions, all OPEN — NOT GOVERNED. Formatting is simplified below. They are cited here for reference only: they are not merged with this record, rewritten or resolved by it.
- **Q-QB-40:** "Must PC-DEC-3's 'monetary remainder' be a proper remainder (R < UV)?"
- **Q-QB-41:** "If a remainder may equal or exceed UV, is it still a 'monetary remainder' in PC-DEC-3's sense?"
- **Q-QB-42:** "Does an improper accumulated remainder have any governance consequence for later conversion, ownership, or expiration?"

**4.11 Monetary Remainder vs Sub-threshold Financial Contribution (RATIFIED).** GQ-PE1 §9.4:
- **Monetary Remainder:** *"Computation output of PC-DEC-3 — a residue arising where complete units are extracted"*, governed by PC-DEC-3.
- **Sub-threshold Financial Contribution:** *"A Financial Contribution whose amount is less than Unit Value"*. Its treatment is **OPEN**.

The record states: *"These are distinct concepts and are not conflated by this decision."*

**4.12 Ownership and storage of the Monetary Remainder (RATIFIED as not decided).** GQ-PE1 records them as not decided in four places:
- §7.4: *"Storage or ownership of the Monetary Remainder"*
- §16.2: *"Storage or ownership of the Monetary Remainder (OPEN)"*
- N-20: *"Any storage or ownership rule for the Monetary Remainder"*
- §18 item 11: *"Monetary Remainder storage / ownership | OPEN"*

In GQ-PE1 §16.3, the Monetary Remainder's "Owner" column entry reads *"Enrollment computation result"*. C-12 (PROPOSAL) reads *"Finance/Enrollment (pending ownership governance)"*. See §11.2 item 6.

## 5. Decision Item 1 — Recognition, Classification and Naming

**5.1 Question.** Is the sum of Monetary Remainders from multiple calculations a recognized, governed concept? If so, how is it classified and named?

**5.2 Recognition alternatives**

| | Meaning | Consequences | What it governs | What it does not govern |
|---|---|---|---|---|
| **1-A — Not recognized** | The sum is not a governed concept. Each Monetary Remainder stays governed individually by PC-DEC-3. | A sum can still be calculated arithmetically, but it has no governed status. Fields 2–7 are NOT APPLICABLE, and Decision Item 2 is not asked. | The non-recognition of the sum | How individual remainders are treated beyond PC-DEC-3 |
| **1-B — Recognized under a distinct name** | The sum is a governed concept with its own name, separate from "Monetary Remainder". | The ratified term "Monetary Remainder" is unchanged. The Project Owner supplies the name (Field 5). Fields 2–4 and 6 apply. | Recognition, classification and name of the aggregate | Ownership, storage, conversion rules beyond Item 2 |
| **1-C — Recognized as an extended Monetary Remainder** | The term "Monetary Remainder" is extended to cover sums of remainders from multiple calculations. | This extends the ratified PC-DEC-3 term to sums that may equal or exceed one Unit Value. Those values lie outside the range the formula produces for a single calculation (§4.2). The formula itself is unchanged. The name follows from the choice (Field 5). Fields 2–4 and 6 apply. | Recognition and classification, under the extended term | Ownership, storage, conversion rules beyond Item 2 |

**5.3 Classification fields**

These apply only if Field 1 is 1-B or 1-C. Each field may be recorded as UNRESOLVED. No source establishes that the values within a field exclude each other. Combinations across fields are not restricted (§11.1).

| Field | Values |
|---|---|
| **2 — Provenance** (where the aggregate comes from) | **P-i:** it consists of Monetary Remainders already produced by existing calculations. **P-ii:** it is treated as a newly generated calculation output. |
| **3 — Conceptual status** | **S-i:** a distinct governed concept, with properties of its own. **S-ii:** governed only as a collection of its individual Monetary Remainders, with no properties or effects of its own. |
| **4 — Financial nature** | **FN-i:** recorded as having a financial nature (a monetary amount). **FN-ii:** classified by computational provenance only; no financial nature is recorded. Recording a financial nature does not assign ownership, storage or Finance responsibility. |
| **5 — Naming** | Under 1-B, a name supplied by the Project Owner. Under 1-C, "Monetary Remainder (extended)". |

Provenance (Field 2) and financial nature (Field 4) are separate classification dimensions.

**Overlap between 1-A and S-ii (disclosed, not resolved; ANALYSIS).**
- Under S-ii the aggregate has no properties or effects of its own.
- Its only differences from 1-A come from the structure of this record: under 1-B it carries a name, and Decision Item 2 becomes applicable.
- No source establishes whether that difference is a material governance consequence.
- Both alternatives remain available. The Project Owner may select either, or record UNRESOLVED.

**5.4 Exclusion**
Ownership and storage are excluded (GQ-PE1 N-20; §18 item 11). This record does not infer any ownership from the "Owner" column in GQ-PE1 §16.3 (see §11.2 item 6).

## 6. Decision Item 2 — Conversion

**6.1 Conditional status.** This item is asked only if Field 1 is 1-B or 1-C.
- If Field 1 is 1-A, it is NOT APPLICABLE.
- If Field 1 is [BLANK] or UNRESOLVED, it stays [BLANK] (§10 Rules 1–2).

This condition is internal to the record. It is not a dependency-map edge.

**6.2 Calculation layer only.** Conversion here means only whether additional complete units may be calculated from a recognized aggregate, at the PC-DEC-3 calculation layer. Calculation does not authorize Entitlement Creation (§4.4). Any effect on Entitlement Creation is governed separately.

**6.3 Alternatives**

**2-A — Conversion not permitted.**
- No additional units are calculated from the aggregate.
- The aggregate remains unconverted.
- Field 7 is NOT APPLICABLE.

**2-B — Conversion permitted by applying the PC-DEC-3 floor method to the recognized aggregate.**
- The calculation produces k = floor(S ÷ UV) additional complete units and a residual of S − k × UV (§12.3).
- This extends the floor method to an input other than a Financial Contribution. No existing authority already permits this. Selecting 2-B would itself be the authority.
- In the illustrations (§8), the total complete units and the residual under 2-B equal those of a single recalculation over the accumulated contribution. Under the stated assumptions, this numerical match is mathematically expected, not accidental (§12.3, Matching Result). It does not make the two operations equivalent: 2-B applies the floor method to remainders already produced by earlier calculations, while recalculation applies §4.1 to the financial contribution (§6.4).
- Matching a recalculation is not a test of correctness in this record. Under 2-A no conversion result is produced, and under 2-C none is produced until a separate rule is governed. Neither outcome is a defect. The match does not favour 2-B, Quantity Basis B or any other option.
- How constituent remainders are treated is recorded in Field 7 and is NOT GOVERNED (§7).

**2-C — Conversion permitted in principle, under a separately governed rule.**
- Conversion may be permitted in principle.
- Selecting 2-C does not make any conversion operation executable. A separate governing rule must first be approved, and it is not decided in this record.
- Until that rule exists, 2-C produces no conversion result and no additional calculated quantity.
- 2-C is separate from Entitlement Creation.

**6.4 Recalculation versus conversion**

| | Input | Operation | Governed by |
|---|---|---|---|
| **Recalculation** | The financial contribution, for example the accumulated contribution | §4.1 applied to that contribution | The calculation approach (Quantity Basis), which is NOT SELECTED (§4.10) |
| **Conversion** | Monetary Remainders already produced by earlier calculations | The floor method applied to their sum | Decision Item 2 |

The two have different inputs and are different operations.

**6.5 Exclusions.** This item does not decide:
- ownership or storage
- conversion timing or triggers
- caps
- Entitlement Creation or lifecycle
- the treatment of constituent remainders, which is recorded in Field 7 but not decided

## 7. Constituent Remainder Treatment

| Element | Statement | Class |
|---|---|---|
| Conversion result under 2-B | k = floor(S ÷ UV) additional complete units, with residual S − k × UV (arithmetic only; see §12.3) | MATH (2-B) |
| Conversion result under 2-A | None | — |
| Conversion result under 2-C | None until a separate rule is governed | PROPOSAL |
| What is known mathematically | If the converted units are counted together with the original constituent remainders, the total exceeds T by k × UV (§12.3). This holds only on that condition. | MATH |
| What remains unknown | What status the constituent remainders have after conversion. Whether the amounts are counted together depends on how remainders are recorded, and this record does not establish that. | NOT GOVERNED |
| Residual provenance and traceability | How the residual relates to the constituent remainders | NOT GOVERNED |
| Not implied | Deletion, replacement, consumption or mutation of constituent remainders; ownership transfer; Entitlement Creation | — |
| Recording | Field 7 (§10) records a treatment the Project Owner specifies, or UNRESOLVED | PROPOSAL |

## 8. Mathematical Illustrations

UV = 218.75 DA, exactly 875/4. This is a MAS-specific illustration: INV-19 describes *"1750 DA = 8 lessons"* as a *"MAS-specific business example, not a universal formula."* Every portion below is at least one Unit Value. The illustrations are not authority.

| Case | Calculation | Result | Class |
|---|---|---|---|
| Separate portions 1000 \| 750 | 1000 = 4 × 218.75 + 125; 750 = 3 × 218.75 + 93.75 | N = 7, S = 218.75; 7 × 218.75 + 218.75 = 1750 | MATH |
| Separate portions 1000 \| 1000 | each = 4 × 218.75 + 125 | N = 8, S = 250; 8 × 218.75 + 250 = 2000 | MATH |
| Cumulative inputs 1000 then 1750 | 4 + 125; 8 + 0 | (4 + 8) × 218.75 + (125 + 0) = 2750 ≠ 1750 | MATH |
| 2-B arithmetic (applies only if 2-B is selected) | k = floor(218.75 ÷ 218.75); k = floor(250 ÷ 218.75) | k = 1, residual 0; k = 1, residual 31.25 | MATH |
| Conditional excess | 8 × 218.75 + 218.75; 9 × 218.75 + 250 | 1968.75 = 1750 + 218.75; 2218.75 = 2000 + 218.75 | MATH (conditional) |
| Single calculation, for comparison only | §4.1 on 1750; §4.1 on 2000 | 8 + 0; 9 + 31.25 | MATH |

The 2000 total exceeds the illustrative Basis Amount of 1750. Cap and overpayment behaviour is ungoverned (`I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` E8: *"Cap behavior is UNGOVERNED."*). The illustration disregards any cap.

## 9. Interactions and Preservation

| Item | Position |
|---|---|
| **PC-DEC-3** | RATIFIED, unchanged by this record. If 1-C is selected, the ratified term would be extended (§5.2). If 2-B is selected, the floor method would be extended (§6.3). Either extension would be the Project Owner's decision and would be recorded as such. |
| **MP-1** | Unchanged and not interpreted. "Entitlement event" is undefined (§4.6). |
| **MP-3** | UNDECIDED (§4.7) |
| **SD-026-D** | D-1 to D-3 unchanged (§4.5) |
| **Quantity Basis A / B / C** | NOT SELECTED (§4.10) |
| **Q-QB-40 to Q-QB-42** | Cited for reference only. They overlap with Decision Item 1 on classification and naming, but are not merged, rewritten or resolved. |
| **P-16** | UNRESOLVED — PRESERVED. This record does not ratify the `✅ YES` in its source row (§4.9). |
| **GQ-IA-25** | OPEN — NOT GOVERNED, retained as the existing aggregation question (Brief Rev 1.1 §9). This record does not change that status. No rule establishes that ratifying this record would close, resolve or otherwise change GQ-IA-25. Any future change to its status is left to a separate, explicitly authorized governance act, if one is required. This record creates no dependency between itself and GQ-IA-25. |
| **Identity Anchor** | D — ENROLLMENT / SUBJECT |
| **GQ-PE-6 · GQ-PE-8** | OPEN · OPEN. GQ-PE-6 → GQ-PE-8 is SOFT. |
| **Sub-threshold Financial Contribution** | Treatment OPEN (§4.11) |
| **Ownership and storage** | NOT GOVERNED (§4.12) |
| **Dependency map** | Unchanged |

## 10. Project Owner Decision Fields

**Markers**

| Marker | Meaning |
|---|---|
| `[BLANK]` | Not yet completed; carries no meaning. A field also stays `[BLANK]` while the field that controls whether it applies is `[BLANK]` or `UNRESOLVED`. In that case, whether it applies is undetermined. |
| `UNRESOLVED` | The Project Owner has deliberately left the field undecided. This records an absence of decision. It is not a policy outcome. |
| `NOT APPLICABLE` | The field does not apply because of the value selected in the field that controls it (Rules 2 and 4). |

No field has a default. A `[BLANK]` or `UNRESOLVED` field must never be read as one of its options, and it never makes a dependent field `NOT APPLICABLE`.

**Decision Item 1**

| # | Field | Applies when | Permitted values | Entry |
|---|---|---|---|---|
| 1 | Recognition | Always | 1-A · 1-B · 1-C · UNRESOLVED | [BLANK] |
| 2 | Provenance | Field 1 = 1-B or 1-C | P-i · P-ii · UNRESOLVED · NOT APPLICABLE | [BLANK] |
| 3 | Conceptual status | Field 1 = 1-B or 1-C | S-i · S-ii · UNRESOLVED · NOT APPLICABLE | [BLANK] |
| 4 | Financial nature | Field 1 = 1-B or 1-C | FN-i · FN-ii · UNRESOLVED · NOT APPLICABLE | [BLANK] |
| 5 | Naming | Field 1 = 1-B (name supplied) or 1-C (follows from the choice) | supplied name · "Monetary Remainder (extended)" · UNRESOLVED · NOT APPLICABLE | [BLANK] |
| — | Rationale · Date · Project Owner confirmation | — | — | [BLANK] · [BLANK] · [BLANK] |

**Decision Item 2 and constituent remainder treatment**

| # | Field | Applies when | Permitted values | Entry |
|---|---|---|---|---|
| 6 | Conversion | Field 1 = 1-B or 1-C | 2-A · 2-B · 2-C · UNRESOLVED · NOT APPLICABLE | [BLANK] |
| 7 | Constituent remainder treatment after conversion | Field 6 = 2-B or 2-C | If Field 6 = 2-B or 2-C: treatment specified by the Project Owner (free text) · UNRESOLVED. If Field 6 = 2-A or NOT APPLICABLE: NOT APPLICABLE. If Field 6 = [BLANK] or UNRESOLVED: stays [BLANK] (Rule 4). | [BLANK] |
| — | Separate rule (2-C only) | Not decided in this record | outside this record | [BLANK] |
| — | Rationale · Date · Project Owner confirmation | — | — | [BLANK] · [BLANK] · [BLANK] |

**Rules**
1. If Field 1 is [BLANK] or UNRESOLVED, Fields 2–7 stay [BLANK] and are not presented as decisions. Whether they apply is undetermined.
2. If Field 1 is 1-A, Fields 2–7 are NOT APPLICABLE.
3. Any of Fields 2–5 may be UNRESOLVED while the other fields are decided.
4. Field 7 depends on Field 6 as follows:
   - If Field 6 is 2-B or 2-C, Field 7 applies. It records either a treatment specified by the Project Owner or UNRESOLVED.
   - If Field 6 is 2-A or NOT APPLICABLE, Field 7 is NOT APPLICABLE.
   - If Field 6 is [BLANK] or UNRESOLVED, Field 7 stays [BLANK]. Whether it applies is undetermined. It is not recorded as NOT APPLICABLE or UNRESOLVED, and no treatment is entered.
5. Field 7 records information. It is not a list of treatment options and not a mandatory sub-decision.
6. 2-B may be selected while Field 7 is UNRESOLVED. Such a selection is a governance permission that is not operationally determinate as to how constituent remainders are treated.
7. If Fields 2–3 are UNRESOLVED and Field 6 is 2-B or 2-C, how the conversion relates to existing calculation outputs is undetermined.
8. No selection in this record authorizes execution.
9. The conditions between Fields 1, 2–7 and 6 → 7 are internal to this record. They are not dependency-map edges.

## 11. Analytical Tensions and Unresolved Ambiguities

**11.1 Tension matrix.** No combination below is excluded.

| Combination | Concern | Classification |
|---|---|---|
| P-ii with S-ii | A newly generated output that is also governed only as a collection of existing outputs | ANALYTICAL TENSION — NOT A GOVERNANCE CONTRADICTION. Conceptual concern only. |
| 1-C with S-ii | The extended term "Monetary Remainder" used for a sum said to have no properties of its own | ANALYTICAL TENSION — NOT A GOVERNANCE CONTRADICTION. Conceptual concern only. |
| S-ii with 2-B or 2-C | Conversion acts on the sum as one value, while S-ii says it has no effects of its own | ANALYTICAL TENSION — NOT A GOVERNANCE CONTRADICTION |
| 1-C with P-i | Under PC-DEC-3 a Monetary Remainder is the output of one calculation, while P-i treats the sum as a combination of existing outputs | ANALYTICAL TENSION — NOT A GOVERNANCE CONTRADICTION. Conceptual concern only. |
| 1-A and S-ii | Material overlap is possible (§5.3) | Disclosed overlap, not resolved |
| Fields 2–3 UNRESOLVED with 2-B or 2-C | Relation to existing outputs is undetermined (§10 Rule 7) | ANALYTICAL TENSION — NOT A GOVERNANCE CONTRADICTION |

**11.2 Unresolved ambiguities**
1. **Single-calculation range.** Whether `0 ≤ R < UV` is a ratified rule is NOT GOVERNED. The discrepancy between the two artifacts is preserved (§4.2).
2. **"Entitlement event."** The term in MP-1 is undefined (§4.6).
3. **MP-3.** UNDECIDED (§4.7).
4. **MP labels.** MP-1 to MP-4 are labelled inconsistently between sources (§4.8).
5. **Constituent remainders.** Their status after conversion, and how the residual traces back to them, are NOT GOVERNED (§7).
6. **Ownership wording in GQ-PE1: ANALYTICAL TENSION — NOT A GOVERNANCE CONTRADICTION.**
   - In GQ-PE1 §16.3 (RATIFIED), the Monetary Remainder's entry in the "Owner" column reads *"Enrollment computation result"*.
   - The same record lists storage or ownership of the Monetary Remainder as not decided (§7.4), as OPEN (§16.2; §18 item 11), and as an explicit non-decision (N-20).
   - C-12 (PROPOSAL) records *"Finance/Enrollment (pending ownership governance)"*.
   - The record does not say whether the §16.3 entry assigns ownership or describes what produces the remainder. Read as an ownership assignment, it would conflict with the record's other statements. Read as a description of what produces the remainder, it would not.
   - No reading is adopted; ownership is not inferred.
7. **P-16.** The `✅ YES` in its source row is unresolved and is not ratified (§4.9).
8. **PC-DEC-3 ratification text.** The primary text is not in the repository. The consistency review that restates PC-DEC-3 disclaims ratification authority (§12.1).
9. The Phase 2 to 4F review reports exist only in conversation and are not repository artifacts.
10. **Sub-threshold contributions.** Their treatment is OPEN and outside this record (§4.11).

## 12. Source and Authority Audit

**12.1 Authority of the sources cited.** Each source's class in this record follows the status that source gives itself.

| Source (`backend/governance/`) | Status stated in the source | Class in this record |
|---|---|---|
| `I-004_GQ_PE1_DECISION_RECORD.md` | "RATIFIED / DECIDED BY PROJECT OWNER" | RATIFIED |
| `I-004_SD026-D_DECISION_RECORD.md` | "DECIDED — FIVE DECISIONS RECORDED" | DECIDED (§2.1) |
| `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_RECORD.md` | "DECIDED / RATIFIED BY PROJECT OWNER"; decision date 2026-10-08 | RATIFIED. Supports the §9 entry Identity Anchor D — ENROLLMENT / SUBJECT only. The record states that it *"does not establish entitlement cardinality, quantity, balance, consumption, contribution aggregation behavior, carry-over behavior, period identity, Financial Basis version identity, or lifecycle behavior."* |
| `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` (§7.1 SOFT-1) | "GOVERNANCE ANALYSIS — PRE-DECISION / NO NEW DECISIONS / IMPLEMENTATION NOT AUTHORIZED" | No decision authority. Supports the §9 entry GQ-PE-6 → GQ-PE-8: SOFT only (SOFT-1; direction *"Q-06 → Q-08. The reverse is not evidenced."*). A dependency relationship is not a substantive decision. |
| `I-004_MONETARY_REMAINDER_AGGREGATION_QUESTION_BRIEF.md` Rev 1.1 | Header: "PRE-DECISION — QUESTION PREPARED, NOT DECIDED". §9: "Project Owner-Approved Governance Handling", with approval scope "Governance-question organization and provenance handling ONLY" | PO-H (§9 only) |
| `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` (C-12; INV-19) | "Decision Authority: N/A — This is a proposal, not a decision" | PROPOSAL |
| `EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` §12.2 | "GOVERNANCE REVIEW — REQUIRES PROJECT OWNER DECISION"; MP-1 to MP-4 shown as "[D] OPEN" | PROPOSAL |
| `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` (§14.4a; Q-QB-40 to Q-QB-42) | "GOVERNANCE DECISION PREPARATION — PRE-DECISION" | PROPOSAL (decision preparation) |
| `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` (GQ-IA-25) | Decision preparation | PROPOSAL (decision preparation). GQ-IA-25's status is PO-H through Brief §9. |
| `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` (E8) | "Decision Authority: N/A — This is a semantic check, not a decision" | No decision authority. Cited only for the statement that cap behaviour is ungoverned. |
| `I-004_PC_DEC3_REMAINDER_SEMANTIC_VERIFICATION.md` §9.4 | "Decision Authority: N/A — This is a verification, not a decision" | No decision authority. Its claim to "supersede" is not relied on (§4.2). |
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.2 (the source row of P-16) | "does not constitute the ratification authority for PC-DEC-1..4 or PP-DEC-1..3" | No ratification authority. This record does not ratify its `✅ YES` (§9). |

**12.2 Class of each element of this record**

| Element | Section | Class |
|---|---|---|
| The PC-DEC-3 formula; complete units only; Calculation does not authorize Entitlement Creation | §4.1, §4.3, §4.4 | RATIFIED |
| D-1 to D-3; the full text of MP-1 | §4.5, §4.6 | DECIDED |
| MP-3 is UNDECIDED | §4.7 | UNDECIDED, as recorded in the DECIDED SD-026-D record. It is not a decision. |
| GQ-PE1 §9.4 source definitions: the Monetary Remainder is distinct from the Sub-threshold Financial Contribution, and GQ-PE1 records the latter's treatment as OPEN | §4.11 | RATIFIED (source definition only) |
| Restricting the analysis to portions of at least one Unit Value, and referring to GQ-PE1 §9.4 to set portions below one Unit Value outside this record | §3, §12.3 | ANALYSIS (scope limitation; applies §4.11 without extending it) |
| Each portion of at least one Unit Value yields at least one complete unit; the Matching Result need not hold where a portion is below one Unit Value | §12.3 | MATH |
| The treatment of a Sub-threshold Financial Contribution | §3, §4.11, §11.2 item 10, §12.3 | NOT GOVERNED (OPEN under GQ-PE1 §9.4; not decided by this record) |
| Ownership and storage of the Monetary Remainder are not decided | §4.12, §5.4, §11.2 item 6 | RATIFIED (records a non-decision) |
| The handling basis; the statuses of GQ-IA-25 and P-16 | §1, §4.9, §9 | PO-H |
| The single-calculation range; the consistency test; the conditional excess; the Matching Result; the illustrations | §4.2, §3, §7, §8, §12.3 | MATH |
| Use of 218.75 DA as a MAS-specific illustration | §8 | INV-19, which a PROPOSAL document lists as "RATIFIED/CONFIRMED" (citing ADR-047, SD-001, SD-002). This record uses it only to mark the figure as illustrative. |
| The definition of "meaningful aggregate"; operational applicability; the overlap between 1-A and S-ii; the analytical tensions | §3, §5.3, §11.1, §11.2 item 6 | ANALYSIS |
| The decision questions, alternatives and decision fields | §5, §6, §10 | PROPOSAL (not decided) |
| Q-QB-40 to Q-QB-42; the MP labels in the generic review; C-12 | §4.2, §4.8, §4.10, §4.12, §9 | PROPOSAL |
| Whether the §4.2 range is a ratified rule; whether calculation on separate portions is permitted; the meaning of "entitlement event"; the status of constituent remainders; how the residual traces back to them; what the GQ-PE1 §16.3 "Owner" entry is meant to say; any rule linking ratification of this record to GQ-IA-25's status; cap behaviour | §4.2, §3, §4.6, §7, §11.2 item 6, §9, §8 | NOT GOVERNED |

**12.3 Arithmetic Basis (MATH).**

**Assumptions.**
- Each calculation applies the §4.1 formula to one portion.
- The portions are separate and non-overlapping, and they belong to the contribution allocated to the same Financial Basis. Non-overlap does not by itself establish that the portions are complete. T (defined below) equals the total contribution allocated to that Financial Basis only when the portions are also collectively exhaustive of it (§3). Otherwise T is the sum of the portions calculated, and falls short of that total by the amount not included in any calculation.
- UV is greater than zero.
- Each portion is at least one Unit Value, so each calculation extracts at least one complete unit and its residue is a Monetary Remainder (§4.11). A portion below one Unit Value is a Sub-threshold Financial Contribution, which GQ-PE1 §9.4 keeps distinct from the Monetary Remainder. Its treatment is OPEN and outside this section.
- Figures use UV = 218.75 DA (exactly 875/4), the MAS-specific illustration (§8). All figures in §3, §7 and §8 can be recomputed from the inputs shown.

**Definitions.** Over the same set of calculations:
- T is the sum of the portions.
- N is the sum of the complete units from the separate calculations.
- S is the sum of their individual Monetary Remainders.

S is defined only as an arithmetic sum. It does not presuppose any outcome of Decision Item 1. The use of "portion" in this analytical scope does not establish that every portion is independently classified as a Financial Contribution under GQ-PE1. No such classification is inferred by this record.

**Derivation.**
- Summing the §4.1 formula over the calculations gives N × UV + S = T.
- For illustration only, take k = floor(S ÷ UV). This is the arithmetic of alternative 2-B (§6.3). Computing it here does not select or authorize 2-B or any conversion.
- Then (N + k) × UV + (S − k × UV) = T. This identity holds for any whole number k. Choosing the floor only ensures that the residual S − k × UV is at least 0 and less than UV. The identity therefore does not show that 2-B, or any conversion, is correct or permitted.

**Conditional excess.** If the N + k units and the original remainders S are counted together, the total is (N + k) × UV + S = T + k × UV. That difference of k × UV is the excess shown in §7.

The excess expression is conditional on counting the converted units together with the original constituent remainders as simultaneously distinct components. It does not establish that this is the required or permitted recording treatment. The actual treatment of constituent remainders remains NOT GOVERNED.

This section implies neither that the original constituent remainders remain recorded after any conversion, nor that they are deleted, replaced or transferred. It infers no rule on accounting, financial recognition, ownership, storage or recording.

**Matching Result (MATH — analytical observation only).**

*Statement.* Under the assumptions above:
- Applying the floor method to S gives k = floor(S ÷ UV) additional complete units and a residual of S − k × UV.
- Together with the N complete units already calculated, the total complete-unit quantity is N + k, not k alone.
- A single calculation applying §4.1 to T gives floor(T ÷ UV) complete units and a residual of T − floor(T ÷ UV) × UV.

The two results are numerically equal:
- floor(T ÷ UV) = N + floor(S ÷ UV)
- T − floor(T ÷ UV) × UV = S − floor(S ÷ UV) × UV

Where the portions are separate, non-overlapping and collectively exhaustive of the contribution allocated to that Financial Basis, T is the total contribution, and the comparison is with a single cumulative recalculation over it.

*Proof.* Write S = k × UV + r, where 0 ≤ r < UV. Then T = (N + k) × UV + r. Since N + k is a whole number and 0 ≤ r ÷ UV < 1, it follows that floor(T ÷ UV) = N + k, and the cumulative residual is r = S − k × UV.

*Illustrations.*
- 1000 + 750: 7 + 1 = 8 complete units, residual 0. This equals a single calculation over 1750.
- 1000 + 1000: 8 + 1 = 9 complete units, residual 31.25 DA. This equals a single calculation over 2000.

*Limits.*
- The equality is numerical only. Under the stated assumptions it is mathematically expected, not accidental.
- It does not establish operational, semantic or governance equivalence. The two operations differ: recalculation applies §4.1 to the financial contribution, while conversion applies the floor method to remainders already produced by earlier calculations (§6.4). The two processes are not interchangeable.
- Equal numbers do not settle what happens to constituent remainders. After a single recalculation, no earlier remainders are left to account for. After a 2-B conversion, their status remains NOT GOVERNED (§7, Field 7). The result also does not settle how the residual traces back to the constituent remainders (§7).
- No selection, recommendation, permission or authorization of 2-B follows from the result, and none follows for Quantity Basis B or any other option. 2-A and 2-C remain equally available. Matching a recalculation is not a test of correctness in this record.
- The result establishes no ownership, storage, accounting or financial-recognition rule. MP-1 is not interpreted, MP-3 is not resolved, and PC-DEC-3 is unchanged.
- The result depends on its assumptions and need not hold where they fail. Examples are overlapping inputs (§3) and a portion below one Unit Value.

## 13. Neutrality Review

This review was carried out by the drafter during preparation (ANALYSIS). It is not an independent certification, and the Project Owner may assess neutrality independently.

| Property | Where it is secured |
|---|---|
| Each alternative is described only by its meaning, consequences and scope; none is recommended or ranked | §5.2, §5.3, §6.3 |
| No field has a default, and every field starts as [BLANK]. Under 1-C the name follows from the choice; it is not a default. | §5.3 (Field 5), §10 |
| UNRESOLVED records that no decision was made, and it never makes a dependent field NOT APPLICABLE | §10 markers, Rules 1 and 4 |
| S-ii and 1-A both remain available; their overlap is disclosed, not resolved | §5.3 |
| Tensions are not treated as contradictions, and no combination is excluded | §11.1, §11.2 item 6 |
| No Quantity Basis option is selected, and nothing implies that any calculation approach is permitted or authorized. MP-1 is not interpreted, and MP-3 is not resolved. | §3, §6.3 (2-B), §9 |
| Ownership and storage are excluded, and recording a financial nature assigns no ownership | §2.3, §5.3 (Field 4), §5.4, §6.5, §11.2 item 6 |
| Conversion is kept separate from recalculation and from Entitlement Creation | §4.4, §6.2, §6.4, §7 |
| Field 7 records information and implies no rule for treating remainders | §10 Rule 5 |
| No dependency is created; the conditions between fields apply only within this record | §6.1, §9, §10 Rule 9 |
| No selection authorizes execution, and Technical Design and Implementation are not authorized | §1, §10 Rule 8, §14 |
| The Matching Result is stated as numerical equality only. It is not a test of correctness, and it does not favour 2-B, Quantity Basis B or any other option. | §6.3, §12.3 |

**Disclosed asymmetries.** Some statements attach to particular alternatives only:
- 1-C states that it extends the ratified PC-DEC-3 term to sums that may equal or exceed one Unit Value (§5.2).
- 2-B states that it extends the PC-DEC-3 floor method to an input other than a Financial Contribution, and that no existing authority already permits this (§6.3).
- The Matching Result concerns only 2-B, because only 2-B produces a numerical result in this record. It is stated with its assumptions and limits (§12.3).

These describe what each alternative would change, or produce, relative to the ratified PC-DEC-3 (§9). They are not reasons to choose or reject any alternative.

## 14. Final Status and Authorization Boundary

| Item | State |
|---|---|
| This record | DRAFT — NOT RATIFIED — NOT REGISTERED — NO GOVERNANCE IDENTIFIER |
| Decision fields | All [BLANK]; no alternative selected |
| PC-DEC-3 | RATIFIED — UNCHANGED |
| GQ-IA-25 · P-16 | OPEN — NOT GOVERNED · UNRESOLVED — PRESERVED |
| Quantity Basis A / B / C | NOT SELECTED |
| Monetary Remainder ownership and storage | NOT GOVERNED |
| Sub-threshold treatment | OPEN |
| Dependency map | Unchanged |
| Technical Design · Implementation | NOT AUTHORIZED · NOT AUTHORIZED |

Ratifying this record and registering it in the repository would each require a separate, explicit authorization. No selection in this record authorizes execution. All decisions remain with the Project Owner.

---
