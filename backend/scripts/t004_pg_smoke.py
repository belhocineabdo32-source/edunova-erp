"""TECH-004 live-PG end-to-end smoke on a fresh scratch DB.

Creates ``edunova_t004`` (rebuilt at start, dropped at exit), runs alembic +
the baseline role seed, then exercises the REAL teachers API after the legacy
runtime retirement (router carries the anchor logic inline; identity path
unchanged):

1. POST /teachers/ -> EXACTLY ONE identity user + ONE legacy anchor user +
   ONE teacher row (no duplicate Identity provisioning);
2. teacher login + tenant switch work against Identity (anchor is not auth);
3. GET/list/update/delete contract preserved; DELETE (R-02) removes the
   business + anchor rows only — the Identity principal survives and can
   still authenticate;
4. tenant isolation preserved (cross-tenant GET -> 403 FORBIDDEN; scoped
   list); duplicate email / employee code -> 409; unauthenticated -> 401;
5. authorisation smoke: view-only token cannot PUT (403).
"""

from __future__ import annotations

import configparser
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
PY = BACKEND / ".venv" / "Scripts" / "python.exe"
ADMIN_DSN = os.environ.get("ADMIN_DSN")
if not ADMIN_DSN:
    raise SystemExit("ADMIN_DSN is required (PostgreSQL admin connection string)")
DB = "edunova_t004"
DSN = os.environ.get("SMOKE_DSN")
if not DSN:
    raise SystemExit("SMOKE_DSN is required (scratch database connection string)")
TENANT = "t004-smoke"

STEP4 = """import os, sys, warnings
warnings.filterwarnings('ignore')
os.environ['DATABASE_URL'] = __DSN__
sys.path.insert(0, __BACKEND__)
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.main import app
from app.db.session import SessionLocal
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.user import User
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from app.infrastructure.identity import Argon2Hasher
from app.infrastructure.persistence.identity.role_assignment_repository import (
    SqlAlchemyRoleAssignmentRepository,
)
from app.infrastructure.persistence.identity.role_repository import (
    SqlAlchemyRoleRepository,
)
from app.infrastructure.persistence.identity.user_repository import (
    SqlAlchemyUserRepository,
)
from app.models.school import School

TENANT = __TENANT__
EMAIL = 'teacher.t004@example.com'
now = datetime.now(timezone.utc)
audit = AuditInfo(created_at=now)
hasher = Argon2Hasher()

def provision(email, password, tenant_id, role_name, codes):
    db = SessionLocal()
    try:
        user = User.create(email=Email(value=email), password_hash=hasher.hash(password), audit_info=audit)
        user.activate(now)
        SqlAlchemyUserRepository(db).add(user)
        db.flush()
        role = SqlAlchemyRoleRepository(db).get_by_name(role_name)
        if role is None:
            role = Role.create(name=role_name, audit_info=audit)
            for c in codes:
                role.add_permission(PermissionCode(value=c))
            SqlAlchemyRoleRepository(db).add(role)
            db.flush()
        SqlAlchemyRoleAssignmentRepository(db).add(
            RoleAssignment.create(user_id=user.id, role_id=role.id, tenant_id=tenant_id, audit_info=audit)
        )
        db.commit()
        return str(user.id)
    finally:
        db.close()

db = SessionLocal()
try:
    db.add(School(id=TENANT, name='Smoke School', code='S-T004', email='s@example.com'))
    db.commit()
finally:
    db.close()

provision('admin.t004@example.com', 'password123', TENANT, 'admin-t004',
               ('teachers.view', 'teachers.create', 'teachers.update', 'teachers.delete'))
provision('viewonly.t004@example.com', 'password123', TENANT, 'view-t004',
               ('teachers.view',))

client = TestClient(app)

def login(email, pw):
    r = client.post('/api/v1/auth/login', json={'email': email, 'password': pw})
    assert r.status_code == 200, r.text
    return r.json()['access_token']

def switch(token):
    r = client.post('/api/v1/tenants/switch', json={'tenant_id': TENANT}, headers={'Authorization': 'Bearer ' + token})
    assert r.status_code == 200, r.text
    return r.json()['access_token']

admin = switch(login('admin.t004@example.com', 'password123'))

# 1) create -> exactly one identity user + one legacy anchor + one teacher
r = client.post('/teachers/', json={
    'first_name': 'First', 'last_name': 'Teacher', 'email': EMAIL, 'phone': '0550000000',
    'password': 'teacherpass1', 'employee_code': 'T-004', 'specialization': 'Math',
    'qualification': 'Master', 'hire_date': '2024-09-01', 'salary': '64000',
}, headers={'Authorization': 'Bearer ' + admin})
assert r.status_code == 200, r.text
data = r.json()
assert data['employee_code'] == 'T-004'
assert data['email'] == EMAIL

db = SessionLocal()
try:
    n_identity = db.execute(text("SELECT COUNT(*) FROM identity_users WHERE email = :e"), {'e': EMAIL}).scalar()
    n_anchor = db.execute(text("SELECT COUNT(*) FROM users WHERE email = :e"), {'e': EMAIL}).scalar()
    n_teachers = db.execute(text("SELECT COUNT(*) FROM teachers")).scalar()
    sentinel = db.execute(text("SELECT password_hash FROM users WHERE email = :e"), {'e': EMAIL}).scalar()
finally:
    db.close()
assert n_identity == 1, n_identity
assert n_anchor == 1, n_anchor
assert n_teachers == 1, n_teachers
assert sentinel == '!legacy-auth-disabled', sentinel

# 2) the teacher authenticates against Identity (anchor plays no part in auth)
switch(login(EMAIL, 'teacherpass1'))

# 3) business operations: list / get / update
listing = client.get('/teachers/', headers={'Authorization': 'Bearer ' + admin})
assert listing.status_code == 200
assert listing.json()['total'] == 1
tid = listing.json()['items'][0]['id']
g = client.get(f'/teachers/{tid}', headers={'Authorization': 'Bearer ' + admin})
assert g.status_code == 200 and g.json()['employee_code'] == 'T-004'
upd = client.put(f'/teachers/{tid}', json={'first_name': 'Renamed', 'salary': '700000'}, headers={'Authorization': 'Bearer ' + admin})
assert upd.status_code == 200 and upd.json()['first_name'] == 'Renamed'

# 4) duplicates: email -> 409 DUPLICATE_EMAIL; employee code -> 409
payload = {
    'first_name': 'First', 'last_name': 'Teacher', 'email': 'unused@example.com',
    'phone': '0550000000', 'password': 'x12345678', 'employee_code': 'T-999-X',
    'specialization': 'Math', 'qualification': 'Master', 'hire_date': '2024-09-01',
    'salary': '64000',
}
dup = client.post('/teachers/', json={**payload, 'email': 'other@example.com', 'employee_code': 'T-004'}, headers={'Authorization': 'Bearer ' + admin})
assert dup.status_code == 409 and dup.json()['code'] == 'DUPLICATE_EMPLOYEE_CODE', dup.text
dup2 = client.post('/teachers/', json={**payload, 'email': EMAIL, 'employee_code': 'T-005'}, headers={'Authorization': 'Bearer ' + admin})
assert dup2.status_code == 409 and dup2.json()['code'] == 'DUPLICATE_EMAIL', dup2.text

# 5) cross-tenant isolation: seed teacher under tenant-2 -> GET with t1 -> 403
db = SessionLocal()
try:
    db.add(School(id='t004-other', name='Other', code='SCH-O', email='o@example.com'))
    db.flush()
    from app.models.user import User as LegacyUser
    from app.models.teacher import Teacher
    lu = LegacyUser(school_id='t004-other', first_name='O', last_name='T', email='o.teacher@example.com', password_hash='!legacy-auth-disabled', is_active=True)
    db.add(lu); db.flush()
    db.add(Teacher(user_id=lu.id, employee_code='T-999', specialization='X'))
    db.commit()
    other_id = db.query(Teacher).filter_by(employee_code='T-999').first().id
finally:
    db.close()
cross = client.get(f'/teachers/{other_id}', headers={'Authorization': 'Bearer ' + admin})
assert cross.status_code == 403 and cross.json()['code'] == 'FORBIDDEN', cross.text

# 6) authorization smoke: view-only cannot update
view = switch(login('viewonly.t004@example.com', 'password123'))
deny = client.put(f'/teachers/{tid}', json={'salary': '1'}, headers={'Authorization': 'Bearer ' + view})
assert deny.status_code == 403, deny.text

# 7) R-02: DELETE removes business + anchor rows; Identity principal survives
deleted = client.delete(f'/teachers/{tid}', headers={'Authorization': 'Bearer ' + admin})
assert deleted.status_code == 200 and deleted.json() == {'message': 'Teacher deleted successfully'}, deleted.text
db = SessionLocal()
try:
    n_teachers = db.execute(text('SELECT count(*) FROM teachers')).scalar()
    n_anchor = db.execute(text("SELECT count(*) FROM users WHERE email = :e"), {'e': EMAIL}).scalar()
    n_identity = db.execute(text("SELECT count(*) FROM identity_users WHERE email = :e"), {'e': EMAIL}).scalar()
finally:
    db.close()
assert n_teachers == 1, n_teachers  # teacher under t004-other tenant remains
assert n_anchor == 0, n_anchor
assert n_identity == 1, n_identity
login(EMAIL, 'teacherpass1')  # identity principal can STILL authenticate

# 8) unauthenticated -> 401
assert client.get('/teachers/').status_code == 401

print('PG SMOKE PASS')
"""


def sh(*args: str) -> subprocess.CompletedProcess:
    print("+", " ".join(str(a) for a in args))
    return subprocess.run(list(args), capture_output=True, text=True)


def step(name: str) -> None:
    print(f"\n=== {name} ===")


def main() -> int:
    step("1. rebuild scratch database")
    glue = (
        "import psycopg, sys\n"
        f"conn = psycopg.connect({ADMIN_DSN!r}, autocommit=True)\n"
        f"conn.execute('DROP DATABASE IF EXISTS {DB}')\n"
        f"conn.execute('CREATE DATABASE {DB}')\n"
        "print('database rebuilt')\n"
    )
    run = subprocess.run([str(PY), "-c", glue], capture_output=True, text=True)
    if run.returncode != 0:
        print(run.stdout, run.stderr)
        return 1

    step("2. alembic upgrade head")
    cfg = configparser.ConfigParser()
    cfg.read(BACKEND / "alembic.ini")
    cfg.set("alembic", "sqlalchemy.url", DSN)
    tmp_ini = BACKEND / "alembic_t004.ini"
    with tmp_ini.open("w") as fh:
        cfg.write(fh)
    run = subprocess.run(
        [str(PY), "-m", "alembic", "-c", str(tmp_ini), "upgrade", "head"],
        capture_output=True,
        text=True,
    )
    tmp_ini.unlink(missing_ok=True)
    if run.returncode != 0:
        print(run.stdout, run.stderr)
        return 2
    print("alembic OK")

    step("3. seed baseline identity roles")
    env = dict(os.environ, DATABASE_URL=DSN, PYTHONPATH=str(BACKEND))
    run = subprocess.run(
        [str(PY), str(BACKEND / "scripts" / "seed_identity_roles.py")],
        capture_output=True,
        text=True,
        env=env,
    )
    if run.returncode != 0:
        print(run.stdout, run.stderr)
        return 3
    print("roles OK")

    step("4. live API smoke (provisioning / anchor / R-02 / isolation)")
    code = STEP4
    code = code.replace("__DSN__", repr(DSN))
    code = code.replace("__BACKEND__", repr(str(BACKEND)))
    code = code.replace("__TENANT__", repr(TENANT))
    run = subprocess.run(
        [str(PY), "-c", code],
        capture_output=True,
        text=True,
        env=dict(os.environ, DATABASE_URL=DSN),
    )
    print(run.stdout)
    if run.returncode != 0:
        print(run.stderr)
        return 4
    print("PG SMOKE PASS (outer)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    finally:
        import psycopg

        with psycopg.connect(ADMIN_DSN, autocommit=True) as conn:
            conn.execute(f"DROP DATABASE IF EXISTS {DB}")