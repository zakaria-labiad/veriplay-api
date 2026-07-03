from alembic import command
from alembic.config import Config

STABLE_SCHEMA_REVISION = "head"


def migrate() -> None:
    config = Config("migrations/alembic.ini")
    command.upgrade(config, STABLE_SCHEMA_REVISION)
    print(f"Database migrated to stable schema revision {STABLE_SCHEMA_REVISION}")


if __name__ == "__main__":
    migrate()
