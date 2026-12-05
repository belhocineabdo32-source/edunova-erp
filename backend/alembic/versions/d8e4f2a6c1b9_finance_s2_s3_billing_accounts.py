"""S2 + S3 — billing accounts and payment allocation (ADR-049; ADR-050).

Additive and non-destructive (FINANCE-S2-S3-IMPLEMENTATION-AUTHORIZATION-
BRIEF-2026-12-05 §2.1):

  * ``billingaccountstatus`` — NEW PG enum, OPEN / CLOSED only.
  * ``billing_accounts`` — no balance column (D-4: derived), no
    guardian/family column (ADR-037 §18.7).
  * ``billing_account_members`` — membership keyed by ``student_id``
    (D-6); ``UNIQUE (tenant_id, billing_account_id, student_id)``.
  * ``payment_allocations`` — account credit applied to one invoice, no
    ``payment_id``, ``amount > 0``, ``UNIQUE (reversal_of_id)``.
  * ``payments`` — ``invoice_id`` NOT NULL -> NULL, new
    ``billing_account_id`` column, XOR constraint
    ``ck_payment_single_anchor``.

No backfill and no row rewrite: every existing payment satisfies the XOR
by construction (``invoice_id`` was NOT NULL). Impact check recorded in
``governance/FINANCE-S2-S3-PAYMENTS-INVOICE-ID-NULLABLE-IMPACT-CHECK-
2026-12-05.md`` before this file was written.

Downgrade drops exactly what upgrade added. **IRREVERSIBLE AFTER FIRST
ACCOUNT PAYMENT**: restoring ``invoice_id NOT NULL`` fails while any
account payment row exists — by design, the downgrade never fabricates an
invoice anchor and never deletes money rows.
"""

import sqlalchemy as sa
from alembic import context, op

revision = "d8e4f2a6c1b9"
down_revision = "p2i1n2l3i4n5"
branch_labels = None
depends_on = None

PAYMENTS = "payments"
ACCOUNTS = "billing_accounts"
MEMBERS = "billing_account_members"
ALLOCATIONS = "payment_allocations"
ENUM_NAME = "billingaccountstatus"

XOR_PAYMENT_ANCHOR = (
    "(invoice_id IS NOT NULL AND billing_account_id IS NULL) OR "
    "(invoice_id IS NULL AND billing_account_id IS NOT NULL)"
)


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def _billing_status() -> sa.Enum:
    """``billingaccountstatus`` type — OPEN / CLOSED, no more."""
    if _is_postgresql():
        return sa.dialects.postgresql.ENUM(
            "OPEN",
            "CLOSED",
            name=ENUM_NAME,
            create_type=False,
        )
    return sa.Enum(
        "OPEN",
        "CLOSED",
        name=ENUM_NAME,
        native_enum=False,
    )


def upgrade() -> None:
    status_type = _billing_status()
    if _is_postgresql():
        status_type.create(op.get_bind(), checkfirst=True)

    op.create_table(
        ACCOUNTS,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("label", sa.String(length=200), nullable=False),
        sa.Column("status", status_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
    )
    op.create_index(
        "ix_billing_accounts_tenant_id", ACCOUNTS, ["tenant_id"]
    )

    op.create_table(
        MEMBERS,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("billing_account_id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["billing_account_id"],
            [f"{ACCOUNTS}.id"],
            name="fk_billing_account_members_account",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name="fk_billing_account_members_student",
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "billing_account_id",
            "student_id",
            name="uq_billing_account_member",
        ),
    )
    op.create_index(
        "ix_billing_account_members_tenant_id", MEMBERS, ["tenant_id"]
    )
    op.create_index(
        "ix_billing_account_members_billing_account_id",
        MEMBERS,
        ["billing_account_id"],
    )

    op.create_table(
        ALLOCATIONS,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("billing_account_id", sa.String(length=36), nullable=False),
        sa.Column("invoice_id", sa.String(length=36), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reversal_of_id", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "amount > 0", name="ck_allocation_amount_positive"
        ),
        sa.ForeignKeyConstraint(
            ["billing_account_id"],
            [f"{ACCOUNTS}.id"],
            name="fk_payment_allocations_account",
        ),
        sa.ForeignKeyConstraint(
            ["invoice_id"],
            ["invoices.id"],
            name="fk_payment_allocations_invoice",
        ),
        sa.ForeignKeyConstraint(
            ["reversal_of_id"],
            [f"{ALLOCATIONS}.id"],
            name="fk_payment_allocations_reversal",
        ),
        sa.UniqueConstraint(
            "reversal_of_id", name="uq_payment_allocation_reversal"
        ),
    )
    op.create_index(
        "ix_payment_allocations_tenant_id", ALLOCATIONS, ["tenant_id"]
    )
    op.create_index(
        "ix_payment_allocations_billing_account_id",
        ALLOCATIONS,
        ["billing_account_id"],
    )
    op.create_index(
        "ix_payment_allocations_invoice_id", ALLOCATIONS, ["invoice_id"]
    )

    # --- payments: XOR anchors ------------------------------------------------
    if _is_postgresql():
        op.add_column(
            PAYMENTS,
            sa.Column(
                "billing_account_id", sa.String(length=36), nullable=True
            ),
        )
        op.alter_column(
            PAYMENTS,
            "invoice_id",
            existing_type=sa.String(length=36),
            nullable=True,
        )
        op.create_foreign_key(
            "fk_payments_billing_account",
            PAYMENTS,
            ACCOUNTS,
            ["billing_account_id"],
            ["id"],
        )
        op.create_check_constraint(
            "ck_payment_single_anchor", PAYMENTS, XOR_PAYMENT_ANCHOR
        )
    else:
        # SQLite: recreate the table to drop NOT NULL (batch mode).
        with op.batch_alter_table(PAYMENTS) as batch_op:
            batch_op.add_column(
                sa.Column(
                    "billing_account_id", sa.String(length=36), nullable=True
                )
            )
            batch_op.alter_column(
                "invoice_id",
                existing_type=sa.String(length=36),
                nullable=True,
            )
            batch_op.create_foreign_key(
                "fk_payments_billing_account",
                ACCOUNTS,
                ["billing_account_id"],
                ["id"],
            )
            batch_op.create_check_constraint(
                "ck_payment_single_anchor", XOR_PAYMENT_ANCHOR
            )
    op.create_index(
        "ix_payments_billing_account_id",
        PAYMENTS,
        ["billing_account_id"],
    )


def downgrade() -> None:
    # IRREVERSIBLE AFTER FIRST ACCOUNT PAYMENT: the NOT NULL restore below
    # fails while any account payment row exists. Nothing is fabricated and
    # nothing is deleted.
    op.drop_index("ix_payments_billing_account_id", table_name=PAYMENTS)
    if _is_postgresql():
        op.drop_constraint(
            "ck_payment_single_anchor", PAYMENTS, type_="check"
        )
        op.drop_constraint(
            "fk_payments_billing_account", PAYMENTS, type_="foreignkey"
        )
        op.alter_column(
            PAYMENTS,
            "invoice_id",
            existing_type=sa.String(length=36),
            nullable=False,
        )
        op.drop_column(PAYMENTS, "billing_account_id")
    else:
        # SQLite batch rebuild: the check/FK text still names the column
        # being dropped, so both constraints must go in the same rebuild.
        with op.batch_alter_table(PAYMENTS) as batch_op:
            batch_op.drop_constraint(
                "ck_payment_single_anchor", type_="check"
            )
            batch_op.drop_constraint(
                "fk_payments_billing_account", type_="foreignkey"
            )
            batch_op.drop_column("billing_account_id")
            batch_op.alter_column(
                "invoice_id",
                existing_type=sa.String(length=36),
                nullable=False,
            )

    op.drop_index(
        "ix_payment_allocations_invoice_id", table_name=ALLOCATIONS
    )
    op.drop_index(
        "ix_payment_allocations_billing_account_id", table_name=ALLOCATIONS
    )
    op.drop_index(
        "ix_payment_allocations_tenant_id", table_name=ALLOCATIONS
    )
    op.drop_table(ALLOCATIONS)

    op.drop_index(
        "ix_billing_account_members_billing_account_id",
        table_name=MEMBERS,
    )
    op.drop_index(
        "ix_billing_account_members_tenant_id", table_name=MEMBERS
    )
    op.drop_table(MEMBERS)

    op.drop_index("ix_billing_accounts_tenant_id", table_name=ACCOUNTS)
    op.drop_table(ACCOUNTS)

    if _is_postgresql():
        sa.dialects.postgresql.ENUM(name=ENUM_NAME).drop(
            op.get_bind(), checkfirst=True
        )
