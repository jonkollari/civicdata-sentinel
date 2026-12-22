import hashlib
import json
from datetime import datetime, timezone

import pytest

from civicdata_sentinel.audit import create_audit_record, verify_audit_record
from civicdata_sentinel.cli import main
from civicdata_sentinel.fingerprint import digest_bytes, digest_file, digest_json
from civicdata_sentinel.integrity import IntegrityWeights, assess_metadata
from civicdata_sentinel.models import DatasetMetadata, ResourceMetadata
from civicdata_sentinel.providers import (
    CKANProvider,
    FederalCanadaProvider,
    ProviderError,
)

NOW = datetime(2026, 12, 22, tzinfo=timezone.utc)


def example(**overrides):
    data = {"identifier": "abc", "title": "Data", "provider": "test", "description": "Useful data", "publisher": "Agency", "license_id": "ca-ogl-lgo", "modified": "2026-12-20T00:00:00Z", "resources": (ResourceMetadata("r", "CSV", "https://example.org/data.csv", "CSV"),)}
    data.update(overrides)
    return DatasetMetadata(**data)


def test_sha256_bytes_and_file(tmp_path):
    payload = b"hello world"
    path = tmp_path / "test.bin"
    path.write_bytes(payload)
    assert digest_bytes(payload) == hashlib.sha256(payload).hexdigest()
    assert digest_file(path, chunk_size=2) == hashlib.sha256(payload).hexdigest()
    with pytest.raises(ValueError):
        digest_file(path, chunk_size=0)


def test_canonical_json_order():
    assert digest_json({"b": 2, "a": 1}) == digest_json({"a": 1, "b": 2})


def test_metadata_quality():
    result = assess_metadata(example(), now=NOW)
    assert 99 < result.score <= 100
    assert not result.findings


def test_metadata_missing_and_future():
    result = assess_metadata(example(description=None, resources=(), modified="2027-01-01"), now=NOW)
    assert result.score < 50
    assert any("future" in f for f in result.findings)
    assert any("resources" in f for f in result.findings)


def test_custom_weights():
    with pytest.raises(ValueError):
        IntegrityWeights(0.5, 0.5, 0.5)
    assert assess_metadata(example(), now=NOW, weights=IntegrityWeights(1, 0, 0)).score == 100


def test_audit_tampering():
    record = create_audit_record(example(), now=NOW)
    assert verify_audit_record(record)
    tampered = record.to_dict()
    tampered["metadata"]["title"] = "Changed"
    assert not verify_audit_record(tampered)
    tampered2 = record.to_dict()
    tampered2["recorded_at"] = "2020-01-01"
    assert not verify_audit_record(tampered2)


def test_ckan_normalization(monkeypatch):
    provider = CKANProvider("https://example.org", name="example")
    sample = {"id": "a", "name": "my-data", "title": "My data", "metadata_modified": "2026-12-22T12:00:00Z", "organization": {"title": "Publisher"}, "resources": [{"id": "r1", "name": "CSV", "url": "https://example.org/file", "format": "CSV"}]}
    monkeypatch.setattr(provider, "_action", lambda action, **kwargs: sample if action == "package_show" else {"results": [sample]})
    assert provider.get_dataset("a").publisher == "Publisher"
    assert provider.search("my-data")[0].resources[0].format == "CSV"
    assert provider.get_dataset("a").source_url == "https://example.org/dataset/my-data"


def test_bad_ckan_results(monkeypatch):
    provider = CKANProvider("https://example.org")
    monkeypatch.setattr(provider, "_action", lambda *args, **kwargs: None)
    with pytest.raises(ProviderError):
        provider.get_dataset("a")
    with pytest.raises(ProviderError):
        provider.search("query")
    with pytest.raises(ValueError):
        provider.search("query", limit=101)
    with pytest.raises(ValueError):
        CKANProvider("http://example.org")


def test_federal_endpoint():
    assert FederalCanadaProvider().base_url == "https://open.canada.ca/data/en"


def test_cli_hash(tmp_path, capsys):
    source = tmp_path / "hello.txt"
    source.write_text("hello")
    assert main(["hash", str(source)]) == 0
    assert json.loads(capsys.readouterr().out)["sha256"] == hashlib.sha256(b"hello").hexdigest()


def test_cli_bad_path(capsys):
    assert main(["hash", "/a/file/that/does/not/exist"]) == 1
    assert "civicdata:" in capsys.readouterr().err
