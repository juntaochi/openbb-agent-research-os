import json
from pathlib import Path

from serenity.store import SerenityStore, group_by_symbol


def test_store_loads_seed_data():
    store = SerenityStore()
    data = store.load()
    symbols = {candidate.symbol for candidate in data.candidates}
    assert {"DEMO1", "DEMO2"}.issubset(symbols)
    assert data.bottlenecks
    assert data.evidence
    assert data.catalysts


def test_group_by_symbol():
    store = SerenityStore()
    data = store.load()
    grouped = group_by_symbol(data.evidence)
    assert "DEMO2" in grouped
    assert all(row.symbol == "DEMO2" for row in grouped["DEMO2"])


def test_store_reports_missing_files(tmp_path: Path):
    data_dir = tmp_path / "missing-serenity"
    store = SerenityStore(data_dir=data_dir)
    data = store.load()
    assert data.source_status == "local_data_missing"
    assert data.candidates == []


def test_store_rejects_invalid_json_shape(tmp_path: Path):
    data_dir = tmp_path / "serenity"
    data_dir.mkdir()
    (data_dir / "candidates.json").write_text(json.dumps({"bad": "shape"}))
    store = SerenityStore(data_dir=data_dir)
    data = store.load()
    assert data.source_status == "local_data_invalid"
    assert "candidates.json" in data.errors[0]


def test_store_proposal_approve_executes_payload(tmp_path: Path):
    data_dir = tmp_path / "serenity"
    _write_empty_store(data_dir)
    store = SerenityStore(data_dir=data_dir)

    proposal = store.create_proposal(
        {
            "symbol": "DEMO1",
            "action_type": "add_evidence",
            "recommended_change": "Add inferred evidence.",
            "evidence": "Company update.",
            "risk": "Still not primary-source confirmed.",
            "why_now": "Action inbox flagged unverified evidence.",
            "dry_run_payload": {
                "symbol": "DEMO1",
                "level": "inferred",
                "source_type": "mapping",
                "source": "test",
                "date": "2026-06-03",
                "claim": "Dry-run claim.",
            },
        }
    )
    receipt = store.approve_proposal(proposal["proposal_id"], "Looks valid.")

    assert receipt["status"] == "executed"
    evidence = store._read_json_list("evidence.json")
    assert evidence[0]["symbol"] == "DEMO1"
    assert store.list_proposals(status="executed")[0]["approval_status"] == "executed"


def test_store_reject_proposal_moves_to_history(tmp_path: Path):
    data_dir = tmp_path / "serenity"
    _write_empty_store(data_dir)
    store = SerenityStore(data_dir=data_dir)
    proposal = store.create_proposal(
        {
            "symbol": "DEMO1",
            "action_type": "add_evidence",
            "recommended_change": "Add inferred evidence.",
            "evidence": "Company update.",
            "risk": "Weak source.",
            "why_now": "Needs review.",
            "dry_run_payload": {
                "symbol": "DEMO1",
                "level": "inferred",
                "source_type": "mapping",
                "source": "test",
                "date": "2026-06-03",
                "claim": "Claim.",
            },
        }
    )

    receipt = store.reject_proposal(proposal["proposal_id"], "Not enough support.")

    assert receipt["status"] == "rejected"
    assert store.list_proposals(status="rejected")[0]["decision_note"] == "Not enough support."


def _write_empty_store(data_dir: Path) -> None:
    data_dir.mkdir()
    for filename in ["bottlenecks.json", "candidates.json", "evidence.json", "catalysts.json", "proposals.json"]:
        (data_dir / filename).write_text("[]")
