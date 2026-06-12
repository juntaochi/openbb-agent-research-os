"""Local JSON store for Serenity research data."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from typing import Any, Iterable, TypeVar

from .models import AgentProposal, Bottleneck, Candidate, Catalyst, Evidence

T = TypeVar("T")

DEFAULT_DATA_DIR = Path(os.environ.get("SERENITY_DATA_DIR", Path.home() / "OpenBB" / "openbb-agent-tools" / "serenity"))


@dataclass
class SerenityData:
    bottlenecks: list[Bottleneck] = field(default_factory=list)
    candidates: list[Candidate] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    catalysts: list[Catalyst] = field(default_factory=list)
    proposals: list[AgentProposal] = field(default_factory=list)
    source_status: str = "ok"
    errors: list[str] = field(default_factory=list)


def group_by_symbol(rows: Iterable[T]) -> dict[str, list[T]]:
    grouped: dict[str, list[T]] = {}
    for row in rows:
        symbol = getattr(row, "symbol", "")
        grouped.setdefault(symbol, []).append(row)
    return grouped


class SerenityStore:
    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or DEFAULT_DATA_DIR

    def load(self) -> SerenityData:
        data = SerenityData()
        if not self.data_dir.exists():
            data.source_status = "local_data_missing"
            data.errors.append(f"Missing data directory: {self.data_dir}")
            return data

        try:
            data.bottlenecks = self._load_rows("bottlenecks.json", Bottleneck)
            data.candidates = self._load_rows("candidates.json", Candidate)
            data.evidence = self._load_rows("evidence.json", Evidence)
            data.catalysts = self._load_rows("catalysts.json", Catalyst)
            data.proposals = self._load_rows("proposals.json", AgentProposal)
        except Exception as exc:
            data.source_status = "local_data_invalid"
            data.errors.append(str(exc))
            return data

        missing = [
            name
            for name in ["bottlenecks.json", "candidates.json", "evidence.json", "catalysts.json"]
            if not (self.data_dir / name).exists()
        ]
        if missing:
            data.source_status = "local_data_missing"
            data.errors.extend(f"Missing {name}" for name in missing)
        return data

    def _load_rows(self, filename: str, model: type[T]) -> list[T]:
        path = self.data_dir / filename
        if not path.exists():
            return []
        raw = json.loads(path.read_text())
        if not isinstance(raw, list):
            raise ValueError(f"{filename} must contain a JSON list")
        return [model(**item) for item in raw]

    def add_candidate(self, payload: dict[str, Any], dry_run: bool = False) -> dict[str, Any]:
        candidate = Candidate(**payload)
        rows = self._read_json_list("candidates.json")
        existing = [str(row.get("symbol", "")).upper().strip() for row in rows]
        if candidate.symbol in existing:
            return self._receipt("add_candidate", candidate.symbol, "skipped", "Candidate already exists.", dry_run)
        if not dry_run:
            rows.append(payload | {"symbol": candidate.symbol})
            self._write_json_list("candidates.json", rows)
        return self._receipt("add_candidate", candidate.symbol, "dry_run" if dry_run else "written", "Candidate accepted.", dry_run)

    def add_evidence(self, payload: dict[str, Any], dry_run: bool = False) -> dict[str, Any]:
        evidence = Evidence(**payload)
        rows = self._read_json_list("evidence.json")
        if not dry_run:
            rows.append(payload | {"symbol": evidence.symbol, "level": evidence.level})
            self._write_json_list("evidence.json", rows)
        return self._receipt("add_evidence", evidence.symbol, "dry_run" if dry_run else "written", "Evidence accepted.", dry_run)

    def add_catalyst(self, payload: dict[str, Any], dry_run: bool = False) -> dict[str, Any]:
        catalyst = Catalyst(**payload)
        rows = self._read_json_list("catalysts.json")
        if not dry_run:
            rows.append(payload | {"symbol": catalyst.symbol, "status": catalyst.status})
            self._write_json_list("catalysts.json", rows)
        return self._receipt("add_catalyst", catalyst.symbol, "dry_run" if dry_run else "written", "Catalyst accepted.", dry_run)

    def update_candidate_status(self, symbol: str, status: str, dry_run: bool = False) -> dict[str, Any]:
        candidate_symbol = str(symbol).upper().strip()
        if status not in {
            "High-priority research candidate",
            "Watchlist candidate",
            "Wait for confirmation",
            "Post-rerating caution",
            "Research-only case study",
            "Exclude",
        }:
            raise ValueError(f"Unsupported status: {status}")
        rows = self._read_json_list("candidates.json")
        for row in rows:
            if str(row.get("symbol", "")).upper().strip() == candidate_symbol:
                if not dry_run:
                    row["status_override"] = status
                    self._write_json_list("candidates.json", rows)
                return self._receipt("update_candidate_status", candidate_symbol, "dry_run" if dry_run else "written", f"Status set to {status}.", dry_run)
        return self._receipt("update_candidate_status", candidate_symbol, "skipped", "Candidate not found.", dry_run)

    def archive_candidate(self, symbol: str, dry_run: bool = False) -> dict[str, Any]:
        return self.update_candidate_status(symbol, "Exclude", dry_run)

    def list_proposals(self, status: str | None = None, symbol: str | None = None) -> list[dict[str, Any]]:
        proposals = [asdict(row) for row in self.load().proposals]
        if status:
            proposals = [row for row in proposals if row.get("approval_status") == status]
        if symbol:
            wanted = str(symbol).upper().strip()
            proposals = [row for row in proposals if row.get("symbol") == wanted]
        return sorted(proposals, key=lambda row: str(row.get("created_at", "")), reverse=True)

    def create_proposal(self, payload: dict[str, Any]) -> dict[str, Any]:
        proposal_payload = dict(payload)
        proposal_payload["proposal_id"] = proposal_payload.get("proposal_id") or self._new_proposal_id()
        proposal_payload["created_at"] = proposal_payload.get("created_at") or self._now()
        proposal_payload["approval_status"] = proposal_payload.get("approval_status") or "pending"
        proposal_payload["decided_at"] = proposal_payload.get("decided_at") or ""
        proposal_payload["decision_note"] = proposal_payload.get("decision_note") or ""
        proposal_payload["execution_receipt"] = proposal_payload.get("execution_receipt") or {}
        proposal = AgentProposal(**proposal_payload)
        rows = self._read_json_list("proposals.json")
        if any(str(row.get("proposal_id")) == proposal.proposal_id for row in rows):
            raise ValueError(f"Proposal already exists: {proposal.proposal_id}")
        rows.append(asdict(proposal))
        self._write_json_list("proposals.json", rows)
        return asdict(proposal)

    def approve_proposal(self, proposal_id: str, decision_note: str = "") -> dict[str, Any]:
        rows = self._read_json_list("proposals.json")
        proposal, idx = self._find_proposal(rows, proposal_id)
        if proposal.approval_status != "pending":
            return self._proposal_receipt(proposal, "skipped", f"Proposal is already {proposal.approval_status}.")
        receipt = self._execute_proposal(proposal)
        proposal.approval_status = "executed"
        proposal.decided_at = self._now()
        proposal.decision_note = decision_note or "Approved and executed."
        proposal.execution_receipt = receipt
        rows[idx] = asdict(proposal)
        self._write_json_list("proposals.json", rows)
        return self._proposal_receipt(proposal, "executed", "Proposal approved and executed.")

    def reject_proposal(self, proposal_id: str, decision_note: str = "") -> dict[str, Any]:
        rows = self._read_json_list("proposals.json")
        proposal, idx = self._find_proposal(rows, proposal_id)
        if proposal.approval_status != "pending":
            return self._proposal_receipt(proposal, "skipped", f"Proposal is already {proposal.approval_status}.")
        proposal.approval_status = "rejected"
        proposal.decided_at = self._now()
        proposal.decision_note = decision_note or "Rejected."
        rows[idx] = asdict(proposal)
        self._write_json_list("proposals.json", rows)
        return self._proposal_receipt(proposal, "rejected", "Proposal rejected.")

    def _find_proposal(self, rows: list[dict[str, Any]], proposal_id: str) -> tuple[AgentProposal, int]:
        wanted = str(proposal_id).strip()
        for idx, row in enumerate(rows):
            if str(row.get("proposal_id", "")).strip() == wanted:
                return AgentProposal(**row), idx
        raise ValueError(f"Proposal not found: {proposal_id}")

    def _execute_proposal(self, proposal: AgentProposal) -> dict[str, Any]:
        payload = dict(proposal.dry_run_payload)
        payload.pop("dry_run", None)
        if proposal.action_type == "add_candidate":
            return self.add_candidate(payload, dry_run=False)
        if proposal.action_type == "add_evidence":
            return self.add_evidence(payload, dry_run=False)
        if proposal.action_type == "add_catalyst":
            return self.add_catalyst(payload, dry_run=False)
        if proposal.action_type == "update_status":
            return self.update_candidate_status(payload.get("symbol", proposal.symbol), payload["status"], dry_run=False)
        if proposal.action_type == "archive_candidate":
            return self.archive_candidate(payload.get("symbol", proposal.symbol), dry_run=False)
        raise ValueError(f"Unsupported proposal action_type: {proposal.action_type}")

    def _proposal_receipt(self, proposal: AgentProposal, status: str, message: str) -> dict[str, Any]:
        return {
            "action": "proposal_decision",
            "proposal_id": proposal.proposal_id,
            "symbol": proposal.symbol,
            "status": status,
            "approval_status": proposal.approval_status,
            "message": message,
            "timestamp": self._now(),
            "next_step": f"Open /agent/serenity/proposals?symbol={proposal.symbol}",
        }

    def _read_json_list(self, filename: str) -> list[dict[str, Any]]:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        path = self.data_dir / filename
        if not path.exists():
            return []
        raw = json.loads(path.read_text())
        if not isinstance(raw, list):
            raise ValueError(f"{filename} must contain a JSON list")
        return raw

    def _write_json_list(self, filename: str, rows: list[dict[str, Any]]) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        path = self.data_dir / filename
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
        tmp.replace(path)

    def _receipt(self, action: str, symbol: str, status: str, message: str, dry_run: bool) -> dict[str, Any]:
        receipt = {
            "action": action,
            "symbol": symbol,
            "status": status,
            "message": message,
            "dry_run": dry_run,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "next_step": f"Open /agent/serenity/scorecard?symbol={symbol}" if symbol else "Open Serenity Radar",
        }
        if not dry_run:
            log_path = self.data_dir / "actions.jsonl"
            with log_path.open("a") as handle:
                handle.write(json.dumps(receipt, ensure_ascii=False) + "\n")
        return receipt

    def _new_proposal_id(self) -> str:
        return f"prop_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}"

    def _now(self) -> str:
        return datetime.now().isoformat(timespec="seconds")
