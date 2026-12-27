# CivicData Sentinel

[![CI](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/ci.yml)
[![Federal API smoke](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/live.yml/badge.svg)](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/live.yml)

**Discover, inspect and monitor Canadian public data.**

CivicData Sentinel is an open-source Python toolkit for evaluating government open-data catalogue metadata, checking resource reachability, tracking historical changes and producing reproducible audit records. Created and maintained by **[Jon Kollari](https://github.com/jonkollari)**.

**[Public monitoring dashboard](https://jonkollari.github.io/civicdata-sentinel/)** — catalogue quality, changes, findings and links to the underlying monitoring reports.

Current development version: **0.1.0**. Python 3.10+; no third-party runtime dependencies. The federal catalogue is the currently implemented provider.

## What it does

- Search and retrieve datasets from Canada's federal CKAN catalogue.
- Assess metadata completeness, resource accessibility and metadata freshness.
- Probe resource URLs and report HTTP status, elapsed time, content type and errors.
- Store timestamped metadata observations in SQLite and compare successive observations.
- Identify added, removed and modified resources and changes to metadata, including licence identifiers.
- Generate SHA-256 fingerprints and tamper-evident audit records.

## Installation

```bash
git clone https://github.com/jonkollari/civicdata-sentinel.git
cd civicdata-sentinel
python -m pip install -e .
civicdata --help
```

## Quick start

Search for a dataset and copy its `identifier` from the JSON response:

```bash
civicdata search "housing" --limit 3
```

For example, the following identifier was retrieved in the successful federal integration test on December 23, 2026. Catalogue records may change or disappear.

```bash
ID=ad17c1fe-ae10-45c3-8e8d-2dd69cc55759
civicdata inspect "$ID"
civicdata assess "$ID"
civicdata verify "$ID"
civicdata audit "$ID" > audit.json
civicdata snapshot "$ID" --db history.sqlite
# Repeat later to compare with the previous observation.
civicdata snapshot "$ID" --db history.sqlite
civicdata history "$ID" --provider canada-federal --db history.sqlite --limit 20
```

Use `python -m civicdata_sentinel` as an alternative to the installed command.

## CLI reference

All commands emit JSON to standard output. Errors are reported to standard error. There is no separate human-readable report format yet.

| Command | Arguments | Purpose | Network |
| --- | --- | --- | --- |
| `search` | query, `--limit` (default 10, range 1–100) | Discover federal datasets | Yes |
| `inspect` | identifier | Retrieve normalized metadata | Yes |
| `assess` | identifier | Calculate metadata-v1 score | Yes |
| `verify` | identifier | Probe resources and calculate verified-v2 score | Yes |
| `audit` | identifier | Generate timestamped metadata audit JSON | Yes |
| `snapshot` | identifier, required `--db` | Save metadata and compare with previous observation | Yes |
| `history` | identifier, required `--provider`, required `--db`, `--limit` (default 20) | Read stored observations, newest first | No |
| `hash` | local file path | Calculate file SHA-256 | No |

Use the canonical dataset identifier for offline history, even if a slug was used to retrieve the dataset. The federal provider key is `canada-federal`. A failed resource probe is a report finding, not by itself a nonzero CLI exit status.

## Integrity scoring methodology

Scores range from 0 to 100. Both methods use the same default weights:

| Component | Weight | metadata-v1 | verified-v2 |
| --- | ---: | --- | --- |
| Completeness | 40% | Fraction of six populated fields: identifier, title, description, publisher, licence ID and modification date | Same |
| Accessibility | 30% | Fraction of resource URLs beginning with HTTP(S) | Fraction of resource probes returning successful HTTP status |
| Freshness | 30% | Linear decline from 1 to 0 over 365 days since metadata modification | Same |

Missing, unparseable or future modification dates score zero for freshness. Datasets with no resources score zero for accessibility. Components are rounded to four decimal places and the weighted score to two. The metadata API supports custom weights and freshness thresholds; verified-v2 currently uses defaults.

These are heuristic catalogue quality signals, not certifications of factual accuracy, legal compliance, update frequency or data completeness.

### Resource verification

Each resource is probed sequentially with HEAD, falling back to a ranged GET for HTTP 403, 405 or 501. The default timeout passed to each network request is 10 seconds, not a hard overall dataset deadline. The implementation does not read the response body. It records status, availability, elapsed milliseconds, reported content type and errors.

A successful response does not establish that the returned file is valid or matches its declared format. Content-type mismatch detection, retry policies and rate limiting are not implemented. Use trusted catalogue URLs only: this is not an SSRF-safe public probing service.

## Historical monitoring

SQLite stores normalized metadata, provider, canonical dataset identifier, UTC observation time, sequence and SHA-256 fingerprint. Every observation is retained, including unchanged observations. The first snapshot returns a null change report; later snapshots compare against the previous stored observation.

Change reports contain before/after metadata fields and added, removed and modified resource identifiers. Resource ordering is ignored in comparisons, although it can affect the metadata fingerprint. Resources must have unique, nonempty identifiers for comparison.

Snapshots track metadata, not file bytes or resource probe results. Verification and snapshot commands are separate operations. Retain and back up the local SQLite file to preserve history. A scheduled collection workflow persists public monitoring reports.

## Python API

```python
from civicdata_sentinel.audit import create_audit_record, verify_audit_record
from civicdata_sentinel.changes import compare_snapshots
from civicdata_sentinel.history import SnapshotStore
from civicdata_sentinel.integrity import assess_metadata
from civicdata_sentinel.monitor import assess_resources
from civicdata_sentinel.providers import FederalCanadaProvider

provider = FederalCanadaProvider()
results = provider.search("housing", limit=3)
if results:
    dataset = provider.get_dataset(results[0].identifier)
    print(assess_metadata(dataset).score)
    print(assess_resources(dataset)["score"])

    store = SnapshotStore("history.sqlite")
    previous = store.latest(dataset.provider, dataset.identifier)
    current = store.record(dataset)
    if previous is not None:
        print(compare_snapshots(previous, current).changed)

    record = create_audit_record(dataset)
    print(verify_audit_record(record))
```

## Architecture

| Module | Responsibility |
| --- | --- |
| `providers` | Provider contract and federal CKAN adapter |
| `models` | Normalized dataset and resource dataclasses |
| `integrity` | Metadata-only scoring |
| `resources` | HTTP resource probes |
| `monitor` | Verified availability scoring |
| `history` | SQLite observation persistence |
| `changes` | Metadata and resource comparison |
| `fingerprint`, `audit` | Deterministic JSON/file hashes and audit records |
| `cli` | JSON command-line interface |

Audit hashes support integrity comparisons against trusted copies; they are not digital signatures and do not independently authenticate the producer.

## Testing and live verification

```bash
python -m pip install -e '.[dev]'
ruff check .
pytest -q
python scripts/live_smoke.py
```

[CI](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/ci.yml) runs linting and offline regression tests on Python 3.10, 3.12 and 3.13. The separate [federal API smoke workflow](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/live.yml) runs weekly, on relevant pushes and manually. It checks real search, dataset retrieval, metadata scoring and audit verification, not live resource reachability.

The [December 23, 2026 smoke run](https://github.com/jonkollari/civicdata-sentinel/actions/runs/51456900683) successfully retrieved *Preliminary housing starts* (15 listed resources), produced a metadata score of 91.92 and verified its audit record. This is a historical observation, not a current availability guarantee.

## Watchlist collection

Run a bounded batch of federal metadata observations using the included starter watchlist:

```bash
python scripts/collect_watchlist.py --watchlist watchlist.json --db history.sqlite --output report.json
```

The watchlist is a JSON array of up to 50 dataset identifiers. Successful observations persist even if another target fails. The JSON report includes metadata scores, fingerprints, change details and per-target errors; the script exits nonzero if any target fails. The same runner is used by the daily monitoring workflow.

## Discover monitoring candidates

```bash
python scripts/discover_watchlist.py --output candidates.json
```

Discovery searches ten federal catalogue topics (housing, population, transportation, climate, economy, infrastructure, environment, geospatial, water and labour) and selects up to two unique candidates per topic by default, requiring an identifier, title and listed resources. Catalogue search ranking is not a guarantee of relevance or quality. Review the candidate report before adding identifiers to the monitored watchlist. The separate Watchlist discovery workflow produces the same report as a downloadable artifact.

## Scheduled monitoring

The [daily monitoring workflow](https://github.com/jonkollari/civicdata-sentinel/actions/workflows/monitor.yml) runs at 14:37 UTC, on watchlist/workflow changes, and manually. It persists SQLite history and the latest JSON report on a dedicated `monitoring-data` branch. Partial successes are retained and collection failures remain visible in workflow status. Runs are serialized to avoid competing writes. GitHub scheduling and repository write permissions govern availability.

The initial watchlist contains nine catalogue records discovered on December 27, 2026 across housing, population, transportation, climate, economy and infrastructure. Selection is based on catalogue titles and listed resources, not independent verification of update frequency or file contents.

## Historical intelligence reports

Daily monitoring also generates `summary.json` on the monitoring-data branch, containing observation counts, first and last observation dates, comparable and changed transitions, latest mean metadata score and catalogue findings. Initial observations do not count as changes. The mean covers successful observations from the latest run only; failed targets are reported separately.

```bash
python scripts/report_history.py --db history.sqlite --latest latest.json --output summary.json
```

## Public dashboard

The static dashboard is built from a single revision of `monitoring-data` after monitoring runs (including partial failures), on dashboard code changes, and manually. It publishes via the GitHub Pages Actions workflow, with no external runtime dependencies. Select **GitHub Actions** as the Pages source in repository settings to enable deployment.

The page is server-generated HTML with canonical metadata, a sitemap, searchable dataset history, collection errors and revision-pinned evidence links. Scores are metadata-v1 only; this is not a verified-resource availability dashboard.

To preview locally, check out the monitoring branch in a separate directory and run:

```bash
PYTHONPATH=src python scripts/build_dashboard.py --data /path/to/monitoring-data --output _site --revision <commit-sha> --published-at <commit-date>
python -m http.server --directory _site 8000
```

## Roadmap

- Richer historical trend visualization.
- Human-readable reports, rate limiting and content-type mismatch detection.
- Downloaded file-content and schema change detection.
- Provincial and municipal catalogue adapters.
- Security hardening and public package release.

## Licence and maintainer

MIT © Jon Kollari. See [LICENSE](LICENSE). Contributions and bug reports are welcome via [GitHub Issues](https://github.com/jonkollari/civicdata-sentinel/issues).
