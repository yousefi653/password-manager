from logging.config import fileConfig

from alembic import context
from sqlalchemy import URL, create_engine

from migrations.config import migration_settings
from server.app.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# SQLAlchemy models metadata
target_metadata = Base.metadata

# DATABASE URL
url = URL.create(
    drivername="postgresql+psycopg",
    username=migration_settings.VAULT_OWNER_USER,
    password=migration_settings.VAULT_OWNER_PASSWORD.get_secret_value(),
    host="localhost",
    port=5432,
    database=migration_settings.DB_NAME,
)

def run_migrations_offline() -> None:
    """Run migrations without an active database connection."""

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations using an active database connection."""
    engine = create_engine(url=url)

    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
