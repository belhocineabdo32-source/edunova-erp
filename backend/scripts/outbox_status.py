"""Outbox status monitor — read-only operational probe.

The transactional outbox receives row facts whenever a producer BC records a
domain event (e.g. Finance writing ``PaymentRecorded`` / ``InvoiceSettled``).
The outbox worker drains PENDING rows, but the S6 / I-003 payment and
attendance events stay PENDING by owner decision — they are *expected*
backlog, not an incident.

Classification:
  * deferred PENDING  (PaymentRecorded / AttendanceRecorded) — expected,
    kept for a future authorized backfill; does NOT fail the probe
  * actionable PENDING (any other type) — the worker has not drained them;
    operator attention required
  * FAILED — publish failed; operator attention required

Read-only: it never publishes, retries, or mutates anything.

Usage:
  python scripts/outbox_status.py [tenant_id]

Exit codes:
  0  no actionable PENDING / FAILED rows (deferred backlog is fine)
  1  actionable PENDING or FAILED rows present
"""

from __future__ import annotations

import os
import sys

# Allow both `python scripts/outbox_status.py` and `python -m scripts.outbox_status`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text

from app.db.session import engine
from app.infrastructure.messaging.outbox_worker import DEFERRED_EVENT_TYPES

# Dev settings enable engine echo; this is a report, not a query log.
engine.echo = False


def main() -> None:
    tenant = sys.argv[1] if len(sys.argv) > 1 else None
    where = "where tenant_id = :tenant" if tenant else ""
    params = {"tenant": tenant} if tenant else {}

    with engine.connect() as c:
        total = c.execute(
            text(f"select count(*) from outbox_entries {where}"), params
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
        pending_where = "where status = 'PENDING'"
        if tenant:
            pending_where += " and tenant_id = :tenant"
        pending = c.execute(
            text(
                "select event_type, count(*), min(created_at) from outbox_entries "
                f"{pending_where} "
                "group by event_type order by 2 desc"
            ),
            params,
        ).fetchall()
        if not pending:
            print("  (none)")
        actionable_pending = 0
        deferred_pending = 0
        for event_type, count, oldest in pending:
            if event_type in DEFERRED_EVENT_TYPES:
                deferred_pending += count
                print(
                    f"  {event_type:<32} {count}  oldest={oldest}  (deferred)"
                )
            else:
                actionable_pending += count
                print(
                    f"  {event_type:<32} {count}  oldest={oldest}  ⚠ action"
                )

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

        print("\nsummary:")
        print(f"  deferred PENDING (expected): {deferred_pending}")
        print(f"  actionable PENDING:          {actionable_pending}")
        print(f"  FAILED:                      {len(failed)}")

        if actionable_pending or failed:
            print(
                "\n⚠️  Actionable PENDING/FAILED rows are present. Check that "
                "the outbox worker is running (`python -m scripts.outbox_worker "
                "--once`) and inspect failure reasons before retrying."
            )
            raise SystemExit(1)

        if deferred_pending:
            print(
                "\n✅ Only deferred backlog remains. PaymentRecorded / "
                "AttendanceRecorded stay PENDING by owner decision (S6 / I-003 "
                "not authorized) — they must not be drained or routed."
            )
            return
        print("\n✅ no PENDING/FAILED rows")


if __name__ == "__main__":
    main()
