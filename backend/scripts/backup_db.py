"""Pilot backup script — host-independent (native or docker exec).

Creates a verified ``pg_dump -Fc`` archive of the app database without
requiring PostgreSQL client tools on the host. When ``pg_dump`` is not on
PATH, the dump is streamed out of the running postgres container with
``docker exec`` (binary-safe stdout redirect — never PowerShell ``>``).

Every backup gets:
  * a ``.sha256`` sidecar (``sha256sum``-compatible)
  * an archive-integrity check (``pg_restore --list``) unless ``--no-verify``
  * optional retention pruning of older archives in the same directory

Scope: pilot-grade local backup — single database, no WAL archiving, no
cloud infrastructure invented. Copy archives off-host for durability.

Usage:
  python scripts/backup_db.py [output_dir]
  python scripts/backup_db.py backups --label weekly --retention-days 14
  python scripts/backup_db.py backups --container edunova-postgres
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Allow `python scripts/backup_db.py` to use the app's settings/.env fallback.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULT_CONTAINER = os.environ.get("EDUNOVA_PG_CONTAINER", "edunova-postgres")


def _dsn_parts(dsn: str) -> dict:
    """Parse a postgresql+psycopg:// DSN into client-compatible parts."""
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


def _dump_native(parts: dict, out_file: Path) -> None:
    env = dict(os.environ)
    env["PGPASSWORD"] = parts["password"]
    cmd = [
        os.environ.get("PGDUMP", "pg_dump"),
        "-h", parts["host"],
        "-p", parts["port"],
        "-U", parts["user"],
        "-d", parts["dbname"],
        "-Fc",
        "-f", str(out_file),
    ]
    print("Running:", " ".join(cmd))
    result = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"❌ Backup failed:\n{result.stderr}", file=sys.stderr)
        raise SystemExit(result.returncode)


def _dump_docker(parts: dict, container: str, out_file: Path) -> None:
    cmd = [
        "docker", "exec", container,
        "pg_dump",
        "-U", parts["user"],
        "-d", parts["dbname"],
        "-Fc",
    ]
    print("Running:", " ".join(cmd), "> " + str(out_file))
    with out_file.open("wb") as fh:
        result = subprocess.run(cmd, stdout=fh, stderr=subprocess.PIPE)
    if result.returncode != 0:
        out_file.unlink(missing_ok=True)
        print(
            f"❌ Backup failed:\n{result.stderr.decode(errors='replace')}",
            file=sys.stderr,
        )
        raise SystemExit(result.returncode)


def _verify_archive(path: Path, container: str | None) -> int:
    """Return the TOC entry count; raise on an unreadable archive."""
    if container is not None:
        cmd = ["docker", "exec", "-i", container, "pg_restore", "--list"]
        with path.open("rb") as fh:
            result = subprocess.run(cmd, stdin=fh, capture_output=True, text=True)
    else:
        cmd = [os.environ.get("PGRESTORE", "pg_restore"), "--list", str(path)]
        result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(
            f"❌ Archive integrity check failed:\n{result.stderr}",
            file=sys.stderr,
        )
        raise SystemExit(1)
    entries = [
        line for line in result.stdout.splitlines()
        if line and not line.startswith(";")
    ]
    return len(entries)


def _prune(out_dir: Path, label: str, retention_days: int) -> None:
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
    for dump in out_dir.glob(f"edunova_pilot_{label}_*.dump"):
        mtime = datetime.fromtimestamp(dump.stat().st_mtime, tz=timezone.utc)
        if mtime < cutoff:
            dump.unlink(missing_ok=True)
            dump.with_suffix(".dump.sha256").unlink(missing_ok=True)
            print(f"Pruned old backup: {dump.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output_dir", nargs="?", default="backups",
        help="destination directory (default: ./backups)",
    )
    parser.add_argument(
        "--label", default="manual",
        help="filename label, e.g. daily/weekly (default: manual)",
    )
    parser.add_argument(
        "--container", default=DEFAULT_CONTAINER,
        help=f"postgres container for docker mode (default: {DEFAULT_CONTAINER})",
    )
    parser.add_argument(
        "--retention-days", type=int, default=None,
        help="delete archives older than N days after a successful backup",
    )
    parser.add_argument(
        "--no-verify", action="store_true",
        help="skip the pg_restore --list integrity check",
    )
    args = parser.parse_args()

    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        # Fallback: the app's settings resolve backend/.env for local runs.
        try:
            from app.core.config import settings

            dsn = settings.DATABASE_URL
        except Exception:
            dsn = None
    if not dsn:
        print("❌ DATABASE_URL not set", file=sys.stderr)
        raise SystemExit(1)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_file = out_dir / f"edunova_pilot_{args.label}_{stamp}.dump"

    parts = _dsn_parts(dsn)
    native = shutil.which(os.environ.get("PGDUMP", "pg_dump")) is not None
    use_docker = not native and _docker_available(args.container)

    if native:
        _dump_native(parts, out_file)
        verify_container = None
    elif use_docker:
        _dump_docker(parts, args.container, out_file)
        verify_container = args.container
    else:
        print(
            "❌ No backup path available: pg_dump is not on PATH and the "
            f"container {args.container!r} is not running. Install the "
            "PostgreSQL client tools or start the container.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    digest = _sha256(out_file)
    sidecar = out_file.with_suffix(".dump.sha256")
    sidecar.write_text(f"{digest}  {out_file.name}\n", encoding="utf-8")

    print(f"✅ Backup created: {out_file} ({out_file.stat().st_size} bytes)")
    print(f"   SHA-256: {digest}")
    print(f"   Sidecar: {sidecar}")

    if args.no_verify:
        print("   Integrity check: SKIPPED (--no-verify)")
    else:
        entries = _verify_archive(out_file, verify_container)
        print(f"   Integrity check: OK ({entries} TOC entries)")

    if args.retention_days is not None:
        _prune(out_dir, args.label, args.retention_days)

    print("Note: local storage only — copy off-host for durability.")


if __name__ == "__main__":
    main()
