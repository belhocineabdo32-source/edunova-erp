"""BCMP-006 (Admission BC) — admission API end-to-end tests (ADR-033 §5/§8/§19).

Covers: authorization gates (admission.view/create/cancel/enroll and the one
new ACT-17 code admission.decide), the 18-endpoint surface
(create/list/get/cancel/enroll/notes, the four §19.4 transitions, the §19.5
status-history read, the ACT-18 schedule-contact/record-contact writes
plus the §19.5 contact-attempt read, the ACT-19 follow-up queue read, and the
ACT-21 management-decision write plus its §19.5 record read),
the ADR-033 §8 intake contract (enrollment
probed same-tenant; the request finishes at ENROLLED **from CONFIRMED**;
missing/foreign enrollment 404; student/program/level mismatch 422),
reference parity (missing program/level 404 — cross-BC frozen readers),
error mapping (400/404/409/422 — an illegal lifecycle edge is 409),
tenant isolation (ownership probe -> 403, tenant-scoped lists), and the
schema boundary (school_id mirror of tenant_id; no version exposed; status
as uppercase token).
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

# ADR-033 §19.7 authorizes exactly one new code, ``admission.decide``. It is
# granted here to exercise the confirm/defer/decline gates; it is SEEDED in
# ACT-21, not by this act, so ``scripts/seed_identity_roles.py`` is untouched.
ADMIN_CODES = (
    "admission.view", "admission.create",
    "admission.cancel", "admission.enroll",
    "admission.decide",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_admission_api.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    # Greenfield core tables are NOT registered on Base.metadata (no
    # legacy ORM model for Admission — ADR-033 §11) — create them
    # explicitly, mirroring the migration DDL.
    from app.infrastructure.persistence.admission.admission_contact_attempts_table import (  # noqa: E501
        admission_contact_attempts_table,
    )
    from app.infrastructure.persistence.admission.admission_management_decisions_table import (  # noqa: E501
        admission_management_decisions_table,
    )
    from app.infrastructure.persistence.admission.admission_notes_table import (
        admission_notes_table,
    )
    from app.infrastructure.persistence.admission.admission_request_status_history_table import (  # noqa: E501
        admission_request_status_history_table,
    )
    from app.infrastructure.persistence.admission.admission_requests_table import (
        admission_requests_table,
    )
    from app.infrastructure.persistence.admission.admission_placement_level_overrides_table import (  # noqa: E501
        admission_placement_level_overrides_table,
    )
    from app.infrastructure.persistence.admission.admission_placement_results_table import (  # noqa: E501
        admission_placement_results_table,
    )
    from app.infrastructure.persistence.admission.admission_placement_tests_table import (  # noqa: E501
        admission_placement_tests_table,
    )
    # ACT-27 (ADR-037 §18.6) — the FK target of ``admission_requests``'
    # nullable ``guardian_id``. Owned by the Students BC; created here only
    # so the admission reference has something real to point at.
    from app.infrastructure.persistence.student.guardian_tables import (
        guardians_table,
    )

    admission_requests_table.create(engine)
    admission_notes_table.create(engine)
    # ACT-17 (ADR-033 §19.5) — the append-only transition log.
    admission_request_status_history_table.create(engine)
    # ACT-18 (ADR-033 §19.5) — the append-only BR-105/109 attempt log.
    admission_contact_attempts_table.create(engine)
    # ACT-21 (ADR-033 §19.5) — the append-only management-decision record.
    admission_management_decisions_table.create(engine)
    # ACT-24 (ADR-033 §20.6 items 2-4) — placement test, its single result,
    # and the append-only override trail beside the recommendation.
    admission_placement_tests_table.create(engine)
    admission_placement_results_table.create(engine)
    admission_placement_level_overrides_table.create(engine)
    # ACT-27 — the guardians table the admission reference points at.
    guardians_table.create(engine)
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture(autouse=True)
def _clean_tables(test_engine):
    with test_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
        # Greenfield core tables are not in Base.metadata — clear them too.
        for table in (
            # FK-safe order: child rows before the parents they point at.
            "admission_placement_level_overrides",
            "admission_placement_results",
            "admission_placement_tests",
            "admission_management_decisions",
            "admission_contact_attempts",
            "admission_request_status_history",
            "admission_notes",
            "admission_requests",
            # ACT-27 — cleared after the requests that reference it.
            "guardians",
        ):
            conn.execute(text(f"DELETE FROM {table}"))
        conn.execute(text("PRAGMA foreign_keys=ON"))
        conn.commit()
    yield


@pytest.fixture
def client(test_engine):
    def override_get_db():
        session = Session(test_engine)
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _seed_refs(engine, tenant_id: str = SCHOOL_A) -> None:
    from app.models.curriculum import Curriculum
    from app.models.level import Level
    from app.models.program import Program

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    session = Session(engine)
    try:
        session.add_all(
            [
                Program(
                    id=f"prog-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    code=f"P{suffix.upper()}", name="Prog",
                ),
                # ADR-044 Phase 1 (Q2): Level is Curriculum-scoped.
                Curriculum(
                    id=f"cur-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    program_id=f"prog-{suffix}",
                    code="CUR", name="Default",
                ),
                Level(
                    id=f"lvl-{suffix}", school_id=tenant_id,
                    tenant_id=tenant_id, version=1,
                    curriculum_id=f"cur-{suffix}",
                    code=f"L{suffix.upper()}", name="Level One",
                ),
            ]
        )
        session.commit()
    finally:
        session.close()


def _seed_student(engine, student_id="stu-1", tenant_id=SCHOOL_A) -> None:
    from app.models.student import Student, StudentStatus

    session = Session(engine)
    try:
        session.add(
            Student(
                id=student_id, school_id=tenant_id, student_code="S-1",
                first_name="Ada", last_name="Lovelace",
                gender="female", enrollment_date=datetime(2026, 1, 1).date(),
                status=StudentStatus.ACTIVE,
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_subject(engine, subject_id="subj-a", tenant_id=SCHOOL_A,
                  name="English", code="Eng") -> None:
    """Registration UX-01 D1 — same-tenant Subject reference."""
    from app.models.subject import Subject

    session = Session(engine)
    try:
        session.add(
            Subject(
                id=subject_id, school_id=tenant_id, tenant_id=tenant_id,
                code=code, name=name, token="EN",
            )
        )
        session.commit()
    finally:
        session.close()


def _seed_guardian(
    engine, guardian_id="grd-a", tenant_id=SCHOOL_A,
    full_name="Karim Benali", full_name_ar="كريم بن علي",
    phone="0555111222",
) -> None:
    """ACT-27 (ADR-037 §18.6) — a guardian owned by the **Students** BC.

    Seeded through the Students repository on purpose: no admission route
    may create a guardian row, so the fixture cannot use one.
    """
    from app.domains.student.entities.guardian import Guardian
    from app.domains.student.identifiers import GuardianId
    from app.infrastructure.persistence.student.guardian_repository import (
        SqlAlchemyGuardianRepository,
    )

    session = Session(engine)
    try:
        SqlAlchemyGuardianRepository(session, tenant_id=tenant_id).add(
            Guardian.register(
                tenant_id=tenant_id,
                full_name=full_name,
                full_name_ar=full_name_ar,
                phone=phone,
                guardian_id=GuardianId(guardian_id),
            )
        )
        session.commit()
    finally:
        session.close()


def _guardian_rows(engine, tenant_id: str | None = None) -> list:
    session = Session(engine)
    try:
        sql = "SELECT * FROM guardians"
        params: dict = {}
        if tenant_id is not None:
            sql += " WHERE tenant_id = :t"
            params["t"] = tenant_id
        return [
            dict(r._mapping)
            for r in session.execute(text(sql + " ORDER BY id"), params)
        ]
    finally:
        session.close()


def _seed_enrollment(
    engine, enrollment_id="enr-a", tenant_id=SCHOOL_A,
    student_id="stu-1", program_id="prog-a", level_id="lvl-a",
    subject_id="subj-a",
) -> None:
    from app.models.enrollment import Enrollment, EnrollmentStatus

    session = Session(engine)
    try:
        session.add(
            Enrollment(
                id=enrollment_id, school_id=tenant_id, tenant_id=tenant_id,
                version=1, level_code="LA", level_name="Level One",
                student_id=student_id, subject_id=subject_id,
                program_id=program_id, level_id=level_id,
                status=EnrollmentStatus.ACTIVE,
            )
        )
        session.commit()
    finally:
        session.close()


def _create_payload(**overrides) -> dict:
    payload = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "program_id": "prog-a",
        "level_id": "lvl-a",
    }
    payload.update(overrides)
    return payload


def _create_request_api(client, token, **overrides) -> dict:
    resp = client.post(
        "/admission-requests",
        json=_create_payload(**overrides),
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _confirm_api(client, token, request_id, reason=None) -> dict:
    """ADR-033 §19.4 narrows the §8 intake to CONFIRMED -> ENROLLED, so every
    enroll test confirms first. Confirmation writes no enrollment row (E-1)."""
    resp = client.post(
        f"/admission-requests/{request_id}/confirm",
        json={} if reason is None else {"reason": reason},
        headers=_auth(token),
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "CONFIRMED"
    return resp.json()


class TestAdmissionAuthorization:
    def test_endpoints_require_authentication(self, client):
        assert client.get("/admission-requests").status_code == 401
        assert (
            client.post(
                "/admission-requests", json=_create_payload()
            ).status_code
            == 401
        )
        assert (
            client.post("/admission-requests/x/cancel").status_code == 401
        )
        assert (
            client.post(
                "/admission-requests/x/enroll", json={"enrollment_id": "e"}
            ).status_code
            == 401
        )
        assert (
            client.post(
                "/admission-requests/x/notes", json={"content": "n"}
            ).status_code
            == 401
        )

    def test_requires_view_permission(self, client, test_engine):
        _provision_user(
            test_engine, "viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "viewer@example.com", "password1"), SCHOOL_A,
        )
        assert (
            client.get("/admission-requests", headers=_auth(token)).status_code
            == 403
        )
        assert (
            client.get("/admission-requests/x", headers=_auth(token)).status_code
            == 403
        )

    def test_requires_create_permission(self, client, test_engine):
        _provision_user(
            test_engine, "creator@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.view",),
        )
        token = _switch(
            client, _login(client, "creator@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/admission-requests", json=_create_payload(), headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_cancel_permission(self, client, test_engine):
        _provision_user(
            test_engine, "canceller@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("admission.view", "admission.create"),
        )
        token = _switch(
            client, _login(client, "canceller@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/admission-requests/x/cancel", headers=_auth(token),
        )
        assert resp.status_code == 403

    def test_requires_enroll_permission(self, client, test_engine):
        _provision_user(
            test_engine, "enroller@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(
                "admission.view", "admission.create", "admission.cancel",
            ),
        )
        token = _switch(
            client, _login(client, "enroller@example.com", "password1"), SCHOOL_A,
        )
        resp = client.post(
            "/admission-requests/x/enroll",
            json={"enrollment_id": "e"},
            headers=_auth(token),
        )
        assert resp.status_code == 403


class TestAdmissionCrud:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token, test_engine

    def test_create_and_get_roundtrip(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        created = _create_request_api(client, token)
        assert created["status"] == "NEW"
        assert created["school_id"] == SCHOOL_A
        assert created["first_name"] == "Ada"
        assert "version" not in created

        fetched = client.get(
            f"/admission-requests/{created['id']}", headers=_auth(token),
        )
        assert fetched.status_code == 200
        assert fetched.json()["id"] == created["id"]

    def test_list_returns_created_requests(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        _create_request_api(client, token)
        resp = client.get("/admission-requests", headers=_auth(token))
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    def test_missing_program_404(self, client, test_engine, admin_ctx):
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(program_id="ghost"),
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_missing_level_404(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(level_id="ghost"),
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_level_not_in_program_422(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        session = Session(test_engine)
        try:
            from app.models.curriculum import Curriculum
            from app.models.level import Level
            from app.models.program import Program

            session.add_all([
                Program(
                    id="prog-other", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, code="PO", name="Other Prog",
                ),
                Curriculum(
                    id="cur-x", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, program_id="prog-other",
                    code="CUR2", name="Default",
                ),
            ])
            session.add(
                Level(
                    id="lvl-x", school_id=SCHOOL_A, tenant_id=SCHOOL_A,
                    version=1, curriculum_id="cur-x",
                    code="LX", name="Other Level",
                )
            )
            session.commit()
        finally:
            session.close()
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(level_id="lvl-x"),
            headers=_auth(token),
        )
        assert resp.status_code == 422

    def test_blank_first_name_400(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(first_name=""),
            headers=_auth(token),
        )
        assert resp.status_code == 422  # pydantic min_length gate

    def test_create_stores_subject_id(self, client, test_engine, admin_ctx):
        # Registration UX-01 D1 (B) — the Admission request stores the
        # selected Subject.
        _seed_refs(test_engine)
        _seed_subject(test_engine)
        client, token, _ = admin_ctx
        created = _create_request_api(
            client, token, subject_id="subj-a",
        )
        assert created["subject_id"] == "subj-a"

    def test_missing_subject_404(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(subject_id="ghost"),
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_enroll_subject_match_is_confirmed(
        self, client, test_engine, admin_ctx,
    ):
        # Registration UX-01 D1 (C) — admission.subject_id == enrollment.
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_enrollment(test_engine)  # subject_id="subj-a"
        client, token, _ = admin_ctx
        request = _create_request_api(client, token, subject_id="subj-a")
        _confirm_api(client, token, request["id"])
        enroll = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        assert enroll.status_code == 200, enroll.text
        assert enroll.json()["status"] == "ENROLLED"
        assert enroll.json()["subject_id"] == "subj-a"

    def test_enroll_subject_mismatch_422(self, client, test_engine, admin_ctx):
        # Registration UX-01 D1 (C negative) — no silent Subject swap.
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)  # subj-a
        _seed_subject(test_engine, subject_id="subj-b", name="French", code="Fre")  # subj-b
        _seed_enrollment(test_engine, subject_id="subj-b")
        client, token, _ = admin_ctx
        request = _create_request_api(client, token, subject_id="subj-a")
        _confirm_api(client, token, request["id"])
        enroll = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        assert enroll.status_code == 422, enroll.text
        assert "subject" in enroll.json()["message"]

    def test_cancel_transitions_to_cancelled(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/cancel", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "CANCELLED"

    def test_cancel_foreign_tenant_404(self, client, test_engine, admin_ctx):
        # Attendance precedent: mutating commands on foreign entities are
        # 404 (no existence leak) — the ID-008A 403 probe is for reads.
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _provision_user(
            test_engine, "other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other_token = _switch(
            client, _login(client, "other@example.com", "password1"), SCHOOL_B,
        )
        resp = client.post(
            f"/admission-requests/{request['id']}/cancel",
            headers=_auth(other_token),
        )
        assert resp.status_code == 404

    def test_get_foreign_id_403(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _provision_user(
            test_engine, "other2@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other_token = _switch(
            client, _login(client, "other2@example.com", "password1"), SCHOOL_B,
        )
        resp = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(other_token),
        )
        assert resp.status_code == 403

    def test_add_note_and_confirm_enrollment(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_enrollment(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        note = client.post(
            f"/admission-requests/{request['id']}/notes",
            json={"content": "Follow up"},
            headers=_auth(token),
        )
        assert note.status_code == 201
        assert note.json()["content"] == "Follow up"
        assert note.json()["admission_request_id"] == request["id"]
        # ADR-033 §8: the enrollment row is created by the Enrollment BC's
        # own surface (seeded above) — admission only confirms it. §19.4
        # requires the request to be CONFIRMED before the intake.
        _confirm_api(client, token, request["id"])
        enroll = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        assert enroll.status_code == 200, enroll.text
        body = enroll.json()
        assert body["status"] == "ENROLLED"
        assert body["student_id"] == "stu-1"

    def test_enroll_missing_enrollment_404(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "ghost"},
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_enroll_foreign_tenant_enrollment_404(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_enrollment(test_engine, tenant_id=SCHOOL_B)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        # same-tenant probe on the enrollment -> foreign tenant is 404
        # (never leaks existence)
        assert resp.status_code == 404

    def test_cancel_then_enroll_409(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_enrollment(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/cancel", headers=_auth(token),
        )
        assert resp.status_code == 200
        resp = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        # CANCELLED is terminal and has no outbound edge in the exhaustive
        # §19.4 matrix -> CONFLICT -> 409 (§5.4 invariant 4).
        assert resp.status_code == 409, resp.text

    def test_enroll_without_confirm_409(self, client, test_engine, admin_ctx):
        """§19.4 narrows the intake to CONFIRMED -> ENROLLED: a never-confirmed
        request is refused even though the enrollment row is valid."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_enrollment(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text


AR_FIRST = "محمد"
AR_LAST = "بن احمد"


class TestAdmissionArabicNames:
    """ACT-04 (P-07): the applicant's Arabic name round-trips through the
    API; a request created without it is still valid (nullable, additive)."""

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token, test_engine

    def test_arabic_roundtrip(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        created = _create_request_api(
            client, token, first_name_ar=AR_FIRST, last_name_ar=AR_LAST,
        )
        assert created["first_name_ar"] == AR_FIRST
        assert created["last_name_ar"] == AR_LAST
        assert created["first_name"] == "Ada"  # Latin unchanged
        fetched = client.get(
            f"/admission-requests/{created['id']}", headers=_auth(token),
        )
        assert fetched.status_code == 200
        assert fetched.json()["first_name_ar"] == AR_FIRST
        assert fetched.json()["last_name_ar"] == AR_LAST

    def test_without_arabic_still_valid(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        created = _create_request_api(client, token)
        assert created["first_name_ar"] is None
        assert created["last_name_ar"] is None

    def test_overlong_arabic_rejected_at_schema(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(first_name_ar="x" * 101),
            headers=_auth(token),
        )
        assert resp.status_code == 422


class TestAdmissionEnrollmentReference:
    """ACT-05 (E-4): the produced enrollment id is returned read-only on
    the response; open requests carry null (nullable, additive)."""

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token, test_engine

    def test_open_request_has_null_enrollment_id(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        created = _create_request_api(client, token)
        assert created["enrollment_id"] is None

    def test_enroll_returns_enrollment_reference(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_enrollment(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _confirm_api(client, token, request["id"])
        enroll = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        assert enroll.status_code == 200, enroll.text
        assert enroll.json()["status"] == "ENROLLED"
        assert enroll.json()["enrollment_id"] == "enr-a"
        # Survives a fresh read.
        fetched = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        )
        assert fetched.status_code == 200
        assert fetched.json()["enrollment_id"] == "enr-a"


class TestAdmissionNotesRead:
    """ACT-06 (BR-108): the read half of the shipped notes capability.
    Notes stay add-only history (OD-1); ordering is created_at asc; the
    ownership probe behaves exactly like the other routes (foreign -> 403,
    missing -> 404, ID-008A)."""

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token, test_engine

    def _add_note(self, client, token, request_id, content):
        resp = client.post(
            f"/admission-requests/{request_id}/notes",
            json={"content": content},
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text

    def test_written_notes_are_readable_in_order(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._add_note(client, token, request["id"], "First contact")
        self._add_note(client, token, request["id"], "Second contact")
        resp = client.get(
            f"/admission-requests/{request['id']}/notes", headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        notes = resp.json()
        assert [n["content"] for n in notes] == ["First contact", "Second contact"]
        assert all(n["school_id"] == SCHOOL_A for n in notes)
        assert all(n["admission_request_id"] == request["id"] for n in notes)

    def test_request_without_notes_returns_empty_list(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.get(
            f"/admission-requests/{request['id']}/notes", headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json() == []

    def test_missing_request_404(self, client, test_engine, admin_ctx):
        client, token, _ = admin_ctx
        resp = client.get(
            "/admission-requests/ghost/notes", headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_foreign_request_403_no_data(self, client, test_engine, admin_ctx):
        # ID-008A: cross-tenant read is 403 - never 404, never note content.
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._add_note(client, token, request["id"], "Tenant A secret")
        _provision_user(
            test_engine, "notes-other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other_token = _switch(
            client, _login(client, "notes-other@example.com", "password1"), SCHOOL_B,
        )
        resp = client.get(
            f"/admission-requests/{request['id']}/notes",
            headers=_auth(other_token),
        )
        assert resp.status_code == 403
        assert "Tenant A secret" not in resp.text

    def test_requires_view_permission(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _provision_user(
            test_engine, "notes-noview@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.create",),
        )
        blind_token = _switch(
            client, _login(client, "notes-noview@example.com", "password1"), SCHOOL_A,
        )
        resp = client.get(
            f"/admission-requests/{request['id']}/notes",
            headers=_auth(blind_token),
        )
        assert resp.status_code == 403


class TestAdmissionPipelineTransitions:
    """ACT-17 — the ADR-033 §19.4 transition routes and the §19.5 log.

    §19.7 is the permission ruling under test: reception work (queue for
    follow-up) reuses ``admission.create``, the three management decisions
    require the ONE new code ``admission.decide``, and reads use
    ``admission.view``. No other code exists."""

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token, test_engine

    def _post(self, client, token, request_id, action, **body):
        return client.post(
            f"/admission-requests/{request_id}/{action}",
            json=body,
            headers=_auth(token),
        )

    def test_transition_routes_require_authentication(self, client):
        for action in ("queue-for-follow-up", "confirm", "defer", "decline"):
            assert (
                client.post(f"/admission-requests/x/{action}").status_code == 401
            )
        assert (
            client.get(
                "/admission-requests/x/status-history"
            ).status_code == 401
        )

    def test_decisions_require_admission_decide(self, client, test_engine):
        """The three management decisions are gated by the one new code; a
        user with every OTHER admission permission is refused."""
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "nodecide@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(
                "admission.view", "admission.create",
                "admission.cancel", "admission.enroll",
            ),
        )
        token = _switch(
            client, _login(client, "nodecide@example.com", "password1"), SCHOOL_A,
        )
        request = _create_request_api(client, token)
        for action in ("confirm", "defer", "decline"):
            resp = self._post(client, token, request["id"], action)
            assert resp.status_code == 403, (action, resp.text)
        # Reception work is NOT gated by admission.decide.
        assert (
            self._post(
                client, token, request["id"], "queue-for-follow-up"
            ).status_code
            == 200
        )

    def test_queue_requires_admission_create(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "viewonly@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.view",),
        )
        token = _switch(
            client, _login(client, "viewonly@example.com", "password1"), SCHOOL_A,
        )
        resp = self._post(client, token, "x", "queue-for-follow-up")
        assert resp.status_code == 403

    def test_status_history_requires_view(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "histnoview@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.create",),
        )
        token = _switch(
            client, _login(client, "histnoview@example.com", "password1"), SCHOOL_A,
        )
        resp = client.get(
            "/admission-requests/x/status-history", headers=_auth(token),
        )
        assert resp.status_code == 403

    @pytest.mark.parametrize(
        ("action", "expected"),
        [
            ("queue-for-follow-up", "WAITING"),
            ("confirm", "CONFIRMED"),
            ("defer", "DEFERRED"),
            ("decline", "DECLINED"),
        ],
    )
    def test_each_transition_from_new(
        self, client, test_engine, admin_ctx, action, expected,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = self._post(client, token, request["id"], action)
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == expected
        assert "version" not in resp.json()
        # The new state survives a fresh read.
        fetched = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        )
        assert fetched.json()["status"] == expected

    def test_illegal_edge_is_409(self, client, test_engine, admin_ctx):
        """DEFERRED -> CONFIRMED is absent from the §19.4 matrix: a deferred
        applicant must be requeued before a decision, and the route refuses
        the shortcut rather than silently allowing it."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert self._post(client, token, request["id"], "defer").status_code == 200
        resp = self._post(client, token, request["id"], "confirm")
        assert resp.status_code == 409, resp.text
        # The refusal changed nothing.
        fetched = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        )
        assert fetched.json()["status"] == "DEFERRED"

    def test_declined_has_no_reopen_edge(self, client, test_engine, admin_ctx):
        """OD-1 item 5: a returning declined applicant is a NEW request, so
        every route out of DECLINED is refused."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert self._post(client, token, request["id"], "decline").status_code == 200
        for action in ("queue-for-follow-up", "confirm", "defer", "decline"):
            resp = self._post(client, token, request["id"], action)
            assert resp.status_code == 409, (action, resp.text)
        assert (
            client.post(
                f"/admission-requests/{request['id']}/cancel",
                headers=_auth(token),
            ).status_code
            == 409
        )

    def test_deferred_can_be_requeued(self, client, test_engine, admin_ctx):
        """DEFERRED is NOT terminal (OD-1 item 4) — the applicant remains in
        history and may be requeued into the waiting pool."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._post(client, token, request["id"], "defer")
        resp = self._post(client, token, request["id"], "queue-for-follow-up")
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "WAITING"

    def test_reason_is_recorded_on_the_history_not_the_request(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = self._post(
            client, token, request["id"], "decline", reason="no capacity",
        )
        assert resp.status_code == 200, resp.text
        assert "reason" not in resp.json()  # a property of the transition
        history = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        )
        assert history.status_code == 200, history.text
        assert history.json()[0]["reason"] == "no capacity"

    def test_body_rejects_smuggled_fields(self, client, test_engine, admin_ctx):
        """``extra='forbid'``: a client cannot smuggle a target status, a
        follow-up date (ACT-19) or a placement flag (§19.8) through the
        transition body."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        for body in (
            {"status": "ENROLLED"},
            {"next_follow_up_date": "2026-09-01"},
            {"placement_group_id": "grp-1"},
        ):
            resp = self._post(client, token, request["id"], "defer", **body)
            assert resp.status_code == 422, (body, resp.text)

    def test_overlong_reason_rejected_at_schema(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = self._post(
            client, token, request["id"], "defer", reason="x" * 501,
        )
        assert resp.status_code == 422

    def test_history_records_every_transition_in_order(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._post(client, token, request["id"], "queue-for-follow-up")
        self._post(client, token, request["id"], "defer")
        self._post(client, token, request["id"], "queue-for-follow-up")
        self._post(client, token, request["id"], "confirm")
        resp = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        entries = resp.json()
        assert [(e["from_status"], e["to_status"]) for e in entries] == [
            ("NEW", "WAITING"),
            ("WAITING", "DEFERRED"),
            ("DEFERRED", "WAITING"),
            ("WAITING", "CONFIRMED"),
        ]
        assert all(e["school_id"] == SCHOOL_A for e in entries)
        assert all(e["admission_request_id"] == request["id"] for e in entries)
        # The actor is the ambient ICurrentUser, captured on every row.
        assert all(e["changed_by"] for e in entries)
        assert all(e["changed_at"] for e in entries)
        assert all("version" not in e for e in entries)

    def test_history_is_append_only_no_write_surface(
        self, client, test_engine, admin_ctx,
    ):
        """§19.5: no UPDATE and no DELETE path may exist at any layer. The
        log's only route is the GET — nothing else is routed, and a
        superseding decision appends rather than rewrites."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._post(client, token, request["id"], "defer")
        path = f"/admission-requests/{request['id']}/status-history"
        for method in ("post", "put", "patch", "delete"):
            resp = getattr(client, method)(path, headers=_auth(token))
            assert resp.status_code == 405, (method, resp.status_code)
        # A reversed decision APPENDS; the original row is still there.
        self._post(client, token, request["id"], "queue-for-follow-up")
        entries = client.get(path, headers=_auth(token)).json()
        assert len(entries) == 2
        assert entries[0]["to_status"] == "DEFERRED"

    def test_history_cancel_and_enroll_rows_carry_null_reason(
        self, client, test_engine, admin_ctx,
    ):
        """Cancel and enroll keep their shipped request bodies — no ``reason``
        was added to them — so their history rows record NULL."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_enrollment(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _confirm_api(client, token, request["id"])
        client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        entries = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        ).json()
        assert [e["to_status"] for e in entries] == ["CONFIRMED", "ENROLLED"]
        assert entries[1]["reason"] is None

    def test_confirm_writes_no_enrollment_row(
        self, client, test_engine, admin_ctx,
    ):
        """E-1 / §19.4: ``Confirm`` creates no enrollment and no group."""
        from app.models.enrollment import Enrollment

        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _confirm_api(client, token, request["id"])
        session = Session(test_engine)
        try:
            assert session.query(Enrollment).count() == 0
        finally:
            session.close()
        assert (
            client.get(
                f"/admission-requests/{request['id']}", headers=_auth(token),
            ).json()["enrollment_id"]
            is None
        )

    def test_history_missing_request_404(self, client, test_engine, admin_ctx):
        client, token, _ = admin_ctx
        resp = client.get(
            "/admission-requests/ghost/status-history", headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_history_foreign_request_403_no_data(
        self, client, test_engine, admin_ctx,
    ):
        # ID-008A: cross-tenant read is 403 — never 404, never log content.
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._post(
            client, token, request["id"], "decline", reason="Tenant A secret",
        )
        _provision_user(
            test_engine, "hist-other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other_token = _switch(
            client, _login(client, "hist-other@example.com", "password1"), SCHOOL_B,
        )
        resp = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(other_token),
        )
        assert resp.status_code == 403
        assert "Tenant A secret" not in resp.text

    def test_transition_on_foreign_request_404(
        self, client, test_engine, admin_ctx,
    ):
        # Mutating commands on foreign entities are 404 (no existence leak).
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _provision_user(
            test_engine, "trans-other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other_token = _switch(
            client, _login(client, "trans-other@example.com", "password1"), SCHOOL_B,
        )
        for action in ("queue-for-follow-up", "confirm", "defer", "decline"):
            resp = self._post(client, other_token, request["id"], action)
            assert resp.status_code == 404, (action, resp.text)

    def test_history_is_tenant_scoped(self, client, test_engine, admin_ctx):
        """Each tenant's log holds only its own rows (TI-1)."""
        _seed_refs(test_engine)
        _seed_refs(test_engine, tenant_id=SCHOOL_B)
        client, token, _ = admin_ctx
        mine = _create_request_api(client, token)
        self._post(client, token, mine["id"], "defer")
        _provision_user(
            test_engine, "tenantb@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        b_token = _switch(
            client, _login(client, "tenantb@example.com", "password1"), SCHOOL_B,
        )
        theirs = client.post(
            "/admission-requests",
            json=_create_payload(program_id="prog-b", level_id="lvl-b"),
            headers=_auth(b_token),
        )
        assert theirs.status_code == 201, theirs.text
        theirs_id = theirs.json()["id"]
        self._post(client, b_token, theirs_id, "decline")
        b_entries = client.get(
            f"/admission-requests/{theirs_id}/status-history",
            headers=_auth(b_token),
        ).json()
        assert len(b_entries) == 1
        assert b_entries[0]["school_id"] == SCHOOL_B
        assert b_entries[0]["admission_request_id"] == theirs_id
        a_entries = client.get(
            f"/admission-requests/{mine['id']}/status-history",
            headers=_auth(token),
        ).json()
        assert len(a_entries) == 1
        assert a_entries[0]["school_id"] == SCHOOL_A

    def test_request_without_transitions_has_empty_history(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        )
        assert resp.status_code == 200
        assert resp.json() == []


class TestExistingRowsRemainValid:
    """ACT-17 field 11 / §19.3 "existing rows stay valid": the live dataset
    is one ``CANCELLED`` request with zero notes. A row written under the
    three-state model must still read, list and behave correctly after the
    enum is extended — the change is additive, never a rewrite."""

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token, test_engine

    def _seed_legacy_row(self, engine, request_id, status):
        """Insert a row exactly as the pre-ACT-17 code would have — the three
        shipped status tokens, no history row, no new columns."""
        from app.infrastructure.persistence.admission.admission_requests_table import (  # noqa: E501
            admission_requests_table,
        )

        now = datetime(2026, 1, 1, 12, 0, 0)
        with engine.begin() as conn:
            conn.execute(
                admission_requests_table.insert().values(
                    id=request_id,
                    tenant_id=SCHOOL_A,
                    first_name="Legacy",
                    last_name="Row",
                    program_id="prog-a",
                    level_id="lvl-a",
                    status=status,
                    version=1,
                    created_at=now,
                    updated_at=now,
                )
            )

    @pytest.mark.parametrize("status", ["NEW", "ENROLLED", "CANCELLED"])
    def test_legacy_row_reads_and_lists(
        self, client, test_engine, admin_ctx, status,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        self._seed_legacy_row(test_engine, f"legacy-{status}", status)
        fetched = client.get(
            f"/admission-requests/legacy-{status}", headers=_auth(token),
        )
        assert fetched.status_code == 200, fetched.text
        assert fetched.json()["status"] == status
        listed = client.get("/admission-requests", headers=_auth(token))
        assert listed.status_code == 200
        assert any(r["id"] == f"legacy-{status}" for r in listed.json())
        # No history row exists for a request that never transitioned here.
        history = client.get(
            f"/admission-requests/legacy-{status}/status-history",
            headers=_auth(token),
        )
        assert history.status_code == 200
        assert history.json() == []

    def test_legacy_new_row_still_transitions(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        self._seed_legacy_row(test_engine, "legacy-open", "NEW")
        resp = client.post(
            "/admission-requests/legacy-open/queue-for-follow-up",
            json={},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "WAITING"
        entries = client.get(
            "/admission-requests/legacy-open/status-history",
            headers=_auth(token),
        ).json()
        assert [(e["from_status"], e["to_status"]) for e in entries] == [
            ("NEW", "WAITING"),
        ]

    @pytest.mark.parametrize("status", ["ENROLLED", "CANCELLED"])
    def test_legacy_terminal_row_stays_terminal(
        self, client, test_engine, admin_ctx, status,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        self._seed_legacy_row(test_engine, f"legacy-term-{status}", status)
        resp = client.post(
            f"/admission-requests/legacy-term-{status}/confirm",
            json={},
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text


FOLLOW_UP = "2026-09-01"


class TestAdmissionContactAttempts:
    """ACT-18 — the BR-105/109 contact history at the HTTP boundary.

    Three routes: the two writes append one attempt row inside the same unit
    of work as the transition, and the read is the log's ONLY other surface.
    §19.7 gates the writes with ``admission.create`` (reception work) and the
    read with ``admission.view``; no new permission code exists.

    ADR-033:465 fixes the shape: "Field set is BR-105 and BR-109 exactly ...
    Append-only. No field beyond BR-105/109 may be invented"."""

    ATTEMPT_FIELDS = {
        "id",
        "school_id",
        "admission_request_id",
        "attempted_at",
        "attempted_by",
        "result",
        "notes",
        "next_follow_up_date",
    }

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "contact-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client,
            _login(client, "contact-admin@example.com", "password1"),
            SCHOOL_A,
        )
        return client, token, test_engine

    def _schedule(self, client, token, request_id, **body):
        body.setdefault("next_follow_up_date", FOLLOW_UP)
        return client.post(
            f"/admission-requests/{request_id}/schedule-contact",
            json=body,
            headers=_auth(token),
        )

    def _record(self, client, token, request_id, **body):
        body.setdefault("result", "no answer")
        return client.post(
            f"/admission-requests/{request_id}/record-contact",
            json=body,
            headers=_auth(token),
        )

    def _log(self, client, token, request_id):
        return client.get(
            f"/admission-requests/{request_id}/contact-attempts",
            headers=_auth(token),
        )

    def _record_after_schedule(self, client, token, request_id, result):
        """``NEW -> CONTACTED`` is not an edge, so a recorded contact always
        goes through ``CONTACT_SCHEDULED`` (or ``WAITING``) first."""
        self._schedule(client, token, request_id)
        return self._record(client, token, request_id, result=result)

    def test_contact_routes_require_authentication(self, client):
        assert (
            client.post(
                "/admission-requests/x/schedule-contact",
                json={"next_follow_up_date": FOLLOW_UP},
            ).status_code
            == 401
        )
        assert (
            client.post(
                "/admission-requests/x/record-contact", json={"result": "r"},
            ).status_code
            == 401
        )
        assert (
            client.get(
                "/admission-requests/x/contact-attempts"
            ).status_code
            == 401
        )

    def test_writes_require_admission_create(self, client, test_engine):
        """§19.7: scheduling and recording a contact are reception work, so
        ``admission.view`` alone is refused on both writes."""
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "cview@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.view",),
        )
        token = _switch(
            client, _login(client, "cview@example.com", "password1"), SCHOOL_A,
        )
        assert self._schedule(client, token, "x").status_code == 403
        assert self._record(client, token, "x").status_code == 403

    def test_writes_are_not_gated_by_admission_decide(
        self, client, test_engine,
    ):
        """§19.7 again, from the other side: a contact attempt is NOT a
        management decision, so the one new code is not required for it."""
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "cnodecide@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=(
                "admission.view", "admission.create",
                "admission.cancel", "admission.enroll",
            ),
        )
        token = _switch(
            client,
            _login(client, "cnodecide@example.com", "password1"),
            SCHOOL_A,
        )
        request = _create_request_api(client, token)
        assert self._schedule(client, token, request["id"]).status_code == 201

    def test_log_requires_admission_view(self, client, test_engine):
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "cnoview@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.create",),
        )
        token = _switch(
            client, _login(client, "cnoview@example.com", "password1"), SCHOOL_A,
        )
        assert self._log(client, token, "x").status_code == 403

    def test_schedule_appends_an_attempt_and_moves_the_request(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = self._schedule(
            client, token, request["id"], notes="called the mother",
        )
        assert resp.status_code == 201, resp.text
        attempt = resp.json()
        assert set(attempt) == self.ATTEMPT_FIELDS
        assert "version" not in attempt
        assert attempt["school_id"] == SCHOOL_A
        assert attempt["admission_request_id"] == request["id"]
        assert attempt["next_follow_up_date"] == FOLLOW_UP
        assert attempt["notes"] == "called the mother"
        # The contact has not happened yet, so there is no result...
        assert attempt["result"] is None
        # ...but the server stamped when and by whom (never the client).
        assert attempt["attempted_at"]
        assert attempt["attempted_by"]
        fetched = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        )
        assert fetched.json()["status"] == "CONTACT_SCHEDULED"

    def test_record_appends_an_attempt_and_moves_the_request(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert self._schedule(client, token, request["id"]).status_code == 201
        resp = self._record(
            client,
            token,
            request["id"],
            result="reached, interested",
            notes="wants a tour",
            next_follow_up_date="2026-09-15",
        )
        assert resp.status_code == 201, resp.text
        attempt = resp.json()
        assert set(attempt) == self.ATTEMPT_FIELDS
        assert attempt["result"] == "reached, interested"
        assert attempt["notes"] == "wants a tour"
        assert attempt["next_follow_up_date"] == "2026-09-15"
        assert attempt["attempted_by"]
        fetched = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        )
        assert fetched.json()["status"] == "CONTACTED"
        # ACT-19 owns the projection column, and this record left a follow-up
        # open, so the request now carries it (§19.5 — a stored projection of
        # the attempt, never a second source of truth).
        assert fetched.json()["next_follow_up_date"] == "2026-09-15"

    def test_record_directly_from_new_is_409(
        self, client, test_engine, admin_ctx,
    ):
        """``NEW -> CONTACTED`` is absent from the exhaustive §19.4 matrix:
        an applicant nobody has queued or scheduled cannot be "contacted"."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = self._record(client, token, request["id"])
        assert resp.status_code == 409, resp.text
        assert self._log(client, token, request["id"]).json() == []

    def test_a_same_state_repeat_is_409(self, client, test_engine, admin_ctx):
        """BR-109 is served by the authorized cycle, not by a self-edge.
        §19.4 has no ``CONTACTED -> CONTACTED`` and the matrix is exhaustive,
        so a second record in a row is refused and appends nothing."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        assert self._record(client, token, request["id"]).status_code == 201
        resp = self._record(client, token, request["id"], result="again")
        assert resp.status_code == 409, resp.text
        entries = self._log(client, token, request["id"]).json()
        assert len(entries) == 2
        assert [e["result"] for e in entries] == [None, "no answer"]

    def test_br_109_multiple_contacts_via_the_authorized_cycle(
        self, client, test_engine, admin_ctx,
    ):
        """BR-109 "a person may be contacted multiple times": each pass round
        ``CONTACT_SCHEDULED -> CONTACTED`` appends its own row, and §19.5's
        "a changed follow-up date is a new attempt" holds — the earlier rows
        are untouched."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        self._record(client, token, request["id"], result="no answer")
        self._schedule(
            client, token, request["id"], next_follow_up_date="2026-09-08",
        )
        assert (
            self._record(
                client, token, request["id"], result="reached at last",
            ).status_code
            == 201
        )
        entries = self._log(client, token, request["id"]).json()
        assert [e["result"] for e in entries] == [
            None, "no answer", None, "reached at last",
        ]
        assert [e["next_follow_up_date"] for e in entries] == [
            FOLLOW_UP, None, "2026-09-08", None,
        ]
        assert len({e["id"] for e in entries}) == 4
        assert all(e["school_id"] == SCHOOL_A for e in entries)

    def test_schedule_requires_the_date(self, client, test_engine, admin_ctx):
        """ADR-033 §19.4: "a scheduled date is required" — enforced at the
        schema boundary, so it is a 422 and never reaches the domain."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/schedule-contact",
            json={"notes": "no date"},
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text
        assert self._log(client, token, request["id"]).json() == []

    def test_record_requires_a_non_blank_result(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        for body in ({}, {"result": ""}):
            resp = client.post(
                f"/admission-requests/{request['id']}/record-contact",
                json=body,
                headers=_auth(token),
            )
            assert resp.status_code == 422, (body, resp.text)

    @pytest.mark.parametrize(
        ("action", "body"),
        [
            ("schedule-contact", {"next_follow_up_date": FOLLOW_UP,
                                  "result": "smuggled"}),
            ("schedule-contact", {"next_follow_up_date": FOLLOW_UP,
                                  "attempted_at": "2020-01-01T00:00:00Z"}),
            ("schedule-contact", {"next_follow_up_date": FOLLOW_UP,
                                  "attempted_by": "someone-else"}),
            ("schedule-contact", {"next_follow_up_date": FOLLOW_UP,
                                  "reminder_at": FOLLOW_UP}),
            ("record-contact", {"result": "ok", "attempted_at":
                                "2020-01-01T00:00:00Z"}),
            ("record-contact", {"result": "ok", "attempted_by": "ghost"}),
            ("record-contact", {"result": "ok", "task_id": "t-1"}),
            ("record-contact", {"result": "ok", "escalate": True}),
        ],
    )
    def test_bodies_reject_smuggled_fields(
        self, client, test_engine, admin_ctx, action, body,
    ):
        """``extra="forbid"``: an append-only row cannot be backdated or
        misattributed by a client, and no reminder/task/escalation field
        exists to be smuggled in (ACT-18 field 14 — those are Operations
        Center, blocked by GOV-07)."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = client.post(
            f"/admission-requests/{request['id']}/{action}",
            json=body,
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_overlong_fields_rejected_at_schema(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert (
            self._schedule(
                client, token, request["id"], notes="n" * 2001,
            ).status_code
            == 422
        )
        assert (
            self._record(
                client, token, request["id"], result="r" * 501,
            ).status_code
            == 422
        )

    def test_log_is_ordered_and_empty_before_any_contact(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        empty = self._log(client, token, request["id"])
        assert empty.status_code == 200
        assert empty.json() == []
        self._schedule(client, token, request["id"])
        self._record(client, token, request["id"], result="second")
        entries = self._log(client, token, request["id"]).json()
        assert [e["result"] for e in entries] == [None, "second"]
        stamps = [e["attempted_at"] for e in entries]
        assert stamps == sorted(stamps)

    def test_the_log_has_no_write_surface(
        self, client, test_engine, admin_ctx,
    ):
        """§19.5 append-only: the GET is the only method on this path. An
        attempt is never updated and never silently deleted (ACT-18 field
        11), so no PATCH and no DELETE may be routed here."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        path = f"/admission-requests/{request['id']}/contact-attempts"
        for method in ("post", "put", "patch", "delete"):
            resp = getattr(client, method)(path, headers=_auth(token))
            assert resp.status_code == 405, (method, resp.status_code)
        assert len(self._log(client, token, request["id"]).json()) == 1

    def test_missing_request_404_on_all_three(
        self, client, test_engine, admin_ctx,
    ):
        client, token, _ = admin_ctx
        assert self._schedule(client, token, "ghost").status_code == 404
        assert self._record(client, token, "ghost").status_code == 404
        assert self._log(client, token, "ghost").status_code == 404

    def test_foreign_request_read_403_no_data(
        self, client, test_engine, admin_ctx,
    ):
        # ID-008A: cross-tenant READ is 403 and leaks no attempt content.
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._record_after_schedule(client, token, request["id"], "Tenant A secret")
        _provision_user(
            test_engine, "cread-other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other_token = _switch(
            client,
            _login(client, "cread-other@example.com", "password1"),
            SCHOOL_B,
        )
        resp = self._log(client, other_token, request["id"])
        assert resp.status_code == 403
        assert "Tenant A secret" not in resp.text

    def test_foreign_request_writes_404_and_append_nothing(
        self, client, test_engine, admin_ctx,
    ):
        # Mutating commands on foreign entities are 404 (no existence leak).
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _provision_user(
            test_engine, "cwrite-other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other_token = _switch(
            client,
            _login(client, "cwrite-other@example.com", "password1"),
            SCHOOL_B,
        )
        assert self._schedule(client, other_token, request["id"]).status_code == 404
        assert self._record(client, other_token, request["id"]).status_code == 404
        assert self._log(client, token, request["id"]).json() == []

    def test_the_log_is_tenant_scoped(self, client, test_engine, admin_ctx):
        """TI-1: each tenant's attempt log holds only its own rows."""
        _seed_refs(test_engine)
        _seed_refs(test_engine, tenant_id=SCHOOL_B)
        client, token, _ = admin_ctx
        mine = _create_request_api(client, token)
        self._schedule(client, token, mine["id"], notes="tenant A note")
        _provision_user(
            test_engine, "ctenantb@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        b_token = _switch(
            client, _login(client, "ctenantb@example.com", "password1"), SCHOOL_B,
        )
        theirs = client.post(
            "/admission-requests",
            json=_create_payload(program_id="prog-b", level_id="lvl-b"),
            headers=_auth(b_token),
        )
        assert theirs.status_code == 201, theirs.text
        theirs_id = theirs.json()["id"]
        assert self._schedule(client, b_token, theirs_id).status_code == 201
        b_entries = self._log(client, b_token, theirs_id).json()
        assert len(b_entries) == 1
        assert b_entries[0]["school_id"] == SCHOOL_B
        assert b_entries[0]["admission_request_id"] == theirs_id
        assert b_entries[0]["notes"] is None
        a_entries = self._log(client, token, mine["id"]).json()
        assert len(a_entries) == 1
        assert a_entries[0]["school_id"] == SCHOOL_A
        assert a_entries[0]["notes"] == "tenant A note"

    def test_an_attempt_is_not_an_admission_note(
        self, client, test_engine, admin_ctx,
    ):
        """ACT-18 field 14: "A contact attempt is not an admission note and
        must not replace or absorb it." The two logs are separate surfaces
        and neither leaks into the other."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        client.post(
            f"/admission-requests/{request['id']}/notes",
            json={"content": "on the request"},
            headers=_auth(token),
        )
        self._schedule(client, token, request["id"], notes="on the attempt")
        attempts = self._log(client, token, request["id"]).json()
        assert [a["notes"] for a in attempts] == ["on the attempt"]
        assert all("content" not in a for a in attempts)
        notes = client.get(
            f"/admission-requests/{request['id']}/notes", headers=_auth(token),
        ).json()
        assert [n["content"] for n in notes] == ["on the request"]
        assert all("result" not in n for n in notes)

    def test_the_transition_history_does_not_absorb_the_result(
        self, client, test_engine, admin_ctx,
    ):
        """The attempt carries ``result``/``notes``; copying either into the
        status-history ``reason`` would be the same conflation. The two rows
        land together but stay distinct."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        self._record(client, token, request["id"], result="reached, interested")
        history = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        ).json()
        assert [(e["from_status"], e["to_status"]) for e in history] == [
            ("NEW", "CONTACT_SCHEDULED"),
            ("CONTACT_SCHEDULED", "CONTACTED"),
        ]
        assert all(e["reason"] is None for e in history)
        attempts = self._log(client, token, request["id"]).json()
        assert len(attempts) == len(history) == 2
        assert attempts[1]["result"] == "reached, interested"


class TestAdmissionFollowUpQueue:
    """ACT-19 — ``GET /admission-requests/follow-ups?due_on=YYYY-MM-DD`` and the
    ``next_follow_up_date`` projection at the HTTP boundary (ADR-033 §19.5).

    "Call these parents today" is one indexed query, not a per-request
    aggregate over the append-only attempt log. §19.7 gates the read with
    ``admission.view`` and creates no permission code; the projection is
    response-only, because §19.5 makes the attempt the source of truth and "a
    changed follow-up date is a new attempt", never an edit."""

    PATH = "/admission-requests/follow-ups"

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "followup-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client,
            _login(client, "followup-admin@example.com", "password1"),
            SCHOOL_A,
        )
        return client, token, test_engine

    def _queue(self, client, token, due_on=FOLLOW_UP):
        params = {} if due_on is None else {"due_on": due_on}
        return client.get(self.PATH, params=params, headers=_auth(token))

    def _schedule(self, client, token, request_id, **body):
        body.setdefault("next_follow_up_date", FOLLOW_UP)
        return client.post(
            f"/admission-requests/{request_id}/schedule-contact",
            json=body,
            headers=_auth(token),
        )

    def _record(self, client, token, request_id, **body):
        body.setdefault("result", "no answer")
        return client.post(
            f"/admission-requests/{request_id}/record-contact",
            json=body,
            headers=_auth(token),
        )

    # -- authorization -----------------------------------------------------

    def test_requires_authentication(self, client):
        assert client.get(self.PATH, params={"due_on": FOLLOW_UP}).status_code == 401

    def test_requires_admission_view(self, client, test_engine):
        """§19.7: reads are ``admission.view``. A user with write permission
        but no read permission is refused, like every other admission read."""
        _provision_user(
            test_engine, "fq-noview@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.create",),
        )
        token = _switch(
            client, _login(client, "fq-noview@example.com", "password1"), SCHOOL_A,
        )
        assert self._queue(client, token).status_code == 403

    def test_view_alone_is_enough(self, client, test_engine):
        """§19.7 from the other side: "ACT-17 through ACT-22 may create no
        permission code beyond ``admission.decide``", and a reception queue is
        a read — neither ``admission.create`` nor ``admission.decide`` is
        required to look at it."""
        _provision_user(
            test_engine, "fq-viewonly@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.view",),
        )
        token = _switch(
            client, _login(client, "fq-viewonly@example.com", "password1"), SCHOOL_A,
        )
        resp = self._queue(client, token)
        assert resp.status_code == 200, resp.text
        assert resp.json() == []

    # -- the day parameter -------------------------------------------------

    def test_due_on_is_required(self, client, test_engine, admin_ctx):
        """"Today" is a business-day judgment and no source ratifies a school
        timezone, so the server never guesses the day: ``due_on`` is required
        and a missing one is a 422 at the schema boundary."""
        client, token, _ = admin_ctx
        assert self._queue(client, token, due_on=None).status_code == 422

    @pytest.mark.parametrize(
        "bad",
        ["today", "2026-13-01", "01-09-2026", "", "2026-09-01T09:30:00Z", "tomorrow"],
    )
    def test_malformed_due_on_is_422(self, client, test_engine, admin_ctx, bad):
        """The parameter is a calendar date, not a moment and not a word.
        "today" in particular is refused: the server does not resolve business
        days, because no source ratifies a school timezone."""
        client, token, _ = admin_ctx
        assert self._queue(client, token, due_on=bad).status_code == 422

    def test_a_midnight_timestamp_normalizes_to_that_calendar_day(
        self, client, test_engine, admin_ctx,
    ):
        """Pydantic coerces an exact-midnight timestamp to its date, which is
        harmless — it names the same calendar day, and the projection is a date
        so no hidden hour can shift the request across midnight."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        resp = self._queue(client, token, due_on="2026-09-01T00:00:00Z")
        assert resp.status_code == 200, resp.text
        assert [r["id"] for r in resp.json()] == [request["id"]]

    def test_the_static_segment_is_not_swallowed_as_a_request_id(
        self, client, test_engine, admin_ctx,
    ):
        """FastAPI matches in declaration order, so ``/follow-ups`` must be
        declared before ``/{request_id}``. If it were not, this call would be
        a lookup for a request whose id is "follow-ups" and would 404."""
        client, token, _ = admin_ctx
        resp = self._queue(client, token)
        assert resp.status_code == 200, resp.text
        assert isinstance(resp.json(), list)
        # And the id route still works for a real id, unshadowed.
        _seed_refs(test_engine)
        request = _create_request_api(client, token)
        assert client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).status_code == 200

    # -- the queue itself --------------------------------------------------

    def test_a_scheduled_contact_puts_the_request_on_that_days_queue(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert self._schedule(client, token, request["id"]).status_code == 201

        resp = self._queue(client, token)
        assert resp.status_code == 200, resp.text
        rows = resp.json()
        assert [r["id"] for r in rows] == [request["id"]]
        assert rows[0]["next_follow_up_date"] == FOLLOW_UP
        assert rows[0]["status"] == "CONTACT_SCHEDULED"
        # The receptionist gets the person to call, with the ADR-027 mirror and
        # no concurrency token (ADR-028 P4).
        assert rows[0]["school_id"] == SCHOOL_A
        assert rows[0]["first_name"] == "Ada"
        assert "version" not in rows[0]

    def test_a_request_with_no_follow_up_date_is_absent(
        self, client, test_engine, admin_ctx,
    ):
        """Plan ACT-19 field 12 — "a request with no follow-up date is absent
        rather than defaulted into the queue". A brand-new request nobody has
        contacted carries NULL and does not appear."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        untouched = _create_request_api(client, token)
        assert untouched["next_follow_up_date"] is None
        assert self._queue(client, token).json() == []

    def test_the_day_before_and_after_are_empty(
        self, client, test_engine, admin_ctx,
    ):
        """The queue answers one business day. "Due or overdue" would be the
        overdue concept §19.6 keeps forbidden (field 14), so yesterday's
        follow-up does not leak into today and tomorrow's does not arrive
        early."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        assert self._queue(client, token, due_on="2026-08-31").json() == []
        assert self._queue(client, token, due_on="2026-09-02").json() == []
        assert len(self._queue(client, token).json()) == 1

    def test_a_concluding_contact_removes_the_request_from_the_queue(
        self, client, test_engine, admin_ctx,
    ):
        """"The **current open** follow-up date" (ADR-033:467): a call that
        needs no callback leaves nothing open, so the request drops out instead
        of lingering on a past date."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        assert len(self._queue(client, token).json()) == 1

        self._record(client, token, request["id"], result="confirmed, all set")
        assert self._queue(client, token).json() == []
        fetched = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).json()
        assert fetched["next_follow_up_date"] is None
        assert fetched["status"] == "CONTACTED"

    def test_a_reschedule_moves_the_request_to_the_new_day(
        self, client, test_engine, admin_ctx,
    ):
        """§19.5 — the column is "never the place a correction is made": the
        new date arrives as a NEW attempt, and the queue follows the latest
        one across the BR-109 cycle."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        self._record(
            client, token, request["id"],
            result="no answer", next_follow_up_date="2026-09-08",
        )
        assert self._queue(client, token).json() == []
        moved = self._queue(client, token, due_on="2026-09-08").json()
        assert [r["id"] for r in moved] == [request["id"]]
        assert moved[0]["next_follow_up_date"] == "2026-09-08"

    def test_the_projection_matches_the_latest_attempt(
        self, client, test_engine, admin_ctx,
    ):
        """Field 11's explicit requirement, end to end: whatever the last row
        of the attempt log says, the queue and the request agree with it — the
        attempt is the source of truth and the column is its projection."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        self._record(
            client, token, request["id"],
            result="no answer", next_follow_up_date="2026-09-08",
        )
        self._schedule(client, token, request["id"], next_follow_up_date="2026-09-15")

        attempts = client.get(
            f"/admission-requests/{request['id']}/contact-attempts",
            headers=_auth(token),
        ).json()
        latest = attempts[-1]["next_follow_up_date"]
        assert latest == "2026-09-15"
        fetched = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).json()
        assert fetched["next_follow_up_date"] == latest
        assert [r["id"] for r in self._queue(client, token, due_on=latest).json()] == [
            request["id"]
        ]
        # The earlier dates are history, not queue entries.
        assert self._queue(client, token, due_on=FOLLOW_UP).json() == []
        assert self._queue(client, token, due_on="2026-09-08").json() == []

    def test_a_refused_transition_leaves_the_queue_untouched(
        self, client, test_engine, admin_ctx,
    ):
        """The projection is assigned after the §19.4 guard accepts, so a 409
        cannot put a request on a call list the history never agreed to."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        # NEW -> CONTACTED is absent from the exhaustive matrix.
        assert self._record(
            client, token, request["id"], next_follow_up_date=FOLLOW_UP,
        ).status_code == 409
        assert self._queue(client, token).json() == []
        assert client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).json()["next_follow_up_date"] is None

    def test_ordering_is_longest_waiting_first(
        self, client, test_engine, admin_ctx,
    ):
        """A call list is worked from the top, so it is ``created_at`` asc —
        the opposite of the newest-first browse list."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        first = _create_request_api(client, token, first_name="Older")
        second = _create_request_api(client, token, first_name="Newer")
        self._schedule(client, token, first["id"])
        self._schedule(client, token, second["id"])
        rows = self._queue(client, token).json()
        assert [r["first_name"] for r in rows] == ["Older", "Newer"]

    def test_the_queue_is_tenant_scoped(self, client, test_engine, admin_ctx):
        """TI-1/P3 — one school's call list never contains another's."""
        _seed_refs(test_engine)
        _seed_refs(test_engine, tenant_id=SCHOOL_B)
        client, token, _ = admin_ctx
        mine = _create_request_api(client, token, first_name="MineA")
        self._schedule(client, token, mine["id"])

        _provision_user(
            test_engine, "fq-tenantb@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        b_token = _switch(
            client, _login(client, "fq-tenantb@example.com", "password1"), SCHOOL_B,
        )
        theirs = client.post(
            "/admission-requests",
            json=_create_payload(
                program_id="prog-b", level_id="lvl-b", first_name="TheirsB",
            ),
            headers=_auth(b_token),
        )
        assert theirs.status_code == 201, theirs.text
        assert self._schedule(client, b_token, theirs.json()["id"]).status_code == 201

        a_rows = self._queue(client, token).json()
        assert [r["first_name"] for r in a_rows] == ["MineA"]
        assert all(r["school_id"] == SCHOOL_A for r in a_rows)
        b_rows = self._queue(client, b_token).json()
        assert [r["first_name"] for r in b_rows] == ["TheirsB"]
        assert all(r["school_id"] == SCHOOL_B for r in b_rows)

    # -- the projection is response-only ----------------------------------

    def test_the_projection_is_not_accepted_on_create(
        self, client, test_engine, admin_ctx,
    ):
        """§19.5 — "written only by ``ScheduleContact`` and ``RecordContact``".
        ``extra="forbid"`` means a client cannot seed a follow-up date at
        creation time, which would be a projection with no attempt behind it."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        resp = client.post(
            "/admission-requests",
            json=_create_payload(next_follow_up_date=FOLLOW_UP),
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_the_queue_has_no_write_surface(
        self, client, test_engine, admin_ctx,
    ):
        """The GET is the only method on the path. There is no endpoint that
        edits the date: §19.5 says a change is a new attempt, so a PATCH here
        would be a second way to write the projection."""
        client, token, _ = admin_ctx
        for method in ("post", "put", "patch", "delete"):
            resp = getattr(client, method)(
                self.PATH, params={"due_on": FOLLOW_UP}, headers=_auth(token),
            )
            assert resp.status_code == 405, (method, resp.status_code)

    def test_the_queue_invents_no_operations_center_state(
        self, client, test_engine, admin_ctx,
    ):
        """Field 14 / §19.6 — no overdue bucket, no escalation, no reminder and
        no task. The rows are admission requests and nothing more, and no such
        query parameter is accepted either."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._schedule(client, token, request["id"])
        row = self._queue(client, token).json()[0]
        forbidden = (
            "overdue", "escalat", "reminder", "notification", "task", "expir",
        )
        assert not [k for k in row if any(t in k for t in forbidden)]
        for param in ("overdue", "escalate", "include_overdue", "due_before"):
            resp = client.get(
                self.PATH,
                params={"due_on": FOLLOW_UP, param: "true"},
                headers=_auth(token),
            )
            # Unknown query parameters are ignored by FastAPI, so the contract
            # is that they change nothing — the day asked for is the day given.
            assert resp.status_code == 200, (param, resp.text)
            assert [r["id"] for r in resp.json()] == [request["id"]]


DECISIONS = ("open_group", "delay", "reject", "merge", "open_multiple", "split")


class TestAdmissionManagementDecisions:
    """ACT-21 — ``POST/GET /admission-requests/{id}/management-decisions``
    (ADR-033 §19.5).

    The load-bearing property is negative: **recording a decision executes
    nothing**. §19.3 gives the decision no pipeline state, so the POST moves no
    status, bumps no version, appends no status-history row, creates no group
    and writes no enrollment (E-1). What it does is append one durable,
    attributed row — and §19.7 gates that on the one new code
    ``admission.decide``, the same gate as confirm/defer/decline."""

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "decide-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client,
            _login(client, "decide-admin@example.com", "password1"),
            SCHOOL_A,
        )
        return client, token, test_engine

    def _path(self, request_id):
        return f"/admission-requests/{request_id}/management-decisions"

    def _decide(self, client, token, request_id, **body):
        body.setdefault("decision", "open_group")
        return client.post(
            self._path(request_id), json=body, headers=_auth(token),
        )

    def _record(self, client, token, request_id, **body):
        resp = self._decide(client, token, request_id, **body)
        assert resp.status_code == 201, resp.text
        return resp.json()

    def _list(self, client, token, request_id):
        return client.get(self._path(request_id), headers=_auth(token))

    # -- authorization (§19.7) ---------------------------------------------

    def test_requires_authentication(self, client, test_engine):
        assert client.post(self._path("any"), json={"decision": "delay"}).status_code == 401
        assert client.get(self._path("any")).status_code == 401

    def test_recording_requires_admission_decide(self, client, test_engine):
        """Plan field 11 — "a principal without the permission is refused".
        ``admission.create`` is reception's write code; a management decision is
        not a reception write."""
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "md-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        admin = _switch(
            client, _login(client, "md-admin@example.com", "password1"), SCHOOL_A,
        )
        request = _create_request_api(client, admin)

        _provision_user(
            test_engine, "md-nodecide@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("admission.view", "admission.create"),
        )
        token = _switch(
            client, _login(client, "md-nodecide@example.com", "password1"), SCHOOL_A,
        )
        assert self._decide(client, token, request["id"]).status_code == 403
        assert self._list(client, token, request["id"]).json() == []

    def test_create_alone_cannot_decline_either(self, client, test_engine):
        """The same gate from the other side, and the reason ACT-21 adds no
        code: ``admission.decide`` already covers every management judgment —
        confirm, defer, decline and now the recorded decision. A principal
        holding only ``admission.create`` reaches none of them."""
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "md-admin2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        admin = _switch(
            client, _login(client, "md-admin2@example.com", "password1"), SCHOOL_A,
        )
        request = _create_request_api(client, admin)

        _provision_user(
            test_engine, "md-createonly@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.create",),
        )
        token = _switch(
            client, _login(client, "md-createonly@example.com", "password1"),
            SCHOOL_A,
        )
        assert client.post(
            f"/admission-requests/{request['id']}/decline",
            json={"reason": "not this year"},
            headers=_auth(token),
        ).status_code == 403
        assert self._decide(client, token, request["id"]).status_code == 403

    def test_reading_requires_only_admission_view(self, client, test_engine):
        """§19.7: reads are ``admission.view``. Looking at what was decided is
        not itself a decision, so the read does not require ``admission.decide``
        — and no new read code is created for it."""
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "md-admin3@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        admin = _switch(
            client, _login(client, "md-admin3@example.com", "password1"), SCHOOL_A,
        )
        request = _create_request_api(client, admin)
        self._record(client, admin, request["id"], decision="delay")

        _provision_user(
            test_engine, "md-viewonly@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.view",),
        )
        token = _switch(
            client, _login(client, "md-viewonly@example.com", "password1"), SCHOOL_A,
        )
        resp = self._list(client, token, request["id"])
        assert resp.status_code == 200, resp.text
        assert [r["decision"] for r in resp.json()] == ["delay"]

    # -- the record is durable and attributed ------------------------------

    def test_the_decision_is_durable_and_attributed(
        self, client, test_engine, admin_ctx,
    ):
        """Plan field 11 — "the decision is durable and attributed". The row
        survives the request that created it, and carries who decided and when
        plus the demand context it was taken against."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)

        created = self._record(
            client, token, request["id"], decision="split", rationale="two rooms",
        )
        assert created["school_id"] == SCHOOL_A
        assert created["admission_request_id"] == request["id"]
        assert created["decision"] == "split"
        assert created["rationale"] == "two rooms"
        assert created["decided_by"]
        assert created["decided_at"]
        assert created["program_id"] == "prog-a"
        assert created["level_id"] == "lvl-a"
        assert created["pending_demand_count"] == 1

        fetched = self._list(client, token, request["id"]).json()
        assert len(fetched) == 1
        assert {k: v for k, v in fetched[0].items() if k != "decided_at"} == {
            k: v for k, v in created.items() if k != "decided_at"
        }

    @pytest.mark.parametrize("decision", DECISIONS)
    def test_every_ratified_decision_is_accepted(
        self, client, test_engine, admin_ctx, decision,
    ):
        """§19.5 ratifies six values, not five: the plan's field 6 quotes the
        ACT-20 *recommendation* labels by mistake, and ADR-033:466 is the
        authority."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert self._record(
            client, token, request["id"], decision=decision,
        )["decision"] == decision

    def test_the_rationale_is_optional_and_bounded(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert self._record(client, token, request["id"])["rationale"] is None
        assert self._record(
            client, token, request["id"], rationale="x" * 500,
        )["rationale"] == "x" * 500
        assert self._decide(
            client, token, request["id"], rationale="x" * 501,
        ).status_code == 422

    def test_the_history_is_ordered_and_append_only(
        self, client, test_engine, admin_ctx,
    ):
        """Field 12 — a superseded decision is a new row, never an edit, so both
        stay visible oldest-first."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._record(client, token, request["id"], decision="delay")
        self._record(client, token, request["id"], decision="open_group")

        rows = self._list(client, token, request["id"]).json()
        assert [r["decision"] for r in rows] == ["delay", "open_group"]
        assert len({r["id"] for r in rows}) == 2

    def test_an_undecided_request_has_an_empty_record(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        resp = self._list(client, token, request["id"])
        assert resp.status_code == 200, resp.text
        assert resp.json() == []

    # -- recording executes nothing (§19.5 / plan field 11) ----------------

    def test_recording_creates_no_group_and_moves_no_status(
        self, client, test_engine, admin_ctx,
    ):
        """Plan field 11 — "recording a decision creates no group". Every one of
        the six values is recorded against the same request and the request comes
        out byte-identical: same status, same follow-up date, no student and no
        enrollment, and not one extra status-history row."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        before = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).json()
        history_before = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        ).json()

        for decision in DECISIONS:
            self._record(client, token, request["id"], decision=decision)

        after = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).json()
        assert after == before
        assert after["status"] == "NEW"
        assert after["student_id"] is None
        assert after["enrollment_id"] is None
        history_after = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        ).json()
        assert history_after == history_before

    def test_reject_does_not_decline_and_delay_does_not_defer(
        self, client, test_engine, admin_ctx,
    ):
        """The two values that share vocabulary with §19.4 edges. DECLINED and
        DEFERRED stay reachable only through ``/decline`` and ``/defer``."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._record(client, token, request["id"], decision="reject")
        self._record(client, token, request["id"], decision="delay")
        assert client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).json()["status"] == "NEW"

    # -- the schema boundary -----------------------------------------------

    @pytest.mark.parametrize(
        "bad",
        ["approve", "recommended", "urgent", "insufficient", "OPEN_GROUP", "", "queue"],
    )
    def test_an_unratified_decision_is_422(
        self, client, test_engine, admin_ctx, bad,
    ):
        """§19.5 ratifies six values; ``approve`` is not one of them and neither
        is any ACT-20 recommendation label. The enum refuses the string at the
        boundary, so no row with invented vocabulary is ever appended (§19.6)."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert self._decide(
            client, token, request["id"], decision=bad,
        ).status_code == 422
        assert self._list(client, token, request["id"]).json() == []

    def test_the_decision_is_required(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert client.post(
            self._path(request["id"]), json={}, headers=_auth(token),
        ).status_code == 422

    @pytest.mark.parametrize(
        "extra",
        [
            {"program_id": "prog-b"},
            {"level_id": "lvl-b"},
            {"pending_demand_count": 99},
            {"recommendation_id": "rec-1"},
            {"decided_at": "2026-01-01T00:00:00Z"},
            {"decided_by": "someone-else"},
            {"tenant_id": SCHOOL_B},
            {"school_id": SCHOOL_B},
            {"group_id": "grp-1"},
            {"status": "CONFIRMED"},
            {"execute": True},
            {"apply": True},
            {"approved": True},
            {"version": 1},
        ],
    )
    def test_the_body_forbids_everything_it_does_not_ratify(
        self, client, test_engine, admin_ctx, extra,
    ):
        """``extra="forbid"`` — the demand context is the server's (so a client
        cannot assert its own count), there is no recommendation to reference
        (§19.8), attribution and timestamp are the server's (so an append-only
        row cannot be backdated), and there is no side effect to opt into."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        assert self._decide(
            client, token, request["id"], **extra,
        ).status_code == 422

    def test_the_response_exposes_exactly_the_ten_ratified_fields(
        self, client, test_engine, admin_ctx,
    ):
        """§19.5's column set, no ``version`` (ADR-028 P4), ``school_id`` as the
        tenant mirror (ADR-027) and no operations-centre vocabulary (§19.6)."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        row = self._record(client, token, request["id"])
        assert set(row) == {
            "id", "school_id", "admission_request_id", "decision",
            "decided_by", "decided_at", "rationale", "program_id",
            "level_id", "pending_demand_count",
        }
        assert "tenant_id" not in row
        for forbidden in (
            "version", "group", "enrollment", "overdue", "escalat", "reminder",
            "task", "expir", "approv", "queue", "recommend",
        ):
            assert not [k for k in row if forbidden in k], forbidden

    def test_the_demand_count_is_the_servers(
        self, client, test_engine, admin_ctx,
    ):
        """The snapshot is a COUNT over the pre-decision pool for the request's
        own program/level, computed server-side. Three waiting applicants for one
        pair means three, whatever the client would have preferred."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        first = _create_request_api(client, token)
        _create_request_api(client, token, first_name="Second")
        _create_request_api(client, token, first_name="Third")
        assert self._record(
            client, token, first["id"],
        )["pending_demand_count"] == 3

    def test_the_count_excludes_requests_already_decided_or_closed(
        self, client, test_engine, admin_ctx,
    ):
        """The pool is NEW/WAITING/CONTACT_SCHEDULED/CONTACTED — the four
        pre-decision states. A CONFIRMED request has been decided and a
        CANCELLED one is closed, so neither is unmet demand any more."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        mine = _create_request_api(client, token)
        confirmed = _create_request_api(client, token, first_name="Confirmed")
        cancelled = _create_request_api(client, token, first_name="Cancelled")
        _confirm_api(client, token, confirmed["id"])
        assert client.post(
            f"/admission-requests/{cancelled['id']}/cancel", headers=_auth(token),
        ).status_code == 200
        assert self._record(
            client, token, mine["id"],
        )["pending_demand_count"] == 1

    # -- tenant isolation ---------------------------------------------------

    def test_missing_request_404_on_both_methods(
        self, client, test_engine, admin_ctx,
    ):
        client, token, _ = admin_ctx
        assert self._decide(client, token, "ghost").status_code == 404
        assert self._list(client, token, "ghost").status_code == 404

    def test_foreign_request_read_403_no_data(
        self, client, test_engine, admin_ctx,
    ):
        # ID-008A: cross-tenant READ is 403 and leaks no rationale content.
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._record(client, token, request["id"], rationale="Tenant A secret")
        _provision_user(
            test_engine, "mdread-other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other = _switch(
            client, _login(client, "mdread-other@example.com", "password1"),
            SCHOOL_B,
        )
        resp = self._list(client, other, request["id"])
        assert resp.status_code == 403
        assert "Tenant A secret" not in resp.text

    def test_foreign_request_write_404_and_records_nothing(
        self, client, test_engine, admin_ctx,
    ):
        """Plan field 11 — "tenant isolation". Mutating commands on foreign
        entities are 404 (no existence leak), matching every other admission
        write, and nothing lands in either tenant's record."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        _provision_user(
            test_engine, "mdwrite-other@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        other = _switch(
            client, _login(client, "mdwrite-other@example.com", "password1"),
            SCHOOL_B,
        )
        assert self._decide(client, other, request["id"]).status_code == 404
        assert self._list(client, token, request["id"]).json() == []

    def test_the_record_is_tenant_scoped(self, client, test_engine, admin_ctx):
        """TI-1/P3 — each school's record holds only its own decisions, and the
        count each one sees is its own demand."""
        _seed_refs(test_engine)
        _seed_refs(test_engine, tenant_id=SCHOOL_B)
        client, token, _ = admin_ctx
        mine = _create_request_api(client, token)
        self._record(client, token, mine["id"], rationale="A only")

        _provision_user(
            test_engine, "mdtenantb@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        b_token = _switch(
            client, _login(client, "mdtenantb@example.com", "password1"), SCHOOL_B,
        )
        theirs = client.post(
            "/admission-requests",
            json=_create_payload(program_id="prog-b", level_id="lvl-b"),
            headers=_auth(b_token),
        )
        assert theirs.status_code == 201, theirs.text
        b_row = self._record(client, b_token, theirs.json()["id"])
        assert b_row["school_id"] == SCHOOL_B
        assert b_row["rationale"] is None
        assert b_row["pending_demand_count"] == 1

        a_rows = self._list(client, token, mine["id"]).json()
        assert [r["rationale"] for r in a_rows] == ["A only"]
        assert all(r["school_id"] == SCHOOL_A for r in a_rows)
        b_rows = self._list(client, b_token, theirs.json()["id"]).json()
        assert [r["id"] for r in b_rows] == [b_row["id"]]

    # -- the surface has no edit and no aggregate ---------------------------

    def test_the_record_has_no_update_or_delete_surface(
        self, client, test_engine, admin_ctx,
    ):
        """Field 12 / OD-1 item 5: a changed mind is a new row, so PATCH, PUT and
        DELETE do not exist on the path and none may be added."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        request = _create_request_api(client, token)
        self._record(client, token, request["id"])
        for method in ("put", "patch", "delete"):
            resp = getattr(client, method)(
                self._path(request["id"]), headers=_auth(token),
            )
            assert resp.status_code == 405, (method, resp.status_code)
        assert len(self._list(client, token, request["id"]).json()) == 1

    def test_there_is_no_cross_request_decision_collection(
        self, client, test_engine, admin_ctx,
    ):
        """§19.8 refuses the recommendation table, so ACT-21 exposes no route
        that aggregates decisions across requests or per program — that shape is
        ACT-20's, and ACT-20 is blocked on the demand threshold."""
        client, token, _ = admin_ctx
        paths = set(app.openapi()["paths"])
        decision_paths = {p for p in paths if "management-decision" in p}
        assert decision_paths == {
            "/admission-requests/{request_id}/management-decisions"
        }
        assert set(
            app.openapi()["paths"][
                "/admission-requests/{request_id}/management-decisions"
            ]
        ) == {"post", "get"}
        assert not [p for p in paths if "recommendation" in p]


# ---------------------------------------------------------------------------
# ACT-22 — the enrollment handoff ordering (ADR-033 §8/§19.4; Product Truth
# §7 E-1/E-3, §26, §29 OD-1 item 7)
# ---------------------------------------------------------------------------

# The request path asks the Enrollment BC to create, so it needs the code that
# authorizes creating there. ``enrollments.create`` is pre-existing (field 10);
# §19.7 authorizes no new vocabulary and ACT-21 spent the one code it allowed.
INTAKE_CODES = ADMIN_CODES + ("enrollments.create",)


def _enrollment_rows(engine, tenant_id: str | None = None) -> list:
    """Every enrollment row, read outside the API — the only way to prove
    what the handoff did and did not write."""
    from app.models.enrollment import Enrollment

    session = Session(engine)
    try:
        query = session.query(Enrollment)
        if tenant_id is not None:
            query = query.filter(Enrollment.school_id == tenant_id)
        return query.all()
    finally:
        session.close()


class TestEnrollmentHandoffOrdering:
    """ACT-22 — Admission *requests* the enrollment; the Enrollment BC
    *creates* it.

    Before this act the shipped intake inverted the documented direction: an
    operator had to create the enrollment on ``POST /enrollments`` first and
    then hand its id back, so Admission could only confirm a row somebody else
    had already made. These tests pin the restored ordering, the boundary it
    must not cross (E-1 — Admission writes nothing to ``enrollments``), the
    coherence of a failed creation, and tenant isolation.
    """

    @pytest.fixture
    def intake_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "intake-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=INTAKE_CODES,
        )
        token = _switch(
            client,
            _login(client, "intake-admin@example.com", "password1"),
            SCHOOL_A,
        )
        return client, token, test_engine

    def _confirmed_request(self, client, token, **overrides):
        """A CONFIRMED request — §19.4 narrows the intake to that one edge."""
        request = _create_request_api(client, token, **overrides)
        _confirm_api(client, token, request["id"])
        return request

    def _enroll(self, client, token, request_id, **body):
        return client.post(
            f"/admission-requests/{request_id}/enroll",
            json=body,
            headers=_auth(token),
        )

    # -- the corrected ordering, end to end ---------------------------------

    def test_request_path_creates_the_enrollment_end_to_end(
        self, client, test_engine, intake_ctx,
    ):
        """The documented direction (§26, OD-1 item 7): an empty body.

        The operator creates nothing beforehand. Admission asks, the Enrollment
        BC creates from the request's own anchors, and the request finishes at
        ENROLLED carrying the id of the row that was made for it."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        assert _enrollment_rows(test_engine) == []

        resp = self._enroll(client, token, request["id"])

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["status"] == "ENROLLED"
        rows = _enrollment_rows(test_engine)
        assert len(rows) == 1
        created = rows[0]
        assert body["enrollment_id"] == created.id
        # Created from the request's own anchors — nothing was asserted by the
        # client and nothing was invented by Admission.
        assert created.student_id == "stu-1"
        assert created.subject_id == "subj-a"
        assert created.program_id == "prog-a"
        assert created.level_id == "lvl-a"
        assert created.school_id == SCHOOL_A

    def test_created_row_is_indistinguishable_from_an_enrollment_bc_row(
        self, client, test_engine, intake_ctx,
    ):
        """E-1/E-3 — the row is the Enrollment BC's, not a bespoke Admission
        insert: the ratified ``ENR-YYYY-NNNNNN`` series, the BC's own default
        state, the denormalized level snapshot resolved from the level itself,
        and **no group** (E-5, field 14)."""
        from datetime import date

        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        assert self._enroll(client, token, request["id"]).status_code == 200

        created = _enrollment_rows(test_engine)[0]
        assert created.enrollment_number == f"ENR-{date.today().year}-000001"
        # The Enrollment BC's ratified initial state (ADR-029 §6.4). Admission
        # does not choose it and does not activate the enrollment: that edge is
        # the Enrollment BC's own.
        assert created.status.value == "pending"
        # ADR-033 §13 forbids Admission from carrying a level snapshot, so the
        # adapter resolves it from the level — the client cannot spoof it.
        assert (created.level_code, created.level_name) == ("LA", "Level One")
        # E-5 — opening or joining a group is the Enrollment BC's, and ACT-22
        # asks for none: the enrollment is created unassigned.
        from app.models.enrollment_group_assignment import EnrollmentGroupAssignment

        session = Session(test_engine)
        try:
            assert session.query(EnrollmentGroupAssignment).count() == 0
        finally:
            session.close()

    def test_captured_subject_needs_no_body_at_all(
        self, client, test_engine, intake_ctx,
    ):
        """A request that captured its subject is enrolled by an empty body:
        the handoff reads the request, not the caller."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        resp = self._enroll(client, token, request["id"])
        assert resp.status_code == 200, resp.text
        assert _enrollment_rows(test_engine)[0].subject_id == "subj-a"

    def test_missing_subject_may_be_supplied_but_never_contradicted(
        self, client, test_engine, intake_ctx,
    ):
        """``admission_requests.subject_id`` is nullable and the Enrollment BC
        requires a subject, so the body may narrow what the request lacks —
        and may not restate what it recorded (Registration UX-01 D1: no silent
        substitution)."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_subject(test_engine, subject_id="subj-other", code="Fr", name="French")
        client, token, _ = intake_ctx

        supplies = self._confirmed_request(client, token, student_id="stu-1")
        assert self._enroll(
            client, token, supplies["id"], subject_id="subj-a",
        ).status_code == 200
        assert _enrollment_rows(test_engine)[0].subject_id == "subj-a"

        contradicts = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        resp = self._enroll(
            client, token, contradicts["id"], subject_id="subj-other",
        )
        assert resp.status_code == 422, resp.text
        # Refused, not resolved — and nothing was created for it.
        assert len(_enrollment_rows(test_engine)) == 1

    # -- E-1: Admission owns no enrollment persistence ----------------------

    def test_admission_never_writes_enrollment_persistence(self):
        """E-1, the most consistently honoured boundary in the product
        (field 14/15): no module under the Admission application or domain
        layer may reach the Enrollment write side.

        Asserted by reading the source rather than by convention, because the
        cheapest way to "restore the ordering" would have been to insert the
        row from Admission — which field 15 calls the single most damaging
        boundary violation available in this plan. Admission holds
        ``EnrollmentIntakePort`` (a request) and ``EnrollmentRepository`` (the
        §8 read-only probe); the handler that writes lives behind the port, in
        infrastructure, and belongs to neither context."""
        import pathlib

        roots = (
            pathlib.Path("app/application/admission"),
            pathlib.Path("app/domains/admission"),
        )
        forbidden = (
            "app.application.enrollment",
            "app.domains.enrollment",
            "app.infrastructure.persistence.enrollment",
            "enrollments_table",
        )
        offenders = []
        for root in roots:
            for module in root.rglob("*.py"):
                source = module.read_text(encoding="utf-8")
                for line in source.splitlines():
                    stripped = line.strip()
                    if not stripped.startswith(("import ", "from ")):
                        continue
                    if any(name in stripped for name in forbidden):
                        offenders.append(f"{module}: {stripped}")
        assert offenders == []

    def test_the_port_is_what_admission_depends_on(self):
        """The dependency is the *request*, not the Enrollment BC: the handler
        is constructed with an ``EnrollmentIntakePort``, and the adapter that
        satisfies it lives outside both bounded contexts."""
        import inspect

        from app.application.admission.handlers import RequestEnrollmentHandler
        from app.application.admission.ports import EnrollmentIntakePort
        from app.infrastructure.integration.enrollment_intake_adapter import (
            EnrollmentBcIntakeAdapter,
        )

        annotation = inspect.signature(
            RequestEnrollmentHandler.__init__
        ).parameters["intake"].annotation
        assert "EnrollmentIntakePort" in str(annotation)
        assert issubclass(EnrollmentBcIntakeAdapter, EnrollmentIntakePort)
        assert EnrollmentBcIntakeAdapter.__module__.startswith(
            "app.infrastructure.integration"
        )

    def test_confirmation_writes_no_enrollment(
        self, client, test_engine, intake_ctx,
    ):
        """Confirmation is a decision, not a handoff: only the enroll step
        asks for a row."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        assert _enrollment_rows(test_engine) == []

    # -- coherence when the creation fails ----------------------------------

    def test_failed_creation_leaves_the_request_confirmed(
        self, client, test_engine, intake_ctx,
    ):
        """A refused creation must leave the admission request exactly where it
        was — CONFIRMED, still enrollable once the cause is fixed — with no
        enrollment row, no ``enrollment_id`` and no status-history entry.

        The Enrollment BC refuses here (the request captured no subject and none
        was supplied), and Admission reports the refusal without moving."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        request = self._confirmed_request(client, token, student_id="stu-1")
        history_before = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        ).json()

        resp = self._enroll(client, token, request["id"])

        assert resp.status_code == 400, resp.text
        assert _enrollment_rows(test_engine) == []
        after = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).json()
        assert after["status"] == "CONFIRMED"
        assert after["enrollment_id"] is None
        assert client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        ).json() == history_before
        # Still enrollable — the failure cost the request nothing.
        assert self._enroll(
            client, token, request["id"], subject_id="subj-a",
        ).status_code == 200

    def test_enrollment_bc_refusal_is_reported_not_reinterpreted(
        self, client, test_engine, intake_ctx,
    ):
        """The Enrollment BC's own open-enrollment invariant (ADR-029 §6.5)
        answers 409, and Admission passes it through unchanged rather than
        recasting another context's refusal as its own."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_enrollment(test_engine)  # already open for stu-1 / subj-a
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )

        resp = self._enroll(client, token, request["id"])

        assert resp.status_code == 409, resp.text
        assert "already enrolled" in resp.json()["message"]
        # No second row, and the request did not move.
        assert len(_enrollment_rows(test_engine)) == 1
        assert client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).json()["status"] == "CONFIRMED"

    def test_a_closed_edge_creates_nothing(
        self, client, test_engine, intake_ctx,
    ):
        """§19.4 — the edge is checked *before* anything is created, so a
        request that is not CONFIRMED leaves no enrollment row behind.

        Without that pre-check the row would be created and only then refused,
        stranding an enrollment nobody asked for and no admission request
        points at."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        new_request = _create_request_api(
            client, token, student_id="stu-1", subject_id="subj-a",
        )

        resp = self._enroll(client, token, new_request["id"])

        assert resp.status_code == 409, resp.text
        assert _enrollment_rows(test_engine) == []

    def test_enrolled_is_terminal_and_creates_no_second_row(
        self, client, test_engine, intake_ctx,
    ):
        """Re-posting the enroll step cannot duplicate the enrollment: the
        terminal edge is refused before the handoff is asked for anything."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        assert self._enroll(client, token, request["id"]).status_code == 200

        again = self._enroll(client, token, request["id"])

        assert again.status_code == 409, again.text
        assert len(_enrollment_rows(test_engine)) == 1

    # -- tenant isolation ---------------------------------------------------

    def test_foreign_references_cannot_be_enrolled_through_admission(
        self, client, test_engine, intake_ctx,
    ):
        """The handoff gains no cross-tenant reach: the Enrollment BC's own
        same-tenant checks run, and a foreign reference matches nothing rather
        than confirming it exists (ID-008A F4)."""
        _seed_refs(test_engine)
        _seed_refs(test_engine, tenant_id=SCHOOL_B)
        _seed_student(test_engine, student_id="stu-b", tenant_id=SCHOOL_B)
        _seed_subject(test_engine, subject_id="subj-b", tenant_id=SCHOOL_B)
        _seed_student(test_engine)
        client, token, _ = intake_ctx
        foreign_student = self._confirmed_request(client, token)
        assert self._enroll(
            client, token, foreign_student["id"],
            student_id="stu-b", subject_id="subj-a",
        ).status_code == 400
        foreign_subject = self._confirmed_request(
            client, token, student_id="stu-1",
        )
        assert self._enroll(
            client, token, foreign_subject["id"], subject_id="subj-b",
        ).status_code == 400
        assert _enrollment_rows(test_engine) == []

    def test_created_enrollment_belongs_to_the_acting_tenant(
        self, client, test_engine, intake_ctx,
    ):
        """The row lands in the caller's tenant and is invisible to the other
        one — the handoff carries the ambient tenant, never a body value."""
        _seed_refs(test_engine)
        _seed_refs(test_engine, tenant_id=SCHOOL_B)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        assert self._enroll(client, token, request["id"]).status_code == 200
        assert len(_enrollment_rows(test_engine, tenant_id=SCHOOL_A)) == 1
        assert _enrollment_rows(test_engine, tenant_id=SCHOOL_B) == []

    # -- permissions (field 10 — two existing codes) -------------------------

    def test_request_path_requires_enrollments_create(
        self, client, test_engine,
    ):
        """Asking the Enrollment BC to create exercises *its* authority, so the
        request path needs ``enrollments.create`` on top of
        ``admission.enroll`` — and refuses before anything is created."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _provision_user(
            test_engine, "enroll-only@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client,
            _login(client, "enroll-only@example.com", "password1"),
            SCHOOL_A,
        )
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )

        resp = self._enroll(client, token, request["id"])

        assert resp.status_code == 403
        assert "enrollments.create" in resp.json()["message"]
        assert _enrollment_rows(test_engine) == []

    def test_confirm_existing_path_keeps_its_single_permission(
        self, client, test_engine,
    ):
        """The shipped contract is not quietly widened: the path that creates
        nothing still needs only ``admission.enroll`` (field 12 — the previous
        intake still works)."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_enrollment(test_engine)
        _provision_user(
            test_engine, "legacy-enroll@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client,
            _login(client, "legacy-enroll@example.com", "password1"),
            SCHOOL_A,
        )
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )

        resp = self._enroll(client, token, request["id"], enrollment_id="enr-a")

        assert resp.status_code == 200, resp.text
        assert resp.json()["enrollment_id"] == "enr-a"
        # Confirmed the existing row; created no second one.
        assert len(_enrollment_rows(test_engine)) == 1

    # -- the pre-ACT-22 intake, deliberately unchanged (field 12) ------------

    def test_supplied_id_keeps_its_failure_precedence(
        self, client, test_engine, intake_ctx,
    ):
        """The confirm-existing path creates nothing, so it gets no edge
        pre-check and its documented precedence is untouched: a NEW request
        naming a missing enrollment still answers 404 on the reference, not 409
        on the edge. Only the creating path is reordered."""
        _seed_refs(test_engine)
        client, token, _ = intake_ctx
        new_request = _create_request_api(client, token)
        assert self._enroll(
            client, token, new_request["id"], enrollment_id="ghost",
        ).status_code == 404

    def test_subject_cannot_be_combined_with_an_existing_enrollment(
        self, client, test_engine, intake_ctx,
    ):
        """An existing enrollment already has a subject, and Admission does not
        get to restate it — the two inputs belong to different paths. Refused by
        the handler, so the rule holds for every caller of the command."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_enrollment(test_engine)
        client, token, _ = intake_ctx
        request = self._confirmed_request(client, token, student_id="stu-1")

        resp = self._enroll(
            client, token, request["id"],
            enrollment_id="enr-a", subject_id="subj-a",
        )

        assert resp.status_code == 400, resp.text
        assert client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token),
        ).json()["status"] == "CONFIRMED"

    def test_enroll_body_is_optional_in_the_contract(self):
        """The restored ordering shows in the schema: every field of the enroll
        body is optional, so ``{}`` is the ordinary request (field 8 — the
        operator no longer creates the enrollment first)."""
        schema = app.openapi()["components"]["schemas"][
            "EnrollmentConfirmationCreate"
        ]
        assert schema.get("required", []) == []
        assert set(schema["properties"]) == {
            "enrollment_id", "student_id", "subject_id",
        }
        assert schema.get("additionalProperties") is False


# ---------------------------------------------------------------------------
# ACT-22 atomicity repair — the handoff's transaction boundary.
#
# The ordering tests above prove *what* the handoff writes. These prove *when*
# it becomes real: the enrollment row, the ENROLLED transition, the
# status-history row and the ``enrollment_id`` linkage land in ONE commit, and
# a refusal after the enrollment has been written leaves nothing behind.
# ---------------------------------------------------------------------------


@contextmanager
def _commits():
    """Every real COMMIT issued by any ORM ``Session`` inside the block.

    A flush does not fire ``after_commit``, which is exactly the distinction
    under test: the Enrollment BC's handler still calls ``commit()`` on the
    handoff path, and that call must no longer produce one of these.
    """
    counted: list[object] = []

    def after_commit(session):
        counted.append(session)

    event.listen(Session, "after_commit", after_commit)
    try:
        yield counted
    finally:
        event.remove(Session, "after_commit", after_commit)


class TestEnrollmentHandoffAtomicity:
    """ACT-22 — the handoff is one transaction, not two.

    The shipped handoff committed twice: the Enrollment BC's handler committed
    the new row, then the Admission handler committed the ENROLLED transition
    that links to it. Anything failing between those two commits left a
    committed enrollment that no admission request pointed at — the orphan
    mirror of the dead ``ENROLLED`` that ADR-033 R-3 forbids.

    These tests pin the repair at the only boundary that can prove it: what a
    reader *outside* the request can see, and how many commits the request
    issued to put it there.
    """

    @pytest.fixture
    def intake_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "atomic-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=INTAKE_CODES,
        )
        token = _switch(
            client,
            _login(client, "atomic-admin@example.com", "password1"),
            SCHOOL_A,
        )
        return client, token, test_engine

    def _confirmed_request(self, client, token, **overrides):
        request = _create_request_api(client, token, **overrides)
        _confirm_api(client, token, request["id"])
        return request

    def _enroll(self, client, token, request_id, **body):
        return client.post(
            f"/admission-requests/{request_id}/enroll",
            json=body,
            headers=_auth(token),
        )

    def _get(self, client, token, request_id):
        return client.get(
            f"/admission-requests/{request_id}", headers=_auth(token),
        ).json()

    def _history(self, client, token, request_id):
        return client.get(
            f"/admission-requests/{request_id}/status-history",
            headers=_auth(token),
        ).json()


    # -- 1. the successful handoff: one commit, four writes -------------------

    def test_successful_handoff_is_a_single_commit(
        self, client, test_engine, intake_ctx,
    ):
        """The enrollment row, the ENROLLED transition, the status-history
        entry and the ``enrollment_id`` linkage are committed together.

        Two commits before the repair, one now — and the four writes below are
        all visible to a session outside the request, so the one commit is the
        one that made every one of them real."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )

        with _commits() as commits:
            resp = self._enroll(client, token, request["id"])

        assert resp.status_code == 200, resp.text
        assert len(commits) == 1
        rows = _enrollment_rows(test_engine)
        assert len(rows) == 1
        after = self._get(client, token, request["id"])
        assert after["status"] == "ENROLLED"
        assert after["enrollment_id"] == rows[0].id
        assert [
            e["to_status"] for e in self._history(client, token, request["id"])
        ] == ["CONFIRMED", "ENROLLED"]


    # -- 2. the creation is refused: nothing is committed at all --------------

    def test_a_refused_creation_commits_nothing(
        self, client, test_engine, intake_ctx,
    ):
        """The preserved guarantee, now also stated as a commit count.

        The Enrollment BC refuses (an enrollment is already open for this
        student and subject — ADR-029 §6.5). Admission returns that refusal and
        the request is untouched: no enrollment row, no ``enrollment_id``, no
        history entry, and — the addition — not one commit, so there is nothing
        for a later failure to strand."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_enrollment(test_engine)  # already open for stu-1 / subj-a
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        history_before = self._history(client, token, request["id"])

        with _commits() as commits:
            resp = self._enroll(client, token, request["id"])

        assert resp.status_code == 409, resp.text
        assert commits == []
        assert [row.id for row in _enrollment_rows(test_engine)] == ["enr-a"]
        after = self._get(client, token, request["id"])
        assert after["status"] == "CONFIRMED"
        assert after["enrollment_id"] is None
        assert self._history(client, token, request["id"]) == history_before


    # -- 3. failure *after* the enrollment was written ------------------------

    def test_a_failure_after_the_enrollment_is_written_rolls_it_back(
        self, client, test_engine, intake_ctx, monkeypatch,
    ):
        """The window the repair closes, in both of its shapes.

        By the time the handler mutates the aggregate, the enrollment row has
        already been written to the transaction. Two ways for the operation to
        die there: the transition refuses (the handler's own ``_abandon``
        rolls back), or the final commit itself fails (the request-scoped
        ``Session`` is closed without one). Either way the enrollment must not
        exist afterwards — and the request must be exactly as it was, still
        enrollable, which the last block proves by enrolling it."""
        from app.domains.admission.entities.admission_request import (
            AdmissionRequest,
        )
        from app.domains.admission.exceptions import InvalidAdmissionStateError
        from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork

        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        history_before = self._history(client, token, request["id"])

        # (a) the transition refuses after the row exists in the transaction.
        def refuse(self, **kwargs):
            raise InvalidAdmissionStateError("refused after creation")

        monkeypatch.setattr(AdmissionRequest, "request_enrollment", refuse)
        with _commits() as commits:
            resp = self._enroll(client, token, request["id"])
        monkeypatch.undo()

        assert resp.status_code == 409, resp.text
        assert commits == []
        # The enrollment the handler had just asked for is gone.
        assert _enrollment_rows(test_engine) == []
        assert self._get(client, token, request["id"])["status"] == "CONFIRMED"
        assert self._get(client, token, request["id"])["enrollment_id"] is None
        assert self._history(client, token, request["id"]) == history_before

        # (b) the commit itself fails. Nothing rolls back explicitly here —
        # the transaction is simply never committed, which is the same thing.
        def boom(self):
            raise RuntimeError("commit failed")

        monkeypatch.setattr(SessionUnitOfWork, "commit", boom)
        with pytest.raises(RuntimeError, match="commit failed"):
            self._enroll(client, token, request["id"])
        monkeypatch.undo()

        assert _enrollment_rows(test_engine) == []
        assert self._get(client, token, request["id"])["status"] == "CONFIRMED"

        # Neither failure cost the request anything: it still enrolls, and
        # still in one commit.
        with _commits() as commits:
            resp = self._enroll(client, token, request["id"])
        assert resp.status_code == 200, resp.text
        assert len(commits) == 1
        assert len(_enrollment_rows(test_engine)) == 1


    # -- 4. tenant isolation, including under a rollback ----------------------

    def test_a_rolled_back_handoff_leaves_the_other_tenant_alone(
        self, client, test_engine, intake_ctx, monkeypatch,
    ):
        """One transaction per request, so a rollback is scoped to the request
        that failed: the other tenant's committed enrollment survives it
        untouched, and the row the retry creates lands in the acting tenant
        only."""
        from app.domains.admission.entities.admission_request import (
            AdmissionRequest,
        )
        from app.domains.admission.exceptions import InvalidAdmissionStateError

        _seed_refs(test_engine)
        _seed_refs(test_engine, tenant_id=SCHOOL_B)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_student(test_engine, student_id="stu-b", tenant_id=SCHOOL_B)
        _seed_subject(test_engine, subject_id="subj-b", tenant_id=SCHOOL_B)
        _seed_enrollment(
            test_engine, enrollment_id="enr-b", tenant_id=SCHOOL_B,
            student_id="stu-b", program_id="prog-b", level_id="lvl-b",
            subject_id="subj-b",
        )
        client, token, _ = intake_ctx
        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )

        def refuse(self, **kwargs):
            raise InvalidAdmissionStateError("refused after creation")

        monkeypatch.setattr(AdmissionRequest, "request_enrollment", refuse)
        assert self._enroll(client, token, request["id"]).status_code == 409
        monkeypatch.undo()

        # The rollback took only tenant A's uncommitted row with it.
        assert _enrollment_rows(test_engine, SCHOOL_A) == []
        assert [r.id for r in _enrollment_rows(test_engine, SCHOOL_B)] == ["enr-b"]

        assert self._enroll(client, token, request["id"]).status_code == 200
        created = _enrollment_rows(test_engine, SCHOOL_A)
        assert len(created) == 1
        assert created[0].school_id == SCHOOL_A
        assert [r.id for r in _enrollment_rows(test_engine, SCHOOL_B)] == ["enr-b"]


    # -- 5. permissions, unchanged and still checked first --------------------

    def test_the_atomic_path_still_needs_both_codes(
        self, client, test_engine, intake_ctx,
    ):
        """One commit did not widen the gate. Without ``enrollments.create``
        the request path is refused before a transaction does anything, and the
        caller who has both codes gets the same single commit as before."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _provision_user(
            test_engine, "atomic-enroll-only@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        weak = _switch(
            client,
            _login(client, "atomic-enroll-only@example.com", "password1"),
            SCHOOL_A,
        )
        request = self._confirmed_request(
            client, weak, student_id="stu-1", subject_id="subj-a",
        )

        with _commits() as commits:
            resp = self._enroll(client, weak, request["id"])

        assert resp.status_code == 403
        assert "enrollments.create" in resp.json()["message"]
        assert commits == []
        assert _enrollment_rows(test_engine) == []

        client, token, _ = intake_ctx
        with _commits() as commits:
            allowed = self._enroll(client, token, request["id"])
        assert allowed.status_code == 200, allowed.text
        assert len(commits) == 1


    # -- 6. state and probe semantics, unchanged ------------------------------

    def test_probe_and_state_semantics_are_unchanged(
        self, client, test_engine, intake_ctx,
    ):
        """The refusals the handoff already had, each still refusing with the
        same status and each still committing nothing: the closed §19.4 edge
        (409), a missing enrollment reference on the supplied-id path (404),
        and the subject-parity probe (422)."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_subject(
            test_engine, subject_id="subj-b", name="French", code="Fre",
        )
        _seed_enrollment(test_engine, subject_id="subj-b")
        client, token, _ = intake_ctx

        # A request that is not CONFIRMED cannot reach ENROLLED: 409, and the
        # edge is still checked before anything is created.
        new_request = _create_request_api(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        with _commits() as commits:
            closed_edge = self._enroll(client, token, new_request["id"])
        assert closed_edge.status_code == 409, closed_edge.text
        assert commits == []

        request = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        # The supplied-id path is untouched: a missing reference is a 404.
        with _commits() as commits:
            ghost = self._enroll(client, token, request["id"], enrollment_id="ghost")
        assert ghost.status_code == 404, ghost.text
        assert commits == []

        # And the parity probe still refuses a real row with the wrong subject.
        with _commits() as commits:
            mismatch = self._enroll(
                client, token, request["id"], enrollment_id="enr-a",
            )
        assert mismatch.status_code == 422, mismatch.text
        assert "subject" in mismatch.json()["message"]
        assert commits == []
        # Nothing moved and nothing was created by any of the three.
        assert [r.id for r in _enrollment_rows(test_engine)] == ["enr-a"]
        assert self._get(client, token, request["id"])["status"] == "CONFIRMED"


    # -- 7. no duplicate enrollment is introduced -----------------------------

    def test_no_duplicate_enrollment_is_introduced(
        self, client, test_engine, intake_ctx,
    ):
        """Sharing one transaction did not weaken the duplicate guard.

        Re-posting the enroll step is refused by the terminal edge, and a
        *second* admission request for the same student and subject is refused
        by the Enrollment BC's own open-enrollment invariant reading the row the
        first handoff committed. One student, one subject, one enrollment."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        client, token, _ = intake_ctx
        first = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        assert self._enroll(client, token, first["id"]).status_code == 200
        assert len(_enrollment_rows(test_engine)) == 1

        with _commits() as commits:
            again = self._enroll(client, token, first["id"])
        assert again.status_code == 409, again.text
        assert commits == []

        second = self._confirmed_request(
            client, token, student_id="stu-1", subject_id="subj-a",
        )
        with _commits() as commits:
            duplicate = self._enroll(client, token, second["id"])
        assert duplicate.status_code == 409, duplicate.text
        assert "already enrolled" in duplicate.json()["message"]
        assert commits == []
        assert len(_enrollment_rows(test_engine)) == 1
        assert self._get(client, token, second["id"])["status"] == "CONFIRMED"



# ---------------------------------------------------------------------------
# ACT-24 — placement test, result and recommended level (ADR-033 §20.6/§20.8,
# Amendment A2). Three paths, each carrying one write and one read.
# ---------------------------------------------------------------------------


def _seed_second_level(engine, level_id="lvl-a2", tenant_id=SCHOOL_A) -> None:
    """A second level in the same curriculum — the one an override moves to."""
    from app.models.level import Level

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    session = Session(engine)
    try:
        session.add(
            Level(
                id=level_id, school_id=tenant_id, tenant_id=tenant_id,
                version=1, curriculum_id=f"cur-{suffix}",
                code="L2", name="Level Two",
            )
        )
        session.commit()
    finally:
        session.close()


def _set_placement_flag(engine, program_id="prog-a", value=True) -> None:
    """ACT-23's ``programs.requires_placement_test``, set outside the API — the
    Program BC owns the column and Admission only reads it (§20.5 rule 1)."""
    with engine.connect() as conn:
        conn.execute(
            text(
                "UPDATE programs SET requires_placement_test = :v WHERE id = :i"
            ),
            {"v": 1 if value else 0, "i": program_id},
        )
        conn.commit()


class TestAdmissionPlacementTests:
    """ACT-24 — the three placement paths (ADR-033 §20.6, Amendment A2).

    ``POST/GET /admission-requests/{id}/placement-tests``,
    ``POST/GET /placement-tests/{id}/result`` and
    ``POST/GET /placement-results/{id}/level-overrides``.

    The load-bearing properties are negative, and each has a test here:

    * **a result mutates no enrollment** — the enrollment table is read after
      recording and is still empty (field 12; E-1 forbids Admission to write
      enrollment persistence at all);
    * **an override never rewrites the recommendation** — the result endpoint
      still returns the recommended level after the override, which is field 15's
      named failure mode asserted from the outside;
    * **no UPDATE and no DELETE path exists** — asserted against the OpenAPI
      document, so a later act cannot add one without this test failing; and
    * **no derivation** — the write schemas accept a level and free text, and
      carry no score, band, grade or threshold field.

    Zero new permission codes (§20.9): ``admission.create`` writes,
    ``admission.view`` reads, ``admission.decide`` overrides."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        _seed_refs(test_engine)
        _seed_second_level(test_engine)
        _set_placement_flag(test_engine, "prog-a", True)
        _provision_user(
            test_engine, "placement-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client,
            _login(client, "placement-admin@example.com", "password1"),
            SCHOOL_A,
        )
        return client, token, test_engine

    # -- paths --------------------------------------------------------------

    def _tests_path(self, request_id):
        return f"/admission-requests/{request_id}/placement-tests"

    def _result_path(self, placement_test_id):
        return f"/placement-tests/{placement_test_id}/result"

    def _overrides_path(self, placement_result_id):
        return f"/placement-results/{placement_result_id}/level-overrides"

    # -- calls --------------------------------------------------------------

    def _schedule(self, client, token, request_id, **body):
        return client.post(
            self._tests_path(request_id), json=body, headers=_auth(token)
        )

    def _record(self, client, token, placement_test_id, **body):
        body.setdefault("recommended_level_id", "lvl-a")
        return client.post(
            self._result_path(placement_test_id), json=body,
            headers=_auth(token),
        )

    def _override(self, client, token, placement_result_id, **body):
        body.setdefault("overridden_to_level_id", "lvl-a2")
        return client.post(
            self._overrides_path(placement_result_id), json=body,
            headers=_auth(token),
        )

    def _scheduled(self, client, token, request_id=None):
        if request_id is None:
            request_id = _create_request_api(client, token)["id"]
        resp = self._schedule(client, token, request_id)
        assert resp.status_code == 201, resp.text
        return resp.json()

    def _recorded(self, client, token, **body):
        test = self._scheduled(client, token)
        resp = self._record(client, token, test["id"], **body)
        assert resp.status_code == 201, resp.text
        return test, resp.json()

    # -- authorization (§20.9 — zero new codes) -----------------------------

    def test_every_placement_endpoint_requires_authentication(self, client):
        assert self._schedule(client, "", "any").status_code == 401
        assert client.get(self._tests_path("any")).status_code == 401
        assert self._record(client, "", "any").status_code == 401
        assert client.get(self._result_path("any")).status_code == 401
        assert self._override(client, "", "any").status_code == 401
        assert client.get(self._overrides_path("any")).status_code == 401

    def test_scheduling_and_recording_require_admission_create(
        self, client, test_engine
    ):
        """§20.9 — the reception write code, and no new one. A principal holding
        only ``admission.view`` reads but writes nothing."""
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "pl-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        admin = _switch(
            client, _login(client, "pl-admin@example.com", "password1"), SCHOOL_A,
        )
        request = _create_request_api(client, admin)
        test = self._scheduled(client, admin, request["id"])

        _provision_user(
            test_engine, "pl-viewer@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.view",),
        )
        viewer = _switch(
            client, _login(client, "pl-viewer@example.com", "password1"), SCHOOL_A,
        )
        assert self._schedule(client, viewer, request["id"]).status_code == 403
        assert self._record(client, viewer, test["id"]).status_code == 403
        # But the reads are open to ``admission.view``.
        assert client.get(
            self._tests_path(request["id"]), headers=_auth(viewer)
        ).status_code == 200

    def test_overriding_requires_admission_decide_not_create(
        self, client, test_engine
    ):
        """§20.9 — an override is a management judgment, the same authority as
        confirm/defer/decline, already seeded by ACT-21. ``admission.create`` is
        reception's write code and does not reach it."""
        _seed_refs(test_engine)
        _seed_second_level(test_engine)
        _provision_user(
            test_engine, "pl-admin2@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        admin = _switch(
            client, _login(client, "pl-admin2@example.com", "password1"), SCHOOL_A,
        )
        _, result = self._recorded(client, admin)

        _provision_user(
            test_engine, "pl-creator@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("admission.view", "admission.create"),
        )
        creator = _switch(
            client, _login(client, "pl-creator@example.com", "password1"),
            SCHOOL_A,
        )
        assert self._override(client, creator, result["id"]).status_code == 403
        # Reading the trail is a read (§19.7/§20.9), so ``view`` suffices.
        assert client.get(
            self._overrides_path(result["id"]), headers=_auth(creator)
        ).status_code == 200

    # -- scheduling ---------------------------------------------------------

    def test_scheduling_records_the_program_flag_and_mirrors_school_id(self, ctx):
        client, token, _ = ctx
        request = _create_request_api(client, token)
        resp = self._schedule(client, token, request["id"])
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["admission_request_id"] == request["id"]
        assert body["program_id"] == "prog-a"
        # §20.5 rule 2 — the flag actually used, recorded not re-derived.
        assert body["requires_flag_at_scheduling"] is True
        assert body["status"] == "SCHEDULED"
        # ADR-027 zero-translation boundary: school_id mirrors tenant_id.
        assert body["school_id"] == SCHOOL_A
        assert "version" not in body

    def test_a_scheduled_date_is_optional(self, ctx):
        client, token, _ = ctx
        assert self._scheduled(client, token)["scheduled_date"] is None
        request = _create_request_api(client, token)
        resp = self._schedule(
            client, token, request["id"], scheduled_date="2026-09-01"
        )
        assert resp.json()["scheduled_date"] == "2026-09-01"

    def test_the_client_cannot_assert_the_program_or_the_flag(self, ctx):
        """``extra="forbid"`` — both are resolved server-side. A client-asserted
        program could name one the applicant never applied to, and an asserted
        flag would be a claim about Program configuration that is not its to
        make."""
        client, token, _ = ctx
        request = _create_request_api(client, token)
        assert self._schedule(
            client, token, request["id"], program_id="prog-b"
        ).status_code == 422
        assert self._schedule(
            client, token, request["id"], requires_flag_at_scheduling=False
        ).status_code == 422
        assert self._schedule(
            client, token, request["id"], status="COMPLETED"
        ).status_code == 422

    def test_scheduling_moves_no_status_and_writes_no_history(self, ctx):
        """§20.7 — placement is a precondition of a transition, **not a state**.
        ``WAITING_PLACEMENT`` is not written, cleared or read here."""
        client, token, engine = ctx
        request = _create_request_api(client, token)
        self._scheduled(client, token, request["id"])

        after = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token)
        ).json()
        assert after["status"] == "NEW"
        assert client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        ).json() == []

    def test_listing_returns_every_test_of_the_request_unreduced(self, ctx):
        client, token, _ = ctx
        request = _create_request_api(client, token)
        first = self._scheduled(client, token, request["id"])
        second = self._scheduled(client, token, request["id"])

        resp = client.get(self._tests_path(request["id"]), headers=_auth(token))
        assert resp.status_code == 200
        body = resp.json()
        assert {t["id"] for t in body} == {first["id"], second["id"]}
        # No gate answer rides along — §20.7 gives that to ACT-25.
        for item in body:
            assert "is_satisfied" not in item
            assert "placement_satisfied" not in item
            assert "is_current" not in item

    # -- recording ----------------------------------------------------------

    def test_recording_stores_the_level_and_completes_the_test(self, ctx):
        client, token, _ = ctx
        test, result = self._recorded(
            client, token, raw_outcome="spoke fluently, hesitant writing"
        )
        assert result["placement_test_id"] == test["id"]
        assert result["recommended_level_id"] == "lvl-a"
        assert result["raw_outcome"] == "spoke fluently, hesitant writing"
        assert result["school_id"] == SCHOOL_A
        assert "version" not in result

        listed = client.get(
            self._tests_path(test["admission_request_id"]), headers=_auth(token)
        ).json()
        assert [t["status"] for t in listed] == ["COMPLETED"]

    def test_recording_mutates_no_enrollment(self, ctx):
        """ACT-24 field 12, the acceptance criterion: "a result never
        automatically mutates enrollment". Asserted against the enrollment table
        from outside the API — the only way to prove what was and was not
        written. E-1 forbids Admission the write at all."""
        client, token, engine = ctx
        test, result = self._recorded(client, token)
        assert _enrollment_rows(engine) == []
        assert result["recommended_level_id"] == "lvl-a"
        # And the request has not advanced either — the level is advice (OD-2).
        assert client.get(
            f"/admission-requests/{test['admission_request_id']}",
            headers=_auth(token),
        ).json()["status"] == "NEW"

    def test_the_recommended_level_is_required(self, ctx):
        """§20.6 — "no derivation logic may be written … not a default". Omitting
        the level is 422, never filled in from ``raw_outcome`` or anywhere else."""
        client, token, _ = ctx
        test = self._scheduled(client, token)
        resp = client.post(
            self._result_path(test["id"]),
            json={"raw_outcome": "92/100"},
            headers=_auth(token),
        )
        assert resp.status_code == 422, resp.text

    def test_the_raw_outcome_is_stored_verbatim_and_never_parsed(self, ctx):
        """§20.6 — "**Not a score, not a grade, not a band**". Text that looks
        like a score changes nothing: the recommended level stays the one that was
        entered, and no field is derived from the text."""
        client, token, _ = ctx
        _, result = self._recorded(
            client, token, raw_outcome="92/100 — band A2", recommended_level_id="lvl-a"
        )
        assert result["raw_outcome"] == "92/100 — band A2"
        assert result["recommended_level_id"] == "lvl-a"
        for field in ("score", "band", "grade", "percentage", "pass_fail", "level"):
            assert field not in result

    def test_a_second_result_for_one_test_is_409(self, ctx):
        client, token, _ = ctx
        test, _ = self._recorded(client, token)
        resp = self._record(
            client, token, test["id"], recommended_level_id="lvl-a2"
        )
        assert resp.status_code == 409, resp.text

    def test_a_missing_level_is_404(self, ctx):
        client, token, _ = ctx
        test = self._scheduled(client, token)
        resp = self._record(
            client, token, test["id"], recommended_level_id="nope"
        )
        assert resp.status_code == 404, resp.text

    def test_a_scheduled_test_has_no_result_yet(self, ctx):
        """404 rather than an empty body: §20.6 gives a SCHEDULED test no result
        row, and inventing an empty one would need a default level."""
        client, token, _ = ctx
        test = self._scheduled(client, token)
        assert client.get(
            self._result_path(test["id"]), headers=_auth(token)
        ).status_code == 404

    # -- overriding ---------------------------------------------------------

    def test_an_override_leaves_the_recommendation_unchanged(self, ctx):
        """ACT-24 field 12 and field 15, asserted from outside: "an override is
        recorded rather than silently replacing the recommendation".

        The result endpoint is re-read after the override and still returns
        ``lvl-a``. §20.6: an override "never rewrites ``recommended_level_id``;
        it is recorded *beside* it"."""
        client, token, _ = ctx
        _, result = self._recorded(client, token)
        before = client.get(
            self._result_path(result["placement_test_id"]), headers=_auth(token)
        ).json()

        resp = self._override(client, token, result["id"], reason="parent request")
        assert resp.status_code == 201, resp.text
        override = resp.json()
        assert override["overridden_to_level_id"] == "lvl-a2"
        assert override["placement_result_id"] == result["id"]
        assert override["reason"] == "parent request"
        assert override["school_id"] == SCHOOL_A
        assert override["decided_at"] is not None

        after = client.get(
            self._result_path(result["placement_test_id"]), headers=_auth(token)
        ).json()
        assert after["recommended_level_id"] == "lvl-a"
        assert after == before

    def test_an_override_executes_nothing(self, ctx):
        """ACT-24 field 14 — the override enrolls nobody, creates no group and
        does not advance the request. The recommended level stays advisory."""
        client, token, engine = ctx
        test, result = self._recorded(client, token)
        assert self._override(client, token, result["id"]).status_code == 201
        assert _enrollment_rows(engine) == []
        assert client.get(
            f"/admission-requests/{test['admission_request_id']}",
            headers=_auth(token),
        ).json()["status"] == "NEW"

    def test_a_reason_is_optional(self, ctx):
        client, token, _ = ctx
        _, result = self._recorded(client, token)
        assert self._override(client, token, result["id"]).json()["reason"] is None

    def test_a_second_override_is_appended_beside_the_first(self, ctx):
        """§20.10 item 5 has not ruled whether an override may itself be
        overridden, so the second is appended and neither is marked as winning —
        and the recommendation is still untouched by either."""
        client, token, _ = ctx
        _, result = self._recorded(client, token)
        first = self._override(
            client, token, result["id"], overridden_to_level_id="lvl-a2"
        ).json()
        second = self._override(
            client, token, result["id"], overridden_to_level_id="lvl-a"
        ).json()

        trail = client.get(
            self._overrides_path(result["id"]), headers=_auth(token)
        ).json()
        assert {o["id"] for o in trail} == {first["id"], second["id"]}
        for item in trail:
            assert "effective_level_id" not in item
            assert "is_current" not in item
            assert "superseded_by" not in item
            assert "version" not in item

        assert client.get(
            self._result_path(result["placement_test_id"]), headers=_auth(token)
        ).json()["recommended_level_id"] == "lvl-a"

    def test_a_missing_level_on_override_is_404(self, ctx):
        client, token, _ = ctx
        _, result = self._recorded(client, token)
        assert self._override(
            client, token, result["id"], overridden_to_level_id="nope"
        ).status_code == 404

    # -- tenant isolation (ID-008A) ----------------------------------------

    @pytest.fixture
    def two_tenants(self, client, test_engine):
        """One request/test/result per school, and a School-A principal."""
        _seed_refs(test_engine, SCHOOL_A)
        _seed_refs(test_engine, SCHOOL_B)
        _seed_second_level(test_engine, "lvl-a2", SCHOOL_A)
        _seed_second_level(test_engine, "lvl-b2", SCHOOL_B)

        _provision_user(
            test_engine, "pl-a@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        _provision_user(
            test_engine, "pl-b@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        token_a = _switch(
            client, _login(client, "pl-a@example.com", "password1"), SCHOOL_A,
        )
        token_b = _switch(
            client, _login(client, "pl-b@example.com", "password1"), SCHOOL_B,
        )

        request_b = _create_request_api(
            client, token_b, program_id="prog-b", level_id="lvl-b",
        )
        test_b = self._scheduled(client, token_b, request_b["id"])
        result_b = client.post(
            self._result_path(test_b["id"]),
            json={"recommended_level_id": "lvl-b"},
            headers=_auth(token_b),
        )
        assert result_b.status_code == 201, result_b.text
        return client, token_a, request_b, test_b, result_b.json()

    def test_a_foreign_read_is_403(self, two_tenants):
        """The ID-008A ownership probe on **reads**: the resource exists, the
        principal has the permission, and access is still refused — 403, so the
        answer distinguishes "not yours" from "not there"."""
        client, token_a, request_b, test_b, result_b = two_tenants
        assert client.get(
            self._tests_path(request_b["id"]), headers=_auth(token_a)
        ).status_code == 403
        assert client.get(
            self._result_path(test_b["id"]), headers=_auth(token_a)
        ).status_code == 403
        assert client.get(
            self._overrides_path(result_b["id"]), headers=_auth(token_a)
        ).status_code == 403

    def test_a_foreign_write_is_404(self, two_tenants):
        """Request-scoped **writes** answer 404, not 403: a mutating command must
        leak no existence at all (the ADR-028 §9 write rule, and the parity every
        other admission write already keeps)."""
        client, token_a, request_b, test_b, result_b = two_tenants
        assert self._schedule(
            client, token_a, request_b["id"]
        ).status_code == 404
        assert self._record(
            client, token_a, test_b["id"], recommended_level_id="lvl-a"
        ).status_code == 404
        assert self._override(
            client, token_a, result_b["id"], overridden_to_level_id="lvl-a2"
        ).status_code == 404

    def test_a_missing_resource_is_404_for_reads_too(self, two_tenants):
        client, token_a, _, _, _ = two_tenants
        assert client.get(
            self._tests_path("nope"), headers=_auth(token_a)
        ).status_code == 404
        assert client.get(
            self._result_path("nope"), headers=_auth(token_a)
        ).status_code == 404
        assert client.get(
            self._overrides_path("nope"), headers=_auth(token_a)
        ).status_code == 404

    def test_a_level_from_another_school_cannot_be_recommended(self, two_tenants):
        """Cross-BC reference parity (R-2 / §9): School B's level is a 404 to
        School A, so a placement cannot recommend into another school."""
        client, token_a, _, _, _ = two_tenants
        request = _create_request_api(client, token_a)
        test = self._scheduled(client, token_a, request["id"])
        assert self._record(
            client, token_a, test["id"], recommended_level_id="lvl-b"
        ).status_code == 404
        result = self._record(
            client, token_a, test["id"], recommended_level_id="lvl-a"
        ).json()
        assert self._override(
            client, token_a, result["id"], overridden_to_level_id="lvl-b2"
        ).status_code == 404

    # -- the contract (asserted against OpenAPI) ---------------------------

    def test_no_update_and_no_delete_path_exists_on_any_placement_path(self):
        """§20.6 — "**No UPDATE and no DELETE path may exist at any layer**".

        This is the API layer's assertion, and it is written against the OpenAPI
        document rather than the router so that adding a PATCH or a DELETE in a
        later act fails here. Each of the three paths carries exactly one write
        and one read; the override trail's only surfaces are the append and the
        list."""
        paths = app.openapi()["paths"]
        for path in (
            "/admission-requests/{request_id}/placement-tests",
            "/placement-tests/{placement_test_id}/result",
            "/placement-results/{placement_result_id}/level-overrides",
        ):
            assert path in paths, path
            assert set(paths[path]) == {"post", "get"}, (path, set(paths[path]))

    def test_no_write_schema_carries_a_derivation_field(self):
        """ACT-24 field 12 — "no derivation logic exists anywhere in the diff".

        The request schemas are where a score or a band would have to enter the
        system, so their exact property sets are the boundary: a level to record
        and free text beside it, and nothing that could be turned into a rule."""
        schemas = app.openapi()["components"]["schemas"]

        assert set(schemas["PlacementTestCreate"]["properties"]) == {
            "scheduled_date",
        }
        assert set(schemas["PlacementResultCreate"]["properties"]) == {
            "recommended_level_id", "raw_outcome",
        }
        assert schemas["PlacementResultCreate"]["required"] == [
            "recommended_level_id",
        ]
        assert set(schemas["PlacementLevelOverrideCreate"]["properties"]) == {
            "overridden_to_level_id", "reason",
        }
        assert schemas["PlacementLevelOverrideCreate"]["required"] == [
            "overridden_to_level_id",
        ]
        for name in (
            "PlacementTestCreate", "PlacementResultCreate",
            "PlacementLevelOverrideCreate",
        ):
            assert schemas[name].get("additionalProperties") is False, name

    def test_no_response_schema_exposes_the_version(self):
        """ADR-028 P4 — the ConcurrencyToken never crosses the API boundary. Two
        of the three tables carry ``version``; none of the three responses do."""
        schemas = app.openapi()["components"]["schemas"]
        for name in (
            "PlacementTestResponse", "PlacementResultResponse",
            "PlacementLevelOverrideResponse",
        ):
            assert "version" not in schemas[name]["properties"], name
            assert "school_id" in schemas[name]["properties"], name

    def test_no_forbidden_vocabulary_reaches_the_openapi_document(self):
        """§20.8 keeps ``retake``, ``placement_score``, ``placement_band``,
        ``placement_grade`` and ``PlacementScoring`` forbidden, and field 14 adds
        the fee: CR-A6's 500 DA placement fee is blocked by GOV-09.

        Asserted over the whole placement surface, so no schema property and no
        path segment can carry one of them in."""
        document = app.openapi()
        schemas = document["components"]["schemas"]
        placement_schemas = {
            name: schema
            for name, schema in schemas.items()
            if "Placement" in name
        }
        # Three Create schemas and three Response schemas — no seventh.
        assert len(placement_schemas) == 6, sorted(placement_schemas)

        forbidden = (
            "score", "band", "grade", "mark", "threshold", "mapping",
            "retake", "reschedul", "fee", "price", "amount", "policy",
            "enrollment", "group",
        )
        for name, schema in placement_schemas.items():
            for prop in schema.get("properties", {}):
                assert not any(term in prop.lower() for term in forbidden), (
                    name, prop,
                )
        for path in document["paths"]:
            if "placement" in path:
                assert not any(term in path.lower() for term in forbidden), path


# ---------------------------------------------------------------------------
# ACT-25 — the placement gate on confirmation (ADR-033 §20.7, Amendment A2).
# One existing route behaves differently; no route, schema or permission code is
# added, which is most of what the tests below assert.
# ---------------------------------------------------------------------------


class TestAdmissionPlacementGate:
    """ACT-25 — BR-005 at the API boundary (ADR-033 §20.7).

    "Admission cannot be approved until placement has been completed when
    required" is a **precondition on POST /confirm**, so from the outside the
    act is visible as exactly three things: a 422 where the requirement is
    unmet, an unchanged 200 everywhere else, and a message the UI can repeat.

    Each of the surface-level guarantees §20.7 and ACT-25 field 7 make has a
    test here:

    * the refusal is **422 with the placement named**, not a bare "not allowed";
    * the flag is read **server-side**, so the confirming principal needs no
      ``programs`` permission and gets no new code (§20.9 — zero new codes);
    * the route list, the request schema and the response schema are untouched;
    * a refusal **creates nothing** — the placement list is still empty
      afterwards, so the gate cannot satisfy itself (field 14); and
    * §19.4 still owns legality — an illegal edge is the 409 it always was."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        """``ADMIN_CODES`` is the ACT-17/ACT-21 set and carries no ``programs``
        code — which is the point: the gate reads the flag for the caller."""
        _seed_refs(test_engine)
        _provision_user(
            test_engine, "gate-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client,
            _login(client, "gate-admin@example.com", "password1"),
            SCHOOL_A,
        )
        return client, token, test_engine

    def _confirm(self, client, token, request_id, reason=None):
        return client.post(
            f"/admission-requests/{request_id}/confirm",
            json={} if reason is None else {"reason": reason},
            headers=_auth(token),
        )

    def _satisfy(self, client, token, request_id) -> dict:
        """Schedule and record through the released ACT-24 routes — the only way
        a placement requirement is ever met."""
        test = client.post(
            f"/admission-requests/{request_id}/placement-tests",
            json={}, headers=_auth(token),
        )
        assert test.status_code == 201, test.text
        result = client.post(
            f"/placement-tests/{test.json()['id']}/result",
            json={"recommended_level_id": "lvl-a"}, headers=_auth(token),
        )
        assert result.status_code == 201, result.text
        return result.json()

    # -- the gate ----------------------------------------------------------

    def test_confirm_is_422_and_names_the_missing_placement(self, ctx):
        client, token, engine = ctx
        _set_placement_flag(engine, "prog-a", True)
        request = _create_request_api(client, token)

        resp = self._confirm(client, token, request["id"])

        assert resp.status_code == 422, resp.text
        detail = resp.json()["message"]
        # §20.7 — "enough detail for the UI to name the missing placement
        # rather than say 'not allowed'".
        assert "placement test" in detail
        assert "none has been recorded" in detail
        assert "not allowed" not in detail.lower()

    def test_confirm_succeeds_once_a_result_is_recorded(self, ctx):
        client, token, engine = ctx
        _set_placement_flag(engine, "prog-a", True)
        request = _create_request_api(client, token)
        self._satisfy(client, token, request["id"])

        resp = self._confirm(client, token, request["id"])

        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "CONFIRMED"

    def test_a_scheduled_test_is_still_422(self, ctx):
        client, token, engine = ctx
        _set_placement_flag(engine, "prog-a", True)
        request = _create_request_api(client, token)
        assert client.post(
            f"/admission-requests/{request['id']}/placement-tests",
            json={"scheduled_date": "2026-09-01"}, headers=_auth(token),
        ).status_code == 201

        resp = self._confirm(client, token, request["id"])

        assert resp.status_code == 422, resp.text
        assert "scheduled" in resp.json()["message"]

    def test_a_program_that_requires_nothing_confirms_as_before(self, ctx):
        """The default path, and the one every other test in this module walks:
        ACT-25 changes nothing for a program with the flag off."""
        client, token, engine = ctx
        _set_placement_flag(engine, "prog-a", False)
        request = _create_request_api(client, token)

        resp = self._confirm(client, token, request["id"], reason="Accepted")

        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "CONFIRMED"

    def test_a_refused_confirmation_creates_no_placement_record(self, ctx):
        """Field 14 from the outside — the gate blocks rather than filling in
        the record that would let it pass."""
        client, token, engine = ctx
        _set_placement_flag(engine, "prog-a", True)
        request = _create_request_api(client, token)

        assert self._confirm(client, token, request["id"]).status_code == 422

        listing = client.get(
            f"/admission-requests/{request['id']}/placement-tests",
            headers=_auth(token),
        )
        assert listing.status_code == 200, listing.text
        assert listing.json() == []
        assert client.get(
            f"/admission-requests/{request['id']}", headers=_auth(token)
        ).json()["status"] == "NEW"

    def test_an_illegal_edge_is_still_409_not_the_gate(self, ctx):
        """§19.4 keeps the first word. A declined request is refused as declined
        even where the requirement is also unmet, so the gate never re-answers
        legality — the matrix is unchanged, not merely un-extended."""
        client, token, engine = ctx
        _set_placement_flag(engine, "prog-a", True)
        request = _create_request_api(client, token)
        assert client.post(
            f"/admission-requests/{request['id']}/decline",
            json={}, headers=_auth(token),
        ).status_code == 200

        resp = self._confirm(client, token, request["id"])

        assert resp.status_code == 409, resp.text
        assert "placement" not in resp.json()["message"].lower()

    def test_the_other_transitions_are_not_gated(self, ctx):
        """§20.7 hangs the precondition on ``Confirm`` alone — an applicant with
        no placement test can still be queued, deferred or declined."""
        client, token, engine = ctx
        _set_placement_flag(engine, "prog-a", True)
        for action in ("queue-for-follow-up", "defer", "decline"):
            request = _create_request_api(client, token)
            resp = client.post(
                f"/admission-requests/{request['id']}/{action}",
                json={}, headers=_auth(token),
            )
            assert resp.status_code == 200, (action, resp.text)

    # -- the contract ------------------------------------------------------

    def test_the_gate_requires_no_programs_permission(self, ctx):
        """ACT-25 field 7 — the flag is read server-side through the Program
        reader, so the confirming principal never needs a ``programs`` code. The
        assertion is on the granted set: this token could not read the flag
        itself, and confirmation works anyway."""
        client, token, engine = ctx
        _set_placement_flag(engine, "prog-a", True)
        assert not [
            code for code in ADMIN_CODES if code.startswith("programs.")
        ], ADMIN_CODES

        request = _create_request_api(client, token)
        self._satisfy(client, token, request["id"])
        assert self._confirm(
            client, token, request["id"]
        ).status_code == 200

    def test_confirm_still_requires_admission_decide(self, client, test_engine):
        """§20.9 — zero new permission codes. The gate rides on the ACT-17
        gate, and a principal without ``admission.decide`` is refused before the
        placement question is ever asked."""
        _seed_refs(test_engine)
        _set_placement_flag(test_engine, "prog-a", True)
        _provision_user(
            test_engine, "gate-reader@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("admission.view", "admission.create"),
        )
        token = _switch(
            client,
            _login(client, "gate-reader@example.com", "password1"),
            SCHOOL_A,
        )
        request = _create_request_api(client, token)

        resp = self._confirm(client, token, request["id"])

        assert resp.status_code == 403, resp.text

    def test_the_confirm_route_and_schemas_are_unchanged(self):
        """ACT-25 adds no route, no verb and no field. The gate is a
        precondition, so the only observable change is the status code."""
        document = app.openapi()
        path = "/admission-requests/{request_id}/confirm"
        assert set(document["paths"][path]) == {"post"}
        schemas = document["components"]["schemas"]
        # The transition body is still just an optional reason (ACT-17).
        assert set(schemas["AdmissionTransitionCreate"]["properties"]) == {
            "reason",
        }
        # No gate-shaped path and no gate-shaped schema entered the document.
        assert not [p for p in document["paths"] if "gate" in p.lower()]
        assert not [n for n in schemas if "gate" in n.lower()]


class TestAdmissionGuardianReference:
    """ACT-27 — the guardian reference at the API boundary (ADR-037 §18.6,
    plan field 11).

    Four things this layer alone can prove:

    * the reference is **read-and-link only** — an id is accepted, probed
      for same-tenant existence, echoed back, and nothing more;
    * **reuse is operator-selected** — a second child pointed at the
      guardian the operator chose creates no second ``guardians`` row, and
      the API never inferred the match;
    * **no admission route writes a guardian** (§18.6) — create, the §19.4
      transitions, enroll and cancel all leave ``guardians``
      byte-identical;
    * **zero new permission codes** (field 10) — the existing admission
      gates are the whole authorization story, and no ``guardians.*`` code
      exists to be required.

    The free-text ``guardian_name``/``guardian_phone`` stay on the contract
    unchanged and are never synchronised with the reference in either
    direction.
    """

    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client, _login(client, "admin@example.com", "password1"), SCHOOL_A,
        )
        return client, token, test_engine

    # ---- accepting and echoing the reference ---------------------------

    def test_a_request_may_reference_an_existing_guardian(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        _seed_guardian(test_engine)
        client, token, _ = admin_ctx

        created = _create_request_api(client, token, guardian_id="grd-a")

        assert created["guardian_id"] == "grd-a"
        fetched = client.get(
            f"/admission-requests/{created['id']}", headers=_auth(token),
        )
        assert fetched.status_code == 200, fetched.text
        assert fetched.json()["guardian_id"] == "grd-a"

    def test_the_reference_is_optional(self, client, test_engine, admin_ctx):
        """Nullable by ruling (field 15): making it required would move
        ownership into Admission. A request with no guardian is normal."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx

        created = _create_request_api(client, token)

        assert created["guardian_id"] is None

    def test_an_unknown_guardian_is_a_404(self, client, test_engine, admin_ctx):
        _seed_refs(test_engine)
        client, token, _ = admin_ctx

        resp = client.post(
            "/admission-requests",
            json=_create_payload(guardian_id="no-such-guardian"),
            headers=_auth(token),
        )

        assert resp.status_code == 404, resp.text
        assert "Guardian" in resp.text

    def test_a_foreign_tenants_guardian_is_a_404(
        self, client, test_engine, admin_ctx,
    ):
        """P3 — the probe is tenant-scoped, so another school's guardian is
        indistinguishable from one that does not exist."""
        _seed_refs(test_engine)
        _seed_guardian(test_engine, guardian_id="grd-b", tenant_id=SCHOOL_B)
        client, token, _ = admin_ctx

        resp = client.post(
            "/admission-requests",
            json=_create_payload(guardian_id="grd-b"),
            headers=_auth(token),
        )

        assert resp.status_code == 404, resp.text
        # The refusal wrote nothing.
        listed = client.get("/admission-requests", headers=_auth(token))
        assert listed.json() == []

    def test_the_reference_survives_every_transition(
        self, client, test_engine, admin_ctx,
    ):
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_enrollment(test_engine)
        _seed_guardian(test_engine)
        client, token, _ = admin_ctx

        request = _create_request_api(client, token, guardian_id="grd-a")
        confirmed = _confirm_api(client, token, request["id"])
        assert confirmed["guardian_id"] == "grd-a"

        enrolled = client.post(
            f"/admission-requests/{request['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        assert enrolled.status_code == 200, enrolled.text
        assert enrolled.json()["status"] == "ENROLLED"
        assert enrolled.json()["guardian_id"] == "grd-a"

    # ---- operator-selected reuse ---------------------------------------

    def test_a_second_child_reuses_the_selected_guardian(
        self, client, test_engine, admin_ctx,
    ):
        """Field 11 verbatim: linking a second child to a guardian the
        operator chose creates no second ``guardians`` row — **not** that
        the system deduplicated. The proof is a row count."""
        _seed_refs(test_engine)
        _seed_guardian(test_engine)
        client, token, engine = admin_ctx

        first = _create_request_api(
            client, token, first_name="Ada", guardian_id="grd-a",
        )
        second = _create_request_api(
            client, token, first_name="Nour", guardian_id="grd-a",
        )

        assert first["guardian_id"] == second["guardian_id"] == "grd-a"
        assert [r["id"] for r in _guardian_rows(engine)] == ["grd-a"]

    def test_search_may_return_several_rows_and_the_operator_picks(
        self, client, test_engine, admin_ctx,
    ):
        """§18.10 item 1 — two guardians sharing a name and a phone stay two
        guardians. The API links the one whose id arrived; it does not
        collapse, rank or match."""
        _seed_refs(test_engine)
        _seed_guardian(test_engine, guardian_id="grd-a")
        _seed_guardian(test_engine, guardian_id="grd-a2")
        client, token, engine = admin_ctx

        created = _create_request_api(client, token, guardian_id="grd-a2")

        assert created["guardian_id"] == "grd-a2"
        assert [r["id"] for r in _guardian_rows(engine)] == ["grd-a", "grd-a2"]

    # ---- no synchronisation, no history destroyed -----------------------

    def test_referencing_a_guardian_fills_no_free_text(
        self, client, test_engine, admin_ctx,
    ):
        """§18.6 — no code may synchronise the two in either direction. The
        response composes no guardian name or phone from the reference; R-4
        forbids Admission carrying guardian data."""
        _seed_refs(test_engine)
        _seed_guardian(test_engine)
        client, token, _ = admin_ctx

        created = _create_request_api(client, token, guardian_id="grd-a")

        assert created["guardian_name"] is None
        assert created["guardian_phone"] is None
        assert "Karim" not in created["guardian_id"]
        # No composed guardian object entered the payload either.
        assert "guardian" not in created

    def test_typing_free_text_invents_no_reference(
        self, client, test_engine, admin_ctx,
    ):
        """The other direction, and §18.10 item 9: a typed name does not
        register a guardian from the admission flow."""
        _seed_refs(test_engine)
        client, token, engine = admin_ctx

        created = _create_request_api(
            client, token,
            guardian_name="Karim Benali", guardian_phone="0555111222",
        )

        assert created["guardian_name"] == "Karim Benali"
        assert created["guardian_phone"] == "0555111222"
        assert created["guardian_id"] is None
        assert _guardian_rows(engine) == []

    def test_both_representations_coexist_on_one_request(
        self, client, test_engine, admin_ctx,
    ):
        """Field 9 — the free-text columns are left untouched. They may
        disagree with the reference and neither is corrected."""
        _seed_refs(test_engine)
        _seed_guardian(test_engine)
        client, token, _ = admin_ctx

        created = _create_request_api(
            client, token,
            guardian_id="grd-a",
            guardian_name="Typed Differently",
            guardian_phone="0999000111",
        )

        assert created["guardian_id"] == "grd-a"
        assert created["guardian_name"] == "Typed Differently"
        assert created["guardian_phone"] == "0999000111"

    def test_a_historical_free_text_row_stays_readable(
        self, client, test_engine, admin_ctx,
    ):
        """Field 12 — no historical value is destroyed — and §18.10 item 8 —
        no backfill. A row written before ``guardians`` existed reads and
        lists with a null reference, even when a guardian with exactly that
        name and phone is present in the tenant."""
        from app.infrastructure.persistence.admission.admission_requests_table import (  # noqa: E501
            admission_requests_table,
        )

        _seed_refs(test_engine)
        _seed_guardian(
            test_engine, full_name="Karim Benali", phone="0555111222",
        )
        client, token, engine = admin_ctx

        now = datetime(2026, 1, 1, 12, 0, 0)
        with engine.begin() as conn:
            conn.execute(
                admission_requests_table.insert().values(
                    id="legacy-guardian-row",
                    tenant_id=SCHOOL_A,
                    first_name="Legacy",
                    last_name="Row",
                    program_id="prog-a",
                    level_id="lvl-a",
                    status="NEW",
                    version=1,
                    guardian_name="Karim Benali",
                    guardian_phone="0555111222",
                    created_at=now,
                    updated_at=now,
                )
            )

        fetched = client.get(
            "/admission-requests/legacy-guardian-row", headers=_auth(token),
        )
        assert fetched.status_code == 200, fetched.text
        body = fetched.json()
        assert body["guardian_name"] == "Karim Benali"
        assert body["guardian_phone"] == "0555111222"
        assert body["guardian_id"] is None

        listed = client.get("/admission-requests", headers=_auth(token))
        assert listed.status_code == 200
        assert [r["id"] for r in listed.json()] == ["legacy-guardian-row"]

    # ---- Admission never writes a guardian (§18.6) ----------------------

    def test_no_admission_route_writes_a_guardian_row(
        self, client, test_engine, admin_ctx,
    ):
        """§18.6 — Admission is the consumer, never the owner. The whole
        write surface runs against a referenced guardian and the row comes
        out byte-identical: no insert, no update, no delete, no version
        bump."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _seed_enrollment(test_engine)
        _seed_guardian(test_engine)
        client, token, engine = admin_ctx
        before = _guardian_rows(engine)

        keep = _create_request_api(client, token, guardian_id="grd-a")
        _confirm_api(client, token, keep["id"])
        enrolled = client.post(
            f"/admission-requests/{keep['id']}/enroll",
            json={"enrollment_id": "enr-a"},
            headers=_auth(token),
        )
        assert enrolled.status_code == 200, enrolled.text

        cancelled = _create_request_api(
            client, token, first_name="Nour", guardian_id="grd-a",
        )
        resp = client.post(
            f"/admission-requests/{cancelled['id']}/cancel",
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text

        assert _guardian_rows(engine) == before

    def test_cancelling_never_deletes_the_guardian(
        self, client, test_engine, admin_ctx,
    ):
        """§18.10 item 2 — no DELETE on ``guardians``, no cascade, no orphan
        cleanup. An unlinked guardian row is retained."""
        _seed_refs(test_engine)
        _seed_guardian(test_engine)
        client, token, engine = admin_ctx

        created = _create_request_api(client, token, guardian_id="grd-a")
        resp = client.post(
            f"/admission-requests/{created['id']}/cancel",
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text

        assert [r["id"] for r in _guardian_rows(engine)] == ["grd-a"]

    # ---- the contract surface ------------------------------------------

    def test_the_reference_needs_no_new_permission_code(
        self, client, test_engine,
    ):
        """Field 10 — ZERO NEW CODES: setting the reference on an admission
        request is gated by the existing admission permissions that already
        gate writing that row. A principal holding only
        ``admission.view``/``admission.create`` — no ``students.view``, no
        ``guardians.*`` — links a guardian successfully."""
        _seed_refs(test_engine)
        _seed_guardian(test_engine)
        _provision_user(
            test_engine, "intake@example.com", "password1",
            tenant_id=SCHOOL_A,
            permission_codes=("admission.view", "admission.create"),
        )
        token = _switch(
            client, _login(client, "intake@example.com", "password1"), SCHOOL_A,
        )

        created = _create_request_api(client, token, guardian_id="grd-a")

        assert created["guardian_id"] == "grd-a"

    def test_the_admission_contract_gained_only_the_id(self):
        """ACT-27 adds no route and no verb — one nullable string on the two
        admission schemas, and nothing guardian-shaped anywhere else."""
        document = app.openapi()
        schemas = document["components"]["schemas"]

        create = schemas["AdmissionRequestCreate"]["properties"]
        response = schemas["AdmissionRequestResponse"]["properties"]
        assert "guardian_id" in create
        assert "guardian_id" in response
        # The free-text pair is retained on both, unchanged.
        for props in (create, response):
            assert "guardian_name" in props
            assert "guardian_phone" in props
        # No route was added, and no guardian write hangs off an admission
        # path (§18.6).
        assert not [
            p for p in document["paths"]
            if p.startswith("/admission-requests") and "guardian" in p.lower()
        ]

    def test_no_financial_or_family_field_rides_in_on_the_reference(
        self, client, test_engine, admin_ctx,
    ):
        """OD-8 / §18.7 at the boundary — the reference is an id, so no
        payer, balance, discount, family or household field may appear on an
        admission payload merely because a guardian is now reachable."""
        _seed_refs(test_engine)
        _seed_guardian(test_engine)
        client, token, _ = admin_ctx

        created = _create_request_api(client, token, guardian_id="grd-a")

        forbidden = (
            "payer_id", "is_payer", "payer_type", "balance", "family_id",
            "household", "sibling_count", "siblings", "guardian",
        )
        for key in created:
            assert key not in forbidden, key
            assert not key.startswith("billing_"), key
            assert not key.startswith("account_"), key
            assert not key.startswith("discount_"), key


def _ensure_refs(engine, tenant_id: str = SCHOOL_A) -> None:
    """``_seed_refs`` once per test, however many principals are provisioned.

    ``programs`` carries a UNIQUE (school_id, code), so calling ``_seed_refs``
    twice inside one test raises. Classes that provision several principals in
    a single test use this instead.
    """
    from app.models.program import Program

    session = Session(engine)
    try:
        exists = session.get(Program, "prog-a")
    finally:
        session.close()
    if exists is None:
        _seed_refs(engine, tenant_id)


def _canonical_codes(role_name: str) -> tuple[str, ...]:
    """The permission codes the SHIPPED canonical seed grants ``role_name``.

    Every other class in this module grants ``ADMIN_CODES`` directly, which
    proves the *gate* works but says nothing about who actually holds the code
    in a seeded deployment. Reading the spec keeps the assertions below honest:
    if the seed's composition changes, they change with it.
    """
    from scripts.seed_identity_roles import BASELINE_ROLES

    for spec in BASELINE_ROLES:
        if spec["name"] == role_name:
            return tuple(str(code) for code in spec["permissions"])
    raise AssertionError(f"No baseline role named {role_name!r}")


class TestAdmissionDecideRoleComposition:
    """OWNER DECISION 2026-08-28 — PERMISSION ``admission.decide`` / DEFAULT
    ROLE **School Admin**.

    The decision came with three constraints, and this class is where they are
    proved against the real HTTP surface rather than against a spec list:

    1. it is an **ordinary permission-driven capability** — the roles below
       differ only in the codes they hold, and no role *name* appears in any
       authorization path;
    2. it is **grantable for a Receptionist or any other role** — the same
       Receptionist role passes or fails purely on whether the code was granted;
    3. **Teacher does not hold it by default** — the Teacher canonical spec is
       used verbatim, so the assertion tracks the shipped composition.

    A hidden button is not a security control, so every case below asserts the
    HTTP status of the decision endpoints, not UI visibility.
    """

    DECIDE_PATHS = ("confirm", "defer", "decline")

    def _principal(self, client, test_engine, email, codes):
        _ensure_refs(test_engine)
        _provision_user(
            test_engine, email, "password1",
            tenant_id=SCHOOL_A, permission_codes=tuple(codes),
        )
        return _switch(client, _login(client, email, "password1"), SCHOOL_A)

    def _pending_request(self, client, test_engine):
        """An admission created by reception, awaiting a management decision."""
        creator = self._principal(
            client, test_engine, "reception-intake@example.com",
            ("admission.view", "admission.create"),
        )
        return _create_request_api(client, creator)["id"]

    # -- constraint 3: the Teacher default ---------------------------------

    def test_teacher_canonical_role_does_not_hold_admission_decide(self):
        assert "admission.decide" not in _canonical_codes("Teacher")

    def test_teacher_cannot_decide_by_default(self, client, test_engine):
        """Mandated test 6. The Teacher principal holds the *shipped* Teacher
        codes, so this fails the moment the default composition changes."""
        request_id = self._pending_request(client, test_engine)
        token = self._principal(
            client, test_engine, "teacher-default@example.com",
            _canonical_codes("Teacher"),
        )

        for action in self.DECIDE_PATHS:
            resp = client.post(
                f"/admission-requests/{request_id}/{action}",
                json={}, headers=_auth(token),
            )
            assert resp.status_code == 403, (action, resp.text)

    # -- constraint 1: the School Admin default ----------------------------

    def test_school_admin_canonical_role_holds_admission_decide(self):
        """Mandated test 3, spec half — the default holder the owner named."""
        assert "admission.decide" in _canonical_codes("School Admin")

    def test_school_admin_can_decide(self, client, test_engine):
        """Mandated test 3, behavioural half. The principal holds the School
        Admin canonical codes and nothing else."""
        request_id = self._pending_request(client, test_engine)
        token = self._principal(
            client, test_engine, "school-admin-default@example.com",
            _canonical_codes("School Admin"),
        )

        resp = client.post(
            f"/admission-requests/{request_id}/confirm",
            json={}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "CONFIRMED"

    # -- constraint 2: configurable for any other role ---------------------

    RECEPTION_CODES = (
        "admission.view", "admission.create", "admission.cancel",
    )

    def test_receptionist_without_the_permission_cannot_decide(
        self, client, test_engine,
    ):
        """Mandated test 4. Reception's own codes do not imply the decision:
        the refusal is 403 on the API, not a hidden control."""
        request_id = self._pending_request(client, test_engine)
        token = self._principal(
            client, test_engine, "reception-no-decide@example.com",
            self.RECEPTION_CODES,
        )

        for action in self.DECIDE_PATHS:
            resp = client.post(
                f"/admission-requests/{request_id}/{action}",
                json={}, headers=_auth(token),
            )
            assert resp.status_code == 403, (action, resp.text)

    def test_receptionist_with_the_permission_can_decide(
        self, client, test_engine,
    ):
        """Mandated test 5. Same role shape as the case above plus one code —
        which is the whole content of "grantable for Receptionist"."""
        request_id = self._pending_request(client, test_engine)
        token = self._principal(
            client, test_engine, "reception-with-decide@example.com",
            (*self.RECEPTION_CODES, "admission.decide"),
        )

        resp = client.post(
            f"/admission-requests/{request_id}/confirm",
            json={}, headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "CONFIRMED"

    def test_the_granted_receptionist_can_also_defer_and_decline(
        self, client, test_engine,
    ):
        """One code covers the whole §19.4 decision set — the owner authorized
        no per-action codes, so CONFIRM/DEFER/DECLINE ride the same gate."""
        token = self._principal(
            client, test_engine, "reception-full-decide@example.com",
            (*self.RECEPTION_CODES, "admission.decide"),
        )

        deferred = _create_request_api(client, token)["id"]
        assert client.post(
            f"/admission-requests/{deferred}/defer", json={}, headers=_auth(token),
        ).status_code == 200

        declined = _create_request_api(client, token)["id"]
        assert client.post(
            f"/admission-requests/{declined}/decline", json={}, headers=_auth(token),
        ).status_code == 200

    def test_the_level_override_rides_the_same_single_code(
        self, client, test_engine,
    ):
        """Mandated test 16's authorization half — the placement level override
        is one of the four authorized decision actions, gated by the same code
        (§20.9 authorized zero new codes)."""
        granted = self._principal(
            client, test_engine, "override-granted@example.com",
            (*self.RECEPTION_CODES, "admission.decide"),
        )
        refused = self._principal(
            client, test_engine, "override-refused@example.com",
            self.RECEPTION_CODES,
        )
        override_paths = [
            p for p in app.openapi()["paths"] if p.endswith("/level-overrides")
        ]
        assert override_paths

        # The refused principal is stopped by the gate before the resource is
        # ever resolved; the granted one gets past it (404/422 on a synthetic
        # id, never 403).
        for path in override_paths:
            concrete = path.replace("{placement_result_id}", "no-such-result")
            assert client.post(
                concrete, json={"level_id": "lvl-a"}, headers=_auth(refused),
            ).status_code == 403
            assert client.post(
                concrete, json={"level_id": "lvl-a"}, headers=_auth(granted),
            ).status_code != 403

    # -- constraint 1, stated negatively: no role-name branch ---------------

    def test_no_role_name_appears_in_the_authorization_path(self):
        """"Do not create a special-case role check such as
        ``if role == "School Admin"``." The decision endpoints and the
        authorization policy are read as source: the only role name the
        platform may branch on is ``super_admin`` (BR-AUTHZ-07's pre-existing
        global bypass, which predates this decision)."""
        from pathlib import Path

        import app.api.v1.admission as admission_module
        import app.domains.identity.authorization.policies as policies_module

        for module in (admission_module, policies_module):
            source = Path(module.__file__).read_text(encoding="utf-8")
            for role_name in ("School Admin", "school_admin", "Receptionist", "Teacher"):
                assert role_name not in source, (module.__name__, role_name)

    def test_the_decision_gate_is_one_permission_code(self):
        """The four authorized actions share a single code — no per-action
        vocabulary was invented, so granting the capability is one grant."""
        from pathlib import Path

        import app.api.v1.admission as admission_module

        source = Path(admission_module.__file__).read_text(encoding="utf-8")
        assert "admission.decide" in source
        for suffix in ("confirm", "defer", "decline", "override"):
            assert f"admission.{suffix}" not in source, suffix


# ---------------------------------------------------------------------------
# ACT-29 (Enrollment V2) — GET /admission-requests?student_id=
#
# Two screens ask the same question: the student workspace asks "how did this
# student arrive?" and the enrolment desk asks "does this student already have
# a confirmed admission?". Both are one equality on the identity link
# ACT-05/ACT-22 already write, so the filter invents no state, no ordering rule
# and no permission code. What has to be proved is that it narrows honestly,
# that a request which materialized no student is not swept in, and that it
# cannot see across the tenant boundary.
# ---------------------------------------------------------------------------


class TestAdmissionRequestsStudentFilter:
    @pytest.fixture
    def admin_ctx(self, client, test_engine):
        _provision_user(
            test_engine, "filter-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=ADMIN_CODES,
        )
        token = _switch(
            client,
            _login(client, "filter-admin@example.com", "password1"),
            SCHOOL_A,
        )
        return client, token, test_engine

    def test_only_the_named_students_requests_come_back(
        self, client, test_engine, admin_ctx,
    ):
        """One equality, one student: the other student's request is absent."""
        _seed_refs(test_engine)
        _seed_student(test_engine, student_id="stu-1")
        _seed_student(test_engine, student_id="stu-2")
        client, token, _ = admin_ctx
        mine = _create_request_api(client, token, student_id="stu-1")
        theirs = _create_request_api(client, token, student_id="stu-2")
        listed = client.get(
            "/admission-requests",
            params={"student_id": "stu-1"},
            headers=_auth(token),
        )
        assert listed.status_code == 200, listed.text
        ids = [r["id"] for r in listed.json()]
        assert ids == [mine["id"]]
        assert theirs["id"] not in ids

    def test_a_request_that_named_no_student_never_matches(
        self, client, test_engine, admin_ctx,
    ):
        """E-1 — an intake materializes no student, so a walk-in request
        carries None. The filter narrows; it does not hide: the unfiltered
        read still returns the anonymous request."""
        _seed_refs(test_engine)
        _seed_student(test_engine, student_id="stu-1")
        client, token, _ = admin_ctx
        anonymous = _create_request_api(client, token)
        assert anonymous["student_id"] is None
        named = _create_request_api(client, token, student_id="stu-1")
        filtered = client.get(
            "/admission-requests",
            params={"student_id": "stu-1"},
            headers=_auth(token),
        ).json()
        assert [r["id"] for r in filtered] == [named["id"]]
        unfiltered = client.get(
            "/admission-requests", headers=_auth(token),
        ).json()
        assert anonymous["id"] in [r["id"] for r in unfiltered]

    def test_an_unknown_student_is_an_empty_list_not_an_error(
        self, client, test_engine, admin_ctx,
    ):
        """A read that matches nothing is an empty list — the filter reports no
        existence claim about the id it was given."""
        _seed_refs(test_engine)
        client, token, _ = admin_ctx
        _create_request_api(client, token)
        resp = client.get(
            "/admission-requests",
            params={"student_id": "ghost"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json() == []

    def test_the_filter_releases_no_permission_code_of_its_own(
        self, client, test_engine,
    ):
        """§19.7 — reads create no permission code. A principal holding only
        ``admission.view`` can use the filter, and one holding nothing still
        cannot read the list at all."""
        _seed_refs(test_engine)
        _seed_student(test_engine, student_id="stu-1")
        _provision_user(
            test_engine, "viewer-only@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=("admission.view",),
        )
        token = _switch(
            client,
            _login(client, "viewer-only@example.com", "password1"),
            SCHOOL_A,
        )
        resp = client.get(
            "/admission-requests",
            params={"student_id": "stu-1"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        _provision_user(
            test_engine, "no-codes@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        blind = _switch(
            client, _login(client, "no-codes@example.com", "password1"), SCHOOL_A,
        )
        denied = client.get(
            "/admission-requests",
            params={"student_id": "stu-1"},
            headers=_auth(blind),
        )
        assert denied.status_code == 403, denied.text

    def test_it_cannot_reach_another_tenants_request(
        self, client, test_engine, admin_ctx,
    ):
        """TI-1 — the filter runs inside the tenant-scoped repository read, so
        naming another tenant's student returns nothing rather than its rows."""
        _seed_refs(test_engine)
        _seed_refs(test_engine, tenant_id=SCHOOL_B)
        _seed_student(test_engine, student_id="stu-1")
        _seed_student(test_engine, student_id="stu-b", tenant_id=SCHOOL_B)
        client, token, _ = admin_ctx
        mine = _create_request_api(client, token, student_id="stu-1")
        _provision_user(
            test_engine, "filter-tenantb@example.com", "password1",
            tenant_id=SCHOOL_B, permission_codes=ADMIN_CODES,
        )
        b_token = _switch(
            client,
            _login(client, "filter-tenantb@example.com", "password1"),
            SCHOOL_B,
        )
        theirs = client.post(
            "/admission-requests",
            json=_create_payload(
                program_id="prog-b", level_id="lvl-b", student_id="stu-b",
            ),
            headers=_auth(b_token),
        )
        assert theirs.status_code == 201, theirs.text
        # A asks for B's student: nothing, not B's request.
        assert client.get(
            "/admission-requests",
            params={"student_id": "stu-b"},
            headers=_auth(token),
        ).json() == []
        # B asks for its own: its own row only.
        b_rows = client.get(
            "/admission-requests",
            params={"student_id": "stu-b"},
            headers=_auth(b_token),
        ).json()
        assert [r["id"] for r in b_rows] == [theirs.json()["id"]]
        assert mine["id"] not in [r["id"] for r in b_rows]


