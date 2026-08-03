# Handoff — EduNova ERP

---

## Current State

**BCMP-005 — Attendance Domain Modernization IMPLEMENTED (per ADR-032 — awaiting BCMP-005R).** All 6 phases complete: (1) island retirement — `app/domains/attendance/` (27 files) + `app/application/attendance/` + `app/infrastructure/persistence/attendance/` removed after zero-consumer audits, 150 island tests removed, read_repository island contract row removed, 27 framework files retired, `app/application/__init__.py` island export block + 28 dead tokens stripped (incl. 4 residual island `Record*` attendance tokens) — retirement baseline **2,257** verified (2,438 − 150 − 4 − 27 exact); (2) additive migration `7b1e5d9c2a83` (`bcmp005_attendance_modernization`) — `attendance_records`/`learning_sessions` + `version` (server_default '1') + `tenant_id` (backfilled from `school_id`, **0 rows → no-op**, 0 mismatches dev PG) + `ix_*_tenant_id`, downgrade drops exactly those, sqlite roundtrip 9/13→7/11→9/13, single head — no new tables/enums/FKs/uniques (`uq_attendance_per_enrollment_session` + `attendancestatus` untouched); (3) production-anchored `app/domains/attendance/` — AttendanceRecord + LearningSession aggregates 1:1 with live tables, **lifecycle = production reality only (NO states, NO transitions)**, status VO = PG `attendancestatus` name-tokens, notes ≤500, **2 events v1** (AttendanceRecorded / LearningSessionCreated) all with tenant_id (+enrollment_id/session_id); (4) `SqlAlchemyAttendanceRecordRepository` (tenant-scoped, version-guarded, leaf delete, duplicate probe) + `SqlAlchemyLearningSessionRepository` (tenant-scoped, version-guarded, delete guard via raw COUNT on `attendance_records` → 409), commit-free, zero-translation mappers restore `_version`+`_base_version`, status column = `postgresql.ENUM(attendancestatus, create_type=False)` (real PG enum type live-verified; VARCHAR(7) on sqlite); legacy `app/models/attendance.py` + `learning_session.py` **retained additively** (+tenant_id/+version); (5) application layer — commands = exactly the legacy surface (CreateLearningSession, RecordAttendance) + 2 queries + 4 handlers, `_LearningSessionReferenceValidator` (same-tenant group → 404) + `_AttendanceRecordValidator` (enrollment/session 404 parity, ACTIVE → 409, group match → 422, duplicate → 409); (6) API cut-over — 4 legacy endpoints (`attendance.py`) re-routed verbatim: URLs, schemas (no version exposed), `attendance.view/create/record` permissions, error map 404/409/422/400, cross-tenant enrollment ownership probe 403, API lowercase tokens ↔ PG name-tokens boundary mapping, **OpenAPI 61 paths**; legacy `AttendanceService` retained additively (zero API consumers, ADR-032 §10). **2,361 tests passing / 0 failing** (G5: 2,257 + 16 + 88 = 2,361; N=88 ≥ 60 ✓), ruff clean, mypy clean (645 files), compileall, configure_mappers, alembic single head `7b1e5d9c2a83`, OpenAPI 61, live-PG smoke (DDD roundtrip / zero-translation / enum name-token / version guard / delete guard / tenant isolation / zero residue). Report: `verification/BCMP-005_IMPLEMENTATION_REPORT.md`. **Next: BCMP-005R independent certification review.**

**Program BC is certified as the EduNova Reference Domain v1.0.** All layers (domain, application, infrastructure, tests, documentation, governance) passed final certification with a score of 9.85/10.

**Admission BC is fully implemented (ADM-003 + ADM-004).** Domain, Application, and Infrastructure layers complete. 152/152 tests passing.

**Group BC is fully implemented (GROUP-002).** Domain, Application, and Infrastructure layers complete. 120/120 tests passing.

**Enrollment BC is fully implemented (ENR-001).** Domain, Application, and Infrastructure layers complete. 94/94 tests passing.

**Enrollment BC modernized (BCMP-002, CERTIFIED 13/13).** ADR-029 domain extension implemented end-to-end: 11-state lifecycle (19 transitions), group-optional create + WAITING_* initial states, stay-active AssignGroup with persisted history, pause/resume, open-enrollment invariant (app + partial unique index); migration `d3e8b5f1a902` applied to dev Postgres (tenant_id/version/level cols + indexes, PG enum +4 members); tenant-scoped `SqlAlchemyEnrollmentRepository`; DDD-backed router (legacy surface + promote/withdraw/fail = 13 paths); legacy `enrollment_service`/schemas removed after zero-consumer audit; legacy model/repo retained for attendance/billing. Reports: `verification/BCMP-002_IMPLEMENTATION_REPORT.md` + `BCMP-002_CERTIFICATION_REPORT.md`.

**BCMP-PROGRAM-001 — Program Governance Review COMPLETE (PASS WITH RECOMMENDATIONS).** Read-only review of both modernization sprints: program healthy, STOP GATE proven, 11 reusable patterns (P1–P11) documented, risk register refreshed (RR-1…RR-10), 8 recommendations (BCMP-002R independent review, mandatory Phase-0 Discovery + independent review for B+C, gates G1–G8, storage-vocabulary freeze, commit-per-sprint). **BCMP-003 UNBLOCKED** (F-02 island resolution first). Report: `verification/BCMP_PROGRAM_001_REVIEW.md`.

**BCMP-003 Discovery COMPLETE (STOP GATE HIT — CRITICAL R-1/R-2).** READ-ONLY Phase 0: production `groups` table verified live (16 cols, PG enum `groupstatus`, uq_group_code_per_school, 4 FKs); pre-existing island layers (`domains/group` + `application/group` + `infrastructure/persistence/group` + `domains/academic/group`) proven fictional — 4 history tables absent from live PG, 11-col vs 16-col, PLANNED vs PLANNING vocab, no tenant field (ADR-027 violation); island 100% unwired; 121 island tests assert fiction. Legacy surface healthy (5 endpoints, permission-gated + tenant-scoped). Report: `verification/BCMP-003_DISCOVERY_REPORT.md`.

**BCMP-004 Discovery COMPLETE (STOP GATE HIT — CRITICAL R-1/R-2).** READ-ONLY Phase 0: production `programs` (11 cols) + `levels` (12 cols) verified live (initial migration `ff5db1e83255`, never touched since; NO version, NO tenant_id, NO status enum — state is boolean `is_active`; per-school `uq_program_code_per_school` + per-program `uq_level_code_per_program`); pre-existing island (`domains/academic` 29 files + `application/program` + `infrastructure/persistence/program`) proven fully fictional — 4 tables (`program_aggregates`/`program_levels`/`book_packages`/`assessment_plans`) absent from live PG, zero tenant anywhere (all 7 events lack tenant_id), fabricated DRAFT/ACTIVE/ARCHIVED lifecycle + activate/archive/restore commands, `sequence_number` vs `display_order`, global vs per-school uniqueness; island 100% unwired; 101 island tests assert fiction on sqlite-only substrate; legacy surface healthy except unguarded DELETE → FK 500 (R-3). Report: `verification/BCMP-004_DISCOVERY_REPORT.md`.

**BCMP-004 — Program Domain Modernization IMPLEMENTED (per ADR-031 — awaiting BCMP-004R).** All 6 phases complete: (1) island retirement — `app/domains/academic/` (29 files) + `app/application/program/` + `app/infrastructure/persistence/program/` removed after zero-consumer audits, 101 island tests removed, 4 read_repository contract entries removed, 29 framework files retired, `app/application/__init__.py` program-export block stripped — retirement baseline **2,289** verified (2,423 − 101 − 4 − 29 exact); (2) additive migration `6c3e8f2a91b4` (`bcmp004_program_modernization`) — `programs.version`+`programs.tenant_id` (backfilled from school_id, 0 mismatches dev PG) + `ix_programs_tenant_id`/`ix_levels_tenant_id`, downgrade drops exactly those, sqlite roundtrip 13→11→13/14→12→14, single head; (3) production-anchored `app/domains/program/` — Program + Level aggregates 1:1 with live tables, **boolean `is_active` only (NO status enum, no transitions)**, ProgramCode/LevelCode ≤20, `apply_update` whitelist + version guard, **6 events v1** (Program/Level × Created/Updated/Deleted) all with tenant_id (+program_id on Level), `LevelId` local / `ProgramId` Shared Kernel (zero SK changes); (4) `SqlAlchemyProgramRepository`/`SqlAlchemyLevelRepository` — tenant-scoped (`_scoped`), unscoped writes refuse, optimistic locking → ConflictError → 409, **delete guards (R-3)** → 409 (Program refs levels/enrollments/groups; Level refs enrollments/groups), commit-free, zero-translation mappers restore `_version`+`_base_version`; legacy `app/models/program.py`+`level.py` **retained additively** (+tenant_id/+version, group precedent); (5) application layer — 6 commands + 4 queries + 10 handlers, `_ProgramReferenceValidator` (per-tenant code uniqueness) + `_LevelReferenceValidator` (parent same-tenant — legacy LevelService parity, read-only); (6) API cut-over — 10 legacy endpoints (`programs.py`/`levels.py`) re-routed verbatim: URLs, schemas (no version exposed), `programs.*`/`levels.*` permissions, error contracts (404/409/400/403) unchanged, **OpenAPI 61 paths**; legacy `ProgramService`/`LevelService` retained additively (zero API consumers, ADR-031 §10). **2,438 tests passing / 0 failing** (G5: 2,289 + 21 framework + 128 new = 2,438; N=128 ≥ 88 ✓), ruff clean, mypy clean (653 files), alembic single head `6c3e8f2a91b4`, OpenAPI 61, live-PG smoke (columns/backfill 0/zero-translation/version guard/delete guard/cleanup). Report: `verification/BCMP-004_IMPLEMENTATION_REPORT.md`. **Next: BCMP-004R independent certification review.**

**ADR-031 — Program Domain Modernization APPROVED (FROZEN).** Resolves all BCMP-004 Discovery findings (R-1…R-8): retire `domains/academic` + `application/program` + `infrastructure/persistence/program` + 101 island tests + 4 read_repository entries + 29 framework files; production-aligned **Program + Level** aggregates (two aggregates, 1:1 with tables; tenant_id; per-school/per-program uniqueness; reference-guarded DELETE → 409); lifecycle = **boolean `is_active` only — NO status enum** (production reality; D1: bool→enum translation infeasible); 6 events v1 (Program/Level × Created/Updated/Deleted) all with tenant_id (+program_id on Level events); additive migration `bcmp004_program_modernization` (version + tenant_id + ix on both tables, backfill from school_id, downgrade drops exactly those); **vocabulary freeze** (forbidden: DRAFT/ACTIVE/ARCHIVED, sequence_number, book_package, assessment_plan, uq_program_ddd_code, Activate/Archive/Restore…); NO ACL (zero-translation mapper); legacy `ProgramService`/`LevelService` single-writer until cut-over; baseline **2,423 − 101 − 4 − 29 + F + N (N ≥ 88)**; OpenAPI stays 61 (10 legacy endpoints re-routed, no additive endpoints); **BCMP-004 UNBLOCKED**. ADR: `docs/architecture/adr/ADR-031-program-domain-modernization.md`.

**BCMP-004AR — Focused Independent Review COMPLETE (PASS — BCMP-004 CERTIFIED).** All BCMP-004R findings closed: F-1 (ruff E741 `l→lvl` rename) → `ruff check app/` clean; F-2 (26 dead `__all__` tokens removed — 0 forbidden/0 program-level tokens in `app/application/__init__.py`; runtime unchanged, zero consumers); F-3 (implementation report synchronized with migration source `server_default "''"` retained + ruff history). All gates re-executed: **2,438 passed/0 failed** (identical regression), mypy 653 files, compileall, configure_mappers, OpenAPI 61 paths, single alembic head `6c3e8f2a91b4`. 0 new findings; N-1 (group-era dead `__all__` tokens, 33) documented as INFO — out of scope. Report: `verification/BCMP-004AR_CERTIFICATION_REVIEW.md`. **BCMP-004 → CERTIFIED; BCMP-005 UNBLOCKED per roadmap (awaiting its own Discovery).**

**BCMP-005 Discovery COMPLETE (STOP GATE HIT — CRITICAL R-1/R-2/R-3).** READ-ONLY Phase 0: production `attendance_records` (7 cols) + `learning_sessions` (11 cols) verified live (initial migration `ff5db1e83255`, never touched since; NO version, NO tenant_id; status = PG enum `attendancestatus` PRESENT/LATE/ABSENT/EXCUSED; `uq_attendance_per_enrollment_session`; 0 rows both tables); pre-existing island (`domains/attendance` 27 files + `application/attendance` + `infrastructure/persistence/attendance` — 36 tracked files, commit `c5cf391`) proven fully fictional — 3 tables (`attendance_sessions`/`attendance_entries`/`attendance_entry_history`) absent from live PG, zero tenant at any layer (all 11 events lack tenant_id), fabricated RECORDING/PUBLISHED/CORRECTED lifecycle + lock/unlock + correction history + lesson-consumption derivation (`make_up_lesson_id`/`LessonConsumed`), `lesson_id`+`student_id` grain vs production `session_id`+`enrollment_id`; `learning_sessions.lesson` free-text has **no join key** to `lessons.id` (BCMP-001) — ADR-028's ACL lesson bridge unconstructible; island 100% unwired (no router/DI/subscribers); 150 island tests assert fiction on sqlite-only substrate; legacy surface healthy (4 endpoints, permission-gated + tenant-scoped; **zero tests**). Report: `verification/BCMP-005_DISCOVERY_REPORT.md`.

**ADR-032 — Attendance Domain Modernization APPROVED (FROZEN).** Resolves all BCMP-005 Discovery findings (R-1…R-8): retire `domains/attendance` + `application/attendance` + `infrastructure/persistence/attendance` + 150 island tests + read_repository row; production-aligned **AttendanceRecord + LearningSession** aggregates (two aggregates, 1:1 with tables; tenant_id = school_id zero translation; status = PG `attendancestatus` name-tokens; per-(enrollment, session) uniqueness `uq_attendance_per_enrollment_session`; legacy-parity invariants — enrollment ACTIVE 409, enrollment↔session group match 422, same-tenant ownership 404, duplicate 409; delete guard: LearningSession referenced by attendance_records → 409); **lifecycle = production reality only — NO states, NO transitions** (island RECORDING/PUBLISHED/CORRECTED + lock/correction/history/consumption REJECTED); 2 events v1 (AttendanceRecorded / LearningSessionCreated) all with tenant_id + enrollment_id/session_id; **cross-BC contract ratified** — attendance anchors to `learning_sessions` (not `lessons`; re-anchor only via future teaching ADR), frozen reader of enrollments/groups, identity via ICurrentUser only; addictive migration `bcmp005_attendance_modernization` — version + tenant_id (backfill from school_id, 0 rows → no-op) + ix on both tables, downgrade drops exactly those, no new tables/enums/FKs/unique indexes; **vocabulary freeze** (forbidden: attendance_sessions/entries/history, SessionAttendance, RECORDING/PUBLISHED/CORRECTED, lock/correction, lesson_consumption, make_up_lesson_id, lesson_id/student_id as attendance keys); **NO ACL** (structural incompatibility — lesson bridge unconstructible; zero-translation mapper); legacy `AttendanceService` single-writer until cut-over (4 endpoints re-routed, OpenAPI stays 61); **supersedes ADR-028 §4/§5/§10 attendance rows**; baseline **2,438 − 150 − r + F + N (N ≥ 60)**; **BCMP-005 UNBLOCKED**. ADR: `docs/architecture/adr/ADR-032-attendance-domain-modernization.md`.

**BCMP-003R — Independent Certification Review COMPLETE (PASS — ZERO FINDINGS).** BCMP-003 certified by independent review. READ-ONLY discipline held (only the review file created). Every ADR-030 clause re-verified from live committed source `78c854a`: catalog, lifecycle matrix (6-state, exact PG name-tokens), 4 events with tenant_id, additive migration `1f2e9a40c5d1` (roundtrip re-run: 18→16→18 cols), NO ACL (zero-translation mapper), island retirement verified at HEAD (0 island files, fixture on Enrollment/Lesson). All gates re-executed green: 2,423 passed, ruff/mypy clean, OpenAPI 61 paths, single alembic head = dev current, live-PG smoke, domain-freeze diff empty. 3 INFO observations (O-1…O-3, non-blocking). No corrective sprint triggered. Report: `verification/BCMP-003R_CERTIFICATION_REVIEW.md`.

**BCMP-003 — Group Domain Modernization IMPLEMENTED (per ADR-030), CERTIFIED by BCMP-003R.** All 6 phases complete: (1) island retirement — `domains/group` + `application/group` + `infrastructure/persistence/group` + `domains/academic/group` deleted after zero-consumer audits, 121 island tests removed, read_repository fixture rewritten, `app/application/__init__.py` exports cleaned; (2) additive migration `1f2e9a40c5d1` — `groups.version` (ConcurrencyToken) + `groups.tenant_id` backfilled from `school_id` (0 mismatches on dev PG, 2 production rows preserved) + `ix_groups_tenant_id`, no new tables/enums, roundtrip verified, single head; (3) production-anchored `app/domains/group/` — 6-state lifecycle (PG `groupstatus` NAME-tokens, ratified matrix, COMPLETED→ARCHIVED, ARCHIVED terminal), 4 events (Created/Updated/StatusChanged/Deleted) all with `group_id`+`tenant_id`, min≤max capacity invariant, `is_active` plain attribute, zero Shared Kernel changes; (4) `SqlAlchemyGroupRepository` — tenant-scoped (`_scoped`), unscoped writes refuse, optimistic locking → ConflictError → 409, delete guard over 4 reference tables (incl. `enrollments.current_group_id`) → 409, commit-free, zero-translation mapper restores `_version`+`_base_version`; (5) application layer — 4 commands + 2 queries + 6 handlers (Result/Failure, NOT_FOUND/CONFLICT/INVALID_STATE/VALIDATION), legacy-parity `_ReferenceValidator` (same-tenant refs + level↔program consistency); (6) API cut-over — 5 legacy endpoints verbatim + additive `POST /groups/{id}/status` (OpenAPI 61 paths), permission-gated + tenant-isolated (403 ownership probe), error mapping 404/409/422/400. **2,423 tests passing** (2,496 − 121 − 8 − 35 + 91), ruff clean, mypy clean (659 files), alembic single head `1f2e9a40c5d1` = dev current, live-PG smoke passed. Report: `verification/BCMP-003_IMPLEMENTATION_REPORT.md`. **Next: BCMP-003R independent certification review.**

**ADR-030 — Group Domain Modernization APPROVED.** Resolves the STOP GATE: production-aligned Group catalog ratified (1:1 with live `groups` table, tenant_id=school_id zero translation), 6-state lifecycle (PG `groupstatus` name-tokens; transition matrix + rejected transitions; additive `TransitionGroup` = POST /groups/{id}/status), 4 events with tenant_id, additive schema (version + tenant_id + index only), delete-guard → 409, **no ACL** (zero-divergence), **island retirement approved** (baseline 2,496−121+TBD), legacy single-writer until cut-over. **BCMP-003 UNBLOCKED.** ADR: `docs/architecture/adr/ADR-030-group-domain-modernization.md`.

**BCMP-002R — Independent Certification Review COMPLETE (PASS WITH FINDINGS).** Live re-verification of BCMP-002: runtime chain, ADR-029 catalog (exact except F-1/F-2), migration roundtrip, all gates re-run. 2 MEDIUM + 4 LOW findings. Report: `verification/BCMP-002R_CERTIFICATION_REVIEW.md`.

**BCMP-002A — Findings Resolution COMPLETE (6/6 RESOLVED).** F-1: `EnrollmentPaused`/`EnrollmentResumed` carry `tenant_id` (§7.3). F-2: promote/transfer/fail **re-enrollment removed** (STOP determination — terminal-only per ADR-029 §7.2/§6.2; legacy HEAD had no such endpoints). F-3: `remove()` tenant-scoped; all writes refuse unscoped repos. F-4: `list_assignments()` tenant-scoped. F-5: all 12 events exported. F-6: report counts/vocabulary corrected. Report: `verification/BCMP-002A_IMPLEMENTATION_REPORT.md`.

**Assessment BC is certified (ASM-003 + ASM-004 + ASM-005).** Domain, Application, and Infrastructure layers complete. All 129 tests passing (86 domain + 27 application + 16 infrastructure). Score: 9.70/10.

**Teaching & Attendance BC Discovery complete (TEACH-000).** Two separate Bounded Contexts recommended:
- **Teaching BC** (Core Domain) — aggregate: Lesson, 5-state lifecycle, 15 BRs, 9 events, 3 policies.
- **Attendance BC** (Supporting Domain) — aggregate: SessionAttendance, entity: AttendanceEntry, 3-state lifecycle, 11 BRs, 7 events, 3 policies.

**Teaching BC Architecture Review complete (TEACH-001).** Architecture CERTIFIED across all 9 reviews. Key decisions: Lesson as sole aggregate (flat, no entities), per-student progress/homework/outcomes removed from Teaching BC scope, existing code (TeachingProgress, LevelProgress, UnitProgress, CurriculumProgress, Homework, LearningOutcome) to be refactored in TEACH-002. Traceability: 100% (15 BRs → 3 policies → 1 aggregate → 2 VOs → 9 events).

**Teaching BC Blueprint Stabilization complete (TEACH-002).** Blueprint FROZEN, implementation-ready. All components frozen: 15 BRs, Lesson aggregate, LessonStatus/LessonNumber VOs, 9 events (6 internal + 3 integration), 3 policies, 5-state state machine, 12 KPIs. Legacy migration plan documented (4-phase: Scaffold → Wire Domain → Remove Legacy → Integration).

**Teaching BC Domain Layer implemented (TEACH-003).** 92 domain tests passing. Lesson aggregate with 6 lifecycle methods (create, begin, complete, cancel, postpone, reschedule, replace_teacher), milestone detection via `_check_milestones()`.

**Teaching BC Application & Infrastructure implemented (TEACH-004).** 8 commands, 6 queries, 1 DTO, 14 handlers, 1 SQLAlchemy table, mapper, SqlAlchemyLessonRepository. 29 application + 19 infrastructure tests passing.

**Teaching BC Verified & Certified (TEACH-005).** Score: 9.85/10. Zero defects found. 140/140 tests passing. Ruff clean. Mypy clean.

**Attendance BC Business Discovery complete (ATT-000).** Supporting Domain — aggregate: SessionAttendance, 1 entity (AttendanceEntry), 4 VOs (AttendanceStatus, AttendanceEntryStatus, LateMinutes, AbsenceReason), 18 BRs, 9 events, 5 policies, 3-state lifecycle (RECORDING → PUBLISHED → CORRECTED → re-PUBLISHED). Teacher marks attendance (primary); Admission handles exceptions (per ADR-021). Cross-domain: reads Teaching BC (lesson ref) and Enrollment BC (students); emits to Finance BC (future) and Admission BC.

**Attendance BC Certified (ATT-005).** Score: 100/100. All 20 BRs, 5 VOs, 11 events, 6 policies implemented. 3 event payload defects (missing fields) found and fixed during verification. 149/149 tests passing (105 domain + 30 application + 14 infrastructure). Ruff clean. Mypy clean (36 source files).

**Finance BC Business Discovery complete (FIN-000).** Supporting Domain — 38 business rules (BR-FIN-001 to BR-FIN-038), 12 business processes, 5 financial lifecycles, 7 policies (31 parameters), 10 open questions. Zero boundary violations across all 5 integrated BCs (Enrollment, Group, Attendance, Assessment, Program). 2 aggregate roots identified from existing implementation: Invoice (7-state billing lifecycle) and Study Contract (3-state lifecycle). Next: FIN-001 Architecture Review.

**Finance BC Domain Layer fully implemented (FIN-003).** Old FIN-000 aggregates (Invoice, StudyContract) replaced with BillingAccount and CashSession. 12 value objects, 7 exceptions, 31 domain events (16 internal + 7 integration + 8 consumed), 9 child entities, 2 aggregate roots, 2 repository ABCs, 1 domain service (FinanceDomainService), 5 active policies (BillingPolicy, DiscountPolicy, RefundPolicy, CashSessionPolicy, AuditPolicy). 47 invariants (INV-FIN-001–047) enforced in aggregates. All state machines enforced: PaymentRequest 7-state, CashSession 6-state, BillingAccount 3-state, Outstanding 5-state, Credit 4-state. FinanceDomainService orchestrates cross-entity billing workflows. Ruff clean, mypy clean.

**Domain Purity Gate passed (IG-001).** All 12 reviews completed. Verdict: PASS WITH NOTES. 3 minor notes (INV-FIN-026 variance escalation gap, INV-FIN-019 session uniqueness, INV-FIN-015 reference validation) — none block FIN-004. Full report: `governance/DOMAIN_PURITY_REPORT.md`.

**Invariant Enforcement Review passed (IG-002).** All 47 invariants classified and documented. 30 Internal, 8 Precondition, 5 Cross-BC, 4 Infrastructure. 36 Domain-layer enforcements, 5 Application, 4 Infrastructure, 2 Value Object. Zero duplicate enforcement. Zero ownership leakage. 2 gaps found (INV-FIN-026 low, INV-FIN-047 low). Full report: `governance/INVARIANT_ENFORCEMENT_REPORT.md`.

**Finance BC Application & Infrastructure Layer completed (FIN-004).** 18 command handlers, 5 query handlers, 1 application service, 7 SQLAlchemy tables, 2 mappers, 2 repository implementations (SqlAlchemyBillingAccountRepository, SqlAlchemyCashSessionRepository). All Teaching BC patterns followed. Ruff clean, mypy clean. Cross-aggregate flows (RecordPayment → CashMovement) implemented. Gateways defined for GroupPrice and Enrollment. Tables registered in SQLAlchemy metadata. **FIN-004A gap closure**: ApplyDiscountHandler now validates via DiscountPolicy (INV-FIN-047) before aggregate invocation. Remaining gaps = 0. Next: FIN-005 test suite, FIN-006 API endpoints.

**Event Consistency Review completed (IG-003).** All 31 events (16 internal + 7 integration + 8 consumed) verified across 12 reviews. Verdict: PASS WITH NOTES (8 minor findings). Event model is consistent, deterministic, idempotent, cycle-free, duplicate-free, traceable. Full report: `governance/EVENT_CONSISTENCY_REPORT.md`.

**Finance BC Verification & Certification completed (FIN-005).** All 12 certification reviews performed. Verdict: **NOT CERTIFIED**. All structural layers (domain, application, infrastructure) are complete with clean quality gates (ruff 0, mypy 0, no circular imports, 81 source files). Implementation is fully traceable from BRs through to tables. However, **zero test cases exist** (0 tests across all layers) — every other certified BC has 120–149 tests. Finance BC cannot be certified without a test suite. **FIN-005.1** created as next task to write ~160+ tests, then re-certify.

**Finance BC Gap Closure completed (FIN-005A).** INV-FIN-026 (variance threshold escalation) closed. `CashSession.close()` now accepts `variance_threshold` param and emits `CashVarianceExceeded` when `abs(variance) > threshold`. `CloseCashSessionHandler` injects `CashSessionPolicy`. `CashVarianceExceeded` event registered at FIN-EVT-16 in event catalog. All remaining FIN-005 known gaps closed. Next: FIN-005.1 test suite.

**Finance BC Production Defect Fix completed (FIN-006A).** Missing `get()` method in `SqlAlchemyBillingAccountRepository` and `SqlAlchemyCashSessionRepository` fixed — thin delegation to `get_by_id()`. Discovered during FIN-006 test suite execution (abstract class was uninstantiable).

**Finance BC Test Suite completed (FIN-006).** 207 tests passing across all layers — 133 domain, 48 application, 21 infrastructure, 5 integration. Covers all 47 invariants, all 18 command handlers, all 5 query handlers, both repository implementations, and 5 end-to-end integration scenarios.

**Finance BC Production Defect Resolved (FIN-006B).** `get_derived_balance()` crashed on negative balance (credit > debit). Root cause: attempted to construct `Money(negative_amount)`. Fix: introduced `Balance` Value Object for signed net position. Money remains strictly non-negative. Three source files changed, one new VO created, 4 regression tests added. 210/210 tests passing (136 domain + 48 application + 21 infrastructure + 5 integration). Zero known production defects. Ruff clean. Mypy clean (88 source files).

**Finance BC Certification Audit completed (FIN-007).** All 12 certification audits passed. Finance BC is **CERTIFIED v1.0**. Business rules: 38/38 implemented. Invariants: 46/46 active enforced and tested. Quality gates: 0 ruff, 0 mypy. Tests: 210/210 passing. Zero known defects. Documentation synchronized. Certification deliverables: `verification/FIN-007_AUDIT_REPORT.md`, `certification/FINANCE_CERTIFICATION_REPORT_FINAL.md`, `verification/FINANCE_RELEASE_CHECKLIST.md`.

**EduNova Core Domain Certification completed (CORE-001).** System-level audit of all 8 Bounded Contexts (Program, Admission, Group, Enrollment, Assessment, Teaching, Attendance, Finance). All 10 audits passed. Verdict: **CERTIFIED WITH NOTES v1.0**. Zero cross-BC code dependencies confirmed. 1,094+ tests passing across all BCs. Event-driven architecture verified with zero cyclic chains. 8 minor notes (documentation gaps, deferred features) — none block release.

**EduNova Core Domain Release Hardening completed (CORE-001A).** All 8 certification notes resolved. 5 Closed (boundary docs, event catalog, traceability index, ADR index, DomainEvent verification), 1 Accepted Risk (BR numbering collision), 2 Deferred to v1.1 (Finance consumed event handlers, Price snapshot/Refund coordination). No implementation changes — documentation and governance only. Verdict: **CERTIFIED v1.0.1**. Known certification notes: 0.

**Core Domain Frozen (ADR-021 ACCEPTED).** ADR-021 establishes the Core Domain Freeze Policy. The 8 certified BCs (Program, Admission, Group, Enrollment, Assessment, Teaching, Attendance, Finance) are now the architectural baseline. Future development occurs around, not inside, the Core Domain. Changes require RFC → Architecture Review → ADR → Implementation → Testing → Certification → Release. Patch (1.0.x): docs, bugfixes, tests, security, infra. Minor (1.x): backward-compatible capabilities. Major (2.0): boundary/ownership redesign.

**Git Repository Hardening completed (GIT-001).** 15 files created (docs/git/*, .github/CODEOWNERS, issue/PR templates, CI/release/docs workflows, standalone ADR-021 document). 4 files updated (README.md, PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md). Branching strategy: GitHub Flow (current), Git Flow (future). CI pipeline: format → lint → types → tests → architecture validation → build. Release process: 6 gates → release notes → signed tag → GitHub Release. No application code modified.

**Shared Kernel — DomainEventDispatcher completed (SK-001).** Created `app/application/domain_event_dispatcher.py` — concrete stateless service that orchestrates commit → pull events → publish. Replaces duplicated `uow.commit()` + `publisher.publish_many(aggregate.pull_events())` across 8 BCs, 50+ handlers. BC-agnostic, Clean Architecture compliant, singleton-safe. 7 unit tests passing. All 268 existing tests backward compatible. Exported from `app/application/__init__.py`. CERTIFIED.

**Repository First Development Policy accepted (GOV-003 / ADR-023).** Every future task must begin with a Repository Audit before any implementation. 9-phase workflow is mandatory (audit → validation → review → gap analysis → plan → implement → test → documentation → certification). Policy saved at `governance/GOV-003-REPOSITORY-FIRST-DEVELOPMENT.md`. Registered in ADR_INDEX.md as ADR-023.

**Shared Kernel — Guard Clauses completed (SK-002).** Created `app/domains/shared/guard.py` — static Guard class with 7 methods: `against_null`, `against_empty`, `against_negative`, `against_zero_or_negative`, `against_null_or_empty`, `against`, `against_invariant`. Raises `ValidationError` (input validation) or `InvariantViolation` (domain invariant). Integrates with existing exception hierarchy. Replaces ~81 ad-hoc `if...raise` patterns across 8 BCs. 24 unit tests passing. All 985 existing tests backward compatible. Exported from `app/domains/shared/__init__.py`. CERTIFIED.

**StronglyTypedId Foundation completed (SK-003A).** Created `app/domains/shared/identifier.py` — generic `Identifier[T]` base class (equality, hashing, str, repr, type-isolated hashing). 17 concrete ID types (PersonId, UserId, RoleId, PermissionId, ProgramId, AdmissionRequestId, EnrollmentId, GroupId, AssessmentId, LessonId, AttendanceId, BillingAccountId, CashSessionId, PaymentRequestId, ScheduleId, WorkflowDefinitionId, WorkflowExecutionId). Each validates via `Guard.against_empty`. ADR-024 registered (Option A: generic Identifier[T] base class). 48 unit tests passing, all 1033 existing tests backward compatible. Exported from `app/domains/shared/__init__.py`. CERTIFIED.

**StronglyTypedId Pilot Migration completed (SK-003B).** Enrollment BC fully migrated from `AggregateRoot[str]` to `AggregateRoot[EnrollmentId]`. First production validation of Identifier[T] framework. 24 files modified across domain (aggregate, events, entities, service, policies, repository), application (commands, queries, handlers), infrastructure (mapper, repository), and tests. All 94 Enrollment tests + 1033 full regression tests passing. Schema unchanged (`String(36)` columns). DTOs serialize `id` as `str`. Zero cross-BC changes. CERTIFIED.

**IIdGenerator Foundation completed (SK-007).** Created `app/domains/shared/id_generator.py` — abstract `IIdGenerator` interface (ABC with `new_id(type[I]) -> I`) and `UuidIdGenerator` implementation (UUID4-based, thread-safe, stateless). Domain now depends on an abstraction for identifier generation, removing UUID generation from domain code. 24 tests passing (type, uniqueness, format, all 17 subtypes, concurrent, invalid type). Zero existing code modified. CERTIFIED.

**ICurrentUser Foundation completed (SK-004A).** Created `app/domains/shared/current_user.py` — `ICurrentUser` ABC (11 properties/methods), `AnonymousIdentity` (frozen dataclass, unauthenticated, all checks return False), `SystemIdentity` (frozen dataclass, is_system=True, all permission/role checks return True). 24 tests covering behavior, authentication state, role/permission evaluation, equality, immutability, polymorphic dispatch. No BC modified. No infrastructure, no FastAPI, no JWT. Zero breaking changes. CERTIFIED.

**AuditInfo Foundation completed (SK-006A).** Created `app/domains/shared/audit_info.py` — `AuditInfo` frozen Value Object with 6 fields (`created_at`, `updated_at`, `created_by: UserId | None`, `updated_by: UserId | None`, `deleted_at`, `deleted_by: UserId | None`), `touch()` and `mark_deleted()` methods that return new immutable instances. Framework independent — no time generation, no SQLAlchemy, no FastAPI, no JWT. 34 tests covering creation, equality, immutability, value semantics, UserId integration, touch, mark_deleted, optional fields, and no-time-generation verification. No BC modified. Zero breaking changes. CERTIFIED.

**AuditInfo Pilot Migration completed (SK-006B).** First production deployment of AuditInfo — `AdmissionNote` entity migrated from raw `created_by: str` / `created_at: datetime | None` to `audit_info: AuditInfo | None`. `AdmissionRequest.add_note()` signature changed from `created_by: str` to `created_at: datetime, created_by: UserId | None`. Time generation responsibility moved from domain to application layer. Mapper updated. DTO adjusted. 1115/1115 tests passing, zero regressions.

**AuditInfo Full Rollout completed (SK-006C).** AuditInfo rolled out to all remaining eligible domain entities: `WorkflowDefinition` (Workflow BC), `AssessmentNote` and `AssessmentRecommendation` (Assessment BC). `TimestampMixin` and `AuditMixin` retired from `app/shared/database/base.py` — both were unused (only inherited by `BaseModel` which was itself unused by any model class). SK-006 is now **CERTIFIED**.

**ConcurrencyToken Foundation completed (SK-005A).** Created `app/domains/shared/concurrency_token.py` — frozen `ConcurrencyToken` Value Object in Shared Kernel. Immutable, framework-independent domain abstraction for aggregate versioning. API: `initial()` (version=1), `increment()` (returns new instance), `is_compatible_with(other)` (checks version equality). Validation: `version >= 1` enforced via `Guard.against()`. Follows same composition pattern as `AuditInfo`. Exported from Shared Kernel `__init__.py`. No BC, AggregateRoot, repository, or infrastructure modified. 48 tests passing. Full regression: 1162/1162 passing.

**ConcurrencyToken Pilot Migration completed (SK-005B).** First production deployment of ConcurrencyToken — Enrollment BC migrated from inherited `_version: int` / `_base_version: int` to `_concurrency_token: ConcurrencyToken` / `_base_token: ConcurrencyToken`. Enrollment overrides `version` property (delegates to `_concurrency_token.version`) and `_increment_version()` (uses `ConcurrencyToken.increment()`). Mapper hydrates ConcurrencyToken instances from DB version column. Repository reads `_base_token.version` for optimistic lock. No schema, API, DTO, or test changes needed — `enrollment.version` property preserves the public API. All 936 tests passing (Enrollment 94 + Shared Kernel 48 + 8 domains). Zero regressions. CERTIFIED.

**IReadRepository Foundation completed (SK-008A).** Created `app/domains/shared/read_repository.py` — minimal read-only repository interface `IReadRepository(ABC, Generic[T, TId])` with two methods: `get_by_id(id: TId) -> T | None` and `exists_by_id(id: TId) -> bool`. Follows SK-008 Blueprint (Option A) approved after full audit of all 13 existing repositories confirming `get_by_id` is the only read operation present in 100% of repos. Framework independent (no SQLAlchemy, FastAPI). Synchronous methods matching existing `Repository[T]` convention. 21 tests covering interface definition, generic typing, ABC enforcement, concrete implementations, return types, import/export. 915/915 domain tests passing across all BCs. No BC, aggregate, repository, or infrastructure modified. CERTIFIED.

**IReadRepository Pilot Migration completed (SK-008B).** First production deployment of `IReadRepository` — `EnrollmentRepository` ABC now extends `IReadRepository[Enrollment, EnrollmentId]` in addition to `Repository["Enrollment"]`. Abstract `exists_by_id(id: EnrollmentId) -> bool` added to ABC. Concrete `SqlAlchemyEnrollmentRepository` implements `exists_by_id` with optimized `select(enrollment_table.c.id)` query. `InMemoryEnrollmentRepository` (application tests) updated with `exists_by_id`. Zero breaking changes — `get_by_id` signature preserved, no schema change, no other BC modified. 957/957 tests passing (Enrollment 94 + IReadRepository 21 + all domains). CERTIFIED.

**ConcurrencyToken Full Rollout completed (SK-005C).** All 8 remaining versioned Aggregate Roots migrated from primitive `_version`/`_base_version` ints to `_concurrency_token`/`_base_token` `ConcurrencyToken` Value Objects: Program (academic), AdmissionRequest (admission), Assessment (assessment), SessionAttendance (attendance), BillingAccount + CashSession (finance), Group (group), Lesson (teaching). Each aggregate overrides `version` (delegates to `_concurrency_token.version`) and `_increment_version()` (blueprint Section 4.2 form — increments only `_concurrency_token`; `_base_token` is set exclusively by mapper hydration). 8 mappers hydrate `ConcurrencyToken` from the DB version column via `object.__setattr__`; 8 repositories read `_base_token.version` for optimistic-lock WHERE clauses. No schema, API, DTO, command, event, or aggregate-behavior change. Private `_version` test assertions in teaching, finance, and finance-integration suites replaced with the public `version` property. **Pilot correction:** `Enrollment._increment_version()` was corrected to the blueprint form — the SK-005B pilot reassigned `_base_token` on every increment, corrupting the optimistic-lock baseline when an aggregate is mutated multiple times before one `update()` (reproduced as `ConflictError` in Admission `queue`→`schedule_contact`→`record_contact`). All migration-relevant suites green: 915 domain + 268 application + 135 infrastructure + 5 integration. Full regression: 1318 passed; the only errors are pre-existing legacy `app/models` import-order issues (missing `permissions` table registration, duplicate `payments` table) unrelated to this task.

**Workflow Concurrency Gap Closure completed (SK-005D).** `WorkflowDefinition` (Workflow BC) — the last versioned Aggregate Root — aligned with `ConcurrencyToken`, completing SK-005. Replaced the inherited legacy `_version`/`_base_version` ints with `_concurrency_token`/`_base_token` VOs; overrode `version` (delegates to `_concurrency_token.version`) and `_increment_version()` (blueprint Section 4.2 form). `add_version()`, `publish()`, and `archive()` now call `_increment_version()` — closing blueprint inconsistency C1 (WorkflowDefinition never versioned, leaving mutations unprotected against concurrent overwrites). No infrastructure change required (Workflow BC has no mapper/table — `WorkflowRepository` remains a domain ABC, interface unchanged). No behavior, state-machine, validation, command, event, or DTO change. New `tests/domains/workflow/test_workflow_domain.py` (24 tests) covers version increments (initial=1, per-mutation, sequential multi-mutation, base-token preservation, failed-mutation non-increment), existing workflow behavior (publish/archive/get_active_version/get_version/duplicate guards), and repository ABC contract. Full regression: 1342 passed (+24 new), zero regressions; the 10 remaining errors are pre-existing legacy `app/models` import-order issues.

**IReadRepository Full Rollout completed (SK-008C).** All 12 remaining repository ABCs migrated to `IReadRepository[Aggregate, str]` — ProgramRepository, GroupRepository (academic), AdmissionRepository, AssessmentRepository, AttendanceRepository, BillingAccountRepository, CashSessionRepository, GroupRepository (group), LessonRepository, WorkflowRepository, WorkflowExecutionRepository, ScheduleRepository. Each ABC now extends `Repository["X"]` + `IReadRepository[X, str]` and declares abstract `exists_by_id(id: str) -> bool` (all 12 use `str` IDs; Enrollment is the only strongly-typed-ID repo). All 8 SQLAlchemy implementations (program, group, admission, assessment, attendance, billing_account, cash_session, lesson) gained optimized `exists_by_id` via `select(<table>.c.id)`; all 10 in-memory test repositories gained `exists_by_id` via dict lookup. `get_by_id` signatures preserved — zero breaking changes, no schema change, no aggregate/command/event/DTO/handler change. Workflow, WorkflowExecution, academic Group, and Schedule are domain ABCs only (no infrastructure), so only the interface changed for them. New tests: +52 domain contract tests (`TestDomainRepositoryContracts` — all 13 repos implement `IReadRepository` with correct aggregate/ID parameterization and abstract `get_by_id`/`exists_by_id`) and +8 infra `exists_by_id` persistence tests. Full regression: 1401 passed (+59 new), zero regressions; the 10 remaining errors are pre-existing legacy `app/models` import-order issues. **SK-008 is now CERTIFIED** (SK-008A Foundation + SK-008B Pilot + SK-008C Full Rollout).

**ICurrentUser Application/Infrastructure Integration completed (SK-004B).** The shared kernel's `ICurrentUser` abstraction (SK-004A) is now consumed through the Application and Infrastructure layers via dependency injection, completing SK-004. Created `app/infrastructure/current_user.py` — `InfrastructureCurrentUser` (frozen dataclass implementing `ICurrentUser`) maps framework identity (JWT/CLI claims) to typed domain identifiers (`UserId`, `PersonId`, `RoleId`) exclusively at the infrastructure boundary; factories `anonymous()`/`system()`/`from_claims()` preserve the shared-kernel defaults. Created `app/infrastructure/di/__init__.py` — `CompositionRoot` (register/resolve with `ICurrentUser` pre-bound to anonymous) + `provide_current_user(claims)` DI entry point. Integrated into the application layer: 7 finance command handlers (RecordPayment, ApplyDiscount, IssueRefund, TransferCredit, RecordCashMovement, AuditCashSession, ReconcileCashSession) accept `current_user: ICurrentUser = _ANONYMOUS_USER` constructor injection; new `_actor()` helper resolves audit fields (`received_by`, `recorded_by`, `authorized_by`, `audited_by`, `reconciled_by`) — explicit command value wins, otherwise derived from the injected identity, anonymous falls back to `""` (prior behavior preserved). Zero domain changes; `app/domains/` never imports fastapi/jose/starlette/contextvars/sqlalchemy/flask (23 framework-independence scans pass). New tests: +467 (23 infrastructure current_user + DI, 13 application finance current_user, 431 framework independence). Shared kernel + application: 986/986 passing; full regression 1401 pre-existing tests intact (1845 total passing). **SK-004 is now CERTIFIED** (SK-004A Foundation + SK-004B Integration).

**Shared Kernel API Freeze accepted (ADR-025).** The Shared Kernel public API is formally frozen effective immediately after Shared Kernel v1.1 certification. ADR-025 (`docs/architecture/adr/ADR-025-shared-kernel-api-freeze.md`) covers all 8 certified components — Identifiers/StronglyTypedId (SK-003), AuditInfo (SK-006), ConcurrencyToken (SK-005), ICurrentUser (SK-004), IReadRepository (SK-008), IIdGenerator (SK-007), Guard (SK-002), DomainEventDispatcher (SK-001). Stable contracts: public classes/interfaces/abstract bases, public methods/properties/exports, type parameters, method signatures, inheritance contracts, behavioral contracts. Allowed: bug fixes, performance/documentation improvements, internal refactoring, additional tests, internal/infrastructure optimization, dependency upgrades. Prohibited: any public API surface change, signature/generic change, inheritance-contract change, export change, breaking behavior, framework dependency, interface expansion, semantic change. New components require ALL five conditions (Repository Audit, Blueprint approved, ADR approved, Architectural Review approved, Business justification) — otherwise rejected. Modifications follow the mandatory 8-step process (Audit → Proposal → ADR → Review → Implementation → Regression → Documentation → Certification). Backward compatibility mandatory; breaking changes need a new major architecture version or an ADR-approved migration plan. Non-Goals (not frozen): Infrastructure, Application layer, BC implementations, repository implementations, persistence optimizations, internal algorithms, private helpers, test code, documentation. Zero code changes — governance only. **Shared Kernel Program: COMPLETE.** Future architecture focus: Identity & Access Management. No additional Shared Kernel work unless approved by ADR.

**IAM Architecture Blueprint ready for review (ID-001).** Identity & Access Management architecture sprint (no code changes) produced `ID-001_IAM_BLUEPRINT.md` (BLUEPRINT READY FOR REVIEW). Full repository audit of the legacy auth stack (`app/models/user.py`/`role.py`/`permission.py`/`user_role.py`/`role_permission.py`, `app/core/security.py` pwdlib+JWT HS256, `app/core/config.py` JWT settings, two duplicated `get_current_user` dependencies in `app/core/dependencies.py` + `app/dependencies/auth.py`, `app/repositories/user_repository.py`, `app/api/v1/auth.py`/`users.py`) and the modern reuse surface (Shared Kernel `UserId`/`PersonId`/`RoleId`/`PermissionId`, `ICurrentUser`, `AuditInfo`, `ConcurrencyToken`, `IReadRepository`, `IIdGenerator`, `Guard`, `DomainEventDispatcher`, `InfrastructureCurrentUser.from_claims` + `CompositionRoot` DI, unused `UnauthorizedOperation`). Key findings: no modern IAM domain; no session/refresh persistence (revocation impossible); duplicate auth deps must collapse; SK-004/SK-004B plumbing is ready to replace the legacy auth deps. Aggregate determination: **User** (AR, owns **Credential** entities), **Role** (AR, owns RolePermission), **RoleAssignment** (AR — own lifecycle assign/revoke/delegate/expire), **Session** (AR — hashed refresh-token revocation/rotation), **Permission** = Value Object (`PermissionCode` catalog), **Person** = external reference to Admission BC (ADR-021, NOT an IAM aggregate). 12 architectural decisions (D1–D12) resolve the AUTH-001 open questions: Person stays with Admission; IAM-local ID VOs (`SessionId`/`RoleAssignmentId`/`CredentialId`/`RefreshTokenId`) defined inside `app/domains/identity/` to respect ADR-025's frozen kernel; JWT HS256 + pwdlib Argon2id retained; school-scoped roles; append-only audit table. Authentication: email+password, JWT access (30 min stateless) + hashed refresh sessions (7-day rotation), CLI/system accounts (v1.0); SSO/OAuth2/OIDC/MFA deferred v1.1. Authorization: hybrid RBAC + permission-based (`PermissionCode`) + policy-based (AND logic) + resource/scope, ABAC-ready. Four repository ABCs (`IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository`, `ISessionRepository`) — all extend `Repository` + `IReadRepository` per SK-008; `IPermissionRepository`/`IPersonRepository` deliberately NOT created (VO catalog / external ownership). Migration: ID-002 Domain → ID-003 Application → ID-004 Infrastructure → ID-005 API + auth replacement → ID-006 legacy removal, zero-downtime, finance `authorized_by` non-empty semantics preserved. 12 risks (R1–R12) documented. **Next: ADR-026 (Identity BC) → Architecture Review → ID-002.**

**Identity Bounded Context boundaries frozen (ADR-026).** ADR-026 (`docs/architecture/adr/ADR-026-identity-bounded-context.md`) defines Identity as a **Core Domain**. Identity owns: User, Role, RoleAssignment, Session, Credential, Authentication, Authorization, Permission policies, and the identity lifecycle. Identity does NOT own business role concepts (Person, Student, Teacher, Parent, Employee, Registrar, Cashier, Guardian) — these belong to their business contexts (Person → Admissions per ADR-021); Identity references them through identifiers only. Ownership: Identity owns UserId/Credential/Session/RoleAssignment/Role/PermissionCode; references PersonId without owning Person. Dependency rules: Admissions/Finance/Teaching/Assessment/Workflow → Identity allowed; Identity → any other context **forbidden** (no cyclic dependencies; Identity is a dependency root). Integration: Identifiers, Domain Events, Application Services only — never direct Aggregate references. Anti-corruption: other contexts consume UserId/Role/Permission/auth-state via `ICurrentUser`, Identity queries, and events through an ACL — never import Identity aggregates. Identity publishes UserCreated, UserActivated, UserDisabled, RoleAssigned, RoleRevoked, PasswordChanged, SessionCreated, SessionExpired — and consumes **no** business events from other BCs. Repositories owned by Identity only: `IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository`, `ISessionRepository`. Shared Kernel reuse limited to the 8 frozen components — no expansion (ADR-025); Identity-specific IDs (SessionId, RoleAssignmentId, CredentialId, RefreshTokenId) stay local. Future features (OAuth2, OIDC, MFA, Device Trust, External Login Providers) remain inside Identity. Non-goals: Identity never becomes CRM/HR/Student Information/Personnel Management/Admissions. Zero code changes — governance only. **Next: ID-002 — Identity Domain Foundation.**

**Identity Bounded Context frozen (ADR-026 APPROVED).** ADR-026 (`docs/architecture/adr/ADR-026-identity-bounded-context.md`) defines the architectural boundaries of the Identity Bounded Context, now a **Core Domain**. Ownership: Identity owns User, Role, RoleAssignment, Session, Credential, Authentication, Authorization, Permission policies, and the identity lifecycle. Identity does NOT own business role concepts (Person, Student, Teacher, Parent, Employee, Registrar, Cashier, Guardian) — these belong to their business contexts (Person → Admissions per ADR-021) and are referenced by identifier only. Dependency rules: Admissions/Finance/Teaching/Assessment/Workflow may depend on Identity; Identity must never depend on any other context (no cyclic dependencies — Identity is a dependency root). Integration: Identifiers, Domain Events, Application Services — never direct Aggregate references; other contexts consume identity info through `ICurrentUser`, Identity queries, and events via ACL. Repositories owned by Identity only: `IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository`, `ISessionRepository`. Shared Kernel reuse limited to the 8 frozen components — no expansion (ADR-025); Identity-specific IDs stay local to the context. Identity publishes UserCreated, UserActivated, UserDisabled, RoleAssigned, RoleRevoked, PasswordChanged, SessionCreated, SessionExpired; consumes no business events from other BCs. Future features (OAuth2, OIDC, MFA, Device Trust, External Login Providers) remain inside Identity. Identity shall never become CRM/HR/Student Information/Personnel/Admissions. Zero code changes. **Next: ID-002 — Identity Domain Foundation.**

**Identity Domain Foundation completed (ID-002).** Implemented the complete Domain layer of the Identity Bounded Context at `app/domains/identity/` (19 new modules) — domain-only, no infrastructure/SQLAlchemy/FastAPI/JWT/DI (framework-independence scan auto-discovers and passes for all 19). **Value Objects:** `Email` (regex + 254-char), `Username` (3–50, charset), `PasswordHash` (algorithm-tagged, never plaintext), `PermissionCode` (`module.action[.resource][.scope]` with `module`/`action` accessors). **Local IDs** (kept inside the BC per ADR-025, mirroring the Shared Kernel `Identifier[str]` contract): `SessionId`, `CredentialId`, `RoleAssignmentId`, `RefreshTokenId`. **Credential entity** (owned by User): password rotation with `password_version`, expiry (`password_expires_at`), failed-attempt lockout (`record_failed_attempt`/`is_locked`/`record_success`), active/deactivate. **4 aggregate roots** (all `AggregateRoot[IdT]` + `ConcurrencyToken` versioning per the Program reference pattern): **User** with 5-state status machine (PENDING/ACTIVE/SUSPENDED/LOCKED/TERMINATED) enforcing transition invariants, owning a `credentials` list; **Role** with permission catalog (no duplicates) and system-role immutability; **RoleAssignment** with validity window invariant, `revoke()` (idempotency guard) and `is_active_at`/`is_expired_at`; **Session** with TTL invariant, hashed refresh-token reference, `revoke()`/`expire()`/`touch()`. **13 domain events** (all extend the frozen `DomainEvent`): UserCreated, UserActivated, UserDisabled, UserReactivated, UserLocked, UserUnlocked, UserTerminated, PasswordChanged, RoleAssigned, RoleRevoked, SessionCreated, SessionRevoked, SessionExpired — aligned with the AUTH-001 event-storming catalog. **4 repository interfaces** (`IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository`, `ISessionRepository`) extend `Repository + IReadRepository` with BC-specific lookups (`get_by_email`, `exists_by_username`, `list_active_by_user`, `exists_active_by_user_and_role`, etc.) plus `next_id()`. **13 domain exceptions** extending the shared hierarchy (Conflict/NotFound/BusinessRuleViolation/InvariantViolation). New tests: **178/178 passing** (`tests/domains/identity/` — VOs, Credential, 4 aggregates + invariants, 13 events, repo ABC contracts). Verification: ruff + mypy clean on `app/domains/identity`; full regression zero regressions (domains 1619, application 281, infrastructure 142, integration 5; full suite retains the 10 pre-existing legacy errors unchanged). **ID-002 is now CERTIFIED. Next: ID-003 — Identity AuthN/Application layer.**

**Identity Persistence Foundation completed (ID-003).** Implemented `app/infrastructure/persistence/identity/` using the established SQLAlchemy Core table/mapper/repository pattern while keeping all domain code framework-free. To coexist with the legacy auth schema, Identity uses `identity_users`, `identity_credentials`, `identity_roles`, `identity_role_permissions`, `identity_role_assignments`, and `identity_sessions`. The schema provides primary keys, ownership FKs with `CASCADE`, lookup indexes, unique email/username/role-name/refresh-token-hash constraints, aggregate version columns, and audit columns. Implemented `SqlAlchemyUserRepository`, `SqlAlchemyRoleRepository`, `SqlAlchemyRoleAssignmentRepository`, and `SqlAlchemySessionRepository`; each satisfies its ID-002 ABC and provides concrete version-guarded `update()` behavior that raises `ConflictError` for stale aggregates. User credentials and role permissions persist as owned rows. `SessionUnitOfWork` remains the sole transaction owner. Alembic revision `b7e5c2a94d31` chains after `ff5db1e83255`; upgrade, repeat-upgrade, and downgrade to the legacy revision are verified. New isolated SQLite persistence suite: **24/24 passing**, including CRUD, repository contracts, lookups, optimistic concurrency, relationship loading, unique constraints, database cascade rules, UoW commit/rollback, and migration reversibility. Scoped regression: domains 1619/1619, application 281/281, infrastructure 166/166, integration 5/5; ruff/mypy and framework independence 450/450 pass. **ID-003 is CERTIFIED. Next: Identity Application layer.**

**Identity Application Layer completed (ID-004).** Implemented the complete Application layer of the Identity Bounded Context at `app/application/identity/` — 11 commands, 6 queries, 4 DTOs, 17 handlers (11 command + 6 query), 1 application policy. Commands: CreateUser, ActivateUser, DeactivateUser, ChangePassword, AssignRole, RevokeRole, CreateRole, DeleteRole, CreateSession, RevokeSession, ExpireSession. Queries: GetUser, GetUserByEmail, GetRole, ListRoles, ListUserRoles, ListUserSessions. DTOs (`UserDTO`, `RoleDTO`, `RoleAssignmentDTO`, `SessionDTO`) expose primitives only; `SessionDTO` never leaks `refresh_token_hash`. Every handler depends on Identity repository ABCs + Shared Kernel abstractions only (no SQLAlchemy, no infrastructure construction), returns `Result[T, Failure]`, and uses the shared **`DomainEventDispatcher`** (SK-001) — Identity is its first production consumer — to orchestrate commit → pull events → publish. Input validation via VO construction (Email/Username/PasswordHash/typed IDs) in the Application layer; domain invariants stay in aggregates. `SessionLifetimePolicy` (config, default 7-day TTL) drives `CreateSessionHandler` expiry. `ICurrentUser` (SK-004B) injected into create handlers for `AuditInfo.created_by` capture (anonymous → None). **Repository contract additions (repository-first justified):** `IRoleRepository.list_all()` (ListRolesQuery, Program BC convention), `ISessionRepository.list_by_user()` (ListUserSessionsQuery), and `update()` declared on all four ABCs (mutation persistence; all ID-003 concrete repos pre-implemented it). New tests: **57/57 passing** (`tests/application/identity/` — all 17 handlers, DTO mapping, validation, duplicate detection, event dispatch, UoW commit behavior, repository mocking, commit-failure → no-events). Verification: ruff + mypy clean on `app/application/identity`; regression zero regressions — domains 1619/1619, application 338/338, infrastructure 170/170, integration 5/5, framework independence 450/450. **ID-004 is now CERTIFIED. Next: ID-005 — Identity API layer + auth replacement (routes, `provide_current_user` collapse, JWT/hashing wiring).**

**Identity Authentication Core completed (ID-005).** Implemented `app/application/identity/services/` (abstractions) + `app/infrastructure/identity/` (concretes) — authentication services only, no Presentation Layer. **Password services:** `IPasswordHasher`/`IPasswordVerifier` + `Argon2Hasher` (pwdlib Argon2id, replaceable algorithm, constant-time verification, `needs_rehash()`). **JWT services:** `ITokenIssuer`/`ITokenValidator` + `PyJwtTokenIssuer`/`PyJwtTokenValidator` (HS256 access+refresh, key rotation via `verification_keys`, claims sub/sid/jti/roles/permissions/typ/iat/exp/iss/aud). **AuthenticationService:** login (credentials → User → Credential → verify → Session → JWT pair), logout (access token → decode → Session → revoke), refresh (validate → Session → rotate → new access token); replay protection via session revocation; SHA-256 refresh-token hash persistence (raw token never stored). 50 new infrastructure tests passing. **ID-005 CERTIFIED.**

**Identity Presentation Adapter completed (ID-006).** Exposed the Identity Application Layer through FastAPI at `app/api/v1/identity/` — a pure adapter, no Domain/Persistence/Authentication changes. **17 endpoints** under `/api/v1` (login, logout, refresh, user read/create, role CRUD + assignment, session read). **HTTP request/response models** (`schemas.py`) separate from Application DTOs — never expose Domain objects, `refresh_token_hash`, or `password_hash`. **Dependency injection** (`dependencies.py`): FastAPI `Depends()` wires `IAuthenticationService`, `ITokenValidator`, `ITokenIssuer`, `IPasswordVerifier`, repositories, `UnitOfWork`, `ICurrentUser` — no endpoint constructs infrastructure. **Authentication middleware:** `get_current_user_dependency` (Bearer → `ITokenValidator` → `InfrastructureCurrentUser`, raw token captured for logout), `get_current_user_required` (401), `get_current_user_admin` (403). **Exception → HTTP mapping** (`exceptions.py`): ValidationError→400, Unauthorized(login/credential/token)→401, Unauthorized(authz)→403, NotFound→404, Conflict→409, BusinessRule/Invariant→400, unexpected→500, request-validation→422. **OpenAPI:** `/openapi.json`, `/docs`, `/redoc` with bearer security scheme and Authentication/Users/Roles/Sessions tags. **27 endpoint tests** passing. Additive change to `app/infrastructure/current_user.py` (`raw_token` capture). Regression: identity infra 74/74, full domain+application 1957, framework independence 450; ruff + mypy clean. **ID-006 CERTIFIED. Next: ID-007 — legacy auth removal.**

**Identity Tenant Strategy frozen (ADR-027).** ADR-027 (`docs/architecture/adr/ADR-027-identity-tenant-strategy.md`) resolves the TECH-002 architectural gap: the 10 live business routers still require `school_id` tenant scoping, which the certified identity adapter cannot yet supply (`identity_users` has no tenant column; login sets `tenant_id=None`; user-creation is a 501 stub). **Ratified Option B — Global users; tenant membership expressed solely by `RoleAssignment(User × Tenant × Role)`.** Tenant = School (1:1, discovery A2). A User is a global principal that may hold active role assignments in many tenants; cross-school identity is anchored by `person_id` (Admission BC, ADR-021). Email is globally unique (supersedes ID-001 D10/R6 per-tenant email assumption). No BC owns the School aggregate — Identity owns only the `TenantId` reference (Identity-local ID, ADR-025); a future School/Tenant BC is deferred (own ADR). Roles are tenant-scoped by default (null tenant ⇒ system/global role, BR-AUTHZ-06/07); the `PermissionCode` catalog is global (ID-001 D3). JWT carries a `tenant_id` claim (active tenant) with a tenant-switch endpoint re-issuing the token (Option A + C); server-side resolution rejected. Sessions are **global per principal, tracked per device** — not per tenant. BCs resolve tenant context ambiently from `ICurrentUser.tenant_id` (frozen SK-004) — the direct successor to legacy `school_id` scoping and the unblock for removing the retained legacy current-user stack. Authorization impact (ID-007): active tenant is the evaluation scope; effective permissions resolved per (user, active tenant); new contracts `IRoleAssignmentRepository.list_active_by_user_and_tenant`, tenant-parameterized `GetUserPermissions`/`CheckPermission`, `POST /tenants/switch`, `ListUserTenants`. Anti-corruption: Identity references Tenant/School by identifier with zero School data duplication. Governance only — zero code/schema/API changes. **Next: ID-007 — Authorization Engine.**

**Authorization Engine completed (ID-007).** Implemented the full Authorization Engine for the Identity BC at `app/domains/identity/authorization/` (domain), `app/application/identity/authorization_*.py` (application), `app/infrastructure/identity/` (concrete engine), and `app/api/v1/identity/authorization.py` + `tenants.py` (API). **Domain:** `AuthorizationDecision`/`AuthorizationFailure`/`AuthorizationResult`, generic `AuthorizationContext` (`resource_id`/`resource_type`/`resource_owner_tenant_id` — infrastructure- and BC-agnostic), `AuthorizationPolicy` (extends frozen shared `Policy`) + 7 policies (`RequireRole`, `RequirePermission`, `RequireAnyPermission`, `RequireAllPermissions`, `RequireTenant`, `RequireSystemRole`, `CompositePolicy`), pure `PolicyEvaluator`, and ABC contracts `EffectivePermissionProvider`/`RoleResolver`/`TenantResolver`/`AuthorizationService`. **Four design refinements:** permissions typed as `frozenset[PermissionCode]` in the domain (str only at DTO/API boundaries); `EffectivePermissionProvider` abstraction so a Redis/in-memory cache can be added later without API change (no caching in ID-007); generic context keeps policies pure; **system identity ≠ super admin** — the only global bypass (BR-AUTHZ-07) is the resolved `is_super_admin` flag (holds the `super_admin` system role), never `ICurrentUser.is_system`. **Application (CQRS):** `GetUserPermissions`, `CheckPermission`, `ListUserTenants` queries + `SwitchTenant` command + DTOs + handlers (`Result[DTO, Failure]`). **Infrastructure:** `RepositoryEffectivePermissionProvider` + `RepositoryRoleResolver` (bounded resolution), `ClaimTenantResolver` (ambient active tenant, ADR-027 §9/10), concrete `AuthorizationService`. **Repository first (ADR-027 §4):** added `IRoleAssignmentRepository.list_active_by_user_and_tenant` (tenant + global assignments) and `IRoleRepository.list_by_ids` (batched `WHERE id IN (...)`). **Performance (verified):** resolution = **3 bounded queries** (1 assignment + 2 batched role queries), `authorize` = 6 — **constant in the number of role assignments, no N+1** (`tests/infrastructure/identity/test_authorization_performance.py`). **API:** `GET /permissions`, `POST /permissions/check`, `GET /tenants`, `POST /tenants/switch` (membership-gated, re-issues token with new `tenant_id` claim, `sid` carried forward — no new session, ADR-027 §7/8); decorator factories `require_permission`/`require_any_permission`/`require_role`/`require_system_role`/`require_tenant` + `get_current_tenant` resolver; 403 `ForbiddenHTTP`. New tests: **108** (43 domain + 14 application + 17 infra + 6 performance + 20 API + 8 repo). Full regression: **2,197 passing, zero new failures** (remaining errors are pre-existing Postgres-dependent and legacy-finance metadata collection conflicts). Ruff clean, mypy clean (29 source files). Authentication/JWT/Session internals untouched per scope. **ID-007 CERTIFIED. Next: tenant-scoped identity capability — `tenant_id` on identity users + per-(user, tenant) permission snapshot in issued tokens + identity user provisioning; then migrate the 10 business routers and teacher provisioning and remove the retained legacy current-user stack (TECH-002 unblock).**
**Identity provisioning + legacy removal completed (ID-008 / TECH-002 unblock).** Business tenant scoping now comes entirely from Identity: all business routers resolve `tenant_id` via `get_current_tenant` and authorize with `require_permission` against effective permissions. **Teacher provisioning migrated to Identity** (`POST /teachers`): password hashed at the API boundary (Argon2), identity user created (PENDING) and activated, `Teacher` role assigned with tenant membership (ADR-027 §4); the legacy `users` row is retained only as the business FK anchor with a non-verifiable sentinel hash (`LEGACY_AUTH_DISABLED_HASH`). **Legacy stack removed (zero consumers proven by audit):** `app/dependencies/auth.py`, `app/dependencies/oauth2.py`, `app/core/security.py`, `app/core/dependencies.py`, `app/repositories/{user,role,permission,role_permission}_repository.py`, `app/models/{user_role,role,permission,role_permission}.py`, `app/exceptions/{auth,users}.py`, and the legacy seed scripts — replaced by `scripts/seed_identity_roles.py` (super_admin, School Admin, Teacher). **Bug fixed:** `POST /roles` and `DELETE /roles` now commit (previously rolled back silently, breaking role lifecycle). **Verification:** 2,356 tests passing (incl. new identity provisioning + role-lifecycle + business end-to-end suites), ruff clean, mypy clean (694 files), alembic single head, OpenAPI OK.

**Certification blockers closed (ID-008A).** Independent review `PSR-PRE-001` returned **NOT CERTIFIED** (12 findings); sprint ID-008A resolves the six in-scope blockers (F1–F6) — authorization hardening only, zero business-logic/schema/Shared-Kernel changes. **F3 — 100% router authorization coverage:** all 10 business routers enforce `require_permission` (`view/create/update/delete` per module + `attendance.record`); verified by parametrized coverage tests (403 without permission, 200 with). **F4 — teacher tenant isolation:** `TeacherRepository.get/paginate` are school-scoped via an explicit join on `User.school_id` (previously an unconstrained cartesian product — cross-tenant leak vector); `TeacherService.get_owned` raises `ForbiddenHTTP` (403) on cross-tenant access; every teacher endpoint passes `tenant_id`; regression tests prove tenant-2 can neither list, read, update, nor delete tenant-1 teachers. **F5 — privilege escalation closed:** `POST`/`DELETE /roles`, `/roles/assign`, `/roles/revoke` require `require_system_role("super_admin")`; `AssignRoleHandler` rejects system-role grants (`SYSTEM_ROLE_PROTECTED`, bootstrap-scripts-only grants, BR-ROLE-02); super admin is provisioned via repo-level bootstrap in tests (the API cannot mint one). **F6 — repository hygiene:** `requirements.txt` rewritten UTF-8 with valid pins (+`python-jose`); new `backend/ruff.toml` baseline (FastAPI `Depends` immutable-calls; frozen-BC style findings documented, ADR-021); `ruff check app/` clean. **F1/F2 — committed:** the entire ID-008 certified state is committed in a single commit (clean `git status`), including the previously untracked Shared Kernel and identity migration. **Verification:** 2,386 tests passing (2,356 regression + 30 new), ruff `app/` clean, mypy clean (694 files), alembic single head `b7e5c2a94d31`, OpenAPI 48 paths, compileall + configure_mappers OK. Full finding→fix mapping: `verification/ID-008A_CERTIFICATION_REPORT.md`.

**BCI-001 — verified blocked (PSR-001 F-01 follow-up).** Business Context Integration was executed as a verification sprint: full layer inventory (11 BCs), zero-consumer audit (all 12 legacy services / 13 repos / 15 models still consumed), and column-level schema comparison. **Verdict: BLOCKED** — the BC infrastructure layers target a parallel data model: ~25 DDD tables absent from production (no runtime `create_all`), incompatible shared-name tables (`enrollments`, `groups`: no tenant column, different status enums, different refs, no `version`), frozen lifecycle divergence (pause/resume, generic PUT), and no DDD model for students/classes/subjects/academic_years. Wiring requires schema + frozen-domain changes the sprint forbids. Zero code modified; 2,386 tests still green. Evidence: `verification/BCI-001_IMPLEMENTATION_REPORT.md`.

**ADR-028 — Business Context Modernization Strategy APPROVED (governance only).** Resolves the PSR-001 F-01 / BCI-001 blockage with **Option D (hybrid)**: DDD-first (B) as default; Anti-Corruption Layer (C) where lifecycle semantics diverge (enrollment pause/resume/assign-group, generic group PUT, attendance lesson bridge); legacy-ratified islands (students/classes/subjects/academic_years); strangler migration (parallel → validation → cut-over → removal, no big-bang); additive-only schema changes per BC; `school_id = tenant_id` (ADR-027) with additive `tenant_id` mirrors; `version`/`ConcurrencyToken`/`AuditInfo` mapping rules; **BCMP-001…008 roadmap**. Workflow/Scheduling deferred (domain-only, no live surface). Deliverable: `docs/architecture/adr/ADR-028-business-context-modernization-strategy.md`. **Amendment A1 (2026-08-02):** BCMP-001 descoped from Enrollment (Discovery STOP GATE) to **Teaching (greenfield)**; Enrollment deferred pending ADR-029 domain extension; roadmap renumbered BCMP-002…008.

**BCMP-001 — Teaching BC modernized and CERTIFIED (first BCMP sprint).** Per ADR-028 Amendment A1 (Option Z): Enrollment descope decision followed by the greenfield Teaching sprint. `lessons` table (additive migration `9c4a7e2f6b10` — `tenant_id` ADR-027 mirror, `version` ConcurrencyToken, audit timestamps, 3 indexes; roundtrip verified on dev Postgres); tenant-scoped `SqlAlchemyLessonRepository` (every query filtered by `tenant_id`, unscoped writes refused, optimistic locking); lessons API mounted (`app/api/v1/lessons.py`, 10 operations / 9 paths) with `teaching.view/create/update` gates; ownership probe gives 403 on cross-tenant access (ID-008A F4 pattern); error mapping NOT_FOUND→404 / INVALID_STATE→409 / VALIDATION→400 / ConflictError→409. 17 new tests (15 API + 2 repo) — 2,403 total, zero regression; ruff + mypy clean; OpenAPI 57 paths; single alembic head. Evidence: `verification/BCMP-001_DISCOVERY_REPORT.md` (STOP GATE), `verification/BCMP-001_IMPLEMENTATION_REPORT.md`, `verification/BCMP-001_CERTIFICATION_REPORT.md` (13/13 criteria — **CERTIFIED**), `verification/BCMP-001R_CERTIFICATION_REVIEW.md` (independent review — **PASS**).

**ADR-029 — Enrollment Domain Extension Strategy APPROVED (governance only).** Resolves the BCMP-001 Discovery STOP GATE conflicts (R-1…R-5) for the Enrollment BC. Ratifies **Option D hybrid**: additive domain extension — `WAITING_PLACEMENT`/`WAITING_PAYMENT`/`PAUSED` states; `AssignGroup`/`Pause`/`Resume` commands; group-required activate; complete-while-paused; optional group at create; `subject_id`/`program_id`/`level_id` references; `tenant_id` invariant (ADR-027); GroupAssignment history persistence; uniqueness partial index. Official 11-state lifecycle (19 transitions, guards, 12 events, rejected transitions) + bounded read-equivalence ACL (`graduated`→COMPLETED, active-cancel→WITHDRAWN). ADR-021 bounded additive-only exception. **Unblocks BCMP-002 (Enrollment).** Deliverable: `docs/architecture/adr/ADR-029-enrollment-domain-extension.md`.

### Completed Work Packages

| WP | Title | Status |
|---|---|---|
| DWP-PROGRAM-001 | Value Objects & Exceptions | COMPLETED |
| DWP-PROGRAM-002 | Domain Events | COMPLETED |
| DWP-PROGRAM-003 | Program Domain Layer | COMPLETED |
| DWP-PROGRAM-003A | Aggregate Integrity Review | COMPLETED — GOLDEN AGGREGATE CERTIFIED |
| DWP-PROGRAM-004 | Application Layer | COMPLETED — CERTIFIED |
| DWP-PROGRAM-005A | Infrastructure Architecture Review | COMPLETED — APPROVED |
| DWP-PROGRAM-006 | Verification & Engineering Audit | COMPLETED — CERTIFIED (9.85/10) |
| DWP-PROGRAM-007 | Final Certification | COMPLETED — REFERENCE DOMAIN CERTIFIED |
| ADM-000 | Admission BC Business Discovery | COMPLETED |
| ADM-001 | Admission BC Architectural Review | COMPLETED — CERTIFIED |
| ADM-002 | Admission BC Blueprint Stabilization | COMPLETED — BLUEPRINT FROZEN |
| ADM-003 | Admission BC Domain Implementation | COMPLETED — 105/105 TESTS PASSING |
| ADM-004 | Admission BC Application & Infrastructure | COMPLETED — 47/47 TESTS PASSING |
| **GROUP-002** | **Group BC Full Implementation** | **COMPLETED — 120/120 TESTS PASSING** |
| **ENR-001** | **Enrollment BC Full Implementation** | **COMPLETED — 94/94 TESTS PASSING** |
| **ASM-000** | **Assessment BC Business Discovery** | **COMPLETED** |
| **ASM-001** | **Assessment BC Architectural Review** | **COMPLETED — CERTIFIED** |
| **ASM-002** | **Assessment BC Blueprint Stabilization** | **COMPLETED — BLUEPRINT FROZEN** |
| **ASM-003** | **Assessment BC Domain Layer Implementation** | **COMPLETED — 86/86 TESTS PASSING** |
| **ASM-004** | **Assessment BC Application & Infrastructure Implementation** | **COMPLETED — 129/129 TESTS PASSING** |
| **ASM-005** | **Assessment BC Verification & Certification** | **COMPLETED — CERTIFIED (9.70/10)** |
| **TEACH-000** | **Teaching & Attendance Business Discovery** | **COMPLETED — 2 BCs (Teaching + Attendance)** |
| **TEACH-001** | **Teaching BC Architectural Review** | **COMPLETED — CERTIFIED** |
| **TEACH-002** | **Teaching BC Blueprint Stabilization** | **COMPLETED — BLUEPRINT FROZEN** |
| **TEACH-003** | **Teaching BC Domain Layer Implementation** | **COMPLETED — 92/92 TESTS PASSING** |
| **TEACH-004** | **Teaching BC Application & Infrastructure** | **COMPLETED — 48/48 TESTS PASSING** |
| **TEACH-005** | **Teaching BC Verification & Certification** | **COMPLETED — CERTIFIED (9.85/10)** |
| **ATT-000** | **Attendance BC Business Discovery** | **COMPLETED — DISCOVERY COMPLETE** |
| **ATT-001** | **Attendance BC Architecture Review** | **COMPLETED — CERTIFIED WITH CORRECTIONS** |
| **ATT-002** | **Attendance BC Blueprint Stabilization** | **COMPLETED — BLUEPRINT FROZEN** |
| **ATT-003** | **Attendance BC Domain Layer Implementation** | **COMPLETED — 105/105 TESTS PASSING** |
| **ATT-004** | **Attendance BC Application & Infrastructure** | **COMPLETED — 44/44 TESTS PASSING** |
| **ATT-005** | **Attendance BC Verification & Certification** | **COMPLETED — CERTIFIED (100/100)** |
| **FIN-000** | **Finance BC Business Discovery** | **COMPLETED — DISCOVERY COMPLETE** |
| **FIN-003** | **Finance BC Domain Layer Implementation** | **COMPLETED — DOMAIN LAYER FULLY IMPLEMENTED** |
| **IG-001** | **Finance BC Domain Purity Gate** | **COMPLETED — PASS WITH NOTES** |
| **IG-002** | **Finance BC Invariant Enforcement Review** | **COMPLETED — PASS** |
| **IG-003** | **Finance BC Event Consistency Review** | **COMPLETED — PASS WITH NOTES** |
| **FIN-004** | **Finance BC Application & Infrastructure** | **COMPLETED** |
| **FIN-004A** | **Finance BC Gap Closure (INV-FIN-047)** | **COMPLETED** |
| **FIN-005** | **Finance BC Verification & Certification** | **COMPLETED — NOT CERTIFIED (0% test coverage)** |
| **FIN-005A** | **Finance BC Gap Closure (INV-FIN-026)** | **COMPLETED — all known gaps closed** |
| **FIN-006** | **Finance BC Test Suite (207 tests)** | **COMPLETED — 207/207 TESTS PASSING** |
| **FIN-006A** | **Finance BC Production Defect Fix (missing Repository.get())** | **COMPLETED — 2 repos fixed** |
| **FIN-006B** | **Finance BC Production Defect Fix (get_derived_balance crash)** | **COMPLETED — Balance VO introduced, 210/210 tests** |
| **FIN-007** | **Finance BC Certification Audit** | **COMPLETED — CERTIFIED v1.0** |
| **CORE-001** | **EduNova Core Domain Certification** | **COMPLETED — CERTIFIED WITH NOTES v1.0** |
| **CORE-001A** | **Core Domain Release Hardening** | **COMPLETED — CERTIFIED v1.0.1** |
| **GIT-001** | **Git Repository Hardening & GitHub Governance** | **COMPLETED** |
| **SK-001** | **Shared Kernel — DomainEventDispatcher** | **COMPLETED — CERTIFIED** |
| **GOV-003** | **Repository First Development Policy** | **ACCEPTED** |
| **SK-002** | **Shared Kernel — Guard Clauses** | **COMPLETED — CERTIFIED** |
| **SK-003A** | **Shared Kernel — StronglyTypedId Foundation** | **COMPLETED — CERTIFIED** |
| **SK-003B** | **StronglyTypedId Pilot Migration (Enrollment BC)** | **COMPLETED — CERTIFIED** |
| **SK-007** | **Shared Kernel — IIdGenerator Foundation** | **COMPLETED — CERTIFIED** |
| **SK-004A** | **Shared Kernel — ICurrentUser Foundation** | **COMPLETED — CERTIFIED** |
| **SK-006A** | **Shared Kernel — AuditInfo Foundation** | **COMPLETED — CERTIFIED** |
| **SK-006B** | **AuditInfo Pilot Migration (AdmissionNote)** | **COMPLETED — CERTIFIED** |
| **SK-006C** | **AuditInfo Full Rollout** | **COMPLETED — CERTIFIED** |
| **SK-005A** | **ConcurrencyToken Foundation** | **COMPLETED — CERTIFIED** |
| **SK-005B** | **ConcurrencyToken Pilot Migration (Enrollment BC)** | **COMPLETED — CERTIFIED** |
| **SK-008A** | **IReadRepository Foundation** | **COMPLETED — CERTIFIED** |
| **SK-008B** | **IReadRepository Pilot Migration (Enrollment BC)** | **COMPLETED — CERTIFIED** |
| **SK-005C** | **ConcurrencyToken Full Rollout (8 Aggregate Roots)** | **COMPLETED — CERTIFIED** |
| **SK-005D** | **Workflow Concurrency Gap Closure (WorkflowDefinition)** | **COMPLETED — CERTIFIED** |
| **SK-008C** | **IReadRepository Full Rollout (12 repositories)** | **COMPLETED — CERTIFIED** |
| **SK-004B** | **ICurrentUser Application/Infrastructure Integration** | **COMPLETED — CERTIFIED** |
| **ADR-025** | **Shared Kernel API Freeze** | **APPROVED — API FROZEN** |
| **ID-001** | **IAM Architecture Blueprint** | **COMPLETED — BLUEPRINT READY FOR REVIEW** |
| **ADR-026** | **Identity Bounded Context** | **APPROVED — CONTEXT FROZEN** |
| **ADR-026** | **Identity Bounded Context** | **APPROVED — BOUNDARIES FROZEN** |
| **ID-002** | **Identity BC Domain Layer (VOs, Credential, 4 aggregates, 13 events, 4 repo interfaces)** | **COMPLETED — CERTIFIED (178/178 TESTS PASSING)** |
| **ID-003** | **Identity Persistence Foundation (schema, mappers, 4 repositories, Alembic, UoW, persistence tests)** | **COMPLETED — CERTIFIED (24/24 TESTS PASSING)** |
| **ID-004** | **Identity Application Layer (11 commands, 6 queries, 4 DTOs, 17 handlers, policy, DomainEventDispatcher)** | **COMPLETED — CERTIFIED (57/57 TESTS PASSING)** |
| **ASR-001** | **Architecture Stabilization Review (9 reviews, all PASS, GO decision)** | **COMPLETED — APPROVED (Architecture Baseline LOCKED)** |
| **ID-005** | **Identity Authentication Core (PasswordHasher, PasswordVerifier, TokenIssuer, TokenValidator, AuthenticationService, SessionService, RefreshTokenService, 50 infra tests)** | **COMPLETED — CERTIFIED** |
| **ID-006** | **Identity Presentation Adapter (17 FastAPI endpoints, HTTP schemas, DI, auth middleware, OpenAPI, error mapping, 27 endpoint tests)** | **COMPLETED — CERTIFIED** |
| **ADR-027** | **Identity Tenant Strategy (Option B — Global users; RoleAssignment(User × Tenant × Role); Tenant = School; JWT tenant_id claim + switch endpoint; sessions global per device; authz scope defined)** | **APPROVED — FROZEN** |
| **ID-007** | **Identity Authorization Engine (7 policies, PolicyEvaluator, EffectivePermissionProvider, tenant-aware AuthorizationService, GetUserPermissions/CheckPermission/ListUserTenants/SwitchTenant, /permissions + /tenants API, 108 authorization tests, no-N+1 bounded resolution)** | **COMPLETED — CERTIFIED** |
| **ID-008** | **Identity provisioning + legacy removal (teacher provisioning via Identity: create → activate → Teacher role + tenant membership; legacy `users` row = FK anchor only; 19 legacy files removed; `seed_identity_roles.py`; roles create/delete commit fix; business e2e + provisioning tests)** | **COMPLETED — CERTIFIED (2,356 TESTS PASSING)** |
| **ID-008A** | **Certification blockers (PSR-PRE-001 F1–F6): F3 100% router authorization coverage (`require_permission` on all 10 business routers); F4 teacher tenant isolation (school-scoped repo join + `get_owned` 403); F5 super-admin-only role management + system-role grant protection (`SYSTEM_ROLE_PROTECTED`); F6 requirements.txt UTF-8 + ruff.toml baseline (app lint clean); F1/F2 single commit of the certified state (clean git status)** | **COMPLETED (2,386 TESTS PASSING — SEE `verification/ID-008A_CERTIFICATION_REPORT.md`)** |
| **BCI-001** | **Business Context Integration (verify-then-block): full layer inventory + zero-consumer audit + column-level schema comparison. Verdict: BLOCKED — DDD persistence is a parallel data model (missing tables, missing tenant/version columns, status/lifecycle divergence, no DDD model for students/classes/subjects/academic_years); wiring requires schema + frozen-domain changes the sprint forbids. Zero code modified (2,386 tests still green). See `verification/BCI-001_IMPLEMENTATION_REPORT.md`** | **BLOCKED — PENDING DECISION (resolved by ADR-028)** |
| **BCMP-001** | **Teaching BC modernization (first BCMP sprint, ADR-028 Amendment A1): greenfield `lessons` table (tenant_id/version/audit, migration 9c4a7e2f6b10, roundtrip verified), tenant-scoped repository (F4 pattern, unscoped writes refused), lessons API (10 ops/9 paths, teaching.view/create/update), ownership probe 403, 17 new tests, OpenAPI 57 paths, single head. Discovery STOP GATE for Enrollment documented (Option Z descope). See `verification/BCMP-001_CERTIFICATION_REPORT.md` — 13/13 criteria, **CERTIFIED**; independent review `verification/BCMP-001R_CERTIFICATION_REVIEW.md` — **PASS** | **COMPLETE — CERTIFIED** |
| **ADR-029** | **Enrollment Domain Extension Strategy — APPROVED (governance only): Option D hybrid — additive states WAITING_PLACEMENT/WAITING_PAYMENT/PAUSED, commands AssignGroup/Pause/Resume, group-required activate, subject/program/level refs, tenant_id invariant, GroupAssignment history, uniqueness partial index, official 11-state lifecycle, residual read-equivalence ACL. Unblocks BCMP-002. See `docs/architecture/adr/ADR-029-enrollment-domain-extension.md`** | **APPROVED — BCMP-002 UNBLOCKED** |

### What Exists

#### Teaching BC (CERTIFIED — 9.85/10)
- **Classification:** Core Domain
- **Status:** Fully implemented and certified
- **Aggregate Root:** Lesson with create, begin, complete, cancel, postpone, reschedule, replace_teacher — 5-state lifecycle (SCHEDULED, IN_PROGRESS, COMPLETED, CANCELLED, POSTPONED), 6 allowed / 5 forbidden transitions
- **Value Objects:** LessonStatus (5-state enum with ClassVar transition map), LessonNumber (frozen dataclass, positive int)
- **Entities:** None (Lesson is standalone aggregate; TeacherNote = scalar field)
- **Events:** 9 domain events — 6 internal (LessonScheduled, LessonStarted, LessonCompleted, LessonCancelled, LessonPostponed, TeacherReplaced) + 3 integration (UnitCompleted, LevelMidpoint, LevelCompleted → Assessment BC)
- **Business Rules:** 15 (BR-TEA-01 through BR-TEA-15) — scheduling, milestone, teacher replacement, lesson log — 100% traceability
- **Policies:** LessonCompletionPolicy (config), SubstituteEligibilityPolicy (config), MilestoneThresholdPolicy (config) — 3 config parameters, no ABCs
- **KPIs:** 12 operational KPIs with formula, target, frequency, drill-down, alert thresholds
- **Legacy Migration:** 4-phase plan (Scaffold → Wire Domain → Remove Legacy → Integration)
- **Application Layer:** 8 commands, 6 queries, 1 DTO (LessonDTO), 14 handlers
- **Infrastructure:** 1 SQLAlchemy table (lessons), mapper (lesson_to_row/row_to_lesson), SqlAlchemyLessonRepository with optimistic locking
- **Tests:** 140 (92 domain + 29 application + 19 infrastructure) — ALL PASSING
- **Verification Score:** 9.85/10, 0 defects found
- **Docs:**
  - `edunova-blueprint/docs/teaching/TEACHING_BUSINESS_DISCOVERY.md`
  - `edunova-blueprint/docs/teaching/TEACHING_ARCHITECTURE_REVIEW.md`
  - `edunova-blueprint/docs/teaching/TEACHING_DOMAIN_SPEC.md`
- **Gov:**
  - `edunova-blueprint/governance/TEACHING_BOUNDARY_REVIEW.md`
  - `edunova-blueprint/governance/TEACHING_PIPELINE.md`
  - `edunova-blueprint/governance/TEACHING_TRACEABILITY_MATRIX.md`
  - `edunova-blueprint/governance/TEACHING_EVENT_CATALOG.md`
  - `edunova-blueprint/governance/TEACHING_POLICY_CATALOG.md`
  - `edunova-blueprint/governance/TEACHING_STATE_MACHINE.md`
  - `edunova-blueprint/governance/TEACHING_KPI_SPECIFICATION.md`
  - `edunova-blueprint/governance/TEACHING_LEGACY_MIGRATION_PLAN.md`
  - `edunova-blueprint/governance/TEACHING_SCORECARD.md`
  - `edunova-blueprint/governance/TEACHING_CERTIFICATION.md`
  - `edunova-blueprint/verification/TEACH-005.md`

#### Attendance BC (Discovery Complete)
- **Classification:** Supporting Domain
- **Aggregate Root:** SessionAttendance with open, publish, correct — 3-state lifecycle (RECORDING, PUBLISHED, CORRECTED → re-PUBLISHED cycle)
- **Entities:** AttendanceEntry (student_id, status, minutes_late, reason, recorded_by, recorded_at) — child of SessionAttendance
- **Value Objects:** AttendanceStatus (3-state: RECORDING, PUBLISHED, CORRECTED), AttendanceEntryStatus (PRESENT, ABSENT, EXCUSED, LATE), LateMinutes (positive int), AbsenceReason (non-empty string)
- **Events:** 9 domain events — 5 internal (AttendanceSessionOpened, AttendanceRecorded, AttendanceCorrected, AttendanceLocked) + 4 integration (AttendancePublished, StudentPresent, StudentAbsent, StudentLate, StudentExcused → Finance BC)
- **Business Rules:** 18 (BR-ATT-01 through BR-ATT-18) — 6 recording, 3 publication, 3 late arrival, 3 correction, 3 cross-domain
- **Policies:** 5 config parameters (AttendanceThresholdPolicy, LateThresholdPolicy, ExcusedAbsencePolicy, AttendanceCorrectionPolicy, PublicationPolicy)
- **ADR-021 Resolution:** Teacher marks attendance (primary); Admission handles exceptions (follow-up, justifications, corrections)
- **Cross-domain:** Reads Teaching BC (Lesson) + Enrollment BC (students); emits to Finance BC + Admission BC
- **Docs:**
  - `edunova-blueprint/docs/attendance/ATTENDANCE_BUSINESS_DISCOVERY.md`
  - `edunova-blueprint/governance/ATTENDANCE_BOUNDARY_REVIEW.md`
  - `edunova-blueprint/governance/ATTENDANCE_PIPELINE.md`
  - `edunova-blueprint/docs/teaching/TEACHING_BUSINESS_DISCOVERY.md` (shared section 3)

#### Program BC (Reference Domain)
- **Aggregate Root:** `Program` with factory `.create()`, lifecycle, level management, book/assessment assignment
- **Entities:** `Level`, `BookPackage`, `AssessmentPlan`
- **Value Objects:** `ProgramCode`, `LevelCode`, `BookPrice`, `ProgramStatus`
- **Events:** 7 domain events
- **Repository:** `ProgramRepository` ABC
- **Policies:** `PromotionPolicy` and `PlacementPolicy` ABCs (skeletons)
- **Application Commands:** 8 command classes
- **Application Queries:** 4 query classes
- **Application DTOs:** `ProgramDTO`, `LevelDTO`
- **Handlers:** 8 command + 4 query handlers
- **Tests:** 47 domain + 36 application + 17 infrastructure, all 100 passing
- **Governance:** Full governance documentation set

#### Admission BC
- **Aggregate Root:** `AdmissionRequest` with factory `.create()`, 10 lifecycle methods, transition guards, event recording, version increment
- **Entities:** `Person`, `Guardian`, `ContactAttempt`, `AdmissionNote`
- **Value Objects:** `PhoneNumber`, `GuardianInformation`, `DesiredProgram`, `DesiredLevel`, `PreferredSchedule`, `AdmissionStatus` (9-state state machine)
- **Events:** 10 domain events
- **Exceptions:** `InvalidAdmissionStateError`
- **Repository:** `AdmissionRepository` ABC
- **Application:** 12 commands, 3 queries, 5 DTOs, 15 handlers
- **Infrastructure:** `SqlAlchemyAdmissionRepository` with optimistic locking
- **Tests:** 152 (105 domain + 33 application + 14 infrastructure)

#### Enrollment BC
- **Aggregate Root:** `Enrollment` with factory `.create()`, lifecycle (PENDING→ACTIVE→PROMOTED/TRANSFERRED/WITHDRAWN/FAILED/CANCELLED/COMPLETED terminal), activate (+ StudyContractRequested), promote (+ creates new Enrollment), transfer (+ creates new Enrollment), fail (+ creates new Enrollment), withdraw, cancel, complete
- **Value Objects:** `EnrollmentStatus` (8-state state machine)
- **Events:** 9 domain events
- **Exceptions:** `InvalidEnrollmentStateError`
- **Repository:** `EnrollmentRepository` ABC with 7 methods
- **Application:** 8 commands, 4 queries, 1 DTO, 12 handlers
- **Infrastructure:** `SqlAlchemyEnrollmentRepository` with 1 table, optimistic locking
- **Tests:** 94 (52 domain + 25 application + 17 infrastructure)

#### Assessment BC
- **Domain Classification:** Core Domain — directly delivers certification of student achievement
- **Aggregate Root:** `Assessment` (single aggregate for all 6 assessment types) with factory `.create()`, 4-state lifecycle (SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED, 1 terminal state)
- **Entities:** `AssessmentResult` (one per student), `SkillResult` (per skill per result), `AssessmentNote`
- **Value Objects:** `AssessmentStatus` (4-state with ClassVar transition map), `AssessmentType` (6 values), `Grade` (A/B/C/D/F with `is_passing()`), `PassFail`, `Skill` (8 skills), `Score` (Decimal, 0–100)
- **Events:** 10 domain events: `AssessmentScheduled`, `AssessmentStarted`, `AssessmentCompleted`, `AssessmentPublished` (internal); `StudentPassed`, `StudentFailed`, `SupplementaryRequired`, `PromotionApproved` (event-as-command), `GraduationApproved` (event-as-command), `PlacementDetermined` (event-as-command) — cross-domain
- **Policies:** `PassingPolicy`, `SupplementaryPolicy`, `RetakePolicy` (config, owned); `PromotionPolicy`, `PlacementPolicy` (ABCs, consumed from Program BC) — all FROZEN
- **Business Rules:** 26 (BR-ASM-01 through BR-ASM-26), 100% traceability — all FROZEN
- **Architecture decisions:** 12 documented — single aggregate for all types, Entity for AssessmentResult/SkillResult, Score as Decimal, no Domain Service needed, policies-as-config, events-as-commands — all FROZEN
- **Events catalog:** 10 events with full metadata (purpose, producer, consumers, payload, ordering, idempotency, version) — all FROZEN
- **State machine:** 4 states, 6 allowed transitions, 5 forbidden, 5 state invariants, 3 actors — CERTIFIED AND FROZEN
- **KPIs:** 12 operational KPIs specified with formula, target, frequency, drill-down, alert thresholds
- **Cross-domain:** Read-only dependencies on Program BC (templates, policies, level structure), Enrollment BC (students), Group BC (membership); emits 6 events to Enrollment BC; consumes Teaching BC events (future); signals Finance BC (future) — all FROZEN
- **Blueprint documents:** Domain Spec, Event Catalog, Policy Catalog, State Machine, KPI Specification — all FROZEN
- **Application:** 8 commands, 6 queries, 3 DTOs, 14 handlers
- **Infrastructure:** `SqlAlchemyAssessmentRepository` with 4 tables, optimistic locking
- **Tests:** 129 (86 domain + 27 application + 16 infrastructure) — ALL PASSING

#### Group BC (MODERNIZED — BCMP-003, ADR-030)
- **Aggregate Root:** `Group` (production-anchored — 1:1 with live `groups` table, 18 cols) with `create()` → PLANNING, `transition()` (6-state lifecycle matrix), `apply_update()` (details only — status is NOT a detail field), `mark_deleted()` (PLANNING only)
- **Value Objects:** `GroupStatus` (PLANNING/OPEN/ACTIVE/PAUSED/COMPLETED/ARCHIVED — exact PG `groupstatus` NAME-tokens, zero translation); `GroupCode`
- **Events:** 4 domain events, all with `group_id` + `tenant_id`: `GroupCreated`, `GroupUpdated`, `GroupStatusChanged`, `GroupDeleted` (zero consumers in-tree)
- **Exceptions:** `InvalidGroupStateError`, `InvalidGroupConfigurationError`
- **Repository:** `GroupRepository` ABC (add/update/remove/get_by_id/exists_by_id/list_by_tenant/list_all/get_by_code/exists_code)
- **Application:** 4 commands, 2 queries, 1 DTO, 6 handlers (Result/Failure)
- **Infrastructure:** `SqlAlchemyGroupRepository` — tenant-scoped, optimistic locking (version → 409), delete guard (4 reference tables → 409), commit-free
- **API:** 5 legacy endpoints verbatim + additive `POST /groups/{id}/status` (OpenAPI 61 paths); permission-gated + tenant-isolated (403 cross-tenant)
- **Tests:** 91 new (33 domain + 16 infrastructure + 20 application + 22 API); total suite 2,423 passing
- **Island retired:** `domains/group` (fictional 9-event/PLANNED vocabulary), `application/group`, `infrastructure/persistence/group` (11-col + 4 absent history tables), `domains/academic/group` + 121 tests removed (Discovery report `verification/BCMP-003_DISCOVERY_REPORT.md`)

### Key Decisions

#### Program BC
1. Program uses `DRAFT → ACTIVE → ARCHIVED → ACTIVE` lifecycle with `ProgramStatus` enforcing transitions
2. Level configuration allowed in DRAFT; operations require ACTIVE, blocked when ARCHIVED
3. `activate()` precondition: at least one Level must exist
4. All domain events recorded by Program aggregate root
5. Application handlers use `repo.next_id()` for entity IDs
6. `CreateProgramHandler` checks `exists_by_code()` before creating

#### Admission BC
7. AdmissionRequest uses string IDs (not UUID) for external system compatibility
8. `record_contact()` auto-appends `ContactAttempt` when transitioning from CONTACT_SCHEDULED
9. `add_note()` and `add_contact_attempt()` are free operations (no status change or version increment)
10. `enrollment_requested` emits `EnrollmentRequested` as event-as-command

#### Enrollment BC
16. Enrollment lifecycle: PENDING → ACTIVE (with StudyContractRequested) → 6 terminal states (PROMOTED, TRANSFERRED, WITHDRAWN, FAILED, CANCELLED, COMPLETED)
17. `activate()` emits both `EnrollmentActivated` and `StudyContractRequested` events (BR-10: Finance creates Study Contract)
18. `promote()`, `transfer()`, `fail()` close current enrollment AND application handler creates new enrollment in same UoW (BR-4, BR-5, BR-7)
19. `cancel()` allowed from PENDING only (before activation)
20. No child entities — Enrollment has no owned collections per BR-8/BR-9/BR-10/BR-11

#### Group BC
11. Group lifecycle: PLANNED → ACTIVE → INACTIVE → ACTIVE (cycle), CLOSED/CANCELLED (terminal)
12. Capacity reduction to ≤ 3 auto-triggers `MergeRecommended` event (BR-13)
13. Teacher assignment uses `from_lesson` (lesson number, not date) per BR-6
14. All history lists (teacher, schedule, tuition, capacity) use delete-and-reinsert persistence pattern
15. Name editing, teacher/schedule assignment, tuition/capacity adjustments allowed in any non-terminal state

### Next Tasks

| Task | Description |
|---|---|---|
| ID-005 | Identity Authentication Core — CERTIFIED (PasswordHasher, PasswordVerifier, TokenIssuer, TokenValidator, AuthenticationService, 50 infra tests) |
| ID-006 | Identity Presentation Adapter — CERTIFIED (17 FastAPI endpoints, HTTP schemas, DI, auth middleware, OpenAPI, error mapping, 27 endpoint tests) |
| ID-007 / TECH-002 | Legacy auth removal — COMPLETE (CERTIFIED, see `verification/TECH-002_CLEANUP_REPORT.md`). Orphaned legacy auth removed: `app/api/v1/auth.py`, `app/services/auth_service.py`, `app/schemas/auth.py`, `app/api/v1/users.py`, `app/repositories/user_role_repository.py`, `app/schemas/user.py`. Legacy current-user stack (`dependencies/auth.py`, `core/security.py`, `core/dependencies.py`, `models/user.py`, `models/user_role.py`, `repositories/user_repository.py`) RETAINED — still consumed by the 10 live business routers for `school_id` tenant scoping and by teacher provisioning. **Unblocked by ADR-027** (Identity Tenant Strategy APPROVED): tenant-scoped identity capability — `tenant_id` on identity users + issued tokens + identity user provisioning — then migrate the 10 routers and teacher provisioning, remove the retained stack. | **RESOLVED by ID-008**: business routers scoped via `get_current_tenant`/`require_permission`; teacher provisioning migrated; retained stack removed (19 files); legacy `users` row kept as FK anchor only.
| ID-007 | Authorization Engine — CERTIFIED (see `verification/ID-007_IMPLEMENTATION_REPORT.md`). Tenant-aware scope evaluation, per-(user, active tenant) permission resolution (`EffectivePermissionProvider`), 7 policies + `PolicyEvaluator`, `IRoleAssignmentRepository.list_active_by_user_and_tenant`, `POST /tenants/switch`, `ListUserTenants`, `/permissions` API + decorators. 108 new tests, 2,197 regression passing, no N+1. |
| ID-008 | Identity provisioning + legacy removal — COMPLETED (CERTIFIED). Teacher provisioning via Identity (create → activate → Teacher role + tenant membership); business routers already scoped via `get_current_tenant`/`require_permission`; legacy current-user + RBAC stack removed (zero consumers); `seed_identity_roles.py` replaces legacy seeds; roles create/delete commit fix; 2,356 tests passing, ruff + mypy clean. |
| FIN-008 | Finance BC API Endpoints & DI Wiring | |
| DWP-PROGRAM-005 | Program BC Infrastructure: API endpoints, DI wiring |
| General | FastAPI endpoints / API layer for Teaching BC | **DONE — BCMP-001 (CERTIFIED, `app/api/v1/lessons.py`)** |
| BCMP-002 | Enrollment modernization per ADR-029 (B+C) — **DONE — 2026-08-02 (CERTIFIED 13/13, see `verification/BCMP-002_CERTIFICATION_REPORT.md`)** |
| BCMP-003 | Group BC modernization per ADR-030 (B+C) — **DONE — 2026-08-02 (IMPLEMENTATION COMPLETE, 2,423 tests; see `verification/BCMP-003_IMPLEMENTATION_REPORT.md`; next: BCMP-003R independent review)** |
| BCMP-002R | Independent certification review of BCMP-002 — **DONE — 2026-08-02 (PASS WITH FINDINGS: 2 MEDIUM F-1/F-2, 4 LOW F-3…F-6; see `verification/BCMP-002R_CERTIFICATION_REVIEW.md`)** |
| BCMP-002A | Enrollment findings resolution — **DONE — 2026-08-02 (6/6 RESOLVED; F-2 re-enrollment removed per directive; see `verification/BCMP-002A_IMPLEMENTATION_REPORT.md`)** |
| BCMP-002AR | Independent certification review of BCMP-002A — **DONE — 2026-08-02 (CERTIFIED: PASS, zero findings; see `verification/BCMP-002AR_CERTIFICATION_REVIEW.md`)** |
| BCMP-003R | Independent certification review of BCMP-003 — **DONE — 2026-08-02 (PASS — ZERO FINDINGS, BCMP-003 CERTIFIED; see `verification/BCMP-003R_CERTIFICATION_REVIEW.md`)** |
| BCMP-004 | Program BC modernization per ADR-031 (B+C) — **DONE — 2026-08-03 (IMPLEMENTED: 2,438 tests — 2,423 − 101 − 4 − 29 + 21 + 128; migration `6c3e8f2a91b4`; island retired; 10 legacy endpoints re-routed; OpenAPI 61 unchanged; see `verification/BCMP-004_IMPLEMENTATION_REPORT.md`; next: BCMP-004R)** |
| BCMP-004R | Independent certification review of BCMP-004 — **NEXT after BCMP-004 (READ-ONLY, mandatory B+C)** |
| ADR-031 | Program Domain Modernization ADR — **DONE — APPROVED 2026-08-02 (FROZEN; BCMP-004 UNBLOCKED; see `docs/architecture/adr/ADR-031-program-domain-modernization.md`)** |
| ADR-029 | ~~Enrollment domain extension ADR — prerequisite to re-run BCMP-002 Discovery~~ **DONE — APPROVED 2026-08-02; IMPLEMENTED by BCMP-002 (see Current State)** |
| General | FastAPI endpoints / API layer for Assessment BC |
| General | FastAPI endpoints / API layer for Group BC | **DONE — BCMP-003 (CERTIFICATION PENDING BCMP-003R; `app/api/v1/groups.py` DDD-backed, 6 paths)** |
| General | FastAPI endpoints / API layer for Enrollment BC | **DONE — BCMP-002 (CERTIFIED, `app/api/v1/enrollments.py` DDD-backed, 13 paths)** |
| General | FastAPI endpoints / API layer for Admission BC |
| General | Implement concrete PromotionPolicy and PlacementPolicy |
| General | Register events in DOMAIN_EVENT_CATALOG.md (governance) |

### How to Run

```bash
cd backend

# Domain tests (use --noconftest to skip PostgreSQL)
python -m pytest tests/domains/identity -v --noconftest
python -m pytest tests/domains/academic/test_program_domain.py -v --noconftest
python -m pytest tests/domains/admission/test_admission_domain.py -v --noconftest
python -m pytest tests/domains/group/test_group_domain.py -v --noconftest
python -m pytest tests/domains/enrollment/test_enrollment_domain.py -v --noconftest
python -m pytest tests/domains/assessment/test_assessment_domain.py -v --noconftest
python -m pytest tests/domains/finance/test_finance_domain.py -v --noconftest

# Application tests
python -m pytest tests/application/program/test_program_application.py -v --noconftest
python -m pytest tests/application/admission/test_admission_application.py -v --noconftest
python -m pytest tests/application/group/test_group_application.py -v --noconftest
python -m pytest tests/application/enrollment/test_enrollment_application.py -v --noconftest
python -m pytest tests/application/assessment/test_assessment_application.py -v --noconftest
python -m pytest tests/application/finance/test_finance_application.py -v --noconftest

# Infrastructure tests (run separately per BC due to conftest isolation)
python -m pytest tests/infrastructure/program/test_repository.py -v
python -m pytest tests/infrastructure/admission/test_repository.py -v
python -m pytest tests/infrastructure/group/test_repository.py -v
python -m pytest tests/infrastructure/enrollment/test_repository.py -v
python -m pytest tests/infrastructure/assessment/test_repository.py -v
python -m pytest tests/infrastructure/finance/test_repository.py -v
python -m pytest tests/infrastructure/identity -v

# Integration tests (use --noconftest to skip root PostgreSQL fixture)
python -m pytest tests/integration/test_finance_integration.py -v --noconftest

# Lint & type check
python -m ruff check app/domains/ app/application/ app/infrastructure/
python -m mypy app/domains/ app/application/ app/infrastructure/
```

Note: The root `tests/conftest.py` has an `autouse` fixture requiring PostgreSQL. Domain & application tests must be run with `--noconftest`. Infrastructure tests use their own SQLite in-memory conftest.

### Architecture

```
app/application/
  __init__.py                    # Public API exports (all BCs)
  command.py / query.py          # Command/Query/Handler (Kernel)
  service.py / unit_of_work.py / transaction.py / event_publisher.py
  admission/                     # 12 commands, 3 queries, 15 handlers
  program/                       # 8 commands, 4 queries, 12 handlers
  enrollment/                    # 8 commands, 4 queries, 12 handlers
  group/                         # 11 commands, 3 queries, 14 handlers
  assessment/                    # 8 commands, 6 queries, 14 handlers

app/domains/
  academic/                      # Program aggregate (certified)
  admission/                     # AdmissionRequest aggregate
  enrollment/                    # Enrollment aggregate
  group/                         # Group aggregate

app/domains/group/
  entities/
    group.py                     # Aggregate root
    teacher_assignment.py        # Entity (owned by Group)
    schedule_assignment.py       # Entity (owned by Group)
    tuition_history_entry.py     # Entity (owned by Group)
    capacity_history_entry.py    # Entity (owned by Group)
  value_objects/
    group_status.py              # 5-state state machine
  events/                        # 9 domain events
  exceptions/
    invalid_group_state.py
  repositories/
    group_repository.py          # ABC

app/domains/finance/
  aggregates/
    billing_account.py           # BillingAccount (AR) + PaymentRequestEntity
    cash_session.py              # CashSession (AR)
  entities/                      # 9 child entities (BillingContact, PaymentRequestLineItem, etc.)
  value_objects/                 # 12 VOs (Money, PaymentRequestStatus, FeeType, etc.)
  events/                        # 16 internal + 7 integration events
  events/consumed/               # 8 consumed events
  exceptions/
    finance_exceptions.py        # 7 domain exceptions
  repositories/
    billing_account_repository.py  # ABC
    cash_session_repository.py     # ABC
  services/
    finance_domain_service.py    # FinanceDomainService
  policies/
    billing_policy.py            # BillingPolicy (config, active)
    discount_policy.py           # DiscountPolicy (config, active)
    refund_policy.py             # RefundPolicy (config, active)
    cash_session_policy.py       # CashSessionPolicy (config, active)
    audit_policy.py              # AuditPolicy (config, active)

app/infrastructure/persistence/enrollment/
  enrollment_table.py             # 1 SQLAlchemy Core table
  enrollment_mapper.py            # Domain ↔ persistence mapper
  enrollment_repository.py        # SqlAlchemyEnrollmentRepository

app/infrastructure/persistence/group/
  group_table.py                 # 5 SQLAlchemy Core tables
  group_mapper.py                # Domain ↔ persistence mapper
  group_repository.py            # SqlAlchemyGroupRepository

app/infrastructure/persistence/assessment/
  assessment_table.py            # 4 SQLAlchemy Core tables
  assessment_mapper.py           # Domain ↔ persistence mapper
  assessment_repository.py       # SqlAlchemyAssessmentRepository
```

---

*HANDOFF updated: 2026-08-03 (v10.39.0 — BCMP-004 CERTIFIED via BCMP-004AR PASS; BCMP-005 Discovery STOP GATE (Attendance full DDD island: 3 fictional tables absent from live PG, zero tenant, invented lifecycle, 150 island tests — `verification/BCMP-005_DISCOVERY_REPORT.md`); **ADR-032 APPROVED — FROZEN (Attendance Domain Modernization)**: production-aligned AttendanceRecord + LearningSession two aggregates, lifecycle = production only (no states, no transitions), 2 events v1 with tenant_id + enrollment_id/session_id, additive migration `bcmp005_attendance_modernization` (version + tenant_id + ix, 0-row backfill), vocabulary freeze, island retirement (36 files + 150 tests), NO ACL (bridge unconstructible), supersedes ADR-028 §4/§5/§10 attendance rows, baseline 2,438−150−r+F+N (N≥60); **BCMP-005 UNBLOCKED — next: BCMP-005 implementation*)*
