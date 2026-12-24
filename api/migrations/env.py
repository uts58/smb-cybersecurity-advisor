import sys
from logging.config import fileConfig

from alembic import context

from api import models  # noqa: F401  registers the tables on Base.metadata
from api.config import Settings
from api.database import Base, make_engine
from vendor import ConfigError


def run(connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    sys.exit("Offline mode is not supported. Run migrations against a database.")

# The tests pass their own connection. The command line does not.
connection = context.config.attributes.get("connection")
if connection is not None:
    run(connection)
else:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)
    try:
        engine = make_engine(Settings())
    except ConfigError as e:
        sys.exit(f"Migrations not run: {e}")
    with engine.connect() as connection:
        run(connection)
