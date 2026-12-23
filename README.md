# CivicData Sentinel

[![CI](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/ci.yml)

**Canadian public data discovery, integrity signals, and reproducible audit records.**

CivicData Sentinel is an open-source Python toolkit for inspecting government open-data catalogue metadata, assessing documented quality signals and generating tamper-evident provenance records. Created and maintained by **[Jon Kollari](https://github.com/jonkollari)**.

> **Status:** Early development (v0.1.0). Metadata scoring is a heuristic, not an assessment of a dataset's factual correctness or legal compliance. The default metadata score checks URL syntax; the separate verified score probes live resource availability. Cryptographic hashes detect changes when compared against a trusted copy; they do not independently prove who produced a record.

## Quick start

Requires Python 3.10 or later:

```bash
git clone https://github.com/jonkollari/civicdata-sentinel.git
cd civicdata-sentinel
python -m pip install -e .
civicdata search "housing" --limit 3
civicdata inspect <dataset-id-or-slug>
civicdata assess <dataset-id-or-slug>
civicdata audit <dataset-id-or-slug> > audit.json
civicdata hash data.csv
civicdata verify <dataset-id-or-slug>
civicdata snapshot <dataset-id-or-slug> --db history.sqlite
civicdata history <dataset-id-or-slug> --provider canada-federal --db history.sqlite
```

`search`, `inspect`, `assess` and `audit` query Canada's federal CKAN catalogue and require internet access. `verify` and `snapshot` also require internet access. `hash` and `history` operate offline. Use `python -m civicdata_sentinel` as an alternative to the `civicdata` command.

## Python API

```python
from civicdata_sentinel.providers import FederalCanadaProvider
from civicdata_sentinel.integrity import assess_metadata
from civicdata_sentinel.audit import create_audit_record, verify_audit_record

provider = FederalCanadaProvider()
datasets = provider.search("housing", limit=3)
if datasets:
    dataset = provider.get_dataset(datasets[0].identifier)
    assessment = assess_metadata(dataset)
    record = create_audit_record(dataset)
    print(dataset.title, assessment.score, verify_audit_record(record))
```

## Design

| Component | Implementation |
| --- | --- |
| Provider interface | `DatasetProvider` abstract contract for catalogue integrations |
| Federal integration | CKAN Action API v3 against `open.canada.ca/data/en` |
| Metadata model | Normalized dataset and resource dataclasses with original raw fields accessible to Python callers |
| Integrity metrics | Explicit completeness (40%), resource URL syntax (30%) and metadata age (30%) weighting |
| Fingerprinting | SHA-256 for bytes, local files and deterministic JSON |
| Audit | Dated records with separate metadata and whole-record SHA-256 digests |
| Verified scoring | HTTP availability, status, elapsed time and content type; same weights as metadata scoring |
| History | SQLite observations with SHA-256 fingerprints and metadata/resource differences |
| CLI | Search, inspect, assess, audit, hash, verify, snapshot and history |
| Quality gates | Pytest, Ruff and GitHub Actions across three Python versions |

Scores range from 0 to 100. The freshness threshold defaults to 365 days: an old metadata timestamp does not necessarily mean the dataset is inaccurate. The provider uses Python's standard library, with no paid service dependencies.

## Monitoring limitations

Resource probes use HEAD with a ranged GET fallback, do not read dataset bodies, and measure reachability at observation time only. Use trusted catalogue URLs; the probe is not designed as an SSRF-safe public service. Snapshot comparisons detect normalized metadata changes, not changes in downloadable file contents. SQLite files are local and must be retained to accumulate history.

## Roadmap

- Provincial and municipal adapters with provider-specific normalization.
- Rate limiting, content-type mismatch signals and file-content/schema change detection.
- Continuous historical monitoring and public reports.
- Accessible public documentation and a GitHub Pages demonstration.
- Reproducibility documentation, security hardening and public package release.

## Development

```bash
python -m pip install -e '.[dev]'
ruff check .
pytest -q
```

Unit tests mock catalogue responses. Successful unit tests **do not guarantee** the federal endpoint is currently reachable. A separate [Federal API smoke workflow](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/live.yml) checks real catalogue search, retrieval and audit verification. Its result is independent of unit-test CI. Run locally with `python scripts/live_smoke.py` after installation.

## Licence and maintainer

MIT © Jon Kollari. See [LICENSE](LICENSE). Project by **[Jon Kollari](https://github.com/jonkollari)**. Contributions and substantive bug reports are welcome via [GitHub Issues](https://github.com/jonkollari/civicdata-sentinel/issues).
