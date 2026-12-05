import pytest
import requests
import responses

from housetracker import http

URL = "https://example.test/x"


@responses.activate
def test_get_server_error_is_retried_three_times():
    responses.add(responses.GET, URL, status=500)
    with pytest.raises(requests.HTTPError):
        http.get(http.new_session(), URL)
    assert len(responses.calls) == 3


@responses.activate
def test_get_rate_limit_429_is_never_retried():
    responses.add(responses.GET, URL, status=429)
    with pytest.raises(requests.HTTPError):
        http.get(http.new_session(), URL)
    assert len(responses.calls) == 1


@responses.activate
def test_get_transient_failure_then_success_returns_response():
    responses.add(responses.GET, URL, status=503)
    responses.add(responses.GET, URL, body="ok")
    assert http.get(http.new_session(), URL).text == "ok"
