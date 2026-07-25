from __future__ import annotations

from datetime import date, datetime, timedelta, timezone


class BillingPolicy:
    def calculate_due_date(self, issue_date: date) -> date:
        return issue_date + timedelta(days=30)

    def is_overdue(self, due_date: date, as_of: date | None = None) -> bool:
        check_date = as_of or datetime.now(timezone.utc).date()
        return check_date > due_date

    def is_first_of_month(self, d: date) -> bool:
        return d.day == 1

    def generate_period_label(self, year: int, month: int) -> str:
        return f"{year}-{month:02d}"
