"""Evidence completeness for engagement stages. Offline and read-only; never executes external actions.

  python3 evidence_check.py RECORD --stage {qualify,research,design,build,release,measure}

RECORD is workspace/record.json (schema_version 2, or the older version 1 dossier). Evidence lives
under the record's `evidence` object, keyed by the check ids below. A pass means the evidence entries
are present and well formed. It does not verify the evidence, run tests, or authorize a release,
payment or guarantee.
"""
import argparse
import json


STAGES = {
    "qualify": ["buyer_fit", "capacity", "baseline", "measurement_agreement"],
    "research": ["buyer_brief", "offer_facts", "incumbent_audit"],
    "design": ["scope", "journey", "content", "measurement_spec"],
    "build": ["implementation", "functional_tests"],
    "release": ["journey_tests", "accessibility", "claims", "performance", "rollback"],
    "measure": ["measurement_agreement", "assignment_integrity", "outcome_reconciliation", "decision_analysis", "guardrails"],
}
SURFACES = {
    "lead": ["lead_delivery", "lead_errors"],
    "booking": ["availability_conflict", "hold_expiry", "payment_states", "webhook_dedup", "confirmation_delivery", "refund_flow", "staff_reconciliation"],
    "internal": ["authentication", "role_boundaries", "staff_task", "audit_restore"],
    "migration": ["redirects", "indexability"],
}


def check(record, stage):
    if stage not in STAGES:
        raise ValueError("Unknown stage")
    if not isinstance(record, dict) or record.get("schema_version") not in (1, 2):
        raise ValueError("Expected an engagement record with schema_version 1 or 2")
    surfaces = record.get("surfaces", [])
    if not isinstance(surfaces, list) or any(x not in SURFACES for x in surfaces):
        raise ValueError("Surfaces must be a list drawn from lead, booking, internal, migration")
    evidence = record.get("evidence", {})
    if not isinstance(evidence, dict):
        raise ValueError("Evidence must be an object")
    requirements = list(STAGES[stage])
    if stage == "release":
        for surface in set(surfaces):
            requirements.extend(SURFACES[surface])
    missing = []
    issues = []
    if stage in ("build", "release") and not record.get("release_id"):
        issues.append("A candidate release_id is required.")
    if stage == "release" and not surfaces:
        issues.append("Declare applicable surfaces before release review.")
    for requirement in requirements:
        e = evidence.get(requirement)
        if not isinstance(e, dict) or e.get("status") != "verified" or not all(isinstance(e.get(k), str) and e[k].strip() for k in ("artifact", "observed_at", "reviewer")):
            missing.append(requirement)
        elif stage in ("build", "release") and e.get("release_id") != record.get("release_id"):
            missing.append(requirement + ": stale candidate version")
    return {"stage": stage, "evidence_complete": not missing and not issues,
            "missing": missing, "issues": issues,
            "decision_scope": "Completeness only. Inspect evidence, applicable scope and actual authorization. This is not a release, payment or eligibility decision."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("record")
    parser.add_argument("--stage", choices=STAGES, required=True)
    args = parser.parse_args(argv)
    try:
        with open(args.record, encoding="utf-8") as f:
            result = check(json.load(f), args.stage)
    except (ValueError, OSError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["evidence_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
