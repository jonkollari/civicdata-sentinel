"""Normalized, provider-neutral metadata models."""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class ResourceMetadata:
    identifier: str
    name: str
    url: str
    format: str | None = None
    modified: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DatasetMetadata:
    identifier: str
    title: str
    provider: str
    description: str | None = None
    publisher: str | None = None
    license_id: str | None = None
    modified: str | None = None
    resources: tuple[ResourceMetadata, ...] = ()
    source_url: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    def to_dict(self, *, include_raw: bool = False) -> dict[str, Any]:
        result = asdict(self)
        if not include_raw:
            result.pop("raw", None)
            for resource in result["resources"]:
                resource.pop("raw", None)
        return result
