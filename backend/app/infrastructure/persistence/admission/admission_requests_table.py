from __future__ import annotations

from sqlalchemy import Column, Date, DateTime, Integer, MetaData, String, Table
from sqlalchemy.dialects.postgresql import ENUM as PgEnum

# ADR-033 §5.2/§11 — ratified greenfield core table (created by migration
# a4e8c2f9b1d6 ``bcmp006_admission_greenfield``; FKs live in PG — core table
# mirrors shapes only, BCMP-002/003/004/005 precedent). Tenant-by-
# construction: ``tenant_id`` NOT NULL from day one (R-1 — greenfield; no
# school_id alias — no legacy reader exists).
#
# ``status`` maps to the PG enum ``admissionstatus``. **ADR-033 §19.3/§19.5
# (Amendment A1, 2026-08-24)** extends that type from three labels to nine;
# migration ``a1b2c3d4e5f7`` (ACT-17) performs the additive
# ``ALTER TYPE ... ADD VALUE`` in an autocommit block. ``create_type=False``
# is unchanged — the type is owned by the migrations; sqlite compiles the
# column to VARCHAR, so the extension is a no-op there and the pre-existing
# NEW/ENROLLED/CANCELLED rows stay valid on both dialects (§19.3).
metadata = MetaData()

admission_status_type = PgEnum(
    "NEW",
    "WAITING",
    "CONTACT_SCHEDULED",
    "CONTACTED",
    "DEFERRED",
    "CONFIRMED",
    "DECLINED",
    "CANCELLED",
    "ENROLLED",
    name="admissionstatus",
    create_type=False,
)

admission_requests_table = Table(
    "admission_requests",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("tenant_id", String(36), nullable=False),
    # Applicant seed — shaped to the production `students` columns
    # (ADR-033 §5.2; capture-only, R-4).
    Column("first_name", String(100), nullable=False),
    Column("last_name", String(100), nullable=False),
    Column("email", String(255), nullable=True),
    Column("phone", String(50), nullable=True),
    # ACT-04: Arabic applicant identity (nullable, additive;
    # migration e5f6a7b8c9d0, Student BC precedent d4e5f6a7b8c9).
    Column("first_name_ar", String(100), nullable=True),
    Column("last_name_ar", String(100), nullable=True),
    Column("guardian_name", String(150), nullable=True),
    Column("guardian_phone", String(50), nullable=True),
    # ACT-27 (ADR-037 §18.6, migration b8c9d0e1f2a3): the nullable
    # identity-only reference to a real guardian — "a reference, not
    # ownership and not a copy", the shape R-7 ratifies for
    # ``enrollments.student_id`` read in the opposite direction. Nullable
    # because every historical request predates ``guardians`` entirely;
    # NOT NULL would move ownership into Admission and contradict ADR-033
    # R-4. FK -> guardians.id in PG (core table mirrors shapes only). The
    # two free-text columns above are RETAINED and are never synchronised
    # with this one in either direction (§18.6).
    Column("guardian_id", String(36), nullable=True),
    # Reference identity (ADR-033 §9) — FK anchors, NOT NULL (R-2).
    Column("program_id", String(36), nullable=False),
    Column("level_id", String(36), nullable=False),
    # Registration UX-01 D1 (RATIFIED 2026-08-19) — the Subject selected
    # during the registration/admission journey. Reference identity to
    # `subjects.id`; nullable so historical requests are preserved without
    # an invented Subject and legacy/API-created requests remain valid.
    Column("subject_id", String(36), nullable=True),
    Column("student_id", String(36), nullable=True),
    # ACT-05: forward traceability to the produced enrollment (nullable,
    # additive; migration f6a7b8c9d0e1; written only by the enroll intake).
    Column("enrollment_id", String(36), nullable=True),
    Column("status", admission_status_type, nullable=False),
    # ACT-19 (ADR-033 §19.5, migration c3d4e5f6a9b1): the CURRENT OPEN
    # follow-up date — a stored projection of the latest contact attempt,
    # nullable and additive. §19.5: "the contact attempt is the source of
    # truth; ``admission_requests.next_follow_up_date`` is a stored
    # projection of the latest open attempt … written only by
    # ``ScheduleContact`` and ``RecordContact``". Indexed
    # (``ix_admission_requests_next_follow_up_date``) because the reception
    # follow-up queue reads one column instead of aggregating the
    # append-only history per request.
    Column("next_follow_up_date", Date(), nullable=True),
    # ConcurrencyToken (ADR-028 P4).
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)