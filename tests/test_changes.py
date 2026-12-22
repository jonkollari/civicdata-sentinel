import pytest

from civicdata_sentinel.changes import compare_snapshots
from civicdata_sentinel.history import SnapshotStore
from civicdata_sentinel.models import DatasetMetadata, ResourceMetadata


def test_resource_and_license_changes(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    old = store.record(DatasetMetadata("d", "Old", "p", license_id="old", resources=(
        ResourceMetadata("a", "A", "https://example.org/a"),
        ResourceMetadata("b", "B", "https://example.org/b"),
    )))
    new = store.record(DatasetMetadata("d", "New", "p", license_id="new", resources=(
        ResourceMetadata("a", "A", "https://example.org/updated"),
        ResourceMetadata("c", "C", "https://example.org/c"),
    )))
    report = compare_snapshots(old, new)
    assert report.changed
    assert report.added_resources == ("c",)
    assert report.removed_resources == ("b",)
    assert report.modified_resources[0].identifier == "a"
    assert report.modified_resources[0].fields[0].field == "url"
    assert {change.field for change in report.metadata_changes} == {"title", "license_id"}


def test_reordering_is_not_a_change(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    resources = (ResourceMetadata("a", "A", "https://example.org/a"),
                 ResourceMetadata("b", "B", "https://example.org/b"))
    old = store.record(DatasetMetadata("d", "Title", "p", resources=resources))
    new = store.record(DatasetMetadata("d", "Title", "p", resources=resources[::-1]))
    assert not compare_snapshots(old, new).changed
    assert not compare_snapshots(old, old).changed


def test_cross_dataset_comparison_rejected(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    old = store.record(DatasetMetadata("d", "Title", "p"))
    new = store.record(DatasetMetadata("d", "Title", "other"))
    with pytest.raises(ValueError):
        compare_snapshots(old, new)


def test_duplicate_resource_ids_rejected(tmp_path):
    store = SnapshotStore(tmp_path / "history.sqlite")
    resource = ResourceMetadata("a", "A", "https://example.org/a")
    snapshot = store.record(DatasetMetadata("d", "Title", "p", resources=(resource, resource)))
    with pytest.raises(ValueError):
        compare_snapshots(snapshot, snapshot)
