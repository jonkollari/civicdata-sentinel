"""Summarize persisted observations without contacting external services."""

import sqlite3
from contextlib import closing
from itertools import pairwise
from pathlib import Path

from .changes import compare_snapshots
from .history import SnapshotStore


def summarize(path: Path, latest: dict) -> dict:
    """Report historical metadata changes and latest observed quality signals."""
    if not path.is_file():
        raise ValueError("History database does not exist")
    store = SnapshotStore(path)
    with closing(sqlite3.connect(path)) as db:
        groups = db.execute(
            "SELECT provider,dataset_id,COUNT(*) FROM snapshots GROUP BY provider,dataset_id"
        ).fetchall()
    datasets = []
    for provider, identifier, count in groups:
        records = store.history(provider, identifier, limit=count)[::-1]
        changed = 0
        invalid = 0
        for before, after in pairwise(records):
            try:
                changed += compare_snapshots(before, after).changed
            except ValueError:
                invalid += 1
        verifications = store.verification_history(provider, identifier)
        datasets.append({
            "provider": provider,
            "dataset_id": identifier,
            "title": records[-1].metadata.get("title"),
            "observations": count,
            "verified_observations": len(verifications),
            "historical_resources_checked": sum(v["resource_summary"]["total"] for v in verifications),
            "historical_resources_available": sum(v["resource_summary"]["available"] for v in verifications),
            "first_observed": records[0].observed_at,
            "last_observed": records[-1].observed_at,
            "changed_transitions": changed,
            "comparable_transitions": count - 1 - invalid,
            "invalid_transitions": invalid,
        })
    observations = latest["observations"]
    scores = [item["assessment"]["score"] for item in observations]
    return {
        "method": "metadata-v1",
        "total_observations": sum(row["observations"] for row in datasets),
        "historical_datasets": len(datasets),
        "latest_successes": len(observations),
        "latest_errors": latest["errors"],
        "latest_mean_score": round(sum(scores) / len(scores), 2) if scores else None,
        "latest_findings": [
            {"dataset_id": item["dataset_id"], "title": item["title"],
             "findings": item["assessment"]["findings"]}
            for item in observations if item["assessment"]["findings"]
        ],
        "datasets": datasets,
    }
