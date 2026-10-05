"""Harden catalog product master contracts.

Revision ID: a6e3c1f4d8b2
Revises: f3c9a8d1e2b7
Create Date: 2026-09-12 00:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "a6e3c1f4d8b2"
down_revision = "f3c9a8d1e2b7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("product_type", sa.String(length=30), nullable=True))
    op.add_column("products", sa.Column("brand", sa.String(length=120), nullable=True))
    op.add_column("products", sa.Column("manufacturer", sa.String(length=120), nullable=True))
    op.add_column("products", sa.Column("manufacturer_part_number", sa.String(length=100), nullable=True))
    op.add_column("products", sa.Column("gtin", sa.String(length=14), nullable=True))
    op.add_column("products", sa.Column("hs_code", sa.String(length=20), nullable=True))
    op.add_column("products", sa.Column("country_of_origin", sa.String(length=2), nullable=True))
    op.add_column("products", sa.Column("external_reference", sa.String(length=100), nullable=True))
    op.add_column("products", sa.Column("published_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("products", sa.Column("discontinued_at", sa.DateTime(timezone=True), nullable=True))

    op.execute("UPDATE products SET product_type = 'physical' WHERE product_type IS NULL")
    op.execute("UPDATE products SET discontinued_at = updated_at WHERE status = 'discontinued' AND discontinued_at IS NULL")
    op.alter_column("products", "product_type", nullable=False)

    op.create_check_constraint("ck_categories_not_self_parent", "categories", "parent_id IS NULL OR parent_id != id")
    op.create_check_constraint("ck_products_tax_rate_range", "products", "tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)")
    op.create_check_constraint("ck_products_weight_non_negative", "products", "weight IS NULL OR weight >= 0")
    op.create_check_constraint("ck_products_min_stock_non_negative", "products", "min_stock_level IS NULL OR min_stock_level >= 0")
    op.create_check_constraint("ck_products_max_stock_non_negative", "products", "max_stock_level IS NULL OR max_stock_level >= 0")
    op.create_check_constraint("ck_products_reorder_point_non_negative", "products", "reorder_point IS NULL OR reorder_point >= 0")
    op.create_check_constraint(
        "ck_products_min_stock_lte_max_stock",
        "products",
        "min_stock_level IS NULL OR max_stock_level IS NULL OR min_stock_level <= max_stock_level",
    )
    op.create_check_constraint(
        "ck_products_reorder_point_lte_max_stock",
        "products",
        "reorder_point IS NULL OR max_stock_level IS NULL OR reorder_point <= max_stock_level",
    )
    op.create_check_constraint(
        "ck_products_product_type_valid",
        "products",
        "product_type IN ('physical', 'service', 'digital', 'bundle', 'component')",
    )
    op.create_check_constraint(
        "ck_products_discontinued_status_sync",
        "products",
        "(status = 'discontinued' AND discontinued_at IS NOT NULL) OR (status != 'discontinued')",
    )
    op.create_check_constraint("ck_product_variants_cost_price_non_negative", "product_variants", "cost_price IS NULL OR cost_price >= 0")
    op.create_check_constraint("ck_product_variants_weight_non_negative", "product_variants", "weight IS NULL OR weight >= 0")
    op.create_check_constraint("ck_price_list_entries_price_non_negative", "price_list_entries", "price >= 0")
    op.create_check_constraint(
        "ck_price_list_entries_compare_price_non_negative",
        "price_list_entries",
        "compare_at_price IS NULL OR compare_at_price >= 0",
    )
    op.create_check_constraint("ck_price_list_entries_cost_price_non_negative", "price_list_entries", "cost_price IS NULL OR cost_price >= 0")
    op.create_check_constraint("ck_price_list_entries_min_quantity_positive", "price_list_entries", "min_quantity >= 1")
    op.create_check_constraint(
        "ck_price_list_entries_quantity_range",
        "price_list_entries",
        "max_quantity IS NULL OR max_quantity >= min_quantity",
    )

    op.execute(
        """
        WITH ranked AS (
            SELECT id, row_number() OVER (
                PARTITION BY organization_id ORDER BY updated_at DESC, created_at DESC, id
            ) AS rn
            FROM price_lists
            WHERE is_default = TRUE
        )
        UPDATE price_lists
        SET is_default = FALSE
        FROM ranked
        WHERE price_lists.id = ranked.id AND ranked.rn > 1
        """
    )
    op.execute(
        """
        WITH ranked AS (
            SELECT id, row_number() OVER (
                PARTITION BY product_id ORDER BY display_order, created_at, id
            ) AS rn
            FROM product_images
            WHERE is_primary = TRUE
        )
        UPDATE product_images
        SET is_primary = FALSE
        FROM ranked
        WHERE product_images.id = ranked.id AND ranked.rn > 1
        """
    )

    op.drop_column("product_variants", "low_stock_threshold")
    op.drop_column("product_variants", "reserved_quantity")
    op.drop_column("product_variants", "stock_quantity")

    op.create_index("ix_categories_org_parent_active_order", "categories", ["organization_id", "parent_id", "is_active", "display_order"])
    op.create_index("ix_products_org_status_deleted", "products", ["organization_id", "status", "deleted_at"])
    op.create_index("ix_products_org_category_status", "products", ["organization_id", "category_id", "status"])
    op.create_index("ix_products_gtin", "products", ["gtin"])
    op.create_index("ix_products_brand", "products", ["brand"])
    op.create_index("ix_products_external_reference", "products", ["external_reference"])
    op.create_index("ix_product_variants_org_product_active", "product_variants", ["organization_id", "product_id", "is_active"])
    op.create_index("ix_product_images_product_order", "product_images", ["product_id", "display_order"])
    op.create_index("ix_price_lists_org_active_default", "price_lists", ["organization_id", "is_active", "is_default"])
    op.create_index("ix_price_list_entries_list_product_active", "price_list_entries", ["price_list_id", "product_id", "is_active"])
    op.create_index("uix_price_lists_default_per_org", "price_lists", ["organization_id"], unique=True, postgresql_where=sa.text("is_default = TRUE"))
    op.create_index("uix_product_images_primary_per_product", "product_images", ["product_id"], unique=True, postgresql_where=sa.text("is_primary = TRUE"))
    op.create_index(
        "uix_price_list_entries_base_product",
        "price_list_entries",
        ["price_list_id", "product_id"],
        unique=True,
        postgresql_where=sa.text("variant_id IS NULL AND is_active = TRUE"),
    )
    op.create_unique_constraint("uq_products_organization_gtin", "products", ["organization_id", "gtin"])
    op.create_unique_constraint(
        "uq_products_organization_external_reference",
        "products",
        ["organization_id", "external_reference"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_products_organization_external_reference", "products", type_="unique")
    op.drop_constraint("uq_products_organization_gtin", "products", type_="unique")
    op.drop_index("uix_price_list_entries_base_product", table_name="price_list_entries")
    op.drop_index("uix_product_images_primary_per_product", table_name="product_images")
    op.drop_index("uix_price_lists_default_per_org", table_name="price_lists")
    op.drop_index("ix_price_list_entries_list_product_active", table_name="price_list_entries")
    op.drop_index("ix_price_lists_org_active_default", table_name="price_lists")
    op.drop_index("ix_product_images_product_order", table_name="product_images")
    op.drop_index("ix_product_variants_org_product_active", table_name="product_variants")
    op.drop_index("ix_products_external_reference", table_name="products")
    op.drop_index("ix_products_brand", table_name="products")
    op.drop_index("ix_products_gtin", table_name="products")
    op.drop_index("ix_products_org_category_status", table_name="products")
    op.drop_index("ix_products_org_status_deleted", table_name="products")
    op.drop_index("ix_categories_org_parent_active_order", table_name="categories")

    op.add_column("product_variants", sa.Column("stock_quantity", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("product_variants", sa.Column("reserved_quantity", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("product_variants", sa.Column("low_stock_threshold", sa.Integer(), nullable=True))
    op.alter_column("product_variants", "stock_quantity", server_default=None)
    op.alter_column("product_variants", "reserved_quantity", server_default=None)

    op.drop_constraint("ck_price_list_entries_quantity_range", "price_list_entries", type_="check")
    op.drop_constraint("ck_price_list_entries_min_quantity_positive", "price_list_entries", type_="check")
    op.drop_constraint("ck_price_list_entries_cost_price_non_negative", "price_list_entries", type_="check")
    op.drop_constraint("ck_price_list_entries_compare_price_non_negative", "price_list_entries", type_="check")
    op.drop_constraint("ck_price_list_entries_price_non_negative", "price_list_entries", type_="check")
    op.drop_constraint("ck_product_variants_weight_non_negative", "product_variants", type_="check")
    op.drop_constraint("ck_product_variants_cost_price_non_negative", "product_variants", type_="check")
    op.drop_constraint("ck_products_discontinued_status_sync", "products", type_="check")
    op.drop_constraint("ck_products_product_type_valid", "products", type_="check")
    op.drop_constraint("ck_products_reorder_point_lte_max_stock", "products", type_="check")
    op.drop_constraint("ck_products_min_stock_lte_max_stock", "products", type_="check")
    op.drop_constraint("ck_products_reorder_point_non_negative", "products", type_="check")
    op.drop_constraint("ck_products_max_stock_non_negative", "products", type_="check")
    op.drop_constraint("ck_products_min_stock_non_negative", "products", type_="check")
    op.drop_constraint("ck_products_weight_non_negative", "products", type_="check")
    op.drop_constraint("ck_products_tax_rate_range", "products", type_="check")
    op.drop_constraint("ck_categories_not_self_parent", "categories", type_="check")

    op.drop_column("products", "discontinued_at")
    op.drop_column("products", "published_at")
    op.drop_column("products", "external_reference")
    op.drop_column("products", "country_of_origin")
    op.drop_column("products", "hs_code")
    op.drop_column("products", "gtin")
    op.drop_column("products", "manufacturer_part_number")
    op.drop_column("products", "manufacturer")
    op.drop_column("products", "brand")
    op.drop_column("products", "product_type")
