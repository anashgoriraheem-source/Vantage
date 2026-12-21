"""Run Phase-3 intelligence against the LOCAL dev DB (real ingested data).

Prerequisites (from backend/): alembic upgrade head; ingest_yahoo_nifty.py.
Prints actual responses; insufficient-data endpoints report honestly.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


def _show(client: TestClient, path: str, params: dict | None = None) -> dict:
    response = client.get(path, params=params or {})
    print(f"\n== GET {path} -> {response.status_code}")
    body = response.json()
    if response.status_code == 200:
        shown = body.get("result", body) if isinstance(body, dict) else body
        print(json.dumps(shown, indent=1, default=str)[:1600])
        if isinstance(body, dict):
            print("interpretation:", body.get("interpretation"))
            print("limitations:", body.get("limitations"))
    else:
        print(json.dumps(body, indent=1, default=str)[:800])
    return body


def main() -> int:
    settings = Settings()
    client = TestClient(create_app(settings))
    instruments = client.get("/api/v1/instruments").json()
    print("instruments:", instruments.get("total"))
    if not instruments.get("items"):
        print("No instruments in dev DB — run scripts/ingest_yahoo_nifty.py first.")
        return 1
    inst_id = instruments["items"][0]["id"]
    _show(client, "/api/v1/intelligence/market/overview", {"instrument_id": inst_id, "window": 60})
    _show(client, "/api/v1/intelligence/market/breadth")
    _show(client, f"/api/v1/intelligence/instruments/{inst_id}/performance", {"window": 60})
    _show(client, f"/api/v1/intelligence/instruments/{inst_id}/volatility")
    _show(client, "/api/v1/intelligence/regimes/current", {"instrument_id": inst_id, "window": 60})
    _show(client, "/api/v1/intelligence/sectors/overview", {"window": 20})
    _show(client, "/api/v1/intelligence/methodologies")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
