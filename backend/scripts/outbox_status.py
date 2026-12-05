"""Outbox status monitor — read-only operational probe.

The transactional outbox receives row facts whenever a producer BC records a
domain event (e.g. Finance writing ``PaymentRecorded`` / ``InvoiceSettled``).
A publisher must drain ``PENDING`` rows. While the S6 entitlement consumer is
deferred by owner decision (Option C), no worker runs, so PENDING rows are
expected to accumulate — this script makes that state visible instead of
silent.

Read-only: it never publishes, retries, or mutates anything.

Usage:
  python scripts/outbox_status.py [tenant_id]

Exit codes:
  0  no PENDING / FAILED rows (or only informational output)
  1  PENDING or FAILED rows present (operator attention required)
"""

from __future__ import annotations

import os
import sys

# Allow both `python scripts/outbox_status.py` and `python -m scripts.outbox_status`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text

from app.db.session import engine


def main() -> None:
    tenant = sys.argv[1] if len(sys.argv) > 1 else None
    where = "where tenant_id = :tenant" if tenant else ""
    params = {"tenant": tenant} if tenant else {}

    with engine.connect() as c:
        total = c.execute(
            text("select count(*) from outbox_entries"), params
        ).scalar()
        print(f"outbox_entries total: {total}")
        if total == 0:
            print("✅ outbox is empty")
            return

        print("\nby status:")
        rows = c.execute(
            text(
                "select status, count(*) from outbox_entries "
                f"{where} group by status order by status"
            ),
            params,
        ).fetchall()
        for status, count in rows:
            print(f"  {status:<12} {count}")

        print("\nby event_type (PENDING):")
        pending = c.execute(
            text(
                "select event_type, count(*), min(created_at) from outbox_entries "
                f"{('and' if where else 'where')} status = 'PENDING' "
                "group by event_type order by 2 desc"
            ),
            params,
        ).fetchall()
        if not pending:
            print("  (none)")
        for event_type, count, oldest in pending:
            print(f"  {event_type:<32} {count}  oldest={oldest}")

        print("\nFAILED entries:")
        failed = c.execute(
            text(
                "select id, event_type, tenant_id, retry_count, failure_reason "
                f"from outbox_entries {('where' if not where else where + ' and')} "
                "status = 'FAILED' order by created_at limit 20"
            ),
            params,
        ).fetchall()
        if not failed:
            print("  (none)")
        for fid, etype, tid, retries, reason in failed:
            print(f"  {fid} {etype} tenant={tid} retries={retries} reason={reason}")

        has_attention = any(s in ("PENDING", "FAILED") for s, _ in rows)
        if has_attention:
            print(
                "\n⚠️  PENDING/FAILED rows are present. With the S6 entitlement "
                "consumer deferred (owner Option C) and no outbox worker running, "
                "PENDING rows are expected; they must not be silently ignored. "
                "Do not run a publisher that would activate the deferred "
                "entitlement path."
            )
            raise SystemExit(1)
        print("\n✅ no PENDING/FAILED rows")


if __name__ == "__main__":
    main()
