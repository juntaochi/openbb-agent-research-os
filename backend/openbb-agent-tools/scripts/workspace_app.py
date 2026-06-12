"""Agent OpenBB Workspace backend extension."""

from __future__ import annotations

from dataclasses import asdict
import json
import os
import sys
from pathlib import Path
from typing import Any

import pandas as pd
from pydantic import BaseModel, Field

# Import the OpenBB Platform FastAPI app, then add our local endpoints.
from openbb_platform_api.main import app  # type: ignore  # noqa: E402

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from serenity.enrichment import enrich_symbol  # type: ignore  # noqa: E402
from serenity.reporting import generate_report  # type: ignore  # noqa: E402
from serenity.scoring import score_candidate  # type: ignore  # noqa: E402
from serenity.store import SerenityStore, group_by_symbol  # type: ignore  # noqa: E402


def _safe(value: Any) -> Any:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except Exception:
        pass
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            return value
    return value


def _round(value: Any, ndigits: int = 2) -> float | None:
    value = _safe(value)
    if value is None:
        return None
    try:
        return round(float(value), ndigits)
    except Exception:
        return None


def _serenity_data():
    return SerenityStore().load()


def _serenity_context():
    data = _serenity_data()
    evidence_by_symbol = group_by_symbol(data.evidence)
    catalysts_by_symbol = group_by_symbol(data.catalysts)
    bottlenecks_by_id = {b.id: b for b in data.bottlenecks}
    return data, evidence_by_symbol, catalysts_by_symbol, bottlenecks_by_id


class SerenityCandidateForm(BaseModel):
    symbol: str = Field(..., description="Ticker symbol, for example DEMO5.")
    company_name: str = Field(..., description="Company name.")
    exchange: str = Field("NASDAQ", description="Listing exchange or venue.")
    bottleneck_ids: list[str] = Field(default_factory=list, description="Bottleneck IDs from /agent/serenity/bottlenecks.")
    role: str = Field(..., description="What the company does in the bottleneck.")
    mega_cap_demand_path: str = Field(..., description="Demand path, for example AI capex -> supplier -> revenue.")
    thesis: str = Field(..., description="Research thesis. No buy/sell language.")
    status_override: str = Field("Wait for confirmation", description="Research status label.")
    invalidation: str = Field(..., description="Specific evidence that would invalidate the thesis.")
    notes: str = Field("", description="Optional internal notes.")
    dry_run: bool = Field(True, description="Preview receipt without writing local data.")


class SerenityEvidenceForm(BaseModel):
    symbol: str = Field(..., description="Ticker symbol.")
    level: str = Field("inferred", description="confirmed, inferred, speculative, or unverified.")
    source_type: str = Field("filing", description="filing, company_release, news, social, mapping, etc.")
    source: str = Field(..., description="Source name.")
    date: str = Field(..., description="Evidence date or discovery date.")
    claim: str = Field(..., description="Precise claim supported by this evidence.")
    url: str = Field("", description="Source URL.")
    notes: str = Field("", description="Evidence caveats.")
    dry_run: bool = Field(True, description="Preview receipt without writing local data.")


class SerenityCatalystForm(BaseModel):
    symbol: str = Field(..., description="Ticker symbol.")
    date: str = Field("monitor", description="Catalyst date or monitor.")
    type: str = Field("earnings", description="earnings, qualification, filing_review, policy, event, etc.")
    description: str = Field(..., description="Catalyst description.")
    proof_point: str = Field(..., description="What evidence would confirm or reject the thesis.")
    status: str = Field("monitor", description="upcoming, confirmed, missed, or monitor.")
    dry_run: bool = Field(True, description="Preview receipt without writing local data.")


class SerenityStatusForm(BaseModel):
    symbol: str = Field(..., description="Ticker symbol.")
    status: str = Field(..., description="Research status label.")
    dry_run: bool = Field(True, description="Preview receipt without writing local data.")


class SerenityArchiveForm(BaseModel):
    symbol: str = Field(..., description="Ticker symbol to mark Exclude.")
    dry_run: bool = Field(True, description="Preview receipt without writing local data.")


class SerenityProposalForm(BaseModel):
    symbol: str = Field(..., description="Ticker symbol.")
    action_type: str = Field("add_evidence", description="add_candidate, add_evidence, add_catalyst, update_status, or archive_candidate.")
    recommended_change: str = Field(..., description="What should change if approved.")
    evidence: str = Field(..., description="Evidence supporting the proposal.")
    risk: str = Field(..., description="Risk or uncertainty.")
    why_now: str = Field(..., description="Why this should be reviewed now.")
    dry_run_payload: dict[str, Any] = Field(default_factory=dict, description="Payload that will be executed with dry_run false after approval.")


class SerenityProposalDecisionForm(BaseModel):
    proposal_id: str = Field(..., description="Proposal ID from Agent Proposals.")
    decision_note: str = Field("", description="Optional approval or rejection note.")


@app.get("/agent/serenity/radar")
async def agent_serenity_radar() -> list[dict[str, Any]]:
    """Ranked Serenity-style supplier research radar."""
    data, evidence_by_symbol, catalysts_by_symbol, bottlenecks_by_id = _serenity_context()
    rows: list[dict[str, Any]] = []
    for candidate in data.candidates:
        enrichment = enrich_symbol(candidate.symbol)
        candidate_bottlenecks = [bottlenecks_by_id[b] for b in candidate.bottleneck_ids if b in bottlenecks_by_id]
        evidence_rows = evidence_by_symbol.get(candidate.symbol, [])
        catalyst_rows = catalysts_by_symbol.get(candidate.symbol, [])
        result = score_candidate(
            candidate=candidate,
            bottlenecks=candidate_bottlenecks,
            evidence=evidence_rows,
            catalysts=catalyst_rows,
            market_flags=enrichment.get("risk_flag_list", []),
        )
        top_catalyst = catalyst_rows[0].description if catalyst_rows else ""
        rows.append({
            "rank": 0,
            "symbol": candidate.symbol,
            "company_name": candidate.company_name,
            "role": candidate.role,
            "bottlenecks": ", ".join(b.name for b in candidate_bottlenecks),
            "serenity_score": result.score,
            "status": result.status,
            "close": enrichment.get("close"),
            "one_day_pct": enrichment.get("one_day_pct"),
            "one_month_pct": enrichment.get("one_month_pct"),
            "ytd_pct": enrichment.get("ytd_pct"),
            "market_cap_display": enrichment.get("market_cap_display"),
            "risk_flags": ", ".join(result.risks),
            "top_catalyst": top_catalyst,
            "evidence_summary": _evidence_summary(evidence_rows),
            "source_status": _merge_source_status(data.source_status, enrichment.get("source_status")),
        })
    rows.sort(key=lambda row: row["serenity_score"], reverse=True)
    for idx, row in enumerate(rows, 1):
        row["rank"] = idx
    return rows


@app.get("/agent/serenity/action_inbox")
async def agent_serenity_action_inbox(symbol: str | None = None) -> list[dict[str, Any]]:
    """Workspace action inbox for evidence gaps, monitor catalysts and status review."""
    data = _serenity_data()
    wanted = symbol.upper().strip() if symbol else None
    rows: list[dict[str, Any]] = []
    for evidence in data.evidence:
        if wanted and evidence.symbol != wanted:
            continue
        if evidence.level in {"unverified", "speculative"}:
            rows.append({
                "symbol": evidence.symbol,
                "action_type": "verify_evidence",
                "priority": "high" if evidence.level == "unverified" else "medium",
                "item": evidence.claim,
                "source": evidence.source,
                "status": evidence.level,
                "next_step": "Promote only after primary-source confirmation.",
            })
    for catalyst in data.catalysts:
        if wanted and catalyst.symbol != wanted:
            continue
        if catalyst.status in {"monitor", "upcoming"}:
            rows.append({
                "symbol": catalyst.symbol,
                "action_type": "monitor_catalyst",
                "priority": "medium",
                "item": catalyst.description,
                "source": catalyst.type,
                "status": catalyst.status,
                "next_step": catalyst.proof_point,
            })
    return rows


@app.post("/agent/serenity/add_candidate", openapi_extra={"widget_config": {"type": "omni", "name": "Add Candidate"}})
async def agent_serenity_add_candidate(form: SerenityCandidateForm) -> list[dict[str, Any]]:
    """Add a Serenity candidate from Workspace. Use dry_run first, then submit with dry_run false."""
    payload = form.model_dump()
    dry_run = bool(payload.pop("dry_run"))
    return [SerenityStore().add_candidate(payload, dry_run=dry_run)]


@app.post("/agent/serenity/add_evidence", openapi_extra={"widget_config": {"type": "omni", "name": "Add Evidence"}})
async def agent_serenity_add_evidence(form: SerenityEvidenceForm) -> list[dict[str, Any]]:
    """Add a candidate evidence row from Workspace."""
    payload = form.model_dump()
    dry_run = bool(payload.pop("dry_run"))
    return [SerenityStore().add_evidence(payload, dry_run=dry_run)]


@app.post("/agent/serenity/add_catalyst", openapi_extra={"widget_config": {"type": "omni", "name": "Add Catalyst"}})
async def agent_serenity_add_catalyst(form: SerenityCatalystForm) -> list[dict[str, Any]]:
    """Add a catalyst or proof point from Workspace."""
    payload = form.model_dump()
    dry_run = bool(payload.pop("dry_run"))
    return [SerenityStore().add_catalyst(payload, dry_run=dry_run)]


@app.post("/agent/serenity/update_status", openapi_extra={"widget_config": {"type": "omni", "name": "Update Status"}})
async def agent_serenity_update_status(form: SerenityStatusForm) -> list[dict[str, Any]]:
    """Update a candidate research status from Workspace."""
    return [SerenityStore().update_candidate_status(form.symbol, form.status, dry_run=form.dry_run)]


@app.post("/agent/serenity/archive_candidate", openapi_extra={"widget_config": {"type": "omni", "name": "Archive Candidate"}})
async def agent_serenity_archive_candidate(form: SerenityArchiveForm) -> list[dict[str, Any]]:
    """Archive a candidate by marking it Exclude."""
    return [SerenityStore().archive_candidate(form.symbol, dry_run=form.dry_run)]


@app.get("/agent/serenity/proposals", openapi_extra={"widget_config": {"name": "Agent Proposals"}})
async def agent_serenity_proposals(status: str = "pending", symbol: str | None = None) -> list[dict[str, Any]]:
    """Agent proposals awaiting approval."""
    rows = SerenityStore().list_proposals(status=status or None, symbol=symbol)
    return [_proposal_row(row) for row in rows]


@app.get("/agent/serenity/proposal_history")
async def agent_serenity_proposal_history(symbol: str | None = None) -> list[dict[str, Any]]:
    """Executed and rejected proposal history."""
    rows = [row for row in SerenityStore().list_proposals(symbol=symbol) if row.get("approval_status") != "pending"]
    return [_proposal_row(row) for row in rows]


@app.get("/agent/serenity/daily_brief")
async def agent_serenity_daily_brief(limit: int = 8) -> list[dict[str, Any]]:
    """Daily agent brief combining pending proposals, action inbox and radar."""
    rows: list[dict[str, Any]] = []
    for proposal in SerenityStore().list_proposals(status="pending")[:limit]:
        rows.append({
            "section": "pending_proposal",
            "symbol": proposal.get("symbol"),
            "priority": "high",
            "item": proposal.get("recommended_change"),
            "why_now": proposal.get("why_now"),
            "next_step": f"Approve or reject {proposal.get('proposal_id')}.",
            "proposal_id": proposal.get("proposal_id"),
        })
    for item in (await agent_serenity_action_inbox())[:limit]:
        rows.append({
            "section": "action_inbox",
            "symbol": item.get("symbol"),
            "priority": item.get("priority"),
            "item": item.get("item"),
            "why_now": item.get("status"),
            "next_step": item.get("next_step"),
            "proposal_id": "",
        })
    for item in (await agent_serenity_radar())[:limit]:
        rows.append({
            "section": "radar",
            "symbol": item.get("symbol"),
            "priority": item.get("status"),
            "item": item.get("role"),
            "why_now": item.get("risk_flags"),
            "next_step": item.get("top_catalyst"),
            "proposal_id": "",
        })
    return rows


@app.post("/agent/serenity/create_proposal")
async def agent_serenity_create_proposal(form: SerenityProposalForm) -> list[dict[str, Any]]:
    """Create a pending agent proposal. Agent-facing endpoint; proposals require approval before execution."""
    return [_proposal_row(SerenityStore().create_proposal(form.model_dump()))]


@app.post("/agent/serenity/approve_proposal", openapi_extra={"widget_config": {"type": "omni", "name": "Approve Proposal"}})
async def agent_serenity_approve_proposal(form: SerenityProposalDecisionForm) -> list[dict[str, Any]]:
    """Approve a pending proposal and execute its dry_run_payload as a real write."""
    return [SerenityStore().approve_proposal(form.proposal_id, form.decision_note)]


@app.post("/agent/serenity/reject_proposal", openapi_extra={"widget_config": {"type": "omni", "name": "Reject Proposal"}})
async def agent_serenity_reject_proposal(form: SerenityProposalDecisionForm) -> list[dict[str, Any]]:
    """Reject a pending proposal and keep it in history."""
    return [SerenityStore().reject_proposal(form.proposal_id, form.decision_note)]


@app.get("/agent/serenity/scorecard")
async def agent_serenity_scorecard(symbol: str = "DEMO2") -> list[dict[str, Any]]:
    """Single-name Serenity-style thesis, evidence, catalyst and invalidation card."""
    symbol = symbol.upper().strip()
    data, evidence_by_symbol, catalysts_by_symbol, bottlenecks_by_id = _serenity_context()
    candidates = [candidate for candidate in data.candidates if candidate.symbol == symbol]
    if not candidates:
        return [{
            "symbol": symbol,
            "company_name": "",
            "status": "Exclude",
            "serenity_score": 0,
            "score_breakdown": "",
            "bottleneck": "",
            "mega_cap_demand_path": "",
            "thesis": "Candidate not found in local Serenity data.",
            "confirmed_evidence": "",
            "inferred_evidence": "",
            "speculative_evidence": "",
            "unverified_evidence": "",
            "valuation_setup": "",
            "catalysts": "",
            "risks": "missing local candidate",
            "what_would_invalidate_it": "",
            "next_research_action": "Add candidate to openbb-agent-tools/serenity/candidates.json and evidence files.",
            "source_status": data.source_status,
        }]
    candidate = candidates[0]
    enrichment = enrich_symbol(candidate.symbol)
    candidate_bottlenecks = [bottlenecks_by_id[b] for b in candidate.bottleneck_ids if b in bottlenecks_by_id]
    evidence_rows = evidence_by_symbol.get(candidate.symbol, [])
    catalyst_rows = catalysts_by_symbol.get(candidate.symbol, [])
    result = score_candidate(candidate, candidate_bottlenecks, evidence_rows, catalyst_rows, enrichment.get("risk_flag_list", []))
    return [{
        "symbol": candidate.symbol,
        "company_name": candidate.company_name,
        "status": result.status,
        "serenity_score": result.score,
        "score_breakdown": result.breakdown_text(),
        "bottleneck": "; ".join(b.name for b in candidate_bottlenecks),
        "mega_cap_demand_path": candidate.mega_cap_demand_path,
        "thesis": candidate.thesis,
        "confirmed_evidence": _claims(evidence_rows, "confirmed"),
        "inferred_evidence": _claims(evidence_rows, "inferred"),
        "speculative_evidence": _claims(evidence_rows, "speculative"),
        "unverified_evidence": _claims(evidence_rows, "unverified"),
        "valuation_setup": f"Market cap: {enrichment.get('market_cap_display')}; price flags: {enrichment.get('risk_flags')}",
        "catalysts": "; ".join(f"{row.date}: {row.description}" for row in catalyst_rows),
        "risks": ", ".join(result.risks),
        "what_would_invalidate_it": candidate.invalidation,
        "next_research_action": _next_action(result.status),
        "source_status": _merge_source_status(data.source_status, enrichment.get("source_status")),
    }]


@app.get("/agent/serenity/bottlenecks")
async def agent_serenity_bottlenecks() -> list[dict[str, Any]]:
    """AI/semi bottleneck map."""
    data = _serenity_data()
    return [asdict(row) for row in data.bottlenecks]


@app.get("/agent/serenity/evidence")
async def agent_serenity_evidence(symbol: str | None = None) -> list[dict[str, Any]]:
    """Evidence chain rows, optionally filtered by symbol."""
    data = _serenity_data()
    rows = data.evidence
    if symbol:
        rows = [row for row in rows if row.symbol == symbol.upper().strip()]
    return [asdict(row) for row in rows]


@app.get("/agent/serenity/catalysts")
async def agent_serenity_catalysts(symbol: str | None = None) -> list[dict[str, Any]]:
    """Catalyst and proof-point rows, optionally filtered by symbol."""
    data = _serenity_data()
    rows = data.catalysts
    if symbol:
        rows = [row for row in rows if row.symbol == symbol.upper().strip()]
    return [asdict(row) for row in rows]


@app.get("/agent/serenity/report")
async def agent_serenity_report() -> list[dict[str, Any]]:
    """Generate a Markdown Serenity research report."""
    data = _serenity_data()
    path = generate_report(data)
    statuses = [row["status"] for row in await agent_serenity_radar()]
    return [{
        "path": str(path),
        "generated_at": pd.Timestamp.now().isoformat(),
        "candidate_count": len(data.candidates),
        "high_priority_count": statuses.count("High-priority research candidate"),
        "watchlist_count": statuses.count("Watchlist candidate"),
        "post_rerating_count": statuses.count("Post-rerating caution"),
        "status": "ok",
    }]


def _claims(rows: list[Any], level: str) -> str:
    return "; ".join(row.claim for row in rows if row.level == level)


def _evidence_summary(rows: list[Any]) -> str:
    counts = {level: 0 for level in ["confirmed", "inferred", "speculative", "unverified"]}
    for row in rows:
        counts[row.level] = counts.get(row.level, 0) + 1
    return ", ".join(f"{key}: {value}" for key, value in counts.items() if value)


def _merge_source_status(local_status: str, enrichment_status: Any) -> str:
    if local_status != "ok":
        return local_status
    return str(enrichment_status or "ok")


def _next_action(status: str) -> str:
    if status == "Post-rerating caution":
        return "Separate thesis quality from entry quality; monitor next guidance and valuation reset."
    if status == "Wait for confirmation":
        return "Wait for customer qualification, capacity, revenue, or guidance proof point."
    if status == "Watchlist candidate":
        return "Read latest filing and monitor catalyst proof point."
    if status == "High-priority research candidate":
        return "Deepen evidence chain and compare valuation against confirmed ramp."
    return "Archive unless new evidence changes the thesis."


def _proposal_row(row: dict[str, Any]) -> dict[str, Any]:
    payload = row.get("dry_run_payload") or {}
    receipt = row.get("execution_receipt") or {}
    return {
        "proposal_id": row.get("proposal_id", ""),
        "symbol": row.get("symbol", ""),
        "action_type": row.get("action_type", ""),
        "recommended_change": row.get("recommended_change", ""),
        "evidence": row.get("evidence", ""),
        "risk": row.get("risk", ""),
        "why_now": row.get("why_now", ""),
        "approval_status": row.get("approval_status", ""),
        "created_at": row.get("created_at", ""),
        "decided_at": row.get("decided_at", ""),
        "decision_note": row.get("decision_note", ""),
        "dry_run_payload": payload,
        "dry_run_payload_json": json.dumps(payload, ensure_ascii=False),
        "execution_status": receipt.get("status", ""),
        "execution_message": receipt.get("message", ""),
    }

# --- Premarket wrappers -----------------------------------------------------
# These wrappers avoid an OpenBB Workspace metadata issue where the built-in
# equity Historical Chart widget omits the required `symbol` query param.

PREMARKET_WATCHLIST = [
    symbol.strip().upper()
    for symbol in os.environ.get("PREMARKET_WATCHLIST", "DEMO1,DEMO2,DEMO3").split(",")
    if symbol.strip()
]


def _premarket_symbol_stats(symbol: str) -> dict[str, Any]:
    try:
        import yfinance as yf  # type: ignore
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="6mo", interval="1d", auto_adjust=False)
        if hist.empty:
            return {"symbol": symbol, "status": "no_data"}
        close = float(hist["Close"].iloc[-1])
        prev = float(hist["Close"].iloc[-2]) if len(hist) > 1 else close
        m1 = float(hist["Close"].iloc[-22]) if len(hist) > 22 else float(hist["Close"].iloc[0])
        ytd = hist[hist.index.year == hist.index[-1].year]
        ytd0 = float(ytd["Close"].iloc[0]) if not ytd.empty else float(hist["Close"].iloc[0])
        high_52w = float(hist["High"].max())
        volume = int(hist["Volume"].iloc[-1]) if "Volume" in hist else None
        return {
            "symbol": symbol,
            "close": _round(close),
            "one_day_pct": _round((close / prev - 1) * 100),
            "one_month_pct": _round((close / m1 - 1) * 100),
            "ytd_pct": _round((close / ytd0 - 1) * 100),
            "high_52w_gap_pct": _round((close / high_52w - 1) * 100),
            "volume": volume,
            "risk_flags": ", ".join(flag for flag, active in {
                "1D hot": abs((close / prev - 1) * 100) >= 10,
                "1M chase": (close / m1 - 1) * 100 >= 50,
                "YTD chase": (close / ytd0 - 1) * 100 >= 100,
                "near 52W high": (close / high_52w - 1) * 100 >= -3,
            }.items() if active),
            "status": "ok",
        }
    except Exception as exc:
        return {"symbol": symbol, "status": "error", "error": str(exc)[:120]}


@app.get("/agent/premarket/watch_performance", openapi_extra={"widget_config": {"name": "AI Infra Watch Performance"}})
async def agent_premarket_watch_performance(symbols: str = ",".join(PREMARKET_WATCHLIST)) -> list[dict[str, Any]]:
    """Premarket AI infra watchlist performance and chase-risk flags."""
    rows = [_premarket_symbol_stats(sym.strip().upper()) for sym in symbols.split(",") if sym.strip()]
    return rows


@app.get("/agent/premarket/leaders", openapi_extra={"widget_config": {"name": "AI Infra Leaders / Laggards"}})
async def agent_premarket_leaders(symbols: str = ",".join(PREMARKET_WATCHLIST)) -> list[dict[str, Any]]:
    """Rank AI infra names by relative move for premarket read-through."""
    rows = [_premarket_symbol_stats(sym.strip().upper()) for sym in symbols.split(",") if sym.strip()]
    ok = [row for row in rows if row.get("status") == "ok"]
    ok.sort(key=lambda row: (row.get("one_day_pct") is not None, row.get("one_day_pct") or -999), reverse=True)
    for i, row in enumerate(ok, 1):
        row["rank"] = i
        move = row.get("one_day_pct") or 0
        row["classification"] = "leader" if i <= 3 else "laggard/monitor" if move < 1 else "sympathy/confirm"
    return ok
