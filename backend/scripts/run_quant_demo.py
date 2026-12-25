"""Run Phase-4 quantitative endpoints against the LOCAL dev DB (real data).

Prerequisites (from backend/): alembic upgrade head; ingest_yahoo_nifty.py.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


def _get(client: TestClient, path: str, params: dict | None = None) -> None:
    r = client.get(path, params=params or {})
    print(f"\n== GET {path} -> {r.status_code}")
    body = r.json()
    if r.status_code == 200:
        print(json.dumps(body.get("result", body), indent=1, default=str)[:1200])
        print("warnings:", body.get("warnings"))
        print("limitations:", body.get("limitations"))
    else:
        print(json.dumps(body, indent=1, default=str)[:600])


def main() -> int:
    client = TestClient(create_app(Settings()))
    listing = client.get("/api/v1/instruments").json()
    if not listing.get("items"):
        print("No instruments in dev DB — run scripts/ingest_yahoo_nifty.py first.")
        return 1
    inst = listing["items"][0]["id"]
    base = f"/api/v1/quantitative/instruments/{inst}"
    for name in ("returns", "drawdown", "risk-metrics", "statistics", "time-series"):
        _get(client, f"{base}/{name}")
    _get(client, f"{base}/benchmark-analysis")  # only 1 series stored -> honest 422
    r = client.post(
        "/api/v1/quantitative/portfolio/analyze",
        json={"weights": {inst: 1.0}},
    )
    print(f"\n== POST portfolio/analyze (single-asset weight 1.0) -> {r.status_code}")
    print(json.dumps(r.json().get("result", r.json()), indent=1, default=str)[:800])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
