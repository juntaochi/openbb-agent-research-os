"""Token-efficient CLI wrapper for Serenity agent workflows."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_BASE_URLS = ["http://127.0.0.1:6900", "http://127.0.0.1:6901"]


def get_json(base_url: str, path: str, params: dict[str, Any] | None = None, timeout: int = 90) -> Any:
    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    url = f"{base_url.rstrip('/')}{path}{query}"
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode())


def post_json(base_url: str, path: str, payload: dict[str, Any]) -> Any:
    url = f"{base_url.rstrip('/')}{path}"
    data = json.dumps(payload).encode()
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read().decode())


def resolve_base_url(configured_base_url: str | None) -> str:
    if configured_base_url:
        return configured_base_url
    errors: list[str] = []
    for base_url in DEFAULT_BASE_URLS:
        try:
            get_json(base_url, "/agent/serenity/bottlenecks", timeout=5)
            return base_url
        except (TimeoutError, OSError, urllib.error.URLError) as exc:
            errors.append(f"{base_url}: {exc}")
    raise RuntimeError("could not reach Serenity backend. Tried " + "; ".join(errors))


def compact_radar(rows: list[dict[str, Any]], limit: int = 5) -> str:
    lines = ["RADAR rank|symbol|score|status|risk|catalyst|evidence"]
    for row in rows[:limit]:
        lines.append(
            "|".join(
                [
                    str(row.get("rank", "")),
                    str(row.get("symbol", "")),
                    str(row.get("serenity_score", "")),
                    str(row.get("status", "")),
                    _clip(row.get("risk_flags", ""), 80),
                    _clip(row.get("top_catalyst", ""), 80),
                    str(row.get("evidence_summary", "")),
                ]
            )
        )
    return "\n".join(lines)


def compact_inbox(rows: list[dict[str, Any]], limit: int = 8) -> str:
    lines = ["INBOX symbol|action|priority|status|item|next"]
    for row in rows[:limit]:
        lines.append(
            "|".join(
                [
                    str(row.get("symbol", "")),
                    str(row.get("action_type", "")),
                    str(row.get("priority", "")),
                    str(row.get("status", "")),
                    _clip(row.get("item", ""), 90),
                    _clip(row.get("next_step", ""), 90),
                ]
            )
        )
    return "\n".join(lines)


def compact_scorecard(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "SCORECARD empty"
    row = rows[0]
    fields = [
        ("symbol", row.get("symbol")),
        ("status", row.get("status")),
        ("score", row.get("serenity_score")),
        ("bottleneck", row.get("bottleneck")),
        ("thesis", row.get("thesis")),
        ("confirmed", row.get("confirmed_evidence")),
        ("inferred", row.get("inferred_evidence")),
        ("speculative", row.get("speculative_evidence")),
        ("unverified", row.get("unverified_evidence")),
        ("catalysts", row.get("catalysts")),
        ("risks", row.get("risks")),
        ("invalidate", row.get("what_would_invalidate_it")),
        ("next", row.get("next_research_action")),
    ]
    return "\n".join(f"{key}: {_clip(value, 240)}" for key, value in fields if value not in [None, ""])


def compact_evidence(rows: list[dict[str, Any]], limit: int = 12) -> str:
    lines = ["EVIDENCE symbol|level|source_type|source|date|claim|notes"]
    for row in rows[:limit]:
        lines.append(
            "|".join(
                [
                    str(row.get("symbol", "")),
                    str(row.get("level", "")),
                    str(row.get("source_type", "")),
                    _clip(row.get("source", ""), 50),
                    str(row.get("date", "")),
                    _clip(row.get("claim", ""), 120),
                    _clip(row.get("notes", ""), 80),
                ]
            )
        )
    return "\n".join(lines)


def compact_proposals(rows: list[dict[str, Any]], limit: int = 10) -> str:
    lines = ["PROPOSALS id|symbol|action|status|change|why_now|risk"]
    for row in rows[:limit]:
        lines.append(
            "|".join(
                [
                    str(row.get("proposal_id", "")),
                    str(row.get("symbol", "")),
                    str(row.get("action_type", "")),
                    str(row.get("approval_status", "")),
                    _clip(row.get("recommended_change", ""), 90),
                    _clip(row.get("why_now", ""), 80),
                    _clip(row.get("risk", ""), 80),
                ]
            )
        )
    return "\n".join(lines)


def compact_daily_brief(rows: list[dict[str, Any]], limit: int = 12) -> str:
    lines = ["DAILY section|symbol|priority|item|next|proposal_id"]
    for row in rows[:limit]:
        lines.append(
            "|".join(
                [
                    str(row.get("section", "")),
                    str(row.get("symbol", "")),
                    _clip(row.get("priority", ""), 50),
                    _clip(row.get("item", ""), 90),
                    _clip(row.get("next_step", ""), 90),
                    str(row.get("proposal_id", "")),
                ]
            )
        )
    return "\n".join(lines)


def _clip(value: Any, limit: int) -> str:
    text = " ".join(str(value or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def main() -> int:
    parser = argparse.ArgumentParser(description="Compact Serenity CLI for LLM/agent workflows")
    parser.add_argument("--base-url", default=None, help="Override OpenBB API base URL. Defaults to auto-detecting 6900 then 6901.")
    parser.add_argument("--json", action="store_true", help="Emit raw JSON instead of compact text")
    sub = parser.add_subparsers(dest="cmd", required=True)

    brief = sub.add_parser("brief", help="Compact daily brief: action inbox plus radar")
    brief.add_argument("--limit", type=int, default=5)

    radar = sub.add_parser("radar", help="Compact ranked radar")
    radar.add_argument("--limit", type=int, default=5)

    inbox = sub.add_parser("inbox", help="Compact action inbox")
    inbox.add_argument("--symbol", default=None)
    inbox.add_argument("--limit", type=int, default=8)

    scorecard = sub.add_parser("scorecard", help="Compact single-name scorecard")
    scorecard.add_argument("symbol")

    evidence = sub.add_parser("evidence", help="Compact evidence chain")
    evidence.add_argument("symbol")
    evidence.add_argument("--limit", type=int, default=12)

    proposals = sub.add_parser("proposals", help="Compact agent proposal queue")
    proposals.add_argument("--status", default="pending")
    proposals.add_argument("--symbol", default=None)
    proposals.add_argument("--limit", type=int, default=10)

    history = sub.add_parser("proposal-history", help="Compact executed/rejected proposal history")
    history.add_argument("--symbol", default=None)
    history.add_argument("--limit", type=int, default=10)

    daily = sub.add_parser("daily-brief", help="Compact daily brief including proposals, inbox, and radar")
    daily.add_argument("--limit", type=int, default=12)

    add_evidence = sub.add_parser("dry-run-evidence", help="Create dry-run Add Evidence receipt")
    add_evidence.add_argument("symbol")
    add_evidence.add_argument("--level", default="inferred")
    add_evidence.add_argument("--source-type", default="mapping")
    add_evidence.add_argument("--source", required=True)
    add_evidence.add_argument("--date", required=True)
    add_evidence.add_argument("--claim", required=True)
    add_evidence.add_argument("--url", default="")
    add_evidence.add_argument("--notes", default="")

    propose_evidence = sub.add_parser("propose-evidence", help="Create a pending Add Evidence proposal")
    propose_evidence.add_argument("symbol")
    propose_evidence.add_argument("--level", default="inferred")
    propose_evidence.add_argument("--source-type", default="mapping")
    propose_evidence.add_argument("--source", required=True)
    propose_evidence.add_argument("--date", required=True)
    propose_evidence.add_argument("--claim", required=True)
    propose_evidence.add_argument("--url", default="")
    propose_evidence.add_argument("--notes", default="")
    propose_evidence.add_argument("--recommended-change", default="")
    propose_evidence.add_argument("--evidence", default="")
    propose_evidence.add_argument("--risk", required=True)
    propose_evidence.add_argument("--why-now", required=True)

    approve = sub.add_parser("approve", help="Approve and execute a proposal")
    approve.add_argument("proposal_id")
    approve.add_argument("--note", default="")

    reject = sub.add_parser("reject", help="Reject a pending proposal")
    reject.add_argument("proposal_id")
    reject.add_argument("--reason", default="")

    args = parser.parse_args()

    try:
        base_url = resolve_base_url(args.base_url)
        if args.cmd == "brief":
            inbox_rows = get_json(base_url, "/agent/serenity/action_inbox")
            radar_rows = get_json(base_url, "/agent/serenity/radar")
            payload = {"inbox": inbox_rows[: args.limit], "radar": radar_rows[: args.limit]}
            output = json.dumps(payload, ensure_ascii=False, indent=2) if args.json else f"{compact_inbox(inbox_rows, args.limit)}\n\n{compact_radar(radar_rows, args.limit)}"
        elif args.cmd == "radar":
            rows = get_json(base_url, "/agent/serenity/radar")
            output = json.dumps(rows[: args.limit], ensure_ascii=False, indent=2) if args.json else compact_radar(rows, args.limit)
        elif args.cmd == "inbox":
            params = {"symbol": args.symbol} if args.symbol else None
            rows = get_json(base_url, "/agent/serenity/action_inbox", params)
            output = json.dumps(rows[: args.limit], ensure_ascii=False, indent=2) if args.json else compact_inbox(rows, args.limit)
        elif args.cmd == "scorecard":
            rows = get_json(base_url, "/agent/serenity/scorecard", {"symbol": args.symbol})
            output = json.dumps(rows, ensure_ascii=False, indent=2) if args.json else compact_scorecard(rows)
        elif args.cmd == "evidence":
            rows = get_json(base_url, "/agent/serenity/evidence", {"symbol": args.symbol})
            output = json.dumps(rows[: args.limit], ensure_ascii=False, indent=2) if args.json else compact_evidence(rows, args.limit)
        elif args.cmd == "proposals":
            params = {"status": args.status}
            if args.symbol:
                params["symbol"] = args.symbol
            rows = get_json(base_url, "/agent/serenity/proposals", params)
            output = json.dumps(rows[: args.limit], ensure_ascii=False, indent=2) if args.json else compact_proposals(rows, args.limit)
        elif args.cmd == "proposal-history":
            params = {"symbol": args.symbol} if args.symbol else None
            rows = get_json(base_url, "/agent/serenity/proposal_history", params)
            output = json.dumps(rows[: args.limit], ensure_ascii=False, indent=2) if args.json else compact_proposals(rows, args.limit)
        elif args.cmd == "daily-brief":
            rows = get_json(base_url, "/agent/serenity/daily_brief", {"limit": args.limit})
            output = json.dumps(rows[: args.limit], ensure_ascii=False, indent=2) if args.json else compact_daily_brief(rows, args.limit)
        elif args.cmd == "dry-run-evidence":
            rows = post_json(
                base_url,
                "/agent/serenity/add_evidence",
                {
                    "symbol": args.symbol,
                    "level": args.level,
                    "source_type": args.source_type,
                    "source": args.source,
                    "date": args.date,
                    "claim": args.claim,
                    "url": args.url,
                    "notes": args.notes,
                    "dry_run": True,
                },
            )
            output = json.dumps(rows, ensure_ascii=False, indent=2)
        elif args.cmd == "propose-evidence":
            dry_run_payload = {
                "symbol": args.symbol,
                "level": args.level,
                "source_type": args.source_type,
                "source": args.source,
                "date": args.date,
                "claim": args.claim,
                "url": args.url,
                "notes": args.notes,
                "dry_run": True,
            }
            rows = post_json(
                base_url,
                "/agent/serenity/create_proposal",
                {
                    "symbol": args.symbol,
                    "action_type": "add_evidence",
                    "recommended_change": args.recommended_change or f"Add {args.level} evidence: {args.claim}",
                    "evidence": args.evidence or args.claim,
                    "risk": args.risk,
                    "why_now": args.why_now,
                    "dry_run_payload": dry_run_payload,
                },
            )
            output = json.dumps(rows, ensure_ascii=False, indent=2) if args.json else compact_proposals(rows)
        elif args.cmd == "approve":
            rows = post_json(base_url, "/agent/serenity/approve_proposal", {"proposal_id": args.proposal_id, "decision_note": args.note})
            output = json.dumps(rows, ensure_ascii=False, indent=2)
        elif args.cmd == "reject":
            rows = post_json(base_url, "/agent/serenity/reject_proposal", {"proposal_id": args.proposal_id, "decision_note": args.reason})
            output = json.dumps(rows, ensure_ascii=False, indent=2)
        else:
            parser.error(f"Unsupported command: {args.cmd}")
            return 2
    except (RuntimeError, TimeoutError, OSError, urllib.error.URLError) as exc:
        target = args.base_url or ", ".join(DEFAULT_BASE_URLS)
        print(f"ERROR: could not reach Serenity backend at {target}: {exc}", file=sys.stderr)
        return 1

    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
