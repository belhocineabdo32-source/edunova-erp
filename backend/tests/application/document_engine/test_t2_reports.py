"""ADR-045 T2 — report/form lifecycle + run pipeline handler tests
(html/pdf/excel outputs, tenant isolation, no finance mutation)."""

from __future__ import annotations

import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.document_engine.report_handlers import (
    CreateReportCommand,
    CreateReportHandler,
    GetReportHandler,
    ListReportsHandler,
    RunReportCommand,
    RunReportHandler,
    UpdateReportCommand,
    UpdateReportHandler,
)
from app.domains.document_engine.entities.template import Template
from app.domains.document_engine.entities.template_version import (
    TemplateDefinition,
    TemplateVersion,
)
from app.infrastructure.persistence.document_engine.report_definition_repository import (
    SqlAlchemyReportDefinitionRepository,
)
from app.infrastructure.persistence.document_engine.template_repositories import (
    SqlAlchemyTemplateDefinitionRepository,
    SqlAlchemyTemplateRepository,
    SqlAlchemyTemplateVersionRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.application.document_engine.data_sources import provision_builtin_sources


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    from app.db.base import Base

    Base.metadata.create_all(engine)
    from app.infrastructure.persistence.document_engine.data_source_table import (
        data_source_table,
    )
    from app.infrastructure.persistence.document_engine.document_metadata_table import (
        document_metadata_table,
    )
    from app.infrastructure.persistence.document_engine.generation_request_table import (
        generation_request_table,
    )
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    s = Session(engine)
    try:
        yield s
    finally:
        s.close()


GROUP_ROW_SCHEMA = {
    "rows": {
        "type": "list",
        "items": {
            "type": "dict",
            "fields": {
                "code": {"type": "str"},
                "name": {"type": "str"},
                "status": {"type": "str", "nullable": True},
                "subject_code": {"type": "str", "nullable": True},
                "program_code": {"type": "str", "nullable": True},
                "level_code": {"type": "str", "nullable": True},
                "min_capacity": {"type": "int", "nullable": True},
                "max_capacity": {"type": "int", "nullable": True},
            },
        },
    }
}

ROSTER_SHEET_SCHEMA = {
    "group_code": {"type": "str"},
    "subject_code": {"type": "str", "nullable": True},
    "program_code": {"type": "str", "nullable": True},
    "level_code": {"type": "str", "nullable": True},
    "students": {
        "type": "list",
        "items": {
            "type": "dict",
            "fields": {
                "student_code": {"type": "str", "nullable": True},
                "first_name": {"type": "str"},
                "last_name": {"type": "str"},
                "status": {"type": "str", "nullable": True},
            },
        },
    },
}


def _template_with_published_version(
    session, tenant="tenant-a", code="list",
    allowed_schema: dict | None = None, body: str | None = None,
) -> tuple[str, int]:
    templates = SqlAlchemyTemplateRepository(session, tenant_id=tenant)
    template = Template.create(tenant_id=tenant, code=code, name="List")
    templates.add(template)
    version = TemplateVersion.create(tenant_id=tenant, template_id=template.id, number=1)
    definition = TemplateDefinition.create(
        tenant_id=tenant,
        version_id=version.id,
        body_html=body or (
            "<html><body><h1>Sample Report</h1>"
            "{% for r in data.rows %}<p>{{ r.name }} — {{ r.code }}</p>{% endfor %}"
            "</body></html>"
        ),
        allowed_schema=allowed_schema or GROUP_ROW_SCHEMA,
        bindings={},
        output_capabilities=["html", "print", "pdf"],
        asset_refs=[],
        localization_variants={"en": {"direction": "ltr", "default": True}},
    )
    versions = SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant)
    definitions = SqlAlchemyTemplateDefinitionRepository(session, tenant_id=tenant)
    versions.add(version)
    definitions.add(definition)
    session.commit()
    # reload to refresh the ConcurrencyToken base before lifecycle ops
    version = versions.get_by_number(template.id, 1)
    assert version is not None
    version.attach_definition(definition.id)
    version.publish()
    versions.update(version)
    session.commit()
    return template.id, 1


def _seed_group(session, tenant="tenant-a") -> str:
    from app.models.group import Group

    group = Group(
        id="g-1", school_id=tenant, tenant_id=tenant, version=1,
        code="EN-M1", name="English M1",
        subject_id="subj-1", program_id="prog-1", level_id="lvl-1",
    )
    session.add(group)
    session.commit()
    return "g-1"


def _make_report(session, tenant="tenant-a", category="report", source="academic.group_list") -> str:
    template_id, version_number = _template_with_published_version(session, tenant)
    result = CreateReportHandler(
        SqlAlchemyReportDefinitionRepository(session, tenant_id=tenant),
        SqlAlchemyTemplateVersionRepository(session, tenant_id=tenant),
        SessionUnitOfWork(session),
    ).handle(
        CreateReportCommand(
            category=category,
            tenant_id=tenant,
            code="group-list",
            name="Group List",
            data_source_code=source,
            template_id=template_id,
            template_version=version_number,
        )
    )
    assert result.is_success, result.error_or_none()
    return result.unwrap().id


class TestReportLifecycle:
    def test_create_list_get_update(self, session) -> None:
        definition_id = _make_report(session)
        repo = SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-a")
        assert len(ListReportsHandler(repo).handle("tenant-a", "report")) == 1
        got = GetReportHandler(repo).handle("tenant-a", definition_id)
        assert got.is_success and got.unwrap().code == "group-list"
        updated = UpdateReportHandler(
            repo,
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            UpdateReportCommand(
                category="report", tenant_id="tenant-a",
                definition_id=definition_id, name="Group List v2",
                is_active=False,
            )
        )
        assert updated.is_success
        assert updated.unwrap().name == "Group List v2"
        assert updated.unwrap().is_active is False

    def test_duplicate_code_conflict(self, session) -> None:
        _make_report(session)
        template_id, version_number = _template_with_published_version(session, code="list-2")
        result = CreateReportHandler(
            SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            CreateReportCommand(
                category="report", tenant_id="tenant-a",
                code="group-list", name="Dup",
                data_source_code="academic.group_list",
                template_id=template_id, template_version=version_number,
            )
        )
        assert result.is_failure and result.error_or_none().code == "CONFLICT"

    def test_missing_template_version_rejected(self, session) -> None:
        result = CreateReportHandler(
            SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            CreateReportCommand(
                category="report", tenant_id="tenant-a",
                code="bad", name="Bad",
                data_source_code="academic.group_list",
                template_id="ghost", template_version=1,
            )
        )
        assert result.is_failure and result.error_or_none().code == "VALIDATION"


class TestReportRun:
    def test_html_run_with_typed_payload(self, session) -> None:
        _seed_group(session)
        provision_builtin_sources("tenant-a", session)
        definition_id = _make_report(session)
        repo = SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-a")
        result = RunReportHandler(
            repo,
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateDefinitionRepository(session, tenant_id="tenant-a"),
            session,
        ).handle(
            RunReportCommand(
                category="report", tenant_id="tenant-a",
                definition_id=definition_id, parameters={},
            ),
            "html",
        )
        assert result.is_success, result.error_or_none()
        fmt, content, locale = result.unwrap()
        assert fmt == "html"
        assert "Sample Report" in content
        assert "EN-M1" in content

    def test_excel_run_structured(self, session) -> None:
        _seed_group(session)
        provision_builtin_sources("tenant-a", session)
        definition_id = _make_report(session)
        # attach an excel schema
        repo = SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-a")
        result = UpdateReportHandler(
            repo,
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            UpdateReportCommand(
                category="report", tenant_id="tenant-a",
                definition_id=definition_id,
                excel_schema={
                    "columns": [
                        {"header": "Code", "field": "code", "type": "str"},
                        {"header": "Name", "field": "name", "type": "str"},
                    ]
                },
            )
        )
        assert result.is_success
        run = RunReportHandler(
            repo,
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateDefinitionRepository(session, tenant_id="tenant-a"),
            session,
        ).handle(
            RunReportCommand(
                category="report", tenant_id="tenant-a",
                definition_id=definition_id, parameters={},
            ),
            "excel",
        )
        assert run.is_success, run.error_or_none()
        fmt, content, _ = run.unwrap()
        assert fmt == "xlsx"
        assert content[:2] == b"PK"

    def test_invalid_parameter_rejected(self, session) -> None:
        definition_id = _make_report(session, source="enrollment.student_roster")
        repo = SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-a")
        result = RunReportHandler(
            repo,
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateDefinitionRepository(session, tenant_id="tenant-a"),
            session,
        ).handle(
            RunReportCommand(
                category="report", tenant_id="tenant-a",
                definition_id=definition_id, parameters={},
            ),
            "html",
        )
        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_cross_tenant_run_not_found(self, session) -> None:
        _seed_group(session)
        provision_builtin_sources("tenant-a", session)
        definition_id = _make_report(session, tenant="tenant-a")
        repo = SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-b")
        result = RunReportHandler(
            repo,
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-b"),
            SqlAlchemyTemplateDefinitionRepository(session, tenant_id="tenant-b"),
            session,
        ).handle(
            RunReportCommand(
                category="report", tenant_id="tenant-b",
                definition_id=definition_id, parameters={},
            ),
            "html",
        )
        assert result.is_failure and result.error_or_none().code == "NOT_FOUND"

    def test_operational_form_category_works(self, session) -> None:
        """The attendance-sheet style form is an OPERATIONAL_FORM: it runs
        through the same pipeline but is classified distinctly."""
        _seed_group(session)
        provision_builtin_sources("tenant-a", session)
        template_id, version_number = _template_with_published_version(
            session, code="sheet", allowed_schema=ROSTER_SHEET_SCHEMA,
            body=(
                "<html><body><h1>Attendance Sheet</h1>"
                "<p>{{ data.group_code }}</p>"
                "{% for s in data.students %}<p>{{ s.first_name }} {{ s.last_name }}</p>{% endfor %}"
                "</body></html>"
            ),
        )
        definition_id = CreateReportHandler(
            SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            CreateReportCommand(
                category="operational_form", tenant_id="tenant-a",
                code="attendance-sheet", name="Attendance Sheet",
                data_source_code="attendance.roster_sheet",
                template_id=template_id, template_version=version_number,
            )
        ).unwrap().id
        repo = SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-a")
        assert len(ListReportsHandler(repo).handle("tenant-a", "operational_form")) == 1
        result = RunReportHandler(
            repo,
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateDefinitionRepository(session, tenant_id="tenant-a"),
            session,
        ).handle(
            RunReportCommand(
                category="operational_form", tenant_id="tenant-a",
                definition_id=definition_id, parameters={"group_id": "g-1"},
            ),
            "html",
        )
        assert result.is_success, result.error_or_none()

    def test_inactive_definition_rejected(self, session) -> None:
        _seed_group(session)
        provision_builtin_sources("tenant-a", session)
        definition_id = _make_report(session)
        repo = SqlAlchemyReportDefinitionRepository(session, tenant_id="tenant-a")
        UpdateReportHandler(
            repo,
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SessionUnitOfWork(session),
        ).handle(
            UpdateReportCommand(
                category="report", tenant_id="tenant-a",
                definition_id=definition_id, is_active=False,
            )
        )
        result = RunReportHandler(
            repo,
            SqlAlchemyTemplateVersionRepository(session, tenant_id="tenant-a"),
            SqlAlchemyTemplateDefinitionRepository(session, tenant_id="tenant-a"),
            session,
        ).handle(
            RunReportCommand(
                category="report", tenant_id="tenant-a",
                definition_id=definition_id, parameters={},
            ),
            "html",
        )
        assert result.is_failure and result.error_or_none().code == "VALIDATION"
