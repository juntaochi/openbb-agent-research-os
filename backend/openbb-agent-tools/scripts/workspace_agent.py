"""Token-efficient CLI wrapper for OpenBB Workspace MCP Companion."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any

DEFAULT_MCP_URL = "http://127.0.0.1:8787/mcp"
DEFAULT_HEALTH_URL = "http://127.0.0.1:8787/health"
DEFAULT_BACKEND_NAME = "OpenBB Agent Serenity"
DEFAULT_BACKEND_URL = "http://127.0.0.1:6900"

SERENITY_CORE_LAYOUT = [
    ("radar", "agent_serenity_radar_custom_obb", {}, {"x": 0, "y": 0, "w": 40, "h": 12}),
    ("inbox", "agent_serenity_action_inbox_custom_obb", {}, {"x": 0, "y": 12, "w": 40, "h": 10}),
    ("scorecard", "agent_serenity_scorecard_custom_obb", {"symbol": "DEMO1"}, {"x": 0, "y": 22, "w": 20, "h": 12}),
    ("evidence", "agent_serenity_evidence_custom_obb", {"symbol": "DEMO1"}, {"x": 20, "y": 22, "w": 20, "h": 12}),
]

PROPOSAL_LAYER_LAYOUT = [
    ("daily_brief", "agent_serenity_daily_brief_custom_obb", {}, {"x": 0, "y": 34, "w": 40, "h": 10}),
    ("agent_proposals", "agent_serenity_proposals_custom_obb", {"status": "pending"}, {"x": 0, "y": 44, "w": 40, "h": 10}),
    ("approve_proposal", "agent_serenity_approve_proposal_custom_obb", {}, {"x": 0, "y": 54, "w": 20, "h": 8}),
    ("reject_proposal", "agent_serenity_reject_proposal_custom_obb", {}, {"x": 20, "y": 54, "w": 20, "h": 8}),
    ("proposal_history", "agent_serenity_proposal_history_custom_obb", {}, {"x": 0, "y": 62, "w": 40, "h": 10}),
]

PREMARKET_CORE_LAYOUT = [
    # Market regime / discovery
    ("market_snapshots", "equity_market_snapshots_fmp_obb", {}, {"x": 0, "y": 0, "w": 40, "h": 10}),
    ("gainers", "equity_discovery_gainers_yfinance_obb", {}, {"x": 0, "y": 10, "w": 13, "h": 12}),
    ("active", "equity_discovery_active_yfinance_obb", {}, {"x": 13, "y": 10, "w": 14, "h": 12}),
    ("losers", "equity_discovery_losers_yfinance_obb", {}, {"x": 27, "y": 10, "w": 13, "h": 12}),
    ("economy_calendar", "economy_calendar_fmp_obb", {}, {"x": 0, "y": 22, "w": 20, "h": 12}),
    ("earnings_calendar", "equity_calendar_earnings_fmp_obb", {}, {"x": 20, "y": 22, "w": 20, "h": 12}),
    # AI infra watch map. Avoid built-in equity_price_historical chart here because its widget metadata
    # currently omits the required symbol param in Workspace. Use Agent wrappers instead.
    ("watch_performance", "agent_premarket_watch_performance_custom_obb", {}, {"x": 0, "y": 34, "w": 40, "h": 12}),
    ("leaders", "agent_premarket_leaders_custom_obb", {}, {"x": 0, "y": 46, "w": 40, "h": 10}),
    # Serenity judgment layer embedded in the premarket cockpit
    ("serenity_daily_brief", "agent_serenity_daily_brief_custom_obb", {}, {"x": 0, "y": 56, "w": 40, "h": 10}),
    ("serenity_radar", "agent_serenity_radar_custom_obb", {}, {"x": 0, "y": 66, "w": 40, "h": 12}),
]


def external_evidence_layout(symbol: str) -> list[tuple[str, str, dict[str, Any], dict[str, int]]]:
    symbol_args = {"symbol": symbol}
    quarterly = {"symbol": symbol, "period": "quarter", "limit": 5}
    return [
        ("price_chart", "equity_price_historical_yfinance_obb_chart", {**symbol_args, "interval": "1d"}, {"x": 0, "y": 72, "w": 40, "h": 14}),
        ("company_news", "news_company_yfinance_obb", {**symbol_args, "limit": 25}, {"x": 0, "y": 86, "w": 20, "h": 12}),
        ("profile", "equity_profile_yfinance_obb", symbol_args, {"x": 20, "y": 86, "w": 20, "h": 12}),
        ("sec_filings", "equity_fundamental_filings_sec_obb", {**symbol_args, "limit": 40}, {"x": 0, "y": 98, "w": 40, "h": 12}),
        ("earnings_transcript", "equity_fundamental_transcript_fmp_obb", symbol_args, {"x": 0, "y": 110, "w": 40, "h": 16}),
        ("income", "equity_fundamental_income_yfinance_obb", quarterly, {"x": 0, "y": 126, "w": 13, "h": 12}),
        ("cash", "equity_fundamental_cash_yfinance_obb", quarterly, {"x": 13, "y": 126, "w": 13, "h": 12}),
        ("balance", "equity_fundamental_balance_yfinance_obb", quarterly, {"x": 26, "y": 126, "w": 14, "h": 12}),
        ("metrics", "equity_fundamental_metrics_yfinance_obb", symbol_args, {"x": 0, "y": 138, "w": 20, "h": 12}),
        ("consensus", "equity_estimates_consensus_yfinance_obb", symbol_args, {"x": 20, "y": 138, "w": 20, "h": 12}),
        ("share_statistics", "equity_ownership_share_statistics_yfinance_obb", symbol_args, {"x": 0, "y": 150, "w": 40, "h": 12}),
    ]


def get_health(health_url: str = DEFAULT_HEALTH_URL) -> dict[str, Any]:
    with urllib.request.urlopen(health_url, timeout=10) as response:
        return json.loads(response.read().decode())


def mcp_call(name: str, arguments: dict[str, Any], mcp_url: str = DEFAULT_MCP_URL, request_id: int = 1) -> dict[str, Any]:
    body = json.dumps({
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }).encode()
    request = urllib.request.Request(
        mcp_url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        raw = response.read().decode()
    return parse_sse_tool_result(raw)


def parse_sse_tool_result(raw: str) -> dict[str, Any]:
    data_line = next((line for line in raw.splitlines() if line.startswith("data: ")), "")
    if not data_line:
        raise ValueError("MCP response did not include an SSE data line")
    outer = json.loads(data_line[6:])
    if "error" in outer:
        raise RuntimeError(json.dumps(outer["error"], ensure_ascii=False))
    text = outer["result"]["content"][0]["text"]
    return json.loads(text)


def compact_health(row: dict[str, Any]) -> str:
    session = row.get("session") or {}
    return "\n".join([
        f"ok: {row.get('ok')}",
        f"browser_connected: {row.get('browser_connected')}",
        f"current_dashboard_id: {session.get('current_dashboard_id') or session.get('current_dashboard_uuid') or ''}",
        f"pending_commands: {row.get('pending_commands')}",
    ])


def compact_backends(result: dict[str, Any]) -> str:
    backends = ((result.get("data") or {}).get("backends") or [])
    lines = ["BACKENDS id|name|status|widgets|apps|url"]
    for backend in backends:
        lines.append("|".join([
            str(backend.get("id", "")),
            str(backend.get("name", "")),
            str(backend.get("status", "")),
            str(backend.get("widget_count", "")),
            str(backend.get("app_count", "")),
            str(backend.get("url", "")),
        ]))
    return "\n".join(lines)


def compact_widgets(result: dict[str, Any], query: str = "", limit: int = 50) -> str:
    widgets = _extract_widgets(result)
    query_lower = query.lower().strip()
    if query_lower:
        widgets = [widget for widget in widgets if query_lower in json.dumps(widget, ensure_ascii=False).lower()]
    lines = ["WIDGETS widget_id|name|type|category"]
    for widget in widgets[:limit]:
        lines.append("|".join([
            str(widget.get("widget_id", "")),
            str(widget.get("name", "")),
            str(widget.get("widget_type", "")),
            str(widget.get("category", "")),
        ]))
    return "\n".join(lines)


def compact_dashboard(result: dict[str, Any]) -> str:
    data = result.get("data") or {}
    dashboard = data.get("dashboard") or data
    lines = [f"DASHBOARD {dashboard.get('id') or data.get('dashboard_id', '')}|{dashboard.get('name', '')}"]
    for tab in dashboard.get("tabs", []):
        lines.append(f"TAB {tab.get('tab_id')}|{tab.get('tab_name')}")
        layout_by_uuid = {row.get("widget_uuid"): row for row in tab.get("layout", [])}
        for widget in tab.get("widgets", []):
            layout = layout_by_uuid.get(widget.get("widget_uuid"), {})
            lines.append(
                "WIDGET "
                + "|".join([
                    str(widget.get("widget_uuid", "")),
                    str(widget.get("name", "")),
                    f"x={layout.get('x', '')}",
                    f"y={layout.get('y', '')}",
                    f"w={layout.get('w', '')}",
                    f"h={layout.get('h', '')}",
                ])
            )
    return "\n".join(lines)


def ensure_backend(name: str, url: str) -> dict[str, Any]:
    listed = mcp_call("manage_backends", {"operation": "list"}, request_id=10)
    for backend in (listed.get("data") or {}).get("backends", []):
        if backend.get("name") == name or str(backend.get("url", "")).rstrip("/") == url.rstrip("/"):
            return mcp_call("manage_backends", {"operation": "refresh", "backend_id": backend["id"]}, request_id=11)
    return mcp_call(
        "manage_backends",
        {"operation": "add", "name": name, "url": url, "validate_widgets": True, "is_openbb_platform": True},
        request_id=12,
    )


def add_serenity_core(dashboard_id: str, origin: str = DEFAULT_BACKEND_NAME) -> str:
    return add_widget_set(dashboard_id, SERENITY_CORE_LAYOUT, "SERENITY_CORE", origin=origin)


def add_proposal_layer(dashboard_id: str, origin: str = DEFAULT_BACKEND_NAME) -> str:
    return add_widget_set(dashboard_id, PROPOSAL_LAYER_LAYOUT, "PROPOSAL_LAYER", origin=origin)


def add_premarket_core(dashboard_id: str, origin: str = DEFAULT_BACKEND_NAME) -> str:
    return add_widget_set(dashboard_id, PREMARKET_CORE_LAYOUT, "PREMARKET_CORE", origin=origin)


def add_external_evidence_layer(dashboard_id: str, symbol: str, origin: str = DEFAULT_BACKEND_NAME) -> str:
    return add_widget_set(dashboard_id, external_evidence_layout(symbol), "EXTERNAL_EVIDENCE_LAYER", origin=origin)


def add_widget_set(dashboard_id: str, widget_specs: list[tuple[str, str, dict[str, Any], dict[str, int]]], title: str, origin: str = DEFAULT_BACKEND_NAME) -> str:
    created: list[tuple[str, str]] = []
    for index, (label, widget_id, data_args, _) in enumerate(widget_specs, 100):
        result = mcp_call(
            "create_widget",
            {
                "dashboard_id": dashboard_id,
                "origin": origin,
                "widget_id": widget_id,
                "data_args": data_args,
                "ui_args": {},
            },
            request_id=index,
        )
        uuid = _widget_uuid(result)
        created.append((label, uuid))
    for index, (label, uuid) in enumerate(created, 200):
        layout = next(row[3] for row in widget_specs if row[0] == label)
        mcp_call("update_widget_layout", {"dashboard_id": dashboard_id, "widget_uuid": uuid, **layout}, request_id=index)
    lines = [f"{title} label|widget_uuid"]
    lines.extend(f"{label}|{uuid}" for label, uuid in created)
    return "\n".join(lines)


def _extract_widgets(result: dict[str, Any]) -> list[dict[str, Any]]:
    data = result.get("data") or {}
    widgets = data.get("widgets") or data.get("available_widgets") or []
    if isinstance(widgets, list):
        return widgets
    if isinstance(widgets, dict):
        rows: list[dict[str, Any]] = []
        for value in widgets.values():
            if isinstance(value, list):
                rows.extend(value)
            elif isinstance(value, dict):
                rows.append(value)
        return rows
    return []


def _widget_uuid(result: dict[str, Any]) -> str:
    data = result.get("data") or {}
    widget = data.get("widget") or {}
    uuid = data.get("widget_uuid") or widget.get("widget_uuid") or widget.get("uuid")
    if not uuid:
        raise RuntimeError("Workspace MCP did not return widget_uuid")
    return str(uuid)


def emit(result: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description="Compact CLI for OpenBB Workspace MCP Companion")
    parser.add_argument("--mcp-url", default=DEFAULT_MCP_URL)
    parser.add_argument("--json", action="store_true")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("health")
    sub.add_parser("backends")

    ensure = sub.add_parser("ensure-backend")
    ensure.add_argument("--name", default=DEFAULT_BACKEND_NAME)
    ensure.add_argument("--url", default=DEFAULT_BACKEND_URL)

    refresh = sub.add_parser("refresh-backend")
    refresh.add_argument("backend_id")

    widgets = sub.add_parser("widgets")
    widgets.add_argument("--backend-id", default=None)
    widgets.add_argument("--origin", default=None)
    widgets.add_argument("--query", default="")
    widgets.add_argument("--limit", type=int, default=50)

    create = sub.add_parser("create-dashboard")
    create.add_argument("name")

    read = sub.add_parser("read-dashboard")
    read.add_argument("dashboard_id")

    core = sub.add_parser("add-serenity-core")
    core.add_argument("dashboard_id")
    core.add_argument("--origin", default=DEFAULT_BACKEND_NAME)

    proposal_layer = sub.add_parser("add-proposal-layer")
    proposal_layer.add_argument("dashboard_id")
    proposal_layer.add_argument("--origin", default=DEFAULT_BACKEND_NAME)

    premarket_core = sub.add_parser("add-premarket-core")
    premarket_core.add_argument("dashboard_id")
    premarket_core.add_argument("--origin", default=DEFAULT_BACKEND_NAME)

    external_layer = sub.add_parser("add-external-evidence-layer")
    external_layer.add_argument("dashboard_id")
    external_layer.add_argument("--symbol", default="DEMO1")
    external_layer.add_argument("--origin", default=DEFAULT_BACKEND_NAME)

    args = parser.parse_args()
    try:
        if args.cmd == "health":
            health = get_health(args.mcp_url.replace("/mcp", "/health"))
            emit(health if args.json else compact_health(health), args.json)
        elif args.cmd == "backends":
            result = mcp_call("manage_backends", {"operation": "list"}, args.mcp_url)
            emit(result if args.json else compact_backends(result), args.json)
        elif args.cmd == "ensure-backend":
            result = ensure_backend(args.name, args.url)
            backend = (result.get("data") or {}).get("backend")
            emit(result if args.json or not backend else compact_backends({"data": {"backends": [backend]}}), args.json)
        elif args.cmd == "refresh-backend":
            result = mcp_call("manage_backends", {"operation": "refresh", "backend_id": args.backend_id}, args.mcp_url)
            emit(result, args.json)
        elif args.cmd == "widgets":
            arguments = {"backend_id": args.backend_id, "origin": args.origin}
            result = mcp_call("list_available_widgets", {k: v for k, v in arguments.items() if v}, args.mcp_url)
            emit(result if args.json else compact_widgets(result, args.query, args.limit), args.json)
        elif args.cmd == "create-dashboard":
            result = mcp_call("manage_dashboard", {"operation": "create", "name": args.name, "activate": True}, args.mcp_url)
            data = result.get("data") or {}
            emit(result if args.json else f"DASHBOARD {data.get('dashboard_id')}|{data.get('name')}|active={data.get('active')}", args.json)
        elif args.cmd == "read-dashboard":
            result = mcp_call("manage_dashboard", {"operation": "read", "dashboard_id": args.dashboard_id}, args.mcp_url)
            emit(result if args.json else compact_dashboard(result), args.json)
        elif args.cmd == "add-serenity-core":
            emit(add_serenity_core(args.dashboard_id, args.origin), args.json)
        elif args.cmd == "add-proposal-layer":
            emit(add_proposal_layer(args.dashboard_id, args.origin), args.json)
        elif args.cmd == "add-premarket-core":
            emit(add_premarket_core(args.dashboard_id, args.origin), args.json)
        elif args.cmd == "add-external-evidence-layer":
            emit(add_external_evidence_layer(args.dashboard_id, args.symbol.upper(), args.origin), args.json)
        else:
            parser.error(f"Unsupported command: {args.cmd}")
            return 2
    except (RuntimeError, urllib.error.URLError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
