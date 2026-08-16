"""Pilot backup script (TECH act A3 — Board decision 2026-08-14).

Minimal, repository-native backup for the pilot environment, following the
DEPLOYMENT_RUNBOOK §7 guidance (manual recovery; no production-grade DR
claim — this is pilot readiness only).

Mechanism: pg_dump of the app database to a timestamped file.
Storage: local directory (default ./backups) — no cloud infrastructure
is invented.

Usage:
  python scripts/backup_db.py [output_dir]

Requirements:
  * pg_dump on PATH (or PGDUMP env var pointing to it)
  * DATABASE_URL in the environment (postgresql+psycopg://...)

Limitations (documented, NOT production-grade DR):
  * single-database dump; no WAL archiving
  * local disk storage only; operator must copy backups off-host
  * no automated scheduling — operator-invoked
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PGDUMP = os.environ.get("PGDUMP", "pg_dump")


def _dsn_parts(dsn: str) -> dict:
    """Parse a postgresql+psycopg:// DSN into psql-compatible parts."""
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
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        print("❌ DATABASE_URL not set", file=sys.stderr)
        raise SystemExit(1)

    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("backups")
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_file = out_dir / f"edunova_pilot_{stamp}.dump"

    parts = _dsn_parts(dsn)
    env = dict(os.environ)
    env["PGPASSWORD"] = parts["password"]

    cmd = [
        PGDUMP,
        "-h", parts["host"],
        "-p", parts["port"],
        "-U", parts["user"],
        "-d", parts["dbname"],
        "-Fc",  # custom format (restore via pg_restore)
        "-f", str(out_file),
    ]
    print("Running:", " ".join(cmd))
    result = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"❌ Backup failed:\n{result.stderr}", file=sys.stderr)
        raise SystemExit(result.returncode)
    print(f"✅ Backup created: {out_file}")
    print("Note: local storage only — copy off-host for durability.")


if __name__ == "__main__":
    main()
