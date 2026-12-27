from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

from civicdata_sentinel.models import ResourceMetadata
from civicdata_sentinel.resources import verify_resource


def resource(url="https://example.org/data.csv"):
    return ResourceMetadata("r", "Data", url)


def test_success():
    with patch("civicdata_sentinel.resources.urlopen") as opener:
        response = opener.return_value.__enter__.return_value
        response.status = 200
        response.headers = {"Content-Type": "text/csv"}
        result = verify_resource(resource())
    assert result.available
    assert result.content_type == "text/csv"
    assert result.status == 200


def test_head_fallback():
    response = MagicMock()
    response.__enter__.return_value.status = 206
    response.__enter__.return_value.headers = {}
    with patch("civicdata_sentinel.resources.urlopen", side_effect=[
        HTTPError("https://example.org", 405, "Method not allowed", {}, None),
        response,
    ]) as opener:
        assert verify_resource(resource()).available
        assert opener.call_args.args[0].get_method() == "GET"
        assert opener.call_args.args[0].get_header("Range") == "bytes=0-0"


def test_missing():
    with patch("civicdata_sentinel.resources.urlopen", side_effect=HTTPError(
        "https://example.org", 404, "Missing", {}, None,
    )):
        result = verify_resource(resource())
    assert not result.available
    assert result.status == 404


def test_network_error():
    with patch("civicdata_sentinel.resources.urlopen", side_effect=URLError("offline")):
        assert not verify_resource(resource()).available


def test_invalid_scheme():
    with patch("civicdata_sentinel.resources.urlopen") as opener:
        assert not verify_resource(resource("file:///etc/passwd")).available
        opener.assert_not_called()


def test_fallback_network_error_does_not_report_head_status():
    with patch("civicdata_sentinel.resources.urlopen", side_effect=[
        HTTPError("https://example.org", 405, "Method not allowed", {}, None),
        URLError("offline"),
    ]) as opener:
        result = verify_resource(resource())
    assert opener.call_count == 2
    assert not result.available
    assert result.status is None
    assert "offline" in result.error
