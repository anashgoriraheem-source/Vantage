"""Report environment readiness (non-fatal checks). Run from backend/ dir.

.venv\\Scripts\\python.exe scripts/check_environment.py
"""

import shutil
import sys


def main() -> int:
    print(f"Python: {sys.version.split()[0]} ({sys.executable})")
    print(f"Python >=3.12: {sys.version_info >= (3, 12)}")
    for tool in ("git", "docker", "psql"):
        found = shutil.which(tool)
        print(f"{tool}: {found or 'NOT FOUND (optional for local SQLite dev)'}")
    try:
        import fastapi
        import sqlalchemy

        print(f"FastAPI: {fastapi.__version__} | SQLAlchemy: {sqlalchemy.__version__}")
    except ImportError as exc:
        print(f"Dependencies missing: {exc} — run pip install -r requirements-dev.txt")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
