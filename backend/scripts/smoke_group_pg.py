"""Group creation live PG smoke — real app Group creation against real
PostgreSQL (Board decision 2026-08-14 — OPTION A critical production bug
fix for the groups.status enum mismatch).

Proves the certified Group creation path (CreateGroupHandler → certified
repos) can persist a Group against live PostgreSQL WITHOUT
DatatypeMismatch — i.e., that the DDD `group_table.status` declaration
now matches the existing `groupstatus` enum.

Precedent: `scripts/smoke_classes_pg.py` (BCMP-012 reviewer-facing runbook
— SMOKE PASS). Not part of the pytest suite (throwaway PG dependency).

Usage (throwaway PG, e.g. edunova_smoke_group):
  * set DATABASE_URL to the throwaway database
  * run `alembic upgrade head` on it first
  * then: python scripts/smoke_group_pg.py
"""

from __future__ import annotations

from sqlalchemy import text

from app.application.group.commands import CreateGroupCommand
from app.application.group.handlers import CreateGroupHandler
from app.db.base import Base  # noqa: F401 — registers all ORM models (legacy repo registry)
from app.db.session import SessionLocal
from app.domains.shared.identifier import GroupId
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.repositories.level_repository import LevelRepository as LegacyLevelRepository
from app.repositories.program_repository import ProgramRepository as LegacyProgramRepository
from app.repositories.subject_repository import SubjectRepository as LegacySubjectRepository

TENANT = "sch-smoke-group"


def _ensure_reference_rows(db) -> None:
    """Create the subject/program/level reference rows the Group validator
    requires (same-tenant existence checks), mirroring smoke_classes_pg."""
    db.execute(
        text(
            "INSERT INTO schools (id, name, code, language, timezone, "
            "currency, subscription_plan, is_active, created_at, updated_at) "
            "VALUES (:id, 'Smoke School Group', 'SMKGRP', 'en', 'UTC', 'USD', "
            "'free', true, now(), now()) ON CONFLICT (id) DO NOTHING"
        ),
        {"id": TENANT},
    )
    db.execute(
        text(
            "INSERT INTO subjects (id, school_id, code, name, display_order, "
            "is_active, created_at, updated_at, tenant_id, version) "
            "VALUES (:id, :t, 'MATH', 'Mathematics', 1, true, now(), now(), :t, 1) "
            "ON CONFLICT (id) DO NOTHING"
        ),
        {"id": "smk-subj", "t": TENANT},
    )
    db.execute(
        text(
            "INSERT INTO programs (id, school_id, code, name, display_order, "
            "is_active, created_at, updated_at, tenant_id, version) "
            "VALUES (:id, :t, 'PRG', 'Program', 1, true, now(), now(), :t, 1) "
            "ON CONFLICT (id) DO NOTHING"
        ),
        {"id": "smk-prog", "t": TENANT},
    )
    db.execute(
        text(
            "INSERT INTO levels (id, school_id, program_id, code, name, "
            "display_order, is_active, created_at, updated_at, tenant_id, version) "
            "VALUES (:id, :t, 'smk-prog', 'L1', 'Level 1', 1, true, now(), now(), :t, 1) "
            "ON CONFLICT (id) DO NOTHING"
        ),
        {"id": "smk-lvl", "t": TENANT},
    )
    db.commit()


def run() -> None:
    db = SessionLocal()
    try:
        _ensure_reference_rows(db)

        repo = SqlAlchemyGroupRepository(db, tenant_id=TENANT)
        # Idempotent re-run support: if the smoke group already exists (from a
        # prior successful run), verify it and pass.
        existing = [g for g in repo.list_by_tenant(TENANT) if str(g.code) == "G-SMOKE"]
        if existing:
            g = existing[0]
            assert g.status.value == "PLANNING", f"unexpected status: {g.status.value}"
            print(f"Group already exists (idempotent re-run): {g.code} status={g.status.value}")
            print("=== GROUP PG SMOKE PASS (idempotent) ===")
            return
        validator = __import__(
            "app.application.group.handlers", fromlist=["_ReferenceValidator"]
        )._ReferenceValidator(
            db,
            LegacySubjectRepository(db),
            LegacyProgramRepository(db),
            LegacyLevelRepository(db),
        )
        result = CreateGroupHandler(
            repo,
            SessionUnitOfWork(db),
            InMemoryEventPublisher(),
            validator,
        ).handle(
            CreateGroupCommand(
                tenant_id=TENANT,
                subject_id="smk-subj",
                program_id="smk-prog",
                level_id="smk-lvl",
                code="G-SMOKE",
                name="Smoke Group",
            )
        )
        if result.is_failure:
            raise RuntimeError(f"Group create failed: {result.error_or_none()}")
        dto = result.unwrap()
        print(f"Group created: {dto.code} status={dto.status} (no DatatypeMismatch)")

        # Verify the persisted status round-trips via the DDD repo.
        persisted = repo.get_by_id(GroupId(dto.id))
        assert persisted is not None, "persisted group not found"
        assert persisted.status.value == "PLANNING", (
            f"unexpected persisted status: {persisted.status.value}"
        )
        print(f"Persisted status round-trip OK: {persisted.status.value}")

        db.commit()
        print("=== GROUP PG SMOKE PASS ===")
    finally:
        db.close()


if __name__ == "__main__":
    run()
