from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.config import settings
from app.core.database import Base

# Import all model modules so their tables are registered
# in Base.metadata before Alembic performs autogeneration.
import app.modules.organization.models  # noqa: F401
import app.modules.identity.models  # noqa: F401
import app.modules.access.models  # noqa: F401
import app.modules.catalog.models  # noqa: F401
import app.modules.inventory.models  # noqa: F401
import app.modules.crm.models  # noqa: F401
import app.modules.sales.models  # noqa: F401
import app.modules.purchasing.models  # noqa: F401
import app.modules.finance.models  # noqa: F401
import app.modules.billing.models  # noqa: F401
import app.modules.audit.models  # noqa: F401
import app.modules.ai.models  # noqa: F401
import app.modules.analytics.models  # noqa: F401
import app.modules.integrations.models  # noqa: F401
import app.modules.reliability.models  # noqa: F401


config = context.config


# Configure Python logging from alembic.ini.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# Use the exact same SQLAlchemy metadata as the application.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in offline mode."""

    url = str(settings.database_url)

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Configure Alembic and run migrations on an active connection."""

    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations using the application's database configuration."""

    connectable = async_engine_from_config(
        {
            "sqlalchemy.url": str(settings.database_url),
        },
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    import asyncio

    asyncio.run(run_migrations_online())
