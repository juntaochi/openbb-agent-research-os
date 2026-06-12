from serenity_agent import compact_daily_brief, compact_inbox, compact_proposals, compact_radar, compact_scorecard


def test_compact_radar_keeps_core_fields():
    text = compact_radar(
        [
            {
                "rank": 1,
                "symbol": "DEMO5",
                "serenity_score": 7.95,
                "status": "Watchlist candidate",
                "risk_flags": "rev decel",
                "top_catalyst": "Next earnings update",
                "evidence_summary": "confirmed: 1, inferred: 1",
            }
        ]
    )
    assert "RADAR" in text
    assert "DEMO5" in text
    assert "Watchlist candidate" in text


def test_compact_inbox_keeps_next_step():
    text = compact_inbox(
        [
            {
                "symbol": "DEMO1",
                "action_type": "verify_evidence",
                "priority": "high",
                "status": "unverified",
                "item": "AI data-center bandwidth demand",
                "next_step": "Promote only after primary-source confirmation.",
            }
        ]
    )
    assert "INBOX" in text
    assert "DEMO1" in text
    assert "primary-source" in text


def test_compact_scorecard_summarizes_thesis():
    text = compact_scorecard(
        [
            {
                "symbol": "DEMO2",
                "status": "Post-rerating caution",
                "serenity_score": 6.1,
                "bottleneck": "Custom silicon",
                "thesis": "Case study",
                "risks": "1M chase",
                "next_research_action": "Monitor guidance.",
            }
        ]
    )
    assert "symbol: DEMO2" in text
    assert "status: Post-rerating caution" in text


def test_compact_proposals_keeps_approval_status():
    text = compact_proposals(
        [
            {
                "proposal_id": "prop_1",
                "symbol": "DEMO1",
                "action_type": "add_evidence",
                "approval_status": "pending",
                "recommended_change": "Add evidence.",
                "why_now": "Inbox flagged it.",
                "risk": "Weak source.",
            }
        ]
    )
    assert "PROPOSALS" in text
    assert "prop_1" in text
    assert "pending" in text


def test_compact_daily_brief_keeps_sections():
    text = compact_daily_brief(
        [
            {
                "section": "pending_proposal",
                "symbol": "DEMO1",
                "priority": "high",
                "item": "Add evidence.",
                "next_step": "Approve or reject.",
                "proposal_id": "prop_1",
            }
        ]
    )
    assert "DAILY" in text
    assert "pending_proposal" in text
    assert "prop_1" in text
