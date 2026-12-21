"""End-to-end smoke check via TestClient (no server process needed)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import Settings
from app.main import create_app


def main() -> int:
    settings = Settings()  # respects backend/.env if present
    client = TestClient(create_app(settings))
    failures = 0
    for path in (
        "/api/v1/health",
        "/api/v1/system/status",
        "/api/v1/system/version",
        "/api/v1/system/capabilities",
    ):
        response = client.get(path)
        ok = response.status_code == 200
        failures += 0 if ok else 1
        print(f"{'OK ' if ok else 'FAIL'} {response.status_code} {path}")
        if not ok:
            print(response.text[:500])
    print("verify_backend:", "PASS" if failures == 0 else f"{failures} FAILURES")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
