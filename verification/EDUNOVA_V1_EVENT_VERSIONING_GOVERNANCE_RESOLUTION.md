# EDUNOVA V1 — EVENT VERSIONING GOVERNANCE RESOLUTION

| | |
|---|---|
| **Act type** | Read-only governance resolution. No implementation. No contract change. |
| **Question** | Is the Teaching `event_version` of a domain/integration event an **independent versioning dimension** from the EduNova release SemVer? |
| **Repository** | `edunova-erp` @ HEAD `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (branch `chore/tech-003-repository-hygiene`) |
| **Date** | 2026-08-12 |
| **Mutations** | 0 code / 0 tests / 0 schema / 0 migrations / 0 APIs / 0 event contracts / 0 versioning policies / 0 ADR / 0 BCMP. Only this report is created. |

**Method:** repository evidence only. No assumption, no general SemVer reasoning. Every conclusion cites its artifact.

---

## 1. Verified Repository Baseline

| Check | Result |
|---|---|
| HEAD | `fbc6ddee2fe90dd530e73575e447c0bc58ef71d9` (= `fbc6dde`) ✅ |
| Branch | `chore/tech-003-repository-hygiene` |
| Working tree | `M PROJECT_STATUS.yaml` (pre-existing, non-Teaching) + untracked governance docs — Teaching source untouched ✅ |
| Existing verified findings | Re-confirmed: 9 Teaching events all `event_version = 1`, none carries `tenant_id` (source-verified this act, §2); TEACH-002 frozen 2026-07-28 |

---

## 2. Event Versioning Evidence

### 2.1 The `event_version` field — repository inventory

| Location | Finding |
|---|---|
| `backend/app/domains/shared/domain_event.py:15` | `event_version: int = 1` — single definition, default 1, on the shared `DomainEvent` base |
| `backend/app/domains/shared/domain_event.py:25` | `event_version` serialized in `to_dict()` as metadata |
| All 9 Teaching events | inherit `event_version = 1`; none overrides it (source-verified) |
| All certified peer events (Attendance ×2, Assessment ×6, Classes ×4, Finance ×6, Students ×4, Subjects ×4) | born at v1 ("4 v1 events", "6 events v1" — CHANGELOG entries; "**Version** | 1" — ASSESSMENT_EVENT_CATALOG.md rows 31–205) |
| Whole repository | **zero** occurrences of `event_version = 2` or any bump — no event has ever been version-bumped in repository history (`git log` of `app/domains/teaching/events/` = 2 commits: `5c34040` blueprint alignment, `c5cf391` certification blockers; neither bumps versions) |

### 2.2 What `event_version` means — explicit repository statements

- **SK-005-CONCURRENCYTOKEN-ARCHITECTURE-BLUEPRINT.md (status: APPROVED), finding C7:** *"`DomainEvent.event_version: int = 1` is disconnected from aggregate versioning. **Events version their schema**, not the aggregate state. No inconsistency, but naming overlap creates confusion."*
  → The repository explicitly classifies `event_version` as a **per-event schema/contract version**, disconnected from other versioning (aggregate state versioning in that finding). It is a **third, self-contained dimension**, not the application release version and not the aggregate version.
- **TEACH-002 — Teaching BC Event Catalog (frozen 2026-07-28), §Event Versioning (verbatim):**
  > "All events are **version 1** at freeze time. Version increments when: Payload fields are added (non-breaking) — **minor version bump**; Payload fields are removed or renamed (breaking) — major version bump; Business meaning changes — major version bump."
  → The rule set is **entirely payload-relative and self-contained**. The catalog contains **zero** references to releases, SemVer, application versions, or Core Domain versions (grep verified).
- **EVENT_CONSISTENCY_REPORT.md (certification-era), Review 11 — Event Versioning (PASS):**
  > "No versioning scheme is documented for any integration event. This is acceptable for v1 (initial delivery) since payloads are stable. **Recommendation:** Adopt an explicit versioning scheme (e.g., CloudEvents `specversion` + `dataschema`) for all 7 integration events before adding/modifying payloads post-v1. For v1, document 'v1' as the implicit version."
  → Event versioning is treated as an **explicit per-event scheme** (CloudEvents `specversion` analog) — a version carried **by the event itself**, independent of any application release number. The recommended scheme (`specversion`) is by design an event-level dimension.

### 2.3 Summary for §2

`event_version` is: an integer field on each event (default 1) · a **per-event schema/contract version** · governed **exclusively** by per-BC event catalogs (TEACH-002 for Teaching) · with rules stated purely in payload-change terms. [CERTIFIED EVIDENCE]

---

## 3. Release SemVer Evidence

### 3.1 VERSIONING_POLICY.md — full inventory (79 lines, verified verbatim)

| Section | Content |
|---|---|
| Title | "Versioning Policy — EduNova ERP" — **Semantic Versioning: vMAJOR.MINOR.PATCH** |
| Version Components | MAJOR 2.0.0: "Breaking architecture, boundary redesign, aggregate redesign, ownership changes, **breaking contract changes**" · MINOR 1.1.0: "Backward-compatible business capabilities, **new events**, new handlers" · PATCH 1.0.1: "Bug fixes, security fixes, documentation, tests, infrastructure optimizations, observability" |
| Core Domain Version | 1.0.0 CERTIFIED WITH NOTES (2026-07-29) · 1.0.1 CERTIFIED (2026-07-29) · 1.0.x Patch · 1.x Minor · 2.0 Major ("breaking changes — RFC required") |
| Allowed changes per version | Patch: business behavior unchanged · Minor: "No breaking changes to existing contracts, aggregates, or boundaries" · **Major (2.0): "Aggregate redesign, Boundary modifications, Ownership transfer, Integration event contract changes, Business rule changes, Invariant changes, Ubiquitous language modifications — Process: RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release"** |
| Tag format / naming | `v<MAJOR>.<MINOR>.<PATCH>`; "EduNova ERP v<MAJOR>.<MINOR>.<PATCH>" |

**What the policy governs:** the **application/deliverable release version** ("EduNova ERP vMAJOR.MINOR.PATCH", signed release tags, release naming). The word `event_version` **never appears** in the policy (grep verified). The phrase "Integration event contract changes" appears **only as a release-change classification** (what release version a release *containing* such a change must carry), **not** as a rule about the per-event `event_version` field.

### 3.2 Other version scales in the repository (evidence that versions are per-dimension)

| Scale | Location | Value |
|---|---|---|
| Project/changelog version | `PROJECT_STATUS.yaml:5` · `CHANGELOG.md` (`## [10.70.0]`, `[10.69.0]`, …) | 10.x.x (e.g., 10.70.0) |
| Core Domain certified version | `VERSIONING_POLICY.md` · `release/CORE_DOMAIN_v1.0.1_RELEASE_NOTES.md` | 1.0.1 |
| Domain aggregate version | `SK-005` inventory (`AggregateRoot._version`, `lessons.version` column) | per-aggregate int |
| **Event version** | `domain_event.py:15` + per-BC catalogs | per-event int (all v1) |

Four distinct version scales coexist; none of the documents couples their numbers. [CERTIFIED EVIDENCE]

---

## 4. Historical Precedent

| Precedent search | Result |
|---|---|
| Any event `v1 → v2` in code | **None** — no `event_version = 2` anywhere in repository history |
| Any event payload addition/removal/rename post-freeze | **None recorded** — no changelog/release-note entry describes an event payload change |
| Any release whose notes tie release version to an event version | **None** — `release/CORE_DOMAIN_v1.0.1_RELEASE_NOTES.md` mentions `event_version` once, only to confirm the metadata field exists (line 44); no mapping to release version |
| Event births vs releases | Every certified BC shipped its events **born at v1** inside various releases (10.x project scale; Core 1.0.1); event v1 persisted across releases — i.e., **releases advanced (10.28.0 → 10.70.0) while every event stayed at v1** |
| Any doc connecting `event_version` to release numbers | **Zero matches** for `event_version.*release` / `release.*event_version` across all `.md` files |

**Precedent conclusion:** in actual repository history, the release scale advanced many times while no event version ever changed — consistent with independent dimensions. No contrary precedent exists. [CERTIFIED EVIDENCE — no fabricated precedent]

---

## 5. Peer-Domain Evidence

| Domain | Event catalog | Event versions | Release coupling language |
|---|---|---|---|
| Teaching | TEACH-002 (frozen 2026-07-28) — own versioning section, payload-relative | all v1 | none (grep verified) |
| Assessment | `ASSESSMENT_EVENT_CATALOG.md` — "**Version** | 1" per event (rows 31–205) | none |
| Attendance | `ATTENDANCE_EVENT_CATALOG.md` — no version column at all (grep: zero "version" hits); events documented "ADR-032 §7 v1" in code docstrings | v1 (code) | none |
| Cross-BC | `governance/DOMAIN_EVENT_CATALOG.md` (CORE-001A, 2026-07-29) — flat table: Type/Status/Payload/Consumers; **no version column, no versioning rules** | — | none |

**Peer conclusion:** no certified peer ties event versions to release versions. Peers either carry an implicit per-event v1 (code/catalog) or omit versioning entirely from their catalog. The only event-versioning **rule set** in the platform is TEACH-002's, which is payload-relative and release-free. [CERTIFIED EVIDENCE]

---

## 6. Relationship Between Event Version and Release Version

### 6.1 The two authoritative documents govern two different fields

| Dimension | Field | Authoritative artifact | Rule basis | Cross-reference to other dimension |
|---|---|---|---|---|
| Event contract version | `event_version` (on each event) | TEACH-002 §Event Versioning (+ SK-005 C7 interpretation) | payload changes only (added = minor bump) | **zero** mentions of release/SemVer in TEACH-002 |
| Application release version | `vMAJOR.MINOR.PATCH` (EduNova ERP) | `docs/git/VERSIONING_POLICY.md` | change classes (breaking → MAJOR; new events → MINOR; fixes → PATCH) | **zero** mentions of `event_version` in the policy; "Integration event contract changes" listed only as a release-change class |

### 6.2 What each artifact says about the other's domain

- TEACH-002 says nothing about releases → the event dimension is **self-governing**.
- VERSIONING_POLICY says nothing about the `event_version` field → the release dimension is **self-governing**.
- SK-005 C7 explicitly: *"Events version their schema"* — an explicit statement that the event version is the event's own schema version, a dimension distinct from other versioning in the system.
- EVENT_CONSISTENCY_REPORT R11: recommends a per-event explicit versioning scheme (CloudEvents `specversion` analog) — event-level versioning by design.

### 6.3 The apparent tension (resolved by layer distinction)

VERSIONING_POLICY lists "**Integration event contract changes**" under **Major (2.0)**. This is **not** a rule about the `event_version` integer; it is a rule about **what release version a release containing such a change must carry** (release-change classification, with the RFC → ADR process). TEACH-002's "added payload field → minor event-version bump" is a rule about the **event's own version integer**.

The two rules govern different versioning layers and do not reference the same field or the same number:
- Event dimension: `event_version` 1 → 2 (TEACH-002).
- Release dimension: a release **containing** an integration event contract change is classified **2.0.0** (VERSIONING_POLICY), regardless of the event's own version number.

There is no repository statement that event v2 "requires" release v2 or that they must match. [CERTIFIED EVIDENCE]

---

## 7. Contradictions

**None found.** TEACH-002 and VERSIONING_POLICY.md do not conflict over the same versioning rule: they govern different version fields at different layers (per-event contract version vs application release version), with zero cross-references and no overlapping rule. [CERTIFIED EVIDENCE]

The only adjacent governance gate (not a versioning conflict): ADR-021 (Core Domain Freeze) lists "Integration event contract changes" among **Forbidden Changes without RFC** — a freeze/process gate, consistent with VERSIONING_POLICY's Major process line, and already accounted for in the v2 authorization package (RFC per ADR-021). It is a **process** requirement, not a coupling of version numbers.

---

## 8. Open Questions

| # | Question | Status |
|---|---|---|
| 1 | Whether the release that ships Teaching Event Contract v2 must be classified MAJOR (2.0) per VERSIONING_POLICY | **Not an open question** — the policy explicitly lists "Integration event contract changes" under Major (2.0). This is a release-classification consequence, established by evidence. |
| 2 | Whether the v2 catalog re-freeze should record a release-version reference | Not established by evidence; a documentation choice for the implementation act, not a versioning-relationship question. |
| 3 | Whether the unimplemented outbox (TEACH-002 §Event Storage) changes any versioning conclusion | No — storage is transport, not version; outbox absence does not affect versioning dimensions. |

No open question affects the independence finding.

---

## 9. Final Governance Finding

**RESOLVED — INDEPENDENT VERSIONING**

The Teaching `event_version` is an **independent versioning dimension** from the EduNova release SemVer. [CERTIFIED EVIDENCE]

Exact evidence supporting the finding:

1. **Two authoritative artifacts govern two different version fields.** TEACH-002 governs the per-event `event_version` (payload-relative rules, frozen 2026-07-28); `docs/git/VERSIONING_POLICY.md` governs the application release `vMAJOR.MINOR.PATCH` (change-class rules). Neither artifact references the other's field. [CERTIFIED EVIDENCE]
2. **Explicit interpretative statement.** SK-005 (APPROVED), finding C7: *"Events version their schema, not the aggregate state."* — the repository itself describes `event_version` as a per-event schema dimension, distinct from other versioning. [CERTIFIED EVIDENCE]
3. **Certification-era review.** EVENT_CONSISTENCY_REPORT R11 treats event versioning as an explicit per-event scheme (CloudEvents `specversion` analog), independent of releases. [CERTIFIED EVIDENCE]
4. **Historical practice.** The release scale advanced (10.x project scale; Core 1.0.1) while every event in the platform stayed at v1 — releases and event versions moved independently, with zero counter-examples. [CERTIFIED EVIDENCE]
5. **Zero coupling language.** No repository document connects `event_version` to release numbers (`event_version.*release` = 0 matches). [CERTIFIED EVIDENCE]

**Consequences (evidence-supported):**
- The Teaching Event Contract v2 `event_version` 1 → 2 (added `tenant_id` field) is determined **by TEACH-002's own rule** (added payload field = non-breaking = minor event bump) — independently of any release number.
- The **release** that ships that change is classified **independently** by VERSIONING_POLICY: an integration event contract change falls under **Major (2.0)** release rules, with the RFC → ADR → … → Release process (consistent with ADR-021's freeze gate). This is a release-level consequence, not an event-version rule, and does not couple the numbers.

---

## 10. Impact on Teaching Event Contract v2

| Aspect | Impact |
|---|---|
| `event_version` v1 → v2 for affected events | **Unaffected and supported** — governed solely by TEACH-002 (added field = minor bump). No release-version dependency. |
| Release classification of a release containing the change | Governed by VERSIONING_POLICY — integration event contract change → **Major (2.0)** release rules + RFC/ADR process (already captured in the v2 authorization package §12/§16 as an ADR-021 RFC requirement). |
| Whether release must be v2.0 *because* the event is v2 | **Not established / not required** — no evidence couples the numbers; the release classification derives from the *change class*, not the event version integer. This remains a release-planning decision for the release act, not the event contract act. |
| Teaching V1 certified semantics | Unchanged — this act modifies nothing. |
| Scheduling / Workflow / BCMP-013 | Unchanged — remain HOLD / NOT AUTHORIZED. |

**Boundary respected:** `tenant_id` is NOT implemented. No Teaching event, `DomainEvent`, TEACH-002, VERSIONING_POLICY, ADR, migration, test, or BCMP was modified. The sole output is this resolution report.

---

# FINAL OUTPUT

**EDUNOVA V1 — EVENT VERSIONING GOVERNANCE RESOLUTION**

Baseline:
- HEAD: `fbc6dde` — verified ✅ · Branch: `chore/tech-003-repository-hygiene`
- Working tree: `M PROJECT_STATUS.yaml` (pre-existing, non-Teaching) — Teaching untouched
- Code changes: **0** · Test changes: **0** · Schema/migration changes: **0** · API changes: **0** · Event contract changes: **0** · Versioning policy changes: **0** · ADR created: **0** · BCMP created: **0**

Event versioning evidence:
- `event_version: int = 1` on shared `DomainEvent` base; all 9 Teaching events at v1; zero bumps in repository history
- TEACH-002 (frozen 2026-07-28): payload-relative, self-contained versioning rules; **zero release references**
- SK-005 C7 (APPROVED): "Events version their schema, not the aggregate state"
- EVENT_CONSISTENCY_REPORT R11: per-event explicit versioning scheme (CloudEvents `specversion` analog), implicit v1

Release SemVer evidence:
- `docs/git/VERSIONING_POLICY.md` governs **EduNova ERP vMAJOR.MINOR.PATCH** (application release)
- "Integration event contract changes" listed under **Major (2.0)** — a release-change classification with RFC→ADR process; the policy never references the `event_version` field
- Three further independent scales coexist: project 10.x (CHANGELOG/PROJECT_STATUS), Core Domain 1.0.1, aggregate version ints

Historical precedent:
- Releases advanced (10.x scale) while every event stayed at v1 — independent movement
- Zero event payload changes ever recorded; zero release notes mapping event versions to releases
- No fabricated precedent

Peer-domain evidence:
- Assessment catalog: per-event "Version | 1" · Attendance: no version column · Cross-BC DOMAIN_EVENT_CATALOG: no version column
- No peer ties event versions to releases

Relationship:
- **INDEPENDENT VERSIONING** — two authoritative artifacts govern two different version fields with zero cross-references; SK-005 C7 explicitly classifies event version as a per-event schema dimension; no coupling language exists anywhere

Contradictions:
- **None** — TEACH-002 and VERSIONING_POLICY.md govern different layers; the "integration event contract changes → MAJOR" line is a release classification, not an event-version rule (ADR-021 RFC gate is a process gate, not a version coupling)

Open questions:
- None affecting the independence finding (release-planning classification of the eventual shipping release is a release-act decision, not an event-contract one)

Final classification: **RESOLVED — INDEPENDENT VERSIONING**

Impact on Teaching Event Contract v2:
- `event_version` 1 → 2 remains governed by TEACH-002 (added field = minor bump) — no release dependency
- A release containing the change is classified per VERSIONING_POLICY (Major 2.0 rules, RFC/ADR process) — release dimension, separate
- Nothing implemented; boundaries respected

FINAL VERDICT: ✓
