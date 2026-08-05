from __future__ import annotations

"""Finance persistence package (ADR-035 §8/§9).

Core-table shapes + zero-translation mappers + tenant-scoped SQLAlchemy
repositories for the ratified Accounts Receivable catalog
(FinancialContract / Invoice / Payment — 1:1 with the live legacy tables
+ the additive ``tenant_id``/``version`` columns from migration
c9d4e5f6a7b8).
"""