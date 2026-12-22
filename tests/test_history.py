from datetime import datetime, timezone

import pytest

from civicdata_sentinel.history import SnapshotStore
from civicdata_sentinel.models import DatasetMetadata, ResourceMetadata


def test_persistence(tmp_path):
    path = tmp_path / "history.sqlite"
    dataset = DatasetMetadata("abc", "Title", "federal", resources=(
        ResourceMetadata("r", "CSV", "https://example.org/data.csv"),
    ))
    first = SnapshotStore(path).record(dataset)
    second = SnapshotStore(path).record(dataset)
    history = SnapshotStore(path).history("federal", "abc")
    assert history == [second, first]
    assert first.sha256 == second.sha256
    assert second.sequence > first.sequence
    assert history[0].metadata["resources"][0]["identifier"] == "r"


def test_provider_isolation_and_changes(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    first = store.record(DatasetMetadata("abc", "Old", "a"))
    second = store.record(DatasetMetadata("abc", "New", "a"))
    other = store.record(DatasetMetadata("abc", "Other", "b"))
    assert first.sha256 != second.sha256
    assert store.latest("a", "abc") == second
    assert store.latest("b", "abc") == other
    assert store.latest("missing", "abc") is None
    assert store.history("a", "abc", limit=1) == [second]


def test_timestamp_and_validation(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    dataset = DatasetMetadata("abc", "Title", "a")
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert store.record(dataset, now=now).observed_at == now.isoformat()
    with pytest.raises(ValueError):
        store.record(dataset, now=now.replace(tzinfo=None))
    with pytest.raises(ValueError):
        store.history("a", "abc", limit=0)
