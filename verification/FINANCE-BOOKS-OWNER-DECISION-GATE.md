# Finance + Books Owner Decision Gate

**Date:** 2026-09-13
**Branch:** `feat/frontend-ux-01`
**Scope:** Read-only governance/product decision audit

---

## 1. FIN-01 Closure Confirmation

FIN-01 is confirmed **CLOSED — READY FOR REVIEW**.

Verified:
- Enrollment → Contract → Invoice → Payment → Receipt flow is operational
- 18/18 frontend F5 handoff tests pass
- 188/188 backend finance tests pass
- Typecheck clean
- No code was written in FIN-01 (verification only)

---

## 2. Current Finance Capability

**Finance V1 = Accounts Receivable (AR)**

| Entity | Status | Key Fields |
|---|---|---|
| FinancialContract | ✅ OPERATIONAL | `enrollment_id` (mandatory FK anchor), base/discount/fee amounts |
| Invoice | ✅ OPERATIONAL | `contract_id` (FK), amount, balance, status |
| Payment | ✅ OPERATIONAL | `invoice_id` (FK), amount, method, reference |
| Refund | ✅ OPERATIONAL | `contract_id`, `invoice_id`, amount, reason, idempotency key |

**Finance owns:** contracts, invoices, payments, refunds
**Finance does NOT own:** student, enrollment, teaching, books, workflow state
**Finance is anchored to:** enrollment (mandatory), NOT to student

**Finance bridge to Books:** NONE. Zero references to "book" in any finance entity, schema, handler, or API endpoint.

---

## 3. Current Books Capability

**Books = Academic Configuration Catalog (versioned)**

### 3.1 Entity Inventory

| Entity | Purpose | Key Fields |
|---|---|---|
| BookSourceBook | Publisher source material | `title`, `publisher_ref`, `resource_type`, `cefr` |
| BookProduct | Operational book product (versioned) | `level_id`, `source_book_id`, `name`, `code`, `effective_from`, `status` |
| BookPackage | Package of products (versioned) | `level_id`, `name`, `code`, `description`, `effective_from`, `items` |
| BookPackageItem | Membership (package → product) | `package_version_id`, `product_entity_id`, `product_version_id` |

### 3.2 Absent Fields (critical)

| Field | Present? | Evidence |
|---|---|---|
| **price** | ❌ ABSENT | Zero fields in entities, schemas, API, or UI |
| **cost** | ❌ ABSENT | Zero fields anywhere |
| **quantity** | ❌ ABSENT | BookPackageItem has no quantity column (Q-B4 OPEN) |
| **stock/inventory** | ❌ ABSENT | Zero fields anywhere |
| **sale** | ❌ ABSENT | Zero fields anywhere; API docstring: "no pricing, no sales, no inventory" |

### 3.3 API Surface (12 endpoints)

| Scope | Endpoints | Permissions |
|---|---|---|
| Source Books | 5 (CRUD + activate/deactivate) | `books.view`, `books.manage` |
| Book Products | 5 (list, versions, create, successor, retire) | `books.view`, `books.manage` |
| Book Packages | 5 (list, versions, create, successor, retire) | `books.view`, `books.manage` |

### 3.4 Frontend UI (6 screens)

| Screen | Purpose |
|---|---|
| SourceBooksList | Dual-tab: Packages + Source Books |
| BookProductsList | Products for one Level |
| BookPackagesList | Packages for one Level |
| BookProductForm | Create/prepare successor product version |
| BookPackageForm | Create/prepare successor package version |
| AcademicCatalog | Subject → Program → Level → Package drilldown |

### 3.5 Academic Relationships

```
Program → Curriculum → Level → BookProduct (via level_id)
                          Level → BookPackage (via level_id)
                    BookProduct → BookSourceBook (via source_book_id)
                    BookPackage → BookProduct (via BookPackageItem, membership only)
```

Level is the pivot. No direct Program ↔ Book relationship.

---

## 4. Book Sale Gap Analysis

### A–J Answers (evidence-based, not inferred)

| Question | Answer | Evidence |
|---|---|---|
| **A.** Can operator record Student X purchased Book Y? | **NO** | No BookSale/BookOrder entity. No student_id on any book entity. |
| **B.** Can quantity be represented? | **NO** | Q-B4 OPEN. BookPackageItem has no quantity column. |
| **C.** Can sale price be represented? | **NO** | Zero price/cost fields in entire books domain. |
| **D.** Can inventory decrement be represented? | **NO** | Zero stock/inventory fields anywhere. |
| **E.** Can payment status be represented? | **NO** | No sale concept exists; no payment status field. |
| **F.** Can sale connect to existing Finance invoice? | **NO** | Finance has no book_id. Invoice has no line items. Contract is enrollment-anchored. |
| **G.** Can sale exist independently from Enrollment? | **N/A** | No sale concept exists. |
| **H.** Can student buy multiple books? | **N/A** | No sale concept exists. |
| **I.** Can same book be purchased by different students? | **N/A** | No sale concept exists. |
| **J.** Can book be sold without Program/Level? | **N/A** | No sale concept exists. |

**Verdict: Book Sales do not exist.** The books domain is purely catalog/configuration.

---

## 5. Finance Bridge Capability

### Model Assessment

| Model | Supported? | Evidence |
|---|---|---|
| **Model A:** BookSale → Invoice → Payment | **NO** | No BookSale entity. Invoice has no line items. Contract requires enrollment_id. |
| **Model B:** BookSale → Contract → Invoice → Payment | **NO** | No BookSale entity. Contract requires enrollment_id (mandatory FK). No book_id on contract. |
| **Model C:** BookSale → Payment directly | **NO** | No BookSale entity. No payment endpoint accepts book references. |
| **Model D:** BookSale = catalog only, no Finance | **YES — CURRENT STATE** | Books are catalog/config only. Finance is enrollment-anchored AR. No bridge exists. |

**Model D is the only model currently supported.** All other models require new architecture (new entities, new schemas, new endpoints, new permissions).

### Key Architectural Constraints

1. **Contract is enrollment-anchored:** `enrollment_id` is a mandatory FK on `FinancialContract`. A contract cannot exist without an enrollment.
2. **Invoice has no line items:** Invoice is a flat financial document (amount, balance). No product/service references.
3. **Finance permissions are enrollment-scoped:** `finance.contract_create` requires an enrollment. There is no `finance.book_sale_create` permission.
4. **Books have no price:** Without a price field, a book sale cannot generate an invoice amount.

---

## 6. NOT_DEFINED Owner Decisions

### Decisions That Genuinely Block Book Sales Implementation

| # | Decision | Options | Status |
|---|---|---|---|
| **1. Quantity/cardinality** | One BookProduct per sale? Quantity > 1? Package containing multiple books? | NOT_DEFINED — OWNER DECISION REQUIRED |
| **2. Pricing model** | Sale price on BookProduct? Captured at transaction time? Manual price? | NOT_DEFINED — OWNER DECISION REQUIRED |
| **3. Inventory tracking** | Stock tracking required in CURRENT PILOT? Decrement timing? | NOT_DEFINED — OWNER DECISION REQUIRED |
| **4. Finance bridge model** | Must every Book Sale create an invoice? Can it be cash-only? Can multiple sales be one invoice? | NOT_DEFINED — OWNER DECISION REQUIRED |
| **5. Student/Enrollment relation** | Required? Optional? Independent? | NOT_DEFINED — OWNER DECISION REQUIRED |
| **6. Subject/Program/Level requirement** | Must a book be tied to academic hierarchy? Or sold independently? | NOT_DEFINED — OWNER DECISION REQUIRED |

**None of these can be resolved by code inspection.** They require explicit owner decisions that affect:
- Schema design (new tables/columns)
- API contracts (new endpoints)
- UI flows (new screens/forms)
- Finance integration (new bridge entities)
- Permission model (new codes)

---

## 7. Recommended Next Slice

### **BOOKS GOVERNANCE DECISION REQUIRED**

**Rationale:**
- Book Sales cannot be implemented without resolving the 6 NOT_DEFINED decisions above
- Each decision affects schema, API, UI, and Finance integration
- No code changes can proceed until the owner specifies:
  - What a "sale" IS (entity shape)
  - What a sale COSTS (pricing model)
  - Whether inventory matters (stock tracking)
  - How sales connect to Finance (bridge model)
  - Who can buy (student/enrollment relation)
  - What academic context is required

**What the owner must decide:**
1. Is Book Sale a new entity or an extension of an existing one?
2. What is the minimum viable Book Sale for CURRENT PILOT?
3. Does Book Sale require Finance integration now, or can it be operational-only?
4. What is the pricing model (manual, per-book, per-package)?
5. Is inventory in scope for CURRENT PILOT?

**Why this slice and not another:**
- Books Catalog UX is already operational (6 screens, 12 endpoints)
- Finance V1 AR is complete and certified
- The gap is a **governance gap**, not an implementation gap
- Implementing without decisions would invent business rules (FORBIDDEN)

---

## 8. Explicit Out-of-Scope Items

| Item | Reason |
|---|---|
| Book Sale entity implementation | Requires owner decisions first |
| Pricing engine | NOT_DEFINED — not for CURRENT PILOT |
| Inventory/stock system | NOT_DEFINED — not for CURRENT PILOT |
| Finance bridge for books | NOT_DEFINED — requires architecture decision |
| Book Sale permissions | NOT_DEFINED — requires owner decision |
| Book Sale UI screens | NOT_DEFINED — requires entity/field decisions |
| Recurring billing for books | NOT_DEFINED — outside CURRENT PILOT |
| Sibling discounts for books | NOT_DEFINED — outside CURRENT PILOT |
| Book Sale receipts | NOT_DEFINED — requires ADR-045 Technical Design |

---

## 9. Evidence Paths

| Area | Files Examined |
|---|---|
| Books Domain | `backend/app/domains/program/entities/books.py`, `backend/app/schemas/book.py`, `backend/app/api/v1/books.py` |
| Books Frontend | `SourceBooksList.tsx`, `BookProductsList.tsx`, `BookPackagesList.tsx`, `BookProductForm.tsx`, `BookPackageForm.tsx`, `AcademicCatalog.tsx` |
| Finance Domain | `backend/app/domains/finance/entities/financial_contract.py`, `invoice.py`, `payment.py`, `refund.py` |
| Finance API | `backend/app/api/v1/finance.py`, `backend/app/application/finance/handlers.py` |
| Finance Frontend | `ContractForm.tsx`, `InvoiceDetail.tsx`, `ReceiptDetail.tsx`, `FinanceTab.tsx` |
| Governance | `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`, `ADR-035`, `ADR-040`, `FINANCE_RELEASE_CHECKLIST.md`, `FINANCE_V1_1_DISCOVERY_REPORT.md`, `EDUNOVA_V3_FINANCE_DEEP_PRODUCT_AUDIT.md` |

---

## 10. Final Verdict

**HOLD — OWNER DECISION REQUIRED**

The current state is clean:
- Finance V1 AR is operational and certified
- Books catalog/configuration is operational
- FIN-01 verified the Finance flow

But Book Sales cannot proceed because:
- 6 critical decisions are NOT_DEFINED
- No code can be written until the owner specifies what a "sale" is, what it costs, whether inventory matters, and how it connects to Finance
- Each decision affects schema, API, UI, and permissions

The next step is owner consultation to resolve these decisions, not further implementation.
