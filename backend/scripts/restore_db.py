"""Pilot restore script (TECH act A3 — Board decision 2026-08-14).

Restores a backup created by scripts/backup_db.py into a database,
following DEPLOYMENT_RUNBOOK §7 (manual recovery; no production-grade DR
claim — pilot readiness only).

Usage:
  python scripts/restore_db.py <backup_file>

  Optional env: RESTORE_DATABASE_URL (defaults to DATABASE_URL)

Procedure (runbook §7 parity):
  1. stop the app
  2. restore the database backup (this script)
  3. `alembic downgrade -1` ONLY when the DB was restored to the previous
     revision's schema
  4. start the previous application version

Limitations (documented):
  * the script restores INTO an existing target database — the operator
    must ensure the target is the intended one and the app is stopped
  * no automated rollback vehicle exists in the repository (runbook §7)
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

PGRESTORE = os.environ.get("PGRESTORE", "pg_restore")


def _dsn_parts(dsn: str) -> dict:
    core = dsn.split("://", 1)[1]
    creds, _, rest = core.partition("@")
    user, _, password = creds.partition(":")
    hostport, _, dbname = rest.partition("/")
    host, _, port = hostport.partition(":")
    return {
        "user": user,
        "password": password,
        "host": host,
        "port": port or "5432",
        "dbname": dbname,
    }


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/restore_db.py <backup_file>", file=sys.stderr)
        raise SystemExit(1)
    backup = Path(sys.argv[1])
    if not backup.exists():
        print(f"❌ Backup file not found: {backup}", file=sys.stderr)
        raise SystemExit(1)

    dsn = os.environ.get("RESTORE_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        print("❌ DATABASE_URL / RESTORE_DATABASE_URL not set", file=sys.stderr)
        raise SystemExit(1)

    parts = _dsn_parts(dsn)
    env = dict(os.environ)
    env["PGPASSWORD"] = parts["password"]

    cmd = [
        PGRESTORE,
        "-h", parts["host"],
        "-p", parts["port"],
        "-U", parts["user"],
        "-d", parts["dbname"],
        "--clean", "--if-exists",
        str(backup),
    ]
    print("Running:", " ".join(cmd))
    result = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"❌ Restore failed:\n{result.stderr}", file=sys.stderr)
        raise SystemExit(result.returncode)
    print(f"✅ Restore completed from: {backup}")
    print("Next (runbook §7): if the schema revision changed, run")
    print("  `alembic downgrade -1` on the restored DB, then start the app.")


if __name__ == "__main__":
    main()
