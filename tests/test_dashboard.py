import json

import pytest

from civicdata_sentinel.dashboard import SITE, build, render


def reports():
    item = {
        "provider": "canada-federal", "dataset_id": "example", "title": "<script>alert(1)</script>",
        "observed_at": "2026-12-27T13:00:00Z", "changed": None,
        "assessment": {"score": 85, "method": "metadata-v1", "findings": ["<unsafe>"]},
    }
    latest = {"observations": [item], "errors": []}
    summary = {
        "method": "metadata-v1", "latest_successes": 1, "latest_errors": [],
        "latest_mean_score": 85, "total_observations": 1,
        "datasets": [{
            "provider": item["provider"], "dataset_id": item["dataset_id"], "title": item["title"],
            "observations": 1, "changed_transitions": 0, "comparable_transitions": 0,
            "invalid_transitions": 0,
        }],
    }
    return latest, summary


def test_render_real_metrics_and_escape():
    latest, summary = reports()
    page = render(latest, summary, "abc123", "2026-12-27")
    assert "85.00" in page and "Baseline" in page
    assert "&lt;script&gt;" in page and "&lt;unsafe&gt;" in page
    assert "<script>alert(1)</script>" not in page
    assert "commit/abc123" in page and "blob/abc123/latest.json" in page
    assert f'href="{SITE}"' in page
    assert "not a certification" in page


def test_failed_collection_does_not_reuse_old_score():
    latest, summary = reports()
    latest["observations"] = []
    latest["errors"] = [{"identifier": "example", "error": "internal detail"}]
    summary.update(latest_successes=0, latest_mean_score=None, latest_errors=latest["errors"])
    page = render(latest, summary, "abc123", "2026-12-27")
    assert "85.00" not in page
    assert "Not observed" in page and "Collection errors (1)" in page
    assert "internal detail" not in page


def test_inconsistent_reports_rejected():
    latest, summary = reports()
    summary["latest_successes"] = 2
    with pytest.raises(ValueError, match="disagree"):
        render(latest, summary, "abc123", "2026-12-27")


def test_build_only_web_assets(tmp_path):
    latest, summary = reports()
    data = tmp_path / "data"
    assets = tmp_path / "assets"
    data.mkdir()
    assets.mkdir()
    for name, report in [("latest.json", latest), ("summary.json", summary)]:
        (data / name).write_text(json.dumps(report))
    (data / "history.sqlite").write_bytes(b"not public dashboard content")
    for name in ("style.css", "filter.js", "about.html"):
        (assets / name).write_text("test")
    verification = "google055d15d4b75d118f.html"
    (assets / verification).write_text("google-site-verification: " + verification)
    output = tmp_path / "site"
    build(data, output, assets, "abc123", "2026-12-27")
    assert {path.name for path in output.iterdir()} == {
        "index.html", "style.css", "filter.js", "robots.txt", "sitemap.xml", "about.html", verification
    }

    assert (output / verification).read_bytes() == (assets / verification).read_bytes()
    assert f"{SITE}about.html" in (output / "sitemap.xml").read_text()
    assert (output / "about.html").read_text() == "test"


def test_developer_identity():
    latest, summary = reports()
    page = render(latest, summary, "abc123", "2026-12-27")
    schema = json.loads(page.split('<script type="application/ld+json">')[1].split("</script>")[0])
    assert schema["author"]["name"] == "Jon Kollari"
    assert schema["author"]["url"] == SITE + "about.html"
    assert 'href="about.html"' in page


def test_verified_availability_is_separate_from_metadata_score():
    latest, summary = reports()
    latest["observations"][0]["verification"] = {"resource_summary": {"total": 3, "available": 2}}
    page = render(latest, summary, "abc123", "2026-12-27")
    assert "Verified resource availability" in page
    assert "2 / 3" in page and "85.00" in page
