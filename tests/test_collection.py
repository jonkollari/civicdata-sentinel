from unittest.mock import Mock

import pytest

from civicdata_sentinel.collection import collect
from civicdata_sentinel.history import SnapshotStore
from civicdata_sentinel.models import DatasetMetadata
from civicdata_sentinel.providers import ProviderError


def test_collection_retains_successes(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    provider = Mock()
    provider.get_dataset.side_effect = [
        DatasetMetadata("a", "First", "p"),
        ProviderError("unavailable"),
    ]
    report = collect(store, ["a", "b", "a"], provider=provider)
    assert len(report["observations"]) == 1
    assert report["observations"][0]["changed"] is None
    assert report["errors"][0]["identifier"] == "b"
    assert provider.get_dataset.call_count == 2
    assert store.latest("p", "a") is not None


def test_collection_detects_change(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    provider = Mock()
    provider.get_dataset.side_effect = [
        DatasetMetadata("a", "First", "p"),
        DatasetMetadata("a", "Second", "p"),
    ]
    collect(store, ["a"], provider=provider)
    report = collect(store, ["a"], provider=provider)
    assert report["observations"][0]["changed"] is True
    assert len(store.history("p", "a")) == 2


def test_invalid_watchlist(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    for identifiers in ([], [" "], ["a"] * 51):
        with pytest.raises(ValueError):
            collect(store, identifiers)


def test_optional_verification(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    provider = Mock()
    provider.get_dataset.return_value = DatasetMetadata("a", "First", "p")
    report = collect(store, ["a"], provider=provider, verify=True)
    item = report["observations"][0]
    assert item["assessment"]["method"] == "metadata-v1"
    assert item["verification"]["resource_summary"]["total"] == 0


def test_verification_history_persists(tmp_path):
    path = tmp_path / "history.sqlite"
    provider = Mock()
    provider.get_dataset.return_value = DatasetMetadata("a", "First", "p")
    collect(SnapshotStore(path), ["a"], provider=provider, verify=True)
    collect(SnapshotStore(path), ["a"], provider=provider)
    assert len(SnapshotStore(path).verification_history("p", "a")) == 1
