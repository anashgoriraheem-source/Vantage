# Quantitative Testing

Commands (from `backend/`): `.venv\Scripts\python.exe -m pytest`,
`-m ruff check app tests scripts`, `-m mypy app` (on this dev machine the
mypy CLI entrypoint hits a Windows App-Control DLL block; verified instead
via `mypy.api.run(['app','--no-incremental'])` → Success, 122 files),
`scripts/run_quant_demo.py`, `scripts/verify_backend.py`.
Unit (`tests/unit/test_quantitative_calculations.py`): hand-computed returns,
CAGR (100→121/504 intervals = 10%), moment-based skew/kurtosis cross-check,
drawdown episodes incl. unrecovered, Sharpe/Sortino vs `statistics` module,
zero-vol → null (regression-tested: constant series previously returned 8.7e16),
exact beta=2/alpha=0.001 regression, portfolio daily-rebalanced vs buy-hold
(+3.0% hand case), weight validation, ranking missing-metric handling,
deterministic bootstrap.
API (`tests/api/test_quantitative.py`): SYNTHETIC labelled fixtures (130
sessions, ALT returns ≡ 2× BENCH), all endpoints, 422 insufficient/invalid
weights, 404 missing, persisted compare/rank calculation_id.
Coverage gate 80% in pyproject; Phase-4 completion run reported in commit.
Synthetic fixtures are test-only and never written to the dev database.
