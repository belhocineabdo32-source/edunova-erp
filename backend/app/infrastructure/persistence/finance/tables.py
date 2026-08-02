from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Integer, MetaData, String, Table, Text

metadata = MetaData()

billing_account_table = Table(
    "billing_accounts",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("student_id", String(36), nullable=False, index=True),
    Column("billing_contact_id", String(36), nullable=True),
    Column("billing_contact", Text, nullable=True),
    Column("status", String(20), nullable=False, default="ACTIVE"),
    Column("receipt_counter", Integer, nullable=False, default=0),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

payment_request_table = Table(
    "payment_requests",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("billing_account_id", String(36), nullable=False, index=True),
    Column("enrollment_id", String(36), nullable=False, default=""),
    Column("study_contract_id", String(36), nullable=True),
    Column("group_id", String(36), nullable=False, default=""),
    Column("period_start", DateTime(timezone=True), nullable=True),
    Column("period_end", DateTime(timezone=True), nullable=True),
    Column("due_date", DateTime(timezone=True), nullable=True),
    Column("status", String(20), nullable=False, default="DRAFT"),
    Column("subtotal_amount", Float, nullable=False, default=0.0),
    Column("discount_total_amount", Float, nullable=False, default=0.0),
    Column("line_items_json", Text, nullable=True),
    Column("discounts_json", Text, nullable=True),
    Column("allocations_json", Text, nullable=True),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

payment_table = Table(
    "payments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("billing_account_id", String(36), nullable=False, index=True),
    Column("amount", Float, nullable=False, default=0.0),
    Column("method", String(20), nullable=False, default="CASH"),
    Column("cash_session_id", String(36), nullable=True),
    Column("received_by", String(255), nullable=False, default=""),
    Column("received_at", DateTime(timezone=True), nullable=True),
    Column("receipt_number", String(50), nullable=False, unique=True),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

refund_table = Table(
    "refunds",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("billing_account_id", String(36), nullable=False, index=True),
    Column("payment_request_id", String(36), nullable=True),
    Column("amount", Float, nullable=False, default=0.0),
    Column("type", String(20), nullable=False, default="CASH_RETURN"),
    Column("reason", String(500), nullable=False, default=""),
    Column("authorized_by", String(255), nullable=False, default=""),
    Column("processed_at", DateTime(timezone=True), nullable=True),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

credit_transfer_table = Table(
    "credit_transfers",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("billing_account_id", String(36), nullable=False, index=True),
    Column("target_billing_account_id", String(36), nullable=False, default=""),
    Column("amount", Float, nullable=False, default=0.0),
    Column("authorized_by", String(255), nullable=False, default=""),
    Column("transferred_at", DateTime(timezone=True), nullable=True),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

ledger_entry_table = Table(
    "ledger_entries",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("billing_account_id", String(36), nullable=False, index=True),
    Column("entry_type", String(10), nullable=False),
    Column("amount", Float, nullable=False, default=0.0),
    Column("description", String(500), nullable=False, default=""),
    Column("reference_id", String(36), nullable=True),
    Column("reference_type", String(30), nullable=True),
    Column("recorded_at", DateTime(timezone=True), nullable=True),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
)

cash_session_table = Table(
    "cash_sessions",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("cashier_id", String(36), nullable=False, index=True),
    Column("status", String(25), nullable=False, default="OPEN"),
    Column("opening_balance", Float, nullable=False, default=0.0),
    Column("closing_balance", Float, nullable=True),
    Column("opened_at", DateTime(timezone=True), nullable=True),
    Column("closed_at", DateTime(timezone=True), nullable=True),
    Column("movements_json", Text, nullable=True),
    Column("version", Integer, nullable=False, default=1),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)
