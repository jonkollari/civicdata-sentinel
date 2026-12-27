"""Bounded HTTP resource availability checks without downloading datasets."""

from dataclasses import dataclass
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from .models import ResourceMetadata


@dataclass(frozen=True)
class ResourceCheck:
    identifier: str
    url: str
    status: int | None
    available: bool
    elapsed_ms: int
    content_type: str | None = None
    error: str | None = None


def verify_resource(resource: ResourceMetadata, *, timeout: float = 10) -> ResourceCheck:
    """Probe a trusted public resource with HEAD, falling back to a ranged GET.

    Only use with trusted catalogue URLs; not an SSRF-safe public service.
    Availability does not establish content correctness.
    """
    start = monotonic()
    status = None
    content_type = None
    error = None
    try:
        parsed = urlsplit(resource.url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("Expected an HTTP(S) resource URL")
        for method in ("HEAD", "GET"):
            status = None
            headers = {"User-Agent": "CivicData-Sentinel/0.1"}
            if method == "GET":
                headers["Range"] = "bytes=0-0"
            try:
                with urlopen(Request(resource.url, headers=headers, method=method), timeout=timeout) as response:
                    status = response.status
                    content_type = response.headers.get("Content-Type")
                break
            except HTTPError as exc:
                status = exc.code
                exc.close()
                if method == "HEAD" and status in (403, 405, 501):
                    continue
                error = f"HTTP {status}"
                break
    except (URLError, OSError, ValueError) as exc:
        error = str(exc)
    return ResourceCheck(
        resource.identifier, resource.url, status,
        error is None and status is not None and 200 <= status < 300,
        round((monotonic() - start) * 1000), content_type, error,
    )
