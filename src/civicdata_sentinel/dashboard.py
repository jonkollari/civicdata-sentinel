"""Render a crawlable dashboard from the public monitoring reports."""

import html
import json
from pathlib import Path
from urllib.parse import quote

SITE = "https://jonkollari.github.io/civicdata-sentinel/"
REPO = "https://github.com/jonkollari/civicdata-sentinel"
SOFTWARE_SCHEMA = json.loads("{\"@context\":\"https://schema.org\",\"@type\":\"SoftwareApplication\",\"name\":\"CivicData Sentinel\",\"url\":\"https://jonkollari.github.io/civicdata-sentinel/\",\"applicationCategory\":\"DeveloperApplication\",\"operatingSystem\":\"Web\",\"author\":{\"@type\":\"Person\",\"@id\":\"https://jonkollari.github.io/civicdata-sentinel/about.html#jon-kollari\",\"name\":\"Jon Kollari\",\"url\":\"https://jonkollari.github.io/civicdata-sentinel/about.html\"},\"isAccessibleForFree\":true}")


def esc(value):
    return html.escape(str(value), quote=True)


def render(latest: dict, summary: dict, revision: str, published_at: str) -> str:
    """Build HTML from one consistent monitoring-data revision."""
    observations = latest["observations"]
    errors = latest["errors"]
    datasets = summary["datasets"]
    if summary["method"] != "metadata-v1" or any(
        item["assessment"]["method"] != "metadata-v1" for item in observations
    ):
        raise ValueError("Unsupported scoring method")
    if summary["latest_successes"] != len(observations) or summary["latest_errors"] != errors:
        raise ValueError("Latest and summary reports disagree")
    history = {(row["provider"], row["dataset_id"]): row for row in datasets}
    current = {(row["provider"], row["dataset_id"]): row for row in observations}
    if not set(current) <= set(history):
        raise ValueError("Latest observation missing from historical summary")
    mean = summary["latest_mean_score"]
    mean_text = f"{mean:.2f}" if mean is not None else "—"
    changed = sum(row["changed_transitions"] for row in datasets)
    comparable = sum(row["comparable_transitions"] for row in datasets)
    invalid = sum(row["invalid_transitions"] for row in datasets)
    last = max((row["observed_at"] for row in observations), default=None)
    last_text = esc(last) if last else "No successful observation in this run"
    cards = [
        ("Latest successful checks", len(observations), f"{len(errors)} collection errors"),
        ("Mean metadata score", mean_text, "Out of 100 · successful checks"),
        ("Historical observations", summary["total_observations"], f"{len(datasets)} distinct records"),
        ("Changed comparisons", changed, f"Of {comparable} comparable · {invalid} invalid"),
    ]
    verified = [row["verification"]["resource_summary"] for row in observations if "verification" in row]
    if verified:
        total = sum(row["total"] for row in verified)
        available = sum(row["available"] for row in verified)
        cards.append(("Verified resource availability", f"{available} / {total}",
                      f"{len(verified)} datasets assessed · sampled resources, latest run"))
    historical_checked = sum(row.get("historical_resources_checked", 0) for row in datasets)
    if historical_checked:
        historical_available = sum(row.get("historical_resources_available", 0) for row in datasets)
        cards.append(("Historical resource availability", f"{historical_available} / {historical_checked}",
                      "Successful probes across recorded runs"))
    metrics = "".join(
        f'<article class="metric"><h2>{esc(label)}</h2><strong>{esc(value)}</strong>'
        f'<p>{esc(note)}</p></article>' for label, value, note in cards
    )
    rows = []
    for key, row in sorted(history.items(), key=lambda pair: (pair[1]["title"] or "").casefold()):
        item = current.get(key)
        title = esc(row["title"] or row["dataset_id"])
        identifier = esc(row["dataset_id"])
        url = "https://open.canada.ca/data/en/dataset/" + quote(row["dataset_id"], safe="")
        if item is None:
            score, findings, status = "—", "Not assessed in latest run", "Not observed"
        else:
            assessment = item["assessment"]
            score = f'{assessment["score"]:.2f}'
            findings = "; ".join(assessment["findings"]) or "No metadata findings"
            status = {None: "Baseline", True: "Changed", False: "Unchanged"}[item["changed"]]
        rows.append(
            f'<tr><th scope="row"><a href="{esc(url)}">{title}</a>'
            f'<small>{identifier}</small></th><td class="score">{esc(score)}</td>'
            f'<td>{esc(status)}</td><td>{row["observations"]}</td>'
            f'<td>{row["changed_transitions"]} / {row["comparable_transitions"]}</td>'
            f'<td>{esc(findings)}</td></tr>'
        )
    if not rows:
        rows.append('<tr><td colspan="6">No historical observations available.</td></tr>')
    error_list = "".join(
        f'<li>{esc(error["identifier"])} — collection failed</li>' for error in errors
    )
    errors_html = (
        f'<section class="notice"><h2>Collection errors ({len(errors)})</h2>'
        f'<ul>{error_list}</ul><p>Failed targets are excluded from the latest mean.</p></section>'
        if errors else ""
    )
    raw = REPO + "/blob/" + quote(revision, safe="") + "/"
    return f"""<!doctype html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CivicData Sentinel | Canadian Open Data Monitoring by Jon Kollari</title>
<meta name="description" content="Explore Canadian federal open-data metadata quality, catalogue changes and observation history in CivicData Sentinel, an open-source project by Jon Kollari.">
<meta name="author" content="Jon Kollari">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{SITE}">
<link rel="stylesheet" href="style.css">
<script type="application/ld+json">{json.dumps(SOFTWARE_SCHEMA)}</script>
<script src="filter.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header><nav><a class="brand" href="./">CivicData <span>Sentinel</span></a>
<a href="{REPO}">Source on GitHub</a></nav></header>
<main id="main">
<section class="hero"><p class="eyebrow">CANADIAN OPEN DATA · FEDERAL CATALOGUE</p>
<h1>Public data, under observation.</h1>
<p>Track metadata quality and changes across a curated watchlist of Government of Canada datasets. An independent, open-source project by <a href="about.html">Jon Kollari</a>.</p>
<div class="stamp">Monitoring revision: <time>{esc(published_at)}</time> · <a href="{REPO}/commit/{esc(revision)}">{esc(revision[:12])}</a></div>
<p class="muted">Latest successful observation: {last_text}. Daily scheduled collection; timestamps are UTC.</p></section>
<section class="metrics" aria-label="Monitoring overview">{metrics}</section>
{errors_html}
<section class="panel"><div class="section-head"><div><h2>Dataset watchlist &amp; history</h2>
<p>Latest scores and changes, with cumulative comparison counts for all historical records.</p></div>
<label id="search-control" hidden>Find a dataset <input id="search" type="search" placeholder="Search title or finding"></label></div>
<p id="filter-status" role="status" hidden></p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Dataset observations"><table>
<thead><tr><th scope="col">Dataset</th><th scope="col">Score / 100</th><th scope="col">Latest change</th><th scope="col">Snapshots</th><th scope="col">Changed / compared</th><th scope="col">Latest findings</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div></section>
<section class="method"><div><h2>How scores work</h2><p>Metadata-v1 uses completeness (40%), listed HTTP(S) resource URLs (30%), and metadata freshness (30%, declining over 365 days). Scores are heuristic signals, not a certification of accuracy, file accessibility or data update frequency.</p></div>
<div><h2>Evidence &amp; reproducibility</h2><p>Each snapshot records catalogue metadata and a SHA-256 fingerprint. Changes compare successive observations; the first observation is a baseline, not a change. This dashboard covers a selected watchlist, not the entire federal catalogue.</p>
<p><a href="{raw}latest.json">Latest observations (JSON)</a> · <a href="{raw}summary.json">History summary (JSON)</a> · <a href="{REPO}#integrity-scoring-methodology">Full methodology</a></p></div></section>
</main><footer>Independent project by <a href="about.html">Jon Kollari</a> · <a href="{REPO}/blob/main/LICENSE">MIT licence</a> · Not affiliated with the Government of Canada.</footer>
</body></html>
"""


def build(data: Path, output: Path, assets: Path, revision: str, published_at: str) -> None:
    """Create only web assets, never copy the raw SQLite database."""
    latest = json.loads((data / "latest.json").read_text(encoding="utf-8"))
    summary = json.loads((data / "summary.json").read_text(encoding="utf-8"))
    page = render(latest, summary, revision, published_at)
    output.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(page, encoding="utf-8")
    for name in ("style.css", "filter.js", "about.html"):
        (output / name).write_bytes((assets / name).read_bytes())
    for verification in assets.glob("google*.html"):
        (output / verification.name).write_bytes(verification.read_bytes())
    (output / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n")
    (output / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f'<url><loc>{SITE}</loc></url><url><loc>{SITE}about.html</loc></url></urlset>\n', encoding="utf-8"
    )
