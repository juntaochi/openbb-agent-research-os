"""Safe market-data enrichment for Serenity endpoints."""

from __future__ import annotations

from datetime import date
import os
from typing import Any

import pandas as pd
import yfinance as yf


def _round(value: Any, ndigits: int = 2) -> float | None:
    try:
        if value is None:
            return None
        return round(float(value), ndigits)
    except Exception:
        return None


def provider_status() -> str:
    optional_keys = [
        "FMP_API_KEY",
        "OPENBB_FMP_API_KEY",
        "NEWS_API_KEY",
        "X_BEARER_TOKEN",
    ]
    return "ok" if any(os.getenv(key) for key in optional_keys) else "degraded_public_only"


def enrich_symbol(symbol: str) -> dict[str, Any]:
    try:
        symbol = symbol.upper().strip()
        ticker = yf.Ticker(symbol)
        history = ticker.history(period="1y", auto_adjust=False)
        info = dict(ticker.info or {})

        close = _last_close(history)
        one_day = _history_pct(history, -2)
        one_month = _history_pct(history, max(0, len(history) - 22))
        ytd = _ytd_pct(history)
        market_cap = info.get("marketCap")
        flags = risk_flags(
            one_day_pct=one_day,
            one_month_pct=one_month,
            ytd_pct=ytd,
            high_gap_pct=_high_gap_pct(history, close),
            beta=info.get("beta"),
            forward_pe=info.get("forwardPE"),
            revenue_growth=info.get("revenueGrowth"),
        )
        source_status = provider_status()
        if history.empty:
            source_status = "partial_enrichment_failure"
        return {
            "close": _round(close),
            "one_day_pct": _round(one_day),
            "one_month_pct": _round(one_month),
            "ytd_pct": _round(ytd),
            "market_cap": market_cap,
            "market_cap_display": _fmt_large(market_cap),
            "risk_flags": ", ".join(flags),
            "risk_flag_list": flags,
            "source_status": source_status,
        }
    except Exception as exc:
        return {
            "close": None,
            "one_day_pct": None,
            "one_month_pct": None,
            "ytd_pct": None,
            "market_cap": None,
            "market_cap_display": "",
            "risk_flags": f"data error: {exc}",
            "risk_flag_list": ["data"],
            "source_status": "partial_enrichment_failure",
        }


def _last_close(history: pd.DataFrame) -> float | None:
    if history.empty:
        return None
    close_col = "Close" if "Close" in history.columns else "Adj Close"
    return float(history[close_col].iloc[-1])


def _pct(new: float | None, old: float | None) -> float | None:
    if new is None or old in (None, 0):
        return None
    return (float(new) / float(old) - 1) * 100


def _history_pct(history: pd.DataFrame, index: int) -> float | None:
    if history.empty or len(history) < 2:
        return None
    close_col = "Close" if "Close" in history.columns else "Adj Close"
    close = float(history[close_col].iloc[-1])
    base = float(history[close_col].iloc[index])
    return _pct(close, base)


def _ytd_pct(history: pd.DataFrame) -> float | None:
    if history.empty:
        return None
    close_col = "Close" if "Close" in history.columns else "Adj Close"
    start = pd.Timestamp(date.today().replace(month=1, day=1), tz=history.index.tz)
    ytd_rows = history[history.index >= start]
    if ytd_rows.empty:
        return None
    return _pct(float(history[close_col].iloc[-1]), float(ytd_rows[close_col].iloc[0]))


def _high_gap_pct(history: pd.DataFrame, close: float | None) -> float | None:
    if history.empty or close is None:
        return None
    high_col = "High" if "High" in history.columns else "Close"
    return _pct(close, float(history[high_col].max()))


def _fmt_large(value: Any) -> str:
    if value in (None, ""):
        return ""
    try:
        number = float(value)
    except Exception:
        return str(value)
    for suffix, divisor in [("T", 1_000_000_000_000), ("B", 1_000_000_000), ("M", 1_000_000)]:
        if abs(number) >= divisor:
            return f"{number / divisor:.2f}{suffix}"
    return f"{number:.0f}"


def risk_flags(
    *,
    one_day_pct: float | None,
    one_month_pct: float | None,
    ytd_pct: float | None,
    high_gap_pct: float | None,
    beta: Any,
    forward_pe: Any,
    revenue_growth: Any,
) -> list[str]:
    flags: list[str] = []
    if one_day_pct is not None and one_day_pct <= -5:
        flags.append("1D selloff")
    if one_month_pct is not None and one_month_pct >= 40:
        flags.append("1M chase")
    if ytd_pct is not None and ytd_pct >= 80:
        flags.append("YTD chase")
    if high_gap_pct is not None and high_gap_pct >= -10:
        flags.append("near 52W high")
    if _as_float(beta) is not None and _as_float(beta) >= 1.8:
        flags.append("high beta")
    if _as_float(forward_pe) is not None and _as_float(forward_pe) >= 45:
        flags.append("rich fPE")
    if _as_float(revenue_growth) is not None and _as_float(revenue_growth) < 0:
        flags.append("rev decel")
    return flags or ["clean"]


def _as_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except Exception:
        return None
