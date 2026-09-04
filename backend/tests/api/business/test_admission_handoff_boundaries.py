"""Admission V2 boundary negatives — what the journey must NOT write.

Plan items 18, 19 and 20 are stated as prohibitions, and a prohibition is only
verified by reading the tables the code is forbidden to touch:

* item 20 — "Preliminary Registration is FREE. Do NOT collect payment during
  preliminary registration. Do NOT create a financial transaction merely
  because an admission is created." Finance enters at the Enrollment/Contract
  boundary (ADR-035), which is downstream of every route exercised here;
* item 18 — "Do not automatically create a Group"; and
* item 19 — "Do not automatically assign a Teacher".

``test_admission_api.py`` pins the two narrow cases it owns (recording a
management decision opens no group; confirmation writes no enrollment). What is
asserted here is the *whole* reception-to-enrollment pass, against the four
tables that would show a charge (``financial_contracts`` / ``invoices`` /
``payments`` / ``refunds``) and the four that would show delivery
(``groups`` / ``enrollment_group_assignments`` / ``group_teacher_assignment`` /
``teachers``) — read outside the API, because the API is the thing under test.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from tests.api.business.test_admission_api import (
    FOLLOW_UP,
    INTAKE_CODES,
    SCHOOL_A,
    _auth,
    _confirm_api,
    _create_request_api,
    _enrollment_rows,
    _seed_refs,
    _seed_student,
    _seed_subject,
)
from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_admission_boundaries.db"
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
    # Greenfield core tables are not registered on Base.metadata — create them
    # explicitly, mirroring the migration DDL (same set as
    # ``test_admission_api.py``, plus the Teacher Assignment core table this
    # file has to be able to *read* in order to prove it stays empty).
    from app.infrastructure.persistence.admission.admission_contact_attempts_table import (
        admission_contact_attempts_table,
    )
    from app.infrastructure.persistence.admission.admission_management_decisions_table import (
        admission_management_decisions_table,
    )
    from app.infrastructure.persistence.admission.admission_notes_table import (
        admission_notes_table,
    )
    from app.infrastructure.persistence.admission.admission_placement_level_overrides_table import (
        admission_placement_level_overrides_table,
    )
    from app.infrastructure.persistence.admission.admission_placement_results_table import (
        admission_placement_results_table,
    )
    from app.infrastructure.persistence.admission.admission_placement_tests_table import (
        admission_placement_tests_table,
    )
    from app.infrastructure.persistence.admission.admission_request_status_history_table import (
        admission_request_status_history_table,
    )
    from app.infrastructure.persistence.admission.admission_requests_table import (
        admission_requests_table,
    )
    from app.infrastructure.persistence.student.guardian_tables import (
        guardians_table,
    )
    from app.infrastructure.persistence.teacher_assignment.tables import (
        group_teacher_assignment_table,
    )

    admission_requests_table.create(engine)
    admission_notes_table.create(engine)
    admission_request_status_history_table.create(engine)
    admission_contact_attempts_table.create(engine)
    admission_management_decisions_table.create(engine)
    admission_placement_tests_table.create(engine)
    admission_placement_results_table.create(engine)
    admission_placement_level_overrides_table.create(engine)
    guardians_table.create(engine)
    group_teacher_assignment_table.create(engine)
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
            "guardians",
            "group_teacher_assignment",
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


# ADR-035 §4 — every table a charge would land in. A registration that "took a
# payment" would show up in one of these four and nowhere else.
FINANCE_TABLES = ("financial_contracts", "invoices", "payments", "refunds")

# Delivery: the group a student would be put in, the row that would put them
# there, the teacher who would be assigned, and the teacher record itself.
DELIVERY_TABLES = (
    "groups",
    "enrollment_group_assignments",
    "group_teacher_assignment",
    "teachers",
)

NO_FINANCE = dict.fromkeys(FINANCE_TABLES, 0)
NO_DELIVERY = dict.fromkeys(DELIVERY_TABLES, 0)

def _counts(engine, tables: tuple[str, ...]) -> dict[str, int]:
    """A dict rather than a bare total, so a failure names the table."""
    session = Session(engine)
    try:
        return {
            table: session.execute(
                text(f"SELECT COUNT(*) FROM {table}")
            ).scalar_one()
            for table in tables
        }
    finally:
        session.close()


def _finance(engine) -> dict[str, int]:
    return _counts(engine, FINANCE_TABLES)


def _delivery(engine) -> dict[str, int]:
    return _counts(engine, DELIVERY_TABLES)


class TestAdmissionHandoffBoundaries:
    """Items 18/19/20 — the three things the journey is forbidden to do."""

    @pytest.fixture
    def ctx(self, client, test_engine):
        """One principal holding the whole intake set, including
        ``enrollments.create``: the boundary has to hold for the *most*
        privileged operator, not only for a limited one."""
        _seed_refs(test_engine)
        _seed_student(test_engine)
        _seed_subject(test_engine)
        _provision_user(
            test_engine, "boundary-admin@example.com", "password1",
            tenant_id=SCHOOL_A, permission_codes=INTAKE_CODES,
        )
        token = _switch(
            client,
            _login(client, "boundary-admin@example.com", "password1"),
            SCHOOL_A,
        )
        return client, token, test_engine

    def _request(self, client, token):
        return _create_request_api(
            client, token, student_id="stu-1", subject_id="subj-a",
        )

    def _enroll(self, client, token, request_id):
        return client.post(
            f"/admission-requests/{request_id}/enroll",
            json={},
            headers=_auth(token),
        )

    # -- item 20: preliminary registration is free --------------------------

    def test_creating_a_request_charges_nothing_and_enrolls_nobody(self, ctx):
        """The registration itself is the whole event: one admission row, no
        contract, no invoice, no payment, and nothing in ``enrollments``."""
        client, token, engine = ctx

        request = self._request(client, token)

        assert request["status"] == "NEW"
        assert _finance(engine) == NO_FINANCE
        assert _enrollment_rows(engine) == []

    def test_the_whole_reception_pass_stays_free(self, ctx):
        """Everything reception can do to a request before a decision —
        schedule a call, record it, take a note, order a placement test and
        record its result — and still not one financial row.

        The placement test is included deliberately: "Do NOT invent placement
        fees" is the same prohibition seen from the other side."""
        client, token, engine = ctx
        request = self._request(client, token)
        rid = request["id"]

        assert client.post(
            f"/admission-requests/{rid}/schedule-contact",
            json={"next_follow_up_date": FOLLOW_UP, "notes": "called back"},
            headers=_auth(token),
        ).status_code == 201
        assert client.post(
            f"/admission-requests/{rid}/record-contact",
            json={"result": "family will visit on Sunday"},
            headers=_auth(token),
        ).status_code == 201
        assert client.post(
            f"/admission-requests/{rid}/notes",
            json={"content": "wants the evening group"},
            headers=_auth(token),
        ).status_code == 201
        placement = client.post(
            f"/admission-requests/{rid}/placement-tests",
            json={}, headers=_auth(token),
        )
        assert placement.status_code == 201, placement.text
        assert client.post(
            f"/placement-tests/{placement.json()['id']}/result",
            json={"recommended_level_id": "lvl-a"},
            headers=_auth(token),
        ).status_code == 201

        assert _finance(engine) == NO_FINANCE
        assert _enrollment_rows(engine) == []

    def test_confirming_creates_no_enrollment_and_still_no_charge(self, ctx):
        """A management decision to accept the family is not a sale: confirm
        moves the request and nothing else (E-1)."""
        client, token, engine = ctx
        request = self._request(client, token)

        _confirm_api(client, token, request["id"])

        assert _finance(engine) == NO_FINANCE
        assert _enrollment_rows(engine) == []

    def test_finance_starts_downstream_of_the_enrollment_boundary(self, ctx):
        """Even the enrollment handoff writes no finance.

        This is the positive half of item 20: the enrollment *is* created here
        (one row, carrying the request's anchors), and the contract that will
        eventually be billed against it is the Finance BC's own act on that
        row. Admission stops at the reference — so a green suite here means the
        charge cannot have been pulled forward into registration."""
        client, token, engine = ctx
        request = self._request(client, token)
        _confirm_api(client, token, request["id"])

        resp = self._enroll(client, token, request["id"])

        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "ENROLLED"
        assert len(_enrollment_rows(engine)) == 1
        assert _finance(engine) == NO_FINANCE

    def test_declining_writes_no_reversal_because_nothing_was_charged(
        self, ctx,
    ):
        """The mirror of a free registration: closing one owes no refund, so
        ``refunds`` stays empty too — on both closing edges."""
        client, token, engine = ctx
        declined = self._request(client, token)
        cancelled = self._request(client, token)

        assert client.post(
            f"/admission-requests/{declined['id']}/decline",
            json={"reason": "chose another school"},
            headers=_auth(token),
        ).status_code == 200
        assert client.post(
            f"/admission-requests/{cancelled['id']}/cancel",
            headers=_auth(token),
        ).status_code == 200

        assert _finance(engine) == NO_FINANCE

    # -- items 18/19: no group is opened, no teacher is assigned -------------

    def test_the_journey_opens_no_group_and_assigns_no_teacher(self, ctx):
        """Registration -> contact -> confirm -> enroll, and afterwards the
        four delivery tables are still empty.

        Group formation and teacher assignment are the Group and Teacher
        Assignment BCs' acts, taken by a human on their own screens; the
        enrollment Admission asks for is created **unassigned**, which is why
        ``current_group_id`` is read here as well as the join table."""
        client, token, engine = ctx
        request = self._request(client, token)
        rid = request["id"]
        assert client.post(
            f"/admission-requests/{rid}/schedule-contact",
            json={"next_follow_up_date": FOLLOW_UP},
            headers=_auth(token),
        ).status_code == 201
        # §19.4 gives CONTACT_SCHEDULED no confirm edge — the call has to be
        # recorded before anyone can accept the family.
        assert client.post(
            f"/admission-requests/{rid}/record-contact",
            json={"result": "family confirmed by phone"},
            headers=_auth(token),
        ).status_code == 201
        _confirm_api(client, token, rid)
        assert self._enroll(client, token, rid).status_code == 200

        assert _delivery(engine) == NO_DELIVERY
        created = _enrollment_rows(engine)[0]
        assert created.current_group_id is None
        # A count of zero is only evidence if the counter can see rows at all:
        # the same reader finds the request this journey did create.
        assert _counts(engine, ("admission_requests",)) == {
            "admission_requests": 1,
        }

    def test_the_open_group_decision_opens_no_group(self, ctx):
        """``open_group`` is management vocabulary, not a command.

        Recording the decision appends the durable record §19.5 asks for and
        executes nothing: no group, no assignment, no charge. The name is the
        trap this test exists to catch."""
        client, token, engine = ctx
        request = self._request(client, token)

        resp = client.post(
            f"/admission-requests/{request['id']}/management-decisions",
            json={"decision": "open_group"},
            headers=_auth(token),
        )

        assert resp.status_code == 201, resp.text
        assert _delivery(engine) == NO_DELIVERY
        assert _finance(engine) == NO_FINANCE
        assert _enrollment_rows(engine) == []
