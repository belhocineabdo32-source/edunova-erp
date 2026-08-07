from __future__ import annotations

from datetime import datetime

from app.domains.academic_year.entities.academic_year import (
    AcademicYear,
    AcademicYearStatus,
)
from app.domains.academic_year.identifiers import AcademicYearId


def _status_from_pg(value) -> AcademicYearStatus:
    """PG label -> aggregate member (R-8: the PG enum stores the member
    NAMES verbatim — ``PLANNED``/``ACTIVE``/``CLOSED``/``ARCHIVED``;
    zero translation; DTO casing is display mapping at the schema
    boundary only)."""
    return AcademicYearStatus.from_pg(value)


def row_to_academic_year(row) -> AcademicYear:
    """Zero-translation mapper (ADR-038 §8): the ratified columns map
    1:1 (enums stored as PG name tokens — R-8). Restores BOTH the
    current version and the base version the row was read at
    (ConcurrencyToken P4 — BCMP-002…010 mapper precedent).
    ``school_id`` is not part of the aggregate (ADR-027 mirror;
    tenant_id is authoritative)."""
    year = AcademicYear(
        id=AcademicYearId(row["id"]),
        tenant_id=row["tenant_id"],
        name=row["name"],
        start_date=row["start_date"],
        end_date=row["end_date"],
        status=_status_from_pg(row["status"]),
        is_current=row["is_current"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    year._version = row["version"]
    year._base_version = row["version"]
    return year


def academic_year_to_row(year: AcademicYear, *, tenant_id: str) -> dict:
    """Aggregate -> storage row. ``tenant_id`` AND the legacy
    ``school_id`` are both written from the aggregate's tenant (ADR-027
    — school_id IS tenant_id; single writer, no drift — BCMP-008/009/010
    mapper precedent). Enums write their PG name-token verbatim (R-8)."""
    return {
        "id": str(year.id),
        "school_id": tenant_id,
        "name": year.name,
        "start_date": year.start_date,
        "end_date": year.end_date,
        "status": year.status.name,
        "is_current": year.is_current,
        "created_at": year.created_at,
        "updated_at": year.updated_at or datetime.now(),
        "tenant_id": tenant_id,
        "version": year.version,
    }
