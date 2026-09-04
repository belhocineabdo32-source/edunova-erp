"""ACT-16 §9 — the test bed for the demo seed.

Four decisions, each for a reason worth stating.

**Its own database, migrated by Alembic.** ``tests/database.py`` builds the
schema with ``Base.metadata.create_all``, and ``Base.metadata`` registers 57 of
the 77 tables the migrations create: the eight admission tables, ``guardians``,
``student_guardians``, ``group_teacher_assignment``,
``teacher_subject_capability``, the three assessment tables and the four legacy
RBAC tables are Core tables declared outside the ORM registry. A pipeline that
writes across all of them cannot be hosted by that schema. So this module
migrates a scratch database to head and leaves ``edunova_test`` alone — which
is also necessary, because the suite's ``db`` fixture drops and recreates that
schema per test and would pull the tables out from under a running seed.

**Truncation, not re-migration, between tests.** ``upgrade head`` costs about
three seconds; truncating 77 tables costs milliseconds. The migration therefore
runs once per session and each test starts from an empty, fully-migrated
schema.

**A second school, always.** §6 wants proof that no other tenant was touched,
and in a single-school database that check is degenerate — the complement is
empty, so nothing can move in it. The bed provisions a second school that owns
rows of its own, and the tests assert the complement is non-empty *before*
asserting it did not move.

**Preconditions come from the shipped bootstraps, never from the tests.** The
pipeline needs the ``Teacher`` role (``scripts/seed_identity_roles.py``) and the
``Eng`` subject (``scripts/seed_demo_data.py``), and it says so by refusing to
run without them. The bed calls those two scripts rather than manufacturing
their rows, so the tests exercise the operator's real sequence. The demo school
itself is inserted the way ``scripts/create_school.py`` writes it: provisioning
a tenant is not seeding, and §2 is precisely the rule that the seed must not do
it for itself.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.core.config import settings
from app.models.school import School
from app.models.student import Student
from app.models.subject import Subject
from scripts import seed_demo_data, seed_identity_roles
from scripts.demo.context import (
    DEMO_SCHOOL_CODE,
    DEMO_SCHOOL_EMAIL,
    DEMO_SCHOOL_NAME,
)
from scripts.demo.verify import (
    Fingerprint,
    _fingerprint,
    _safe,
    existing_tables,
    tenanted_tables,
)

BACKEND_ROOT = Path(__file__).resolve().parents[3]

# The scratch database's name is the configured test database's plus this
# suffix, and the guard below refuses anything else. A fixture that drops a
# database by name should not be able to name the development one.
SCRATCH_SUFFIX = "_act16"


def _split_url() -> tuple[str, str]:
    """The configured test URL as (everything before the name, the name)."""
    prefix, _, name = settings.TEST_DATABASE_URL.rpartition("/")
    if not name or "?" in name or not name.endswith("_test"):
        raise RuntimeError(
            f"TEST_DATABASE_URL must end in a plain '..._test' database name; "
            f"found {name!r}. Refusing to derive a scratch database from it."
        )
    return prefix, name


def scratch_database_name() -> str:
    _, name = _split_url()
    scratch = f"{name}{SCRATCH_SUFFIX}"
    assert scratch.endswith("_test_act16")  # the only name this may drop
    return scratch


def scratch_url() -> str:
    prefix, _ = _split_url()
    return f"{prefix}/{scratch_database_name()}"


def _admin_url() -> str:
    prefix, _ = _split_url()
    return f"{prefix}/postgres"


def _recreate_scratch_database(*, keep: bool = False) -> None:
    """Drop and (unless ``keep``) create the scratch database.

    Connections other than ours are terminated first: a leftover session from a
    crashed run would otherwise make ``DROP DATABASE`` fail and take the whole
    module with it.
    """
    name = scratch_database_name()
    admin = create_engine(_admin_url(), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            conn.execute(
                text(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = :name AND pid <> pg_backend_pid()"
                ),
                {"name": name},
            )
            conn.execute(text(f'DROP DATABASE IF EXISTS "{name}"'))
            if not keep:
                conn.execute(text(f'CREATE DATABASE "{name}"'))
    finally:
        admin.dispose()


@pytest.fixture(scope="session")
def act16_engine() -> Iterator[Engine]:
    """A scratch database at migration head, for this test session only."""
    _recreate_scratch_database()
    url = scratch_url()
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")

    engine = create_engine(url)
    try:
        yield engine
    finally:
        engine.dispose()
        _recreate_scratch_database(keep=True)


def truncate_all(engine: Engine) -> None:
    """Empty every table except ``alembic_version``.

    ``alembic_version`` survives because the schema does: this leaves a
    migrated, empty database, which is the state each test wants to start from.
    """
    with engine.begin() as conn:
        names = tuple(
            conn.execute(
                text(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public' "
                    "AND table_type = 'BASE TABLE' "
                    "AND table_name <> 'alembic_version'"
                )
            ).scalars()
        )
        if names:
            conn.execute(
                text(
                    "TRUNCATE TABLE "
                    + ", ".join(f'"{name}"' for name in names)
                    + " RESTART IDENTITY CASCADE"
                )
            )


@pytest.fixture()
def clean_session(
    act16_engine: Engine,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[Session]:
    """An empty migrated database, a session on it, and a throwaway artifact root.

    The document steps write real artifacts through the shipped filesystem
    storage, so the storage root is redirected into ``tmp_path``: a test must
    not leave files in the repository's ``storage/`` tree.

    ``seed_demo_data._TENANT_CACHE`` is cleared because it is process-global and
    each test resolves a different demo school id.
    """
    truncate_all(act16_engine)
    monkeypatch.setattr(
        settings, "DOCUMENT_STORAGE_PATH", str(tmp_path / "documents")
    )
    seed_demo_data._TENANT_CACHE.clear()

    factory = sessionmaker(
        bind=act16_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    session = factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def provision_demo_school(session: Session, **overrides: object) -> str:
    """Insert the dedicated demo tenant, exactly as ``create_school.py`` does.

    ``overrides`` exists for the §2 tests, which need a row that carries the
    demo code but is *not* the demo tenant.
    """
    fields: dict[str, object] = {
        "name": DEMO_SCHOOL_NAME,
        "code": DEMO_SCHOOL_CODE,
        "email": DEMO_SCHOOL_EMAIL,
        "phone": "0550000000",
        "address": "Algeria",
        "language": "fr",
        "timezone": "Africa/Algiers",
        "currency": "DZD",
        "subscription_plan": "premium",
        "is_active": True,
    }
    fields.update(overrides)
    school = School(**fields)
    session.add(school)
    session.commit()
    return str(school.id)


OTHER_SCHOOL_CODE = "EDU999"
OTHER_STUDENT_CODE = "STU-OTHER-0001"
OTHER_SUBJECT_CODE = "Eng"


def provision_other_school(session: Session) -> tuple[str, dict[str, tuple[str, ...]]]:
    """A second, unrelated tenant that owns rows of its own.

    Its rows deliberately reuse the demo's own subject code and a student code
    of the same shape: a seed that scoped a probe by code instead of by tenant
    would find them, and the isolation check would then have something real to
    catch. They are inserted directly — this is another school's pre-existing
    data, not something the demo's certified handlers should ever create.

    The student's ``tenant_id`` is set by hand. The live ``students`` table
    carries *both* tenancy columns — ``school_id``, which the legacy model maps,
    and ``tenant_id``, which it does not and which the migration gave a ``''``
    NOT NULL default. A row created through the legacy model alone therefore
    lands with an empty ``tenant_id`` and is attributable to no tenant:
    ``tenanted_tables`` resolves ``students`` by ``tenant_id`` — the ADR-027
    column the certified repositories filter on — so such a row would sit in
    neither tenant's fingerprint and the isolation check would be watching
    nothing. The certified path sets both columns; a fixture that writes rows by
    hand has to do the same by hand.
    """
    school = School(
        name="Riverside Academy", code=OTHER_SCHOOL_CODE, email="other@example.test"
    )
    session.add(school)
    session.flush()
    tenant_id = str(school.id)

    subject = Subject(
        school_id=tenant_id,
        tenant_id=tenant_id,
        code=OTHER_SUBJECT_CODE,
        name="English",
    )
    student = Student(
        school_id=tenant_id,
        student_code=OTHER_STUDENT_CODE,
        first_name="Other",
        last_name="Pupil",
        gender="FEMALE",
    )
    session.add_all((subject, student))
    session.flush()
    session.execute(
        text("UPDATE students SET tenant_id = :tenant WHERE id = :id"),
        {"tenant": tenant_id, "id": str(student.id)},
    )
    session.commit()
    return tenant_id, {
        "schools": (tenant_id,),
        "subjects": (str(subject.id),),
        "students": (str(student.id),),
    }


def provision_preconditions(session: Session) -> None:
    """The two shipped bootstraps the pipeline refuses to run without.

    ``seed_identity_roles.main`` provisions the baseline Identity roles (the
    demo teacher's ``Teacher`` role among them, which §4 forbids the seed to
    create); ``seed_english_subject`` provisions the ``Eng`` subject the
    placement path is built on. Both are idempotent and both take the session,
    so the operator's real sequence is what the tests run.
    """
    seed_identity_roles.main(session)
    seed_demo_data.seed_english_subject(session)


@dataclass(frozen=True)
class DemoBed:
    """A database ready for the seed, plus the ids the tests need to name."""

    session: Session
    tenant_id: str
    other_tenant_id: str
    other_rows: dict[str, tuple[str, ...]] = field(default_factory=dict)


@pytest.fixture()
def bed(clean_session: Session) -> DemoBed:
    """The demo tenant, a second tenant with data, and the preconditions met."""
    tenant_id = provision_demo_school(clean_session)
    other_tenant_id, other_rows = provision_other_school(clean_session)
    provision_preconditions(clean_session)
    return DemoBed(
        session=clean_session,
        tenant_id=tenant_id,
        other_tenant_id=other_tenant_id,
        other_rows=other_rows,
    )


# ---------------------------------------------------------------------------
# Assertion helpers
#
# These read the database with the same catalogue-driven machinery
# ``scripts.demo.verify`` uses, but they are the tests' own instrument: a test
# that only re-read the seed's report would be checking the report, not the
# rows. ``verify``'s primitives are reused for the digest itself (one
# definition of "these rows are unchanged" is better than two), while what gets
# fingerprinted, and the verdict on it, is decided here.
# ---------------------------------------------------------------------------


def tenant_fingerprints(session: Session, tenant_id: str) -> dict[str, Fingerprint]:
    """Count and content digest of one tenant's rows, per tenanted table."""
    return {
        table: _fingerprint(
            session, table, f"t.{_safe(column)} = :tenant", {"tenant": tenant_id}
        )
        for table, column in tenanted_tables(session).items()
    }


def table_counts(session: Session) -> dict[str, int]:
    """Every row in the database, per table — including untenanted ones."""
    return {
        table: int(
            session.execute(text(f"SELECT count(*) FROM {_safe(table)}")).scalar_one()
        )
        for table in existing_tables(session)
    }


def rows_in(session: Session, table: str, tenant_id: str) -> int:
    """How many rows of ``table`` belong to ``tenant_id`` (0 if untenanted)."""
    column = tenanted_tables(session).get(table)
    if column is None:
        return 0
    return int(
        session.execute(
            text(
                f"SELECT count(*) FROM {_safe(table)} t "
                f"WHERE t.{_safe(column)} = :tenant"
            ),
            {"tenant": tenant_id},
        ).scalar_one()
    )
