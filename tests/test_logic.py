import pytest
from app.logic import (ValidationError, classify_device, encode_base62, referrer_host,
                       validate_alias, validate_url)


def test_base62():
    assert encode_base62(0) == "0"
    assert encode_base62(61) == "Z"
    assert encode_base62(62) == "10"


@pytest.mark.parametrize("url", ["ftp://x.com", "javascript:alert(1)", "http://", "https://localhost/a",
                                 "http://127.0.0.1/x", "http://192.168.1.5", "http://10.0.0.1", "http://printer.local"])
def test_bad_urls(url):
    with pytest.raises(ValidationError):
        validate_url(url)


def test_good_url_and_self_link():
    assert validate_url("https://example.com/a?b=1") == "https://example.com/a?b=1"
    with pytest.raises(ValidationError):
        validate_url("https://short.test/abc", own_host="short.test")
    with pytest.raises(ValidationError):
        validate_url("https://e.com/" + "a" * 2100)


def test_alias():
    assert validate_alias("my-link_1") == "my-link_1"
    for bad in ["ab", "has space", "api", "x" * 33]:
        with pytest.raises(ValidationError):
            validate_alias(bad)


def test_device_and_referrer():
    assert classify_device("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Mobile/15E148") == "mobile"
    assert classify_device("Mozilla/5.0 (iPad; CPU OS 17_0)") == "tablet"
    assert classify_device("Googlebot/2.1") == "bot"
    assert classify_device("Mozilla/5.0 (Windows NT 10.0)") == "desktop"
    assert classify_device(None) == "unknown"
    assert referrer_host("https://news.example.org/post/1") == "news.example.org"
    assert referrer_host(None) == "direct"
