"""BCMP-011 live PG smoke — real app classes against throwaway PG
(edunova_011, schema at head f6b1a2c3d4e5). Exercises the ratified
Academic Years stack end-to-end with the legacy Classes consumer
anchor for the close-guard (ADR-038 R-3).

Run:  DATABASE_URL=postgresql+psycopg://edunova:EduNova2026@localhost:5433/edunova_011 PYTHONPATH=. backend/.venv/Scripts/python scripts/smoke_academic_years_pg.py

Not part of the pytest suite (throwaway PG dependency) — this script is
the reviewer-facing runbook.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date

from sqlalchemy import text

from app.application.academic_year.commands import (
    CreateAcademicYearCommand,
    UpdateAcademicYearCommand,
)
from app.application.academic_year.handlers import (
    CreateAcademicYearHandler,
    GetAcademicYearByIdHandler,
    ListAcademicYearsHandler,
    UpdateAcademicYearHandler,
)
from app.application.academic_year.queries import (
    GetAcademicYearByIdQuery,
    ListAcademicYearsQuery,
)
from app.application.event_publisher import EventPublisher
from app.db.session import SessionLocal
from app.domains.academic_year.identifiers import AcademicYearId
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.academic_year.academic_year_repository import (
    SqlAlchemyAcademicYearRepository,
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
    repo = SqlAlchemyAcademicYearRepository(db, tenant_id=tenant)
    uow = SessionUnitOfWork(db)

    # ---- CREATE (lands PLANNED; current lands ACTIVE) --------------------
    created = CreateAcademicYearHandler(repo, uow, sink).handle(
        CreateAcademicYearCommand(
            tenant_id=tenant,
            name="2025-2026",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
        )
    )
    assert created.is_success, created.error_or_none()
    y1 = created.unwrap()
    assert y1.status == "PLANNED" and y1.is_current is False, y1
    assert len(sink.events) == 1
    assert sink.events[0].__class__.__name__ == "AcademicYearCreated"
    assert sink.events[0].tenant_id == tenant
    sink.events.clear()

    current = CreateAcademicYearHandler(repo, uow, sink).handle(
        CreateAcademicYearCommand(
            tenant_id=tenant,
            name="2024-2025",
            start_date=date(2024, 9, 1),
            end_date=date(2025, 6, 30),
            is_current=True,
        )
    )
    assert current.is_success, current.error_or_none()
    y2 = current.unwrap()
    assert y2.status == "ACTIVE" and y2.is_current is True, y2
    sink.events.clear()

    # ---- DUPLICATE NAME -> 409 (R-2 dual enforcement) ---------------------
    dup = CreateAcademicYearHandler(repo, uow, sink).handle(
        CreateAcademicYearCommand(
            tenant_id=tenant,
            name="2025-2026",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
        )
    )
    assert dup.is_failure and dup.error_or_none().code == "CONFLICT", dup

    # ---- DATE OVERLAP -> 409 ----------------------------------------------
    overlap = CreateAcademicYearHandler(repo, uow, sink).handle(
        CreateAcademicYearCommand(
            tenant_id=tenant,
            name="2025A",
            start_date=date(2026, 6, 1),
            end_date=date(2027, 6, 30),
        )
    )
    assert overlap.is_failure and overlap.error_or_none().code == "CONFLICT", overlap

    # ---- INVALID DATES -> 400 ---------------------------------------------
    bad = CreateAcademicYearHandler(repo, uow, sink).handle(
        CreateAcademicYearCommand(
            tenant_id=tenant,
            name="Bad",
            start_date=date(2027, 9, 1),
            end_date=date(2026, 6, 30),
        )
    )
    assert bad.is_failure and bad.error_or_none().code == "VALIDATION", bad

    # ---- UPDATE FIELD EDIT -------------------------------------------------
    renamed = UpdateAcademicYearHandler(repo, uow, sink).handle(
        UpdateAcademicYearCommand(
            tenant_id=tenant,
            academic_year_id=y1.id,
            name="2025-2026 v2",
        )
    )
    assert renamed.is_success, renamed.error_or_none()
    assert renamed.unwrap().name == "2025-2026 v2"
    assert sink.events[0].__class__.__name__ == "AcademicYearUpdated"
    sink.events.clear()

    # ---- GET / LIST ---------------------------------------------------------
    got = GetAcademicYearByIdHandler(repo).handle(
        GetAcademicYearByIdQuery(tenant_id=tenant, academic_year_id=y2.id)
    )
    assert got.is_success and got.unwrap().status == "ACTIVE", got
    listed = ListAcademicYearsHandler(repo).handle(
        ListAcademicYearsQuery(tenant_id=tenant)
    )
    assert listed.is_success
    names = [d.name for d in listed.unwrap()]
    assert names == ["2025-2026 v2", "2024-2025"], names  # start_date desc

    # ---- CLOSE (unreferenced) -> CLOSED ------------------------------------
    closed = UpdateAcademicYearHandler(repo, uow, sink).handle(
        UpdateAcademicYearCommand(
            tenant_id=tenant,
            academic_year_id=y2.id,
            status="CLOSED",
        )
    )
    assert closed.is_success, closed.error_or_none()
    assert closed.unwrap().status == "CLOSED"
    assert sink.events[0].__class__.__name__ == "AcademicYearClosed"
    sink.events.clear()

    # ---- REACTIVATE -> ACTIVE (unrestrained) -------------------------------
    reactivated = UpdateAcademicYearHandler(repo, uow, sink).handle(
        UpdateAcademicYearCommand(
            tenant_id=tenant,
            academic_year_id=y2.id,
            status="ACTIVE",
        )
    )
    assert reactivated.is_success, reactivated.error_or_none()
    assert reactivated.unwrap().status == "ACTIVE"
    assert sink.events[0].__class__.__name__ == "AcademicYearReactivated"
    sink.events.clear()

    # ---- CLOSE-GUARD: class row references -> 409 (ADR-038 R-3) -----------
    db.execute(
        text(
            "INSERT INTO programs (id, school_id, tenant_id, version, "
            "code, name, display_order, is_active, created_at, updated_at) "
            "VALUES ('prog-smoke', :tenant, :tenant, 1, "
            "'PROG-S', 'Smoke Program', 1, true, now(), now())"
        ),
        {"tenant": tenant},
    )
    db.execute(
        text(
            "INSERT INTO classes (id, school_id, program_id, "
            "academic_year_id, code, name, capacity, display_order, "
            "is_active, created_at, updated_at) VALUES "
            "('cls-smoke', :tenant, 'prog-smoke', :yid, 'CLS-1', "
            "'Class 1', 30, 1, true, now(), now())"
        ),
        {"tenant": tenant, "yid": y2.id},
    )
    db.commit()
    guarded = UpdateAcademicYearHandler(repo, uow, sink).handle(
        UpdateAcademicYearCommand(
            tenant_id=tenant,
            academic_year_id=y2.id,
            status="CLOSED",
        )
    )
    assert guarded.is_failure and guarded.error_or_none().code == "CONFLICT", guarded
    assert "class" in guarded.error_or_none().message.lower()
    # Row stays ACTIVE.
    still = GetAcademicYearByIdHandler(repo).handle(
        GetAcademicYearByIdQuery(tenant_id=tenant, academic_year_id=y2.id)
    )
    assert still.unwrap().status == "ACTIVE", still

    # ---- TERMINAL-ALLOWED: same status edge idempotent ----------------------
    # (PUT CLOSED again while referenced stays blocked; an ARCHIVED edge
    # is also blocked — the guard is unconditional for ACTIVE ->
    # soft-terminal.)
    archived = UpdateAcademicYearHandler(repo, uow, sink).handle(
        UpdateAcademicYearCommand(
            tenant_id=tenant,
            academic_year_id=y2.id,
            status="ARCHIVED",
        )
    )
    assert archived.is_failure and archived.error_or_none().code == "CONFLICT", archived

    # ---- CURRENT-SWITCH single rule (R-7): auto-closes previous -----------
    switched = UpdateAcademicYearHandler(repo, uow, sink).handle(
        UpdateAcademicYearCommand(
            tenant_id=tenant,
            academic_year_id=y1.id,
            is_current=True,
        )
    )
    assert switched.is_success, switched.error_or_none()
    assert switched.unwrap().status == "ACTIVE"
    assert switched.unwrap().is_current is True
    # y2 (previous current, referenced by a class) was auto-closed to
    # CLOSED inside the same transaction WITHOUT the guard (R-7 parity).
    old = GetAcademicYearByIdHandler(repo).handle(
        GetAcademicYearByIdQuery(tenant_id=tenant, academic_year_id=y2.id)
    )
    assert old.unwrap().status == "CLOSED", old
    assert old.unwrap().is_current is False, old
    event_names = [e.__class__.__name__ for e in sink.events]
    assert "AcademicYearReactivated" in event_names  # y1 target
    assert "AcademicYearClosed" in event_names  # y2 demoted sibling
    sink.events.clear()

    # ---- STALE VERSION -> ConflictError (P4) -------------------------------
    stale = repo.get_by_id(AcademicYearId(y1.id))
    assert stale is not None
    db.execute(
        text("UPDATE academic_years SET version = 99 WHERE id = :id"),
        {"id": y1.id},
    )
    db.commit()
    stale.update(name="stale")
    try:
        repo.update(stale)
        raise AssertionError("stale update should raise ConflictError")
    except ConflictError:
        pass

    # ---- ISOLATION: other tenant cannot read ------------------------------
    other = SqlAlchemyAcademicYearRepository(db, tenant_id="sch-other")
    leaked = other.get_by_id(AcademicYearId(y1.id))
    assert leaked is None, "cross-tenant read must return None"

    # ---- CLEANUP ------------------------------------------------------------
    db.execute(text("DELETE FROM classes WHERE id = 'cls-smoke'"))
    db.execute(
        text("DELETE FROM academic_years WHERE tenant_id = :t"), {"t": tenant}
    )
    db.commit()

    print("SMOKE PASS — academic years (create/dup-409/overlap-409/update/"
          "get/list/close/reactivate/guard-409/switch-auto-close/"
          "stale-ConflictError/isolation)")


if __name__ == "__main__":
    run()