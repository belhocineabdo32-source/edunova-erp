"""ADR-044 Phase 2 — Books Configuration API end-to-end tests.

Covers: authorization gates (books.view read-only; books.manage for every
write — Q-B8 per the Implementation Authorization Act), source-book CRUD +
activate/deactivate, product create/versions/retire with effective dating
(TD §C) and §K.7 code uniqueness, package create/versions/retire with
same-Level composition (TD §E), validation 422 matrix (TD §I), duplicate
409, scope filter + source_title (TD §I), and tenant isolation / IDOR probes.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import get_db
from app.domains.program.entities.books import _today
from app.main import app
from tests.api.business.test_groups_api import (
    _login,
    _provision_user,
    _switch,
)

SCHOOL_A = "tenant-a"
SCHOOL_B = "tenant-b"

BOOKS_VIEW = ("books.view",)
BOOKS_MANAGE = ("books.view", "books.manage")

# The domain validates effective dates against its own clock (_today(),
# local date). Deriving TODAY from UTC instead makes the suite fail between
# local midnight and UTC midnight.
TODAY = _today().isoformat()
TOMORROW = (_today() + timedelta(days=1)).isoformat()


@pytest.fixture(scope="session")
def test_engine(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_books_api.db"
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


def _seed_chain(engine, tenant_id: str, level_code: str = "L1",
                level_id: str | None = None) -> str:
    """Idempotently seed School → default Program → default Curriculum, then
    add a Level (the books reference validator checks Level exists in-tenant).
    Safe to call repeatedly for the same tenant (multiple levels)."""
    from app.models.curriculum import Curriculum
    from app.models.level import Level
    from app.models.program import Program
    from app.models.school import School

    suffix = "a" if tenant_id == SCHOOL_A else "b"
    lid = level_id or f"level-{suffix}"
    session = Session(engine)
    try:
        if session.get(School, f"sch-{suffix}") is None:
            session.add(
                School(id=f"sch-{suffix}", name=f"School {suffix.upper()}",
                       code=f"SCH-{suffix.upper()}")
            )
        if session.get(Program, f"prog-{suffix}") is None:
            session.add(
                Program(
                    id=f"prog-{suffix}", school_id=f"sch-{suffix}",
                    tenant_id=tenant_id, version=1,
                    code=f"P-{suffix.upper()}", name="Prog",
                )
            )
        if session.get(Curriculum, f"cur-{suffix}") is None:
            session.add(
                Curriculum(
                    id=f"cur-{suffix}", school_id=f"sch-{suffix}",
                    program_id=f"prog-{suffix}", tenant_id=tenant_id,
                    version=1, code=f"C-{suffix.upper()}", name="Curr",
                )
            )
        if session.get(Level, lid) is None:
            session.add(
                Level(
                    id=lid, school_id=f"sch-{suffix}",
                    curriculum_id=f"cur-{suffix}", tenant_id=tenant_id,
                    version=1, code=level_code, name="Level",
                )
            )
        session.commit()
    finally:
        session.close()
    return lid


@pytest.fixture
def admin_a(client, test_engine):
    _provision_user(
        test_engine, "admin@a.example", "password1",
        tenant_id=SCHOOL_A, permission_codes=BOOKS_MANAGE,
    )
    token = _switch(
        client, _login(client, "admin@a.example", "password1"), SCHOOL_A,
    )
    return token


@pytest.fixture
def level_a(test_engine):
    return _seed_chain(test_engine, SCHOOL_A)


@pytest.fixture
def source_book(client, admin_a, level_a):
    r = client.post(
        "/book-source-books",
        json={"title": "MAS Level 1", "publisher_ref": "MAS"},
        headers=_auth(admin_a),
    )
    assert r.status_code == 201, r.text
    return r.json()


def _product_payload(level_id: str, source_book_id: str, code: str,
                     effective_from: str = TODAY, name: str = "Alpha") -> dict:
    return {
        "level_id": level_id, "source_book_id": source_book_id,
        "name": name, "code": code, "display_order": 1,
        "effective_from": effective_from,
    }


class TestSourceBooksAuthorization:
    def test_requires_authentication(self, client):
        assert client.get("/book-source-books").status_code == 401
        assert client.post("/book-source-books", json={"title": "T"}).status_code == 401

    def test_read_requires_view(self, client, test_engine, level_a):
        _provision_user(
            test_engine, "none@a.example", "password1",
            tenant_id=SCHOOL_A, permission_codes=(),
        )
        token = _switch(
            client, _login(client, "none@a.example", "password1"), SCHOOL_A,
        )
        assert client.get("/book-source-books", headers=_auth(token)).status_code == 403

    def test_write_requires_manage_not_just_view(self, client, test_engine, level_a):
        _provision_user(
            test_engine, "viewer@a.example", "password1",
            tenant_id=SCHOOL_A, permission_codes=BOOKS_VIEW,
        )
        token = _switch(
            client, _login(client, "viewer@a.example", "password1"), SCHOOL_A,
        )
        assert client.post(
            "/book-source-books", json={"title": "T"}, headers=_auth(token),
        ).status_code == 403


class TestSourceBooksCrud:
    def test_create_and_list_and_update(self, client, admin_a, level_a):
        r = client.post(
            "/book-source-books",
            json={"title": "B1", "publisher_ref": None},
            headers=_auth(admin_a),
        )
        assert r.status_code == 201
        body = r.json()
        assert body["publisher_ref"] is None
        bid = body["id"]

        listed = client.get("/book-source-books", headers=_auth(admin_a))
        assert listed.status_code == 200
        assert [b["title"] for b in listed.json()] == ["B1"]

        upd = client.put(
            f"/book-source-books/{bid}",
            json={"title": "B2"}, headers=_auth(admin_a),
        )
        assert upd.status_code == 200
        assert upd.json()["title"] == "B2"

    def test_duplicate_identity_conflict(self, client, admin_a, level_a):
        client.post("/book-source-books", json={"title": "Dup"},
                    headers=_auth(admin_a))
        r = client.post("/book-source-books", json={"title": "Dup"},
                        headers=_auth(admin_a))
        assert r.status_code == 409

    def test_rename_into_existing_identity_conflict(self, client, admin_a, level_a):
        client.post("/book-source-books", json={"title": "First"},
                    headers=_auth(admin_a))
        second = client.post("/book-source-books", json={"title": "Second"},
                             headers=_auth(admin_a)).json()
        r = client.put(
            f"/book-source-books/{second['id']}",
            json={"title": "First"}, headers=_auth(admin_a),
        )
        assert r.status_code == 409

    def test_activate_deactivate_endpoints(self, client, admin_a, level_a):
        created = client.post(
            "/book-source-books", json={"title": "Cycle"},
            headers=_auth(admin_a),
        ).json()
        deact = client.post(
            f"/book-source-books/{created['id']}/deactivate",
            headers=_auth(admin_a),
        )
        assert deact.status_code == 200
        assert deact.json()["is_active"] is False
        act = client.post(
            f"/book-source-books/{created['id']}/activate",
            headers=_auth(admin_a),
        )
        assert act.status_code == 200
        assert act.json()["is_active"] is True


class TestBookProducts:
    def test_create_first_version(self, client, admin_a, level_a, source_book):
        r = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        )
        assert r.status_code == 201, r.text
        body = r.json()
        assert body["code"] == "P-1"
        assert body["entity_id"]
        assert body["status"] == "ACTIVE"
        assert body["source_title"] == "MAS Level 1"

    def test_unknown_level_validated_422(self, client, admin_a, source_book):
        r = client.post(
            "/book-products",
            json=_product_payload("no-such-level", source_book["id"], "P-9"),
            headers=_auth(admin_a),
        )
        assert r.status_code == 422

    def test_inactive_source_book_rejected_422(self, client, admin_a, level_a):
        src = client.post(
            "/book-source-books", json={"title": "Inactive"},
            headers=_auth(admin_a),
        ).json()
        client.post(f"/book-source-books/{src['id']}/deactivate", headers=_auth(admin_a))
        r = client.post(
            "/book-products",
            json=_product_payload(level_a, src["id"], "P-9"),
            headers=_auth(admin_a),
        )
        assert r.status_code == 422

    def test_duplicate_active_code_conflict(self, client, admin_a, level_a,
                                           source_book):
        client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        )
        r = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        )
        assert r.status_code == 409

    def test_prepare_successor_version(self, client, admin_a, level_a, source_book):
        v1 = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        ).json()
        v2 = client.post(
            f"/book-products/{v1['entity_id']}/versions",
            json=_product_payload(
                level_a, source_book["id"], "P-2",
                effective_from=TOMORROW, name="Alpha 2",
            ),
            headers=_auth(admin_a),
        )
        assert v2.status_code == 201, v2.text
        assert v2.json()["entity_id"] == v1["entity_id"]
        assert v2.json()["status"] == "ACTIVE"
        timeline = client.get(
            f"/book-products/{v1['entity_id']}/versions", headers=_auth(admin_a),
        )
        assert timeline.status_code == 200
        assert len(timeline.json()) == 2
        current_ids = [t["is_current"] for t in timeline.json()]
        assert current_ids[0] is True          # v1 current as of today
        assert current_ids[1] is False         # v2 future-prepared

    def test_backdated_successor_rejected_422(self, client, admin_a, level_a,
                                              source_book):
        v1 = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        ).json()
        # successor effective_from equal to current → not strictly greater
        r = client.post(
            f"/book-products/{v1['entity_id']}/versions",
            json=_product_payload(level_a, source_book["id"], "P-2"),
            headers=_auth(admin_a),
        )
        assert r.status_code == 422

    def test_retire_removes_from_resolution(self, client, admin_a, level_a,
                                            source_book):
        v1 = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        ).json()
        ret = client.post(
            f"/book-products/{v1['id']}/retire", headers=_auth(admin_a),
        )
        assert ret.status_code == 200
        assert ret.json()["status"] == "RETIRED"
        listed = client.get("/book-products", headers=_auth(admin_a))
        assert listed.json() == []

    def test_level_and_scope_filters(self, client, admin_a, level_a, source_book,
                                     test_engine):
        level_b = _seed_chain(test_engine, SCHOOL_A, level_code="L2",
                              level_id="level-a-2")
        client.post(
            "/book-products",
            json=_product_payload(level_b, source_book["id"], "P-B"),
            headers=_auth(admin_a),
        )
        listed = client.get(
            f"/book-products?level_id={level_b}", headers=_auth(admin_a),
        )
        assert listed.status_code == 200
        assert [p["code"] for p in listed.json()] == ["P-B"]


class TestBookPackages:
    def test_create_package_with_composition(self, client, admin_a, level_a,
                                             source_book):
        prod = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        ).json()
        r = client.post(
            "/book-packages",
            json={
                "level_id": level_a, "name": "Package A", "code": "K-1",
                "display_order": 1, "effective_from": TODAY,
                "items": [{"product_entity_id": prod["entity_id"]}],
            },
            headers=_auth(admin_a),
        )
        assert r.status_code == 201, r.text
        body = r.json()
        assert [i["product_entity_id"] for i in body["items"]] == [prod["entity_id"]]

    def test_cross_level_item_rejected_422(self, client, admin_a, level_a,
                                           source_book, test_engine):
        level_b = _seed_chain(test_engine, SCHOOL_A, level_code="L2",
                              level_id="level-a-2")
        prod = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        ).json()
        r = client.post(
            "/book-packages",
            json={
                "level_id": level_b, "name": "Package B", "code": "K-1",
                "display_order": 1, "effective_from": TODAY,
                "items": [{"product_entity_id": prod["entity_id"]}],
            },
            headers=_auth(admin_a),
        )
        assert r.status_code == 422

    def test_version_endpoint_requires_items(self, client, admin_a, level_a,
                                             source_book):
        prod = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        ).json()
        k1 = client.post(
            "/book-packages",
            json={
                "level_id": level_a, "name": "Pkg", "code": "K-1",
                "display_order": 1, "effective_from": TODAY,
                "items": [{"product_entity_id": prod["entity_id"]}],
            },
            headers=_auth(admin_a),
        ).json()
        # successor omits items → 422 (FastAPI schema: items is required)
        r = client.post(
            f"/book-packages/{k1['entity_id']}/versions",
            json={
                "level_id": level_a, "name": "Pkg 2", "code": "K-2",
                "display_order": 1, "effective_from": TOMORROW,
            },
            headers=_auth(admin_a),
        )
        assert r.status_code == 422

    def test_package_versions_and_retire(self, client, admin_a, level_a,
                                         source_book):
        prod = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1"),
            headers=_auth(admin_a),
        ).json()
        k1 = client.post(
            "/book-packages",
            json={
                "level_id": level_a, "name": "Pkg", "code": "K-1",
                "display_order": 1, "effective_from": TODAY,
                "items": [{"product_entity_id": prod["entity_id"]}],
            },
            headers=_auth(admin_a),
        ).json()
        k2 = client.post(
            f"/book-packages/{k1['entity_id']}/versions",
            json={
                "level_id": level_a, "name": "Pkg 2", "code": "K-2",
                "display_order": 1, "effective_from": TOMORROW,
                "items": [],
            },
            headers=_auth(admin_a),
        )
        assert k2.status_code == 201
        ret = client.post(
            f"/book-packages/{k1['id']}/retire", headers=_auth(admin_a),
        )
        assert ret.status_code == 200
        assert ret.json()["status"] == "RETIRED"


class TestHistoricalPreservationApi:
    """Mandatory scenario (TD §M) through the API: package v1 items pin
    product v1 even after product v2 + package v2 are prepared."""

    def test_package_v1_pins_product_v1_after_v2(self, client, admin_a,
                                                level_a, source_book):
        v1 = client.post(
            "/book-products",
            json=_product_payload(level_a, source_book["id"], "P-1",
                                  name="V1"),
            headers=_auth(admin_a),
        ).json()
        k1 = client.post(
            "/book-packages",
            json={
                "level_id": level_a, "name": "K1", "code": "K-1",
                "display_order": 1, "effective_from": TODAY,
                "items": [{"product_entity_id": v1["entity_id"]}],
            },
            headers=_auth(admin_a),
        ).json()

        # later configuration through the API
        client.post(
            f"/book-products/{v1['entity_id']}/versions",
            json=_product_payload(
                level_a, source_book["id"], "P-2",
                effective_from=TOMORROW, name="V2",
            ),
            headers=_auth(admin_a),
        )
        client.post(
            f"/book-packages/{k1['entity_id']}/versions",
            json={
                "level_id": level_a, "name": "K2", "code": "K-2",
                "display_order": 1, "effective_from": TOMORROW,
                "items": [],
            },
            headers=_auth(admin_a),
        )

        # package v1 still pins the product version id captured at composition
        timeline = client.get(
            f"/book-packages/{k1['entity_id']}/versions", headers=_auth(admin_a),
        ).json()
        v1_pkg = next(t for t in timeline if t["status"] == "ACTIVE"
                      and t["effective_from"] == TODAY)
        assert v1_pkg["items"][0]["product_version_id"] == v1["id"]


class TestTenantIsolation:
    def test_cross_tenant_product_probe(self, client, admin_a, test_engine):
        level_b = _seed_chain(test_engine, SCHOOL_B)
        _provision_user(
            test_engine, "admin@b.example", "password1",
            tenant_id=SCHOOL_B, permission_codes=BOOKS_MANAGE,
        )
        token_b = _switch(
            client, _login(client, "admin@b.example", "password1"), SCHOOL_B,
        )
        src_b = client.post(
            "/book-source-books", json={"title": "BT"},
            headers=_auth(token_b),
        ).json()
        prod_b = client.post(
            "/book-products",
            json=_product_payload(level_b, src_b["id"], "P-B"),
            headers=_auth(token_b),
        ).json()

        # admin_a (tenant A) must NOT see tenant B's product as 200/404-data:
        # same-tenant miss → 404; other-tenant hit → 403 (anti-enumeration).
        r = client.get(
            f"/book-products/{prod_b['entity_id']}/versions",
            headers=_auth(admin_a),
        )
        assert r.status_code in (403, 404)

    def test_source_books_scoped_per_tenant(self, client, admin_a, test_engine):
        _provision_user(
            test_engine, "admin@b.example", "password1",
            tenant_id=SCHOOL_B, permission_codes=BOOKS_MANAGE,
        )
        token_b = _switch(
            client, _login(client, "admin@b.example", "password1"), SCHOOL_B,
        )
        client.post("/book-source-books", json={"title": "Only B"},
                    headers=_auth(token_b))
        listed_a = client.get("/book-source-books", headers=_auth(admin_a))
        assert listed_a.json() == []
