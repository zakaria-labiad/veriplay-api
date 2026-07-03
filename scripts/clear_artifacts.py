import shutil
from pathlib import Path

ARTIFACTS = [
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "htmlcov",
    "coverage.xml",
]


def clear_artifacts() -> None:
    for raw_path in ARTIFACTS:
        path = Path(raw_path)
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        elif path.exists():
            path.unlink()

    for log_path in Path.cwd().glob("*.log"):
        log_path.unlink()

    print("Backend artifacts cleared")


if __name__ == "__main__":
    clear_artifacts()
