"""Alembic environment — async SQLAlchemy with auto-generate support."""
import asyncio
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import all models so Alembic can detect them
from mip.core.database import Base  # noqa: F401
from mip.core.config import settings
import mip.models.user  # noqa: F401
import mip.models.meeting  # noqa: F401

target_metadata = Base.metadata

# Override sqlalchemy.url with env value
if settings.DB_MODE == "local":
    # SQLite mode: use aiosqlite URL for async, sqlite for sync
    config.set_main_option("sqlalchemy.url", settings.LOCAL_DB_URL.replace("+aiosqlite", ""))
else:
    config.set_main_option("sqlalchemy.url", settings.DATABASE_SYNC_URL)


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    from sqlalchemy.ext.asyncio import create_async_engine
    db_url = settings.LOCAL_DB_URL if settings.DB_MODE == "local" else settings.DATABASE_URL
    connectable = create_async_engine(
        db_url,
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
