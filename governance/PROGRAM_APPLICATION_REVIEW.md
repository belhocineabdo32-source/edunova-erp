# Program Application Layer Review

**DWP-PROGRAM-004** — Application Layer implementation review for Program BC.

---

## Executive Summary

The Program Application Layer implements 8 commands and 4 queries with corresponding handlers, DTOs, and 36 tests. The layer follows the Application Kernel architecture precisely: commands express business intent, handlers orchestrate the load → execute → save → publish flow, and zero business logic exists outside the domain.

**Verdict: CERTIFIED** — all acceptance criteria met. Ready for DWP-PROGRAM-005 (Infrastructure Layer).

---

## Components

### Commands (8)

| Command | Handler | Aggregates |
|---|---|---|
| `CreateProgramCommand` | `CreateProgramHandler` | `Program.create()` |
| `ActivateProgramCommand` | `ActivateProgramHandler` | `program.activate()` |
| `ArchiveProgramCommand` | `ArchiveProgramHandler` | `program.archive()` |
| `RestoreProgramCommand` | `RestoreProgramHandler` | `program.restore()` |
| `AddLevelCommand` | `AddLevelHandler` | `program.add_level()` |
| `RemoveLevelCommand` | `RemoveLevelHandler` | `program.remove_level()` |
| `AssignBookPackageCommand` | `AssignBookPackageHandler` | `program.assign_book_package_to_level()` |
| `AssignAssessmentPlanCommand` | `AssignAssessmentPlanHandler` | `program.assign_assessment_plan_to_level()` |

### Queries (4)

| Query | Handler | Responsibility |
|---|---|---|
| `GetProgramByIdQuery` | `GetProgramByIdHandler` | Single program by ID |
| `ListProgramsQuery` | `ListProgramsHandler` | All programs |
| `ListActiveProgramsQuery` | `ListActiveProgramsHandler` | Active programs only |
| `GetProgramLevelsQuery` | `GetProgramLevelsHandler` | Levels for a program |

### DTOs (2)

| DTO | Fields |
|---|---|
| `ProgramDTO` | `id`, `code`, `name`, `status`, `levels: list[LevelDTO]` |
| `LevelDTO` | `id`, `program_id`, `sequence_number`, `code`, `name`, `book_package_name`, `assessment_plan_name` |

---

## Architecture Compliance

### Flow

```
Command → Handler → Repository.load() → aggregate.behavior()
  → Repository.save() → UnitOfWork.commit() → EventPublisher.publish_many()
```

Every command handler follows this exact flow. Queries skip the write path (no UoW, no events).

### Rules Verification

| Rule | Status |
|---|---|
| One handler per command | ✓ 8 commands, 8 handlers |
| One handler per query | ✓ 4 queries, 4 handlers |
| No business rules in handlers | ✓ All rules in domain aggregate |
| Uses Application Kernel abstractions | ✓ `Command`, `CommandHandler`, `Query`, `QueryHandler`, `UnitOfWork`, `EventPublisher` |
| Uses Shared Kernel only through Domain | ✓ No direct Shared Kernel imports outside domain patterns |
| Repository via interface only | ✓ `ProgramRepository` ABC, no concrete implementations |
| UnitOfWork owns transaction | ✓ `uow.commit()` called by handlers |
| Events published after commit | ✓ `publish_many()` after `uow.commit()` |
| Return typed Result objects | ✓ `Result[T, Failure]` from all handlers |
| Translate domain exceptions | ✓ `InvalidLevelSequenceError` → `Failure("INVALID_STATE", ...)` |

---

## Domain Purity

- No business rules in handlers — all validation delegated to VOs and aggregate
- No direct event emission — only `program.pull_events()` → `publish_many()`
- No infrastructure imports — only Application Kernel + Domain abstractions
- Result/Failure from Shared Kernel

---

## Validation Map

| Command | Handler Validation | Domain Validation |
|---|---|---|
| `CreateProgramCommand` | None (pass-through) | `ProgramCode.value` (empty, length) |
| `ActivateProgramCommand` | Program existence | `ProgramStatus.can_transition_to()` |
| `ArchiveProgramCommand` | Program existence | `ProgramStatus.can_transition_to()` |
| `RestoreProgramCommand` | Program existence | `ProgramStatus.can_transition_to()` |
| `AddLevelCommand` | Program existence, LevelCode format | Duplicate sequence, archived status |
| `RemoveLevelCommand` | Program existence | ACTIVE status, level existence |
| `AssignBookPackageCommand` | Program existence, BookPrice format | ACTIVE status, level existence |
| `AssignAssessmentPlanCommand` | Program existence | ACTIVE status, level existence |

---

## Tests

| Category | Count | Coverage |
|---|---|---|
| Command handler success paths | 10 | All 8 commands + lifecycle variants |
| Command handler not-found errors | 7 | Every command that loads by ID |
| Command handler domain errors | 5 | Invalid transitions, duplicates, invalid states |
| Command handler validation errors | 2 | Empty code, long level code |
| Query handler success paths | 3 | Get by ID, list all, list active, get levels |
| Query handler not-found errors | 2 | Get by ID, get levels |
| Event publishing verification | 3 | Published after commit, not published on failure |
| **Total** | **36** | |

---

## Acceptance Criteria

| Criterion | Status |
|---|---|
| One handler per command | ✓ |
| One handler per query | ✓ |
| No business rules | ✓ |
| Uses Application Kernel abstractions | ✓ |
| Uses Shared Kernel only through Domain | ✓ |
| Repository via interface only | ✓ |
| UnitOfWork owns transaction | ✓ |
| Events published after commit | ✓ |
| Ruff passes | ✓ |
| MyPy passes | ✓ |
| Tests pass | ✓ |

---

## Files

| File | Lines |
|---|---|
| `backend/app/application/program/__init__.py` | Public API exports |
| `backend/app/application/program/commands.py` | 8 command classes |
| `backend/app/application/program/queries.py` | 4 query classes |
| `backend/app/application/program/dtos.py` | ProgramDTO, LevelDTO |
| `backend/app/application/program/handlers.py` | 12 handler classes |
| `backend/tests/application/program/test_program_application.py` | 36 tests |
| `backend/app/application/__init__.py` | Updated exports |

---

## Exit Criteria

**CERTIFIED** — Program Application Layer ready for DWP-PROGRAM-005 (Infrastructure Layer).

---

*Review conducted: 2026-07-26*
*Review type: DWP-PROGRAM-004 Application Layer*
