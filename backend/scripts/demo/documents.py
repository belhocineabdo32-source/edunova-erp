"""ACT-16 demo documents, reports, receipts and certificates (§3 — "only
seed records required to exercise already shipped document/report/
certificate/receipt capabilities. Do NOT invent document types or
workflows").

The Document Engine (ADR-044/ADR-045) ships five tiers, and this step walks
the four that persist anything:

  * **T1 Templates** — four templates, one published version each. A
    template is a generic rendering artifact; the business meaning lives in
    whatever consumes it (T2 definition, T4 config, T5 config).
  * **T2 Report / Operational Form definitions** — one of each category.
    Running a report persists **nothing** (it renders to HTML/PDF/XLSX and
    returns), so the seedable record is the definition row.
  * **T3 Official Document** — one document generated from a typed data
    source and taken GENERATED -> FINAL.
  * **T4 Certificates** — a completion policy, the tenant config, and one
    certificate DRAFT -> ISSUED.
  * **T5 Payment Receipts** — the tenant config and one receipt for the
    settled demo payment.

**No invented document type.** ``document_type`` is *never* passed to
``GenerateOfficialDocumentCommand``: the command already defaults to
``"official_document"``, and the two other types the seed produces
(``"payment_receipt"``, ``"certificate"``) are set by the shipped handlers
themselves. The seed names nothing.

**No invented completion rule.** The demo policy asserts exactly two of the
three shipped criterion types — ``level_eligible`` (the Level is in the
config's eligible list) and ``administrative_approval``. The third,
``enrollment_status``, is deliberately unused: it would assert that the
cohort *finished* the Level, which the demo timeline has not shown, and §4
forbids inventing thresholds to make it true.

**Every payload is typed.** A template's ``allowed_schema`` mirrors its data
source's catalog result schema field for field, because the T0 validator
rejects extra fields and un-declared nulls in both directions — at resolve
against the catalog, and again at render against the template.

**HTML only.** ``output_capabilities`` is ``["html"]`` everywhere: the
artifact is then deterministic and needs no PDF runtime. The handlers do
fall back to HTML when a PDF engine is missing, but a demo should not
depend on a fallback for its stored bytes.

**Idempotency (§7)** is probed per row on identity the shipped surface
already owns: ``exists_code`` for a template, ``get_by_number`` plus the
version's own DRAFT/PUBLISHED status for a version, ``exists_code`` for a
report/form definition, ``get_by_tenant`` for the receipt and certificate
configs (both handlers are upserts), and a ``GenerationRequest`` COMPLETED
replay — the engine's native T0 idempotency — for the receipt, the official
document and the certificate draft. Nothing new is made unique.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from app.application.document_engine.certificate_handlers import (
    ConfigureCertificatesCommand,
    ConfigureCertificatesHandler,
    CreatePolicyCommand,
    CreatePolicyHandler,
)
from app.application.document_engine.certificate_issuance_handlers import (
    CreateCertificateDraftCommand,
    CreateCertificateDraftHandler,
    IssueCertificateCommand,
    IssueCertificateHandler,
)
from app.application.document_engine.official_document_handlers import (
    FinalizeOfficialDocumentCommand,
    FinalizeOfficialDocumentHandler,
    GenerateOfficialDocumentCommand,
    GenerateOfficialDocumentHandler,
)
from app.application.document_engine.receipt_handlers import (
    ConfigureReceiptCommand,
    ConfigureReceiptHandler,
    GenerateReceiptCommand,
    GenerateReceiptHandler,
)
from app.application.document_engine.report_handlers import (
    CreateReportCommand,
    CreateReportHandler,
)
from app.application.document_engine.template_handlers import (
    CreateTemplateCommand,
    CreateTemplateHandler,
    CreateVersionCommand,
    CreateVersionHandler,
    PublishVersionCommand,
    PublishVersionHandler,
)
from app.infrastructure.persistence.document_engine.certificate_repositories import (
    SqlAlchemyCertificateAuditRepository,
    SqlAlchemyCertificateConfigRepository,
    SqlAlchemyCertificateRepository,
    SqlAlchemyCompletionPolicyRepository,
)
from app.infrastructure.persistence.document_engine.official_document_repositories import (
    SqlAlchemyDocumentAuditRepository,
    SqlAlchemyOfficialDocumentRepository,
    SqlAlchemyOfficialDocumentSnapshotRepository,
)
from app.infrastructure.persistence.document_engine.receipt_config_repository import (
    SqlAlchemyReceiptConfigRepository,
)
from app.infrastructure.persistence.document_engine.report_definition_repository import (
    SqlAlchemyReportDefinitionRepository,
)
from app.infrastructure.persistence.document_engine.repositories import (
    SqlAlchemyGenerationRequestRepository,
)
from app.infrastructure.persistence.document_engine.template_repositories import (
    SqlAlchemyTemplateDefinitionRepository,
    SqlAlchemyTemplateRepository,
    SqlAlchemyTemplateVersionRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork
from app.infrastructure.storage import FilesystemDocumentStorage
from scripts.demo.academic import PlacementPath
from scripts.demo.context import DemoContext, SeedFailure, run
from scripts.demo.enrollment import EnrollmentSet, get_enrollment
from scripts.demo.finance import FinanceSet

# ---------------------------------------------------------------------------
# What the demo publishes
# ---------------------------------------------------------------------------

# One locale, marked default. A template with no localization variants cannot
# render at all (the renderer refuses), so this is the minimum a working
# template carries — not a translation feature.
LOCALE = "en"

ROSTER_TEMPLATE_CODE = "demo-student-roster"
ROSTER_TEMPLATE_NAME = "Demo — group student roster"
SHEET_TEMPLATE_CODE = "demo-attendance-sheet"
SHEET_TEMPLATE_NAME = "Demo — printable attendance sheet"
RECEIPT_TEMPLATE_CODE = "demo-payment-receipt"
RECEIPT_TEMPLATE_NAME = "Demo — payment receipt"
CERTIFICATE_TEMPLATE_CODE = "demo-level-certificate"
CERTIFICATE_TEMPLATE_NAME = "Demo — level completion certificate"

# T2 — the two categories are distinct by ratification (ADR-045 §3): a report
# reads the domain, an operational form is a printable workflow sheet.
REPORT_CODE = "demo-student-roster"
REPORT_NAME = "Demo — students of a group"
REPORT_SOURCE = "enrollment.student_roster"
FORM_CODE = "demo-attendance-sheet"
FORM_NAME = "Demo — attendance sheet to print"
FORM_SOURCE = "attendance.roster_sheet"

# T3 — the generic official document. Its data source is the roster, so the
# demo's one official document says something true about the demo group.
DOCUMENT_SOURCE = "enrollment.student_roster"
DOCUMENT_IDEMPOTENCY_KEY = "ACT16-DEMO-OFFICIAL-ROSTER-1"

# T5 — receipts.
RECEIPT_NUMBERING_PREFIX = "REC-"
RECEIPT_IDEMPOTENCY_KEY = "ACT16-DEMO-RECEIPT-SETTLED-1"

# T4 — certificates.
CERTIFICATE_NUMBERING_PREFIX = "CERT-"
CERTIFICATE_IDEMPOTENCY_KEY = "ACT16-DEMO-CERTIFICATE-LEVEL-1"
POLICY_CODE = "demo-level-completion"
POLICY_NAME = "Demo — level completion"
ACHIEVEMENT_CONTEXT = "LEVEL_COMPLETION"

# Two of the three shipped criterion types. See the module docstring on why
# ``enrollment_status`` is left out.
POLICY_CRITERIA: list[dict[str, Any]] = [
    {"type": "level_eligible"},
    {"type": "administrative_approval"},
]


# ---------------------------------------------------------------------------
# Allowed schemas — mirrors of the builtin catalog's result schemas
# ---------------------------------------------------------------------------
#
# These are copies, not designs. ``resolve_data_source`` validates a payload
# against the catalog schema and the renderer validates the same payload
# against the template's schema; the T0 validator rejects any field the
# schema does not declare, so a template whose schema drifts from its source
# by one field cannot render at all.

_ROSTER_SCHEMA: dict[str, Any] = {
    "rows": {
        "type": "list",
        "items": {
            "type": "dict",
            "fields": {
                "student_code": {"type": "str", "nullable": True},
                "first_name": {"type": "str"},
                "last_name": {"type": "str"},
                "status": {"type": "str", "nullable": True},
                "enrolled_at": {"type": "datetime", "nullable": True},
            },
        },
    }
}

_SHEET_SCHEMA: dict[str, Any] = {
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

_RECEIPT_SCHEMA: dict[str, Any] = {
    "payment_id": {"type": "str"},
    "invoice_id": {"type": "str"},
    "invoice_number": {"type": "str", "nullable": True},
    "invoice_status": {"type": "str", "nullable": True},
    "amount": {"type": "decimal"},
    "method": {"type": "str"},
    "reference": {"type": "str", "nullable": True},
    "paid_at": {"type": "datetime"},
    "currency": {"type": "str", "nullable": True},
    "contract_id": {"type": "str", "nullable": True},
    "enrollment_id": {"type": "str", "nullable": True},
    "student_name": {"type": "str", "nullable": True},
    # injected by the receipt handler AFTER the source resolves — the number
    # is a document-engine concept, never a query parameter.
    "receipt_number": {"type": "str", "nullable": True},
}

_CERTIFICATE_SCHEMA: dict[str, Any] = {
    "certificate_number": {"type": "str", "nullable": True},
    "achievement_context_type": {"type": "str"},
    "context_ref": {"type": "str"},
    "student_name": {"type": "str", "nullable": True},
    "student_code": {"type": "str", "nullable": True},
    "level_code": {"type": "str", "nullable": True},
    "level_name": {"type": "str", "nullable": True},
    # both injected by the certificate handler after resolve.
    "issued_at": {"type": "datetime"},
}


def _variants(labels: dict[str, str]) -> dict[str, Any]:
    """One default LTR variant carrying the template's own labels."""
    return {LOCALE: {"default": True, "direction": "ltr", "labels": labels}}


# ---------------------------------------------------------------------------
# Bodies — sandboxed Jinja2, StrictUndefined, autoescaped
# ---------------------------------------------------------------------------
#
# The render context holds only ``data`` (the validated payload), ``bindings``
# (pre-resolved paths) and ``locale``. Nullable fields are guarded with
# ``or ""`` because StrictUndefined only protects against *missing* keys, not
# against a declared-nullable value that is actually null.

_ROSTER_BODY = """<section dir="{{ locale.direction }}">
  <h1>{{ locale.labels.title }}</h1>
  <table>
    <thead>
      <tr>
        <th>{{ locale.labels.code }}</th>
        <th>{{ locale.labels.student }}</th>
        <th>{{ locale.labels.status }}</th>
        <th>{{ locale.labels.enrolled }}</th>
      </tr>
    </thead>
    <tbody>
      {% for row in bindings.rows %}
      <tr>
        <td>{{ row.student_code or "" }}</td>
        <td>{{ row.first_name }} {{ row.last_name }}</td>
        <td>{{ row.status or "" }}</td>
        <td>{{ row.enrolled_at or "" }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  <p>{{ locale.labels.total }}: {{ bindings.rows | length }}</p>
</section>
"""

_ROSTER_LABELS = {
    "title": "Group student roster",
    "code": "Student code",
    "student": "Student",
    "status": "Enrollment status",
    "enrolled": "Enrolled at",
    "total": "Students",
}

_SHEET_BODY = """<section dir="{{ locale.direction }}">
  <h1>{{ locale.labels.title }}</h1>
  <p>{{ locale.labels.group }}: {{ bindings.group_code }}</p>
  <p>{{ locale.labels.level }}: {{ data.level_code or "" }}</p>
  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>{{ locale.labels.student }}</th>
        <th>{{ locale.labels.signature }}</th>
      </tr>
    </thead>
    <tbody>
      {% for row in bindings.students %}
      <tr>
        <td>{{ loop.index }}</td>
        <td>{{ row.first_name }} {{ row.last_name }}</td>
        <td></td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</section>
"""

_SHEET_LABELS = {
    "title": "Attendance sheet",
    "group": "Group",
    "level": "Level",
    "student": "Student",
    "signature": "Signature",
}

_RECEIPT_BODY = """<section dir="{{ locale.direction }}">
  <h1>{{ locale.labels.title }}</h1>
  <p>{{ locale.labels.number }}: {{ data.receipt_number or "" }}</p>
  <p>{{ locale.labels.student }}: {{ data.student_name or "" }}</p>
  <p>{{ locale.labels.invoice }}: {{ data.invoice_number or "" }}
     ({{ data.invoice_status or "" }})</p>
  <p>{{ locale.labels.amount }}: {{ bindings.amount }} {{ data.currency or "" }}</p>
  <p>{{ locale.labels.method }}: {{ bindings.method }}</p>
  <p>{{ locale.labels.reference }}: {{ data.reference or "" }}</p>
  <p>{{ locale.labels.paid_at }}: {{ data.paid_at }}</p>
</section>
"""

_RECEIPT_LABELS = {
    "title": "Payment receipt",
    "number": "Receipt number",
    "student": "Student",
    "invoice": "Invoice",
    "amount": "Amount",
    "method": "Method",
    "reference": "Reference",
    "paid_at": "Paid at",
}

_CERTIFICATE_BODY = """<section dir="{{ locale.direction }}">
  <h1>{{ locale.labels.title }}</h1>
  <p>{{ locale.labels.number }}: {{ data.certificate_number or "" }}</p>
  <p>{{ locale.labels.student }}: {{ data.student_name or "" }}
     ({{ data.student_code or "" }})</p>
  <p>{{ locale.labels.level }}: {{ data.level_name or data.level_code or "" }}</p>
  <p>{{ locale.labels.context }}: {{ bindings.context_type }}</p>
  <p>{{ locale.labels.issued_at }}: {{ data.issued_at }}</p>
</section>
"""

_CERTIFICATE_LABELS = {
    "title": "Certificate of level completion",
    "number": "Certificate number",
    "student": "Student",
    "level": "Level",
    "context": "Achievement context",
    "issued_at": "Issued at",
}


@dataclass(frozen=True)
class DocumentSet:
    """What the document/report/certificate step produced."""

    template_ids: tuple[str, ...]
    report_definition_id: str
    form_definition_id: str
    official_document_id: str
    receipt_document_id: str
    policy_id: str
    certificate_id: str


# ---------------------------------------------------------------------------
# Collaborators — the wirings app/api/v1/{templates,reports,documents,
# receipts,certificates}.py use, unchanged
# ---------------------------------------------------------------------------


def _templates(ctx: DemoContext) -> SqlAlchemyTemplateRepository:
    return SqlAlchemyTemplateRepository(ctx.session, tenant_id=ctx.tenant_id)


def _versions(ctx: DemoContext) -> SqlAlchemyTemplateVersionRepository:
    return SqlAlchemyTemplateVersionRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _definitions(ctx: DemoContext) -> SqlAlchemyTemplateDefinitionRepository:
    return SqlAlchemyTemplateDefinitionRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _documents(ctx: DemoContext) -> SqlAlchemyOfficialDocumentRepository:
    return SqlAlchemyOfficialDocumentRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _snapshots(ctx: DemoContext) -> SqlAlchemyOfficialDocumentSnapshotRepository:
    return SqlAlchemyOfficialDocumentSnapshotRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _audit(ctx: DemoContext) -> SqlAlchemyDocumentAuditRepository:
    return SqlAlchemyDocumentAuditRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )



def _requests(ctx: DemoContext) -> SqlAlchemyGenerationRequestRepository:
    return SqlAlchemyGenerationRequestRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _reports(ctx: DemoContext) -> SqlAlchemyReportDefinitionRepository:
    return SqlAlchemyReportDefinitionRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _receipt_configs(ctx: DemoContext) -> SqlAlchemyReceiptConfigRepository:
    return SqlAlchemyReceiptConfigRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _certificate_configs(ctx: DemoContext) -> SqlAlchemyCertificateConfigRepository:
    return SqlAlchemyCertificateConfigRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _policies(ctx: DemoContext) -> SqlAlchemyCompletionPolicyRepository:
    return SqlAlchemyCompletionPolicyRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _certificates(ctx: DemoContext) -> SqlAlchemyCertificateRepository:
    return SqlAlchemyCertificateRepository(ctx.session, tenant_id=ctx.tenant_id)


def _certificate_audit(ctx: DemoContext) -> SqlAlchemyCertificateAuditRepository:
    return SqlAlchemyCertificateAuditRepository(
        ctx.session, tenant_id=ctx.tenant_id
    )


def _storage() -> FilesystemDocumentStorage:
    """The same filesystem storage the routes use, at the same configured
    root: a demo artifact is a real artifact, stored where the app reads it."""
    from app.core.config import settings

    return FilesystemDocumentStorage(settings.DOCUMENT_STORAGE_PATH)



# ---------------------------------------------------------------------------
# T1 — templates
# ---------------------------------------------------------------------------

FIRST_VERSION = 1


def publish_template(
    ctx: DemoContext,
    *,
    code: str,
    name: str,
    body_html: str,
    allowed_schema: dict[str, Any],
    bindings: dict[str, str],
    labels: dict[str, str],
) -> str:
    """One template with one PUBLISHED version. Returns the template id.

    Three probes, one per shipped gate, because ``CreateVersionHandler``
    auto-numbers from ``next_number`` — an unguarded second run would not
    duplicate the template but would leave a version 2 behind (§7):

      * ``get_by_code`` — the template row;
      * ``get_by_number(template_id, 1)`` — version 1;
      * the version's own status — a PUBLISHED version is immutable and the
        publish command rightly refuses to publish it twice.
    """
    existing = _templates(ctx).get_by_code(ctx.tenant_id, code)
    if existing is None:
        dto = run(
            CreateTemplateHandler(
                _templates(ctx), SessionUnitOfWork(ctx.session)
            ),
            CreateTemplateCommand(
                tenant_id=ctx.tenant_id, code=code, name=name
            ),
            f"Template {code}",
        )
        template_id = dto.id
    else:
        template_id = existing.id

    if _versions(ctx).get_by_number(template_id, FIRST_VERSION) is None:
        run(
            CreateVersionHandler(
                _templates(ctx),
                _versions(ctx),
                _definitions(ctx),
                SessionUnitOfWork(ctx.session),
            ),
            CreateVersionCommand(
                tenant_id=ctx.tenant_id,
                template_id=template_id,
                body_html=body_html,
                allowed_schema=allowed_schema,
                bindings=bindings,
                output_capabilities=["html"],
                asset_refs=[],
                localization_variants=_variants(labels),
            ),
            f"Version 1 of template {code}",
        )

    version = _versions(ctx).get_by_number(template_id, FIRST_VERSION)
    if version is None:
        raise SeedFailure(f"Template {code} version 1 was not created")
    if version.status == "DRAFT":
        run(
            PublishVersionHandler(
                _versions(ctx),
                _definitions(ctx),
                SessionUnitOfWork(ctx.session),
            ),
            PublishVersionCommand(
                tenant_id=ctx.tenant_id,
                template_id=template_id,
                number=FIRST_VERSION,
            ),
            f"Publication of template {code} version 1",
        )
    return template_id



# ---------------------------------------------------------------------------
# T2 — report / operational form definitions
# ---------------------------------------------------------------------------


def create_definition(
    ctx: DemoContext,
    *,
    category: str,
    code: str,
    name: str,
    data_source_code: str,
    template_id: str,
    default_parameters: dict[str, Any],
) -> str:
    """One T2 definition. Returns the id, existing or new.

    ``excel_schema`` stays ``None``: it is optional on the shipped command,
    and an Excel layout is a shape the demo has no authorization to invent.
    HTML and PDF runs need none of it.

    Running a definition persists nothing at all — no row, no artifact — so
    the definition **is** the seedable record for this tier, and the seed
    does not pretend a run happened.
    """
    existing = _reports(ctx).get_by_code(ctx.tenant_id, category, code)
    if existing is not None:
        return existing.id
    definition = run(
        CreateReportHandler(
            _reports(ctx), _versions(ctx), SessionUnitOfWork(ctx.session)
        ),
        CreateReportCommand(
            category=category,
            tenant_id=ctx.tenant_id,
            code=code,
            name=name,
            data_source_code=data_source_code,
            template_id=template_id,
            template_version=FIRST_VERSION,
            default_parameters=default_parameters,
        ),
        f"{category} definition {code}",
    )
    return definition.id



# ---------------------------------------------------------------------------
# T3 — one official document, GENERATED -> FINAL
# ---------------------------------------------------------------------------


def generate_official_document(
    ctx: DemoContext,
    *,
    template_id: str,
    data_source_code: str,
    parameters: dict[str, Any],
    source_ref: str,
    idempotency_key: str,
) -> str:
    """One immutable document + snapshot + audit trail. Returns the id.

    ``document_type`` is **not** passed. The command's own default is
    ``"official_document"``, which is the shipped generic type; naming a new
    one here would be inventing a document type (§3). The route does not pass
    it either.

    Idempotency is the engine's, not the seed's: the handler keys a
    ``GenerationRequest`` on ``idempotency_key`` and a COMPLETED request
    replays the stored document instead of generating a second one.
    """
    document = run(
        GenerateOfficialDocumentHandler(
            _documents(ctx),
            _snapshots(ctx),
            _versions(ctx),
            _definitions(ctx),
            _requests(ctx),
            _audit(ctx),
            _storage(),
            SessionUnitOfWork(ctx.session),
            ctx.session,
        ),
        GenerateOfficialDocumentCommand(
            tenant_id=ctx.tenant_id,
            template_id=template_id,
            template_version=FIRST_VERSION,
            locale=LOCALE,
            data_source_code=data_source_code,
            parameters=parameters,
            source_ref=source_ref,
            idempotency_key=idempotency_key,
            created_by=ctx.actor_id,
        ),
        f"Official document from {data_source_code}",
    )
    return document.id



def finalize_official_document(ctx: DemoContext, document_id: str) -> None:
    """GENERATED -> FINAL, the one lifecycle edge T3 ships.

    The lifecycle is re-read first, so a second run finalizes nothing: the
    entity refuses the edge from FINAL, and asking it to refuse is not the
    same as being idempotent (§7, §8 — "the exact state transitions must use
    existing valid commands").
    """
    document = _documents(ctx).get_by_id(document_id)
    if document is None:
        raise SeedFailure(
            f"Official document {document_id} is not in the demo tenant"
        )
    if document.lifecycle != "GENERATED":
        return
    run(
        FinalizeOfficialDocumentHandler(
            _documents(ctx), _audit(ctx), SessionUnitOfWork(ctx.session)
        ),
        FinalizeOfficialDocumentCommand(
            tenant_id=ctx.tenant_id,
            document_id=document_id,
            finalized_by=ctx.actor_id,
        ),
        f"Finalization of document {document_id}",
    )


# ---------------------------------------------------------------------------
# T5 — receipts
# ---------------------------------------------------------------------------


def configure_receipts(ctx: DemoContext, template_id: str) -> None:
    """Point the tenant's receipts at the demo template, numbering on.

    The shipped handler is an upsert keyed on the tenant, so a second run
    creates nothing — but it calls ``apply_update`` unconditionally, which
    rewrites the row and bumps its version. §7 is satisfied either way; the
    probe is here because a re-run that rewrites a row it already agrees with is
    still a write, and every other step in this package checks the shipped
    surface's own gate before writing.

    ``next_sequence`` is deliberately not compared: it advances when a receipt
    is issued, and it is not one of the fields the command sets.
    """
    desired = (
        template_id,
        FIRST_VERSION,
        LOCALE,
        True,
        RECEIPT_NUMBERING_PREFIX,
    )
    existing = _receipt_configs(ctx).get_by_tenant(ctx.tenant_id)
    if existing is not None and desired == (
        existing.template_id,
        existing.template_version,
        existing.locale,
        existing.numbering_enabled,
        existing.numbering_prefix,
    ):
        return
    run(
        ConfigureReceiptHandler(
            _receipt_configs(ctx), _versions(ctx), SessionUnitOfWork(ctx.session)
        ),
        ConfigureReceiptCommand(
            tenant_id=ctx.tenant_id,
            template_id=template_id,
            template_version=FIRST_VERSION,
            locale=LOCALE,
            numbering_enabled=True,
            numbering_prefix=RECEIPT_NUMBERING_PREFIX,
        ),
        "Receipt configuration",
    )



def generate_receipt(
    ctx: DemoContext, payment_id: str, idempotency_key: str
) -> str:
    """One receipt for one recorded payment. Returns the document id.

    Finance is read, never touched (BR-FIN-035): the receipt is an
    ``OfficialDocument`` of type ``payment_receipt`` plus its snapshot, and
    the payment row is left exactly as ``record_payment`` wrote it.

    The COMPLETED-request replay happens *before* ``issue_number()`` runs, so
    a re-run burns no receipt number — the second execution returns the first
    receipt, with the first number.
    """
    document = run(
        GenerateReceiptHandler(
            _receipt_configs(ctx),
            _documents(ctx),
            _snapshots(ctx),
            _versions(ctx),
            _definitions(ctx),
            _requests(ctx),
            _audit(ctx),
            _storage(),
            SessionUnitOfWork(ctx.session),
            ctx.session,
        ),
        GenerateReceiptCommand(
            tenant_id=ctx.tenant_id,
            payment_id=payment_id,
            idempotency_key=idempotency_key,
            created_by=ctx.actor_id,
        ),
        f"Receipt for payment {payment_id}",
    )
    return document.id


# ---------------------------------------------------------------------------
# T4 — certificates
# ---------------------------------------------------------------------------


def create_policy(ctx: DemoContext) -> str:
    """The completion policy. Returns the id, existing or new.

    ``exists_code`` is the shipped gate — the create handler returns CONFLICT
    on a duplicate code — so the probe is the handler's own rule read one call
    earlier.
    """
    existing = _policies(ctx).get_by_code(ctx.tenant_id, POLICY_CODE)
    if existing is not None:
        return existing.id
    policy = run(
        CreatePolicyHandler(_policies(ctx), SessionUnitOfWork(ctx.session)),
        CreatePolicyCommand(
            tenant_id=ctx.tenant_id,
            code=POLICY_CODE,
            name=POLICY_NAME,
            criteria=POLICY_CRITERIA,
        ),
        f"Completion policy {POLICY_CODE}",
    )
    return policy.id



def configure_certificates(
    ctx: DemoContext, *, template_id: str, policy_id: str, level_id: str
) -> None:
    """Template + numbering + the one eligible Level + the active policy.

    ``eligible_level_ids`` is what the ``level_eligible`` criterion reads, and
    it is a declaration of which Levels may be certified — not a capacity, a
    threshold, or an academic rule (§4). An upsert on the tenant, probed before
    it is called for the same reason as the receipt config above.
    """
    desired = (
        template_id,
        FIRST_VERSION,
        LOCALE,
        True,
        CERTIFICATE_NUMBERING_PREFIX,
        [level_id],
        policy_id,
    )
    existing = _certificate_configs(ctx).get_by_tenant(ctx.tenant_id)
    if existing is not None and desired == (
        existing.template_id,
        existing.template_version,
        existing.locale,
        existing.numbering_enabled,
        existing.numbering_prefix,
        json.loads(existing.eligible_level_ids or "[]"),
        existing.active_policy_id,
    ):
        return
    run(
        ConfigureCertificatesHandler(
            _certificate_configs(ctx),
            _versions(ctx),
            _policies(ctx),
            SessionUnitOfWork(ctx.session),
        ),
        ConfigureCertificatesCommand(
            tenant_id=ctx.tenant_id,
            template_id=template_id,
            template_version=FIRST_VERSION,
            locale=LOCALE,
            numbering_enabled=True,
            numbering_prefix=CERTIFICATE_NUMBERING_PREFIX,
            eligible_level_ids=[level_id],
            active_policy_id=policy_id,
        ),
        "Certificate configuration",
    )


def draft_certificate(
    ctx: DemoContext, *, level_id: str, student_id: str, idempotency_key: str
) -> str:
    """One DRAFT certificate for one student's Level. Returns the id.

    The eligibility gate is evaluated by the shipped evaluator against the
    active policy: ``level_eligible`` passes because the config lists this
    Level, and ``administrative_approval`` passes because the demo states it
    explicitly — an administrator's decision, which is exactly what that
    criterion means.

    Two shipped guards make the call safely repeatable, and the seed relies on
    the first: the explicit ``idempotency_key`` replays the stored
    certificate, while ``get_active_by_context`` would otherwise refuse a
    second active certificate for the same Level.
    """
    certificate = run(
        CreateCertificateDraftHandler(
            _certificate_configs(ctx),
            _policies(ctx),
            _certificates(ctx),
            _versions(ctx),
            _definitions(ctx),
            _documents(ctx),
            _snapshots(ctx),
            _requests(ctx),
            _audit(ctx),
            _certificate_audit(ctx),
            _storage(),
            SessionUnitOfWork(ctx.session),
            ctx.session,
        ),
        CreateCertificateDraftCommand(
            tenant_id=ctx.tenant_id,
            achievement_context_type=ACHIEVEMENT_CONTEXT,
            context_ref=level_id,
            student_id=student_id,
            administrative_approval=True,
            idempotency_key=idempotency_key,
            created_by=ctx.actor_id,
        ),
        f"Certificate draft for student {student_id}",
    )
    return certificate.id



def issue_certificate(ctx: DemoContext, certificate_id: str) -> None:
    """DRAFT -> ISSUED. The lifecycle is re-read, so a re-run issues nothing.

    REVOKED and reissue are deliberately unseeded: both are shipped, but a
    compact demo (§8) has nothing to say with a revoked certificate that the
    issued one does not already show, and reissue would leave a second
    certificate behind for the same Level.
    """
    certificate = _certificates(ctx).get_by_id(certificate_id)
    if certificate is None:
        raise SeedFailure(
            f"Certificate {certificate_id} is not in the demo tenant"
        )
    if certificate.lifecycle != "DRAFT":
        return
    run(
        IssueCertificateHandler(
            _certificates(ctx),
            _certificate_audit(ctx),
            SessionUnitOfWork(ctx.session),
        ),
        IssueCertificateCommand(
            tenant_id=ctx.tenant_id,
            certificate_id=certificate_id,
            issued_by=ctx.actor_id,
        ),
        f"Issuance of certificate {certificate_id}",
    )



# ---------------------------------------------------------------------------
# The step
# ---------------------------------------------------------------------------


def seed_documents(
    ctx: DemoContext,
    path: PlacementPath,
    enrollments: EnrollmentSet,
    finance: FinanceSet,
) -> DocumentSet:
    """Four templates, two definitions, one document, one receipt, one
    certificate.

    Order is the engine's: a template must be PUBLISHED before a definition
    or a config may reference it, a config must exist before its tier can
    generate, and a certificate must be DRAFT before it can be ISSUED.

    The receipt is generated for the settled payment — the one
    ``seed_finance`` paid in full — because a receipt for a partial payment
    would invite reading a payment plan into the demo, and instalment cadence
    is exactly what §4 forbids inventing.
    """
    if not finance.payment_ids:
        raise SeedFailure("The demo cohort produced no payment to receipt")
    student_id = str(
        get_enrollment(ctx, enrollments.admission_enrollment_id).student_id
    )

    roster_template = publish_template(
        ctx,
        code=ROSTER_TEMPLATE_CODE,
        name=ROSTER_TEMPLATE_NAME,
        body_html=_ROSTER_BODY,
        allowed_schema=_ROSTER_SCHEMA,
        bindings={"rows": "rows"},
        labels=_ROSTER_LABELS,
    )
    sheet_template = publish_template(
        ctx,
        code=SHEET_TEMPLATE_CODE,
        name=SHEET_TEMPLATE_NAME,
        body_html=_SHEET_BODY,
        allowed_schema=_SHEET_SCHEMA,
        bindings={"group_code": "group_code", "students": "students"},
        labels=_SHEET_LABELS,
    )
    receipt_template = publish_template(
        ctx,
        code=RECEIPT_TEMPLATE_CODE,
        name=RECEIPT_TEMPLATE_NAME,
        body_html=_RECEIPT_BODY,
        allowed_schema=_RECEIPT_SCHEMA,
        bindings={"amount": "amount", "method": "method"},
        labels=_RECEIPT_LABELS,
    )
    certificate_template = publish_template(
        ctx,
        code=CERTIFICATE_TEMPLATE_CODE,
        name=CERTIFICATE_TEMPLATE_NAME,
        body_html=_CERTIFICATE_BODY,
        allowed_schema=_CERTIFICATE_SCHEMA,
        bindings={"context_type": "achievement_context_type"},
        labels=_CERTIFICATE_LABELS,
    )

    report_definition_id = create_definition(
        ctx,
        category="report",
        code=REPORT_CODE,
        name=REPORT_NAME,
        data_source_code=REPORT_SOURCE,
        template_id=roster_template,
        default_parameters={"group_id": path.group_id},
    )
    form_definition_id = create_definition(
        ctx,
        category="operational_form",
        code=FORM_CODE,
        name=FORM_NAME,
        data_source_code=FORM_SOURCE,
        template_id=sheet_template,
        default_parameters={"group_id": path.group_id},
    )

    official_document_id = generate_official_document(
        ctx,
        template_id=roster_template,
        data_source_code=DOCUMENT_SOURCE,
        parameters={"group_id": path.group_id},
        source_ref=path.group_id,
        idempotency_key=DOCUMENT_IDEMPOTENCY_KEY,
    )
    finalize_official_document(ctx, official_document_id)

    configure_receipts(ctx, receipt_template)
    receipt_document_id = generate_receipt(
        ctx, finance.payment_ids[0], RECEIPT_IDEMPOTENCY_KEY
    )

    policy_id = create_policy(ctx)
    configure_certificates(
        ctx,
        template_id=certificate_template,
        policy_id=policy_id,
        level_id=path.level_id,
    )
    certificate_id = draft_certificate(
        ctx,
        level_id=path.level_id,
        student_id=student_id,
        idempotency_key=CERTIFICATE_IDEMPOTENCY_KEY,
    )
    issue_certificate(ctx, certificate_id)

    return DocumentSet(
        template_ids=(
            roster_template,
            sheet_template,
            receipt_template,
            certificate_template,
        ),
        report_definition_id=report_definition_id,
        form_definition_id=form_definition_id,
        official_document_id=official_document_id,
        receipt_document_id=receipt_document_id,
        policy_id=policy_id,
        certificate_id=certificate_id,
    )
