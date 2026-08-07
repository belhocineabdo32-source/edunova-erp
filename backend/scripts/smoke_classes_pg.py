"""BCMP-012 live PG smoke — real app classes against throwaway PG
(edunova_012, schema at head a98ef970128f). Exercises the ratified
Classes stack end-to-end: create (parity probes over the Program /
Academic Year identity anchors — R-02/R-03), duplicate-code 409
(R-01), update (+ re-point re-probe R-08), get/list (display_order
ordering, OQ-8), deactivate (soft-terminal — R-1) / reactivate,
``inactive -> inactive`` 400 (R-07), stale-version ConflictError (P4),
tenant isolation, and the empty delete-guard registry (E-2/E-10).

Not part of the pytest suite (throwaway PG dependency) — this script is
the reviewer-facing runbook (ADR-039 §14.11 — SMOKE PASS).
"""

from __future__ import annotations

from collections.abc import Callable

from sqlalchemy import text

from app.application.classes.commands import (
    CreateClassCommand,
    UpdateClassCommand,
)
from app.application.classes.handlers import (
    CreateClassHandler,
    GetClassByIdHandler,
    ListClassesHandler,
    UpdateClassHandler,
)
from app.application.classes.queries import (
    GetClassByIdQuery,
    ListClassesQuery,
)
from app.application.event_publisher import EventPublisher
from app.db.session import SessionLocal
from app.domains.classes.identifiers import ClassId
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.classes.class_repository import (
    SqlAlchemyClassRepository,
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
    # Identity anchors (R-02/R-03): a Program + an Academic Year for
    # the smoke tenant — modernized shapes (tenant_id/version present).
    db.execute(
        text(
            "INSERT INTO programs (id, school_id, tenant_id, code, name, "
            "description, display_order, is_active, created_at, updated_at, "
            "created_by, updated_by, version) VALUES ('prog-smoke', :t, :t, "
            "'SMK-P', 'Smoke Program', NULL, 1, true, now(), now(), NULL, "
            "NULL, 1) ON CONFLICT (id) DO NOTHING"
        ),
        {"t": tenant},
    )
    db.execute(
        text(
            "INSERT INTO academic_years (id, school_id, tenant_id, name, "
            "start_date, end_date, status, is_current, created_at, "
            "updated_at, version) VALUES ('year-smoke', :t, :t, "
            "'2025-2026', '2025-09-01', '2026-06-30', 'PLANNED', false, "
            "now(), now(), 1) ON CONFLICT (id) DO NOTHING"
        ),
        {"t": tenant},
    )
    db.commit()

    sink = _Sink()
    repo = SqlAlchemyClassRepository(db, tenant_id=tenant)
    uow = SessionUnitOfWork(db)

    # ---- CREATE (lands is_active=true — legacy schema default) ----------
    result = CreateClassHandler(repo, uow, sink).handle(
        CreateClassCommand(
            tenant_id=tenant,
            program_id="prog-smoke",
            academic_year_id="year-smoke",
            code="CLS-1000",
            name="Grade 10 Alpha",
            description="Morning batch",
            capacity=30,
            display_order=1,
        )
    )
    assert result.is_success, result.error_or_none()
    dto = result.unwrap()
    cid = dto.id
    assert dto.is_active is True
    assert dto.tenant_id == tenant
    assert len(sink.events) == 1
    assert type(sink.events[0]).__name__ == "ClassCreated"
    print("CREATE ok:", cid, dto.code)

    # ---- parity probes: missing/other-tenant anchors -> 404 -------------
    missing_prog = CreateClassHandler(repo, uow, sink).handle(
        CreateClassCommand(
            tenant_id=tenant, program_id="prog-missing",
            academic_year_id="year-smoke", code="CLS-X", name="X",
        )
    )
    missing_prog_err = missing_prog.error_or_none()
    assert missing_prog_err is not None and missing_prog_err.code == "NOT_FOUND"
    missing_year = CreateClassHandler(repo, uow, sink).handle(
        CreateClassCommand(
            tenant_id=tenant, program_id="prog-smoke",
            academic_year_id="year-missing", code="CLS-Y", name="Y",
        )
    )
    missing_year_err = missing_year.error_or_none()
    assert missing_year_err is not None and missing_year_err.code == "NOT_FOUND"
    print("PARITY PROBES 404 ok")

    # ---- duplicate code -> application CONFLICT (R-01) -------------------
    dup = CreateClassHandler(repo, uow, sink).handle(
        CreateClassCommand(
            tenant_id=tenant, program_id="prog-smoke",
            academic_year_id="year-smoke", code="CLS-1000",
            name="Duplicate", capacity=30, display_order=1,
        )
    )
    dup_err = dup.error_or_none()
    assert dup_err is not None and dup_err.code == "CONFLICT"
    print("DUPLICATE CONFLICT ok")

    # ---- UPDATE fields + re-point re-probe (R-08) -----------------------
    up = UpdateClassHandler(repo, uow, sink).handle(
        UpdateClassCommand(
            tenant_id=tenant, class_id=cid, name="Grade 10 Beta",
            display_order=2,
        )
    )
    assert up.is_success and up.unwrap().name == "Grade 10 Beta"
    print("FIELD UPDATE ok")
    repoint = UpdateClassHandler(repo, uow, sink).handle(
        UpdateClassCommand(
            tenant_id=tenant, class_id=cid, program_id="prog-missing",
        )
    )
    assert repoint.is_failure
    assert repoint.error_or_none().code == "NOT_FOUND"
    print("RE-POINT REPROBE 404 ok")

    # ---- GET / LIST -----------------------------------------------------
    got = GetClassByIdHandler(repo).handle(
        GetClassByIdQuery(tenant_id=tenant, class_id=cid)
    )
    assert got.is_success and got.unwrap().code == "CLS-1000"
    lst = ListClassesHandler(repo).handle(ListClassesQuery(tenant_id=tenant))
    assert lst.is_success and {s.id for s in lst.unwrap()} == {cid}
    print("GET/LIST ok")

    # ---- deactivate (soft-terminal) -> ok; reactivate -> ok -------------
    de = UpdateClassHandler(repo, uow, sink).handle(
        UpdateClassCommand(
            tenant_id=tenant, class_id=cid, is_active=False,
        )
    )
    assert de.is_success and de.unwrap().is_active is False
    assert type(sink.events[-1]).__name__ == "ClassDeactivated"
    react = UpdateClassHandler(repo, uow, sink).handle(
        UpdateClassCommand(tenant_id=tenant, class_id=cid, is_active=True)
    )
    assert react.is_success and react.unwrap().is_active is True
    assert type(sink.events[-1]).__name__ == "ClassActivated"
    print("DEACTIVATE/REACTIVATE ok")

    # ---- inactive -> inactive -> 400 (R-07, no status machine) ----------
    UpdateClassHandler(repo, uow, sink).handle(
        UpdateClassCommand(tenant_id=tenant, class_id=cid, is_active=False)
    )
    again = UpdateClassHandler(repo, uow, sink).handle(
        UpdateClassCommand(tenant_id=tenant, class_id=cid, is_active=False)
    )
    again_err = again.error_or_none()
    assert again_err is not None and again_err.code == "VALIDATION"
    print("INACTIVE->INACTIVE 400 ok")
    UpdateClassHandler(repo, uow, sink).handle(
        UpdateClassCommand(tenant_id=tenant, class_id=cid, is_active=True)
    )

    # ---- structural delete-guard: registry empty -> 0 (E-2/E-10) --------
    assert repo.count_references(tenant, cid) == 0
    print("DELETE-GUARD (empty registry) ok")

    # ---- stale version UPDATE -> ConflictError (P4) ---------------------
    act = repo.get_by_id(ClassId(cid))
    assert act is not None
    db.execute(
        text("UPDATE classes SET version = 99 WHERE id = :cid"),
        {"cid": cid},
    )
    db.commit()
    act.update(name="Stale")
    try:
        repo.update(act)
        raise SystemExit("stale update did not raise ConflictError")
    except ConflictError:
        db.rollback()
    print("STALE VERSION ConflictError ok")

    # ---- tenant isolation ------------------------------------------------
    repo_other = SqlAlchemyClassRepository(db, tenant_id="school-b")
    assert repo_other.get_by_id(ClassId(cid)) is None
    assert repo_other.list_by_tenant("school-other") == []
    cross = GetClassByIdHandler(repo_other).handle(
        GetClassByIdQuery(tenant_id="school-other", class_id=cid)
    )
    cross_err = cross.error_or_none()
    assert cross_err is not None and cross_err.code == "NOT_FOUND"
    print("TENANT ISOLATION ok")

    db.close()
    print("=== SMOKE PASS ===")


if __name__ == "__main__":
    run()