"""Transparent, metadata-only quality signals; not a certification."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from .models import DatasetMetadata


@dataclass(frozen=True)
class IntegrityWeights:
    completeness: float = 0.4
    accessibility: float = 0.3
    freshness: float = 0.3

    def __post_init__(self):
        weights = (self.completeness, self.accessibility, self.freshness)
        if any(w < 0 or w > 1 for w in weights) or abs(sum(weights) - 1) > 1e-9:
            raise ValueError("weights must be in [0,1] and sum to 1")


@dataclass(frozen=True)
class IntegrityResult:
    score: float
    components: dict[str, float]
    findings: tuple[str, ...]
    measured_at: str
    method: str = "metadata-v1"

    def to_dict(self) -> dict:
        return asdict(self)


def _date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def assess_metadata(dataset: DatasetMetadata, *, now: datetime | None = None, max_age_days: int = 365, weights: IntegrityWeights | None = None) -> IntegrityResult:
    if max_age_days <= 0:
        raise ValueError("max_age_days must be positive")
    weights = weights or IntegrityWeights()
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    now = now.astimezone(timezone.utc)
    required = [dataset.identifier, dataset.title, dataset.description, dataset.publisher, dataset.license_id, dataset.modified]
    completeness = sum(bool(str(v).strip()) for v in required if v is not None) / len(required)
    completeness = round(completeness, 4)
    usable = sum(r.url.startswith("https://") or r.url.startswith("http://") for r in dataset.resources)
    accessibility = round(usable / len(dataset.resources), 4) if dataset.resources else 0.0
    modified = _date(dataset.modified)
    age_days = (now - modified).total_seconds() / 86400 if modified else None
    freshness = (max(0.0, 1.0 - max(age_days, 0) / max_age_days) if age_days is not None and age_days >= 0 else 0.0)
    freshness = round(freshness, 4)
    findings = []
    if completeness < 1:
        findings.append("Some standard catalogue metadata fields are missing")
    if not dataset.resources:
        findings.append("Catalogue entry has no listed resources")
    elif accessibility < 1:
        findings.append("Some resource URLs are missing or not HTTP(S)")
    if modified is None:
        findings.append("Missing or unparseable metadata modification date")
    elif age_days is not None and age_days < 0:
        findings.append("Metadata modification date is in the future")
    elif age_days is not None and age_days > max_age_days:
        findings.append("Metadata modification date exceeds freshness threshold")
    components = {"completeness": completeness, "accessibility": accessibility, "freshness": freshness}
    score = round(100 * sum(components[key] * getattr(weights, key) for key in components), 2)
    return IntegrityResult(score=score, components=components, findings=tuple(findings), measured_at=now.isoformat())
