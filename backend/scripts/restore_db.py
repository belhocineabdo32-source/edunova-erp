"""Pilot restore script — host-independent (native or docker exec).

Restores a ``pg_dump -Fc`` archive created by ``scripts/backup_db.py`` into
a target database. Verification-first: when a ``.sha256`` sidecar exists the
archive hash must match before anything is written.

Scope: pilot-grade manual recovery (DEPLOYMENT_RUNBOOK §7). The operator
must confirm the target database is the intended one before running.

Usage:
  python scripts/restore_db.py <backup_file>
  python scripts/restore_db.py backups/x.dump --container edunova-postgres
  RESTORE_DATABASE_URL=... python scripts/restore_db.py x.dump --target-db edunova_restore_check

Procedure (runbook §7 parity):
  1. stop the app
  2. restore the database backup (this script)
  3. `alembic downgrade -1` ONLY when the DB was restored to the previous
     revision's schema
  4. start the previous application version
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Allow `python scripts/restore_db.py` to use the app's settings/.env fallback.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULT_CONTAINER = os.environ.get("EDUNOVA_PG_CONTAINER", "edunova-postgres")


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


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _docker_available(container: str) -> bool:
    if shutil.which("docker") is None:
        return False
    result = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Running}}", container],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and result.stdout.strip() == "true"


def _expected_digest(backup: Path) -> str | None:
    sidecar = backup.with_suffix(f"{backup.suffix}.sha256")
    if not sidecar.exists():
        return None
    parts = sidecar.read_text(encoding="utf-8").split()
    return parts[0] if parts else None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup_file")
    parser.add_argument(
        "--container", default=DEFAULT_CONTAINER,
        help=f"postgres container for docker mode (default: {DEFAULT_CONTAINER})",
    )
    parser.add_argument(
        "--target-db", default=None,
        help="override the database name from RESTORE_DATABASE_URL/DATABASE_URL",
    )
    parser.add_argument(
        "--no-clean", action="store_true",
        help="do not drop existing objects before restoring",
    )
    parser.add_argument(
        "--skip-integrity", action="store_true",
        help="ignore a mismatching .sha256 sidecar (not recommended)",
    )
    args = parser.parse_args()

    backup = Path(args.backup_file)
    if not backup.exists():
        print(f"❌ Backup file not found: {backup}", file=sys.stderr)
        raise SystemExit(1)

    expected = _expected_digest(backup)
    if expected and not args.skip_integrity:
        actual = _sha256(backup)
        if actual != expected:
            print(
                "❌ Archive integrity check failed before restore\n"
                f"   expected: {expected}\n   actual:   {actual}",
                file=sys.stderr,
            )
            raise SystemExit(1)
        print(f"✅ Archive integrity: OK ({actual})")
    elif expected is None:
        print("⚠️  No .sha256 sidecar — restoring without an integrity precheck.")

    dsn = os.environ.get("RESTORE_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        try:
            from app.core.config import settings

            dsn = settings.DATABASE_URL
        except Exception:
            dsn = None
    if not dsn:
        print("❌ DATABASE_URL / RESTORE_DATABASE_URL not set", file=sys.stderr)
        raise SystemExit(1)

    parts = _dsn_parts(dsn)
    if args.target_db:
        parts["dbname"] = args.target_db

    if parts["dbname"] == "edunova":
        print(
            "⚠️  Target database is 'edunova' (the application database). "
            "Make sure the app is stopped and this is the intended recovery."
        )

    clean_flags = [] if args.no_clean else ["--clean", "--if-exists"]
    native = shutil.which(os.environ.get("PGRESTORE", "pg_restore")) is not None

    if native:
        env = dict(os.environ)
        env["PGPASSWORD"] = parts["password"]
        cmd = [
            os.environ.get("PGRESTORE", "pg_restore"),
            "-h", parts["host"],
            "-p", parts["port"],
            "-U", parts["user"],
            "-d", parts["dbname"],
            *clean_flags,
            str(backup),
        ]
        print("Running:", " ".join(cmd))
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        stderr = result.stderr
    elif _docker_available(args.container):
        cmd = [
            "docker", "exec", "-i", args.container,
            "pg_restore",
            "-U", parts["user"],
            "-d", parts["dbname"],
            *clean_flags,
        ]
        print("Running:", " ".join(cmd), "< " + str(backup))
        with backup.open("rb") as fh:
            result = subprocess.run(cmd, stdin=fh, capture_output=True, text=True)
        stderr = result.stderr
    else:
        print(
            "❌ No restore path available: pg_restore is not on PATH and the "
            f"container {args.container!r} is not running.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    if result.returncode != 0:
        print(f"❌ Restore failed:\n{stderr}", file=sys.stderr)
        raise SystemExit(result.returncode)

    print(f"✅ Restore completed from: {backup} into {parts['dbname']}")
    print("Next (runbook §7): if the schema revision changed, run")
    print("  `alembic downgrade -1` on the restored DB, then start the app.")


if __name__ == "__main__":
    main()
