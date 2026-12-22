"""Portable tamper-evident audit records for normalized metadata."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

from .fingerprint import digest_json
from .models import DatasetMetadata


@dataclass(frozen=True)
class AuditRecord:
    dataset_id: str
    provider: str
    recorded_at: str
    metadata_sha256: str
    metadata: dict[str, Any]
    record_sha256: str

    def to_dict(self) -> dict:
        return asdict(self)


def create_audit_record(dataset: DatasetMetadata, *, now: datetime | None = None) -> AuditRecord:
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    metadata = dataset.to_dict()
    body = {"dataset_id": dataset.identifier, "provider": dataset.provider, "recorded_at": now.astimezone(timezone.utc).isoformat(), "metadata_sha256": digest_json(metadata), "metadata": metadata}
    return AuditRecord(**body, record_sha256=digest_json(body))


def verify_audit_record(record: AuditRecord | dict[str, Any]) -> bool:
    payload = record.to_dict() if isinstance(record, AuditRecord) else dict(record)
    recorded_digest = payload.pop("record_sha256", None)
    try:
        return recorded_digest == digest_json(payload) and payload["metadata_sha256"] == digest_json(payload["metadata"])
    except (TypeError, KeyError, ValueError):
        return False
