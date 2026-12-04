"""TECH-003 live-PG end-to-end smoke on a fresh scratch DB.

Creates ``edunova_t003`` (dropped at start and again at the very end), runs
alembic + baseline role seeding, then exercises the real API:

1. login as a user with a SOLE tenant-scoped membership -> the response AND
   the issued JWT carry tenant_id, permissions, role NAMES and
   snapshot_version (ADR-027 §9.1 default active tenant; TECH-003 P2);
2. GET /classes -> 200 purely from the token snapshot (no per-request
   Identity queries — ADR-027 §10; TECH-003 P3);
3. GET /students -> 403 (permission absent from the snapshot);
4. unauthenticated -> 401.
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
DB = "edunova_t003"
DSN = os.environ.get("SMOKE_DSN")
if not DSN:
    raise SystemExit("SMOKE_DSN is required (scratch database connection string)")
TENANT = "t003-smoke"

STEP4 = """import os, sys, warnings
warnings.filterwarnings('ignore')
os.environ['DATABASE_URL'] = __DSN__
sys.path.insert(0, __BACKEND__)
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.db.session import SessionLocal
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.user import User
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from app.infrastructure.identity import Argon2Hasher, PyJwtTokenValidator
from app.infrastructure.persistence.identity.role_assignment_repository import (
    SqlAlchemyRoleAssignmentRepository,
)
from app.infrastructure.persistence.identity.role_repository import (
    SqlAlchemyRoleRepository,
)
from app.infrastructure.persistence.identity.user_repository import (
    SqlAlchemyUserRepository,
)
from app.application.identity.services.token_service import JwtConfig

TENANT = __TENANT__
now = datetime.now(timezone.utc)
audit = AuditInfo(created_at=now)
hasher = Argon2Hasher()

db = SessionLocal()
try:
    user = User.create(
        email=Email(value='t003@example.com'),
        password_hash=hasher.hash('password123'),
        audit_info=audit,
    )
    user.activate(now)
    SqlAlchemyUserRepository(db).add(user)
    db.flush()

    role = Role.create(name='TECH_ADMIN', tenant_id=TENANT, audit_info=audit)
    role.add_permission(PermissionCode(value='classes.view'))
    SqlAlchemyRoleRepository(db).add(role)
    db.flush()

    SqlAlchemyRoleAssignmentRepository(db).add(
        RoleAssignment.create(
            user_id=user.id, role_id=role.id, tenant_id=TENANT, audit_info=audit
        )
    )
    db.commit()
finally:
    db.close()

client = TestClient(app)

# 1) fresh login -> snapshot without any switch
r = client.post(
    '/api/v1/auth/login',
    json={'email': 't003@example.com', 'password': 'password123'},
)
assert r.status_code == 200, r.text
data = r.json()
assert data['tenant_id'] == TENANT, data
assert data['permissions'] == ['classes.view'], data
assert data['roles'], data
assert data['snapshot_version'], data

# 2) decode the real JWT: role NAMES + permissions + version
cfg = JwtConfig(
    secret_key=settings.SECRET_KEY,
    algorithm=settings.ALGORITHM,
    issuer=settings.JWT_ISSUER,
    audience=settings.JWT_AUDIENCE,
)
claims = PyJwtTokenValidator(cfg).validate(data['access_token'])
assert claims is not None
assert claims.tenant_id == TENANT, claims
assert claims.permissions == ['classes.view'], claims.permissions
assert claims.roles == ['TECH_ADMIN'], claims.roles
assert claims.snapshot_version == data['snapshot_version'], claims

# 3) business allowed purely from claims (no per-request Identity query)
headers = {'Authorization': 'Bearer ' + data['access_token']}
g = client.get('/classes', headers=headers)
assert g.status_code == 200, g.text

# 4) permission absent from snapshot -> 403 from claims
s = client.get('/students', headers=headers)
assert s.status_code == 403, s.text

# 5) unauthenticated -> 401
assert client.get('/classes').status_code == 401

print('PG SMOKE PASS')
"""


def sh(*args: str, **kw) -> subprocess.CompletedProcess:
    print("+", " ".join(str(a) for a in args))
    return subprocess.run(list(args), capture_output=True, text=True, **kw)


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
    tmp_ini = BACKEND / "alembic_t003.ini"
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

    step("4. live API smoke (login snapshot -> business from claims)")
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
        # Tidy: drop the scratch database.
        import psycopg

        with psycopg.connect(ADMIN_DSN, autocommit=True) as conn:
            conn.execute(f'DROP DATABASE IF EXISTS {DB}')