from app.db.session import Base
from app.infrastructure.persistence.identity.tables import metadata as identity_metadata
from app.infrastructure.persistence.teaching.lesson_table import (
    metadata as teaching_metadata,
)
from app.models import (  # noqa: F401
    academic_year,
    attendance,
    billing,
    class_model,
    enrollment,
    enrollment_group_assignment,
    group,
    learning_session,
    level,
    program,
    school,
    student,
    subject,
    teacher,
    user,
)

for table in identity_metadata.tables.values():
    table.to_metadata(Base.metadata)

for table in teaching_metadata.tables.values():
    table.to_metadata(Base.metadata)

print("=== REGISTERED TABLES ===")
print(list(Base.metadata.tables.keys()))
