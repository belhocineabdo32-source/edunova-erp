from app.db.session import Base
from app.infrastructure.persistence.document_engine.certificate_tables import (
    metadata as certificate_metadata,
)
from app.infrastructure.persistence.document_engine.data_source_table import (
    metadata as data_source_metadata,
)
from app.infrastructure.persistence.document_engine.document_metadata_table import (
    metadata as document_metadata_metadata,
)
from app.infrastructure.persistence.document_engine.generation_request_table import (
    metadata as generation_request_metadata,
)
from app.infrastructure.persistence.document_engine.official_document_tables import (
    metadata as official_document_metadata,
)
from app.infrastructure.persistence.document_engine.receipt_config_table import (
    metadata as receipt_config_metadata,
)
from app.infrastructure.persistence.document_engine.report_definition_table import (
    metadata as report_definition_metadata,
)
from app.infrastructure.persistence.document_engine.template_tables import (
    metadata as template_metadata,
)
from app.infrastructure.persistence.identity.tables import metadata as identity_metadata
from app.infrastructure.persistence.identifier.identifier_sequences_table import (
    metadata as identifier_sequences_metadata,
)
from app.infrastructure.persistence.enrollment.attendance_consequence_table import (
    metadata as attendance_consequence_metadata,
)
from app.infrastructure.persistence.enrollment.lesson_entitlement_table import (
    metadata as lesson_entitlement_metadata,
)
from app.infrastructure.persistence.outbox.outbox_tables import (
    metadata as outbox_metadata,
)
from app.infrastructure.persistence.program.books_tables import (
    metadata as books_metadata,
)
from app.infrastructure.persistence.academic_content.tables import (
    metadata as academic_content_metadata,
)
from app.infrastructure.persistence.teaching.lesson_table import (
    metadata as teaching_metadata,
)
from app.models import (  # noqa: F401
    academic_year,
    attendance,
    billing,
    class_model,
    curriculum,
    enrollment,
    enrollment_group_assignment,
    group,
    learning_session,
    level,
    program,
    school,
    scope,
    student,
    subject,
    teacher,
    user,
)

for table in identity_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in teaching_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in template_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in certificate_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in report_definition_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in official_document_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in data_source_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in document_metadata_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in generation_request_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in receipt_config_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in books_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in academic_content_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in identifier_sequences_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in lesson_entitlement_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in attendance_consequence_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in outbox_metadata.tables.values():
    table.to_metadata(Base.metadata)

print("=== REGISTERED TABLES ===")
print(list(Base.metadata.tables.keys()))
