"""Collect observations for an explicit, bounded dataset watchlist."""

from dataclasses import asdict

from .changes import compare_snapshots
from .history import SnapshotStore
from .integrity import assess_metadata
from .monitor import assess_resources
from .providers import FederalCanadaProvider, ProviderError


def collect(store: SnapshotStore, identifiers: list[str], *, provider=None, verify: bool = False,
            max_resources: int | None = None, timeout: float = 10) -> dict:
    """Collect metadata independently for each target; retain partial successes."""
    if not identifiers or len(identifiers) > 50:
        raise ValueError("Watchlist must contain between 1 and 50 identifiers")
    if any(not identifier.strip() for identifier in identifiers):
        raise ValueError("Watchlist identifiers must not be empty")
    provider = provider if provider is not None else FederalCanadaProvider()
    observations = []
    errors = []
    seen = set()
    for identifier in dict.fromkeys(identifiers):
        try:
            dataset = provider.get_dataset(identifier)
            if dataset.identifier in seen:
                continue
            previous = store.latest(dataset.provider, dataset.identifier)
            current = store.record(dataset)
            seen.add(dataset.identifier)
            changes = compare_snapshots(previous, current) if previous else None
            verification = assess_resources(dataset, max_resources=max_resources, timeout=timeout) if verify else None
            if verification is not None:
                store.record_verification(current.sequence, verification)
            observations.append({
                "dataset_id": dataset.identifier,
                "title": dataset.title,
                "provider": dataset.provider,
                "observed_at": current.observed_at,
                "sha256": current.sha256,
                "sequence": current.sequence,
                "assessment": assess_metadata(dataset).to_dict(),
                **({"verification": verification} if verification is not None else {}),
                "changed": changes.changed if changes else None,
                "changes": asdict(changes) if changes else None,
            })
        except (ProviderError, ValueError) as exc:
            errors.append({"identifier": identifier, "error": str(exc)})
    return {"observations": observations, "errors": errors}
