"""ACT-26 (ADR-037 §18, Amendment A1) — guardian API end-to-end tests.

Covers the 9 endpoints §18.9 releases on the **students** router and the
rulings that govern their boundary:

* **Zero new permission codes.** Every edge is gated by
  ``students.view``/``students.create``/``students.update`` and nothing
  else; there is no ``guardians.*`` family and §18.8 forbids one, so the
  identity seeder must not grow one either.
* Unlink is gated by ``students.update``, **not** a delete code (§18.9),
  and ``DELETE /students/{id}`` stays un-routed -> 405 (ADR-037 R-1).
* There is **no** ``DELETE /guardians/{id}`` (§18.10 item 2 — an unlinked
  guardian row is retained).
* ID-008A ownership probes: cross-tenant -> **403**, missing -> **404**.
* Schema boundary: ``school_id`` mirrors ``tenant_id``, ``version`` is
  never exposed (ADR-028 P4), ``extra="forbid"`` -> 422, and the
  relationship label travels as the PG name-token verbatim (R-8).
* §18.10 item 1: search may return several rows, ranks nothing, and no
  duplicate check ever refuses a registration.
* §18.6: no propagation to ``students.guardian_name``/``guardian_phone``
  in either direction, and siblings are derived per request.
* §18.7: nothing financial reaches the boundary on any of the 9 payloads.
"""

from __future__ import annotations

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

ADMIN_CODES = ("students.view", "students.create", "students.update")
VIEWER_CODES = ("students.view",)

GUARDIAN_TABLES = ("student_guardians", "guardians")

# §18.7 (OD-8 in terms) and §18.10 item 4 / §18.6, as field-name fragments.
# None of these may appear on any of the 9 payloads — "not even nullable
# 'for later'".
_FORBIDDEN_FIELD_FRAGMENTS = (
    "payer",
    "billing",
    "balance",
    "discount",
    "invoice",
    "is_primary",
    "emergency",
    "pick_up",
    "pickup",
    "custody",
    "family",
    "household",
    "sibling_count",
    "version",
    "tenant_id",
)

@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_guardians_api.db"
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
    # The legacy ORM ``students`` table lands without the additive columns;
    # apply the live migration shape exactly as test_students_api.py does
    # (ADR-037 §8 — R-5/R-2), because the guardian endpoints resolve the
    # student through the same greenfield repository.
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
    # Greenfield tables with no ORM model (ADR-033/034), created here the
    # way the certified stacks are. ``guardians``/``student_guardians`` come
    # from ACT-26's migration a7b8c9d0e1f2; ``uq_student_guardian_pair`` is
    # inlined in the table object so it reaches sqlite too (BCMP-006/007).
    from app.infrastructure.persistence.admission.admission_requests_table import (  # noqa: E501
        admission_requests_table,
    )
    from app.infrastructure.persistence.assessment.assessment_tables import (
        assessment_results_table,
    )
    from app.infrastructure.persistence.student.guardian_tables import (
        guardians_table,
        student_guardians_table,
    )

    admission_requests_table.create(engine)
    assessment_results_table.create(engine)
    guardians_table.create(engine)
    student_guardians_table.create(engine)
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
            "admission_requests",
            "assessment_results",
            *GUARDIAN_TABLES,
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


def _token(client, engine, email, *, tenant_id=SCHOOL_A, codes=ADMIN_CODES):
    _provision_user(
        engine, email, "password123",
        tenant_id=tenant_id, permission_codes=codes,
    )
    return _switch(
        client, _login(client, email, "password123"), tenant_id
    )


@pytest.fixture
def admin_ctx(client, test_engine):
    token = _token(client, test_engine, "gadmin@example.com")
    return client, token, test_engine


@pytest.fixture
def other_token(client, test_engine):
    """An admin of the *other* school — the ID-008A 403 probe."""
    return _token(
        client, test_engine, "gother@example.com", tenant_id=SCHOOL_B
    )


def _student(client, token, *, student_code="STU-0001", **overrides) -> dict:
    payload = {
        "student_code": student_code,
        "first_name": "Ada",
        "last_name": "Lovelace",
        "gender": "FEMALE",
        "guardian_name": "Mary (free text)",
        "guardian_phone": "0555-legacy",
    }
    payload.update(overrides)
    resp = client.post("/students", json=payload, headers=_auth(token))
    assert resp.status_code == 201, resp.text
    return resp.json()


def _guardian(client, token, *, full_name="George Byron", **overrides) -> dict:
    payload = {"full_name": full_name, "phone": "0555000111"}
    payload.update(overrides)
    resp = client.post("/guardians", json=payload, headers=_auth(token))
    assert resp.status_code == 201, resp.text
    return resp.json()


def _link(client, token, student, guardian, relationship="FATHER") -> dict:
    resp = client.post(
        f"/students/{student['id']}/guardians",
        json={"guardian_id": guardian["id"], "relationship": relationship},
        headers=_auth(token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _ids(rows: list[dict]) -> list[str]:
    return [row["id"] for row in rows]


def _seed_browse_corpus(client, token, size: int = 3) -> list[dict]:
    """``size`` guardians in tenant A — the browse paging corpus."""
    return [
        _guardian(client, token, full_name=f"Browse Guardian {index}")
        for index in range(size)
    ]


class TestAuthorization:
    """§18.9 — **zero new permission codes**. Every one of the 9 edges is
    gated by an existing ``students.*`` code."""

    def test_every_guardian_edge_requires_authentication(self, client) -> None:
        for method, path in (
            ("post", "/guardians"),
            ("get", "/guardians?q=x"),
            ("get", "/guardians/g-1"),
            ("put", "/guardians/g-1"),
            ("get", "/guardians/g-1/students"),
            ("get", "/students/s-1/guardians"),
            ("post", "/students/s-1/guardians"),
            ("delete", "/students/s-1/guardians/g-1"),
            ("get", "/students/s-1/siblings"),
        ):
            resp = getattr(client, method)(path)
            assert resp.status_code == 401, f"{method} {path}: {resp.text}"

    def test_register_requires_students_create(
        self, client, test_engine
    ) -> None:
        token = _token(
            client, test_engine, "gviewer1@example.com", codes=VIEWER_CODES
        )
        resp = client.post(
            "/guardians", json={"full_name": "X"}, headers=_auth(token)
        )
        assert resp.status_code == 403

    def test_reads_require_students_view(self, client, test_engine) -> None:
        token = _token(
            client, test_engine, "gnoview@example.com",
            codes=("attendance.view",),
        )
        for path in (
            "/guardians",
            "/guardians?q=x",
            "/guardians/g-1",
            "/guardians/g-1/students",
            "/students/s-1/guardians",
            "/students/s-1/siblings",
        ):
            resp = client.get(path, headers=_auth(token))
            assert resp.status_code == 403, f"{path}: {resp.text}"

    def test_update_guardian_requires_students_update(
        self, client, admin_ctx
    ) -> None:
        client, token, engine = admin_ctx
        guardian = _guardian(client, token)
        viewer = _token(
            client, engine, "gviewer2@example.com", codes=VIEWER_CODES
        )
        resp = client.put(
            f"/guardians/{guardian['id']}",
            json={"full_name": "Hijack"},
            headers=_auth(viewer),
        )
        assert resp.status_code == 403

    def test_link_and_unlink_require_students_update(
        self, client, admin_ctx
    ) -> None:
        """§18.9 — linking and unlinking are "an update to the student's
        guardian set, deliberately not a delete code"."""
        client, token, engine = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        viewer = _token(
            client, engine, "gviewer3@example.com", codes=VIEWER_CODES
        )
        link = client.post(
            f"/students/{student['id']}/guardians",
            json={"guardian_id": guardian["id"], "relationship": "FATHER"},
            headers=_auth(viewer),
        )
        assert link.status_code == 403
        unlink = client.delete(
            f"/students/{student['id']}/guardians/{guardian['id']}",
            headers=_auth(viewer),
        )
        assert unlink.status_code == 403

    def test_unlink_works_with_update_and_no_delete_code_exists(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        _link(client, token, student, guardian)
        # The admin holds view/create/update and no delete code at all.
        resp = client.delete(
            f"/students/{student['id']}/guardians/{guardian['id']}",
            headers=_auth(token),
        )
        assert resp.status_code == 204, resp.text

    def test_student_delete_is_still_not_routed(self, admin_ctx) -> None:
        """ADR-037 R-1 survives ACT-26: the guardian DELETE is the only new
        delete verb, and it removes a *link row*."""
        client, token, _ = admin_ctx
        student = _student(client, token)
        resp = client.delete(
            f"/students/{student['id']}", headers=_auth(token)
        )
        assert resp.status_code == 405

    def test_there_is_no_delete_on_a_guardian(self, admin_ctx) -> None:
        """§18.10 item 2 — guardian deletion is NOT_DECIDED, so the verb is
        not routed at all. An unlinked guardian row is retained."""
        client, token, _ = admin_ctx
        guardian = _guardian(client, token)
        resp = client.delete(
            f"/guardians/{guardian['id']}", headers=_auth(token)
        )
        assert resp.status_code == 405

    def test_the_openapi_surface_declares_no_guardians_permission(self) -> None:
        """§18.8 forbids a ``guardians.*`` permission family. The router
        module must reference none, so the identity seeder cannot grow one
        by following the routes."""
        from pathlib import Path

        import app.api.v1.students as students_module

        source = Path(students_module.__file__).read_text(encoding="utf-8")
        for forbidden in (
            '"guardians.view"',
            '"guardians.create"',
            '"guardians.update"',
            '"guardians.delete"',
            '"guardians.manage"',
            '"students.delete"',
        ):
            assert forbidden not in source, forbidden

    def test_the_identity_seeder_defines_no_guardian_code(self) -> None:
        from pathlib import Path

        seeder = (
            Path(__file__).resolve().parents[3]
            / "scripts"
            / "seed_identity_roles.py"
        )
        source = seeder.read_text(encoding="utf-8")
        assert "guardians." not in source
        assert "guardian" not in source.lower()


class TestRegisterAndUpdateGuardian:
    def test_register_returns_201_and_the_ratified_shape(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/guardians",
            json={
                "full_name": "George Byron",
                "full_name_ar": "جورج",
                "phone": "0555000111",
            },
            headers=_auth(token),
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["school_id"] == SCHOOL_A
        assert body["full_name"] == "George Byron"
        assert body["full_name_ar"] == "جورج"
        assert body["phone"] == "0555000111"
        assert set(body) == {
            "id",
            "school_id",
            "full_name",
            "full_name_ar",
            "phone",
            "created_at",
            "updated_at",
        }

    def test_a_name_is_the_only_required_field(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/guardians", json={"full_name": "Solo"}, headers=_auth(token)
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["full_name_ar"] is None
        assert resp.json()["phone"] is None

    def test_an_empty_name_is_422(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.post(
            "/guardians", json={"full_name": ""}, headers=_auth(token)
        )
        assert resp.status_code == 422

    def test_registering_the_same_person_twice_is_not_refused(
        self, admin_ctx
    ) -> None:
        """§18.5 — no unique constraint on ``guardians``; §18.10 item 1 —
        no matching rule, so the server never declares two rows one person.
        The second POST is a 201, not a 409."""
        client, token, _ = admin_ctx
        payload = {"full_name": "George Byron", "phone": "0555000111"}
        first = client.post("/guardians", json=payload, headers=_auth(token))
        second = client.post("/guardians", json=payload, headers=_auth(token))
        assert first.status_code == 201
        assert second.status_code == 201, second.text
        assert first.json()["id"] != second.json()["id"]

    def test_no_merge_endpoint_exists(self, admin_ctx) -> None:
        """§18.10 item 1 — "no ``MergeGuardians`` command"."""
        client, token, _ = admin_ctx
        a = _guardian(client, token, full_name="Dup One")
        b = _guardian(client, token, full_name="Dup Two")
        for path in (
            "/guardians/merge",
            f"/guardians/{a['id']}/merge",
            f"/guardians/{a['id']}/merge/{b['id']}",
        ):
            resp = client.post(path, json={}, headers=_auth(token))
            assert resp.status_code in (404, 405), f"{path}: {resp.text}"

    def test_update_changes_only_what_is_sent(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        guardian = _guardian(client, token, full_name="George Byron")
        resp = client.put(
            f"/guardians/{guardian['id']}",
            json={"full_name": "George Gordon Byron"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["full_name"] == "George Gordon Byron"
        assert resp.json()["phone"] == "0555000111"

    def test_update_of_a_missing_guardian_is_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        resp = client.put(
            "/guardians/does-not-exist",
            json={"full_name": "X"},
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_there_is_no_status_edge_on_a_guardian(self, admin_ctx) -> None:
        """§18.5 — a guardian has no lifecycle: no ``status``, no
        ``is_active``, so no activate/deactivate edge and no such field on
        the update payload (422 via ``extra="forbid"``)."""
        client, token, _ = admin_ctx
        guardian = _guardian(client, token)
        rejected = client.put(
            f"/guardians/{guardian['id']}",
            json={"status": "INACTIVE"},
            headers=_auth(token),
        )
        assert rejected.status_code == 422
        for path in (
            f"/guardians/{guardian['id']}/deactivate",
            f"/guardians/{guardian['id']}/activate",
        ):
            resp = client.put(path, json={}, headers=_auth(token))
            assert resp.status_code in (404, 405), f"{path}: {resp.text}"


class TestNoPropagationToTheFreeTextColumns:
    """§18.6 — "no code may synchronise the two in either direction:
    neither a trigger, nor a mapper side effect, nor a backfill"."""

    def test_registering_and_linking_leaves_the_student_untouched(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        _link(client, token, student, guardian)
        after = client.get(
            f"/students/{student['id']}", headers=_auth(token)
        ).json()
        assert after["guardian_name"] == "Mary (free text)"
        assert after["guardian_phone"] == "0555-legacy"

    def test_updating_the_guardian_leaves_the_student_untouched(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        _link(client, token, student, guardian)
        client.put(
            f"/guardians/{guardian['id']}",
            json={"full_name": "Renamed Entirely", "phone": "0777999"},
            headers=_auth(token),
        )
        after = client.get(
            f"/students/{student['id']}", headers=_auth(token)
        ).json()
        assert after["guardian_name"] == "Mary (free text)"
        assert after["guardian_phone"] == "0555-legacy"

    def test_editing_the_student_free_text_creates_no_guardian(
        self, admin_ctx
    ) -> None:
        """The other direction: writing ``guardian_name`` on the student
        does not register a guardian and does not link anything."""
        client, token, _ = admin_ctx
        student = _student(client, token)
        client.put(
            f"/students/{student['id']}",
            json={"guardian_name": "Brand New Name",
                  "guardian_phone": "0666"},
            headers=_auth(token),
        )
        found = client.get(
            "/guardians?q=Brand", headers=_auth(token)
        ).json()
        assert found == []
        links = client.get(
            f"/students/{student['id']}/guardians", headers=_auth(token)
        ).json()
        assert links == []

    def test_the_legacy_columns_remain_writable(self, admin_ctx) -> None:
        """§18.6 keeps the free-text columns; they are not deprecated by
        this act and no endpoint refuses them."""
        client, token, _ = admin_ctx
        student = _student(client, token, guardian_name="Original")
        assert student["guardian_name"] == "Original"
        resp = client.put(
            f"/students/{student['id']}",
            json={"guardian_name": "Still Editable"},
            headers=_auth(token),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["guardian_name"] == "Still Editable"


class TestSearchAndReuse:
    def test_search_may_return_several_rows_and_ranks_nothing(
        self, admin_ctx
    ) -> None:
        """§18.10 item 1 — "this read may legitimately return several
        rows". No ranking key travels in the payload; the operator picks."""
        client, token, _ = admin_ctx
        _guardian(client, token, full_name="George Byron")
        _guardian(client, token, full_name="George Byron")
        _guardian(client, token, full_name="Anne Milbanke")
        rows = client.get(
            "/guardians?q=George", headers=_auth(token)
        ).json()
        assert len(rows) == 2
        assert {r["full_name"] for r in rows} == {"George Byron"}
        for row in rows:
            assert "score" not in row
            assert "match" not in row
            assert "is_primary" not in row

    def test_search_matches_the_arabic_name_and_the_phone(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        _guardian(
            client, token, full_name="George Byron",
            full_name_ar="جورج", phone="0777123456",
        )
        assert len(
            client.get("/guardians?q=جورج", headers=_auth(token)).json()
        ) == 1
        assert len(
            client.get("/guardians?q=0777", headers=_auth(token)).json()
        ) == 1

    def test_search_does_not_normalise_the_phone(self, admin_ctx) -> None:
        """§18.10 item 1 — "no normalisation, no fuzzy match". Two notations
        of one real number are two different strings to this read."""
        client, token, _ = admin_ctx
        _guardian(client, token, full_name="Local", phone="0555000111")
        _guardian(
            client, token, full_name="International", phone="+213555000111"
        )
        local = client.get(
            "/guardians?q=0555000111", headers=_auth(token)
        ).json()
        assert [r["full_name"] for r in local] == ["Local"]
        shared = client.get(
            "/guardians?q=555000111", headers=_auth(token)
        ).json()
        assert len(shared) == 2

    def test_an_empty_q_is_422(self, admin_ctx) -> None:
        """Students convention (``GET /students``): an explicit empty ``q``
        is rejected by ``min_length=1``. Omitting ``q`` is the browse read
        (``TestBrowseGuardians``), never an implicit empty search."""
        client, token, _ = admin_ctx
        _guardian(client, token, full_name="George Byron")
        assert client.get(
            "/guardians?q=", headers=_auth(token)
        ).status_code == 422

    def test_search_is_tenant_scoped(
        self, admin_ctx, other_token
    ) -> None:
        client, token, _ = admin_ctx
        _guardian(client, token, full_name="George Byron")
        mine = client.get("/guardians?q=George", headers=_auth(token)).json()
        theirs = client.get(
            "/guardians?q=George", headers=_auth(other_token)
        ).json()
        assert len(mine) == 1
        assert theirs == []

    def test_the_limit_is_bounded(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        for _ in range(3):
            _guardian(client, token, full_name="George Byron")
        capped = client.get(
            "/guardians?q=George&limit=2", headers=_auth(token)
        ).json()
        assert len(capped) == 2
        assert client.get(
            "/guardians?q=George&limit=0", headers=_auth(token)
        ).status_code == 422
        assert client.get(
            "/guardians?q=George&limit=101", headers=_auth(token)
        ).status_code == 422

    def test_search_without_limit_defaults_to_fifty(self, admin_ctx) -> None:
        """The historical search default is 50 (``SearchGuardiansQuery`` /
        repository ``search(limit=50)``) — proven by overflowing the browse
        default: 51 matching guardians, a page of 50 with ``limit`` omitted."""
        client, token, _ = admin_ctx
        for _ in range(51):
            _guardian(client, token, full_name="George Byron")
        rows = client.get(
            "/guardians?q=George", headers=_auth(token)
        ).json()
        assert len(rows) == 50

    def test_search_with_an_explicit_limit_overrides_the_default(
        self, admin_ctx
    ) -> None:
        """``?q=…&limit=10`` returns exactly 10 — the explicit value wins
        over the 50-row search default."""
        client, token, _ = admin_ctx
        for _ in range(12):
            _guardian(client, token, full_name="George Byron")
        rows = client.get(
            "/guardians?q=George&limit=10", headers=_auth(token)
        ).json()
        assert len(rows) == 10


class TestBrowseGuardians:
    """GET /guardians without ``q`` — the browse read through
    ``GuardianRepository.list_by_tenant``, mirroring ``GET /students``
    (ADR-043 pilot pagination: newest first, SQL ``LIMIT``/``OFFSET``,
    route default page 20, flat list — no metadata wrapper, no counts)."""

    def test_list_without_q_returns_the_tenants_guardians(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        first = _guardian(client, token, full_name="Ada")
        second = _guardian(client, token, full_name="Grace")
        resp = client.get("/guardians", headers=_auth(token))
        assert resp.status_code == 200, resp.text
        rows = resp.json()
        assert len(rows) == 2
        # created_at desc — the later-created guardian comes first.
        assert _ids(rows) == [second["id"], first["id"]]
        assert set(rows[0]) == {
            "id",
            "school_id",
            "full_name",
            "full_name_ar",
            "phone",
            "created_at",
            "updated_at",
        }
        assert all(row["school_id"] == SCHOOL_A for row in rows)
        assert all("version" not in row for row in rows)
        assert all("tenant_id" not in row for row in rows)
        for row in rows:
            for fragment in _FORBIDDEN_FIELD_FRAGMENTS:
                assert fragment not in row

    def test_list_default_page_is_the_platform_twenty(
        self, admin_ctx
    ) -> None:
        """The route default follows the Students platform convention
        (limit=20) — proven by overflowing it: 21 guardians, page of 20."""
        client, token, _ = admin_ctx
        _seed_browse_corpus(client, token, size=21)
        resp = client.get("/guardians", headers=_auth(token))
        assert resp.status_code == 200, resp.text
        rows = resp.json()
        assert len(rows) == 20
        full = _ids(
            client.get(
                "/guardians", params={"limit": 100}, headers=_auth(token)
            ).json()
        )
        assert len(full) == 21
        assert _ids(rows) == full[:20]

    def test_list_honours_limit(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _seed_browse_corpus(client, token)
        full = _ids(
            client.get(
                "/guardians", params={"limit": 100}, headers=_auth(token)
            ).json()
        )
        assert len(full) == 3
        assert _ids(
            client.get(
                "/guardians", params={"limit": 2}, headers=_auth(token)
            ).json()
        ) == full[:2]
        assert _ids(
            client.get(
                "/guardians", params={"limit": 1}, headers=_auth(token)
            ).json()
        ) == full[:1]

    def test_list_with_an_explicit_limit_of_ten(self, admin_ctx) -> None:
        """``?limit=10`` returns exactly 10 rows — the explicit value wins
        over the 20-row browse default."""
        client, token, _ = admin_ctx
        _seed_browse_corpus(client, token, size=12)
        assert len(
            client.get(
                "/guardians", params={"limit": 10}, headers=_auth(token)
            ).json()
        ) == 10

    def test_list_honours_offset_and_pages_partition(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        _seed_browse_corpus(client, token)
        full = _ids(
            client.get(
                "/guardians", params={"limit": 100}, headers=_auth(token)
            ).json()
        )
        assert _ids(
            client.get(
                "/guardians", params={"offset": 2}, headers=_auth(token)
            ).json()
        ) == full[2:]
        assert _ids(
            client.get(
                "/guardians",
                params={"limit": 1, "offset": 1},
                headers=_auth(token),
            ).json()
        ) == full[1:2]
        # The pages partition the ordered list — no row repeated, none lost.
        paged = [
            row
            for page in range(3)
            for row in _ids(
                client.get(
                    "/guardians",
                    params={"limit": 1, "offset": page},
                    headers=_auth(token),
                ).json()
            )
        ]
        assert paged == full

    def test_list_is_tenant_scoped(self, admin_ctx, other_token) -> None:
        client, token, _ = admin_ctx
        _seed_browse_corpus(client, token)
        mine = client.get("/guardians", headers=_auth(token)).json()
        assert len(mine) == 3
        theirs = client.get(
            "/guardians", headers=_auth(other_token)
        ).json()
        assert theirs == []

    def test_list_validation_bounds(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        _guardian(client, token, full_name="George Byron")
        for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
            resp = client.get(
                "/guardians", params=params, headers=_auth(token)
            )
            assert resp.status_code == 422, f"{params}: {resp.text}"

    def test_list_and_search_dispatch_on_the_same_endpoint(
        self, admin_ctx
    ) -> None:
        """Over the same corpus the browse returns everyone and the search
        only the name matches — ``q`` keeps its semantics beside the list."""
        client, token, _ = admin_ctx
        _seed_browse_corpus(client, token)
        rows = client.get("/guardians", headers=_auth(token)).json()
        assert len(rows) == 3
        matched = client.get(
            "/guardians?q=Browse%20Guardian%201", headers=_auth(token)
        ).json()
        assert [row["full_name"] for row in matched] == [
            "Browse Guardian 1"
        ]


class TestLinkAndUnlink:
    def test_link_returns_201_and_composes_the_guardian(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        body = _link(client, token, student, guardian)
        assert body["school_id"] == SCHOOL_A
        assert body["student_id"] == student["id"]
        assert body["guardian_id"] == guardian["id"]
        assert body["relationship"] == "FATHER"
        assert body["guardian"]["full_name"] == "George Byron"
        assert body["created_by"]
        assert set(body) == {
            "id",
            "school_id",
            "student_id",
            "guardian_id",
            "relationship",
            "guardian",
            "created_by",
            "created_at",
            "updated_at",
        }

    def test_the_same_pair_with_the_same_relationship_is_409(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        _link(client, token, student, guardian, "FATHER")
        resp = client.post(
            f"/students/{student['id']}/guardians",
            json={"guardian_id": guardian["id"], "relationship": "FATHER"},
            headers=_auth(token),
        )
        assert resp.status_code == 409, resp.text

    def test_the_same_pair_with_a_different_relationship_corrects_in_place(
        self, admin_ctx
    ) -> None:
        """§18.5 — "a mis-entered ``relationship`` is corrected by UPDATE".
        The id is the same and there is still exactly one link."""
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        first = _link(client, token, student, guardian, "FATHER")
        corrected = client.post(
            f"/students/{student['id']}/guardians",
            json={"guardian_id": guardian["id"], "relationship": "MOTHER"},
            headers=_auth(token),
        )
        assert corrected.status_code == 201, corrected.text
        assert corrected.json()["id"] == first["id"]
        assert corrected.json()["relationship"] == "MOTHER"
        listed = client.get(
            f"/students/{student['id']}/guardians", headers=_auth(token)
        ).json()
        assert len(listed) == 1

    def test_two_guardians_for_one_student_and_one_for_many(
        self, admin_ctx
    ) -> None:
        """§18.2 ruling 2, both cardinalities on one surface."""
        client, token, _ = admin_ctx
        ada = _student(client, token, student_code="STU-0001")
        allegra = _student(client, token, student_code="STU-0002")
        father = _guardian(client, token, full_name="George Byron")
        mother = _guardian(client, token, full_name="Anne Milbanke")
        _link(client, token, ada, father, "FATHER")
        _link(client, token, ada, mother, "MOTHER")
        _link(client, token, allegra, father, "FATHER")
        ada_guardians = client.get(
            f"/students/{ada['id']}/guardians", headers=_auth(token)
        ).json()
        assert len(ada_guardians) == 2
        father_students = client.get(
            f"/guardians/{father['id']}/students", headers=_auth(token)
        ).json()
        assert {r["student_id"] for r in father_students} == {
            ada["id"], allegra["id"]
        }

    def test_a_student_may_have_no_guardian(self, admin_ctx) -> None:
        """§18.10 item 3 — the link is optional; nothing makes one
        mandatory, not even for a minor."""
        client, token, _ = admin_ctx
        student = _student(client, token, birth_date="2020-01-01")
        resp = client.get(
            f"/students/{student['id']}/guardians", headers=_auth(token)
        )
        assert resp.status_code == 200
        assert resp.json() == []

    def test_linking_a_missing_guardian_is_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        resp = client.post(
            f"/students/{student['id']}/guardians",
            json={"guardian_id": "nope", "relationship": "FATHER"},
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_linking_onto_a_missing_student_is_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        guardian = _guardian(client, token)
        resp = client.post(
            "/students/nope/guardians",
            json={"guardian_id": guardian["id"], "relationship": "FATHER"},
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_unlink_returns_204_and_keeps_the_guardian(
        self, admin_ctx
    ) -> None:
        """§18.10 item 2 — "an unlinked guardian row is retained"."""
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        _link(client, token, student, guardian)
        resp = client.delete(
            f"/students/{student['id']}/guardians/{guardian['id']}",
            headers=_auth(token),
        )
        assert resp.status_code == 204, resp.text
        assert resp.content == b""
        assert client.get(
            f"/guardians/{guardian['id']}", headers=_auth(token)
        ).status_code == 200
        assert client.get(
            f"/students/{student['id']}", headers=_auth(token)
        ).status_code == 200
        assert client.get(
            f"/students/{student['id']}/guardians", headers=_auth(token)
        ).json() == []

    def test_unlinking_a_pair_that_is_not_linked_is_404(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        resp = client.delete(
            f"/students/{student['id']}/guardians/{guardian['id']}",
            headers=_auth(token),
        )
        assert resp.status_code == 404

    def test_unlinking_one_guardian_leaves_the_other(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        father = _guardian(client, token, full_name="George Byron")
        mother = _guardian(client, token, full_name="Anne Milbanke")
        _link(client, token, student, father, "FATHER")
        _link(client, token, student, mother, "MOTHER")
        client.delete(
            f"/students/{student['id']}/guardians/{father['id']}",
            headers=_auth(token),
        )
        remaining = client.get(
            f"/students/{student['id']}/guardians", headers=_auth(token)
        ).json()
        assert [r["guardian_id"] for r in remaining] == [mother["id"]]


class TestSiblingsEndpoint:
    def test_students_sharing_a_guardian_are_siblings(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        ada = _student(client, token, student_code="STU-0001")
        allegra = _student(client, token, student_code="STU-0002")
        guardian = _guardian(client, token)
        _link(client, token, ada, guardian)
        _link(client, token, allegra, guardian)
        resp = client.get(
            f"/students/{ada['id']}/siblings", headers=_auth(token)
        )
        assert resp.status_code == 200, resp.text
        assert [s["id"] for s in resp.json()] == [allegra["id"]]

    def test_the_answer_is_an_ordinary_student_payload(
        self, admin_ctx
    ) -> None:
        """§18.6 — "no ``Sibling`` entity". A sibling is a student, and the
        boundary says so: the row is a ``StudentResponse``."""
        client, token, _ = admin_ctx
        ada = _student(client, token, student_code="STU-0001")
        allegra = _student(client, token, student_code="STU-0002")
        guardian = _guardian(client, token)
        _link(client, token, ada, guardian)
        _link(client, token, allegra, guardian)
        sibling = client.get(
            f"/students/{ada['id']}/siblings", headers=_auth(token)
        ).json()[0]
        direct = client.get(
            f"/students/{allegra['id']}", headers=_auth(token)
        ).json()
        assert sibling == direct

    def test_no_shared_guardian_means_no_siblings(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        ada = _student(client, token, student_code="STU-0001")
        stranger = _student(client, token, student_code="STU-0002")
        _link(client, token, ada, _guardian(client, token, full_name="A"))
        _link(
            client, token, stranger,
            _guardian(client, token, full_name="B"), "MOTHER",
        )
        assert client.get(
            f"/students/{ada['id']}/siblings", headers=_auth(token)
        ).json() == []

    def test_the_derivation_is_recomputed_per_request(self, admin_ctx) -> None:
        """§18.6 — "no stored count, no cached sibling list". A new link
        changes the next response with no invalidation step, and an unlink
        changes it back."""
        client, token, _ = admin_ctx
        ada = _student(client, token, student_code="STU-0001")
        allegra = _student(client, token, student_code="STU-0002")
        third = _student(client, token, student_code="STU-0003")
        guardian = _guardian(client, token)
        _link(client, token, ada, guardian)
        _link(client, token, allegra, guardian)
        path = f"/students/{ada['id']}/siblings"
        assert len(client.get(path, headers=_auth(token)).json()) == 1
        _link(client, token, third, guardian)
        assert len(client.get(path, headers=_auth(token)).json()) == 2
        client.delete(
            f"/students/{third['id']}/guardians/{guardian['id']}",
            headers=_auth(token),
        )
        assert len(client.get(path, headers=_auth(token)).json()) == 1

    def test_a_sibling_row_carries_nothing_financial(self, admin_ctx) -> None:
        """§18.7 — OD-8 in terms. The structural answer stops at structure:
        no payer, no family invoice, no discount, no count."""
        client, token, _ = admin_ctx
        ada = _student(client, token, student_code="STU-0001")
        allegra = _student(client, token, student_code="STU-0002")
        guardian = _guardian(client, token)
        _link(client, token, ada, guardian)
        _link(client, token, allegra, guardian)
        row = client.get(
            f"/students/{ada['id']}/siblings", headers=_auth(token)
        ).json()[0]
        for forbidden in _FORBIDDEN_FIELD_FRAGMENTS:
            assert not any(forbidden in key for key in row), forbidden

    def test_siblings_never_cross_a_tenant(
        self, admin_ctx, other_token
    ) -> None:
        client, token, _ = admin_ctx
        ada = _student(client, token, student_code="STU-0001")
        elsewhere = _student(client, other_token, student_code="STU-0002")
        # Each school registers its own guardian; the link table is scoped,
        # so no shared guardian can exist across the two.
        _link(client, token, ada, _guardian(client, token))
        _link(
            client, other_token, elsewhere,
            _guardian(client, other_token), "MOTHER",
        )
        assert client.get(
            f"/students/{ada['id']}/siblings", headers=_auth(token)
        ).json() == []

    def test_a_missing_student_is_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        assert client.get(
            "/students/nope/siblings", headers=_auth(token)
        ).status_code == 404


class TestTenantIsolation:
    """ID-008A — cross-tenant is **403** (never 404, never data); a missing
    id stays **404**. §18.9: cross-tenant links are impossible by
    construction."""

    def test_cross_tenant_get_guardian_is_403(
        self, admin_ctx, other_token
    ) -> None:
        client, token, _ = admin_ctx
        guardian = _guardian(client, token)
        resp = client.get(
            f"/guardians/{guardian['id']}", headers=_auth(other_token)
        )
        assert resp.status_code == 403

    def test_cross_tenant_update_guardian_is_403(
        self, admin_ctx, other_token
    ) -> None:
        client, token, _ = admin_ctx
        guardian = _guardian(client, token)
        resp = client.put(
            f"/guardians/{guardian['id']}",
            json={"full_name": "Hijack"},
            headers=_auth(other_token),
        )
        assert resp.status_code == 403
        assert client.get(
            f"/guardians/{guardian['id']}", headers=_auth(token)
        ).json()["full_name"] == "George Byron"

    def test_cross_tenant_list_guardian_students_is_403(
        self, admin_ctx, other_token
    ) -> None:
        client, token, _ = admin_ctx
        guardian = _guardian(client, token)
        resp = client.get(
            f"/guardians/{guardian['id']}/students",
            headers=_auth(other_token),
        )
        assert resp.status_code == 403

    def test_cross_tenant_student_edges_are_403(
        self, admin_ctx, other_token
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        for method, path in (
            ("get", f"/students/{student['id']}/guardians"),
            ("get", f"/students/{student['id']}/siblings"),
        ):
            resp = getattr(client, method)(path, headers=_auth(other_token))
            assert resp.status_code == 403, f"{path}: {resp.text}"

    def test_a_cross_tenant_link_cannot_be_created(
        self, admin_ctx, other_token
    ) -> None:
        """§18.9 — both sides are resolved through tenant-scoped
        repositories, so a caller holding a valid foreign id gets nothing:
        403 on the student they do not own, 404 on the guardian they do
        not."""
        client, token, _ = admin_ctx
        mine = _student(client, token)
        my_guardian = _guardian(client, token)
        theirs = _student(client, other_token, student_code="STU-0009")

        blocked = client.post(
            f"/students/{mine['id']}/guardians",
            json={"guardian_id": my_guardian["id"],
                  "relationship": "FATHER"},
            headers=_auth(other_token),
        )
        assert blocked.status_code == 403

        stolen = client.post(
            f"/students/{theirs['id']}/guardians",
            json={"guardian_id": my_guardian["id"],
                  "relationship": "FATHER"},
            headers=_auth(token),
        )
        assert stolen.status_code == 403

    def test_a_foreign_guardian_id_is_404_not_a_link(
        self, admin_ctx, other_token
    ) -> None:
        """A guardian belonging to school B is, to school A, simply not
        found — the same answer a fabricated id gets (parity), and the link
        is not created."""
        client, token, _ = admin_ctx
        mine = _student(client, token)
        foreign_guardian = _guardian(client, other_token)
        resp = client.post(
            f"/students/{mine['id']}/guardians",
            json={"guardian_id": foreign_guardian["id"],
                  "relationship": "FATHER"},
            headers=_auth(token),
        )
        assert resp.status_code == 404
        assert client.get(
            f"/students/{mine['id']}/guardians", headers=_auth(token)
        ).json() == []

    def test_cross_tenant_unlink_is_403_and_the_link_survives(
        self, admin_ctx, other_token
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        _link(client, token, student, guardian)
        resp = client.delete(
            f"/students/{student['id']}/guardians/{guardian['id']}",
            headers=_auth(other_token),
        )
        assert resp.status_code == 403
        assert len(client.get(
            f"/students/{student['id']}/guardians", headers=_auth(token)
        ).json()) == 1

    def test_missing_ids_stay_404(self, admin_ctx) -> None:
        client, token, _ = admin_ctx
        for path in (
            "/guardians/nope",
            "/guardians/nope/students",
            "/students/nope/guardians",
            "/students/nope/siblings",
        ):
            resp = client.get(path, headers=_auth(token))
            assert resp.status_code == 404, f"{path}: {resp.text}"


class TestSchemaBoundary:
    def test_school_id_mirrors_the_tenant_and_no_tenant_id_leaks(
        self, admin_ctx
    ) -> None:
        """ADR-027 — zero translation: the response carries ``school_id``
        and the ambient tenant is never echoed back under its own name."""
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        link = _link(client, token, student, guardian)
        for body in (guardian, link, link["guardian"]):
            assert body["school_id"] == SCHOOL_A
            assert "tenant_id" not in body

    def test_version_is_never_exposed(self, admin_ctx) -> None:
        """ADR-028 P4 / §18.9 — the ConcurrencyToken stays server-side on
        both new tables."""
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        link = _link(client, token, student, guardian)
        updated = client.put(
            f"/guardians/{guardian['id']}",
            json={"full_name": "Renamed"},
            headers=_auth(token),
        ).json()
        listed = client.get(
            f"/students/{student['id']}/guardians", headers=_auth(token)
        ).json()
        for body in (guardian, link, link["guardian"], updated, *listed):
            assert "version" not in body

    def test_the_tenant_is_never_accepted_from_the_client(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        for path, payload in (
            ("/guardians", {"full_name": "X", "tenant_id": SCHOOL_B}),
            ("/guardians", {"full_name": "X", "school_id": SCHOOL_B}),
            (
                f"/students/{student['id']}/guardians",
                {"guardian_id": guardian["id"], "relationship": "FATHER",
                 "tenant_id": SCHOOL_B},
            ),
        ):
            resp = client.post(path, json=payload, headers=_auth(token))
            assert resp.status_code == 422, f"{path}: {resp.text}"

    def test_unratified_fields_are_422(self, admin_ctx) -> None:
        """``extra="forbid"`` on every payload. Each rejected key below is a
        field a primary source explicitly withholds: ``email`` (R-9),
        ``national_id``/``occupation``/``address``/``notes`` (§18.5 "and
        nothing else"), ``is_payer`` (§18.7 — OD-8), ``is_primary`` /
        ``can_pick_up`` (§18.10 item 4), ``family_id`` (§18.6)."""
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        for extra in (
            "email",
            "address",
            "national_id",
            "occupation",
            "notes",
            "status",
            "is_active",
            "is_payer",
            "payer_type",
            "billing_account_id",
            "balance",
            "discount_percent",
            "family_id",
            "household_id",
        ):
            resp = client.post(
                "/guardians",
                json={"full_name": "X", extra: "v"},
                headers=_auth(token),
            )
            assert resp.status_code == 422, f"guardian {extra}: {resp.text}"

        for extra in (
            "is_primary",
            "is_emergency_contact",
            "can_pick_up",
            "custody_status",
            "priority",
            "rank",
            "is_payer",
        ):
            resp = client.post(
                f"/students/{student['id']}/guardians",
                json={"guardian_id": guardian["id"],
                      "relationship": "FATHER", extra: "v"},
                headers=_auth(token),
            )
            assert resp.status_code == 422, f"link {extra}: {resp.text}"

    def test_no_response_payload_carries_a_withheld_field(
        self, admin_ctx
    ) -> None:
        client, token, _ = admin_ctx
        student = _student(client, token)
        guardian = _guardian(client, token)
        link = _link(client, token, student, guardian)
        bodies = [
            guardian,
            link,
            link["guardian"],
            *client.get(
                f"/students/{student['id']}/guardians", headers=_auth(token)
            ).json(),
            *client.get(
                f"/guardians/{guardian['id']}/students", headers=_auth(token)
            ).json(),
            *client.get("/guardians?q=George", headers=_auth(token)).json(),
        ]
        for body in bodies:
            for forbidden in _FORBIDDEN_FIELD_FRAGMENTS:
                assert not any(forbidden in key for key in body), (
                    forbidden, sorted(body)
                )
        assert "email" not in guardian

    def test_the_relationship_travels_as_the_pg_name_token(
        self, admin_ctx
    ) -> None:
        """R-8 — name-tokens verbatim, and exactly the three §18.5 labels.
        No label is a rank (§18.10 item 4)."""
        client, token, _ = admin_ctx
        student = _student(client, token)
        for index, label in enumerate(("FATHER", "MOTHER", "OTHER")):
            guardian = _guardian(client, token, full_name=f"G{index}")
            body = _link(client, token, student, guardian, label)
            assert body["relationship"] == label

        rejected = client.post(
            f"/students/{student['id']}/guardians",
            json={"guardian_id": _guardian(client, token,
                                           full_name="G9")["id"],
                  "relationship": "GUARDIAN"},
            headers=_auth(token),
        )
        assert rejected.status_code == 422

        schema = client.get("/openapi.json").json()
        labels = schema["components"]["schemas"]["GuardianRelationship"]["enum"]
        assert labels == ["FATHER", "MOTHER", "OTHER"]

    def test_the_field_widths_mirror_the_ratified_columns(
        self, admin_ctx
    ) -> None:
        """§18.5 — ``full_name`` 150 (the width of
        ``students.guardian_name``), ``full_name_ar`` 150, ``phone`` 30."""
        client, token, _ = admin_ctx
        assert client.post(
            "/guardians", json={"full_name": "N" * 150},
            headers=_auth(token),
        ).status_code == 201
        assert client.post(
            "/guardians", json={"full_name": "N" * 151},
            headers=_auth(token),
        ).status_code == 422
        assert client.post(
            "/guardians",
            json={"full_name": "Ok", "full_name_ar": "ن" * 151},
            headers=_auth(token),
        ).status_code == 422
        assert client.post(
            "/guardians", json={"full_name": "Ok", "phone": "0" * 31},
            headers=_auth(token),
        ).status_code == 422

    def test_the_nine_endpoints_are_on_the_live_surface(self) -> None:
        """§18.9's released surface, read off the app itself — 8 paths
        carrying 9 methods, and no guardian delete path."""
        from app.main import app as live_app

        schema = TestClient(live_app).get("/openapi.json").json()
        paths = schema["paths"]
        assert set(paths["/guardians"]) == {"post", "get"}
        assert set(paths["/guardians/{guardian_id}"]) == {"get", "put"}
        assert set(paths["/guardians/{guardian_id}/students"]) == {"get"}
        assert set(paths["/students/{student_id}/guardians"]) == {
            "get", "post"
        }
        assert set(
            paths["/students/{student_id}/guardians/{guardian_id}"]
        ) == {"delete"}
        assert set(paths["/students/{student_id}/siblings"]) == {"get"}
        assert "delete" not in paths["/guardians/{guardian_id}"]
        assert "/students/{student_id}" in paths
        assert "delete" not in paths["/students/{student_id}"]
        for absent in (
            "/guardians/merge",
            "/families",
            "/households",
            "/siblings",
        ):
            assert absent not in paths, absent
