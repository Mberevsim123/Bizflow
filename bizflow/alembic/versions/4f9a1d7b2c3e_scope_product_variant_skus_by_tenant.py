"""Scope product variant SKUs by tenant

Revision ID: 4f9a1d7b2c3e
Revises: 8ab1324d6707
Create Date: 2026-09-05 20:55:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "4f9a1d7b2c3e"
down_revision: Union[str, Sequence[str], None] = "8ab1324d6707"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "product_variants",
        sa.Column("organization_id", sa.Uuid(), nullable=True),
    )
    op.execute(
        """
        UPDATE product_variants AS pv
        SET organization_id = p.organization_id
        FROM products AS p
        WHERE pv.product_id = p.id
        """
    )
    op.alter_column("product_variants", "organization_id", nullable=False)
    op.create_foreign_key(
        op.f("fk_product_variants_organization_id_organizations"),
        "product_variants",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.drop_constraint("uq_product_variants_sku", "product_variants", type_="unique")
    op.create_unique_constraint(
        "uq_product_variants_org_sku",
        "product_variants",
        ["organization_id", "sku"],
    )
    op.create_index(
        "ix_product_variants_organization_id",
        "product_variants",
        ["organization_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_product_variants_organization_id", table_name="product_variants")
    op.drop_constraint("uq_product_variants_org_sku", "product_variants", type_="unique")
    op.create_unique_constraint("uq_product_variants_sku", "product_variants", ["sku"])
    op.drop_constraint(
        op.f("fk_product_variants_organization_id_organizations"),
        "product_variants",
        type_="foreignkey",
    )
    op.drop_column("product_variants", "organization_id")
