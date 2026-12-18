"""Command-line interface for Claims Triage Engine."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from compiler import compile_case, load_policy
from service.policy import _policy_path_for_country, normalize_evidence_provenance


def evaluate_request(
    fields: Dict[str, Any],
    evidence: List[Dict[str, Any]],
    country: str = "US",
    case_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Normalize evidence provenance and run deterministic policy compilation."""
    c = (country or "US").upper()
    policy_path = _policy_path_for_country(c)
    policy = load_policy(policy_path)
    normalized_ev, remapped_count = normalize_evidence_provenance(c, evidence or [])
    result = compile_case(fields or {}, normalized_ev, policy=policy)
    result["country"] = c
    result["policy_version"] = getattr(policy, "policy_version", None)
    result["provenance_remapped_count"] = remapped_count
    if case_id:
        result["case_id"] = case_id
    return result


def inspect_policy_summary(country: str = "US") -> Dict[str, Any]:
    """Return structured summary of thresholds, fields, rules, and provenance weights."""
    c = (country or "US").upper()
    policy = load_policy(_policy_path_for_country(c))
    return {
        "country": c,
        "policy_version": getattr(policy, "policy_version", None),
        "spec_version": getattr(policy, "spec_version", None),
        "thresholds": {
            "COV_MIN": getattr(policy, "cov_min", None),
            "CON_MAX": getattr(policy, "con_max", None),
            "PROV_MIN": getattr(policy, "prov_min", None),
        },
        "required_fields": [
            {"name": f.name, "weight": f.weight}
            for f in getattr(policy, "required_fields", [])
        ],
        "conflict_rules": [r.id for r in getattr(policy, "conflict_rules", [])],
        "provenance_sources": [
            {"id": s.id, "rho": s.rho}
            for s in getattr(policy, "provenance_sources", [])
        ],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="claims-triage",
        description="Claims Triage Engine — Deterministic Regulated Decision & Audit CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    eval_p = sub.add_parser("evaluate", help="Evaluate a claim/review request JSON")
    eval_p.add_argument(
        "--input",
        required=True,
        help="Path to JSON file or '-' for stdin",
    )
    eval_p.add_argument(
        "--country",
        choices=["US", "IN"],
        default=None,
        help="Override country policy (US or IN)",
    )
    eval_p.add_argument("--json", action="store_true", help="Output JSON")

    insp_p = sub.add_parser("inspect-policy", help="Inspect policy requirements")
    insp_p.add_argument(
        "--country",
        choices=["US", "IN"],
        default="US",
        help="Policy country code (default: US)",
    )
    insp_p.add_argument("--json", action="store_true", help="Output JSON")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "evaluate":
        if args.input == "-":
            req = json.loads(sys.stdin.read())
        else:
            req = json.loads(Path(args.input).read_text(encoding="utf-8"))
        country = args.country or req.get("country", "US")
        res = evaluate_request(
            fields=req.get("fields") or {},
            evidence=req.get("evidence") or [],
            country=country,
            case_id=req.get("case_id"),
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"\nDecision: {res['decision_kind']} ({res['decision_code']})")
            print(f"Country / Policy: {res['country']} / {res['policy_version']}")
            print(
                f"Scores -> coverage={res['coverage_score']} | "
                f"conflict={res['conflict_score']} | provenance={res['provenance_score']}"
            )
            if res["missing_evidence"]:
                print(f"Missing evidence: {res['missing_evidence']} (next actor: {res['recommended_next_actor']})")
            if res["reasons"]:
                print(f"Reasons: {res['reasons']}")
            print("\nSponsor / Insiders / Custom Compliance Engineering: https://github.com/sponsors/dexflex66")
        return 0

    if args.command == "inspect-policy":
        summary = inspect_policy_summary(args.country)
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            print(f"\nPolicy {summary['policy_version']} ({summary['country']})")
            print(f"Thresholds: {summary['thresholds']}")
            print(f"Required fields: {[f['name'] for f in summary['required_fields']]}")
            print(f"Conflict rules: {summary['conflict_rules']}")
            print(f"Provenance sources: {summary['provenance_sources']}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
