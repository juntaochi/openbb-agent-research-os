from pathlib import Path

from fastapi.testclient import TestClient

from serenity.enrichment import enrich_symbol
from serenity.reporting import generate_report
from serenity.store import SerenityStore
import workspace_app
from workspace_app import app

client = TestClient(app)


def test_enrich_symbol_returns_stable_keys():
    enriched = enrich_symbol("DEMO2")
    for key in [
        "close",
        "one_day_pct",
        "one_month_pct",
        "ytd_pct",
        "market_cap_display",
        "risk_flags",
        "source_status",
    ]:
        assert key in enriched


def test_generate_report_writes_markdown(tmp_path: Path):
    data = SerenityStore().load()
    path = generate_report(data=data, out_dir=tmp_path)
    assert path.exists()
    text = path.read_text()
    assert "# Serenity-style supplier research" in text
    assert "DEMO2" in text


def test_radar_endpoint_shape():
    response = client.get("/agent/serenity/radar")
    assert response.status_code == 200
    rows = response.json()
    assert isinstance(rows, list)
    assert rows
    first = rows[0]
    for key in ["rank", "symbol", "serenity_score", "status", "source_status"]:
        assert key in first


def test_scorecard_endpoint_shape():
    response = client.get("/agent/serenity/scorecard", params={"symbol": "DEMO2"})
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["symbol"] == "DEMO2"
    assert "Wait for confirmation" in rows[0]["status"]


def test_bottlenecks_endpoint_shape():
    response = client.get("/agent/serenity/bottlenecks")
    assert response.status_code == 200
    rows = response.json()
    assert rows
    assert "id" in rows[0]


def test_evidence_endpoint_shape():
    response = client.get("/agent/serenity/evidence", params={"symbol": "DEMO2"})
    assert response.status_code == 200
    rows = response.json()
    assert rows
    assert all(row["symbol"] == "DEMO2" for row in rows)


def test_catalysts_endpoint_shape():
    response = client.get("/agent/serenity/catalysts", params={"symbol": "DEMO2"})
    assert response.status_code == 200
    rows = response.json()
    assert rows
    assert all(row["symbol"] == "DEMO2" for row in rows)


def test_report_endpoint_shape():
    response = client.get("/agent/serenity/report")
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["status"] == "ok"
    assert rows[0]["path"].endswith(".md")


def test_action_inbox_endpoint_shape():
    response = client.get("/agent/serenity/action_inbox")
    assert response.status_code == 200
    rows = response.json()
    assert rows
    for key in ["symbol", "action_type", "priority", "item", "next_step"]:
        assert key in rows[0]


def test_add_candidate_dry_run_receipt():
    response = client.post(
        "/agent/serenity/add_candidate",
        json={
            "symbol": "TESTX",
            "company_name": "Test Research Co",
            "exchange": "NASDAQ",
            "bottleneck_ids": ["silicon-photonics"],
            "role": "Test bottleneck supplier",
            "mega_cap_demand_path": "AI capex -> test supplier -> TESTX revenue",
            "thesis": "Dry-run thesis for endpoint shape testing.",
            "status_override": "Wait for confirmation",
            "invalidation": "No customer qualification or revenue proof appears.",
            "notes": "Test only",
            "dry_run": True,
        },
    )
    assert response.status_code == 200
    receipt = response.json()[0]
    assert receipt["action"] == "add_candidate"
    assert receipt["symbol"] == "TESTX"
    assert receipt["status"] == "dry_run"


def test_add_evidence_dry_run_receipt():
    response = client.post(
        "/agent/serenity/add_evidence",
        json={
            "symbol": "TESTX",
            "level": "inferred",
            "source_type": "mapping",
            "source": "test",
            "date": "2026-06-03",
            "claim": "Dry-run evidence claim.",
            "url": "",
            "notes": "",
            "dry_run": True,
        },
    )
    assert response.status_code == 200
    receipt = response.json()[0]
    assert receipt["action"] == "add_evidence"
    assert receipt["status"] == "dry_run"


def test_add_catalyst_dry_run_receipt():
    response = client.post(
        "/agent/serenity/add_catalyst",
        json={
            "symbol": "TESTX",
            "date": "monitor",
            "type": "qualification",
            "description": "Dry-run catalyst.",
            "proof_point": "Named customer qualification.",
            "status": "monitor",
            "dry_run": True,
        },
    )
    assert response.status_code == 200
    receipt = response.json()[0]
    assert receipt["action"] == "add_catalyst"
    assert receipt["status"] == "dry_run"


def test_update_status_dry_run_receipt():
    response = client.post(
        "/agent/serenity/update_status",
        json={
            "symbol": "DEMO1",
            "status": "Watchlist candidate",
            "dry_run": True,
        },
    )
    assert response.status_code == 200
    receipt = response.json()[0]
    assert receipt["action"] == "update_candidate_status"
    assert receipt["status"] == "dry_run"


def test_proposal_endpoints_create_approve_and_history(tmp_path: Path, monkeypatch):
    store = _proposal_test_store(tmp_path)
    monkeypatch.setattr(workspace_app, "SerenityStore", lambda: store)

    created_response = client.post(
        "/agent/serenity/create_proposal",
        json={
            "symbol": "DEMO1",
            "action_type": "add_evidence",
            "recommended_change": "Add inferred evidence.",
            "evidence": "Company update.",
            "risk": "Weak source.",
            "why_now": "Action inbox flagged this.",
            "dry_run_payload": {
                "symbol": "DEMO1",
                "level": "inferred",
                "source_type": "mapping",
                "source": "test",
                "date": "2026-06-03",
                "claim": "Claim.",
            },
        },
    )
    assert created_response.status_code == 200
    proposal = created_response.json()[0]
    assert proposal["approval_status"] == "pending"

    pending_response = client.get("/agent/serenity/proposals")
    assert pending_response.status_code == 200
    assert pending_response.json()[0]["proposal_id"] == proposal["proposal_id"]

    approved_response = client.post(
        "/agent/serenity/approve_proposal",
        json={"proposal_id": proposal["proposal_id"], "decision_note": "Approved."},
    )
    assert approved_response.status_code == 200
    assert approved_response.json()[0]["status"] == "executed"

    history_response = client.get("/agent/serenity/proposal_history")
    assert history_response.status_code == 200
    assert history_response.json()[0]["approval_status"] == "executed"


def test_daily_brief_endpoint_includes_pending_proposals(tmp_path: Path, monkeypatch):
    store = _proposal_test_store(tmp_path)
    store.create_proposal(
        {
            "symbol": "DEMO1",
            "action_type": "add_evidence",
            "recommended_change": "Add inferred evidence.",
            "evidence": "Company update.",
            "risk": "Weak source.",
            "why_now": "Needs review.",
            "dry_run_payload": {"symbol": "DEMO1", "level": "inferred", "source_type": "mapping", "source": "test", "date": "2026-06-03", "claim": "Claim."},
        }
    )
    monkeypatch.setattr(workspace_app, "SerenityStore", lambda: store)

    response = client.get("/agent/serenity/daily_brief")

    assert response.status_code == 200
    rows = response.json()
    assert rows[0]["section"] == "pending_proposal"
    assert rows[0]["symbol"] == "DEMO1"


def _proposal_test_store(tmp_path: Path) -> SerenityStore:
    data_dir = tmp_path / "serenity"
    data_dir.mkdir()
    (data_dir / "bottlenecks.json").write_text(
        '[{"id":"silicon-photonics","name":"Silicon photonics","category":"AI infrastructure","description":"Optical interconnect","architecture_phase":"cluster","bottleneck_within_bottleneck":"qualification","mega_cap_demand_paths":[],"watch_terms":[]}]'
    )
    (data_dir / "candidates.json").write_text(
        '[{"symbol":"DEMO1","company_name":"DEMO1 Technologies","exchange":"NASDAQ","bottleneck_ids":["silicon-photonics"],"role":"Photonics supplier","mega_cap_demand_path":"AI capex -> optics","thesis":"Test thesis.","status_override":"Wait for confirmation","invalidation":"No qualification.","notes":""}]'
    )
    (data_dir / "evidence.json").write_text(
        '[{"symbol":"DEMO1","level":"unverified","source_type":"mapping","source":"test","date":"2026-06-03","claim":"Unverified claim.","url":"","notes":""}]'
    )
    (data_dir / "catalysts.json").write_text(
        '[{"symbol":"DEMO1","date":"monitor","type":"qualification","description":"Customer qualification","proof_point":"Named customer","status":"monitor"}]'
    )
    (data_dir / "proposals.json").write_text("[]")
    return SerenityStore(data_dir=data_dir)
