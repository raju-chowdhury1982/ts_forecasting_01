#!/usr/bin/env python3
"""Validate and report the evidence-based Phase 7 model candidate catalog."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence


REQUIRED_CANDIDATE_FIELDS = {
    "candidate_id", "family", "role", "segments", "information_contract",
    "target_representation", "output_constraint", "evidence", "assumptions",
    "compute_tier", "phase8_required",
}
ALLOWED_COMPUTE_TIERS = {"minimal", "low", "moderate", "high"}


def validate_catalog(catalog: dict[str, object]) -> list[str]:
    """Return contract violations; an empty list means the catalog is executable."""
    errors: list[str] = []
    if catalog.get("forecast_horizon_days") != 16:
        errors.append("forecast_horizon_days must equal the competition horizon of 16")
    retained = catalog.get("retained", [])
    if not retained:
        errors.append("at least one retained candidate is required")
        return errors
    identifiers = [item.get("candidate_id") for item in retained]
    if len(identifiers) != len(set(identifiers)):
        errors.append("candidate_id values must be unique")
    for index, item in enumerate(retained):
        missing = REQUIRED_CANDIDATE_FIELDS - set(item)
        if missing:
            errors.append(f"retained[{index}] missing fields: {sorted(missing)}")
        if not item.get("evidence"):
            errors.append(f"retained[{index}] must cite evidence")
        if not item.get("assumptions"):
            errors.append(f"retained[{index}] must state assumptions")
        if item.get("compute_tier") not in ALLOWED_COMPUTE_TIERS:
            errors.append(f"retained[{index}] has invalid compute_tier")
        if "nonnegative" not in str(item.get("output_constraint", "")).lower() and "clip at zero" not in str(item.get("output_constraint", "")).lower():
            errors.append(f"retained[{index}] must enforce nonnegative output")
    required_roles = {item["role"] for item in retained}
    if "required baseline" not in required_roles:
        errors.append("catalog must retain the Phase 4 weekly required baseline")
    if not any("global" in item["family"] for item in retained):
        errors.append("catalog must include a pooled/global candidate")
    if not any("intermittent" in item["segments"] or "highly_intermittent" in item["segments"] for item in retained):
        errors.append("catalog must cover intermittent segments")
    rejected = catalog.get("rejected_or_deferred", [])
    for index, item in enumerate(rejected):
        if not all(item.get(field) for field in ("family", "status", "reason", "reconsider_if")):
            errors.append(f"rejected_or_deferred[{index}] needs family/status/reason/reconsider_if")
    return errors


def analyze(config_path: Path, report_dir: Path) -> dict[str, object]:
    catalog = json.loads(config_path.read_text(encoding="utf-8"))
    errors = validate_catalog(catalog)
    retained = catalog.get("retained", [])
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "catalog_path": str(config_path), "catalog_version": catalog.get("catalog_version"),
        "forecast_horizon_days": catalog.get("forecast_horizon_days"),
        "retained_count": len(retained), "rejected_or_deferred_count": len(catalog.get("rejected_or_deferred", [])),
        "candidate_ids": [item["candidate_id"] for item in retained],
        "required_phase8_candidates": [item["candidate_id"] for item in retained if item["phase8_required"]],
        "information_contracts": sorted({item["information_contract"] for item in retained}),
        "compute_tiers": {tier: sum(item["compute_tier"] == tier for item in retained) for tier in sorted(ALLOWED_COMPUTE_TIERS)},
        "validation_errors": errors,
        "gate": "pass_for_baseline_implementation" if not errors else "fail_catalog_validation",
    }
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "phase7_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# Phase 7 Candidate Model Family Evidence", "", f"Generated (UTC): {report['generated_at_utc']}", "",
        "## Retained catalog", "",
    ]
    for item in retained:
        lines += [f"### {item['candidate_id']}", "", f"- Family/role: {item['family']} — {item['role']}.", f"- Segments: {', '.join(item['segments'])}.", f"- Information contract: {item['information_contract']}.", f"- Target/output: {item['target_representation']}; {item['output_constraint']}.", f"- Evidence: {'; '.join(item['evidence'])}.", f"- Assumptions: {'; '.join(item['assumptions'])}.", f"- Compute: {item['compute_tier']}; required in Phase 8: {item['phase8_required']}.", ""]
    lines += ["## Rejected or deferred", ""]
    for item in catalog.get("rejected_or_deferred", []):
        lines.append(f"- **{item['family']} ({item['status']}):** {item['reason']}. Reconsider if: {item['reconsider_if']}.")
    lines += ["", "## Gate", "", f"Validation errors: {errors or 'none'}.", f"**{report['gate']}**", ""]
    (report_dir / "phase7_report.md").write_text("\n".join(lines), encoding="utf-8")
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/model_candidates.json"))
    parser.add_argument("--report-dir", type=Path, default=Path("artifacts/reports/phase7"))
    args = parser.parse_args(argv)
    report = analyze(args.config, args.report_dir)
    print(json.dumps({"gate": report["gate"], "retained": report["retained_count"], "errors": report["validation_errors"]}))
    return 0 if not report["validation_errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
