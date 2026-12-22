"""A long Retry-After from a rate-limited source must not stall the update run."""
from urllib3.response import HTTPResponse

from rainwatch import net


def _resp(retry_after):
    return HTTPResponse(body=b"", status=429, headers={"Retry-After": retry_after}, preload_content=False)


def test_long_retry_after_is_capped():
    s = net.session("test")
    retry = s.get_adapter("https://example.com").max_retries
    assert isinstance(retry, net.CappedRetry)
    assert retry.get_retry_after(_resp("3600")) == net.MAX_RETRY_AFTER
    # increment() keeps the capped class for later attempts
    assert isinstance(retry.increment(method="GET", url="/", response=_resp("5")), net.CappedRetry)


def test_short_retry_after_is_kept():
    retry = net.session("test").get_adapter("https://example.com").max_retries
    assert retry.get_retry_after(_resp("5")) == 5
    assert retry.get_retry_after(HTTPResponse(body=b"", status=429, preload_content=False)) is None
