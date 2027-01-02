import json
from unittest.mock import patch

from civicdata_sentinel.cli import main
from civicdata_sentinel.models import DatasetMetadata, ResourceMetadata
from civicdata_sentinel.monitor import assess_resources
from civicdata_sentinel.resources import ResourceCheck


def test_verified_accessibility():
    dataset = DatasetMetadata("d", "Title", "p", resources=(
        ResourceMetadata("a", "A", "https://example.org/a"),
        ResourceMetadata("b", "B", "https://example.org/b"),
    ))
    with patch("civicdata_sentinel.monitor.verify_resource", side_effect=[
        ResourceCheck("a", dataset.resources[0].url, 200, True, 10),
        ResourceCheck("b", dataset.resources[1].url, 404, False, 20),
    ]):
        report = assess_resources(dataset)
    assert report["method"] == "verified-v2"
    assert report["components"]["accessibility"] == 0.5
    assert len(report["resources"]) == 2


def test_empty_resources():
    report = assess_resources(DatasetMetadata("d", "Title", "p"))
    assert report["components"]["accessibility"] == 0
    assert report["resources"] == []


def test_snapshot_and_offline_history(tmp_path, capsys):
    db = str(tmp_path / "history.sqlite")
    with patch("civicdata_sentinel.cli.FederalCanadaProvider") as provider:
        provider.return_value.get_dataset.side_effect = [
            DatasetMetadata("d", "Old", "p"),
            DatasetMetadata("d", "New", "p"),
        ]
        assert main(["snapshot", "d", "--db", db]) == 0
        assert json.loads(capsys.readouterr().out)["changes"] is None
        assert main(["snapshot", "d", "--db", db]) == 0
        report = json.loads(capsys.readouterr().out)
        assert report["changes"]["metadata_changes"][0]["after"] == "New"
        assert main(["history", "d", "--provider", "p", "--db", db]) == 0
        assert len(json.loads(capsys.readouterr().out)) == 2
        assert provider.call_count == 2


def test_resource_summary_distinguishes_failure_types():
    resources = tuple(ResourceMetadata(str(i), "Data", "https://example.org/data") for i in range(4))
    dataset = DatasetMetadata("d", "Title", "p", resources=resources)
    checks = [ResourceCheck(r.identifier, r.url, status, status == 200, 10)
              for r, status in zip(resources, (200, 404, None, 302))]
    with patch("civicdata_sentinel.monitor.verify_resource", side_effect=checks):
        report = assess_resources(dataset)
    assert report["resource_summary"] == {
        "total": 4, "available": 1, "http_errors": 1,
        "no_http_response": 1, "other_failures": 1,
    }
    assert report["components"]["accessibility"] == 0.25


def test_bounded_verification():
    dataset = DatasetMetadata("d", "Title", "p", resources=(
        ResourceMetadata("a", "A", "https://example.org/a"),
        ResourceMetadata("b", "B", "https://example.org/b"),
    ))
    with patch("civicdata_sentinel.monitor.verify_resource", return_value=ResourceCheck(
        "a", dataset.resources[0].url, 200, True, 10,
    )) as probe:
        report = assess_resources(dataset, max_resources=1, timeout=3)
    probe.assert_called_once_with(dataset.resources[0], timeout=3)
    assert report["skipped_resources"] == 1
    assert report["listed_resources"] == 2
    assert report["resource_summary"]["total"] == 1
