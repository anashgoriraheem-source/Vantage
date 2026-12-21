# Development Workflow

Per phase (directive §7): inspect → plan → implement → tests → run tests →
fix → regression-check → docs → end-to-end verify → meaningful commit →
push → verify remote hash. Never mark a phase complete without executed evidence;
never report tests passing without running them.

Local gates: `ruff check` + `ruff format --check`, `mypy app`,
`pytest` (coverage fail-under 80 in `backend/pyproject.toml`), `scripts/verify_backend.py`.
CI: `.github/workflows/backend-tests.yml` (ruff + pytest on backend paths).

Branch/commit policy: `main`, no force-push; messages like
`feat(phase-01): establish complete VANTAGE backend foundation`.
Secrets: only `backend/.env.example` placeholders committed; real `.env` ignored.
