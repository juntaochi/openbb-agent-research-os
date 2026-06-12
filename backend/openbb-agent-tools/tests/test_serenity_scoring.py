from serenity.models import (
    EVIDENCE_LEVELS,
    SERENITY_STATUSES,
    Bottleneck,
    Candidate,
    Catalyst,
    Evidence,
)
from serenity.scoring import score_candidate


def test_models_expose_allowed_values():
    assert "confirmed" in EVIDENCE_LEVELS
    assert "unverified" in EVIDENCE_LEVELS
    assert "High-priority research candidate" in SERENITY_STATUSES
    assert "Post-rerating caution" in SERENITY_STATUSES


def test_candidate_normalizes_symbol():
    candidate = Candidate(
        symbol="demo2",
        company_name="Demo Company",
        exchange="NASDAQ",
        bottleneck_ids=["custom-silicon"],
        role="Custom silicon and data-center networking",
        mega_cap_demand_path="Hyperscaler AI capex -> custom silicon -> DEMO2",
        thesis="Case-study thesis",
        status_override="Post-rerating caution",
        invalidation="AI data-center revenue stalls or design wins fail to ramp.",
        notes="Seed case study",
    )
    assert candidate.symbol == "DEMO2"


def test_evidence_rejects_unknown_level():
    try:
        Evidence(
            symbol="DEMO2",
            level="rumor",
            source_type="social",
            source="unknown",
            date="2026-06-03",
            claim="unsupported",
            url="",
            notes="",
        )
    except ValueError as exc:
        assert "Unsupported evidence level" in str(exc)
    else:
        raise AssertionError("Evidence should reject unsupported levels")


def _candidate(status_override=""):
    return Candidate(
        symbol="TEST",
        company_name="Test Co",
        exchange="NASDAQ",
        bottleneck_ids=["test-bottleneck"],
        role="Critical supplier",
        mega_cap_demand_path="Hyperscaler capex -> supplier -> TEST",
        thesis="A clear bottleneck thesis with a customer demand path.",
        status_override=status_override,
        invalidation="Customer qualification fails.",
        notes="",
    )


def test_score_rewards_evidence_and_catalyst():
    result = score_candidate(
        candidate=_candidate(),
        bottlenecks=[
            Bottleneck(
                id="test-bottleneck",
                name="Test bottleneck",
                category="AI infrastructure",
                description="Specific hard-to-replace constraint.",
                architecture_phase="Ramp",
                bottleneck_within_bottleneck="Qualified capacity",
                mega_cap_demand_paths=["Hyperscaler capex -> supplier"],
                watch_terms=["test"],
            )
        ],
        evidence=[
            Evidence("TEST", "confirmed", "filing", "10-K", "2026-01-01", "Confirmed claim", "", ""),
            Evidence("TEST", "inferred", "mapping", "supply-chain", "2026-01-02", "Inferred claim", "", ""),
        ],
        catalysts=[Catalyst("TEST", "2026-08-01", "earnings", "Next print", "Revenue guide", "upcoming")],
        market_flags=[],
    )
    assert result.score >= 7.0
    assert result.status in {"Watchlist candidate", "High-priority research candidate"}


def test_score_penalizes_no_evidence():
    result = score_candidate(
        candidate=_candidate(),
        bottlenecks=[],
        evidence=[],
        catalysts=[],
        market_flags=[],
    )
    assert result.score < 5.0
    assert result.status in {"Wait for confirmation", "Research-only case study", "Exclude"}


def test_status_override_wins_for_post_rerating():
    result = score_candidate(
        candidate=_candidate("Post-rerating caution"),
        bottlenecks=[],
        evidence=[],
        catalysts=[],
        market_flags=["1M chase"],
    )
    assert result.status == "Post-rerating caution"
