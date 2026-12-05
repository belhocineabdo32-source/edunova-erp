"""S4 + S5 + S7 — package price, group package, book sales, refunds detail.

Additive and non-destructive (FINANCE-COMPLETION-AUTHORIZATION-2026-12-05):

  * ``book_packages.price_amount`` / ``currency`` — the package VERSION
    price (S4 / F-DP-03). NULL means configuration-only.
  * ``groups.book_package_id`` — the logical package assignment (points at
    ``book_packages.entity_id``; text only, no FK because the books table
    holds one row per version).
  * ``financial_contracts.book_fee`` / ``book_package_version_id`` — the
    price captured at contracting time plus its provenance.
  * ``book_sales`` / ``book_sale_items`` — S5 (F-DP-04): books sold on an
    existing enrollment contract, with the unit price captured on the line.
  * ``refunds.reason_code`` (CHECK-constrained) / ``created_by`` — S7.

No backfill: every existing row keeps NULL in the new columns, which is
the documented "not recorded" value. Downgrade drops exactly what upgrade
added; recorded book sales would block nothing, but the rows are dropped
with their table by design.
"""

import sqlalchemy as sa
from alembic import context, op

revision = "e9f5a3c2b1d7"
down_revision = "d8e4f2a6c1b9"
branch_labels = None
depends_on = None

PACKAGES = "book_packages"
GROUPS = "groups"
CONTRACTS = "financial_contracts"
REFUNDS = "refunds"
SALES = "book_sales"
SALE_ITEMS = "book_sale_items"

REFUND_REASON_CODES = (
    "reason_code IS NULL OR reason_code IN "
    "('DUPLICATE','WITHDRAWAL','OVERPAYMENT','ERROR','GOODWILL','OTHER')"
)
BOOK_FEE_PROVENANCE = (
    "book_fee IS NULL OR (book_fee >= 0 AND "
    "book_package_version_id IS NOT NULL)"
)


def _is_postgresql() -> bool:
    return context.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    # --- book_packages: version price ----------------------------------------
    with op.batch_alter_table(PACKAGES) as batch_op:
        batch_op.add_column(
            sa.Column("price_amount", sa.Numeric(12, 2), nullable=True)
        )
        batch_op.add_column(
            sa.Column("currency", sa.String(length=10), nullable=True)
        )

    # --- groups: logical package assignment ----------------------------------
    with op.batch_alter_table(GROUPS) as batch_op:
        batch_op.add_column(
            sa.Column("book_package_id", sa.String(length=36), nullable=True)
        )
    op.create_index(
        "ix_groups_book_package_id", GROUPS, ["book_package_id"]
    )

    # --- financial_contracts: captured book fee ------------------------------
    with op.batch_alter_table(CONTRACTS) as batch_op:
        batch_op.add_column(
            sa.Column("book_fee", sa.Numeric(12, 2), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "book_package_version_id", sa.String(length=36), nullable=True
            )
        )
        batch_op.create_check_constraint(
            "ck_contract_book_fee_provenance", BOOK_FEE_PROVENANCE
        )

    # --- refunds: cause token + recorder -------------------------------------
    with op.batch_alter_table(REFUNDS) as batch_op:
        batch_op.add_column(
            sa.Column("reason_code", sa.String(length=32), nullable=True)
        )
        batch_op.add_column(
            sa.Column("created_by", sa.String(length=36), nullable=True)
        )
        batch_op.create_check_constraint(
            "ck_refund_reason_code", REFUND_REASON_CODES
        )

    # --- book_sales / book_sale_items ---------------------------------------
    op.create_table(
        SALES,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column("enrollment_id", sa.String(length=36), nullable=False),
        sa.Column("contract_id", sa.String(length=36), nullable=False),
        sa.Column("invoice_id", sa.String(length=36), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("sold_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sold_by", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "total_amount >= 0", name="ck_book_sale_total_non_negative"
        ),
    )
    op.create_index("ix_book_sales_tenant_id", SALES, ["tenant_id"])
    op.create_index("ix_book_sales_enrollment_id", SALES, ["enrollment_id"])

    op.create_table(
        SALE_ITEMS,
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=36), nullable=False),
        sa.Column("book_sale_id", sa.String(length=36), nullable=False),
        sa.Column("product_entity_id", sa.String(length=36), nullable=False),
        sa.Column(
            "product_version_id", sa.String(length=36), nullable=True
        ),
        sa.Column("product_name", sa.String(length=200), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("line_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("quantity >= 1", name="ck_book_sale_item_quantity"),
        sa.CheckConstraint(
            "unit_amount >= 0 AND line_amount >= 0",
            name="ck_book_sale_item_amounts",
        ),
        sa.ForeignKeyConstraint(
            ["book_sale_id"],
            [f"{SALES}.id"],
            name="fk_book_sale_items_sale",
        ),
    )
    op.create_index(
        "ix_book_sale_items_tenant_id", SALE_ITEMS, ["tenant_id"]
    )
    op.create_index(
        "ix_book_sale_items_sale", SALE_ITEMS, ["tenant_id", "book_sale_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_book_sale_items_sale", table_name=SALE_ITEMS)
    op.drop_index("ix_book_sale_items_tenant_id", table_name=SALE_ITEMS)
    op.drop_table(SALE_ITEMS)
    op.drop_index("ix_book_sales_enrollment_id", table_name=SALES)
    op.drop_index("ix_book_sales_tenant_id", table_name=SALES)
    op.drop_table(SALES)

    with op.batch_alter_table(REFUNDS) as batch_op:
        batch_op.drop_constraint("ck_refund_reason_code", type_="check")
        batch_op.drop_column("created_by")
        batch_op.drop_column("reason_code")

    with op.batch_alter_table(CONTRACTS) as batch_op:
        batch_op.drop_constraint(
            "ck_contract_book_fee_provenance", type_="check"
        )
        batch_op.drop_column("book_package_version_id")
        batch_op.drop_column("book_fee")

    op.drop_index("ix_groups_book_package_id", table_name=GROUPS)
    with op.batch_alter_table(GROUPS) as batch_op:
        batch_op.drop_column("book_package_id")

    with op.batch_alter_table(PACKAGES) as batch_op:
        batch_op.drop_column("currency")
        batch_op.drop_column("price_amount")
