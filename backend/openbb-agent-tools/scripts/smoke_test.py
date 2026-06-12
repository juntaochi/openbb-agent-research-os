"""Smoke test for the local canonical OpenBB environment."""

from __future__ import annotations

import importlib.metadata
import sys


def main() -> int:
    print(f"python: {sys.version.split()[0]}")
    print(f"openbb: {importlib.metadata.version('openbb')}")

    try:
        from openbb import obb  # type: ignore
    except Exception as exc:
        print(f"FAILED: could not import `obb` from openbb: {exc!r}")
        return 1

    print("import ok: from openbb import obb")

    try:
        result = obb.equity.price.historical("NVDA", provider="yfinance")
        print("data ok: NVDA historical price via yfinance")
        print(result.to_df().tail(3).to_string())
    except Exception as exc:
        print(f"FAILED: sample data request failed: {exc!r}")
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
