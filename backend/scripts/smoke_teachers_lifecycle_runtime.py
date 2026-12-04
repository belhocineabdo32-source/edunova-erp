"""BCMP-015 — Teacher lifecycle RUNTIME smoke (ADR-041 RT-1…RT-6).

Drives a REAL uvicorn server against the dedicated scratch DB
(``edunova_015`` — migrated to head):

  * /openapi.json + /health -> 200
  * unauthenticated /teachers/ -> 401
  * admin login (tenant claim) -> token; tenant switch -> token
  * POST /teachers/ -> 200 — exactly ONE teacher row + ONE legacy
    anchor + ONE identity principal; response carries the business
    profile from the TEACHER row (RT-4/RT-6)
  * duplicate employee code -> 409 DUPLICATE_EMPLOYEE_CODE
  * GET /teachers/ + GET /teachers/{id} -> 200 (tenant-scoped)
  * PUT is_active=false -> 200 (RT-1); the TEACHER's OWN login is
    BLOCKED immediately (401 — RT-2); DELETE -> 405 (RT-1 retired);
    re-affirming inactive -> 400 (RT-8)
  * PUT is_active=true -> 200 (RT-5); the SAME credential logs in
    again (200) — same record, no re-provisioning

Exit 0 + "RUNTIME SMOKE PASS" only when every probe holds. The scratch
DB is dropped by the operator after the run (runbook).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from scripts.seed_identity_roles import main as seed_roles
from tests.api.business.test_groups_api import _provision_user

SCRATCH_URL = os.environ.get("DATABASE_URL")
if not SCRATCH_URL:
    raise SystemExit("DATABASE_URL is required (scratch database connection string)")
BASE = "http://127.0.0.1:8124"
ADMIN_EMAIL = "admin.teacher@example.com"
ADMIN_PASSWORD = "password1"
TEACHER_EMAIL = "runtime.teacher@example.com"
TEACHER_PASSWORD = "teacherpass1"
TENANT_A = "tenant-015-a"

ADMIN_CODES = (
    "teachers.view",
    "teachers.create",
    "teachers.update",
)


def _die(msg: str) -> None:
    print(f"RUNTIME SMOKE FAIL: {msg}")
    sys.exit(1)


def _request(method: str, path: str, body=None, token: str | None = None):
    req = urllib.request.Request(f"{BASE}{path}", method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=15) as resp:
            raw = resp.read().decode()
            try:
                payload = json.loads(raw) if raw else None
            except json.JSONDecodeError:
                payload = raw
            return resp.status, payload
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw
        return e.code, payload


def _wait_health() -> None:
    for _ in range(60):
        try:
            status, _ = _request("GET", "/health")
            if status == 200:
                return
        except Exception:
            pass
        time.sleep(0.5)
    _die("server never became healthy")


def _clean(engine) -> None:
    """Scratch-DB hygiene: re-runnable (dedicated DB only). Teacher
    lifecycle rows children-first; identity anchors left in place."""
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM teachers"))
        conn.execute(text("DELETE FROM users WHERE email IN (:a, :b)"),
                     {"a": TEACHER_EMAIL, "b": ADMIN_EMAIL})
        conn.execute(text(
            "DELETE FROM identity_role_assignments WHERE tenant_id = :t"
        ), {"t": TENANT_A})
        conn.execute(text(
            "DELETE FROM identity_credentials WHERE user_id IN "
            "(SELECT id FROM identity_users WHERE email IN (:a, :b))"
        ), {"a": TEACHER_EMAIL, "b": ADMIN_EMAIL})
        conn.execute(text(
            "DELETE FROM identity_users WHERE email IN (:a, :b)"
        ), {"a": TEACHER_EMAIL, "b": ADMIN_EMAIL})


def main() -> None:
    engine = create_engine(SCRATCH_URL)
    _clean(engine)

    # Certified role catalog (the POST /teachers/ flow looks up the
    # 'Teacher' role; convergence makes re-runs identical).
    with Session(engine) as session:
        seed_roles(session)

    _provision_user(
        engine, ADMIN_EMAIL, ADMIN_PASSWORD,
        tenant_id=TENANT_A, permission_codes=ADMIN_CODES,
    )

    server = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "app.main:app",
            "--host", "127.0.0.1", "--port", "8124",
        ],
        env={**os.environ, "DATABASE_URL": SCRATCH_URL},
        cwd=os.getcwd(),
    )
    try:
        _wait_health()

        status, _ = _request("GET", "/openapi.json")
        if status != 200:
            _die(f"openapi.json -> {status}")

        # Unauthenticated probe.
        status, _ = _request("GET", "/teachers/")
        if status != 401:
            _die(f"unauthenticated /teachers/ -> {status} (expected 401)")

        # Admin login + tenant switch.
        status, body = _request(
            "POST", "/api/v1/auth/login",
            {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        )
        if status != 200:
            _die(f"admin login -> {status} {body}")
        admin_token = body["access_token"]
        status, body = _request(
            "POST", "/api/v1/tenants/switch",
            {"tenant_id": TENANT_A},
            token=admin_token,
        )
        if status != 200:
            _die(f"tenant switch -> {status} {body}")
        admin_token = body["access_token"]

        # Provision a teacher through the API (RT-1 baseline).
        status, body = _request(
            "POST", "/teachers/",
            {
                "first_name": "Runtime",
                "last_name": "Teacher",
                "email": TEACHER_EMAIL,
                "phone": "0551234567",
                "password": TEACHER_PASSWORD,
                "employee_code": "T-RT-001",
                "specialization": "Mathematics",
                "qualification": "Master",
                "hire_date": "2024-09-01",
                "salary": "80000",
            },
            token=admin_token,
        )
        if status != 200:
            _die(f"POST /teachers/ -> {status} {body}")
        teacher = body
        teacher_id = teacher["id"]
        if not teacher["is_active"] or teacher["first_name"] != "Runtime":
            _die(f"POST response contract violated: {teacher}")
        with engine.connect() as conn:
            n_teachers = conn.execute(
                text("SELECT COUNT(*) FROM teachers")
            ).scalar()
            n_anchors = conn.execute(
                text("SELECT COUNT(*) FROM users WHERE email = :e"),
                {"e": TEACHER_EMAIL},
            ).scalar()
            n_principals = conn.execute(
                text("SELECT COUNT(*) FROM identity_users WHERE email = :e"),
                {"e": TEACHER_EMAIL},
            ).scalar()
        if (n_teachers, n_anchors, n_principals) != (1, 1, 1):
            _die(
                "provisioning invariant violated: "
                f"teachers={n_teachers} anchors={n_anchors} principals={n_principals}"
            )

        # Duplicate employee code -> 409 with no second principal.
        status, body = _request(
            "POST", "/teachers/",
            {
                "first_name": "Dup",
                "last_name": "Teacher",
                "email": "dup.teacher@example.com",
                "password": "teacherpass1",
                "employee_code": "T-RT-001",
            },
            token=admin_token,
        )
        if status != 409 or body.get("code") != "DUPLICATE_EMPLOYEE_CODE":
            _die(f"duplicate employee code -> {status} {body}")

        # Reads.
        status, body = _request(
            "GET", "/teachers/", token=admin_token,
        )
        if status != 200 or body["total"] != 1:
            _die(f"GET /teachers/ -> {status} {body}")
        status, body = _request(
            "GET", f"/teachers/{teacher_id}", token=admin_token,
        )
        if status != 200 or body["id"] != teacher_id:
            _die(f"GET /teachers/{{id}} -> {status} {body}")

        # Teacher's own login works BEFORE deactivation.
        status, body = _request(
            "POST", "/api/v1/auth/login",
            {"email": TEACHER_EMAIL, "password": TEACHER_PASSWORD},
        )
        if status != 200:
            _die(f"teacher login (pre) -> {status} {body}")

        # RT-1/RT-2: deactivate -> business boolean + auth blocked.
        status, body = _request(
            "PUT", f"/teachers/{teacher_id}",
            {"is_active": False}, token=admin_token,
        )
        if status != 200 or body["is_active"] is not False:
            _die(f"PUT is_active=false -> {status} {body}")
        status, _ = _request(
            "POST", "/api/v1/auth/login",
            {"email": TEACHER_EMAIL, "password": TEACHER_PASSWORD},
        )
        if status != 401:
            _die(f"teacher login after deactivation -> {status} (expected 401)")

        # RT-1: DELETE un-routed -> 405.
        status, _ = _request(
            "DELETE", f"/teachers/{teacher_id}", token=admin_token,
        )
        if status != 405:
            _die(f"DELETE /teachers/{{id}} -> {status} (expected 405)")

        # RT-8: re-affirming inactive -> 400.
        status, _ = _request(
            "PUT", f"/teachers/{teacher_id}",
            {"is_active": False}, token=admin_token,
        )
        if status != 400:
            _die(f"inactive -> inactive -> {status} (expected 400)")

        # RT-5: reactivate -> same credential logs in again.
        status, body = _request(
            "PUT", f"/teachers/{teacher_id}",
            {"is_active": True}, token=admin_token,
        )
        if status != 200 or body["is_active"] is not True:
            _die(f"PUT is_active=true -> {status} {body}")
        status, body = _request(
            "POST", "/api/v1/auth/login",
            {"email": TEACHER_EMAIL, "password": TEACHER_PASSWORD},
        )
        if status != 200:
            _die(f"teacher login after reactivation -> {status} {body}")
        with engine.connect() as conn:
            n_principals = conn.execute(
                text("SELECT COUNT(*) FROM identity_users WHERE email = :e"),
                {"e": TEACHER_EMAIL},
            ).scalar()
            n_teachers = conn.execute(
                text("SELECT COUNT(*) FROM teachers")
            ).scalar()
        if (n_teachers, n_principals) != (1, 1):
            _die(
                "reactivation re-provisioned: "
                f"teachers={n_teachers} principals={n_principals}"
            )

        print("RUNTIME SMOKE PASS")
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except Exception:
            server.kill()


if __name__ == "__main__":
    main()
