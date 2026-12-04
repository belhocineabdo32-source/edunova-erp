"""ACT-01 — Admission as the SINGLE student intake (OWNER DECISION 1/2/3).

The canonical chain is *Admission -> Preliminary Registration -> Placement ->
Placement Result -> Recommended Level -> Management Decision -> Confirmation ->
**Student** -> Enrollment -> Group*, and this file pins the two links this act
added to it: confirmation materializes the Student, and enrollment consumes the
Student the admission already has.

The 18 mandated tests, by class:

* ``TestAdmissionIntakeCapture`` — 1 (gender captured), 2 (relationship
  captured).
* ``TestMaterializationGate`` — 3 (missing gender blocks materialization),
  4 (missing relationship blocks the structured link), 14 (the precise
  missing-data error, and the operator's own supply path).
* ``TestMaterialization`` — 5 (exactly one Student), 6 (a retry is
  idempotent), 7 (``student_id`` is retained), 8 (the Student's gender is the
  captured one), 9 (the link's relationship is the captured one), 10 (an
  existing link is not duplicated).
* ``TestEnrollmentUsesTheAdmissionStudent`` — 11 (enrollment consumes it),
  12 (no global student search in the normal flow).
* ``TestLegacyConfirmedRequests`` — 13 (not silently backfilled).
* ``TestIntakeTenantIsolation`` — 15.
* ``TestIntakeTransactionBoundary`` — 16 (rollback leaves nothing partial),
  17 (one commit, never two).
* ``TestDirectStudentCrudSurvives`` — 18.

``TestStudentCreationAuthority`` is beyond the 18: it proves the ``students``
row is written under the Student BC's own ``students.create`` code, which is
what *"do NOT bypass the Student application/domain rules"* means at the edge.

Every assertion about ``students``/``student_guardians`` is read **outside**
the request, by raw SQL, because the claim under test is what was committed —
not what a response body says was committed.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.domains.shared.result import Failure, Result
from app.infrastructure.integration.student_intake_adapter import (
    StudentBcIntakeAdapter,
)
from app.main import app
from tests.api.business.test_admission_api import (
    INTAKE_CODES,
    SCHOOL_A,
    SCHOOL_B,
    _auth,
    _commits,
    _create_payload,
    _create_request_api,
    _enrollment_rows,
    _guardian_rows,
    _seed_guardian,
    _seed_refs,
    _seed_subject,
)
from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)

# ACT-01 adds NO permission code. The Student BC's own ``students.create`` --
# the code ``POST /students`` has always demanded -- is what authorizes the
# ``students`` row, and it is demanded on exactly the admission paths that
# write one.
ACT01_CODES = INTAKE_CODES + ("students.create",)

# The Student BC's own administrative surface, for test 18.
CRUD_CODES = ("students.view", "students.create", "students.update")

GREENFIELD_TABLES = (
    # FK-safe order: children before the parents they point at.
    "student_guardians",
    "admission_placement_level_overrides",
    "admission_placement_results",
    "admission_placement_tests",
    "admission_management_decisions",
    "admission_contact_attempts",
    "admission_request_status_history",
    "admission_notes",
    "admission_requests",
    "guardians",
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_admission_intake.db"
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
    # The legacy ORM ``students`` table lands without the additive columns the
    # greenfield repository needs. This is the same sequence test_students_api
    # and test_guardians_api apply (ADR-037 §8 — R-5/R-2), and it matters more
    # here than there: the row under test is written by that repository through
    # ``StudentIntakePort``, so an approximation of the live shape would prove
    # something about a table the application does not have.
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE students ADD COLUMN tenant_id VARCHAR(36)")
        )
        conn.execute(
            text("ALTER TABLE students ADD COLUMN version INTEGER DEFAULT 1")
        )
        conn.execute(
            text("UPDATE students SET tenant_id = school_id "
                 "WHERE tenant_id IS NULL")
        )
        conn.execute(
            text("UPDATE students SET version = 1 WHERE version IS NULL")
        )
        conn.execute(
            text(
                "CREATE UNIQUE INDEX uq_students_school_id_student_code "
                "ON students (school_id, student_code)"
            )
        )
        conn.execute(
            text("CREATE INDEX ix_students_tenant_id ON students (tenant_id)")
        )
        conn.execute(
            text("ALTER TABLE students ADD COLUMN first_name_ar VARCHAR(100)")
        )
        conn.execute(
            text("ALTER TABLE students ADD COLUMN last_name_ar VARCHAR(100)")
        )
    _create_greenfield_tables(engine)
    yield engine
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


def _create_greenfield_tables(engine) -> None:
    """The tables with no ORM model, created the way the certified stacks do.

    ``guardians`` and ``student_guardians`` carry their own ``MetaData``
    (ADR-037 §18 — they are not on ``Base.metadata``), so
    ``create_all`` above does not reach them and the ACT-01 link would have
    nowhere to land.
    """
    from app.infrastructure.persistence.admission.admission_contact_attempts_table import (  # noqa: E501
        admission_contact_attempts_table,
    )
    from app.infrastructure.persistence.admission.admission_management_decisions_table import (  # noqa: E501
        admission_management_decisions_table,
    )
    from app.infrastructure.persistence.admission.admission_notes_table import (
        admission_notes_table,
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
    from app.infrastructure.persistence.admission.admission_request_status_history_table import (  # noqa: E501
        admission_request_status_history_table,
    )
    from app.infrastructure.persistence.admission.admission_requests_table import (  # noqa: E501
        admission_requests_table,
    )
    from app.infrastructure.persistence.student.guardian_tables import (
        guardians_table,
        student_guardians_table,
    )

    guardians_table.create(engine)
    student_guardians_table.create(engine)
    admission_requests_table.create(engine)
    admission_notes_table.create(engine)
    admission_request_status_history_table.create(engine)
    admission_contact_attempts_table.create(engine)
    admission_management_decisions_table.create(engine)
    admission_placement_tests_table.create(engine)
    admission_placement_results_table.create(engine)
    admission_placement_level_overrides_table.create(engine)


@pytest.fixture(autouse=True)
def _clean_tables(test_engine):
    with test_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=OFF"))
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
        for table in GREENFIELD_TABLES:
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


def _rows(engine, sql: str, params: dict | None = None) -> list[dict]:
    session = Session(engine)
    try:
        return [
            dict(r._mapping)
            for r in session.execute(text(sql), params or {})
        ]
    finally:
        session.close()


def _scoped(engine, table: str, tenant_id: str | None, order: str) -> list[dict]:
    sql = f"SELECT * FROM {table}"
    params: dict = {}
    if tenant_id is not None:
        sql += " WHERE tenant_id = :t"
        params["t"] = tenant_id
    return _rows(engine, f"{sql} ORDER BY {order}", params)


def _student_rows(engine, tenant_id: str | None = None) -> list[dict]:
    """Every ``students`` row, read outside the request.

    The only honest way to answer *"exactly one Student"*: a response body
    reports what a handler believed, this reports what the transaction left.
    """
    return _scoped(engine, "students", tenant_id, "student_code")


def _link_rows(engine, tenant_id: str | None = None) -> list[dict]:
    """Every ``student_guardians`` row — the structured link, §18.5."""
    return _scoped(engine, "student_guardians", tenant_id, "id")


def _request_row(engine, request_id: str) -> dict:
    """The stored admission row — the columns, not the DTO's view of them."""
    rows = _rows(
        engine,
        "SELECT * FROM admission_requests WHERE id = :i",
        {"i": request_id},
    )
    assert len(rows) == 1, rows
    return rows[0]


def _token(client, engine, email, *, tenant_id=SCHOOL_A, codes=ACT01_CODES):
    _provision_user(
        engine, email, "password1",
        tenant_id=tenant_id, permission_codes=codes,
    )
    return _switch(client, _login(client, email, "password1"), tenant_id)


@pytest.fixture
def intake_ctx(client, test_engine):
    """The receptionist of school A: admission + the two BC create codes."""
    _seed_refs(test_engine)
    _seed_subject(test_engine)
    return client, _token(client, test_engine, "intake@example.com"), test_engine


def _confirm(client, token, request_id, expect=200):
    resp = client.post(
        f"/admission-requests/{request_id}/confirm",
        json={},
        headers=_auth(token),
    )
    assert resp.status_code == expect, resp.text
    return resp


def _materialize(client, token, request_id, expect=200, **body):
    """``POST /admission-requests/{id}/student`` — OWNER DECISION 3's middle
    step, the only path by which a pre-ACT-01 CONFIRMED request acquires one."""
    resp = client.post(
        f"/admission-requests/{request_id}/student",
        json=body,
        headers=_auth(token),
    )
    assert resp.status_code == expect, resp.text
    return resp


def _enroll(client, token, request_id, expect=200, **body):
    resp = client.post(
        f"/admission-requests/{request_id}/enroll",
        json=body,
        headers=_auth(token),
    )
    assert resp.status_code == expect, resp.text
    return resp


def _get(client, token, request_id, expect=200) -> dict:
    resp = client.get(
        f"/admission-requests/{request_id}", headers=_auth(token),
    )
    assert resp.status_code == expect, resp.text
    return resp.json()


def _message(resp) -> str:
    """The refusal text, as the app-wide handler shapes it (``message``)."""
    body = resp.json()
    return str(body.get("message", body.get("detail", body)))


# ---------------------------------------------------------------------------
# 1 + 2 — the capture. Admission is where the two facts enter the system.
# ---------------------------------------------------------------------------


class TestAdmissionIntakeCapture:
    """OWNER DECISION 1/2 — Admission captures gender and, when a guardian is
    associated, the relationship. Both are stored on the admission row itself,
    so the Student that comes later traces to what an operator selected."""

    def test_admission_captures_gender(self, intake_ctx):
        """Mandated test 1. The label travels verbatim (R-8) and is stored."""
        client, token, engine = intake_ctx

        request = _create_request_api(client, token, gender="FEMALE")

        assert request["gender"] == "FEMALE"
        assert request["missing_intake_data"] == []
        assert _request_row(engine, request["id"])["gender"] == "FEMALE"
        assert _get(client, token, request["id"])["gender"] == "FEMALE"

    def test_an_omitted_gender_is_absent_and_never_male(self, intake_ctx):
        """The other half of test 1, and the half OWNER DECISION 1 is about:
        *"empty gender -> MALE is INVALID"*. An omitted field stays omitted,
        reads back as ``null``, and is reported as owed."""
        client, token, engine = intake_ctx

        request = _create_request_api(client, token)

        assert request["gender"] is None
        assert request["missing_intake_data"] == ["gender"]
        assert _request_row(engine, request["id"])["gender"] is None

    def test_gender_admits_two_labels_and_no_third(self, intake_ctx):
        """No ``UNKNOWN``, no ``UNSPECIFIED``, no empty string: a request that
        does not know the gender omits the field rather than recording a
        placeholder a later reader would take for an answer."""
        client, token, _ = intake_ctx

        for bad in ("UNKNOWN", "male", "", "OTHER"):
            resp = client.post(
                "/admission-requests",
                json=_create_payload(gender=bad),
                headers=_auth(token),
            )
            assert resp.status_code == 422, (bad, resp.text)

    def test_admission_captures_the_guardian_relationship(self, intake_ctx):
        """Mandated test 2 — ``father``/``mother``/``other`` as the PG labels,
        stored beside the structured guardian reference, never as free text."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)

        request = _create_request_api(
            client, token,
            gender="FEMALE", guardian_id="grd-a", guardian_relationship="MOTHER",
        )

        assert request["guardian_id"] == "grd-a"
        assert request["guardian_relationship"] == "MOTHER"
        assert request["missing_intake_data"] == []
        row = _request_row(engine, request["id"])
        assert row["guardian_relationship"] == "MOTHER"
        assert row["guardian_id"] == "grd-a"

    def test_the_three_relationship_labels_are_the_whole_vocabulary(
        self, intake_ctx,
    ):
        client, token, engine = intake_ctx
        _seed_guardian(engine)

        for label in ("FATHER", "MOTHER", "OTHER"):
            request = _create_request_api(
                client, token, guardian_id="grd-a", guardian_relationship=label,
            )
            assert request["guardian_relationship"] == label
        for bad in ("TUTOR", "GUARDIAN", "mother", ""):
            resp = client.post(
                "/admission-requests",
                json=_create_payload(
                    guardian_id="grd-a", guardian_relationship=bad,
                ),
                headers=_auth(token),
            )
            assert resp.status_code == 422, (bad, resp.text)

    def test_a_relationship_without_a_guardian_is_refused(self, intake_ctx):
        """The relationship describes the (student, guardian) **pair** (§18.5).
        With no guardian referenced there is no pair to describe, so the
        aggregate refuses rather than storing an orphan label."""
        client, token, _ = intake_ctx

        resp = client.post(
            "/admission-requests",
            json=_create_payload(guardian_relationship="FATHER"),
            headers=_auth(token),
        )

        assert resp.status_code == 400, resp.text
        assert "guardian" in _message(resp).lower()

    def test_the_structured_guardian_model_is_preserved(self, intake_ctx):
        """OWNER DECISION 2 — *"Preserve the existing structured Guardian
        model. Do not replace it with free text."* The relationship arrives
        beside the ``guardian_id`` FK and the legacy free-text pair stays
        exactly what it was: independent, unsynchronised (§18.6)."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)

        request = _create_request_api(
            client, token,
            guardian_id="grd-a", guardian_relationship="FATHER",
            guardian_name="Karim (free text)", guardian_phone="0555000111",
        )

        row = _request_row(engine, request["id"])
        assert row["guardian_id"] == "grd-a"
        assert row["guardian_relationship"] == "FATHER"
        assert row["guardian_name"] == "Karim (free text)"
        # Admission created no guardian: the row it points at is the seeded one.
        assert [g["id"] for g in _guardian_rows(engine)] == ["grd-a"]


# ---------------------------------------------------------------------------
# 3 + 4 + 14 — the gate. What a missing field blocks, and what it says.
# ---------------------------------------------------------------------------


class TestMaterializationGate:
    """OWNER DECISION 1/3 — nothing is inferred, and the refusal names the
    field.

    The two gaps behave differently on purpose. A missing **gender** blocks the
    Student itself: there is no row to write without it and no default to write
    instead. A missing **relationship** blocks only the structured link — the
    Student is unaffected, because the relationship describes the pair and not
    the person (§18.5).
    """

    def test_missing_gender_blocks_materialization(self, intake_ctx):
        """Mandated test 3. Confirmation still succeeds — OWNER DECISION 3 says
        such a request *"remains CONFIRMED"* — and materializes nothing."""
        client, token, engine = intake_ctx
        request = _create_request_api(client, token)

        _confirm(client, token, request["id"])

        after = _get(client, token, request["id"])
        assert after["status"] == "CONFIRMED"
        assert after["student_id"] is None
        assert after["missing_intake_data"] == ["gender"]
        assert _student_rows(engine) == []

    def test_the_materialization_endpoint_refuses_without_gender(
        self, intake_ctx,
    ):
        """The same gap, met head-on: asked to produce a Student it cannot
        produce, the endpoint refuses instead of skipping quietly."""
        client, token, engine = intake_ctx
        request = _create_request_api(client, token)
        _confirm(client, token, request["id"])

        resp = _materialize(client, token, request["id"], expect=400)

        assert "gender" in _message(resp)
        assert _student_rows(engine) == []
        assert _get(client, token, request["id"])["student_id"] is None

    def test_the_error_names_the_fields_and_promises_nothing_is_assumed(
        self, intake_ctx,
    ):
        """Mandated test 14. *"The UI/API must clearly identify which required
        information is missing"* — so the message carries the field names, and
        ``missing_intake_data`` carries them in machine-readable form."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = _create_request_api(client, token, guardian_id="grd-a")
        _confirm(client, token, request["id"])

        resp = _materialize(client, token, request["id"], expect=400)

        detail = _message(resp)
        assert "gender" in detail
        assert "guardian_relationship" in detail
        assert "Nothing is assumed on your behalf." in detail
        assert _get(client, token, request["id"])["missing_intake_data"] == [
            "gender", "guardian_relationship",
        ]

    def test_the_operator_supplies_the_missing_data_and_it_is_used_verbatim(
        self, intake_ctx,
    ):
        """OWNER DECISION 3's flow, in one call: *"operator supplies missing
        data -> Student materialization -> Enrollment"*.

        The supplied values are recorded on the **admission request** as well
        as used, so the Student's gender always traces to an Admission row
        rather than to an argument that vanished after the call."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = _create_request_api(client, token, guardian_id="grd-a")
        _confirm(client, token, request["id"])

        body = _materialize(
            client, token, request["id"],
            gender="MALE", guardian_relationship="OTHER",
        ).json()

        assert body["gender"] == "MALE"
        assert body["guardian_relationship"] == "OTHER"
        assert body["missing_intake_data"] == []
        assert body["student_id"] is not None
        row = _request_row(engine, request["id"])
        assert (row["gender"], row["guardian_relationship"]) == ("MALE", "OTHER")
        students = _student_rows(engine)
        assert len(students) == 1
        assert students[0]["gender"] == "MALE"

    def test_missing_relationship_blocks_the_structured_link_only(
        self, intake_ctx,
    ):
        """Mandated test 4. A guardian is referenced and the relationship is
        not, so no ``student_guardians`` row may be written — there is no
        relationship to write in a NOT NULL column and none may be chosen
        (OWNER DECISION 2: *"Do NOT make student_guardians.relationship
        nullable"*). The Student is created regardless: its gender was
        captured, and the gap that remains is reported, not resolved."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = _create_request_api(
            client, token, gender="FEMALE", guardian_id="grd-a",
        )

        _confirm(client, token, request["id"])

        after = _get(client, token, request["id"])
        assert after["student_id"] is not None
        assert after["missing_intake_data"] == ["guardian_relationship"]
        assert len(_student_rows(engine)) == 1
        assert _link_rows(engine) == []

    def test_supplying_the_relationship_afterwards_creates_the_link(
        self, intake_ctx,
    ):
        """The gap from the previous test, closed by the operator. The Student
        already exists, so this call adds the link and nothing else."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = _create_request_api(
            client, token, gender="FEMALE", guardian_id="grd-a",
        )
        _confirm(client, token, request["id"])
        student_id = _get(client, token, request["id"])["student_id"]

        body = _materialize(
            client, token, request["id"], guardian_relationship="FATHER",
        ).json()

        assert body["student_id"] == student_id
        assert body["missing_intake_data"] == []
        assert len(_student_rows(engine)) == 1
        links = _link_rows(engine)
        assert len(links) == 1
        assert links[0]["student_id"] == student_id
        assert links[0]["guardian_id"] == "grd-a"
        assert links[0]["relationship"] == "FATHER"

    def test_a_request_with_no_guardian_owes_no_relationship(self, intake_ctx):
        """The relationship is owed *"when a Guardian is associated with the
        applicant"* and not otherwise: no pair, no attribute of the pair."""
        client, token, engine = intake_ctx
        request = _create_request_api(client, token, gender="MALE")

        assert request["missing_intake_data"] == []

        _confirm(client, token, request["id"])

        assert _get(client, token, request["id"])["missing_intake_data"] == []
        assert len(_student_rows(engine)) == 1
        assert _link_rows(engine) == []


# ---------------------------------------------------------------------------
# 5 - 10 — the materialization itself.
# ---------------------------------------------------------------------------


class TestMaterialization:
    """*"one Admission -> zero or one Student before materialization ->
    exactly one Student after successful materialization"*.

    The row is written by the Student BC's own application surface through
    ``StudentIntakePort`` (E-1), which is why these tests can assert the
    ratified identifier series: a bespoke insert from the admission router
    would not have one.
    """

    def _confirmed_with_guardian(self, client, token, engine, **overrides):
        _seed_guardian(engine)
        payload = {
            "gender": "FEMALE",
            "guardian_id": "grd-a",
            "guardian_relationship": "MOTHER",
        }
        payload.update(overrides)
        request = _create_request_api(client, token, **payload)
        _confirm(client, token, request["id"])
        return request

    def test_confirmation_materializes_exactly_one_student(self, intake_ctx):
        """Mandated test 5, and the canonical chain's *Confirmation ->
        Student* link: no second call, no operator step in between."""
        client, token, engine = intake_ctx
        request = _create_request_api(client, token, gender="FEMALE")
        assert _student_rows(engine) == []

        _confirm(client, token, request["id"])

        students = _student_rows(engine)
        assert len(students) == 1
        created = students[0]
        assert created["tenant_id"] == SCHOOL_A
        assert created["school_id"] == SCHOOL_A
        assert created["first_name"] == "Ada"
        assert created["last_name"] == "Lovelace"
        # The RATIFIED series, generated by the Student BC's own identifier
        # service — STU-YYYY-NNNNNN (ADR-030). An admission-side insert would
        # have had to invent a code.
        assert created["student_code"].startswith("STU-")
        assert len(created["student_code"].split("-")[-1]) == 6

    def test_repeated_materialization_is_idempotent(self, intake_ctx):
        """Mandated test 6. *"If materialization is retried after a successful
        transaction: exactly one Student must remain associated."*

        Three calls: the confirmation that made it, then two retries of the
        endpoint an interrupted operator would reach for."""
        client, token, engine = intake_ctx
        request = self._confirmed_with_guardian(client, token, engine)
        student_id = _get(client, token, request["id"])["student_id"]

        first = _materialize(client, token, request["id"]).json()
        second = _materialize(client, token, request["id"]).json()

        assert first["student_id"] == student_id
        assert second["student_id"] == student_id
        assert len(_student_rows(engine)) == 1
        assert len(_link_rows(engine)) == 1
        assert _student_rows(engine)[0]["id"] == student_id

    def test_a_retried_confirmation_creates_no_second_student(self, intake_ctx):
        """The other retry an operator can actually produce: a re-POSTed
        ``/confirm``. §19.4 has no CONFIRMED -> CONFIRMED edge, so it is a 409
        — and a 409 must not have written a person on its way to refusing."""
        client, token, engine = intake_ctx
        request = _create_request_api(client, token, gender="MALE")
        _confirm(client, token, request["id"])
        student_id = _get(client, token, request["id"])["student_id"]

        _confirm(client, token, request["id"], expect=409)

        assert len(_student_rows(engine)) == 1
        assert _get(client, token, request["id"])["student_id"] == student_id

    def test_admission_retains_student_id(self, intake_ctx):
        """Mandated test 7. The linkage is a stored column, not a join computed
        for one response: it survives the request, and it survives enrollment."""
        client, token, engine = intake_ctx
        request = self._confirmed_with_guardian(
            client, token, engine, subject_id="subj-a",
        )
        student_id = _request_row(engine, request["id"])["student_id"]

        assert student_id is not None
        assert _get(client, token, request["id"])["student_id"] == student_id

        _enroll(client, token, request["id"])

        assert _request_row(engine, request["id"])["student_id"] == student_id
        assert _get(client, token, request["id"])["student_id"] == student_id

    @pytest.mark.parametrize("gender", ["MALE", "FEMALE"])
    def test_the_student_receives_the_captured_gender(self, intake_ctx, gender):
        """Mandated test 8 — both labels, because a test that only ever asserts
        ``MALE`` cannot tell a captured value from the fabricated default OWNER
        DECISION 1 outlaws."""
        client, token, engine = intake_ctx
        request = _create_request_api(client, token, gender=gender)

        _confirm(client, token, request["id"])

        students = _student_rows(engine)
        assert len(students) == 1
        assert students[0]["gender"] == gender
        assert _request_row(engine, request["id"])["gender"] == gender

    @pytest.mark.parametrize("label", ["FATHER", "MOTHER", "OTHER"])
    def test_the_link_receives_the_exact_relationship(self, intake_ctx, label):
        """Mandated test 9 — the exact label, all three of them. Nothing is
        normalized to ``FATHER`` and nothing is ranked (§18.10 item 4)."""
        client, token, engine = intake_ctx
        request = self._confirmed_with_guardian(
            client, token, engine, guardian_relationship=label,
        )

        links = _link_rows(engine)
        assert len(links) == 1
        assert links[0]["relationship"] == label
        assert links[0]["tenant_id"] == SCHOOL_A
        assert links[0]["student_id"] == _get(
            client, token, request["id"],
        )["student_id"]

    def test_an_existing_guardian_link_is_not_duplicated(self, intake_ctx):
        """Mandated test 10. ``uq_student_guardian_pair`` (§18.5) is respected
        by **reading** the pair rather than by colliding with it: the adapter
        probes ``find_by_pair`` first, so a retry produces no second row, no
        UPDATE and no version bump on the row that is already right."""
        client, token, engine = intake_ctx
        request = self._confirmed_with_guardian(client, token, engine)
        before = _link_rows(engine)
        assert len(before) == 1

        _materialize(client, token, request["id"])
        _materialize(client, token, request["id"])

        after = _link_rows(engine)
        assert len(after) == 1
        assert after[0]["id"] == before[0]["id"]
        assert after[0]["version"] == before[0]["version"]
        assert after[0]["relationship"] == before[0]["relationship"]

    def test_two_admissions_produce_two_distinct_students(self, intake_ctx):
        """Idempotency is per Admission, not a global "one student" rule: two
        requests are two people, with two codes from the ratified series."""
        client, token, engine = intake_ctx
        first = _create_request_api(client, token, gender="MALE")
        second = _create_request_api(
            client, token, gender="FEMALE", first_name="Grace",
        )

        _confirm(client, token, first["id"])
        _confirm(client, token, second["id"])

        students = _student_rows(engine)
        assert len(students) == 2
        assert len({s["student_code"] for s in students}) == 2
        assert {s["gender"] for s in students} == {"MALE", "FEMALE"}
        ids = {
            _get(client, token, r["id"])["student_id"]
            for r in (first, second)
        }
        assert ids == {s["id"] for s in students}


# ---------------------------------------------------------------------------
# 11 + 12 — the enrollment end of the chain.
# ---------------------------------------------------------------------------


class TestEnrollmentUsesTheAdmissionStudent:
    """*"Admission -> Enrollment must use the Student associated with the
    Admission. Do NOT force the receptionist to search the entire Students
    dataset in the normal path."*

    The mechanism predates ACT-01: ACT-22 already resolves the student from the
    request when the body supplies none. What ACT-01 changes is that the
    request now *has* one, so the normal path is an empty body.
    """

    def _ready(self, client, token, engine, **overrides):
        payload = {"gender": "FEMALE", "subject_id": "subj-a"}
        payload.update(overrides)
        request = _create_request_api(client, token, **payload)
        _confirm(client, token, request["id"])
        return request

    def test_enrollment_consumes_the_admissions_student(self, intake_ctx):
        """Mandated test 11 — the enrollment row points at the Student this
        admission produced, and at nothing the caller asserted."""
        client, token, engine = intake_ctx
        request = self._ready(client, token, engine)
        student_id = _get(client, token, request["id"])["student_id"]

        body = _enroll(client, token, request["id"]).json()

        assert body["status"] == "ENROLLED"
        rows = _enrollment_rows(engine)
        assert len(rows) == 1
        assert rows[0].student_id == student_id
        assert body["enrollment_id"] == rows[0].id
        # One Student for the whole chain: the enrolled one is the created one.
        assert [s["id"] for s in _student_rows(engine)] == [student_id]

    def test_no_global_student_search_is_required(self, intake_ctx):
        """Mandated test 12. The receptionist sends ``{}``.

        A decoy student exists in the same tenant — registered through the
        Student BC's own route, so it is exactly what a global search would
        offer — and the handoff neither offers it nor needs to be told to
        avoid it: the request's own ``student_id`` is the answer."""
        client, token, engine = intake_ctx
        decoy = client.post(
            "/students",
            json={
                "first_name": "Decoy",
                "last_name": "Person",
                "gender": "FEMALE",
            },
            headers=_auth(token),
        )
        assert decoy.status_code == 201, decoy.text
        request = self._ready(client, token, engine)
        student_id = _get(client, token, request["id"])["student_id"]
        assert student_id != decoy.json()["id"]

        _enroll(client, token, request["id"])

        rows = _enrollment_rows(engine)
        assert len(rows) == 1
        assert rows[0].student_id == student_id
        assert len(_student_rows(engine)) == 2

    def test_the_enroll_contract_asks_the_caller_for_no_student(self):
        """The same claim read off the contract rather than off one call:
        ``student_id`` is optional, so nothing in the API compels a caller to
        have found a student before enrolling."""
        schema = app.openapi()["components"]["schemas"][
            "EnrollmentConfirmationCreate"
        ]
        assert schema.get("required", []) == []
        assert "student_id" in schema["properties"]

    def test_a_supplied_student_that_agrees_is_accepted(self, intake_ctx):
        """Manual supply survives as *"an explicit exceptional mechanism"*: a
        body that repeats what the request already knows is accepted, because
        it contradicts nothing."""
        client, token, engine = intake_ctx
        request = self._ready(client, token, engine)
        student_id = _get(client, token, request["id"])["student_id"]

        _enroll(client, token, request["id"], student_id=student_id)

        assert _enrollment_rows(engine)[0].student_id == student_id

    def test_a_supplied_student_that_contradicts_is_refused(self, intake_ctx):
        """The exceptional mechanism cannot become an override: a different id
        is refused rather than substituted, so no enrollment can be attached to
        a person this admission never admitted."""
        client, token, engine = intake_ctx
        other = client.post(
            "/students",
            json={
                "first_name": "Other",
                "last_name": "Person",
                "gender": "MALE",
            },
            headers=_auth(token),
        )
        assert other.status_code == 201, other.text
        request = self._ready(client, token, engine)

        resp = _enroll(
            client, token, request["id"],
            expect=422, student_id=other.json()["id"],
        )

        assert "student" in _message(resp).lower()
        assert _enrollment_rows(engine) == []
        assert _get(client, token, request["id"])["status"] == "CONFIRMED"


# ---------------------------------------------------------------------------
# 13 — the requests that were CONFIRMED before ACT-01 existed.
# ---------------------------------------------------------------------------


class TestLegacyConfirmedRequests:
    """OWNER DECISION 3, verbatim: such a request *"remains CONFIRMED"*, is
    *"NOT backfilled by inference or fabricated defaults"*, and is completed by
    *"operator supplies missing data -> Student materialization -> Enrollment"*.

    The controlled subject is a request confirmed with no gender on record —
    which, since ``gender`` is optional at the schema, is reachable through the
    ordinary API and needs no hand-written row.
    """

    def _legacy(self, client, token, **overrides):
        request = _create_request_api(client, token, **overrides)
        _confirm(client, token, request["id"])
        return request

    def test_it_stays_confirmed_and_is_not_backfilled(self, intake_ctx):
        """Mandated test 13. Nothing is written and nothing is invented — the
        row after confirmation is the row before it, plus the status."""
        client, token, engine = intake_ctx
        request = self._legacy(client, token, subject_id="subj-a")

        row = _request_row(engine, request["id"])
        assert row["status"] == "CONFIRMED"
        assert row["gender"] is None
        assert row["student_id"] is None
        assert _student_rows(engine) == []
        assert _link_rows(engine) == []

    def test_reading_it_never_reports_a_gender_it_does_not_have(
        self, intake_ctx,
    ):
        """The read path is where a fabricated default would hide most easily —
        a ``gender or 'MALE'`` in a serializer reads exactly like data. Both the
        detail read and the list read answer ``null`` and name the gap."""
        client, token, _ = intake_ctx
        request = self._legacy(client, token)

        detail = _get(client, token, request["id"])
        listed = client.get(
            "/admission-requests", headers=_auth(token),
        ).json()

        assert detail["gender"] is None
        assert detail["missing_intake_data"] == ["gender"]
        mine = [r for r in listed if r["id"] == request["id"]]
        assert len(mine) == 1
        assert mine[0]["gender"] is None
        assert mine[0]["missing_intake_data"] == ["gender"]

    def test_enrolling_it_refuses_without_fabricating_anything(
        self, intake_ctx,
    ):
        """The mandate's legacy runtime scenario: *"Attempt Enrollment.
        Expected: no Student fabricated, no MALE default, no database
        corruption, explicit missing-data response."*"""
        client, token, engine = intake_ctx
        request = self._legacy(client, token, subject_id="subj-a")

        resp = _enroll(client, token, request["id"], expect=400)

        assert "student" in _message(resp).lower()
        assert _student_rows(engine) == []
        assert _enrollment_rows(engine) == []
        row = _request_row(engine, request["id"])
        assert row["status"] == "CONFIRMED"
        assert row["gender"] is None
        assert row["student_id"] is None

    def test_the_operator_completes_it_and_then_enrolls(self, intake_ctx):
        """The whole authorized recovery, in the order OWNER DECISION 3 gives
        it. The gender the operator selected is the gender the Student gets."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = self._legacy(
            client, token, subject_id="subj-a", guardian_id="grd-a",
        )

        supplied = _materialize(
            client, token, request["id"],
            gender="FEMALE", guardian_relationship="MOTHER",
        ).json()
        _enroll(client, token, request["id"])

        assert supplied["missing_intake_data"] == []
        students = _student_rows(engine)
        assert len(students) == 1
        assert students[0]["gender"] == "FEMALE"
        links = _link_rows(engine)
        assert len(links) == 1
        assert links[0]["relationship"] == "MOTHER"
        rows = _enrollment_rows(engine)
        assert len(rows) == 1
        assert rows[0].student_id == students[0]["id"]

    def test_no_bulk_route_exists_to_backfill_them(self):
        """*"Do not run a bulk data backfill."* A route that materialized many
        students at once would be that backfill wearing an endpoint, so the
        surface has exactly one materialization path and it takes one id."""
        paths = app.openapi()["paths"]
        materializing = [
            p for p in paths
            if p.endswith("/student") and "admission-requests" in p
        ]
        assert materializing == ["/admission-requests/{request_id}/student"]
        assert list(paths[materializing[0]]) == ["post"]
        assert "/admission-requests/students" not in paths


# ---------------------------------------------------------------------------
# 15 — tenant isolation.
# ---------------------------------------------------------------------------


class TestIntakeTenantIsolation:
    """ID-008A — the new write authority is scoped like every other one.

    Materialization is the sharpest case in the act: it creates a **person**,
    so a leak here would not merely disclose a row, it would file one under the
    wrong school.
    """

    @pytest.fixture
    def two_schools(self, client, test_engine):
        _seed_refs(test_engine, SCHOOL_A)
        _seed_refs(test_engine, SCHOOL_B)
        _seed_subject(test_engine)
        a = _token(client, test_engine, "iso-a@example.com", tenant_id=SCHOOL_A)
        b = _token(client, test_engine, "iso-b@example.com", tenant_id=SCHOOL_B)
        return client, a, b, test_engine

    def test_a_foreign_admin_cannot_materialize_the_students_of_another(
        self, two_schools,
    ):
        """Mandated test 15. The repository is tenant-scoped, so school B's
        admin does not see the request at all — a **404**, which is also the
        answer for a request that does not exist. Existence in another tenant
        is not something a refusal is allowed to reveal."""
        client, a, b, engine = two_schools
        request = _create_request_api(client, a, gender="FEMALE")
        _confirm(client, a, request["id"])
        before = _student_rows(engine)
        assert len(before) == 1

        _materialize(client, b, request["id"], expect=404)

        assert _student_rows(engine) == before
        assert _student_rows(engine, SCHOOL_B) == []

    def test_the_created_student_belongs_to_the_requests_tenant_only(
        self, two_schools,
    ):
        """The Student is filed under the admission's tenant, not the caller's
        default and not both: school B reads an empty ``students``."""
        client, a, _b, engine = two_schools
        request = _create_request_api(client, a, gender="MALE")

        _confirm(client, a, request["id"])

        assert len(_student_rows(engine, SCHOOL_A)) == 1
        assert _student_rows(engine, SCHOOL_B) == []
        assert _student_rows(engine, SCHOOL_A)[0]["id"] == _get(
            client, a, request["id"],
        )["student_id"]

    def test_a_foreign_guardian_cannot_be_referenced_or_linked(
        self, two_schools,
    ):
        """The guardian reference is validated same-tenant before anything is
        written (§18.6, 404 parity), so no cross-tenant link can be reached
        through the intake at all."""
        client, a, _b, engine = two_schools
        _seed_guardian(engine, guardian_id="grd-b", tenant_id=SCHOOL_B)

        resp = client.post(
            "/admission-requests",
            json=_create_payload(
                gender="FEMALE",
                guardian_id="grd-b",
                guardian_relationship="MOTHER",
            ),
            headers=_auth(a),
        )

        assert resp.status_code == 404, resp.text
        assert _link_rows(engine) == []
        assert _student_rows(engine) == []

    def test_a_foreign_admin_cannot_read_the_materialized_linkage(
        self, two_schools,
    ):
        """The ``student_id`` is data, and it is scoped like the rest of the
        record: school B cannot read it off school A's request."""
        client, a, b, _engine = two_schools
        request = _create_request_api(client, a, gender="FEMALE")
        _confirm(client, a, request["id"])

        resp = client.get(
            f"/admission-requests/{request['id']}", headers=_auth(b),
        )

        assert resp.status_code in (403, 404), resp.text
        assert _get(client, a, request["id"])["student_id"] is not None
        listed = client.get(
            "/admission-requests", headers=_auth(b),
        ).json()
        assert [r for r in listed if r["id"] == request["id"]] == []


# ---------------------------------------------------------------------------
# 16 + 17 — the transaction boundary (ACT-22's, unchanged).
# ---------------------------------------------------------------------------


def _fail_the_link(monkeypatch) -> None:
    """Make the Student BC refuse the guardian link, after the Student itself
    has been created.

    The failure is injected at the port's second step because that is the only
    window in which a partial result is even conceivable: the ``students`` row
    exists, the ``student_guardians`` row does not, and the caller's transaction
    is still open. Injection beats corrupting a real row — the FK from
    ``admission_requests.guardian_id`` means a deleted guardian could not be
    left behind honestly — and it exercises exactly the branch the rollback
    contract is written for.
    """
    monkeypatch.setattr(
        StudentBcIntakeAdapter,
        "link_guardian",
        lambda self, **kwargs: Result.failure(
            Failure(code="VALIDATION", message="injected link failure")
        ),
    )


class TestIntakeTransactionBoundary:
    """ACT-22's boundary, extended to one more BC and not redrawn.

    ``StudentIntakePort``'s adapter holds ``CallerCommittedUnitOfWork``, whose
    ``commit()`` **flushes**. The real commit belongs to whoever opened the
    transaction — the route — so everything the intake wrote becomes real at
    the same instant or not at all.
    """

    def test_a_refused_link_leaves_no_student_and_no_link(
        self, intake_ctx, monkeypatch,
    ):
        """Mandated test 16, on the confirmation path. The transition rolls back
        with the writes: a CONFIRMED request beside a half-made person is
        exactly the orphan ADR-033 R-3 forbids in the enrollment direction."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = _create_request_api(
            client, token,
            gender="FEMALE", guardian_id="grd-a", guardian_relationship="MOTHER",
        )
        _fail_the_link(monkeypatch)

        resp = client.post(
            f"/admission-requests/{request['id']}/confirm",
            json={},
            headers=_auth(token),
        )

        assert resp.status_code == 400, resp.text
        assert _student_rows(engine) == []
        assert _link_rows(engine) == []
        row = _request_row(engine, request["id"])
        assert row["status"] == "NEW"
        assert row["student_id"] is None
        assert _get(client, token, request["id"])["status"] == "NEW"

    def test_a_refused_link_does_not_record_the_supplied_intake_data(
        self, intake_ctx, monkeypatch,
    ):
        """Mandated test 16, on the materialization path — and the sharper half.

        The operator supplied a gender in the body. The call failed, so that
        gender must not survive: a request recording an accepted gender with no
        Student to show for it is precisely the *"silently mutate old records"*
        OWNER DECISION 3 forbids."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = _create_request_api(client, token, guardian_id="grd-a")
        _confirm(client, token, request["id"])
        _fail_the_link(monkeypatch)

        _materialize(
            client, token, request["id"], expect=400,
            gender="MALE", guardian_relationship="FATHER",
        )

        assert _student_rows(engine) == []
        assert _link_rows(engine) == []
        row = _request_row(engine, request["id"])
        assert row["status"] == "CONFIRMED"
        assert row["gender"] is None
        assert row["guardian_relationship"] is None
        assert row["student_id"] is None
        after = _get(client, token, request["id"])
        assert after["missing_intake_data"] == ["gender", "guardian_relationship"]

    def test_the_confirmation_that_materializes_is_a_single_commit(
        self, intake_ctx,
    ):
        """Mandated test 17, on the confirmation path.

        Four writes — the CONFIRMED transition, the status-history row, the
        ``students`` row and the ``student_guardians`` row — and **one**
        commit. A flush does not fire ``after_commit``, which is the whole
        distinction: the Student BC's handlers still call ``commit()``, and
        under ``CallerCommittedUnitOfWork`` that call no longer produces one."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = _create_request_api(
            client, token,
            gender="FEMALE", guardian_id="grd-a", guardian_relationship="FATHER",
        )

        with _commits() as commits:
            _confirm(client, token, request["id"])

        assert len(commits) == 1
        assert len(_student_rows(engine)) == 1
        assert len(_link_rows(engine)) == 1
        assert _get(client, token, request["id"])["status"] == "CONFIRMED"
        history = client.get(
            f"/admission-requests/{request['id']}/status-history",
            headers=_auth(token),
        ).json()
        assert [e["to_status"] for e in history] == ["CONFIRMED"]

    def test_the_materialization_endpoint_is_a_single_commit(self, intake_ctx):
        """Mandated test 17, on the materialization path. Two BCs write; one
        commit makes both real."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = _create_request_api(client, token, guardian_id="grd-a")
        _confirm(client, token, request["id"])
        assert _student_rows(engine) == []

        with _commits() as commits:
            _materialize(
                client, token, request["id"],
                gender="FEMALE", guardian_relationship="MOTHER",
            )

        assert len(commits) == 1
        assert len(_student_rows(engine)) == 1
        assert len(_link_rows(engine)) == 1

    def test_an_idempotent_retry_writes_nothing_and_commits_once(
        self, intake_ctx,
    ):
        """A retry that has nothing to do still commits exactly once and adds
        nothing — the flush-only path cannot smuggle a second transaction in."""
        client, token, engine = intake_ctx
        _seed_guardian(engine)
        request = _create_request_api(
            client, token,
            gender="MALE", guardian_id="grd-a", guardian_relationship="OTHER",
        )
        _confirm(client, token, request["id"])
        before = (_student_rows(engine), _link_rows(engine))

        with _commits() as commits:
            _materialize(client, token, request["id"])

        assert len(commits) == 1
        assert (_student_rows(engine), _link_rows(engine)) == before

    def test_the_adapter_never_owns_the_commit(self):
        """The structural half of test 17, read off the adapter: it hands the
        Student BC's handlers ``CallerCommittedUnitOfWork`` and never
        ``SessionUnitOfWork``. ACT-22 settled this boundary; a future edit that
        swapped the unit of work back would restore the double commit while
        every behavioural test above still passed on a fast machine.

        Docstrings and comments are stripped first, because the adapter's own
        prose *names* ``SessionUnitOfWork`` in order to say it is not used —
        so the guard has to read the code, not the explanation of the code."""
        import inspect
        import re

        source = inspect.getsource(StudentBcIntakeAdapter)
        code = re.sub(r'"""(?:.|\n)*?"""', "", source)
        code = "\n".join(
            line for line in code.splitlines()
            if not line.lstrip().startswith("#")
        )
        assert code.count("CallerCommittedUnitOfWork(") == 2
        assert "SessionUnitOfWork" not in code
        assert ".commit()" not in code


# ---------------------------------------------------------------------------
# 18 — the Student BC's own surface is untouched.
# ---------------------------------------------------------------------------


class TestDirectStudentCrudSurvives:
    """*"If /students/new or Add Student is required for existing
    administrative operations, preserve Student management."*

    ACT-01 retires the **user-facing "register a new student" action** as a
    parallel entry point; it does not retire student administration. The
    Student BC's own routes are what the adapter calls into, so breaking them
    would break the intake as well as the admin screens.
    """

    @pytest.fixture
    def crud_ctx(self, client, test_engine):
        return (
            client,
            _token(
                client, test_engine, "crud@example.com", codes=CRUD_CODES,
            ),
            test_engine,
        )

    def test_direct_creation_read_update_and_list_still_work(self, crud_ctx):
        """Mandated test 18 — the four operations the surface has (there is no
        DELETE by ratification, ADR-037 R-1), all unchanged by ACT-01."""
        client, token, engine = crud_ctx

        created = client.post(
            "/students",
            json={
                "first_name": "Katherine",
                "last_name": "Johnson",
                "gender": "FEMALE",
            },
            headers=_auth(token),
        )
        assert created.status_code == 201, created.text
        student_id = created.json()["id"]

        read = client.get(f"/students/{student_id}", headers=_auth(token))
        assert read.status_code == 200, read.text
        assert read.json()["gender"] == "FEMALE"

        updated = client.put(
            f"/students/{student_id}",
            json={"phone": "0555999888"},
            headers=_auth(token),
        )
        assert updated.status_code == 200, updated.text
        assert updated.json()["phone"] == "0555999888"

        listed = client.get("/students", headers=_auth(token))
        assert listed.status_code == 200, listed.text
        assert student_id in [s["id"] for s in listed.json()]
        assert len(_student_rows(engine)) == 1

    def test_a_direct_student_still_requires_a_gender(self, crud_ctx):
        """``students.gender`` stays NOT NULL and no default was introduced
        (OWNER DECISION 1), so the direct route refuses an omitted gender
        exactly as it did before — ACT-01 relaxed nothing to make room for
        itself."""
        client, token, engine = crud_ctx

        resp = client.post(
            "/students",
            json={
                "first_name": "No",
                "last_name": "Gender",
            },
            headers=_auth(token),
        )

        assert resp.status_code == 422, resp.text
        assert _student_rows(engine) == []

    def test_hand_registered_and_admission_students_coexist(
        self, client, test_engine,
    ):
        """The two origins live in one table without colliding, and — worth
        recording — they are indistinguishable by identifier: the direct route
        generates from the same ratified ``STU-YYYY-NNNNNN`` series the adapter
        uses, so ACT-01 introduced no second-class student."""
        _seed_refs(test_engine)
        _seed_subject(test_engine)
        token = _token(
            client, test_engine, "both@example.com",
            codes=tuple(dict.fromkeys(ACT01_CODES + CRUD_CODES)),
        )
        direct = client.post(
            "/students",
            json={
                "first_name": "Hand",
                "last_name": "Registered",
                "gender": "MALE",
            },
            headers=_auth(token),
        )
        assert direct.status_code == 201, direct.text
        request = _create_request_api(client, token, gender="FEMALE")

        _confirm(client, token, request["id"])

        rows = _student_rows(test_engine)
        assert len(rows) == 2
        codes = {r["student_code"] for r in rows}
        assert len(codes) == 2
        assert all(c.startswith("STU-") for c in codes)
        materialized = _get(client, token, request["id"])["student_id"]
        assert direct.json()["id"] != materialized
        assert {direct.json()["id"], materialized} == {r["id"] for r in rows}
        assert {r["gender"] for r in rows} == {"MALE", "FEMALE"}


# ---------------------------------------------------------------------------
# Beyond the 18 — the authority under which the ``students`` row is written.
# ---------------------------------------------------------------------------


class TestStudentCreationAuthority:
    """*"Do NOT create Student rows directly from an unrelated router. Do NOT
    bypass the Student application/domain rules."*

    ACT-01 adds no permission code (§19.7 authorizes none). It demands the
    Student BC's own ``students.create`` on exactly the paths that write a
    ``students`` row, and on no others — a create code demanded by a path that
    creates nothing would break working callers to protect nothing.
    """

    @pytest.fixture
    def decider_only(self, client, test_engine):
        """Full admission authority, no authority in the Student BC."""
        _seed_refs(test_engine)
        _seed_subject(test_engine)
        return (
            client,
            _token(
                client, test_engine, "decider@example.com", codes=INTAKE_CODES,
            ),
            test_engine,
        )

    def test_confirmation_that_would_materialize_is_refused_without_the_code(
        self, decider_only,
    ):
        client, token, engine = decider_only
        request = _create_request_api(client, token, gender="FEMALE")

        resp = client.post(
            f"/admission-requests/{request['id']}/confirm",
            json={},
            headers=_auth(token),
        )

        assert resp.status_code == 403, resp.text
        assert "students.create" in _message(resp)
        assert _student_rows(engine) == []
        assert _request_row(engine, request["id"])["status"] == "NEW"

    def test_confirmation_that_materializes_nothing_is_unaffected(
        self, decider_only,
    ):
        """Every pre-ACT-01 caller keeps working: a request with no gender
        writes no ``students`` row, so no ``students.create`` is demanded of the
        operator confirming it."""
        client, token, engine = decider_only
        request = _create_request_api(client, token)

        _confirm(client, token, request["id"])

        assert _request_row(engine, request["id"])["status"] == "CONFIRMED"
        assert _student_rows(engine) == []

    def test_the_materialization_endpoint_always_demands_the_code(
        self, decider_only,
    ):
        """Unconditionally, because producing the Student is its entire
        purpose — including for a request that will then be refused for missing
        data. The authority question is answered before the data question."""
        client, token, engine = decider_only
        request = _create_request_api(client, token, gender="MALE")
        with_code = _token(
            client, engine, "materializer@example.com", codes=ACT01_CODES,
        )
        _confirm(client, with_code, request["id"])

        resp = client.post(
            f"/admission-requests/{request['id']}/student",
            json={},
            headers=_auth(token),
        )

        assert resp.status_code == 403, resp.text
        assert "students.create" in _message(resp)

    def test_a_permission_refusal_never_reveals_a_foreign_request(
        self, client, test_engine,
    ):
        """The gate is evaluated on a tenant-scoped read, so school B's admin
        gets the same 404 for school A's request whether or not they hold
        ``students.create``. A permission check must not become an existence
        oracle across tenants."""
        _seed_refs(test_engine, SCHOOL_A)
        _seed_refs(test_engine, SCHOOL_B)
        a = _token(client, test_engine, "auth-a@example.com")
        b = _token(
            client, test_engine, "auth-b@example.com",
            tenant_id=SCHOOL_B, codes=INTAKE_CODES,
        )
        request = _create_request_api(client, a, gender="FEMALE")

        resp = client.post(
            f"/admission-requests/{request['id']}/confirm",
            json={},
            headers=_auth(b),
        )

        assert resp.status_code == 404, resp.text
        assert _student_rows(test_engine) == []
