"""Explicit network integration check; intentionally outside offline pytest."""

import json

from civicdata_sentinel.audit import create_audit_record, verify_audit_record
from civicdata_sentinel.integrity import assess_metadata
from civicdata_sentinel.providers import FederalCanadaProvider


def main() -> None:
    provider = FederalCanadaProvider(timeout=30)
    results = provider.search("housing", limit=3)
    if not results or not results[0].identifier:
        raise RuntimeError("Federal catalogue returned no identifiable housing datasets")
    dataset = provider.get_dataset(results[0].identifier)
    if dataset.identifier != results[0].identifier or not dataset.title:
        raise RuntimeError("Federal dataset retrieval returned inconsistent metadata")
    score = assess_metadata(dataset)
    record = create_audit_record(dataset)
    if not 0 <= score.score <= 100 or not verify_audit_record(record):
        raise RuntimeError("Integrity scoring or audit verification failed")
    print(json.dumps({
        "provider": dataset.provider,
        "dataset_id": dataset.identifier,
        "title": dataset.title,
        "resources": len(dataset.resources),
        "score": score.score,
        "audit_verified": True,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
