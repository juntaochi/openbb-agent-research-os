"""Markdown reporting for Serenity research data."""

from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path

from .scoring import score_candidate
from .store import SerenityData, group_by_symbol

DEFAULT_REPORT_DIR = Path(os.environ.get("SERENITY_REPORT_DIR", "reports"))


def generate_report(data: SerenityData, out_dir: Path | None = None) -> Path:
    out = out_dir or DEFAULT_REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    path = out / f"serenity-research-{datetime.now().strftime('%Y-%m-%d')}.md"
    evidence_by_symbol = group_by_symbol(data.evidence)
    catalysts_by_symbol = group_by_symbol(data.catalysts)

    lines = [
        f"# Serenity-style supplier research - {generated}",
        "",
        "Research-only output. Not investment advice or trade execution.",
        "",
        "## Ranked watchlist",
        "",
        "| Rank | Symbol | Role | Score | Status | Main risk |",
        "|---:|---|---|---:|---|---|",
    ]

    scored = []
    for candidate in data.candidates:
        result = score_candidate(
            candidate=candidate,
            bottlenecks=[b for b in data.bottlenecks if b.id in candidate.bottleneck_ids],
            evidence=evidence_by_symbol.get(candidate.symbol, []),
            catalysts=catalysts_by_symbol.get(candidate.symbol, []),
            market_flags=[],
        )
        scored.append((result.score, candidate, result))

    for rank, (_, candidate, result) in enumerate(sorted(scored, key=lambda item: item[0], reverse=True), 1):
        lines.append(
            f"| {rank} | {candidate.symbol} | {candidate.role} | {result.score:.2f} | {result.status} | {', '.join(result.risks[:2])} |"
        )

    lines.extend(["", "## Scorecards", ""])
    for _, candidate, result in sorted(scored, key=lambda item: item[0], reverse=True):
        evidence_rows = evidence_by_symbol.get(candidate.symbol, [])
        catalyst_rows = catalysts_by_symbol.get(candidate.symbol, [])
        lines.extend(
            [
                f"### {candidate.symbol} - {candidate.company_name}",
                "",
                f"- Status: {result.status}",
                f"- Score: {result.score:.2f}",
                f"- Bottleneck role: {candidate.role}",
                f"- Demand path: {candidate.mega_cap_demand_path}",
                f"- Thesis: {candidate.thesis}",
                f"- Invalidation: {candidate.invalidation}",
                f"- Risks: {', '.join(result.risks)}",
                "- Evidence:",
            ]
        )
        for row in evidence_rows:
            lines.append(f"  - {row.level}: {row.claim} ({row.source})")
        if not evidence_rows:
            lines.append("  - none")
        lines.append("- Catalysts:")
        for row in catalyst_rows:
            lines.append(f"  - {row.date}: {row.description} / proof point: {row.proof_point}")
        if not catalyst_rows:
            lines.append("  - none")
        lines.append("")

    path.write_text("\n".join(lines) + "\n")
    return path
