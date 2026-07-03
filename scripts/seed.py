import asyncio
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from app.seeders.seed import seed  # noqa: E402


async def main() -> None:
    await seed()
    print("Seeding complete")


if __name__ == "__main__":
    asyncio.run(main())
