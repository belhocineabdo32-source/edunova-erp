# EDUNOVA — GOV-12 — DOCUMENTATION SYNCHRONIZATION — IMPLEMENTATION AUTHORIZATION ACT

**Status: AUTHORIZED — the docs-only synchronization defined in §5 may proceed (ACT-15)**
**Date:** 2026-08-27 · **Class:** IMPLEMENTATION AUTHORIZATION (not a product ruling)
**Gate discharged:** `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §322–341 — GOV-12 (GD-13 / PT-C5 / PT-C6)
**Unblocks:** ACT-15 — documentation synchronization (order item 41)
**Governance basis:** `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` §25 PT-C5 and PT-C6 · §26 (documentation currency → GD-13) · §27 Tier 3 PT-C6 · §27 and §30 safe-list **item 10**, which names "documentation synchronization (PT-C5), as a docs-only act" as safe **without any further ruling**
**Product Truth:** §25 PT-C5, §25 PT-C6, §26, §27 Tier 3
**Mode:** Governance document only. **This act writes no code, no migration, no seed, no permission row and no data — and it corrects no document. It authorizes ACT-15 to do that, and resolves PT-C6 with evidence.**

---

## 1. Why an authorization is needed at all

Nothing here is a product question. PT-C5 is a **hygiene** conflict: governance documents dated 2026-08-15 still assert five load-bearing facts that the live system contradicts. PT-C6 is an **evidentiary** conflict: four authorities are cited by name and, at the time Product Truth V3 was written, could not be read.

The reason a docs-only sweep still needs an authorization is field 15 of the plan's own GOV-12 entry: *"Rewriting history in place destroys the record of what was true when a decision was taken — the failure mode Product Truth guards against throughout."* An unauthorized implementer correcting a stale sentence would silently delete the evidence that it was once believed. So the authorization exists to impose a **method**, not to grant permission to care about accuracy.

## 2. The authority under which this act is performed

GOV-12 field 5 reads: **"None of product substance — this is an authorization to correct stale documents."** That places it with GOV-01, GOV-02, GOV-03 and GOV-11, all four of which were performed and ratified on architecture's authority on 2026-08-24 because their field 5 recorded no owner decision outstanding.

**One arithmetic artifact is corrected here, because it would otherwise block this act by accident.** The plan's Phase 0 summary says: *"So four of the twelve are ratified … The remaining eight each need an actual owner decision (OD-4 through OD-7 were explicitly withheld) and cannot be performed on anyone else's authority."* Twelve minus four is eight, and that count sweeps **GOV-12** in with GOV-04…GOV-10. It should not:

- the parenthetical names **OD-4 through OD-7** as the withheld decisions, and no OD attaches to GOV-12 at all;
- GOV-12's own field 5 says the opposite of the summary sentence;
- Product Truth §27's *"What IS safe to work on without any further ruling"* list, item **10**, names documentation synchronization explicitly — and §30 adopts that list verbatim as the authorized hygiene scope.

So the sentence is a miscount of seven-plus-GOV-12, not a ruling. The acts genuinely requiring the owner are the **seven** at order items 20–26: GOV-04, GOV-05, GOV-06, GOV-07, GOV-08, GOV-09, GOV-10. **This correction is itself appended, not edited in** — it is recorded here, and ACT-15 will append it to the plan under §6's method rather than rewriting the Phase 0 summary in place.

## 3. The ruling — PT-C6 is resolved here, not deferred to ACT-15

Field 12 requires that each of the four authorities be "produced, located, or declared absent so it stops being cited". Three are **located**; one is **declared absent by design**. None needs to be produced.

| # | Named authority | Disposition | Evidence |
|---|---|---|---|
| 1 | `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` | **DECLARED ABSENT — superseded, no successor required** | Glob over the workspace returns zero files. `verification/EDUNOVA_ADMISSION_V2_RECONCILIATION_REPORT.md` (819 lines) reconstructed the Admission product truth from T1/T2 in its place, and `EDUNOVA_PRODUCT_TRUTH_V3.md` then consolidated that report by name. GD-A10 offered two exits — "produce it / declare this report the baseline" — and **the second is taken** |
| 2 | `chat[1].html` | **LOCATED — a filename variant, not a missing document** | `edunova-erp/chat.html`, **30,747,102 bytes**, exists and covers the same conversation. `[1]` is a browser duplicate-download suffix. Product Truth V3's own source table already recorded this |
| 3 | `KB-005 — School Financial Operations Knowledge Base` | **DECLARED ABSENT BY DESIGN — it is GOV-06's deliverable, not a lost file** | T1 164,291–164,309 names it as a *next step that never happened*. Plan GOV-06 field 6 states it "produces the KB-005 that T1 named and that does not exist". It was never written, so it cannot be located; it is **scheduled**, at order item 25 |
| 4 | `ADR-023` | **LOCATED — it was never absent** | `ADR_INDEX.md` line 14 registers "ADR-023 — Repository First Development (GOV-003), ACCEPTED, 2026-07-30" and its §125 entry ends *"See `governance/GOV-003-REPOSITORY-FIRST-DEVELOPMENT.md` for the full policy."* That file exists — **3,345 bytes, 2026-07-30** |

**Why ADR-023 read as absent, stated so it is not rediscovered.** `docs/architecture/adr/` begins at **ADR-025**. ADR-001…ADR-024 predate that directory convention: they live as registry entries in `ADR_INDEX.md` with their substance in `governance/`. A search for `docs/architecture/adr/ADR-023-*.md` therefore fails while the decision itself is fully readable. This is a **path convention artifact, not a governance gap**, and it applies to the whole 001–024 range — ACT-15 should append that note once rather than resolve twenty-four files.

**Consequence for the citation ban.** §27 Tier 3 PT-C6 says "Do not cite `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md`, `chat[1].html`, `KB-005`, or `ADR-023` as if they existed." After this act:

- **`ADR-023`** may be cited normally, with the `governance/GOV-003-…` path attached.
- **`chat.html`** may be cited by its real name. `chat[1].html` may not, because that spelling names no file.
- **`EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md`** may **never** be cited again as a live authority. The Admission V2 reconciliation report is the baseline in its place.
- **`KB-005`** may be cited **only** as an outstanding GOV-06 deliverable, never as a source.

## 4. A fifth stale absence claim, corrected

PT-C6's own analysis column adds: *"`EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` was also named by a prior mandate and does not exist."*

It exists: `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md`, **33,911 bytes, 2026-08-16** — six days *after* the mandate that could not find it and six days *before* Product Truth V3 was written. This is exactly the PT-C5 failure mode operating inside the PT-C6 row that describes it: a document became true and the finding did not. ACT-15 appends the correction; the row is not rewritten.

## 5. What is authorized — the PT-C5 sweep

ACT-15 is authorized to append dated corrections for the **five load-bearing stale claims** PT-C5 names. The current facts are verified as of this act's date and are handed to ACT-15 so the sweep does not have to re-derive them:

| # | Stale claim (2026-08-15 governance) | Verified fact, 2026-08-27 |
|---|---|---|
| 1 | "56 permissions" | **91** codes in `OPERATIONAL_CANONICAL_CODES` (`backend/scripts/seed_identity_roles.py:54–179`), across **23** families, all unique. Plus **one** authorized-but-**unassigned** code in `AUTHORIZED_UNASSIGNED_CODES`: `admission.decide`, declared under ADR-033 §19.7 and held by no baseline role pending GD-5. **No `guardians.*` family exists** — ACT-26 and ACT-27 added zero codes, as §18.9 required |
| 2 | "no books" | `backend/app/api/v1/books.py`; migrations `c3d4e5f6a7b8` and `l6a1b2c3d8e9`; six screens — `BookProductsList`, `BookProductForm`, `BookProductVersionsList`, `BookPackagesList`, `BookPackageForm`, `BookPackageVersionsList` — plus `SourceBooksList` / `SourceBookForm` and `AcademicCatalog` |
| 3 | "no wizard" | `frontend/src/screens/RegistrationWizard.tsx` with `RegistrationConfirm.tsx`, and `RegistrationWizard.test.tsx` |
| 4 | "no schedule UI" | `frontend/src/screens/Schedule.tsx`, with `Schedule.test.tsx`, `Schedule.act08.test.tsx` and `Schedule.act09.test.tsx` |
| 5 | "no student finance hub" | `frontend/src/screens/StudentAccounts.tsx` with `StudentAccounts.act11.test.tsx`, over `backend/app/infrastructure/persistence/finance/student_account_read_model.py` |

ACT-15 is additionally authorized to append the current platform figures, verified today at the close of ACT-27:

- Alembic: single head **`b8c9d0e1f2a3`**
- OpenAPI: **167 paths / 226 methods**
- Backend suite: **4270 passed, 4 skipped**
- Frontend suite: **43 files, 428 tests passed**

**Files in scope** (plan ACT-15 field 12 names the last four explicitly): `ADR_INDEX.md`, `CHANGELOG.md`, `HANDOFF.md`, `PROJECT_STATUS.yaml`, `verification/EDUNOVA_PRODUCT_TRUTH_V3.md`, `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md`, and any `governance/` document carrying one of the five claims.

## 6. The method — the hard constraint, and the whole reason this act exists

**Corrections are appended as dated post-act sections. Nothing is rewritten in place. This is not a style preference; it is the acceptance criterion.**

Concretely, for every correction ACT-15 makes:

1. **Leave the stale sentence exactly where it is**, in its original wording. It is the record of what was believed on its own date.
2. **Append** a dated block — `#### Post-act correction — 2026-08-27 (ACT-15, authorized by GOV-12)` — stating what was claimed, what is true, and the evidence path or command that establishes it.
3. **Do not renumber, delete, or reflow** the surrounding document. A conflict ID that was resolved stays visible with its resolution attached, exactly as `docs/architecture/ARCHITECTURE_HISTORY.md` already does ("Append-only; corrections appended, never edited") and as ADR-033/ADR-037's own amendments do.
4. **Never restate a product position.** If a correction would require choosing between two live sources, that is a CONFLICT and ACT-15 stops and records it rather than resolving it.

A correction that cannot be made by appending is **out of ACT-15's scope by construction**.

## 7. What is NOT authorized

| Not authorized | Why |
|---|---|
| Any code, migration, seed, permission row, test or data change | Field 7/8/9/10 of the plan's GOV-12 entry are each "None". ACT-15 field 12 is a documentation sweep |
| Rewriting any stale claim in place, however small | §6. This is the failure mode the act exists to prevent |
| Re-deciding any product position while correcting a document | Field 14: "a stale document is corrected, not re-decided" |
| Resolving any CONFLICT, or closing any `PT-C*` / `CR-*` / `GC-*` / `GD-*` beyond PT-C6 | Those need their own acts. PT-C6 is closed here **because it is a matter of fact**, not of judgment |
| Producing `KB-005` | It is GOV-06's deliverable, and GOV-06 needs OD-4 (§3 item 3) |
| Producing a successor to `EDUNOVA_ADMISSION_PRODUCT_TRUTH_V2.md` | Declared absent and already superseded (§3 item 1) |
| Touching the seven owner-gated governance acts at order items 20–26 | §2. GOV-04, GOV-05, GOV-06, GOV-07, GOV-08, GOV-09 and GOV-10 each need a decision the owner withheld |
| Unblocking ACT-16 | Realistic demo data needs its **own DB-write authorization** (Phase 2 summary; §27 safe-list item 11). This act grants none |

## 8. Disposition of the two conflicts

| ID | Before | After this act |
|---|---|---|
| **PT-C6** | CONFLICT — four named authorities unreadable | **RESOLVED.** Two located, two declared absent with named successors (§3), plus the fifth stale absence corrected (§4). The Tier 3 citation ban is replaced by the citation rules at the end of §3 |
| **PT-C5 / GD-13 / CR-8** | CONFLICT — five load-bearing claims stale since 2026-08-15 | **AUTHORIZED FOR CORRECTION.** The facts are verified and handed over in §5; the method is fixed in §6. The conflict closes when **ACT-15** ships, not here |

## 9. What this act does not decide

- **Whether the documentation will stay current.** This authorizes one sweep. PT-C5 is a recurring failure — it was already carried forward once, from CR-8 — and nothing here creates a standing obligation to re-run the sweep after each act. Whether that obligation should exist is a governance question nobody has asked.
- **Anything about the seven owner-gated acts.** GOV-04, GOV-05, GOV-06, GOV-07, GOV-08, GOV-09 and GOV-10 are untouched.
- **The DB-write authorization ACT-16 needs.** Still outstanding.
- **Which role holds `admission.decide`.** GD-5 owns baseline role composition. §5 records that the code is declared and unassigned; it does not assign it.
- **Any product position whatsoever.** The five claims in §5 are facts about what shipped, and §27's own rule applies: shipped code is fact, never truth.

---

**Authorized 2026-08-27.** ACT-15 (order item 41) may proceed under §5 and §6. Order item 42, ACT-16, remains blocked on a DB-write authorization this act does not grant.

