"""align ai default model contracts

Revision ID: f3c9a8d1e2b7
Revises: e4a7b2c9d6f1
Create Date: 2026-09-07 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op


revision: str = "f3c9a8d1e2b7"
down_revision: Union[str, None] = "e4a7b2c9d6f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


LEGACY_GEMINI_MODELS = (
    "gemini-1.5-pro",
    "gemini-1.5-flash",
    "gemini-2.0-flash",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
)
CANONICAL_GEMINI_MODEL = "gemini-3.6-flash"


def _quoted_model_list() -> str:
    return ", ".join(f"'{model}'" for model in LEGACY_GEMINI_MODELS)


def upgrade() -> None:
    legacy_models = _quoted_model_list()
    op.execute(
        f"""
        UPDATE ai_conversations
        SET model = '{CANONICAL_GEMINI_MODEL}'
        WHERE model IN ({legacy_models})
        """
    )
    op.execute(
        f"""
        UPDATE ai_configs
        SET default_model = '{CANONICAL_GEMINI_MODEL}'
        WHERE default_model IN ({legacy_models})
        """
    )


def downgrade() -> None:
    # The upgrade intentionally normalizes stale defaults. Existing rows may
    # already represent explicit user/provider choices, so downgrading should
    # not rewrite current data back to a retired model.
    pass
