# POST-BCMP-014 ROADMAP DISCOVERY

## Next-Cycle Decision — READ ONLY (ARB / Board governance role)

- **Governance state:** PROJECT_STATUS **10.68.0** · HEAD `a7672b6` · Constitution v1.0 FROZEN · register pointer **POST-BCMP-014 ROADMAP DECISION REQUIRED** (verified §13)
- **Completed program (verified at this HEAD):** BCMP-014 (Finance v1.1 Refunds) IMPLEMENTED + CERTIFIED (27/27 PASS, 0 FAIL, 6 INFO) + STAGE-7 COMPLETE — commits `317a4fd` → `a7672b6`; prior: BCMP-009…012, TECH-003/004/005, Release Hardening
- **Mode:** zero mutations — no code/tests/schema/migrations/API/seed/ADR/Constitution/register changes, no commits. Deliverable only: this document.

---

## SECTION 1 — POST-RELEASE BASELINE (independently re-established at HEAD `a7672b6`)

| Item | Evidence (probed read-only) | State |
|---|---|---|
| Certified contexts | 12 BCMP BCs (001–012: Teaching, Enrollment, Group, Program, Attendance, Admission, Assessment, Finance, Subjects, Students, Academic Years, Classes) + Identity platform = **13**; **Finance v1.1 refunds = 14th certified surface (BCMP-014, ADR-040)** | COMPLETE |
| Identity platform | users/schools/roles/permissions live; RBAC canonical **94** (super_admin 29 / School Admin 57 / Teacher 8 — BCMP-014 delta 90→94); permission snapshot + claim authorization certified (TECH-003); provisioning certified (TECH-004) | COMPLETE |
| Finance v1.1 | refunds table live at head (35-table catalog incl. `refunds` — scratch-verified); 4 new endpoints; `finance.refund_view/create` seeded; cancel guard conditionalized | RELEASED |
| Live legacy services | `app/services/` = **0 source files** (only stale `__pycache__`) | 0 LIVE |
| 0-importer candidates | **0** (TECH-005 swept the last 6; re-grepped) | 0 |
| Frozen readers | **7** (`base`, `enrollment`, `group`, `level`, `program`, `student`, `subject` repositories) — all consumed (enrollment 7, group 5, level 7, program 9, student 5, subject 3 production importers; base consumed by the other 6) | 7, all consumed |
| Alembic | single head `b14c2d3e4f5a`; scratch `current == head` (stage-7 re-verified); dev DB untouched at `a98ef970128f` (34 tables, 0 finance rows, 93 role_permissions — converges via runbook) | CLEAN |
| Test baseline | full pytest **2,478 passed / 0 failed** (post-commit re-run) | GREEN |
| OpenAPI | **89 paths / 118 operations** (measured live post-commit) | STABLE |
| Tenant/auth architecture | `ICurrentUser.tenant_id` claim-based, no client tenant inputs, ownership probes (403 path / 404 body), refunds tenant-scoped | FROZEN |
| Remaining platform gaps | **0 BLOCKING / 0 REQUIRED**; OPTIONAL ×3 (observability/metrics, login rate-limiting, tooling pin drift ruff 0.16.1 vs certified 0.15.22); INFO ×2 (tests/ ruff 21-site baseline, `__pycache__` remnants) | see §5 |

**Comparison vs pre-BCMP-014 roadmap state:** the only changes are additive Finance v1.1 (new table/endpoints/codes/seed +2×2) and registers 10.67.0→10.68.0. No platform regression; no new legacy surface; no new debt.

## SECTION 2 — LEGACY SURFACE (independently verified)

| Surface | Classification | Evidence |
|---|---|---|
| `app/services/` | **0 files — no live runtime, no candidates** | ls verified (0 source files) |
| `app/repositories/` ×7 | **FROZEN READER** (all consumed) | production importer counts verified §1; retiring any needs its owning BC's Discovery/ADR |
| `app/api/v1/` routers | LIVE RUNTIME (certified) | 14 routers + identity package, all mounted |
| `app/domains/` certified BCs | LIVE (certified) | 12 BCs + identity + shared |
| `app/domains/scheduling/` (839 LOC) | **DORMANT ISLAND — 0 producers, 0 consumers** | only shared framework-walk test (`tests/domains/shared/test_read_repository.py`); no application/infrastructure layers, no router, no dedicated tests, no tables (PG catalog: no schedule*/timetable* table) |
| `app/domains/workflow/` (1,647 LOC) | **DORMANT ISLAND — 0 producers, 0 consumers** | internal-only tests (`tests/domains/workflow/test_workflow_domain.py`, 24 functions — part of the 2,478 baseline); no layers, no tables |
| NO ACTION class | islands (retention documented — removal needs an ADR and yields no production benefit; POST-TECH-005 Option 7 precedent) | — |

**Nothing is retired or modified in this phase.** Islands stay inert.

## SECTION 3 — OFFICIAL DEFERRED CAPABILITIES (verified against ADRs + Architecture History)

| Capability | Source | Status | Prerequisite | Authorized? |
|---|---|---|---|---|
| **Scheduling / Timetable** | ADR-028 roadmap; BCMP-013 reservation | **RESERVED — NOT AUTHORIZED** (no tables, no consumers, no demand) | fresh Phase-0 Discovery + re-anchor (island is fiction) | **NO** |
| **GroupPriceSet** | ADR-030 R-7 ("finance GroupPriceSet no-producer"; excluded from BCMP-003); ADR-035 §10 ("stays future adjacent work"); registers next-list | **DEFERRED** | own Discovery + ADR; **zero pricing surface live** (groups table: no price/fee/amount columns — probed) | NO |
| **Price snapshot for billing** | ADR-022 C8 / ADR-022-N8 | **DEFERRED v1.1** | billing-side sibling of pricing; no artifacts | NO |
| **Teaching advisor / current-user stack** | ARCHITECTURE_HISTORY:368 (TECH-002 note) | **DEFERRED** (non-BC future work) | none evidenced | NO |
| **Finance residuals (ADR-040):** actor column (§18 BOARD DECISION, default DEFERRED); partial-refund/deduction policies (RT-1); controlled reason taxonomy (D3); payment_id-level refunds; money movement (RT-4) | ADR-040 FROZEN | **DEFERRED** (ratified deferrals) | partial policies = business policy missing (STOP risk); actor column = architecture-resolvable governance decision | NO |
| **Ledger / double-entry / cash ledger / payment gateway** | ADR-040 §17; ADR-035 C9 | **REJECTED (not deferred)** | separate ADR only if production evidence emerges — none | NO |
| **Universal Person** | BCMP-006 Discovery record | **REJECTED** (fictional Person/Guardian; zero artifacts) | no new evidence | NO |
| **Teacher BC modernization** | TECH-004 R-02/INFO-03; POST-RELEASE decision §9 | **NOT a ratified deferral — a documented residual gap** (see §6) | Phase-0 Discovery (policy open: deactivation/DELETE semantics) | NO (candidate only) |
| **ADR-022-N4 finance consumed events** | ADR-022-N4 | deferral substance **closed** by BCMP-008 (reference-only FK identity) + BCMP-014 (refunds) | — | n/a (closed) |

**No deferral is converted into authorization here.**

## SECTION 4 — DORMANT / UNAPPROVED ISLANDS

| Island | LOC | Tests | Tables | Consumers | Permissions | Routers | Ownership | Complexity/Risk |
|---|---|---|---|---|---|---|---|---|
| `app/domains/scheduling/` | 839 | 0 dedicated (framework-walk only) | **none** (PG-verified) | **0 production** | none | none | no BC owner (never approved) | HIGH if green-lit without re-anchor (BCMP-001…005 island pattern); greenfield in effect |
| `app/domains/workflow/` | 1,647 | 24 internal domain tests | **none** | **0 production** | none | none | no BC owner (never approved) | HIGH if green-lit; inert otherwise |

**A dormant island MUST NOT be reused without fresh Discovery.** Both remain inert; retention is the zero-cost state (removal = separate ADR, no benefit).

## SECTION 5 — PLATFORM GAPS (post-Release-Hardening)

| Gap | Evidence | Classification |
|---|---|---|
| Observability (metrics/structured logging) | `/health` only; no metrics endpoint | **OPTIONAL** |
| Login rate-limiting | absent; mitigated by credential lockout (F-07) | **OPTIONAL** |
| Tooling pin drift (ruff 0.16.1 vs certified 0.15.22; fastapi/uvicorn/pytest-cov) | `backend/lint-baseline.md` §3 | **OPTIONAL** (governance decision at next tooling touchpoint) |
| tests/ ruff 21-site baseline | pre-existing, frozen, documented in lint-baseline | **INFO** |
| `__pycache__` remnants / stale `ARCHITECTURE_HISTORY.md` prose (§353–372 lists BCMP-012 Phase 0 + refunds as future) | verified stale text | **INFO** (historical doc; registers are authoritative and correct — §13) |

**BLOCKING: 0 · REQUIRED: 0.** Nothing here justifies a milestone (directive: don't inflate optional hygiene).

## SECTION 6 — BUSINESS CAPABILITY CANDIDATES (evidence-based)

**Candidate 1 — Teacher BC modernization (BCMP Phase-0 Discovery).**
- Evidence: TECH-004 R-02/INFO-03 — DELETE removes teacher + anchor rows while the Identity principal survives; **no deactivation concept exists**; `teachers` = the **last tenant-less legacy table** in the catalog (9 cols: no tenant_id/version/is_active — PG-probed); 0 FK consumers (PG-probed); certified 5-endpoint router + `_TeacherAnchor` + Identity provisioning + seed family `teachers.view/create/update/delete`; POST-RELEASE decision explicitly ranked it "plausible second-cycle candidate, NOT the next milestone" — Finance v1.1 was that next milestone and is now complete, discharging the ranking.
- Business justification: MEDIUM-LOW (metadata lifecycle; no money, no compliance driver) — but a real operational inconsistency (orphaned principals, no deactivation path).
- Architecture readiness: MEDIUM (surface certified; anchor exists; additive tenant/version pattern frozen).
- Dependency state: Identity provisioning certified; lessons table snapshots teacher strings by design (no FK — unchanged by design); 0 FK consumers → LOW migration risk.
- Complexity: MEDIUM. Risk: policy open items (deactivation lifecycle, DELETE semantics) — Phase-0 Discovery resolves/records them; STOP-condition risk recorded (must not assume a policy).

**Candidate 2 — GroupPriceSet (Group BC extension).**
- Evidence: ADR-030 R-7 exclusion + ADR-035 future-work note + register row; **but** zero pricing surface live (no price columns on `groups`; no pricing artifact anywhere), no demand artifact; pricing/billing policy (amount derivation, discounting, invoice application) **entirely missing**.
- Readiness: parent Group BC certified (BCMP-003); but Discovery would carry HIGH STOP risk (business policy missing and architecture cannot resolve it — §12).
- Complexity: MEDIUM. Value: MEDIUM (billing accuracy) — unquantified.

**Candidate 3 — Scheduling (BCMP-013).**
- Evidence: reservation intact; **no repository demand** (no tables/consumers/docs); island is fiction; greenfield scope (rooms/teacher assignments/constraints) open-ended; HIGH complexity.
- **NOT supported by evidence** — §8.

**Candidate 4 — Finance v1.2 residuals (actor column / reason taxonomy / payment-level refunds / partial policies).**
- Evidence: ADR-040 ratified deferrals. Actor column = architecture-resolvable BOARD DECISION (governance act, not a BCMP). Partial policies = business policy missing (STOP risk). Reason taxonomy = controlled vocabulary without evidence (ADR-035 freeze discipline). Payment-level refunds = column exists, surface extension.
- Value: LOW-MEDIUM; no single item justifies a full BCMP cycle; items are governance decisions or deferred-policy items.

**Candidate 5 — Platform stabilization.** 0 BLOCKING/REQUIRED → **no scope** (directive; POST-RELEASE precedent).

**Candidate 6 — No new milestone (HOLD).** Fallback if the Board judges Teacher evidence insufficient (see §11 decision logic).

## SECTION 7 — CANDIDATE MATRIX (A/B/C/D where genuinely supported)

| Criterion | 1 Teacher BC Discovery | 2 GroupPriceSet Discovery | 3 Scheduling (BCMP-013) | 4 Finance v1.2 | 5 Platform |
|---|---|---|---|---|---|
| DDD boundary clarity | MEDIUM-HIGH (teachers = own context; lesson snapshots by design) | MEDIUM (Group-owned pricing; billing boundary fuzzy — C8 sibling) | LOW (greenfield, unanchored) | HIGH (Finance BC additive) | n/a |
| Clean Architecture fit | HIGH (certified patterns) | MEDIUM | LOW-MEDIUM (island pre-tenant) | HIGH | HIGH |
| Business severity | MEDIUM-LOW (no money) | MEDIUM (pricing→billing) | MEDIUM-HIGH (timetable ops) | LOW-MEDIUM | LOW |
| Evidence/readiness | **MEDIUM** (INFO-03 + last tenant-less table + prior ranking) | **LOW-MEDIUM** (deferral record only; zero pricing surface) | **LOW** (zero demand) | MEDIUM (ratified deferrals) | LOW (0 scope) |
| Dependency readiness | HIGH (Identity/provisioning/RBAC certified; 0 FK consumers) | MEDIUM (Group certified; billing side live) | LOW (anchors modernized but no business anchors) | HIGH | HIGH |
| Migration risk | LOW-MEDIUM (additive tenant/version) | MEDIUM (greenfield pricing tables) | MEDIUM-HIGH (greenfield schema) | LOW (additive) | NONE |
| Backward compatibility | HIGH care (router contract frozen) | HIGH care | n/a | HIGH care | n/a |
| Tenant compatibility | MEDIUM (add tenant_id to legacy table — ADR-028 mirror pattern) | MEDIUM (tenant-by-construction) | MEDIUM | HIGH (pattern frozen) | n/a |
| Certification scope | MEDIUM (lifecycle + Identity interplay) | MEDIUM | HIGH (largest) | LOW-MEDIUM | LOW |
| Future scalability | MEDIUM (deactivation/audit) | MEDIUM | MEDIUM | MEDIUM | n/a |
| Governance vehicle | BCMP Phase-0 Discovery → ADR-041 → ARB | BCMP Phase-0 Discovery → ADR | BCMP Phase-0 Discovery → ADR | governance decision / no cycle | none |

No artificial options: Universal Person (rejected, no new evidence), Workflow (dormant, no owner), teaching-advisor (non-BC note) are recorded but not candidates.

## SECTION 8 — SCHEDULING (BCMP-013)

Evidence re-checked: dormant island (839 LOC, 0 consumers, 0 tables, 0 dedicated tests — §2/§4); no timetable/session/room artifacts in PG; no demand artifact anywhere; reservation in registers intact ("BCMP-013 Scheduling: NOT AUTHORIZED - MUST NOT start"). **The evidence does NOT support a fresh Discovery now.** Scheduling remains **RESERVED / NOT AUTHORIZED**; BCMP-013 stays unassigned. No other number is assigned to it.

## SECTION 9 — FINANCE POST-V1.1

- ADR-040 residual deferrals recorded (§3): actor column (BOARD DECISION, DEFERRED default), partial/deduction policies (RT-1), reason taxonomy (D3), payment-level refunds, money movement (RT-4). **None reopens ADR-040.**
- Ledger/double-entry/cash ledger/payment gateway: **REJECTED**, remains rejected (0 production evidence; ADR-040 §17).
- GroupPriceSet: Finance-side naming history ("finance GroupPriceSet no-producer", ADR-030 R-7) but Group-owned; no pricing surface live.
- Any new Finance capability (e.g., Finance v1.2 with policy-ratified partial refunds) requires a fresh decision + ADR — NOT authorized here.

## SECTION 10 — GOVERNANCE VEHICLE

Constitution §12 chain: Decision Matrix → ADR → ARB approval → implementation → certification → Stage-7. No implementation authorization issues from this report. Vehicles:
- **Teacher BC / GroupPriceSet / Scheduling** → BCMP Phase-0 Discovery (read-only; Decision Matrix; future ADR-041 as ratification instrument for the first BCMP-selected capability).
- **Finance v1.2 actor column** → standalone BOARD DECISION (ADR-040 §18 already defers it as a Board decision, not a cycle).
- **Platform optional items** → no vehicle now (touchpoint-timed governance).

## SECTION 11 — RECOMMENDATION

**NEXT PLANNING MILESTONE = OPTION 1 — TEACHER BC PHASE-0 DISCOVERY** (planning only; no implementation).

Evidence chain (not convenience-based):

1. **It is the named successor in the prior ratified decision.** The POST-RELEASE ROADMAP DISCOVERY (2026-08-10, the instrument that selected Finance v1.1) explicitly ranked Teacher BC as "a real but LOW-MEDIUM capability gap … plausible **second-cycle** candidate, NOT the next milestone". BCMP-014 discharged the first cycle; the second-cycle candidate is the standing, evidence-recorded choice.
2. **The residual gap is verified, concrete, and architecture-resolvable in scope**: `teachers` is the **last tenant-less legacy table** in the catalog (no tenant_id/version/is_active — PG-probed); the certified DELETE leaves the Identity principal alive with no deactivation notion (TECH-004 R-02/INFO-03) — an operational inconsistency, not a business crash, but real and growing with adoption.
3. **All prerequisites are certified**: 5-endpoint router contract + `_TeacherAnchor` (TECH-004), Identity provisioning + RBAC family (`teachers.view/create/update/delete`), 0 FK consumers (PG-probed — LOW migration risk), additive tenant/version pattern frozen (ADR-028/BCMP-009…012 precedent).
4. **Open business policy (deactivation lifecycle, DELETE semantics) is exactly Phase-0 Discovery scope** — resolved by evidence or recorded as UNKNOWN, never assumed (Finance v1.1 / ADR-040 RT-1…RT-6 precedent).
5. **No stronger candidate exists**: GroupPriceSet has a deferral record but **zero live pricing surface** and missing pricing policy (HIGH STOP risk, §12); Scheduling has zero repository demand (§8); Finance v1.2 items are governance decisions or policy-missing deferrals (§9); platform has no scope (§5); Universal Person is rejected with no new evidence.
6. **Not forced**: value is MEDIUM-LOW (no money). The recommendation is a *planning* milestone with an explicit Discovery-exit condition — if the Discovery finds no policy evidence and no demand, it records HOLD per the STOP conditions rather than proceeding.

## SECTION 12 — STOP CONDITIONS (reviewed; none trigger for the recommendation)

| Condition | Assessment |
|---|---|
| Ownership unclear | Teacher BC ownership clear: Teaching context; Identity owns principals (TECH-004 boundary ratified) — no drift |
| Prerequisite architecture uncertified | All certified (router, Identity, provisioning, RBAC, patterns) |
| Candidate depends on dormant island without re-anchoring | Teacher candidate does NOT touch scheduling/workflow islands; no reuse |
| Business policy missing and architecture cannot resolve it | **Recorded as Discovery risk, not a blocker**: deactivation/DELETE policy is a Discovery question (Finance RT precedent). If the Discovery finds no evidence → HOLD (not assumed) |
| Conflicts with an existing reservation | No — BCMP-013 untouched; no number invented |
| Requires Constitution change | No |
| Requires modifying a frozen ADR | No (ADR-040 untouched; ADR-035 §95-compliant Discovery route) |
| Evidence contradictory | No — all probes consistent |

**Stop-condition notes for GroupPriceSet (NOT recommended):** pricing policy missing + zero live surface → would hit "business policy missing" STOP; recorded, not resolved by assumption.

## SECTION 13 — ROADMAP RESET INTEGRITY (read-only check)

- **PROJECT_STATUS.yaml `next:`** (verified): BCMP-014 STAGE-7 COMPLETE (hash `317a4fd`) → **POST-BCMP-014 ROADMAP DECISION REQUIRED** → BCMP-013 Scheduling NOT AUTHORIZED → GroupPriceSet deferred. **Correct: no stale BCMP-013 implementation pointer; BCMP-014 correctly COMPLETE.** No modification made.
- **HANDOFF.md / CHANGELOG.md / ADR_INDEX.md**: BCMP-014 STAGE-7 + ADR-040 FROZEN registered (10.68.0); no stale pointers.
- **Governance finding (INFO, no action this phase):** `docs/architecture/ARCHITECTURE_HISTORY.md` §353–372 "Future Milestones" prose still lists BCMP-012 Phase 0 and refunds as future/deferred — a historical document; registers are the authoritative pointers and are correct. Consistent with prior-cycle handling (historical prose retained, zero corrective action in read-only phases).

## SECTION 14 — DECISION MATRIX (summary)

| Candidate | DDD | Architecture | Severity | Readiness | Risk | BC Compat | Tenant | Certification | Governance |
|---|---|---|---|---|---|---|---|---|---|
| **Teacher BC Discovery** | MED-HIGH | HIGH | MED-LOW | **MED (highest)** | MED | HIGH care | MED | MED | BCMP Phase-0 → ADR-041 |
| GroupPriceSet Discovery | MED | MED | MED | LOW-MED | MED-HIGH (STOP) | HIGH care | MED | MED | BCMP Phase-0 |
| Scheduling (BCMP-013) | LOW | LOW-MED | MED-HIGH | LOW | HIGH | n/a | MED | HIGH | BCMP Phase-0 (NOT supported) |
| Finance v1.2 residuals | HIGH | HIGH | LOW-MED | MED | LOW | HIGH care | HIGH | LOW-MED | BOARD DECISION / no cycle |
| Platform stabilization | n/a | HIGH | LOW | LOW | NONE | n/a | n/a | LOW | none |

**Selected: Teacher BC Phase-0 Discovery** (planning only).

## SECTION 15 — FUTURE MILESTONES (categories preserved, not collapsed)

- **AUTHORIZED:** none new (BCMP-014 released; no implementation authorized by this report).
- **RESERVED:** BCMP-013 Scheduling (NOT AUTHORIZED — reservation intact; no demand evidence for Discovery now).
- **DEFERRED (ratified):** GroupPriceSet (ADR-030 R-7), C8 price snapshot (ADR-022), teaching-advisor/current-user stack (TECH-002), Finance v1.2 items (ADR-040: actor column — BOARD DECISION; partial policies; reason taxonomy; payment-level refunds; money movement → separate ADR).
- **NOT AUTHORIZED:** Scheduling implementation; Universal Person (rejected); ledger machinery (rejected); any new Finance capability.
- **OPTIONAL:** observability, login rate-limiting, tooling pin (touchpoint-timed; no milestone).

## SECTION 16 — FINAL BOARD DECISION

```
POST-BCMP-014 ROADMAP DECISION

Certified contexts:     14 (12 BCMP BCs + Identity platform + Finance v1.1/BCMP-014)
Live legacy services:   0
0-importer candidates:  0
Frozen readers:         7 (all consumed)
Platform blockers:      0 (OPTIONAL ×3, INFO ×2)
Deferred capabilities:  GroupPriceSet, C8 price snapshot, teaching-advisor stack,
                        Finance v1.2 residuals (ADR-040) — ratified deferrals
Dormant islands:        2 (scheduling 839 LOC, workflow 1,647 LOC — inert, retained)
Candidate options:      Teacher BC Discovery / GroupPriceSet Discovery /
                        Scheduling (BCMP-013) / Finance v1.2 / Platform / HOLD
Recommended next milestone:  TEACHER BC PHASE-0 DISCOVERY (planning only)
Governance vehicle:     BCMP Phase-0 Discovery (Constitution §12:
                        Decision Matrix → ADR-041 → ARB approval)
BCMP-013 Scheduling:    NOT AUTHORIZED (reservation intact)
Implementation:         NOT AUTHORIZED
Decision:               GO (planning phase only; Discovery exit-condition = HOLD
                        if policy/demand evidence is absent)
```

**Discovery-exit conditions (Teacher BC Phase-0):** GO → Decision Matrix → ADR-041 → ARB → separate implementation authorization; HOLD → if no deactivation/DELETE policy evidence and no demand emerges; STOP → if ownership drift, uncertified prerequisites, or island reuse is discovered. No implementation authorization issues from this document.

---

# FINAL OUTPUT

POST-BCMP-014 ROADMAP DISCOVERY

Certified contexts: 14
Live legacy services: 0
0-importer candidates: 0
Frozen readers: 7
Platform blockers: 0
Deferred capabilities: 4 ratified deferral groups (GroupPriceSet; C8 price snapshot; teaching-advisor stack; Finance v1.2 residuals) + 2 dormant islands never approved (Scheduling, Workflow) + 1 rejected (Universal Person, ledger machinery)
Candidate options: 6 (Teacher BC Discovery, GroupPriceSet Discovery, Scheduling, Finance v1.2, Platform, HOLD)

Recommended next milestone: **TEACHER BC PHASE-0 DISCOVERY**

Governance vehicle: **BCMP Phase-0 Discovery** (Constitution §12; future ADR-041)

Decision: **GO** (planning only — no implementation authorization)

Final Verdict:

✓ **PO
ST-BCMP-014 ROADMAP DISCOVERY COMPLETE

Nothing implemented. Nothing authorized beyond the selected planning phase.
BCMP-013 Scheduling remains NOT AUTHORIZED.
Registers untouched (10.68.0) — the Board/ARB record of this decision is a separate governance act.
