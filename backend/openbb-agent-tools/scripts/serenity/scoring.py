"""Deterministic Serenity-style scoring rules."""

from __future__ import annotations

from .models import Bottleneck, Candidate, Catalyst, Evidence, ScoreResult


def score_candidate(
    candidate: Candidate,
    bottlenecks: list[Bottleneck],
    evidence: list[Evidence],
    catalysts: list[Catalyst],
    market_flags: list[str] | None = None,
) -> ScoreResult:
    flags = market_flags or []
    breakdown = {
        "bottleneck_strength": _bottleneck_strength(candidate, bottlenecks),
        "demand_path": _demand_path(candidate),
        "evidence_quality": _evidence_quality(evidence),
        "catalyst_clarity": _catalyst_clarity(catalysts),
        "valuation_setup": _valuation_setup(flags),
        "invalidation_clarity": _invalidation_clarity(candidate),
        "risk_penalty": _risk_penalty(flags, evidence),
    }
    score = round(max(0.0, min(10.0, sum(breakdown.values()))), 2)
    status = candidate.status_override or _status_for(score, evidence)
    if not candidate.status_override and _has_re_rating_risk(flags):
        status = "Post-rerating caution"
    risks = _risks(flags, evidence, catalysts, candidate)
    return ScoreResult(score=score, status=status, breakdown=breakdown, risks=risks)


def _bottleneck_strength(candidate: Candidate, bottlenecks: list[Bottleneck]) -> float:
    if not candidate.bottleneck_ids or not bottlenecks:
        return 0.5 if candidate.bottleneck_ids else 0.0
    matched = {b.id for b in bottlenecks if b.id in candidate.bottleneck_ids}
    return 2.0 if matched else 0.75


def _demand_path(candidate: Candidate) -> float:
    text = f"{candidate.mega_cap_demand_path} {candidate.thesis}".lower()
    score = 0.0
    if "->" in candidate.mega_cap_demand_path:
        score += 0.75
    if any(term in text for term in ["ai", "hyperscaler", "nvda", "tsm", "data-center", "data center"]):
        score += 0.75
    return min(score, 1.5)


def _evidence_quality(evidence: list[Evidence]) -> float:
    levels = [row.level for row in evidence]
    score = 0.0
    if "confirmed" in levels:
        score += 1.2
    if "inferred" in levels:
        score += 0.5
    if "speculative" in levels:
        score += 0.2
    if len(evidence) >= 3:
        score += 0.1
    return min(score, 2.0)


def _catalyst_clarity(catalysts: list[Catalyst]) -> float:
    if not catalysts:
        return 0.0
    if any(row.status in {"upcoming", "monitor"} and row.proof_point for row in catalysts):
        return 1.0
    return 0.5


def _valuation_setup(flags: list[str]) -> float:
    if _has_re_rating_risk(flags):
        return 0.3
    if any(flag in flags for flag in ["rich fPE", "far above low", "high beta"]):
        return 0.8
    return 1.5


def _invalidation_clarity(candidate: Candidate) -> float:
    return 1.0 if len(candidate.invalidation.strip()) >= 20 else 0.0


def _risk_penalty(flags: list[str], evidence: list[Evidence]) -> float:
    penalty = 0.0
    if _has_re_rating_risk(flags):
        penalty -= 1.0
    if "high beta" in flags:
        penalty -= 0.4
    if "rich fPE" in flags:
        penalty -= 0.4
    if evidence and all(row.level in {"speculative", "unverified"} for row in evidence):
        penalty -= 0.8
    if not evidence:
        penalty -= 0.7
    return max(-2.0, penalty)


def _has_re_rating_risk(flags: list[str]) -> bool:
    return any(flag in flags for flag in ["1M chase", "near 52W high", "far above low"])


def _status_for(score: float, evidence: list[Evidence]) -> str:
    levels = {row.level for row in evidence}
    if score >= 8.0:
        return "High-priority research candidate"
    if score >= 6.0:
        return "Watchlist candidate"
    if score >= 4.0:
        return "Wait for confirmation" if "confirmed" not in levels else "Research-only case study"
    return "Exclude"


def _risks(
    flags: list[str],
    evidence: list[Evidence],
    catalysts: list[Catalyst],
    candidate: Candidate,
) -> list[str]:
    risks = list(flags)
    if not evidence:
        risks.append("missing evidence chain")
    elif all(row.level in {"speculative", "unverified"} for row in evidence):
        risks.append("weak evidence quality")
    if not catalysts:
        risks.append("missing catalyst")
    if not candidate.invalidation:
        risks.append("missing invalidation test")
    return risks or ["clean"]
