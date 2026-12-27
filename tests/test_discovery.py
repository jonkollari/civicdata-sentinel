from unittest.mock import Mock

import pytest

from civicdata_sentinel.discovery import TOPICS, discover
from civicdata_sentinel.models import DatasetMetadata, ResourceMetadata
from civicdata_sentinel.providers import ProviderError


def test_discovery_filters_and_deduplicates():
    provider = Mock()
    resource = ResourceMetadata("r", "Resource", "https://example.org/data")
    valid = DatasetMetadata("a", "Dataset", "p", resources=(resource,))
    provider.search.return_value = [DatasetMetadata("b", "Empty", "p"), valid, valid]
    report = discover(provider=provider)
    assert len(report["candidates"]) == 1
    assert report["candidates"][0]["identifier"] == "a"
    assert len(report["errors"]) == len(TOPICS) - 1


def test_discovery_handles_provider_errors():
    provider = Mock()
    provider.search.side_effect = ProviderError("unavailable")
    report = discover(provider=provider)
    assert not report["candidates"]
    assert len(report["errors"]) == len(TOPICS)


def test_discovery_validates_limit():
    with pytest.raises(ValueError):
        discover(per_topic=0)


def test_discovery_queries_expanded_subjects():
    provider = Mock()
    provider.search.return_value = []
    discover(provider=provider)
    queries = {call.args[0] for call in provider.search.call_args_list}
    assert {"air quality", "topographic data", "hydrometric data", "labour force survey"} <= queries
    assert provider.search.call_count == len(TOPICS)
