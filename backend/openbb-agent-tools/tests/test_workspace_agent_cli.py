import json

from workspace_agent import (
    PROPOSAL_LAYER_LAYOUT,
    compact_backends,
    compact_dashboard,
    compact_health,
    compact_widgets,
    external_evidence_layout,
    parse_sse_tool_result,
)


def test_parse_sse_tool_result_extracts_content_text():
    payload = {"result": {"content": [{"text": json.dumps({"ok": True, "data": {"x": 1}})}]}}
    raw = "event: message\n" + f"data: {json.dumps(payload)}\n"
    assert parse_sse_tool_result(raw) == {"ok": True, "data": {"x": 1}}


def test_compact_health_keeps_session_fields():
    text = compact_health({"ok": True, "browser_connected": True, "pending_commands": 0, "session": {"current_dashboard_id": "dash-1"}})
    assert "browser_connected: True" in text
    assert "current_dashboard_id: dash-1" in text


def test_compact_backends_lists_widget_counts():
    text = compact_backends({"data": {"backends": [{"id": "b1", "name": "Agent", "status": "success", "widget_count": 418, "app_count": 5, "url": "http://127.0.0.1:6900/"}]}})
    assert "BACKENDS" in text
    assert "Agent" in text
    assert "418" in text


def test_compact_widgets_filters_query():
    result = {
        "data": {
            "widgets": [
                {"widget_id": "agent_serenity_radar_custom_obb", "name": "Radar", "widget_type": "table", "category": "Agent"},
                {"widget_id": "equity_profile_yfinance_obb", "name": "Profile", "widget_type": "table", "category": "Equity"},
            ]
        }
    }
    text = compact_widgets(result, query="serenity")
    assert "agent_serenity_radar_custom_obb" in text
    assert "equity_profile_yfinance_obb" not in text


def test_compact_dashboard_includes_layout():
    result = {
        "data": {
            "dashboard": {
                "id": "dash-1",
                "name": "Serenity Agent Ops",
                "tabs": [
                    {
                        "tab_id": "__no_tab__",
                        "tab_name": "__no_tab__",
                        "widgets": [{"widget_uuid": "w1", "name": "Radar"}],
                        "layout": [{"widget_uuid": "w1", "x": 0, "y": 0, "w": 40, "h": 12}],
                    }
                ],
            }
        }
    }
    text = compact_dashboard(result)
    assert "DASHBOARD dash-1|Serenity Agent Ops" in text
    assert "WIDGET w1|Radar|x=0|y=0|w=40|h=12" in text


def test_proposal_layer_layout_contains_expected_widgets():
    widget_ids = {row[1] for row in PROPOSAL_LAYER_LAYOUT}
    assert {
        "agent_serenity_daily_brief_custom_obb",
        "agent_serenity_proposals_custom_obb",
        "agent_serenity_approve_proposal_custom_obb",
        "agent_serenity_reject_proposal_custom_obb",
        "agent_serenity_proposal_history_custom_obb",
    }.issubset(widget_ids)


def test_external_evidence_layout_contains_openbb_research_widgets():
    rows = external_evidence_layout("DEMO1")
    widget_ids = {row[1] for row in rows}
    assert {
        "equity_price_historical_yfinance_obb_chart",
        "news_company_yfinance_obb",
        "equity_fundamental_filings_sec_obb",
        "equity_fundamental_transcript_fmp_obb",
        "equity_fundamental_income_yfinance_obb",
        "equity_estimates_consensus_yfinance_obb",
        "equity_ownership_share_statistics_yfinance_obb",
    }.issubset(widget_ids)
    assert all(row[2].get("symbol") == "DEMO1" for row in rows)
