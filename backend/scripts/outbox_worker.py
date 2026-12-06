"""Outbox worker CLI — scheduled drain for the transactional outbox.

Drains PENDING outbox facts for every tenant. Deferred event types
(``PaymentRecorded`` / ``AttendanceRecorded`` — the S6 / I-003 entitlement
path) are intentionally left PENDING until their activation slice is
authorized; enabling a cross-BC consumer here would apply a rejected rule.

Usage:
  python -m scripts.outbox_worker --once
  python -m scripts.outbox_worker --interval 15          # daemon loop
  python -m scripts.outbox_worker --once --batch-size 500

Exit codes:
  0  pass completed, no FAILED rows and no errors
  1  FAILED rows present or a tenant drain errored
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

# Allow both `python scripts/outbox_worker.py` and `python -m scripts.outbox_worker`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import sessionmaker

from app.db.session import engine
from app.infrastructure.messaging.outbox_worker import OutboxWorker

# Dev settings enable engine echo; the worker logs its own summary.
engine.echo = False


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--once", action="store_true",
        help="run a single drain pass and exit (default: daemon loop)",
    )
    parser.add_argument(
        "--interval", type=float, default=15.0,
        help="seconds between passes in daemon mode (default: 15)",
    )
    parser.add_argument(
        "--batch-size", type=int, default=100,
        help="entries per tenant per pass (default: 100)",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    worker = OutboxWorker(session_factory, batch_size=args.batch_size)

    if args.once:
        result = worker.run_once()
        print(
            f"tenants={result.tenants} published={result.published} "
            f"failed={result.failed} deferred_pending={result.deferred_pending} "
            f"errors={result.errors}"
        )
        print(
            "Deferred event types stay PENDING by owner decision "
            "(S6 / I-003 not authorized): PaymentRecorded, AttendanceRecorded."
        )
        raise SystemExit(0 if result.healthy else 1)

    try:
        worker.run_forever(interval_seconds=args.interval)
    except KeyboardInterrupt:
        print("Outbox worker stopped.")


if __name__ == "__main__":
    main()
