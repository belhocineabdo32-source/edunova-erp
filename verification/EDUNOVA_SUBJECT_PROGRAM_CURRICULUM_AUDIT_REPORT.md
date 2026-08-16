# EDUNOVA SUBJECT ↔ PROGRAM ↔ CURRICULUM — POST-PHASE-1 DOMAIN & UX AUDIT

**Act:** Audit / analysis only — zero application changes
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0
**Status:** AUDIT COMPLETE · NO IMPLEMENTATION · NO RELATIONSHIP INTRODUCED · NO UX CHANGED

---

## A. Audit Scope
Determine the current and intended relationship between **Subject · Program · Curriculum · Level · Scope** after ADR-044 Phase 1 (Q1–Q3 implemented), with the primary investigation being the **Subject ↔ Program relationship** and the observed UX issue **"Program cannot be edited from the UI."** All claims verified against repository source; governance documents authoritative for ratified decisions.

## B. HEAD / Baseline
`f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0, immutable). Phase 1 applied in the working tree (2,633 backend / 105 frontend tests green). Audit makes no changes.

## C. Source-of-Truth Documents
ADR-044 (§9/§11/§12) · Phase-0 Decision Register (Part B) · Phase-1 completion report · Master Matrix (rows 1–12, §4, A-section, §11) · Master Scenarios · UX Blueprint · Configurable Curriculum & Assessment Model doc · ADR-031/034 (frozen) · ADR-036 (Subjects BC — referenced in subject schemas/entities) · current source (verified below).

## D. Subject Capability
- **A/B.** First-class backend domain: YES — `subjects` table, `app/models/subject.py`, `app/domains/subject/` (aggregate + events + repository contract), `app/infrastructure/persistence/subject/`, `app/application/subject/`, `app/api/v1/subjects.py`, `app/schemas/subject.py`.
- **C. Fields:** id, school_id, tenant_id, code (≤20), name (≤100), description (≤2000), display_order (0–9999), color, icon, is_active (boolean ONLY — no status enum), version, audit timestamps. **No course/curriculum/category/discipline/module/subject-type** (ADR-036 §11 rejected vocabulary — no relationship columns).
- **D. Tenant:** school 1:1, tenant-by-construction (ADR-027), tenant-scoped repositories.
- **E. CRUD endpoints:** `GET /subjects`, `POST /subjects`, `GET /subjects/{id}`, `PUT /subjects/{id}` — **NO DELETE** (ADR-036 R-1: deactivation replaces delete; deactivation guarded 409 when referenced by live enrollments/groups).
- **F. Permissions:** `subjects.view/create/update` (no delete code — seed matrix).
- **G. Services/repositories:** application handlers + tenant-scoped `SqlAlchemySubjectRepository`.
- **H. Frontend:** NO Subject list/create/edit screen, NO route, NO nav item. Subject appears ONLY as a **selector** in GroupForm and EnrollmentForm (`/api/v1/subjects` reference fetch).
- **I. Referenced by:** enrollments.subject_id (FK), groups.subject_id (FK), GroupForm/EnrollmentForm selectors, seed_demo_data (MATH).
- **J. UI create/edit/deactivate:** NOT possible from the UI (no screens/routes/actions).
- **K. Selectable during:** Enrollment ✓ (EnrollmentForm), Group creation ✓ (GroupForm), Admission ✗ (admission carries program_id/level_id only), Program selection — n/a (no Subject→Program link), Lessons ✗ (lesson anchors to group), Assessment ✗ (program_id/level_id/group_id only).
- **L. Subject→Program relationship:** **NONE.** No FK, no M2M, no column either direction (verified: no subject refs in program model/schema/entity; no program refs in subject model/schema/entity).

## E. Program Capability
- **A/B.** First-class domain: `programs` table, `app/models/program.py`, `app/domains/program/entities/program.py`, full application/persistence/API layers.
- **C. Fields:** id, school_id, tenant_id, code (≤20), name (≤100), description (≤255), display_order, is_active (boolean ONLY), version, audit timestamps. **No subject_id; no curricula embedding** (Curriculum is a separate aggregate).
- **D. Tenant:** school 1:1, tenant-scoped.
- **E. CRUD endpoints:** `GET /programs`, `POST /programs`, `GET /programs/{id}`, **`PUT /programs/{id}` (edit EXISTS)**, `DELETE /programs/{id}` (guard: referenced by curricula/enrollments/groups → 409).
- **F. Permissions:** `programs.view/create/update/delete` — **all four exist in the seed** (super_admin + School Admin).
- **G. Frontend:** `ProgramsList` (route `/programs`, nav "Programs") — **list + "Curricula →" drill-down ONLY. No create button, no edit link, no deactivate toggle, no delete, no ProgramForm component, no `/programs/new` or `/programs/:id/edit` route.**
- **H. Gap classification:** Backend = IMPLEMENTED (full CRUD + permissions) · Frontend = **UX_ONLY gap** (list-only; create/edit/deactivate/delete actions absent from the UI although backend + permissions exist). NOT BACKEND_MISSING.
- **I. Why non-editable in UI:** traced — `ProgramsList.tsx` renders only `{p.code} {p.name} Status Curricula →`; `App.tsx` defines no program edit/create routes; no ProgramForm component exists. The Phase-1 minimum UX (per the authorization act: "Program → view Curricula → create/manage Curriculum") deliberately scoped Program management UI out; Program create/edit was never exposed in the frontend (pre-Phase-1 programs were API/reference-managed).

## F. Curriculum Capability (Phase 1 verified)
- **A/B/C.** `curricula` table + `app/models/curriculum.py` + full domain/application/API layers. Fields: id, school_id, tenant_id, **program_id (FK, NOT NULL)**, code, name, description, display_order, is_active, version, audit.
- **D. Tenant:** scoped.
- **E. CRUD:** `GET/POST/PUT/DELETE /curricula` + `GET /curricula?program_id=` filter.
- **F. Permissions:** `curriculum.view/create/update/delete` (added Phase 1).
- **G. Frontend:** CurriculaList + CurriculumForm under `/programs/:programId/curricula` (create/edit/delete), "Levels →" drill-down.
- **H. Program → Curriculum filtering:** YES — backend `?program_id=` + frontend cascade.
- **I. Uniqueness:** `uq_curriculum_code_per_program` (per program).
- **J. Delete guard:** curriculum with levels → 409.
- **K. Subject relationship:** **NONE** — no subject reference anywhere in the Curriculum stack (verified).

## G. Level Capability (Phase 1 verified)
- **A.** `levels` table + `app/models/level.py` + domain/application/API.
- **B/C.** Fields: id, school_id, tenant_id, **curriculum_id (FK NOT NULL)**, code, name, description, display_order, is_active, version, audit.
- **D.** `program_id` **removed as reported** (verified: no program_id column in the model/table; `uq_level_code_per_curriculum`).
- **E. Uniqueness:** code unique per curriculum.
- **F. CRUD:** `GET/POST/PUT/DELETE /levels` + `?curriculum_id=` filter; PUT can reparent within tenant.
- **G. Frontend hierarchy:** LevelsList + LevelForm under `/curricula/:curriculumId/levels`; business-form selectors cascade Program → Curriculum → Level (GroupForm/LessonForm/AssessmentForm/EnrollmentForm/AdmissionForm) — Level is displayed beneath its Curriculum ✓.
- **H. MAS-style values expressible:** YES — MAS Level 1–12 etc. are tenant-configured Level codes/names under a curriculum (no enums).
- **I. CEFR:** NOT implemented — remains optional metadata direction only (Q13 DECIDED-not-implemented) ✓.

## H. Scope Capability (Phase 1 verified)
- **A/B/C.** `scopes` table + `app/models/scope.py` + domain/application/API; fields id, school_id, tenant_id, **level_id (FK NOT NULL)**, code, name, description, display_order, is_active, version, audit.
- **D/E/F.** CRUD `GET/POST/PUT/DELETE /scopes` + `?level_id=` filter; permissions `scopes.*`; frontend ScopesList + ScopeForm under `/levels/:levelId/scopes`.
- **G. Uniqueness:** `uq_scope_code_per_level`.
- **H. unit_number separation:** CONFIRMED — lesson `unit_number` (`app/api/v1/lessons.py`, LessonCreate optional int) is untouched and is NOT the Scope domain; the Scope entity explicitly documents the distinction. Scope = academic curriculum scope (Level → 0..N); unit_number = a lesson labeling field.

## I. Subject ↔ Program Relationship (primary investigation)
1. **Is Subject → Program represented?** NO direct representation anywhere (models/schemas/DTOs/repositories/endpoints/seeds/frontend — verified).
2. **If no, how are they associated operationally?** **CONTEXTUALLY, through operational rows that carry both FKs independently:**
   - `enrollments`: subject_id + program_id + level_id (three independent FK columns)
   - `groups`: subject_id + program_id + level_id
   - Group creation VALIDATES subject, program, level each same-tenant + level↔program consistency (via Level → Curriculum → Program) — **but nothing validates subject↔program compatibility**.
3. **Direct or contextual?** CONTEXTUAL ONLY. Subject and Program are independent reference domains; any pairing (English + Family and Friends) exists only as the values chosen together on an enrollment/group row.
4. **Does the architecture permit English→F&F, English→Beehive, French→Édito, French→Imagine?** YES — structurally unconstrained: any subject can be paired with any program on an enrollment/group (no validation layer restricts the combination).
5. **Does the repository enforce/validate that relationship?** **NO.** The only academic-context validations are: parents same-tenant, level↔program consistency (Level→Curriculum→Program), subject same-tenant. There is no subject↔program pairing rule (no governance decision defines one; Q1–Q17 did not cover it).

## J. Program → Curriculum Relationship
RATIFIED Q1 + IMPLEMENTED: Program → 0..N Curriculum; `curricula.program_id` NOT NULL; uniqueness per program; API + UI drill-down; delete guard via curricula (Program delete now fires when curricula exist). Verified ✓.

## K. Curriculum → Level Relationship
RATIFIED Q2 + IMPLEMENTED: Curriculum → 0..N Level; Level → exactly ONE Curriculum (`curriculum_id` NOT NULL); per-curriculum code uniqueness; program_id removed; validators resolve Level → Curriculum → Program. Verified ✓.

## L. Level → Scope Relationship
RATIFIED Q3 + IMPLEMENTED: Level → 0..N Scope; Scope → exactly ONE Level (`level_id` NOT NULL); per-level code uniqueness; lesson unit_number untouched. Verified ✓.

## M. Enrollment Usage
`enrollments` rows carry: **subject_id + program_id + level_id** (+ group_id optional, level_code/level_name snapshots). No curriculum_id, no scope_id on enrollments (Curriculum is reached via Level). Multi-program registration per subject is the ratified BD-028 shape.

## N. Group Usage
`groups` rows carry: **subject_id + program_id + level_id** (+ capacity/status/branch). No curriculum_id/scope_id. Group creation requires the three references and validates them (same-tenant + level↔program via curriculum). **The historical example "English → Family and Friends → Level → Group" is representable**: English (subject) + Family and Friends (program) + a Level under that program's curriculum → group row with subject_id+program_id+level_id. The pairing is contextual — no subject↔program FK.

## O. Admission Usage
`admission_requests` carry: **program_id + level_id** (reference identity only — no snapshots, R-2). **No subject_id.** Validation: program/level same-tenant + level↔program consistency (via curriculum). Subject is not part of the admission request shape.

## P. Assessment Usage
`assessments` carry: **program_id + level_id** (+ group_id optional, roster student_ids). **No subject_id, no curriculum_id, no scope_id.** Validation: program/level same-tenant + level↔program via curriculum + group/students same-tenant. Assessment is anchored at Program+Level (ADR-034 shape), not at Subject.

## Q. Frontend Configuration UX (current map)
| Item | Visible? | List | Create | Edit | Deactivate | Delete | Search/Filter | Permission | Backend |
|---|---|---|---|---|---|---|---|---|---|
| **Subjects** | ✗ (no nav/screen) | ✗ | ✗ | ✗ | ✗ | ✗ | — | subjects.* exist | IMPLEMENTED (CRUD) |
| **Programs** | ✓ (nav "Programs") | ✓ | ✗ | ✗ | ✗ | ✗ | — | programs.* exist | IMPLEMENTED (CRUD) |
| **Curricula** | ✓ (under Programs) | ✓ | ✓ | ✓ | ✓ (is_active) | ✓ | program filter | curriculum.* | IMPLEMENTED |
| **Levels** | ✓ (under Curricula) | ✓ | ✓ | ✓ | ✓ (is_active) | ✓ | curriculum filter | levels.* | IMPLEMENTED |
| **Scopes** | ✓ (under Levels) | ✓ | ✓ | ✓ | ✓ (is_active) | ✓ | level filter | scopes.* | IMPLEMENTED |

The UI exposes the Phase-1 chain (Program → Curriculum → Level → Scope) but **Subjects and Program-editing are absent from the UI** while fully supported by the backend.

## R. Program Editability Investigation (user-observed: "Program cannot be edited from the UI")
- **PUT/PATCH available?** YES — `PUT /programs/{program_id}` (app/api/v1/programs.py, `programs.update`).
- **Permission available?** YES — `programs.update` in the seed matrix (super_admin + School Admin).
- **Frontend action missing?** YES — `ProgramsList.tsx` renders no Edit link/button; `App.tsx` has no `/programs/:programId/edit` route; no `ProgramForm` component exists.
- **Intentionally blocked?** Not by code — the Phase-1 authorization scoped the minimum UX to Program → view Curricula → manage Curriculum; Program create/edit UI was simply never built (pre-Phase-1 and Phase-1 acts did not include a ProgramForm). No governance act prohibits Program editing.
- **Delete guard?** YES — backend `DELETE /programs/{id}` → 409 when referenced by curricula/enrollments/groups (frontend has no delete action anyway).
- **Active/inactive lifecycle?** YES — `is_active` boolean via PUT (backend; no UI toggle).
- **UI hiding the action?** No permission-gating hides it — the component simply has no action markup.
- **Route/component omission?** YES — confirmed omission.
- **Classification: UX_ONLY.** Backend and permissions fully support edit/create/deactivate; only the UI action/route is missing. NOT BACKEND_MISSING, NOT governance-blocked.

## S. Gap Classification
- **SUBJECT:** Backend = IMPLEMENTED (CRUD, no delete by design) · Frontend = **UX_ONLY gap** (no list/create/edit screen; selectors only) · Gap = UX_ONLY (Subject admin UI missing).
- **PROGRAM:** Backend = IMPLEMENTED (full CRUD) · Frontend = **UX_ONLY gap** (list + drill-down only; no create/edit/deactivate/delete actions) · Gap = UX_ONLY.
- **CURRICULUM:** Backend = IMPLEMENTED · Frontend = IMPLEMENTED (list/create/edit/delete) · Gap = none.
- **LEVEL:** Backend = IMPLEMENTED · Frontend = IMPLEMENTED · Gap = none.
- **SCOPE:** Backend = IMPLEMENTED · Frontend = IMPLEMENTED · Gap = none.
- **Subject ↔ Program relationship:** NOT REPRESENTED (no FK/M2M/validation) — **not a gap per se**: no ratified governance decision requires it. If a subject↔program pairing rule is desired (e.g., "English only under Family and Friends"), that is a **GOVERNANCE_REQUIRED** future decision, not an implementation defect.

## T. Seed/Data Evidence
`seed_demo_data.py`: Subject **MATH** ("Mathematics") + Program **PRG-B1** ("Beginner Track") + Curriculum **CUR-B1** ("Beginner Curriculum") + Level **L1** + Group **G-A1** (subject_id=MATH, program_id=PRG-B1, level_id=L1). The seed demonstrates a subject+program combination **contextually on the group/enrollment rows** — there is no seeded Subject→Program mapping entity. No English/F&F or French/Édito example data exists in seeds (illustrative examples only per governance).

## U. Governance Consistency
- Q1–Q3 implemented exactly as ratified (Program→Curriculum→Level→Scope chain) — no reinterpretation.
- **Subject was NOT replaced by Program** in the backend: Subject and Program remain separate first-class domains with distinct tables/permissions/semantics (Subject = what is taught; Program = teaching program/method — the ADR-036 Subjects BC and Program BC are distinct). 
- **Potential semantic/UX issue documented (not fixed):** the Phase-1 UI hierarchy begins at "Programs" and has **no "Subjects" entry point**, and the frontend labels "Program" where governance semantics could read as "teaching program/method". Because Subjects are invisible in the configuration UI while Programs are visible-but-not-editable, a user could reasonably read the UI as "Program = the academic subject" — a semantic ambiguity that the audit records as a UX/governance observation (resolution requires a separate decision; NOT implemented here).
- ADR-044 §9's subject-related questions (Q15 non-language programs; detailed subject models) remain DECIDED-not-implemented; ADR-036 rejected vocabulary (course/subject-category/discipline) is preserved.

## V. Contradictions
- Master Matrix rows 1–2 record the superseded "Program owns Levels" (BD-001/BR-061) as EXISTING·IMPLEMENTED — **superseded by Q2** (Level → exactly ONE Curriculum → Program). The matrix §11 rows already mark Q2 IMPLEMENTED; rows 1–2 are historical record (not rewritten in this audit — append-only convention). This is a documented historical supersession, not an active contradiction.
- No active contradiction found between ADR-044/Phase-0/Phase-1 and the audited source for the Q1–Q3 chain.
- Subject↔Program: no governance document defines a pairing rule; absence of the relationship is consistent with all ratified decisions (nothing claims it exists).

## W. Recommended Next Governance/Implementation Act (NOT executed)
1. **UX_ONLY (Subject admin UI + Program edit UI):** a future implementation act could add SubjectsList/SubjectForm + ProgramForm (create/edit/deactivate) following the Phase-1 screen patterns — requires explicit authorization.
2. **GOVERNANCE_REQUIRED (Subject ↔ Program pairing):** if the business wants "Subject = what is taught, Program = the teaching method used FOR that Subject" enforced (e.g., English→F&F only), a new governance decision must define the pairing rule (1:N? validation at enrollment/group? per-tenant config?); then a separate implementation act. Currently the model is intentionally unconstrained — pairing is contextual on enrollment/group rows.
3. **Semantic/UX clarification:** a governance note or future UI copy decision to make the Subject-vs-Program distinction visible (Subjects entry in the configuration UI).

## X. Explicit Non-Changes
NO Subject/Program/Curriculum/Level/Scope modification · NO Subject→Program FK · NO Program→Subject FK · NO Enrollment/Group/Admission/Assessment change · NO RBAC change · NO migration · NO API · NO frontend change · NO menu item · NO permission change · NO seed change · NO report-driven fixes. Only this report + append-only state records (below).

## Y. Final Status

# EDUNOVA SUBJECT ↔ PROGRAM ↔ CURRICULUM AUDIT = COMPLETE

**No application implementation performed.**
**No new relationship introduced.**
**No UX changed.**
**No migration created.**
**No permissions changed.**
**Phase 1 Q1–Q3: PRESERVED**
**Q4–Q17: PRESERVED AS RATIFIED / DECIDED**
**Subject semantics: AUDITED** (first-class domain, no Program link, no admin UI)
**Program semantics: AUDITED** (first-class domain, full backend CRUD, UX_ONLY edit gap)
**Curriculum semantics: AUDITED** (Q1 implemented, no Subject link)
**Program editability: AUDITED** (backend + permission exist; UI action missing → UX_ONLY)
**Frontend gaps: CLASSIFIED** (Subjects admin UI + Program edit UI = UX_ONLY; Subject↔Program pairing = GOVERNANCE_REQUIRED if desired)

**STOP.** Wait for separate authorization before implementing any discovered gap.
