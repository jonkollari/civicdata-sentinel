import pytest

from civicdata_sentinel.history import SnapshotStore
from civicdata_sentinel.models import DatasetMetadata
from civicdata_sentinel.reporting import summarize


def test_historical_summary(tmp_path):
    path = tmp_path / "history.sqlite"
    store = SnapshotStore(path)
    for title in ("First", "First", "Second"):
        store.record(DatasetMetadata("a", title, "p"))
    report = summarize(path, {"observations": [], "errors": []})
    assert report["total_observations"] == 3
    assert report["datasets"][0]["changed_transitions"] == 1
    assert report["datasets"][0]["comparable_transitions"] == 2
    assert report["latest_mean_score"] is None


def test_latest_scores(tmp_path):
    path = tmp_path / "history.sqlite"
    SnapshotStore(path)
    observations = [
        {"dataset_id": "a", "title": "A", "assessment": {"score": 80, "findings": ["Old"]}},
        {"dataset_id": "b", "title": "B", "assessment": {"score": 90, "findings": []}},
    ]
    report = summarize(path, {"observations": observations, "errors": []})
    assert report["latest_mean_score"] == 85
    assert len(report["latest_findings"]) == 1


def test_missing_database(tmp_path):
    with pytest.raises(ValueError):
        summarize(tmp_path / "missing.sqlite", {"observations": [], "errors": []})
