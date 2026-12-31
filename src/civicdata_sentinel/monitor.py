"""Verified availability scoring, separate from metadata-only assessment."""

from dataclasses import asdict
from datetime import datetime

from .integrity import IntegrityWeights, assess_metadata
from .models import DatasetMetadata
from .resources import verify_resource


def assess_resources(dataset: DatasetMetadata, *, now: datetime | None = None) -> dict:
    """Probe every listed resource; use observed availability rather than URL syntax."""
    baseline = assess_metadata(dataset, now=now)
    checks = [verify_resource(resource) for resource in dataset.resources]
    components = dict(baseline.components)
    components["accessibility"] = round(sum(c.available for c in checks) / len(checks), 4) if checks else 0.0
    weights = IntegrityWeights()
    findings = list(baseline.findings)
    if any(not c.available for c in checks):
        findings.append("Some listed resources could not be reached during this observation")
    summary = {"total": len(checks), "available": 0, "http_errors": 0, "no_http_response": 0, "other_failures": 0}
    for check in checks:
        if check.available:
            summary["available"] += 1
        elif check.status is None:
            summary["no_http_response"] += 1
        elif check.status >= 400:
            summary["http_errors"] += 1
        else:
            summary["other_failures"] += 1
    return {
        "dataset_id": dataset.identifier,
        "provider": dataset.provider,
        "method": "verified-v2",
        "measured_at": baseline.measured_at,
        "score": round(100 * sum(v * getattr(weights, k) for k, v in components.items()), 2),
        "components": components,
        "findings": findings,
        "resource_summary": summary,
        "resources": [asdict(c) for c in checks],
    }
