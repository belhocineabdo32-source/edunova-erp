# Study Dues — SD-026 Fee → Lesson Entitlement Mapping Governance Analysis

**Document Type:** Governance — Business Rule Analysis
**Date:** 2026-09-14
**Status:** BOARD-READY ANALYSIS — PENDING GOVERNANCE DECISION
**Mode:** GOVERNANCE / BUSINESS RULE ANALYSIS ONLY — NO IMPLEMENTATION
**Prerequisites:** ADR-046 (RATIFIED), ADR-035 (FROZEN), ADR-044 (RATIFIED), STUDY_DUES_BUSINESS_TRUTH.md, STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md, STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md, STUDY_DUES_FINANCE_TO_ENROLLMENT_BOARD_DECISION_PROPOSAL.md

---

## 1. Purpose

ADR-046 has been ratified. Enrollment BC owns Lesson Entitlement. ADR-035 is frozen. Finance owns Monetary Truth. The Finance → Enrollment Governance Analysis has established that Finance authoritatively establishes the financial fact and Enrollment evaluates entitlement based on that fact and applicable entitlement rules.

This document answers the SD-026 governance question:

**"What business rule governs the relationship between financial obligation/payment and lesson entitlement?"**

This is the governance analysis that determines HOW payment translates into entitlement count. The Finance → Enrollment analysis established WHO owns what and WHAT financial fact crosses the boundary. This analysis establishes the RULE that Enrollment applies when converting that financial fact into entitlement.

**This document does NOT:**
- Create integration contracts, events, commands, or APIs
- Implement entitlement creation or balance computation
- Resolve SD-017 (unjustified absence behavior), GD-1 (billing cadence), SD-034 (subject change price difference), Billing Account, or Payment Allocation
- Create an ADR

**Critical constraint:** The 1750 DA = 8 lessons relationship observed in MAS business evidence is a business example, not a universal mathematical formula. It must be analyzed to determine what kind of governed concept it represents.

---

## 2. Source Evidence

### 2.1 Primary Business Evidence

| Source | Type | Relevance |
|---|---|---|
| MAS Academy business discussions (owner conversations) | Authoritative business evidence | Establishes the actual business model: session-based payment, course/group pricing, session wallet, carry-over |
| STUDY_DUES_BUSINESS_TRUTH.md | Governance reconstruction | 43 SD rules (SD-001 through SD-043); SD-026 is OPEN in both dimensions |
| ADR-046 (RATIFIED) | Architecture decision | Enrollment owns Lesson Entitlement, Entitlement Balance, Entitlement Consumption, Carry-Over |
| ADR-035 (FROZEN) | Architecture decision | Finance owns FinancialContract, Invoice, Payment, Refund, Monetary Truth |
| ADR-044 (RATIFIED) | Architecture decision | Group owns Operational Pricing |
| STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md | Governance analysis | Cross-BC integration relationships; source-of-truth matrix; 12 integration invariants |
| STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md | Governance analysis | Finance establishes financial fact; Enrollment evaluates entitlement |
| STUDY_DUES_FINANCE_TO_ENROLLMENT_BOARD_DECISION_PROPOSAL.md | Board decision proposal | 5 candidate options; recommended Option D: principle now, sufficiency to SD-026 |

### 2.2 MAS Business Evidence — Key Extracts

The MAS Academy business discussions contain the following directly relevant evidence:

**Payment model (owner statement):**
> "الدفع يكون مرتبط بعدد الحصص فقط" — "Payment is linked to session count only"

**Course/Group pricing model (owner statement):**
> "نحدد كل دورة بعدد معين من الحصص" — "Each course is defined with a specific number of sessions"

**Monthly billing cycle (owner statement):**
> "يعني الدفع يكون شهريا" — "Payment is monthly"

**Attendance consumption (owner statement):**
> "الغياب ينقص من رصيد التلميذ اذا كان غير مبررا" — "Unjustified absence reduces student balance"

**Pricing examples from MAS discussions:**

| Group | Sessions/Month | Price | Session Duration |
|---|---|---|---|
| A1 Morning | 8 | 2500 DA | 2 hours |
| A1 Intensive | 12 | 3500 DA | 2 hours |
| A1 Weekend | 4 | 1800 DA | 3 hours |

**Session Wallet concept (from MAS discussions):**
- Each student has a Session Wallet
- Monthly subscription adds sessions to the wallet
- Attendance (PRESENT/LATE) deducts from wallet
- Unexcused absence deducts from wallet
- Excused absence does not deduct
- Unused sessions carry over to next month
- Carry-over is configurable (max carry-over, validity period)

**Evolution of pricing ownership:**
- Initially: Course defines sessions + price
- Later: Class (Group) defines sessions + price independently
- Final: Class is the independent pricing unit; Course is purely academic

**Key architectural insight from MAS discussions:**
> "الطالب لا يدفع للفوج" — "The student does not pay to the group"
> The Subscription is owned by the student, not the group. Group transfer preserves subscription and wallet balance.

### 2.3 What the MAS Evidence Establishes

| Fact | MAS Evidence | Governance Classification |
|---|---|---|
| Payment is linked to session count | Owner explicitly states this | CONFIRMED business fact |
| Each group defines its own sessions + price | Owner explicitly decides this | CONFIRMED business fact |
| Sessions vary by group (8, 12, 4) | Owner provides examples | CONFIRMED business fact |
| Price varies by group (2500, 3500, 1800) | Owner provides examples | CONFIRMED business fact |
| 1750 DA = 8 lessons is ONE example | Normal case from MAS early discussions | BUSINESS EXAMPLE — not universal formula |
| 2500 DA = 8 sessions is ANOTHER example | Group-specific pricing | BUSINESS EXAMPLE — not universal formula |
| Session Wallet with ledger | Owner approves this model | CONFIRMED business fact |
| Carry-over of unused sessions | Owner explicitly discusses and approves | CONFIRMED business fact |
| Unjustified absence reduces balance | Owner explicitly states | CONFIRMED business fact (but SD-017 OPEN) |
| Group transfer preserves balance | Owner explicitly states | CONFIRMED business fact |
| Subscription belongs to student, not group | Owner explicitly states | CONFIRMED business fact |

### 2.4 What the MAS Evidence Does NOT Establish

| Question | Status | Reason |
|---|---|---|
| Is 1750 DA a universal price? | NOT ESTABLISHED | MAS owner later moved to 2500 DA; prices vary by group |
| Is there a fixed price-per-session formula? | NOT ESTABLISHED | Different groups have different price/session ratios |
| Is the mapping always 1:1 (1 payment = N sessions)? | NOT ESTABLISHED | Partial payment, discounts, and bonuses exist |
| Is there a standard package? | NOT ESTABLISHED | Packages vary by group configuration |
| Is the monthly fee always the same? | NOT ESTABLISHED | Different groups have different monthly fees |

---

## 3. Governance Baseline

### 3.1 Already RATIFIED — Must NOT Be Reopened

| Decision | Source | Status |
|---|---|---|
| Enrollment owns Lesson Entitlement lifecycle | ADR-046 | RATIFIED |
| Finance owns Monetary Truth | ADR-035 | FROZEN |
| Finance owns FinancialContract, Invoice, Payment, Refund | ADR-035 | FROZEN |
| Finance owns RefundRecorded event | ADR-040 | RATIFIED |
| Group owns Operational Pricing | ADR-044 | RATIFIED |
| Enrollment owns Enrollment lifecycle | ADR-029 | APPROVED |
| Attendance owns Attendance Records | ADR-032 | APPROVED |
| Student ≠ Payer | SD-036, ADR-037 | RATIFIED |
| Guardian ≠ Billing Account | SD-037, ADR-037 | RATIFIED |
| Financial obligation is anchored to Enrollment | SD-005, ADR-035 | RATIFIED |
| Payment is recorded against Invoice | SD-008, ADR-035 | RATIFIED |
| Standard paid entitlement requires authoritative financial basis | SD-012 | CONFIRMED |
| Entitlement is scoped to Subject Enrollment | SD-013, SD-014 | CONFIRMED |
| Debt does not automatically block attendance | SD-028 | CONFIRMED |
| Group change transfers entitlement | SD-031 | CONFIRMED |
| Subject change transfers applicable entitlement | SD-033 | CONFIRMED |

### 3.2 Confirmed But NOT Yet Ratified

| Rule | Status | Governance Gap |
|---|---|---|
| SD-009: Prepayment is allowed | CONFIRMED | RATIFICATION NEEDED |
| SD-012: Standard paid entitlement requires authoritative financial basis | CONFIRMED | RATIFICATION NEEDED |
| SD-019: Prepayment creates entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-020: Prepayment may cover multiple periods | CONFIRMED | RATIFICATION NEEDED |
| SD-022: Unused entitlement carries over | CONFIRMED | RATIFICATION NEEDED |
| SD-023: Carry-over across periods | CONFIRMED | RATIFICATION NEEDED |
| SD-024: Session counts vary by period | CONFIRMED | RATIFICATION NEEDED |

### 3.3 Must Remain OPEN

| Item | Status |
|---|---|
| SD-026 — Fee → Entitlement Mapping | OPEN (this document) |
| SD-017 — Unjustified ABSENT behavior | OPEN |
| GD-1 — Billing cadence / period mechanics | UNRESOLVED |
| SD-025 — Variable-session period charging | OPEN |
| SD-034 — Subject-change price difference | GOVERNANCE REQUIRED |
| Billing Account | DEFERRED |
| Payment Allocation | DEFERRED |

---

## 4. Concept Separation

The SD-026 question requires precise separation of four distinct concepts that the business model treats as governed by different rules and different owners.

### 4.1 Price

| Property | Value |
|---|---|
| **Definition** | The monetary amount associated with a group's session configuration |
| **Owner** | Group / Academic Configuration (ADR-044) |
| **Source of truth** | Group operational pricing policy |
| **MAS evidence** | A1 Morning = 2500 DA; A1 Intensive = 3500 DA; A1 Weekend = 1800 DA |
| **Governance** | Group defines price per its operational pricing policy; Finance consumes price for invoice generation |
| **Relationship to sessions** | Price is associated with a group's session count, but the relationship is configured per group, not derived from a universal formula |

**Critical invariant:** Price is NOT derived from session count by a formula. Price is SET by the group's operational pricing policy. Different groups teaching the same course may have different prices.

### 4.2 Financial Obligation

| Property | Value |
|---|---|
| **Definition** | The formal record of what the payer owes for a student's enrollment |
| **Owner** | Finance (ADR-035, FROZEN) |
| **Source of truth** | FinancialContract / Invoice |
| **MAS evidence** | Monthly fee creates an invoice; invoice represents the obligation |
| **Governance** | Finance determines the authoritative financial obligation according to applicable pricing/configuration inputs and governed financial rules |
| **Relationship to price** | Group provides operational pricing/configuration inputs; Finance determines the financial obligation using those inputs plus any applicable governed financial adjustments (discounts, fees, registration charges, book components, etc.) |
| **Relationship to entitlement** | The financial obligation does NOT directly determine entitlement count |

**Critical invariant:** Financial obligation is a monetary fact owned by Finance. It tells Finance HOW MUCH is owed. It does NOT tell Enrollment HOW MANY lessons entitlement covers.

### 4.3 Payment

| Property | Value |
|---|---|
| **Definition** | The act and record of monetary settlement against a financial obligation |
| **Owner** | Finance (ADR-035, FROZEN) |
| **Source of truth** | Payment entity in Finance aggregate |
| **MAS evidence** | Owner states "Payment is linked to session count only" |
| **Governance** | Finance records payment; payment reduces invoice balance |
| **Relationship to obligation** | Payment settles (fully or partially) the financial obligation |
| **Relationship to entitlement** | A valid payment provides the financial basis for standard paid entitlement creation (SD-012), but payment AMOUNT alone does not determine entitlement COUNT |

**Critical invariant:** Payment is a financial fact. It tells Finance HOW MUCH was paid. The conversion of payment into entitlement count is NOT Finance's responsibility — it is Enrollment's responsibility, governed by SD-026. Non-standard entitlement paths (bonus, trial, manual) are NOT governed by this relationship.

### 4.4 Lesson Entitlement

| Property | Value |
|---|---|
| **Definition** | The right of a student to attend a specific number of lessons for a subject enrollment |
| **Owner** | Enrollment (ADR-046, RATIFIED) |
| **Source of truth** | Enrollment BC |
| **MAS evidence** | Session Wallet with ledger; monthly credit of sessions; attendance consumption; carry-over |
| **Governance** | Enrollment creates and manages entitlement based on the financial fact and the applicable entitlement rule |
| **Relationship to payment** | Payment is the trigger; entitlement count is determined by the entitlement rule (SD-026) |
| **Relationship to sessions** | Entitlement count equals the number of sessions the student is authorized to attend |

**Critical invariant:** Entitlement is a count of sessions, not a monetary amount. Finance provides the financial fact (payment exists, payment amount). Enrollment applies the entitlement rule to determine the session count.

### 4.5 The Separation Principle

```
Group Configuration (inputs: session count, operational price)
    → provided to → Finance (as pricing/configuration input)
    → Finance determines → Financial Obligation (Finance)
    → payment against → Payment Record (Finance)
    → financial fact provided to → Enrollment
    → Enrollment applies → Entitlement Rule (SD-026)
    → uses Group session config as input → Session Count (Enrollment)
    → consumed by → Attendance (Attendance)
    → remaining → Entitlement Balance (Enrollment)
    → carried over → Carry-Over (Enrollment)
```

**Conceptual boundary:**
- **Group** provides configuration inputs (session count, operational price)
- **Finance** establishes the authoritative financial fact (obligation, payment)
- **Enrollment** owns and applies the governed entitlement-creation rule

**The gap that SD-026 must fill:** When Enrollment receives the financial fact from Finance, it must have a governed rule to determine the entitlement session count. This rule is what SD-026 governs. Group configuration is an INPUT to that rule; it is not the rule itself.

---

## 5. Ownership Analysis

### 5.1 Who Owns the Entitlement-Creation Rule?

| Candidate | Argument For | Argument Against | Verdict |
|---|---|---|---|
| **Finance** | Finance knows payment amount; could compute entitlement | Finance owns monetary truth, not session counts; would require Finance to understand enrollment context, group configuration, and session scheduling — crossing its boundary | REJECTED by ADR-035 boundary |
| **Enrollment** | Enrollment owns entitlement (ADR-046); must know how to create it | Enrollment does not own pricing; would need to reference group configuration inputs | PROPOSED OWNER/APPLIER |
| **Group / Academic Config** | Group owns operational pricing (ADR-044); provides session and price configuration | Group does not own entitlement lifecycle; would require Group to understand payment state | PROVIDES CONFIGURATION INPUTS — not appropriate for entitlement rule ownership |
| **Attendance** | Attendance knows session schedule | Attendance is a recording surface (ADR-032); does not own financial or entitlement concepts | REJECTED |

### 5.2 Why Enrollment Owns the Entitlement-Creation Rule

Enrollment owns Lesson Entitlement (ADR-046, RATIFIED). The entitlement-creation rule determines how entitlement comes into existence. Therefore:

1. **The entitlement-creation rule is within Enrollment's boundary** — ADR-046 establishes this
2. **Group provides configuration inputs** — Group supplies the applicable session count and operational price for the relevant offering/period; these are inputs, not the rule
3. **Finance provides the financial fact** — Finance tells Enrollment "a valid payment exists for amount X against enrollment Y"
4. **Enrollment owns and applies the entitlement-creation rule** — Enrollment determines "based on the financial fact, the applicable Group configuration inputs, and the governed entitlement rule, this student is entitled to N sessions"

### 5.3 What Information Enrollment Needs

To apply the SD-026 entitlement-creation rule, Enrollment needs:

| Information | Owner | Role | How Enrollment Gets It |
|---|---|---|---|
| Payment exists | Finance | Financial fact | Integration contract (Finance → Enrollment) |
| Payment amount | Finance | Financial fact | Integration contract (Finance → Enrollment) |
| Enrollment identifier | Enrollment | Internal | Internal |
| Group's session count | Group / Academic Config | Configuration input | Reference (not ownership transfer) |
| Group's price | Group / Academic Config | Configuration input | Reference (not ownership transfer) |
| Entitlement rule | Enrollment | Governed rule | Internal (governed by SD-026) |

### 5.4 What Enrollment Does NOT Need

| Information | Owner | Why Not Needed |
|---|---|---|
| Invoice state | Finance | Enrollment only needs "payment exists," not full invoice lifecycle |
| Payment method | Finance | Irrelevant to entitlement count |
| Refund state | Finance | Refund effects on entitlement are a separate governance question |
| Attendance schedule | Attendance | Entitlement creation is independent of session scheduling |
| Book requirements | Books | Unrelated to lesson entitlement |

---

## 6. Standard 1750/8 Case — Analysis

### 6.1 The Business Evidence

The MAS business discussions contain the following normal-case example:

- Study fee: 1750 DA per subject per period
- Normal entitlement: 8 lessons per period
- In the MAS operational context, when the guardian pays 1750 DA, the student receives 8 lessons

This is the PRIMARY business example that seeded the Study Dues business model. It is a concrete operational instance, not a universal governance rule.

### 6.2 What This Example Represents

| Possible Interpretation | Evidence For | Evidence Against | Verdict |
|---|---|---|---|
| **Universal mathematical formula** (1750 DA always = 8 lessons) | The 1750/8 ratio appears in the normal case | MAS owner later moved to 2500 DA for 8 sessions; different groups have different prices; 1750 DA is never stated as a fixed formula | **REJECTED** |
| **Standard package** (1750 DA is the standard package price) | It is described as the "normal" case | Later MAS discussions use 2500 DA; packages vary by group; no "standard package" concept is governed | **REJECTED as universal** |
| **Pricing rule** (1750 DA determines the price) | Price is associated with sessions | ADR-044: Group owns operational pricing; price is configured per group, not derived from a formula | **REJECTED** — pricing belongs to Group |
| **Entitlement rule** (8 lessons is the standard entitlement) | 8 lessons appears as the normal cycle | SD-024: session counts vary by period; different groups have different session counts (4, 8, 12) | **REJECTED as universal** — entitlement count varies by group |
| **Operational convention** (1750 DA / 8 lessons is how MAS happens to operate) | This is exactly what MAS does | It is one school's operational model; other schools may configure differently | **ACCEPTED** — this is a business example, not a governance rule |
| **Period-specific configuration** (1750 DA / 8 lessons for a specific period) | MAS had specific pricing for specific periods | Pricing and session counts are configured per group, not per period in a universal way | **PARTIALLY ACCEPTED** — it is a group-specific configuration |

### 6.3 Conclusion on 1750/8

**The 1750 DA = 8 lessons relationship is a BUSINESS EXAMPLE from MAS Academy's operational model. It is NOT a universal mathematical formula, NOT a pricing rule, NOT an entitlement rule, and NOT a governed invariant.**

It is evidence that:
1. Standard paid entitlement requires an authoritative financial basis (SD-012 — CONFIRMED)
2. Group provides session configuration inputs per its operational pricing (ADR-044 — RATIFIED)
3. The specific amounts and counts ARE examples, not universal rules (SD-021 — CONFIRMED)

---

## 7. Reduced Price Case — Analysis

### 7.1 The Business Scenario

A student may pay less than the full group price. Possible reasons:
- Discount (SD-041 context — discounts exist in MAS)
- Scholarship or financial aid
- Partial payment (not yet covered by governance)
- Promotional pricing

### 7.2 What MAS Evidence Says

The MAS business discussions do not explicitly address the reduced-price-to-entitlement mapping. The owner discusses:
- Discounts exist (mentioned in architecture)
- Payment is linked to session count (general principle)
- No explicit formula for "if you pay X% of the price, you get Y% of the sessions"

### 7.3 Governance Implications

| Question | Status | Reason |
|---|---|---|
| Does a reduced payment create proportionally reduced entitlement? | NOT ESTABLISHED | No MAS evidence for proportional mapping |
| Does a reduced payment create full entitlement? | NOT ESTABLISHED | No MAS evidence for this either |
| Is the mapping configurable per school? | NOT ESTABLISHED | SD-026 is OPEN |

### 7.4 What Must NOT Be Assumed

- Do NOT assume proportional mapping (pay 50% = get 50% of sessions)
- Do NOT assume full entitlement for any payment
- Do NOT assume a minimum payment threshold for entitlement
- These are governance decisions that SD-026 must resolve

---

## 8. Variable Session / 6 Session Case — Analysis

### 8.1 The Business Scenario

SD-024 (CONFIRMED): Session counts may vary by period. Example: August may have only 6 sessions instead of 8.

SD-025 (OPEN): The exact charging rule for variable-session periods is not defined.

### 8.2 MAS Evidence

The MAS discussions explicitly address this:
- August has fewer sessions (holidays)
- Student attends 6 out of 8 sessions in August
- 2 remaining sessions carry over to September
- September starts with 8 new + 2 carried over = 10 sessions

### 8.3 What This Tells Us About SD-026

The variable-session case reveals that:

1. **The entitlement count is NOT always the "standard" 8** — it varies by period and Group configuration inputs
2. **The entitlement-creation rule must accommodate variable session counts** — it cannot assume a fixed number
3. **Carry-over adds sessions from prior periods** — the entitlement-creation rule for new entitlement must be SEPARATE from carry-over logic
4. **The monthly payment may remain the same even when sessions vary** — this confirms that the entitlement count is NOT derived by a mathematical formula from the payment amount

### 8.4 Critical Insight

If the monthly payment is 2500 DA and August has 6 sessions while September has 8 sessions, and the payment amount is the same in both months, then:

- There is NO fixed price-per-session formula
- Group provides different session configuration inputs per period
- Enrollment applies the entitlement-creation rule using the applicable Group configuration inputs for that period
- The payment amount confirms the financial basis; it does NOT mathematically derive the session count

---

## 9. Prepayment — Analysis

### 9.1 The Business Evidence

| Rule | Status | Evidence |
|---|---|---|
| SD-009: Prepayment is allowed | CONFIRMED | Owner states this; V1 blocks overpayment (intentional V1 simplification) |
| SD-019: Prepayment creates entitlement | CONFIRMED | Owner states this |
| SD-020: Prepayment may cover multiple periods | CONFIRMED | Owner states this |
| SD-021: Prepayment amount examples | CONFIRMED | 3500 DA (2 subjects × 1750 DA), 7000 DA (4 subjects × 1750 DA) — non-normative examples |

### 9.2 What Prepayment Reveals About SD-026

Prepayment introduces the question: **If a guardian pays for 2 months in advance, how many sessions does the student get?**

**This is NOT DECIDED.** The exact entitlement count for multi-period prepayment requires a governance decision. The following are candidate interpretations:

| Possible Interpretation | Evidence | Classification |
|---|---|---|
| Entitlement for each period is determined independently using the applicable Group configuration for that period | Each period has its own Group configuration; carry-over + new entitlement model | CANDIDATE — most consistent with MAS evidence, but NOT ratified |
| Double the standard entitlement (2 × 8 = 16) | SD-020 says prepayment may cover multiple periods | CANDIDATE — plausible but assumes a fixed session count |
| The total entitlement is the sum of each period's configured sessions | Carry-over + new entitlement model | CANDIDATE — consistent with MAS evidence, but NOT ratified |

### 9.3 What Must NOT Be Assumed

- Do NOT assume prepayment = N × standard sessions
- Do NOT assume a fixed prepayment-to-entitlement ratio
- Do NOT assume prepayment entitlement is computed by Finance

---

## 10. Partial Payment — Analysis

### 10.1 The Business Scenario

A guardian pays less than the full invoice amount. This is explicitly within the Finance domain (partial payment reduces invoice balance).

### 10.2 What MAS Evidence Says

The MAS discussions do NOT explicitly address partial payment → entitlement mapping. The owner discusses:
- Payment is linked to session count (general principle)
- Full payment creates entitlement
- No explicit rule for "if you pay 60% of the invoice, you get 60% of the sessions"

### 10.3 SD-026 Implication

Partial payment entitlement is NOT established by MAS business evidence. This is a governance decision that SD-026 must address.

**The governance question is:** Does partial payment create:
- (a) Proportional entitlement (pay 60% → get 60% of sessions)?
- (b) Full entitlement (any payment → full sessions)?
- (c) No entitlement (must pay in full)?
- (d) Configurable per school?

This is OPEN and requires owner decision.

---

## 11. Discount — Analysis

### 11.1 The Business Scenario

A discount reduces the amount the guardian pays. The question is: does the discount affect entitlement?

### 11.2 What MAS Evidence Says

The MAS architecture mentions discounts (in the Finance module design), but does NOT explicitly address whether a discounted payment creates the same entitlement as a full payment.

### 11.3 Two Possible Models

| Model | Description | Implication |
|---|---|---|
| **Price-based** | Discount reduces the financial obligation; entitlement is based on the GROUP CONFIGURATION (session count), not the payment amount | Student pays less but gets full sessions |
| **Payment-based** | Discount reduces what is paid; entitlement is based on what is paid | Student pays less and gets fewer sessions |

### 11.4 What Must NOT Be Assumed

- Do NOT assume discounts reduce entitlement
- Do NOT assume discounts do NOT reduce entitlement
- This is a governance decision that SD-026 must address

---

## 12. Carry-Over — Analysis

### 12.1 The Business Evidence

| Rule | Status | Evidence |
|---|---|---|
| SD-022: Unused entitlement carries over | CONFIRMED | Owner states this |
| SD-023: Carry-over across periods | CONFIRMED | Owner states this; explicit example: 2 unused sessions carry from January to February |

### 12.2 What Carry-Over Reveals About SD-026

Carry-over is CRITICAL because it proves that entitlement is NOT purely payment-derived:

1. **Carry-over adds sessions WITHOUT new payment** — the student paid for January, used 6 of 8, and gets 2 extra in February without paying extra
2. **The entitlement balance in February = new period entitlement + carry-over** — this means the entitlement-creation rule for NEW entitlement must be SEPARATE from carry-over logic
3. **Carry-over is governed by Enrollment (ADR-046)** — not by Finance

### 12.3 The Session Ledger Model

The MAS discussions explicitly approve a Session Ledger model:

```
Session Wallet / Ledger:
  Date       | Operation              | +   | -   | Balance
  01/01      | January subscription   | 8   |     | 8
  05/01      | Attendance             |     | 1   | 7
  10/01      | Attendance             |     | 1   | 6
  15/01      | Excused absence        | 0   |     | 6
  20/01      | Attendance             |     | 1   | 5
  25/01      | Attendance             |     | 1   | 4
  28/01      | Attendance             |     | 1   | 3
  01/02      | February subscription  | 8   |     | 11
  01/02      | Carry-over             | 2   |     | 13
```

This model proves:
- Entitlement is a SESSION COUNT, not a monetary amount
- New entitlement (monthly subscription) and carry-over are SEPARATE ledger entries
- The entitlement-creation rule produces a session count for each period
- Group provides the session configuration input for the applicable period; Enrollment applies the entitlement-creation rule to determine the session count; the payment amount confirms the financial basis but does NOT mathematically derive the count

### 12.4 Carry-Over Conditions (from MAS discussions)

| Condition | Carry Over? |
|---|---|
| Student attended (PRESENT) | N/A — session consumed |
| Student absent WITHOUT excuse | NO — session consumed (SD-017 OPEN but MAS evidence says "unjustified absence reduces balance") |
| Student absent WITH excuse | YES — session preserved |
| Session cancelled by institution | YES — session preserved |
| Remaining sessions at period end | YES — per academic policy |

**Note:** The carry-over conditions for unjustified absence depend on SD-017, which remains OPEN. The MAS evidence suggests unjustified absence consumes entitlement, but this has NOT been formally ratified.

---

## 13. Group Change — Analysis

### 13.1 The Business Evidence

| Rule | Status | Evidence |
|---|---|---|
| SD-031: Group change transfers entitlement | CONFIRMED | Owner states this |
| SD-032: Group transfer preserves enrollment | CONFIRMED (RATIFIED — ADR-029) | ADR-029 |

### 13.2 What Group Change Reveals About SD-026

Group change is CRITICAL because it proves that entitlement is NOT tied to the group's pricing:

1. **Student transfers from A1 Morning (2500 DA, 8 sessions) to A1 Intensive (3500 DA, 12 sessions)**
2. **Remaining entitlement transfers as-is** — the student does NOT lose sessions or gain sessions
3. **The entitlement count is PRESERVED, not re-computed** based on the new group's pricing

### 13.3 Implication for SD-026

The entitlement-creation rule produces entitlement at the time of entitlement creation. Once created, the entitlement is a SESSION COUNT that is independent of the Group's pricing. Group change does NOT re-apply the entitlement-creation rule.

**This means:**
- Entitlement is a SESSION COUNT, not a monetary value
- Group change transfers the count as-is (SD-031)
- The entitlement-creation rule does NOT need to account for group change — that is handled separately by transfer logic
- The governed entitlement-creation rule must be applied according to the applicable financial basis and period/configuration rules, without creating duplicate entitlement truth

---

## 14. Subject Change — Analysis

### 14.1 The Business Evidence

| Rule | Status | Evidence |
|---|---|---|
| SD-033: Subject change transfers applicable entitlement | CONFIRMED | Owner states this |
| SD-034: Subject change may require price difference payment | CONFIRMED | Owner states this; exact mechanism is GOVERNANCE REQUIRED |
| SD-035: Subject change = new enrollment | CONFIRMED (IMPLEMENTED) | Current V1 behavior |

### 14.2 What Subject Change Reveals About SD-026

Subject change reveals that:
1. **Entitlement transfers to the new subject** — the entitlement-creation rule created entitlement for subject A; when the student moves to subject B, the remaining entitlement follows
2. **A price difference may be owed** — this is a FINANCE concern (SD-034), not an entitlement concern
3. **The entitlement-creation rule is NOT re-applied** — the existing entitlement count is transferred, not re-computed

### 14.3 Implication for SD-026

The entitlement-creation rule produces entitlement at the time of entitlement creation. Subject change transfers the existing entitlement count (SD-033). The price difference (if any) is a separate financial concern handled by Finance (SD-034 — GOVERNANCE REQUIRED).

---

## 15. Scenario Matrix

This matrix maps each business scenario to its SD-026 implications.

| # | Scenario | Payment | Sessions | Entitlement Rule Applied? | Entitlement | Classification |
|---|---|---|---|---|---|---|
| S1 | Standard payment, standard period | Full monthly fee | Group's configured session count | YES — entitlement-creation rule applied using Group config input | N sessions | CONFIRMED BUSINESS TRUTH |
| S2 | Standard payment, reduced period | Full monthly fee | Reduced session count (e.g., August) | YES — entitlement-creation rule applied using Group config input for that period | M sessions (M < N) | CONFIRMED BUSINESS TRUTH (SD-024) |
| S3 | Prepayment for 2 periods | 2 × monthly fee | CANDIDATE: per-period Group config | CANDIDATE — exact entitlement count NOT DECIDED | NOT DECIDED | NOT DECIDED — GOVERNANCE REQUIRED |
| S4 | Partial payment | Less than full fee | UNKNOWN | NOT DECIDED — SD-026 must decide | NOT DECIDED | NOT DECIDED — GOVERNANCE REQUIRED |
| S5 | Discounted payment | Reduced fee | UNKNOWN | NOT DECIDED — SD-026 must decide | NOT DECIDED | NOT DECIDED — GOVERNANCE REQUIRED |
| S6 | Carry-over | None (from prior period) | Unused from prior period | NO — carry-over is separate from entitlement-creation | +K sessions | CONFIRMED (SD-022, SD-023) |
| S7 | Group change | None | Transferred as-is | NO — transfer, not re-creation | Same count | CONFIRMED (SD-031) |
| S8 | Subject change | Possible price difference | Transferred as-is | NO — transfer, not re-creation | Same count | CONFIRMED (SD-033) |
| S9 | Bonus sessions | None | Additional sessions added | NOT DECIDED — non-standard entitlement path | NOT DECIDED | NOT DECIDED — future governance |
| S10 | Manual adjustment | None | Adjustment | NOT DECIDED — non-standard entitlement path | NOT DECIDED | NOT DECIDED — future governance |
| S11 | Refund | Reverse payment | UNKNOWN | NOT DECIDED — refund effect on entitlement | NOT DECIDED | NOT DECIDED — GOVERNANCE REQUIRED |
| S12 | Multiple subjects | Per-subject payment | Per-subject session count | YES — entitlement-creation rule applied per subject enrollment | N per subject | CONFIRMED (SD-003, SD-004) |

### 15.1 Scenario Analysis Summary

| Category | Scenarios | SD-026 Status |
|---|---|---|
| **Standard cases** (payment → sessions) | S1, S2, S12 | Entitlement-creation rule applies; session count comes from Group configuration input |
| **Transfer cases** (no new entitlement creation) | S6, S7, S8 | Carry-over/transfer; entitlement-creation rule not re-applied |
| **Adjustment cases** (non-standard entitlement paths) | S9, S10 | Bonus/manual adjustment — NOT DECIDED; future governance |
| **Multi-period prepayment** | S3 | NOT DECIDED — exact entitlement count for multi-period prepayment requires governance decision |
| **Open cases** (SD-026 must decide) | S4, S5, S11 | Partial payment, discount, refund — governance decision required |

---

## 16. SD-026 Invariant Matrix

This matrix identifies what MUST be true regardless of which mapping model is adopted.

### 16.1 Invariants That MUST Hold

| ID | Invariant | Source | Status |
|---|---|---|---|
| INV-01 | A standard paid entitlement requires an authoritative financial basis from Finance (SD-012). Non-standard entitlement paths (bonus, trial, manual adjustment) are NOT governed by this invariant and require separate governance decisions. | CONFIRMED | MUST be preserved |
| INV-02 | Entitlement is a session count, not a monetary amount | MAS evidence (Session Wallet) | MUST be preserved |
| INV-03 | Entitlement is scoped to subject enrollment (SD-013, SD-014) | CONFIRMED | MUST be preserved |
| INV-04 | Entitlement creation requires an authoritative financial fact from Finance | ADR-046, ADR-035 | MUST be preserved |
| INV-05 | The entitlement-creation rule is owned and applied by Enrollment, not by Finance or Group | ADR-046 | MUST be preserved |
| INV-06 | The governed entitlement-creation rule must be applied according to the applicable financial basis and period/configuration rules, without creating duplicate entitlement truth | ADR-046 | MUST be preserved |
| INV-07 | Carry-over is SEPARATE from entitlement creation (SD-022, SD-023) | CONFIRMED | MUST be preserved |
| INV-08 | Group transfer preserves entitlement as-is (SD-031) | CONFIRMED | MUST be preserved |
| INV-09 | Subject transfer preserves entitlement as-is (SD-033) | CONFIRMED | MUST be preserved |
| INV-10 | Finance does NOT own entitlement count or the entitlement-creation rule | ADR-046, ADR-035 | MUST be preserved |
| INV-11 | Entitlement count may vary by Group configuration inputs and period (SD-024) | CONFIRMED | MUST be preserved |
| INV-12 | No duplicate source of truth for entitlement count | ADR-046 | MUST be preserved |

### 16.2 Invariants That May Be Introduced (Governance Decision)

| ID | Possible Invariant | Implication | Status |
|---|---|---|---|
| INV-P1 | Partial payment creates proportional entitlement | Requires payment-amount-to-session-count formula | OPEN — SD-026 must decide |
| INV-P2 | Discount does not reduce entitlement | Entitlement based on group config, not payment amount | OPEN — SD-026 must decide |
| INV-P3 | Refund reduces entitlement proportionally | Requires refund-to-entitlement-count mapping | OPEN — SD-026 must decide |
| INV-P4 | Minimum payment threshold for entitlement | Entitlement requires at least X% payment | OPEN — SD-026 must decide |

### 16.3 What Must NOT Be Invariants

| Anti-Invariant | Reason |
|---|---|
| "1750 DA always equals 8 lessons" | Business example, not universal formula; prices vary by Group |
| "Payment amount always equals session count" | Different Groups have different price/session ratios |
| "Entitlement is always 8 per period" | Session counts vary by Group and period (SD-024) |
| "Entitlement is always derived from payment amount" | Entitlement count uses Group configuration input, not payment amount as mathematical source |
| "Group owns the entitlement-creation rule" | Group provides configuration inputs; Enrollment owns and applies the rule (ADR-046) |

---

## 17. Candidate Governance Models

### 17.1 Model A: Fixed Price-Per-Session Formula

**Description:** Entitlement count = Payment amount ÷ Price per session

**Example:** 2500 DA ÷ 312.5 DA/session = 8 sessions

| Property | Assessment |
|---|---|
| Consistency with MAS evidence | PARTIAL — works for standard case, fails for variable periods and discounts |
| Consistency with ADR-044 | VIOLATES — ADR-044 says Group owns pricing; a universal formula overrides Group's pricing authority |
| Consistency with ADR-035 | VIOLATES — would require Finance to compute entitlement count (Finance owns monetary truth, not session counts) |
| Complexity | LOW — simple formula |
| Flexibility | LOW — cannot accommodate discounts, bonuses, carry-over |
| **Verdict** | **REJECTED** — violates ADR-044 and ADR-035 boundaries |

### 17.2 Model B: Group Configuration Inputs + Enrollment-Owned Rule

**Description:** Each Group provides operational configuration inputs (session count, operational price). Finance establishes the authoritative financial fact. Enrollment owns and applies the entitlement-creation rule, using the applicable Group configuration inputs and the financial fact.

**Example:** Group A1 Morning provides configuration inputs: session count = 8, operational price = 2500 DA. When Finance confirms a valid payment, Enrollment applies the entitlement-creation rule to create 8 sessions of entitlement.

| Property | Assessment |
|---|---|
| Consistency with MAS evidence | HIGH — matches the MAS model where different Groups provide different session/price configurations |
| Consistency with ADR-044 | SUPPORTS — Group provides operational pricing/configuration inputs |
| Consistency with ADR-046 | SUPPORTS — Enrollment owns and applies the entitlement-creation rule |
| Consistency with ADR-035 | SUPPORTS — Finance provides the financial fact; Finance does NOT compute entitlement count |
| Complexity | MEDIUM — requires Group configuration inputs |
| Flexibility | HIGH — each Group can configure independently |
| **Verdict** | **RECOMMENDED** — consistent with all ratified decisions |

### 17.3 Model C: School-Wide Configuration

**Description:** The school configures a global payment-to-session mapping that applies to all groups.

**Example:** School sets "100 DA = 1 session" as a global rule

| Property | Assessment |
|---|---|
| Consistency with MAS evidence | LOW — MAS has different prices per group, not a global rate |
| Consistency with ADR-044 | VIOLATES — overrides Group's pricing authority with a school-wide rule |
| Consistency with ADR-035 | NEUTRAL — Finance provides fact, school config determines mapping |
| Complexity | LOW — one global configuration |
| Flexibility | LOW — cannot accommodate group-specific pricing |
| **Verdict** | **REJECTED** — inconsistent with ADR-044 and MAS evidence |

### 17.4 Model D: Finance-Determined Mapping

**Description:** Finance determines the entitlement count when recording payment.

**Example:** Finance records payment of 2500 DA and sets entitlement = 8 sessions

| Property | Assessment |
|---|---|
| Consistency with MAS evidence | PARTIAL — Finance knows payment but should not own session counts |
| Consistency with ADR-044 | VIOLATES — Finance would need to know Group's session configuration |
| Consistency with ADR-035 | VIOLATES — Finance owns monetary truth, not session counts; this would make Finance co-owner of entitlement |
| Complexity | LOW — Finance already has payment context |
| Flexibility | MEDIUM — Finance could be configured per group |
| Verdict | **REJECTED** — violates ADR-035 and ADR-046 ownership boundaries |

### 17.5 Model E: No Explicit Mapping (Delegate to Integration)

**Description:** Do not define a governance rule; let the integration contract determine the mapping.

**Example:** The integration between Finance and Enrollment handles the conversion

| Property | Assessment |
|---|---|
| Consistency with MAS evidence | NEUTRAL — defers the question |
| Consistency with ADR-046 | PROBLEMATIC — Enrollment owns entitlement but cannot create it without a rule |
| Consistency with ADR-035 | NEUTRAL — Finance provides fact, integration handles rest |
| Complexity | LOW — defers complexity to integration |
| Flexibility | UNKNOWN — depends on integration design |
| Verdict | **REJECTED** — the mapping rule is a business governance question, not a technical integration question |

### 17.6 Model F: Hybrid — Group Configuration + School Policy Override

**Description:** Each Group configures its own mapping, but the school can set policies (e.g., "discounts do not reduce entitlement", "partial payment creates proportional entitlement") that apply globally.

**Example:**
- Group A1 Morning: 2500 DA → 8 sessions
- Group A1 Intensive: 3500 DA → 12 sessions
- School policy: "Discounts do not affect entitlement count"
- School policy: "Partial payment creates proportional entitlement"

| Property | Assessment |
|---|---|
| Consistency with MAS evidence | HIGH — matches MAS model with configurable policies |
| Consistency with ADR-044 | SUPPORTS — Group owns session/price configuration |
| Consistency with ADR-035 | SUPPORTS — Finance provides financial fact; Enrollment applies Group config + school policy |
| Complexity | HIGH — two layers of configuration |
| Flexibility | HIGHEST — accommodates all scenarios |
| Verdict | **VIABLE** — most flexible but most complex; requires careful governance |

---

## 18. Recommendation

### 18.1 Recommended Model

**Model B: Group Configuration Inputs + Enrollment-Owned Entitlement Rule** — with the option to evolve toward Model F (Hybrid) in a future governance gate.

### 18.2 Rationale

| Factor | Assessment |
|---|---|
| **Consistency with MAS evidence** | The MAS model explicitly evolved from "Course defines sessions + price" to "Class (Group) defines sessions + price independently." Model B directly reflects this: Group provides configuration inputs; Enrollment owns the rule. |
| **Consistency with ADR-044** | ADR-044 (RATIFIED) establishes that Group owns operational pricing/configuration. Model B has Group providing session and price configuration inputs — preserving Group's boundary. |
| **Consistency with ADR-046** | ADR-046 (RATIFIED) establishes that Enrollment owns entitlement. Model B has Enrollment owning and applying the entitlement-creation rule — preserving Enrollment's ownership. |
| **Consistency with ADR-035** | ADR-035 (FROZEN) establishes that Finance owns monetary truth. Model B has Finance provide the financial fact; Finance does NOT compute entitlement count. |
| **Simplicity** | Model B is the simplest model that satisfies all governance constraints. |
| **Governability** | Each Group's configuration is independently configurable; the school can set different configurations for different Groups. |

### 18.3 What Model B Means

1. **Each Group provides configuration inputs:** session count + operational price for the applicable offering/period
2. **Finance establishes the authoritative financial fact:** payment exists, payment amount, payment → enrollment association
3. **Enrollment reads the Group's configuration inputs:** "this Group's applicable session count is 8"
4. **Enrollment owns and applies the entitlement-creation rule:** creates entitlement based on the financial fact and the Group's session configuration input
5. **The entitlement count uses the Group's session configuration as input** — NOT derived mathematically from the payment amount
6. **Carry-over, bonus, manual adjustment, and transfer are SEPARATE operations** that do not re-apply the entitlement-creation rule

### 18.4 What Model B Does NOT Decide

- Whether partial payment creates proportional entitlement (OPEN)
- Whether discounts reduce entitlement (OPEN)
- Whether refund reduces entitlement (OPEN)
- The exact carry-over limits and policies (governed by school policy, not SD-026)
- Whether unjustified absence consumes entitlement (SD-017 — OPEN)

---

## 19. Open Questions

The following questions remain OPEN and require future governance decisions. They are explicitly NOT resolved by this analysis.

| # | Question | Dependency | Status |
|---|---|---|---|
| Q1 | Does partial payment create proportional entitlement? | SD-026 governance decision | OPEN |
| Q2 | Does a discount reduce entitlement? | SD-026 governance decision | OPEN |
| Q3 | Does a refund reduce entitlement? | SD-026 governance decision + ADR-040 | OPEN |
| Q4 | What is the maximum carry-over limit? | School policy configuration | OPEN |
| Q5 | Does unjustified absence consume entitlement? | SD-017 | OPEN |
| Q6 | What happens when entitlement balance is zero and student attends? | SD-017 + SD-028 | OPEN |
| Q7 | Can a school set a minimum payment threshold for entitlement? | School policy configuration | OPEN |
| Q8 | How does the entitlement-creation rule interact with Billing Account (SD-038)? | SD-038 DEFERRED | DEFERRED |
| Q9 | How does the entitlement-creation rule interact with Payment Allocation (SD-040)? | SD-040 DEFERRED | DEFERRED |
| Q10 | How does the entitlement-creation rule interact with GD-1 (billing cadence)? | GD-1 UNRESOLVED | UNRESOLVED |

---

## 20. Dependencies

### 20.1 Upstream Dependencies (Must Be Resolved Before SD-026 Can Be Fully Implemented)

| Dependency | Status | Impact on SD-026 |
|---|---|---|
| ADR-046 — Enrollment owns entitlement | RATIFIED | SD-026 operates within this boundary |
| ADR-035 — Finance owns monetary truth | FROZEN | SD-026 does not modify Finance's boundary |
| ADR-044 — Group owns operational pricing | RATIFIED | SD-026's Model B depends on Group owning the session/price configuration |

### 20.2 Downstream Dependencies (SD-026 Must Be Resolved Before These Can Proceed)

| Dependency | Status | Impact |
|---|---|---|
| Integration Contract (Finance → Enrollment) | NOT YET DECIDED | The integration contract must propagate the financial fact; SD-026 determines what Enrollment does with it |
| Entitlement Creation Implementation | NOT YET DECIDED | Cannot implement entitlement creation without SD-026 entitlement-creation rule |
| Carry-Over Implementation | NOT YET DECIDED | Cannot implement carry-over without understanding the base entitlement model |
| Session Wallet Implementation | NOT YET DECIDED | Cannot implement the Session Wallet without SD-026 |

### 20.3 Lateral Dependencies (SD-026 Interacts With)

| Dependency | Status | Impact |
|---|---|---|
| SD-017 — Unjustified absence behavior | OPEN | Determines whether unjustified absence consumes entitlement |
| SD-025 — Variable-session period charging | OPEN | Determines how variable periods affect Group configuration inputs |
| SD-034 — Subject change price difference | GOVERNANCE REQUIRED | Determines financial handling of subject changes |
| GD-1 — Billing cadence | UNRESOLVED | Determines period boundaries for entitlement creation |

---

## 21. Proposed Governance Rule

### 21.1 Proposed SD-026 Rule

**SD-026: Fee → Entitlement Mapping**

**Rule:** Group provides operational configuration inputs, including the applicable session configuration for the relevant offering/period. Finance establishes the authoritative financial basis/fact. Enrollment owns the entitlement-creation rule and applies that rule using the applicable governed configuration inputs and financial facts. The payment amount is not itself the mathematical source of the entitlement session count.

**Business Truth:** PROPOSED — based on MAS evidence and governance analysis.

**Formal Governance:** PENDING RATIFICATION — requires Architecture Board approval.

### 21.2 What This Rule Establishes

| Aspect | Established |
|---|---|
| Configuration input source | Group provides session configuration inputs for the applicable offering/period |
| Financial fact source | Finance establishes the authoritative financial basis |
| Entitlement rule owner | Enrollment owns and applies the entitlement-creation rule |
| Trigger for entitlement creation | Authoritative financial fact from Finance (SD-012) |
| Financial basis | Payment amount confirms financial obligation is met; does NOT mathematically derive session count |
| Mathematical relationship | There is NO universal mathematical formula between payment amount and entitlement count |
| Conceptual boundary | Group provides inputs; Finance provides financial facts; Enrollment owns/applies the rule |

### 21.3 What This Rule Does NOT Establish

| Aspect | Status |
|---|---|
| Partial payment behavior | OPEN |
| Discount behavior | OPEN |
| Refund behavior on entitlement | OPEN |
| Unjustified absence behavior | SD-017 OPEN |
| Carry-over limits | School policy configuration |
| Minimum payment threshold | OPEN |
| Billing period mechanics | GD-1 UNRESOLVED |

### 21.4 The Rule Conceptually (Governance-Level — NOT Implementation)

The entitlement-creation rule operates as follows:

**Inputs:**
- Financial fact from Finance: payment exists, payment amount, enrollment association (ADR-035)
- Group configuration inputs: applicable session count for the relevant offering/period (ADR-044)
- Subject enrollment: the enrollment for which entitlement is created (ADR-029)

**Rule:**
1. Validate that an authoritative financial fact exists from Finance. If no financial fact exists, entitlement is not created for standard paid entitlement (SD-012). Non-standard entitlement paths (bonus, trial, manual) are NOT governed by this rule.
2. Read the Group's applicable session configuration input for the relevant period.
3. Create entitlement with the session count derived from the Group's configuration input. The payment amount confirms the financial basis; it does NOT mathematically derive the session count.
4. Record the entitlement credit in the Session Ledger.

**Outputs:**
- Entitlement session count for the subject enrollment for the applicable period
- Session Ledger credit entry

**What this does NOT define:**
- Transaction mechanism, idempotency, event handling, retry strategy, database constraints (these belong to integration/application governance)
- Partial payment behavior (OPEN)
- Discount behavior (OPEN)
- Refund behavior (OPEN)
- Bonus/manual entitlement paths (NOT DECIDED)

---

## 22. Board Decision Required

The following decisions are required from the Architecture Board to formally resolve SD-026.

### 22.1 Decision SD-026-A: Source of Configuration Input for Entitlement Count

**Question:** What is the authoritative source of the session configuration input used by the entitlement-creation rule?

| Option | Description | Governance Implication |
|---|---|---|
| **A1** | Group provides session configuration input; Enrollment owns and applies the entitlement-creation rule | Supports ADR-044 (Group provides inputs) and ADR-046 (Enrollment owns rule); consistent with MAS evidence |
| **A2** | School-wide configuration provides session input; Enrollment owns and applies the rule | Overrides Group's per-group configuration; less flexible |
| **A3** | Payment amount ÷ configured rate | Makes Finance co-owner of entitlement count; violates ADR-035 and ADR-046 boundaries |

**Recommendation:** A1

### 22.2 Decision SD-026-B: Mathematical Relationship

**Question:** Is there a mathematical formula that converts payment amount to entitlement count?

| Option | Description | Governance Implication |
|---|---|---|
| **B1** | No universal formula — entitlement count comes from Group configuration | Consistent with MAS evidence (different groups, different prices/sessions) |
| **B2** | Fixed formula (amount ÷ rate = sessions) | Violates ADR-044; requires universal rate |
| **B3** | Configurable formula per Group | Complex but flexible |

**Recommendation:** B1

### 22.3 Decision SD-026-C: Role of Payment Amount

**Question:** What role does the payment amount play in the entitlement-creation rule?

| Option | Description | Governance Implication |
|---|---|---|
| **C1** | Payment amount confirms financial basis for standard full payment; entitlement session count comes from Group configuration input. Does NOT decide partial payment, discount, or refund behavior (those remain OPEN). | Clean separation: Finance provides financial fact, Group provides configuration input, Enrollment owns the rule |
| **C2** | Payment amount determines entitlement count | Makes payment amount the source of truth for sessions — violates separation of concerns |
| **C3** | Payment amount sets upper bound on entitlement | Complex; requires entitlement cap logic; not supported by MAS evidence |

**Recommendation:** C1

**Note:** Option C1 is deliberately scoped to standard full-payment entitlement creation. Partial payment, discount, and refund behaviors are NOT decided by this option and remain OPEN/DEFERRED.

### 22.4 Decision SD-026-D: Deferred Items

**Question:** Which sub-questions of SD-026 are deferred to future governance gates?

| Item | Recommended Disposition |
|---|---|
| Partial payment → entitlement | DEFER to V1.1 governance gate |
| Discount → entitlement | DEFER to V1.1 governance gate |
| Refund → entitlement | DEFER to V1.1 governance gate (after ADR-040 refund semantics are clear) |
| Unjustified absence → entitlement | DEFER to SD-017 governance gate |
| Carry-over limits | DEFER to school policy configuration governance |

---

## 23. Explicit Non-Decisions

This document explicitly DOES NOT decide the following. Each is called out to prevent accidental resolution.

| # | Non-Decision | Status | Reason |
|---|---|---|---|
| ND-1 | 1750 DA = 8 lessons as a universal formula | NOT DECIDED — and MUST NOT be decided | Business example, not governance rule; prices vary by group |
| ND-2 | Any fixed payment-to-lesson ratio | NOT DECIDED | No universal formula exists; entitlement count uses Group configuration input |
| ND-3 | Partial payment → proportional entitlement | NOT DECIDED | OPEN; no MAS evidence; requires owner decision |
| ND-4 | Discount → entitlement reduction | NOT DECIDED | OPEN; no MAS evidence; requires owner decision |
| ND-5 | Refund → entitlement reduction | NOT DECIDED | OPEN; interacts with ADR-040; requires separate governance |
| ND-6 | Unjustified absence → entitlement behavior | NOT DECIDED | SD-017 OPEN |
| ND-7 | Maximum carry-over limit | NOT DECIDED | School policy configuration |
| ND-8 | Minimum payment threshold for entitlement | NOT DECIDED | OPEN; requires owner decision |
| ND-9 | GD-1 billing cadence mechanics | NOT DECIDED | GD-1 UNRESOLVED |
| ND-10 | Billing Account interaction with entitlement | NOT DECIDED | SD-038 DEFERRED |
| ND-11 | Payment Allocation interaction with entitlement | NOT DECIDED | SD-040 DEFERRED |
| ND-12 | SD-034 subject-change price difference mechanism | NOT DECIDED | GOVERNANCE REQUIRED — separate governance track |
| ND-13 | Integration mechanism (events, commands, APIs, payloads) | NOT DECIDED | Integration contract is a DOWNSTREAM decision |
| ND-14 | Entitlement expiration or validity period | NOT DECIDED | No MAS evidence for entitlement expiration |
| ND-15 | Entitlement can be negative | NOT DECIDED | OPEN; MAS discusses "allow negative balance" as a configurable option |
| ND-16 | Entitlement for a period with zero sessions | NOT DECIDED | Edge case; no MAS evidence |
| ND-17 | Entitlement when student is newly enrolled mid-period | NOT DECIDED | OPEN; no MAS evidence for mid-period enrollment entitlement |
| ND-18 | Entitlement when enrollment is cancelled mid-period | NOT DECIDED | OPEN; interacts with withdrawal logic |
| ND-19 | Entitlement when Group configuration changes mid-period | NOT DECIDED | OPEN; no MAS evidence |
| ND-20 | Entitlement when student transfers groups mid-period | NOT DECIDED | SD-031 covers transfer; mid-period timing is OPEN |
| ND-21 | Entitlement when payment is reversed | NOT DECIDED | OUT OF SCOPE — reversal semantics deferred |
| ND-22 | Entitlement when invoice is cancelled | NOT DECIDED | OPEN; no MAS evidence |
| ND-23 | Entitlement for trial periods or free lessons | NOT DECIDED | MAS mentions "free sessions" but no governance rule |
| ND-24 | Entitlement for multiple subjects from single payment | NOT DECIDED | SD-010 DEFERRED; interaction with Billing Account |
| ND-25 | Entitlement computation responsibility (which BC computes the count) | DECIDED — Enrollment (ADR-046) | NOT a non-decision; resolved by ADR-046 |

---

## 24. Next Governance Gate

### 24.1 What This Document Accomplishes

| Accomplishment | Status |
|---|---|
| Separates Price, Financial Obligation, Payment, and Entitlement as distinct concepts | COMPLETE |
| Separates Configuration Input (Group), Financial Fact (Finance), Entitlement Rule (Enrollment) | COMPLETE |
| Establishes that entitlement count uses Group configuration input, not payment amount as mathematical source | PROPOSED |
| Establishes that there is NO universal mathematical formula for payment → sessions | ANALYZED |
| Analyzes all 12 business scenarios against SD-026 | COMPLETE |
| Establishes 12 invariants that MUST hold | COMPLETE |
| Evaluates 6 candidate governance models | COMPLETE |
| Recommends Model B (Group Configuration Inputs + Enrollment-Owned Rule) | RECOMMENDED |
| Identifies 10 open questions | DOCUMENTED |
| Identifies 25 explicit non-decisions | DOCUMENTED |
| Proposes governance rule for Board approval | PROPOSED |

### 24.2 What Must Happen Next

| Step | Action | Owner |
|---|---|---|
| 1 | Architecture Board reviews this analysis | Architecture Board |
| 2 | Board decides SD-026-A (source of entitlement count) | Architecture Board |
| 3 | Board decides SD-026-B (mathematical relationship) | Architecture Board |
| 4 | Board decides SD-026-C (role of payment amount) | Architecture Board |
| 5 | Board decides SD-026-D (deferred items) | Architecture Board |
| 6 | SD-026 rule is ratified (or revised based on Board feedback) | Governance |
| 7 | Integration Contract (Finance → Enrollment) can proceed | Architecture |
| 8 | Entitlement creation implementation can proceed | Engineering |

### 24.3 What This Document Unblocks

If the Board approves the proposed governance rule:

| Unblocked Item | Depends On |
|---|---|
| Integration Contract (Finance → Enrollment) | SD-026 ratification + Board Decision Proposal approval |
| Entitlement Creation implementation | SD-026 ratification + Integration Contract |
| Session Wallet implementation | SD-026 ratification + Entitlement Creation |
| Carry-Over implementation | SD-026 ratification + Entitlement Creation |
| Group configuration (sessions per period) | SD-026 ratification |

### 24.4 What Remains Blocked

| Blocked Item | Blocking Dependency |
|---|---|
| Partial payment entitlement | SD-026 sub-decision (DEFERRED) |
| Discount entitlement | SD-026 sub-decision (DEFERRED) |
| Refund entitlement effect | SD-026 sub-decision (DEFERRED) + ADR-040 semantics |
| Unjustified absence behavior | SD-017 (OPEN) |
| Billing Account interaction | SD-038 (DEFERRED) |
| Payment Allocation interaction | SD-040 (DEFERRED) |
| Subject change price difference | SD-034 (GOVERNANCE REQUIRED) |
| GD-1 billing cadence | GD-1 (UNRESOLVED) |

---

## Final Verdict

```
╔══════════════════════════════════════════════════════════════════════════╗
║                                                                        ║
║   PASS — BOARD-READY AFTER HARDENING                                   ║
║                                                                        ║
║   SD-026 (Fee → Lesson Entitlement Mapping) has been analyzed          ║
║   and hardened for internal consistency.                               ║
║                                                                        ║
║   Key findings:                                                        ║
║   • 1750 DA = 8 lessons is a BUSINESS EXAMPLE, not a formula           ║
║   • Group provides configuration inputs (session count, price)         ║
║   • Finance establishes the authoritative financial fact               ║
║   • Enrollment owns and applies the entitlement-creation rule          ║
║   • No universal payment-to-session formula exists                      ║
║   • Payment amount confirms financial basis, does NOT derive count     ║
║   • 12 invariants established; 6 models evaluated                     ║
║   • 10 open questions documented; 25 non-decisions listed              ║
║   • Recommended Model B (Group Config Inputs + Enrollment Rule)        ║
║                                                                        ║
║   Status: BOARD-READY ANALYSIS — PENDING GOVERNANCE DECISION           ║
║   Next: Architecture Board review and SD-026 ratification              ║
║                                                                        ║
╚══════════════════════════════════════════════════════════════════════════╝
```

---

## 25. Governance Hardening Audit

### 25.1 Mandatory Corrections Applied

| Issue | Problem Found | Correction Applied |
|---|---|---|
| **ISSUE 1 — Prepayment / S3** | Scenario S3 presented "2 × group's configured session count" and "2N sessions" as established; prepayment interpretations table had "MOST CONSISTENT" verdict | S3 marked as NOT DECIDED / GOVERNANCE REQUIRED; prepayment interpretations reclassified as CANDIDATE; S3 moved to separate category in scenario summary |
| **ISSUE 2 — INV-01** | "Payment creates entitlement — entitlement does NOT exist without payment" was over-absolute; did not account for bonus, trial, manual adjustment | Hardened to: "A standard paid entitlement requires an authoritative financial basis from Finance. Non-standard entitlement paths (bonus, trial, manual adjustment) are NOT governed by this invariant." |
| **ISSUE 3 — INV-06** | "Entitlement creation is applied ONCE at payment time" was implementation-prescriptive | Replaced with: "The governed entitlement-creation rule must be applied according to the applicable financial basis and period/configuration rules, without creating duplicate entitlement truth." |
| **ISSUE 4 — Financial Obligation = Price** | "The financial obligation amount IS the price (or a configured portion of it)" was too strong | Corrected to: "Group provides operational pricing/configuration inputs; Finance determines the financial obligation using those inputs plus any applicable governed financial adjustments." |

### 25.2 Contradictions Found and Resolved

| Contradiction | Location | Resolution |
|---|---|---|
| S3 presented 2N sessions as established while section 9.3 said prepayment must NOT be assumed | Scenario Matrix vs. Section 9.3 | S3 reclassified as NOT DECIDED; section 9.2 reclassified interpretations as CANDIDATE |
| "Payment creates entitlement" (absolute) vs. bonus/manual/trial paths | INV-01 vs. Sections 15 (S9, S10) and ND-23 | INV-01 hardened to cover "standard paid entitlement"; non-standard paths explicitly excluded |
| "Group's session configuration is the source of the entitlement count" vs. ADR-046 (Enrollment owns entitlement) | Multiple locations | Replaced with "Group provides configuration inputs; Enrollment owns and applies the rule" throughout |
| "Financial obligation amount IS the price" vs. Finance's independent obligation-determination authority | Section 4.2 | Corrected to acknowledge Finance determines obligation using Group inputs plus governed financial rules |
| "Payment-to-session mapping IS an operational pricing concept" (implies Group owns the rule) | Section 18.2 | Corrected to "Group provides operational pricing/configuration inputs" |

### 25.3 Items Intentionally Left OPEN

| Item | Status |
|---|---|
| SD-026 — Fee → Entitlement Mapping (overall) | OPEN — PENDING GOVERNANCE DECISION |
| SD-017 — Unjustified ABSENT behavior | OPEN |
| SD-025 — Variable-session period charging | OPEN |
| SD-034 — Subject-change price difference | GOVERNANCE REQUIRED |
| Partial payment → entitlement behavior | OPEN (Q1) |
| Discount → entitlement behavior | OPEN (Q2) |
| Refund → entitlement behavior | OPEN (Q3) |
| Maximum carry-over limit | OPEN (Q4) |
| Minimum payment threshold for entitlement | OPEN (Q7) |
| Prepayment entitlement count for multi-period | NOT DECIDED — GOVERNANCE REQUIRED |
| Bonus entitlement paths | NOT DECIDED — future governance |
| Manual adjustment entitlement paths | NOT DECIDED — future governance |
| Free/trial entitlement paths | NOT DECIDED — future governance |
| GD-1 — Billing cadence / period mechanics | UNRESOLVED |
| Billing Account interaction | DEFERRED (SD-038) |
| Payment Allocation interaction | DEFERRED (SD-040) |

### 25.4 Items Intentionally Left DEFERRED

| Item | Disposition |
|---|---|
| Partial payment entitlement | DEFER to V1.1 governance gate |
| Discount entitlement | DEFER to V1.1 governance gate |
| Refund entitlement effect | DEFER to V1.1 governance gate |
| Carry-over limits | DEFER to school policy configuration governance |
| Billing Account (SD-038) | DEFERRED |
| Payment Allocation (SD-040) | DEFERRED |
| Non-standard entitlement paths (bonus, trial, manual) | DEFER to future governance |

### 25.5 Confirmation: No Implementation Decision Was Introduced

| Check | Confirmed |
|---|---|
| No new ADR created | ✓ |
| No code modified | ✓ |
| No implementation authorized | ✓ |
| No API/event/schema defined | ✓ |
| No database structure defined | ✓ |
| No transaction choreography defined | ✓ |
| No synchronous/asynchronous behavior defined | ✓ |
| No message broker or outbox/inbox pattern defined | ✓ |
| No retry strategy defined | ✓ |

### 25.6 Confirmation: Model B Remains a Recommendation

Model B (Group Configuration Inputs + Enrollment-Owned Entitlement Rule) is a RECOMMENDED candidate governance model. It is NOT a ratified business rule. Ratification requires Architecture Board approval of SD-026-A through SD-026-D.

### 25.7 Confirmation: Conceptual Boundary Is Precise

| Boundary | Role |
|---|---|
| **Group** | Provides configuration inputs: applicable session count, operational price for the relevant offering/period |
| **Finance** | Establishes authoritative financial facts: financial obligation, payment existence, payment amount |
| **Enrollment** | Owns and applies the governed entitlement-creation rule using Group configuration inputs and Finance financial facts |
| **Attendance** | Owns attendance records and attendance status |

Group provides inputs. Finance establishes financial facts. Enrollment owns/applies the entitlement rule. No boundary is violated.
