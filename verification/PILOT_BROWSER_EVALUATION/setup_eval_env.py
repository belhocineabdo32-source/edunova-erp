#!/usr/bin/env python
"""Evaluation-environment setup (throwaway PG only — never the dev DB).

Creates edunova_pilot_eval, migrates to head, bootstraps school/roles/admin,
seeds demo data, provisions eval users (School Admin, Teacher×2 with tenant
isolation) and pilot data (ACTIVE enrollment, SCHEDULED lesson, session).

Credentials are passed via environment and are NEVER committed.
"""
import os
import sys
import uuid

import psycopg

# Credentials come from environment ONLY — never committed.
PG_SUPER = os.environ.get("PG_SUPER_URL", "")
if not PG_SUPER:
    raise SystemExit("Set PG_SUPER_URL (e.g. postgresql://user:pass@localhost:5433/postgres) — credentials are never committed.")
EVAL_DB = "edunova_pilot_eval"
_EVAL_RAW = PG_SUPER.replace("/postgres", f"/{EVAL_DB}") if PG_SUPER.endswith("/postgres") else PG_SUPER.rsplit("/", 1)[0] + f"/{EVAL_DB}"
EVAL_URL = _EVAL_RAW.replace("postgresql://", "postgresql+psycopg://", 1)


def run_setup() -> None:
    conn = psycopg.connect(PG_SUPER, autocommit=True)
    cur = conn.cursor()
    cur.execute(f"DROP DATABASE IF EXISTS {EVAL_DB}")
    cur.execute(f"CREATE DATABASE {EVAL_DB}")
    conn.close()
    print(f"created {EVAL_DB}")

    os.environ["DATABASE_URL"] = EVAL_URL
    os.environ["TEST_DATABASE_URL"] = EVAL_URL
    os.environ["SECRET_KEY"] = "pilot-eval-secret-key"
    os.environ["DEBUG"] = "False"
    sys.path.insert(0, os.getcwd())

    from alembic import command
    from alembic.config import Config

    cfg = Config("alembic.ini")
    cfg.set_main_option("script_location", "C:/Users/abdos/OneDrive/Desktop/EduNova/edunova-erp/backend/alembic")
    cfg.set_main_option("sqlalchemy.url", EVAL_URL)
    command.upgrade(cfg, "head")
    print("migrated to head")

    import app.db.base  # noqa
    import runpy

    runpy.run_path("scripts/create_school.py", run_name="__main__")
    runpy.run_path("scripts/seed_identity_roles.py", run_name="__main__")
    runpy.run_path("scripts/create_admin.py", run_name="__main__")
    runpy.run_path("scripts/seed_demo_data.py", run_name="__main__")
    print("bootstrap + demo seed done")


def api(url: str, method: str = "GET", body: dict | None = None, token: str | None = None) -> dict:
    import json
    import urllib.request

    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def main() -> None:
    phase = sys.argv[1] if len(sys.argv) > 1 else "all"
    if phase in ("all", "db"):
        run_setup()
    if phase in ("all", "api"):
        run_api_provisioning()


def run_api_provisioning() -> None:
    base = "http://127.0.0.1:8000"

    admin_email = os.environ["PILOT_EVAL_EMAIL"]
    admin_password = os.environ["PILOT_EVAL_PASSWORD"]
    admin_login = api(f"{base}/api/v1/auth/login", "POST", {"email": admin_email, "password": admin_password})
    admin = admin_login["access_token"]

    # --- eval users (credentials from env, never committed) ---
    users = {
        "schooladmin": (os.environ["PILOT_EVAL_SA_EMAIL"], os.environ["PILOT_EVAL_SA_PASSWORD"], "School Admin"),
        "teacher": (os.environ["PILOT_EVAL_TEACHER_EMAIL"], os.environ["PILOT_EVAL_TEACHER_PASSWORD"], "Teacher"),
        "teacher2": (os.environ["PILOT_EVAL_TEACHER2_EMAIL"], os.environ["PILOT_EVAL_TEACHER2_PASSWORD"], "Teacher"),
    }
    created = {}
    for name, (email, password, role_name) in users.items():
        u = api(f"{base}/api/v1/users", "POST", {"email": email, "username": name, "password": password}, admin)
        api(f"{base}/api/v1/users/{u['id']}/activate", "POST", token=admin)
        created[name] = u["id"]

    conn = psycopg.connect(PG_SUPER.rsplit("/", 1)[0] + "/" + EVAL_DB)
    cur = conn.cursor()
    cur.execute("SELECT id FROM identity_roles WHERE name='School Admin'")
    sa_role = cur.fetchone()[0]
    cur.execute("SELECT id FROM identity_roles WHERE name='Teacher'")
    t_role = cur.fetchone()[0]
    cur.execute("SELECT id FROM schools ORDER BY created_at LIMIT 1")
    school_a = cur.fetchone()[0]
    school_b = str(uuid.uuid4())
    cur.execute(
        "INSERT INTO schools (id, name, code, language, timezone, currency, subscription_plan, is_active, created_at, updated_at) "
        "VALUES (%s,'Tenant B School','EDU002','en','UTC','USD','free',true,now(),now())",
        (school_b,),
    )
    for user_id, role_id, tenant in (
        (created["schooladmin"], sa_role, school_a),
        (created["teacher"], t_role, school_a),
        (created["teacher2"], t_role, school_b),
    ):
        cur.execute(
            "INSERT INTO identity_role_assignments (id, user_id, role_id, tenant_id, version, created_at) VALUES (%s,%s,%s,%s,1,now())",
            (str(uuid.uuid4()), user_id, role_id, tenant),
        )
    conn.commit()
    conn.close()
    print("eval users + role assignments + tenant-B school done")

    # --- pilot data (tenant A): ACTIVE enrollment, SCHEDULED lesson, session ---
    students = api(f"{base}/students?limit=10", token=admin)
    sid = [s["id"] for s in students if s["student_code"] == "STU-DEMO1"][0]
    subj = api(f"{base}/subjects", token=admin)[0]["id"]
    prog = api(f"{base}/programs", token=admin)[0]["id"]
    lvl = api(f"{base}/levels", token=admin)[0]["id"]
    gid = api(f"{base}/groups?limit=10", token=admin)[0]["id"]
    enr = api(
        f"{base}/enrollments",
        "POST",
        {"student_id": sid, "subject_id": subj, "program_id": prog, "level_id": lvl, "level_code": "L1", "level_name": "Level 1", "group_id": gid, "initial_status": "PENDING"},
        admin,
    )
    api(f"{base}/enrollments/{enr['id']}/activate", "POST", token=admin)
    api(
        f"{base}/lessons",
        "POST",
        {"group_id": gid, "lesson_number": 1, "level_code": "L1", "program_code": "PRG-B1", "teacher_id": "t-eval", "teacher_name": "Eval Teacher"},
        admin,
    )
    api(f"{base}/sessions", "POST", {"group_id": gid, "starts_at": "2026-09-01T09:00:00Z", "duration_minutes": 90, "room": "R1", "lesson": "Lesson 1"}, admin)
    print("pilot data done (ACTIVE enrollment, SCHEDULED lesson, session)")


if __name__ == "__main__":
    main()
