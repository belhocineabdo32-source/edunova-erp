"""BCMP-010 live PG smoke — real app classes against throwaway PG
(edunova_010, schema at head e4f8a1b2c9d6). Exercises the ratified
Students stack end-to-end with the certified consumer anchors
(enrollments / admission_requests / assessment_results) for the
deactivate-guard.

Not part of the pytest suite (throwaway PG dependency) — this script is
the reviewer-facing runbook.
"""

from __future__ import annotations

from collections.abc import Callable

from app.domains.shared.domain_event import DomainEvent

from sqlalchemy import text

from app.application.event_publisher import EventPublisher
from app.application.student.commands import (
    CreateStudentCommand,
    UpdateStudentCommand,
)
from app.application.student.handlers import (
    CreateStudentHandler,
    GetStudentByIdHandler,
    ListStudentsHandler,
    UpdateStudentHandler,
)
from app.application.student.queries import (
    GetStudentByIdQuery,
    ListStudentsQuery,
)
from app.db.session import SessionLocal
from app.domains.shared.exceptions import ConflictError
from app.domains.student.entities.student import Gender
from app.domains.student.identifiers import StudentId
from app.infrastructure.persistence.student.student_repository import (
    SqlAlchemyStudentRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork


class _Sink(EventPublisher):
    def __init__(self) -> None:
        self.events: list[object] = []

    def publish(self, event: DomainEvent) -> None:
        self.events.append(event)

    def publish_many(self, events: list[DomainEvent]) -> None:
        self.events.extend(events)

    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler: Callable[[DomainEvent], None],
    ) -> None:
        del event_type, handler


def run() -> None:
    db = SessionLocal()
    tenant = "sch-smoke"
    db.execute(
        text(
            "INSERT INTO schools (id, name, code, language, timezone, "
            "currency, subscription_plan, is_active, created_at, updated_at) "
            "VALUES (:id, 'Smoke School', 'SMK', 'en', 'UTC', 'USD', "
            "'free', true, now(), now()) ON CONFLICT (id) DO NOTHING"
        ),
        {"id": tenant},
    )
    db.commit()

    sink = _Sink()
    repo = SqlAlchemyStudentRepository(db, tenant_id=tenant)
    uow = SessionUnitOfWork(db)

    # ---- CREATE (lands ACTIVE — legacy model default) --------------------
    result = CreateStudentHandler(repo, uow, sink).handle(
        CreateStudentCommand(
            tenant_id=tenant,
            student_code="STU-1000",
            first_name="Grace",
            last_name="Hopper",
            gender=Gender.FEMALE,
            guardian_name="Mary",
            guardian_phone="+1-555",
        )
    )
    assert result.is_success, result.error_or_none()
    dto = result.unwrap()
    sid = dto.id
    assert dto.status == "ACTIVE"
    assert dto.gender == "FEMALE"
    assert len(sink.events) == 1
    assert type(sink.events[0]).__name__ == "StudentCreated"
    print("CREATE ok:", sid, dto.student_code)

    # ---- duplicate student_code -> application CONFLICT ------------------
    dup = CreateStudentHandler(repo, uow, sink).handle(
        CreateStudentCommand(
            tenant_id=tenant, student_code="STU-1000",
            first_name="X", last_name="Y", gender=Gender.MALE,
        )
    )
    dup_err = dup.error_or_none()
    assert dup_err is not None and dup_err.code == "CONFLICT"
    print("DUPLICATE CONFLICT ok")

    # ---- UPDATE fields ----------------------------------------------------
    up = UpdateStudentHandler(repo, uow, sink).handle(
        UpdateStudentCommand(
            tenant_id=tenant, student_id=sid, first_name="Rear Admiral",
        )
    )
    assert up.is_success and up.unwrap().first_name == "Rear Admiral"
    print("FIELD UPDATE ok")

    # ---- GET / LIST ------------------------------------------------------
    got = GetStudentByIdHandler(repo).handle(
        GetStudentByIdQuery(tenant_id=tenant, student_id=sid)
    )
    assert got.is_success and got.unwrap().student_code == "STU-1000"
    lst = ListStudentsHandler(repo).handle(ListStudentsQuery(tenant_id=tenant))
    assert lst.is_success and {s.id for s in lst.unwrap()} == {sid}
    print("GET/LIST ok")

    # ---- deactivate (no references) -> ok; reactivate -> ok -------------
    de = UpdateStudentHandler(repo, uow, sink).handle(
        UpdateStudentCommand(
            tenant_id=tenant, student_id=sid, status="SUSPENDED"
        )
    )
    assert de.is_success and de.unwrap().status == "SUSPENDED"
    react = UpdateStudentHandler(repo, uow, sink).handle(
        UpdateStudentCommand(tenant_id=tenant, student_id=sid, status="ACTIVE")
    )
    assert react.is_success and react.unwrap().status == "ACTIVE"
    print("DEACTIVATE/REACTIVATE ok")

    # ---- GUARD: active enrollment -> 409, row stays ACTIVE ---------------
    # Seed the FK anchors the enrollments row references (programs,
    # levels, subjects — additive shapes, tenant = sch-smoke).
    db.execute(
        text(
            "INSERT INTO programs (id, school_id, tenant_id, code, name, "
            "display_order, is_active, created_at, updated_at, version) "
            "VALUES ('prog-1', :t, :t, 'P1', 'Program', 1, true, now(), "
            "now(), 1)"
        ),
        {"t": tenant},
    )
    db.execute(
        text(
            "INSERT INTO subjects (id, school_id, tenant_id, code, name, "
            "display_order, is_active, created_at, updated_at, version) "
            "VALUES ('subj-1', :t, :t, 'S1', 'Subject', 1, true, now(), "
            "now(), 1)"
        ),
        {"t": tenant},
    )
    db.execute(
        text(
            "INSERT INTO levels (id, school_id, tenant_id, program_id, "
            "code, name, display_order, is_active, created_at, updated_at, "
            "version) VALUES ('lvl-1', :t, :t, 'prog-1', 'L1', 'Level', 1, "
            "true, now(), now(), 1)"
        ),
        {"t": tenant},
    )
    db.commit()
    db.execute(
        text(
            "INSERT INTO enrollments (id, school_id, tenant_id, student_id, "
            "subject_id, program_id, level_id, level_code, level_name, "
            "status, version, created_at, updated_at) VALUES ('enr-smoke', "
            ":t, :t, :sid, 'subj-1', 'prog-1', 'lvl-1', 'L1', 'Level One', "
            "'ACTIVE', 1, now(), now())"
        ),
        {"t": tenant, "sid": sid},
    )
    db.commit()
    guard = UpdateStudentHandler(repo, uow, sink).handle(
        UpdateStudentCommand(tenant_id=tenant, student_id=sid, status="SUSPENDED")
    )
    guard_err = guard.error_or_none()
    assert guard_err is not None and guard_err.code == "CONFLICT"
    db.rollback()
    row = db.execute(
        text("SELECT status FROM students WHERE id = :sid"), {"sid": sid}
    ).scalar_one()
    assert row == "ACTIVE"
    print("ENROLLMENT GUARD 409 ok (row stayed ACTIVE)")

    # ---- GUARD: admission request -> 409 ---------------------------------
    db.execute(
        text(
            "INSERT INTO admission_requests (id, tenant_id, first_name, "
            "last_name, program_id, level_id, student_id, status, version, "
            "created_at, updated_at) VALUES ('adm-smoke', :t, 'F', 'L', "
            "'prog-1', 'lvl-1', :sid, 'NEW', 1, now(), now())"
        ),
        {"t": tenant, "sid": sid},
    )
    db.commit()
    guard2 = UpdateStudentHandler(repo, uow, sink).handle(
        UpdateStudentCommand(tenant_id=tenant, student_id=sid, status="SUSPENDED")
    )
    guard2_err = guard2.error_or_none()
    assert guard2_err is not None and guard2_err.code == "CONFLICT"
    db.rollback()
    print("ADMISSION GUARD 409 ok")

    # ---- GUARD: assessment roster row -> 409 -----------------------------
    db.execute(
        text(
            "INSERT INTO assessments (id, tenant_id, program_id, "
            "level_id, status, version, created_at, updated_at) VALUES "
            "('asm-1', :t, 'prog-1', 'lvl-1', 'SCHEDULED', 1, now(), now())"
        ),
        {"t": tenant},
    )
    db.commit()
    db.execute(
        text(
            "INSERT INTO assessment_results (id, tenant_id, assessment_id, "
            "student_id) VALUES ('res-smoke', :t, 'asm-1', :sid)"
        ),
        {"t": tenant, "sid": sid},
    )
    db.commit()
    guard3 = UpdateStudentHandler(repo, uow, sink).handle(
        UpdateStudentCommand(tenant_id=tenant, student_id=sid, status="SUSPENDED")
    )
    guard3_err = guard3.error_or_none()
    assert guard3_err is not None and guard3_err.code == "CONFLICT"
    db.rollback()
    print("ASSESSMENT GUARD 409 ok")

    # ---- terminal enrollment does NOT guard ------------------------------
    db.execute(
        text("UPDATE enrollments SET status = 'COMPLETED' "
             "WHERE id = 'enr-smoke'")
    )
    db.execute(text("DELETE FROM admission_requests WHERE id = 'adm-smoke'"))
    db.execute(text("DELETE FROM assessment_results WHERE id = 'res-smoke'"))
    db.commit()
    final = UpdateStudentHandler(repo, uow, sink).handle(
        UpdateStudentCommand(tenant_id=tenant, student_id=sid, status="GRADUATED")
    )
    assert final.is_success
    assert final.unwrap().status == "GRADUATED"
    print("TERMINAL-ENROLLMENT ALLOWS DEACTIVATE ok")

    # ---- stale version UPDATE -> ConflictError ---------------------------
    act = repo.get_by_id(StudentId(sid))
    assert act is not None
    db.execute(
        text("UPDATE students SET version = 99 WHERE id = :sid"),
        {"sid": sid},
    )
    db.commit()
    act.update(first_name="Stale")
    try:
        repo.update(act)
        raise SystemExit("stale update did not raise ConflictError")
    except ConflictError:
        db.rollback()
    print("STALE VERSION ConflictError ok")

    # ---- tenant isolation ------------------------------------------------
    repo_other = SqlAlchemyStudentRepository(db, tenant_id="school-b")
    assert repo_other.get_by_id(StudentId(sid)) is None
    assert repo_other.list_by_tenant("school-other") == []
    cross = GetStudentByIdHandler(repo_other).handle(
        GetStudentByIdQuery(tenant_id="school-other", student_id=sid)
    )
    cross_err = cross.error_or_none()
    assert cross_err is not None and cross_err.code == "NOT_FOUND"
    print("TENANT ISOLATION ok")

    db.close()
    print("=== SMOKE PASS ===")


if __name__ == "__main__":
    run()