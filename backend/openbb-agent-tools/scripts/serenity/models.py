"""Data models for Serenity-style supplier research."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

EVIDENCE_LEVELS = {"confirmed", "inferred", "speculative", "unverified"}

SERENITY_STATUSES = {
    "High-priority research candidate",
    "Watchlist candidate",
    "Wait for confirmation",
    "Post-rerating caution",
    "Research-only case study",
    "Exclude",
}

CATALYST_STATUSES = {"upcoming", "confirmed", "missed", "monitor"}

PROPOSAL_ACTION_TYPES = {
    "add_candidate",
    "add_evidence",
    "add_catalyst",
    "update_status",
    "archive_candidate",
}

PROPOSAL_STATUSES = {"pending", "executed", "rejected"}


def _symbol(value: str) -> str:
    return str(value or "").upper().strip()


def _list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value).strip()] if str(value).strip() else []


@dataclass
class Bottleneck:
    id: str
    name: str
    category: str
    description: str
    architecture_phase: str
    bottleneck_within_bottleneck: str
    mega_cap_demand_paths: list[str] = field(default_factory=list)
    watch_terms: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.id = str(self.id).strip()
        self.mega_cap_demand_paths = _list(self.mega_cap_demand_paths)
        self.watch_terms = _list(self.watch_terms)


@dataclass
class Candidate:
    symbol: str
    company_name: str
    exchange: str
    bottleneck_ids: list[str]
    role: str
    mega_cap_demand_path: str
    thesis: str
    status_override: str = ""
    invalidation: str = ""
    notes: str = ""

    def __post_init__(self) -> None:
        self.symbol = _symbol(self.symbol)
        self.bottleneck_ids = _list(self.bottleneck_ids)
        if self.status_override and self.status_override not in SERENITY_STATUSES:
            raise ValueError(f"Unsupported status: {self.status_override}")


@dataclass
class Evidence:
    symbol: str
    level: str
    source_type: str
    source: str
    date: str
    claim: str
    url: str = ""
    notes: str = ""

    def __post_init__(self) -> None:
        self.symbol = _symbol(self.symbol)
        self.level = str(self.level).lower().strip()
        if self.level not in EVIDENCE_LEVELS:
            raise ValueError(f"Unsupported evidence level: {self.level}")


@dataclass
class Catalyst:
    symbol: str
    date: str
    type: str
    description: str
    proof_point: str
    status: str = "monitor"

    def __post_init__(self) -> None:
        self.symbol = _symbol(self.symbol)
        self.status = str(self.status).lower().strip()
        if self.status not in CATALYST_STATUSES:
            raise ValueError(f"Unsupported catalyst status: {self.status}")


@dataclass
class AgentProposal:
    proposal_id: str
    symbol: str
    action_type: str
    recommended_change: str
    evidence: str
    risk: str
    why_now: str
    dry_run_payload: dict[str, Any]
    approval_status: str = "pending"
    created_at: str = ""
    decided_at: str = ""
    decision_note: str = ""
    execution_receipt: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.proposal_id = str(self.proposal_id or "").strip()
        self.symbol = _symbol(self.symbol)
        self.action_type = str(self.action_type or "").strip()
        self.approval_status = str(self.approval_status or "pending").strip()
        if self.action_type not in PROPOSAL_ACTION_TYPES:
            raise ValueError(f"Unsupported proposal action_type: {self.action_type}")
        if self.approval_status not in PROPOSAL_STATUSES:
            raise ValueError(f"Unsupported proposal approval_status: {self.approval_status}")
        if not isinstance(self.dry_run_payload, dict):
            raise ValueError("dry_run_payload must be an object")


@dataclass
class ScoreResult:
    score: float
    status: str
    breakdown: dict[str, float]
    risks: list[str]
    source_status: str = "ok"

    def breakdown_text(self) -> str:
        return ", ".join(f"{key}: {value:g}" for key, value in self.breakdown.items())
