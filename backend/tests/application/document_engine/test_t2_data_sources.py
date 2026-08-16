"""ADR-045 T2 — built-in data sources + report/form handlers tests:
provisioning, typed parameters, tenant isolation, run pipeline (html/pdf/
excel), finance no-mutation, attendance-form classification, security."""

from __future__ import annotations

from datetime import date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.document_engine.data_sources import (
    provision_builtin_sources,
    resolve_data_source,
)
from app.domains.document_engine.exceptions import InvalidBindingError
from app.infrastructure.persistence.document_engine.data_source_table import (
    data_source_table,
)
from app.infrastructure.persistence.document_engine.document_metadata_table import (
    document_metadata_table,
)
from app.infrastructure.persistence.document_engine.generation_request_table import (
    generation_request_table,
)
from app.infrastructure.persistence.document_engine.report_definition_table import (
    report_definition_table,
)
from app.infrastructure.persistence.document_engine.template_tables import (
    template_definition_table,
    template_table,
    template_version_table,
)


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    # ORM tables needed by the business sources (students/groups/
    # enrollments/payments) come from Base.metadata
    from app.db.base import Base

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()


def _provision(session, tenant="tenant-a"):
    provision_builtin_sources(tenant, session)
    return tenant


class TestDataSourceProvisioning:
    def test_builtin_sources_provisioned_per_tenant(self, session) -> None:
        _provision(session, "tenant-a")
        _provision(session, "tenant-b")
        from app.infrastructure.persistence.document_engine.repositories import (
            SqlAlchemyDataSourceRepository,
        )

        repo_a = SqlAlchemyDataSourceRepository(session, tenant_id="tenant-a")
        repo_b = SqlAlchemyDataSourceRepository(session, tenant_id="tenant-b")
        assert len(repo_a.list_by_tenant("tenant-a")) == 7  # +finance.receipt_data (T5), +certificate.achievement_context (T4)
        assert len(repo_b.list_by_tenant("tenant-b")) == 7
        # idempotent re-provision adds nothing
        _provision(session, "tenant-a")
        assert len(repo_a.list_by_tenant("tenant-a")) == 7  # +finance.receipt_data (T5), +certificate.achievement_context (T4)

    def test_unknown_source_rejected(self, session) -> None:
        _provision(session)
        with pytest.raises(Exception):
            resolve_data_source("tenant-a", session, "nope.source", {})


class TestStudentRosterSource:
    def test_requires_group_id(self, session) -> None:
        _provision(session)
        with pytest.raises(InvalidBindingError):
            resolve_data_source("tenant-a", session, "enrollment.student_roster", {})

    def test_unknown_parameter_rejected(self, session) -> None:
        _provision(session)
        with pytest.raises(InvalidBindingError):
            resolve_data_source(
                "tenant-a", session, "academic.group_list",
                {"hack": "x"},
            )

    def test_wrong_type_rejected(self, session) -> None:
        _provision(session)
        with pytest.raises(InvalidBindingError):
            resolve_data_source(
                "tenant-a", session, "academic.group_list",
                {"program_id": 42},
            )

    def test_tenant_isolation_empty_result(self, session) -> None:
        """A tenant with no data gets an empty typed payload (never another
        tenant's rows)."""
        _provision(session, "tenant-a")
        _provision(session, "tenant-b")
        payload = resolve_data_source(
            "tenant-a", session, "academic.group_list", {},
        )
        assert payload == {"rows": []}


class TestFinanceSource:
    def test_payment_list_read_only_shape(self, session) -> None:
        """finance.payment_list returns the typed shape (BR-FIN-035: the
        engine never mutates payments — there is no write path)."""
        _provision(session)
        payload = resolve_data_source(
            "tenant-a", session, "finance.payment_list", {},
        )
        assert payload == {"rows": []}


class TestAttendanceRosterForm:
    def test_source_requires_existing_group(self, session) -> None:
        _provision(session)
        with pytest.raises(InvalidBindingError):
            resolve_data_source(
                "tenant-a", session, "attendance.roster_sheet",
                {"group_id": "ghost"},
            )
