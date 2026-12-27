"""Discover candidate monitoring targets from the federal catalogue."""

from .providers import FederalCanadaProvider, ProviderError

TOPICS = {
    "housing": "housing starts",
    "population": "population estimates",
    "transportation": "transportation infrastructure",
    "climate": "climate normals",
    "economy": "gross domestic product",
    "infrastructure": "public infrastructure",
    "environment": "air quality",
    "geospatial": "topographic data",
    "water": "hydrometric data",
    "labour": "labour force survey",
}


def discover(*, provider=None, per_topic: int = 2) -> dict:
    """Return catalogue candidates, not an automatically approved watchlist."""
    if not 1 <= per_topic <= 5:
        raise ValueError("per_topic must be between 1 and 5")
    provider = provider if provider is not None else FederalCanadaProvider()
    candidates = []
    errors = []
    seen = set()
    for topic, query in TOPICS.items():
        try:
            results = provider.search(query, limit=20)
            selected = 0
            for dataset in results:
                if not dataset.identifier or not dataset.title or not dataset.resources:
                    continue
                if dataset.identifier in seen:
                    continue
                seen.add(dataset.identifier)
                candidates.append({
                    "topic": topic,
                    "query": query,
                    "identifier": dataset.identifier,
                    "title": dataset.title,
                    "publisher": dataset.publisher,
                    "source_url": dataset.source_url,
                    "resource_count": len(dataset.resources),
                })
                selected += 1
                if selected == per_topic:
                    break
            if selected == 0:
                errors.append({"topic": topic, "error": "No eligible unique candidates"})
        except ProviderError as exc:
            errors.append({"topic": topic, "error": str(exc)})
    return {"candidates": candidates, "errors": errors}
