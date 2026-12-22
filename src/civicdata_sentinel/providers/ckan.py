"""CKAN Action API v3 catalogue adapter, including Canada's federal portal."""

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..models import DatasetMetadata, ResourceMetadata
from .base import DatasetProvider


class ProviderError(RuntimeError):
    """Remote catalogue request or response failed."""


class CKANProvider(DatasetProvider):
    def __init__(self, base_url: str, *, name: str = "ckan", timeout: float = 15):
        if not base_url.startswith("https://"):
            raise ValueError("CKAN provider must use an HTTPS endpoint")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.base_url = base_url.rstrip("/")
        self.name = name
        self.timeout = timeout

    def _action(self, name: str, **params: Any) -> Any:
        url = f"{self.base_url}/api/3/action/{name}"
        if params:
            url += "?" + urlencode(params)
        request = Request(url, headers={"Accept": "application/json", "User-Agent": "civicdata-sentinel/0.1 (+https://github.com/jonkollari/civicdata-sentinel)"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.load(response)
        except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
            raise ProviderError(f"Unable to query {self.name} catalogue: {exc}") from exc
        if not isinstance(payload, dict) or payload.get("success") is not True:
            raise ProviderError(f"{self.name} returned an unsuccessful CKAN response")
        return payload.get("result")

    def _normalize(self, item: dict[str, Any]) -> DatasetMetadata:
        resources = tuple(
            ResourceMetadata(
                identifier=str(r.get("id") or ""),
                name=str(r.get("name") or ""),
                url=str(r.get("url") or ""),
                format=r.get("format") or None,
                modified=r.get("last_modified") or r.get("metadata_modified") or None,
                raw=r,
            )
            for r in (item.get("resources") or []) if isinstance(r, dict)
        )
        org = item.get("organization") or {}
        return DatasetMetadata(
            identifier=str(item.get("id") or item.get("name") or ""),
            title=str(item.get("title") or item.get("name") or ""),
            provider=self.name,
            description=item.get("notes") or None,
            publisher=(org.get("title") or org.get("name")) if isinstance(org, dict) else None,
            license_id=item.get("license_id") or None,
            modified=item.get("metadata_modified") or None,
            resources=resources,
            source_url=f"{self.base_url}/dataset/{item.get('name')}" if item.get("name") else None,
            raw=item,
        )

    def get_dataset(self, identifier: str) -> DatasetMetadata:
        if not identifier:
            raise ValueError("dataset identifier must not be empty")
        result = self._action("package_show", id=identifier)
        if not isinstance(result, dict):
            raise ProviderError("CKAN package_show returned an invalid dataset")
        return self._normalize(result)

    def search(self, query: str, *, limit: int = 10) -> list[DatasetMetadata]:
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")
        result = self._action("package_search", q=query, rows=limit)
        if not isinstance(result, dict) or not isinstance(result.get("results"), list):
            raise ProviderError("CKAN package_search returned invalid results")
        return [self._normalize(item) for item in result["results"] if isinstance(item, dict)]


class FederalCanadaProvider(CKANProvider):
    """Federal Government of Canada CKAN open-data catalogue."""

    def __init__(self, *, timeout: float = 15):
        super().__init__("https://open.canada.ca/data/en", name="canada-federal", timeout=timeout)
