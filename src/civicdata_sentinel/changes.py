"""Explain changes between observations of the same dataset."""

from dataclasses import dataclass
from typing import Any

from .history import Snapshot


@dataclass(frozen=True)
class FieldChange:
    field: str
    before: Any
    after: Any


@dataclass(frozen=True)
class ResourceChange:
    identifier: str
    fields: tuple[FieldChange, ...]


@dataclass(frozen=True)
class ChangeReport:
    provider: str
    dataset_id: str
    before_sequence: int
    after_sequence: int
    metadata_changes: tuple[FieldChange, ...]
    added_resources: tuple[str, ...]
    removed_resources: tuple[str, ...]
    modified_resources: tuple[ResourceChange, ...]

    @property
    def changed(self) -> bool:
        return bool(self.metadata_changes or self.added_resources
                    or self.removed_resources or self.modified_resources)


def _fields(before: dict, after: dict, exclude: tuple[str, ...] = ()) -> tuple[FieldChange, ...]:
    return tuple(
        FieldChange(key, before.get(key), after.get(key))
        for key in sorted(before.keys() | after.keys())
        if key not in exclude and (before.get(key) != after.get(key)
                                   or (key in before) != (key in after))
    )


def _resources(metadata: dict) -> dict:
    result = {}
    for resource in metadata.get("resources", []):
        identifier = resource["identifier"]
        if not identifier or identifier in result:
            raise ValueError("Resource identifiers must be nonempty and unique")
        result[identifier] = resource
    return result


def compare_snapshots(before: Snapshot, after: Snapshot) -> ChangeReport:
    """Compare normalized metadata, ignoring resource ordering, not content bytes."""
    if (before.provider, before.dataset_id) != (after.provider, after.dataset_id):
        raise ValueError("Snapshots must belong to the same dataset")
    old = _resources(before.metadata)
    new = _resources(after.metadata)
    modified = []
    for identifier in sorted(old.keys() & new.keys()):
        fields = _fields(old[identifier], new[identifier])
        if fields:
            modified.append(ResourceChange(identifier, fields))
    return ChangeReport(
        before.provider, before.dataset_id, before.sequence, after.sequence,
        _fields(before.metadata, after.metadata, ("resources",)),
        tuple(sorted(new.keys() - old.keys())),
        tuple(sorted(old.keys() - new.keys())),
        tuple(modified),
    )
