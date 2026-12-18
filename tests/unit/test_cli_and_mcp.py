"""Tests for Claims Triage CLI and stdio MCP server."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import claims_cli

_FIXTURE_US = Path(__file__).resolve().parents[2] / "fixtures" / "us" / "compile_request.json"


def test_cli_evaluate_us_fixture_approves(capsys):
    rc = claims_cli.main(["evaluate", "--input", str(_FIXTURE_US), "--json"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["decision_kind"] == "COMMIT"
    assert out["decision_code"] == "APPROVE"
    assert out["coverage_score"] == 1.0
    assert out["conflict_score"] == 0.0
    assert out["provenance_score"] >= 0.85


def test_cli_evaluate_missing_evidence_abstains():
    res = claims_cli.evaluate_request(
        fields={"patient_id": "P-1"},
        evidence=[{"field": "patient_id", "value": "P-1", "provenance": "CLINICAL_NOTE_V1"}],
        country="US",
    )
    assert res["decision_kind"] == "ABSTAIN"
    assert res["decision_code"] == "REVIEW"
    assert "R_MISSING_EVIDENCE" in res["reasons"]
    assert "diagnosis_code" in res["missing_evidence"]


def test_mcp_stdio_roundtrip():
    fixture_data = json.loads(_FIXTURE_US.read_text(encoding="utf-8"))
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "evaluate_regulated_claim",
                "arguments": {
                    "country": fixture_data["country"],
                    "case_id": fixture_data["case_id"],
                    "fields": fixture_data["fields"],
                    "evidence": fixture_data["evidence"],
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "inspect_policy_requirements",
                "arguments": {"country": "IN"},
            },
        },
    ]
    stdin_payload = "\n".join(json.dumps(r) for r in requests) + "\n"
    proc = subprocess.run(
        [sys.executable, "-m", "claims_mcp"],
        input=stdin_payload,
        text=True,
        capture_output=True,
        check=True,
    )
    lines = [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]
    assert len(lines) == 4
    assert lines[0]["result"]["serverInfo"]["name"] == "claims-triage-mcp"
    tools = lines[1]["result"]["tools"]
    assert {t["name"] for t in tools} == {
        "evaluate_regulated_claim",
        "inspect_policy_requirements",
    }

    eval_out = json.loads(lines[2]["result"]["content"][0]["text"])
    assert eval_out["decision_kind"] == "COMMIT"
    assert eval_out["decision_code"] == "APPROVE"

    pol_out = json.loads(lines[3]["result"]["content"][0]["text"])
    assert pol_out["country"] == "IN"
    assert pol_out["thresholds"]["PROV_MIN"] == 0.85
