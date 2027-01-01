"""Persistent, provider-scoped metadata observation history."""

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .fingerprint import digest_json
from .models import DatasetMetadata


@dataclass(frozen=True)
class Snapshot:
    sequence: int
    provider: str
    dataset_id: str
    observed_at: str
    sha256: str
    metadata: dict[str, Any]


class SnapshotStore:
    """Store observations in a local SQLite file, including unchanged observations."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        with closing(self._connect()) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS snapshots (
                    sequence INTEGER PRIMARY KEY,
                    provider TEXT NOT NULL,
                    dataset_id TEXT NOT NULL,
                    observed_at TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    metadata TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS snapshot_lookup
                ON snapshots(provider, dataset_id, sequence)
            """)

        with closing(self._connect()) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS resource_verifications (
                    sequence INTEGER PRIMARY KEY REFERENCES snapshots(sequence),
                    payload TEXT NOT NULL
                )
            """)

    def record_verification(self, sequence: int, verification: dict) -> None:
        with closing(self._connect()) as db, db:
            db.execute("INSERT INTO resource_verifications(sequence,payload) VALUES(?,?)",
                       (sequence, json.dumps(verification, sort_keys=True)))

    def verification_history(self, provider: str, dataset_id: str) -> list[dict]:
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT v.payload FROM resource_verifications v JOIN snapshots s "
                "ON v.sequence=s.sequence WHERE s.provider=? AND s.dataset_id=? "
                "ORDER BY s.sequence DESC", (provider, dataset_id),
            ).fetchall()
        return [json.loads(row[0]) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=10)

    def record(self, dataset: DatasetMetadata, *, now: datetime | None = None) -> Snapshot:
        now = now if now is not None else datetime.now(timezone.utc)
        if now.utcoffset() is None:
            raise ValueError("Observation time must be timezone-aware")
        observed = now.astimezone(timezone.utc).isoformat()
        metadata = dataset.to_dict()
        fingerprint = digest_json(metadata)
        payload = json.dumps(metadata, ensure_ascii=False, sort_keys=True)
        with closing(self._connect()) as db, db:
            cursor = db.execute(
                "INSERT INTO snapshots(provider,dataset_id,observed_at,sha256,metadata) VALUES(?,?,?,?,?)",
                (dataset.provider, dataset.identifier, observed, fingerprint, payload),
            )
            sequence = cursor.lastrowid
        if sequence is None:
            raise RuntimeError("Snapshot insert did not return an identifier")
        return Snapshot(sequence, dataset.provider, dataset.identifier, observed, fingerprint, json.loads(payload))

    def history(self, provider: str, dataset_id: str, *, limit: int = 100) -> list[Snapshot]:
        if limit < 1:
            raise ValueError("Limit must be positive")
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT sequence,provider,dataset_id,observed_at,sha256,metadata "
                "FROM snapshots WHERE provider=? AND dataset_id=? ORDER BY sequence DESC LIMIT ?",
                (provider, dataset_id, limit),
            ).fetchall()
        return [Snapshot(*row[:-1], json.loads(row[-1])) for row in rows]

    def latest(self, provider: str, dataset_id: str) -> Snapshot | None:
        records = self.history(provider, dataset_id, limit=1)
        return records[0] if records else None
