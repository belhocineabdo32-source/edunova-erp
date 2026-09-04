# EDUNOVA ADR-044 PHASE 2 BOOKS CONFIGURATION — TECHNICAL DESIGN (PROPOSAL ONLY)

**Status:** **PROPOSED — NOT RATIFIED** (documentation only; zero application changes)
**Date:** 2026-08-17 · **Baseline:** `62b70e6`
**Governance basis:** ADR-044 Phase 2 Books Configuration **RATIFIED** 2026-08-17 (`governance/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_RATIFICATION.md`), which ratified the proposal exactly as recorded.
**Reading rule:** items marked **[RATIFIED]** restate governance; items marked **[TD]** are Technical-Design decisions/mechanics chosen here (governance meaning unchanged); items marked **OPEN** remain open per governance and are NOT resolved here beyond proposing mechanics where explicitly permitted (Q-B1/Q-B4/Q-B6/Q-B7/Q-B8 mechanics only).

---

## A. Domain model

**Location:** `app/domains/program/` (Academic Configuration owns the catalog — **[RATIFIED Q-B9]**), as sibling aggregates to Curriculum/Scope, following the Phase-1 conventions (framework-independent entities, `AggregateRoot`, optimistic `version`).

### Entities

1. **BookSourceBook** — Publisher Source Book. **[RATIFIED concept; Q-B1 minimum identity]**
   - Fields: `id`, `tenant_id`, `title` (required, 1..200), `publisher_ref` (optional free text, ≤200), `is_active`, audit columns, `version`.
   - No other metadata (**[RATIFIED Q-B1]** — author/edition/year/language remain **OPEN**; no ISBN — **[RATIFIED Q-B2]**).
   - Invariants: non-empty title; deactivate allowed (soft retire); delete never (references preserved). **[TD]** identity facts (title/publisher_ref) are editable while nothing references the record; once referenced by any product, edits are allowed only as non-meaning-changing corrections — enforcement is a warning-level rule **[TD]**: referenced source books are editable, because product meaning is carried by the product version rows, not by source-book text.
2. **BookProduct** — School Operational Book Product. **[RATIFIED concept; Q5/Q-B3]**
   - Fields: `id` (**version id**), `entity_id` (stable logical id — see versioning), `tenant_id`, `level_id` (exactly ONE — **[RATIFIED Q5]**), `source_book_id` (exactly ONE), `name` (1..100), `code` (≤20), `display_order` (≥1), `scope_id` (optional → Phase-1 `scopes`), `effective_from` (date), `status` (`ACTIVE` | `RETIRED`), audit, `version`.
   - Invariants: belongs to exactly ONE Level; references exactly ONE Source Book; own operational naming (never publisher facts) — **[RATIFIED Q-B3]**.
3. **BookPackage** — commercial grouping of products for ONE Level. **[RATIFIED concept; Q6]**
   - Fields: `id` (version id), `entity_id`, `tenant_id`, `level_id` (exactly ONE — **[RATIFIED Q6]**), `name`, `code`, `description` (optional ≤255), `display_order`, `effective_from`, `status`, audit, `version`.
4. **BookPackageItem** — product membership within a package version. **[RATIFIED concept; Q-B4 membership-only]**
   - Fields: `id`, `tenant_id`, `package_version_id`, `product_entity_id`, `product_version_id` (the product version valid at composition time), audit.
   - **[TD — E]** smallest coherent representation: **no quantity column**; one membership row per (package version, product entity) — "each product at most once per package" (governance ratified membership-only; quantity **OPEN**). Adding quantity later = one nullable column + default 1; no restructuring.

### Value objects
`BookCode` (per-tenant, per-Level unique operational code — mirrors `CurriculumCode`/`ScopeCode`), `EffectiveFrom` (date, not past-dated at creation for new entities **[TD]** — see C), `SourceBookTitle` (non-empty ≤200).

### Relationships & ownership
- Source Book → 0..N Product versions (**one source book may map to multiple operational products — [RATIFIED Q5]**); the two concepts are NEVER collapsed (**[RATIFIED]**): product carries operational facts only.
- Product → exactly 1 Level (ownership column, NOT a link table). **[TD — F]** Because Q5/Q6 fix single-Level membership, "Level → Product assignment" and "Level → Package assignment" are realized as the `level_id` ownership column on the product/package version rows; a separate assignment/link table would permit multi-Level membership and contradict Q5/Q6. Changing a product's/package's Level is a substantive change → new version (C/D).
- Package version → 0..N membership items; each item's product must be valid for the SAME Level (**validation §K**).
- Ownership: Academic Configuration (Program chain) owns all four aggregates. Enrollment, Group, Finance, Document Engine consume nothing in Phase 2. **[RATIFIED Q-B9]**

---

## B. Database model

Four additive tables (mirroring Phase-1 column conventions — `school_id` + `tenant_id` carried for legacy-DB parity, String(36) ids, timezone-aware datetimes, optimistic `version`):

**`book_source_books`**
- `id` PK · `school_id` · `tenant_id` · `title String(200) NOT NULL` · `publisher_ref String(200) NULL` · `is_active Boolean NOT NULL` · audit (`created_at/by`, `updated_at/by`) · `version Integer NOT NULL`
- `UniqueConstraint('tenant_id','title','publisher_ref')` **[TD]** with `publisher_ref` normalized to `''` when absent so the unique key is deterministic across PostgreSQL/SQLite (NULLS-distinct behavior differs). Rationale: duplicate-prevention without inventing a stronger identity than Q-B1 ratified.
- Index: `(tenant_id, is_active)`.

**`book_products`** (one row = one product **version**)
- `id` PK (version id) · `entity_id String(36) NOT NULL` · `school_id` · `tenant_id` · `level_id String(36) NOT NULL` · `source_book_id String(36) NOT NULL` (FK → `book_source_books.id`) · `name String(100)` · `code String(20)` · `display_order Integer` · `scope_id String(36) NULL` · `effective_from Date NOT NULL` · `status String(20) NOT NULL` · audit · `version`
- Constraints: `UniqueConstraint('tenant_id','entity_id','effective_from')` (one version per entity per date) **[TD]**; **partial** unique index `(tenant_id, code) WHERE status='ACTIVE'` (operational code unique among ACTIVE versions per tenant) **[TD]**; indexes `(tenant_id, level_id, status)`, `(tenant_id, entity_id, effective_from)`, `(tenant_id, source_book_id)`.
- FK `source_book_id` is a hard FK; `level_id`/`scope_id` reference Phase-1 tables with tenant equality enforced at the application layer (the existing pattern — no composite cross-table FKs in this codebase).

**`book_packages`** (one row = one package **version**) — same shape minus source/scope: `id, entity_id, school_id, tenant_id, level_id, name String(100), code String(20), description String(255) NULL, display_order, effective_from Date, status, audit, version`; same unique/index pattern (`uq(tenant_id, entity_id, effective_from)`, partial `uq(tenant_id, code) WHERE status='ACTIVE'`, index `(tenant_id, level_id, status)`).

**`book_package_items`**
- `id` PK · `school_id` · `tenant_id` · `package_version_id String(36) NOT NULL` (FK → `book_packages.id`) · `product_entity_id String(36) NOT NULL` · `product_version_id String(36) NOT NULL` (composition-time product version) · audit
- `UniqueConstraint('tenant_id','package_version_id','product_entity_id')` — membership at most once **[TD — E]**
- Index `(tenant_id, product_entity_id)` (reverse lookup).

**Effective dating representation:** `effective_from DATE` + `status` on version rows (C). **Historical preservation strategy:** version rows are immutable once effective (D); package composition pins `product_version_id`. No BookSale tables — **non-goal (P)**.

---

## C. Effective dating — exact technical semantics **[TD mechanics for RATIFIED Q11/Q-B6]**

1. **`effective_from`**: a calendar date chosen explicitly by the user on every product/package version row. For a brand-new entity the first version's `effective_from` may be today or a future date (a future-only entity is not yet resolvable — see 3).
2. **Future-dated configuration:** any number of future versions may be prepared in advance (chained by increasing `effective_from` per entity). Future versions (effective_from > today) remain **editable** until their date arrives.
3. **Current configuration resolution:** for a given entity, the *current* version is the row with `status='ACTIVE'` and the greatest `effective_from ≤ today`. Exactly zero or one such row exists per entity at any instant (guaranteed by uq(tenant, entity, effective_from) + retirement rules). An entity whose earliest version is future-dated has **no current version** (it is "prepared").
4. **Overlapping periods:** two ACTIVE versions of the same entity with the same `effective_from` are structurally impossible (unique constraint). A new version's `effective_from` must be **greater** than the current version's `effective_from` (validation rejects backdating below the current cutover — it would reinterpret the present). Multiple future dates are allowed; resolution is deterministic (greatest ≤ today).
5. **Deactivation/retirement:** `status='RETIRED'` removes a version from resolution only. Retiring the current version makes the entity fall back to the previous still-ACTIVE version ≤ today (explicit user action — the system never retires on its own). Retiring a future version cancels the prepared change. Source books use boolean `is_active` (no versioning — identity facts only).
6. **No automatic replacement:** the system never creates, activates, or retires versions on its own; replacement timing is exactly the user-chosen `effective_from` (**[RATIFIED Q11]** — creation of a version never deactivates the current one).

---

## D. Historical preservation — exactly how later changes cannot reinterpret history **[TD mechanics for RATIFIED Q12/Q-B7]**

Three layers, kept distinct:

1. **Current configuration** = the resolved version set (C.3) — used for screens/lookups *now*; may change freely.
2. **Configuration assignment (version rows):** a version row whose `effective_from ≤ today` is **immutable** (no field edits; corrections = a new later version). This is the Phase-2 guarantee inside the catalog itself.
3. **Historical transaction/event context:** Phase 2 creates **no** transactions (no sales — non-goal P). When a future act adds consumers (sales, enrollment linkage, receipts), they **MUST reference the concrete version ids** (`product_version_id`, `package_version_id`) captured at event time — the schema already exposes exactly those ids, and package composition already pins `product_version_id`. Because versions are immutable and ids are stable, any later configuration change (new versions, retirements, Level reassignment via new version) can never alter what an event referred to. Resolution (C.3) is a *read-time* convenience for current display only and is never stored into historical records.

**No BookSale tables are designed** (explicitly out of scope).

---

## E. BookPackageItem — smallest coherent representation **[TD decision, not governance]**

- Membership row only: `(package_version_id, product_entity_id, product_version_id)`, unique per (package version, product entity) — **no quantity column** (governance quantity/cardinality **OPEN**).
- Composition is per **package version**: editing membership creates a NEW package version (existing versions keep their items — historical composition preserved).
- `product_version_id` pins the product version valid at composition time; display of a *current* package resolves current product versions, while any future historical consumer reads the pinned ids.
- Extensibility: a future quantity decision adds one column; nothing else changes. This choice is recorded as **[TD]**, explicitly not a new governance decision.

---

## F. Level assignments

- **Level → Product / Level → Package** are the `level_id` ownership columns on version rows (**[TD — F]**; single-Level membership is **[RATIFIED Q5/Q6]**, so no link tables).
- **Tenant scope:** every row carries `tenant_id` (+ legacy `school_id`); Level/Scope/source-book references are validated same-tenant at the application layer (existing pattern).
- **Uniqueness:** product/package operational `code` unique per tenant among ACTIVE versions (partial index) **[TD]**; one version per (entity, effective_from).
- **Effective dating:** Level reassignment is a substantive change → new version with new `effective_from` (the old version keeps its Level — history intact).
- **Validation:** `level_id` must exist in `levels` (same tenant); if `scope_id` is set it must belong to the SAME Level (Phase-1 `scopes.level_id`); zero products/packages per Level is valid (**[RATIFIED Q4]** bookless).

---

## G. Source Book → Operational Product relationship

- 1 source book → 0..N product versions across one or many entities (one source book mapped to several operational products — **[RATIFIED Q5]**, e.g., MAS Book Level 1 and Level 2 products from one source book).
- Hard FK `book_products.source_book_id → book_source_books.id` (same tenant validated).
- The concepts are never collapsed: the product carries ONLY operational facts (name/code/order/Level/scope/effective date); the source book carries ONLY identity facts (title/publisher ref). No publisher metadata is copied onto products (**[RATIFIED Q5/Q-B1/Q-B2]**).

---

## H. RBAC — capability boundary, no codes **[Q-B8 remains OPEN]**

- **Capability boundary (description only):** configuration family covering view / create / prepare-future-version / retire for source books, products, packages (+ composition). Read access for operational staff (teachers/reception) is a matrix question — **OPEN**.
- **Wiring points (where the matrix will later be connected — nothing created now):**
  1. `backend/scripts/seed_identity_roles.py` `PERMISSION_CODES` (canonical matrix + TOTAL_CANONICAL),
  2. endpoint guards in the future `app/api/v1/books*.py` via the existing `require_permission(...)`,
  3. seed-matrix tests (`tests/infrastructure/identity/test_seed_identity_roles.py` counts),
  4. frontend nav entries + per-action gating (`AppShell` NAV_ITEMS permission field / screen-level `canX` checks).
- Naming may *illustratively* follow the existing `<family>.<verb>` convention (e.g., a future `books.*` family) — **illustration only; no codes exist and none are created by this design.** The exact matrix stays **OPEN** until the implementation act ratifies it.

---

## I. API design (proposed contracts — NOT implemented)

All tenant-scoped (JWT-resolved), permission-gated per §H, structured errors per the platform convention (400/401/403/404/409/422). Paths follow the root-mounted business-router convention; prefix `/books...`.

**Source books**
- `GET /book-source-books?include_inactive=` → `[{id, title, publisher_ref, is_active, created_at}]`
- `POST /book-source-books` `{title, publisher_ref?}` → 201 entity
- `PUT /book-source-books/{id}` `{title?, publisher_ref?}` (409 if renamed into the tenant-unique key)
- `POST /book-source-books/{id}/deactivate` / `.../activate` → entity

**Book products**
- `GET /book-products?level_id=&scope_id=&at=<ISO date>` → current (or as-of) resolved versions with `[{id, entity_id, level_id, source_book_id, source_title, name, code, display_order, scope_id, effective_from, status}]`
- `GET /book-products/{entity_id}/versions` → full version timeline (prepared/current/retired)
- `POST /book-products` `{level_id, source_book_id, name, code, display_order, scope_id?, effective_from}` → 201 (first version; `entity_id` assigned)
- `POST /book-products/{entity_id}/versions` `{…same fields, effective_from > current}` → 201 (prepare future or immediate successor version)
- `POST /book-products/{id}/retire` → version retired (explicit; fallback per C.5)

**Book packages**
- `GET /book-packages?level_id=&at=` · `GET /book-packages/{entity_id}/versions` — same pattern
- `POST /book-packages` `{level_id, name, code, description?, display_order, effective_from, items: [{product_entity_id}]?}` → 201 (composition captured against current product versions)
- `POST /book-packages/{entity_id}/versions` `{…fields, items}` → 201 (new version = new composition; items required — explicit full composition per version)
- `POST /book-packages/{id}/retire`

**Validation failures:** 422 with `{code: 'VALIDATION', message}` for Level/scope/source mismatch, same-Level item violation, backdated effective_from; 409 for duplicate codes/titles, duplicate (entity, effective_from).

---

## J. Frontend design (proposed — NOT implemented)

Conventions: existing screens/components (`List/Form/Detail`, Loading/Empty/Error states, StatusBadge, permission-gated actions), root `/books...` routes, nav under the academic-config group.

- **Source Books catalog:** list (title, publisher ref, active badge) + create/edit form + deactivate.
- **Products screen:** filter by Program→Curriculum→Level cascade; table (code, name, source book title, scope, effective from, status); create form with Level picker (from curricula), Source-Book picker, optional Scope picker (same-Level scopes only), **effective-date picker**; detail shows the **version timeline** (current / prepared-future / retired) with "prepare new version" action.
- **Packages screen:** per-Level list; form with composition editor (add/remove products — products of the SAME Level only) and effective date; version timeline identical to products.
- **Effective-date UX:** explicit date input (default today); future dates labeled "Prepared — effective <date>"; a visible "Current" badge on resolved versions; retirement requires confirmation and shows the fallback version when one exists.
- **Tenant isolation behavior:** no tenant selector anywhere; tenant comes from the session; cross-tenant ids render 404/403 per platform convention (server-enforced).
- Nav visibility follows whatever permission family the future act ratifies (§H).

---

## K. Validation rules

1. **Tenant isolation:** every row/read/write tenant-scoped; Level/Scope/SourceBook/product references validated same-tenant; API rejects cross-tenant ids (404/403 per anti-enumeration convention).
2. **Level ownership:** `level_id` must exist (same tenant) on every product/package version.
3. **Product → exactly one Level:** structural (single column) + Level change only via new version (F).
4. **Package → exactly one Level:** same.
5. **Package items:** each item's product must have an ACTIVE version whose `level_id == package.level_id` **at composition time** (the pinned `product_version_id` is that version); cross-Level items rejected (422).
6. **Effective-date validation:** `effective_from` is a valid date; new-entity first version ≥ today; successor versions must have `effective_from > current.effective_from` (no backdating below the current cutover); equal dates rejected (unique constraint + 409).
7. **Duplicate prevention:** source book (tenant, title, publisher_ref) unique; product/package `code` unique per tenant among ACTIVE versions; membership unique per (package version, product).
8. **Inactive/retired behavior:** retired versions excluded from resolution and from composition pickers; inactive source books excluded from product-create pickers but still displayed on existing products; retired/deactivated records are never deleted; zero products/packages per Level is valid (bookless — **[RATIFIED Q4]**).

---

## L. Migration strategy

- ONE additive migration chained after current head (`k5f0a2c3e7b9`): creates `book_source_books`, `book_products`, `book_packages`, `book_package_items` (+ unique constraints/indexes; SQLite-compatible partial-index handling follows the Phase-1 pattern — partial indexes created in both dialects via alembic ops with dialect notes where needed).
- Tenant-safe (every table carries `tenant_id`), data-preserving (no existing table touched), **downgrade-capable** (drop the four tables in reverse dependency order — items → packages → products → source books).
- Verification sequence (per repository standard): SQLite chain green; PostgreSQL throwaway upgrade → downgrade → re-upgrade; API smoke on throwaway DB; throwaway DB dropped.
- **No migration file is created by this design.**

---

## M. Testing strategy (specified — NOT created)

- **Domain tests:** entity invariants (title/code lengths, single-Level, membership-once, version immutability once effective); retirement fallback; duplicate rejection.
- **Application tests:** resolution semantics (current/future/as-of; no auto-replacement; backdating rejected); composition pinning (product_version_id captured at composition; later product versions do not alter old package versions); Level-reassignment-as-new-version; tenant isolation at repository level.
- **API tests:** CRUD + version endpoints; 401/403 (permission family per future matrix); IDOR probes (cross-tenant entity/version ids → 404/403 anti-enumeration); 422 validation matrix (§K); 409 duplicates; effective-date UX contracts (`at=` parameter).
- **Historical preservation test (mandatory):** compose package v1 against product v1 → create product v2 (new name/Level/scope) and package v2 → assert package v1 items still pin product v1 and resolve its pinned data unchanged after DB reload.
- **Seed/RBAC wiring tests:** matrix count updates once codes are ratified (implementation act).
- **Full regression** backend + frontend suites; ruff/mypy clean.

---

## N. Dependency graph

```
Governance: RATIFIED (done — this document's ratification pending)
   ↓
Technical Design ratification (THIS DOCUMENT — PROPOSED)
   ↓
[Ratified TD] → Domain entities ──→ Repos/tables ──→ ONE additive migration ──→ API layer ──→ Frontend screens
                     │                                                                        ↑
                     └── RBAC matrix decision (OPEN Q-B8) ────────────────────────────────────┘
                                (must land with the implementation act; blocks API guards + nav)
Parallelizable after TD ratification:
  (a) entities+repositories+migration   (b) frontend screens (contract-first, mocked)
  (c) test authoring (domain+application)   — (a)→(c) sequential per module; (b) parallel
Sequenced strictly after catalog ships (separate future governance):
  Finance integration → receipts (T5 reuse) → sales reporting (T2 source)
```

## O. Security / threat model

- **Cross-tenant access:** every table/query tenant-keyed; repo layer rejects tenant-less writes; API resolves tenant from JWT only; IDOR probes part of the mandatory test matrix.
- **IDOR:** sequential/predictable ids are UUIDs; cross-tenant existence masked by 404 (403 probe pattern per platform convention); version endpoints tenant-checked at entity level, not just row level.
- **Unauthorized configuration changes:** all writes behind the future permission family (§H) with backend enforcement; frontend gating is UX only; audit columns record actors.
- **Historical reinterpretation:** immutability of effective versions + pinned version ids (D) — the design makes reinterpretation structurally impossible rather than policy-forbidden.
- **Future-dated configuration abuse:** future versions never affect current resolution until their date (C.3) and are visible/editable only to configuration roles; `at=` as-of reads are read-only conveniences and cannot be used to smuggle un-effective configuration into other surfaces (consumers must use resolution or explicit version ids).
- **Denial/degradation:** retirement requires confirmation with explicit fallback display (C.5) to avoid accidental mass de-resolution.

## P. Explicit non-goals (unchanged)

BookSale / BookSaleItem · pricing (any surface; GroupPriceSet stays deferred) · inventory/stock · payments (Finance authoritative, unchanged) · refunds/cancellations · receipts (ADR-045 T5 remains the mechanism; no book receipts) · ISBN (excluded — **[RATIFIED Q-B2]**) · Assessment Configuration · Attendance · QR · Payroll · enrollment linkage · sales reporting.

---

# FINAL STATUS

```
ADR-044 Phase 2:     RATIFIED
Technical Design:    PROPOSED — NOT RATIFIED
Implementation:      NOT AUTHORIZED
Application:         NO CHANGES
Migrations:          NOT CREATED   · APIs: NOT CREATED · Permissions: NOT CREATED
Book Sales:          NOT AUTHORIZED · Pricing: NOT AUTHORIZED · Inventory: NOT AUTHORIZED
Finance:             UNCHANGED
```
