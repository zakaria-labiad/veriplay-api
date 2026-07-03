import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from app.core.config import get_settings  # noqa: E402

STABLE_SCHEMA_REVISION = "head"


def configured_sqlite_path() -> Path:
    url = make_url(get_settings().database_url)
    if not url.drivername.startswith("sqlite") or not url.database or url.database == ":memory:":
        raise RuntimeError("reset only supports file-backed SQLite database URLs")
    return Path(url.database)


def reset() -> None:
    db_path = configured_sqlite_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
        print(f"Database deleted: {db_path}")
    else:
        print(f"Database already missing: {db_path}")

    config = Config("migrations/alembic.ini")
    command.upgrade(config, STABLE_SCHEMA_REVISION)
    print(f"Database migrated to stable schema revision {STABLE_SCHEMA_REVISION}")


if __name__ == "__main__":
    reset()
