# Setup Guide — Windows 11 / PowerShell (Phase 1)

Prerequisite: Python 3.12+ (`py -3.12 --version`; 3.13 also works, `requires-python>=3.12`).
Docker/PostgreSQL are optional for local SQLite development.

```powershell
cd "C:\Users\Anash\VANTAGE trading assistant\backend"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
copy .env.example .env        # optional; safe dev defaults otherwise
python -m alembic upgrade head
python scripts\check_environment.py
python scripts\verify_backend.py
python -m pytest              # 28 tests, coverage gate 80%
python -m ruff check app tests scripts
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Verify: http://127.0.0.1:8000/api/v1/health · /api/v1/system/status ·
/docs (Swagger, dev only) · /openapi.json · /redoc.

Docker (optional, not required locally): `docker compose up --build`
(backend + PostgreSQL 16; see `backend/docker-compose.yml`). Docker was not
available on the Phase-1 development machine — config is YAML-validated but
image build is unverified there; do not claim Docker success without running it.
