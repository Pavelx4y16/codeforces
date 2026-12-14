import asyncio
from unittest.mock import Mock

import pytest
import requests

from codeforces.src.codeforces_api.api import (
    CodeForcesApi,
    CodeForcesApiError,
    REQUEST_HEADERS,
    REQUEST_TIMEOUT,
    VERIFY_TLS,
    format_exception,
    get_proxies_from_environment,
)
from codeforces.src.utils.aiohttp_utils import with_session


def test_proxy_utility_remains_available(monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://http-proxy.example:3128")
    monkeypatch.setenv("HTTPS_PROXY", "http://https-proxy.example:3128")

    assert get_proxies_from_environment() == {
        "http": "http://http-proxy.example:3128",
        "https": "http://https-proxy.example:3128",
    }


def test_get_ignores_proxies_from_environment(monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://http-proxy.example:3128")
    monkeypatch.setenv("HTTPS_PROXY", "http://https-proxy.example:3128")
    monkeypatch.setenv("ALL_PROXY", "socks5://all-proxy.example:1080")
    monkeypatch.setattr("codeforces.src.codeforces_api.api.time.sleep", lambda _: None)

    response = requests.Response()
    response.status_code = 200
    response.url = "https://codeforces.com/api/user.info"
    response._content = b'{"result": []}'

    request_arguments = {}

    def fake_get(*args, **kwargs):
        request_arguments.update(kwargs)
        return response

    client = CodeForcesApi()
    monkeypatch.setattr(client.session, "get", fake_get)
    client._get("api/user.info")

    assert client.session.trust_env is False
    assert "proxies" not in request_arguments
    prepared_request = client.session.prepare_request(
        requests.Request("GET", "https://codeforces.com/api/user.info")
    )
    environment_settings = client.session.merge_environment_settings(
        prepared_request.url,
        proxies={},
        stream=None,
        verify=None,
        cert=None,
    )
    assert environment_settings["proxies"] == {}
    assert request_arguments["timeout"] == REQUEST_TIMEOUT
    assert request_arguments["verify"] is VERIFY_TLS is False
    assert request_arguments["headers"] == REQUEST_HEADERS
    assert request_arguments["headers"]["Accept"] == "application/json"
    assert request_arguments["headers"]["User-Agent"].startswith("Mozilla/5.0")


def test_aiohttp_session_ignores_proxies_from_environment(monkeypatch):
    session_arguments = {}

    class FakeClientSession:
        def __init__(self, **kwargs):
            session_arguments.update(kwargs)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

    @with_session
    async def use_session(*, session=None):
        return session

    monkeypatch.setattr(
        "codeforces.src.utils.aiohttp_utils.aiohttp.ClientSession",
        FakeClientSession,
    )

    asyncio.run(use_session())

    assert session_arguments == {"trust_env": False}


def test_get_users_contests_keeps_successes_and_reports_errors(monkeypatch):
    students = [Mock(nick_name="successful"), Mock(nick_name="failed")]
    client = CodeForcesApi()

    def get_user_contests(student):
        if student.nick_name == "failed":
            raise requests.Timeout("proxy timed out")
        return [{"contestName": "Round 1"}]

    monkeypatch.setattr(client, "get_user_contests", get_user_contests)

    result = client.get_users_contests(students)

    assert result.contests == {"successful": [{"contestName": "Round 1"}]}
    assert result.errors == {"failed": "Timeout: proxy timed out"}
    assert result.successful == 1
    assert result.total == 2


def test_get_user_contests_reports_codeforces_http_error(monkeypatch):
    client = CodeForcesApi()
    student = Mock(nick_name="failed")
    response = Mock(
        status_code=503,
        reason="Codeforces is unavailable",
        headers={"Server": "cloudflare", "CF-RAY": "ray-id"},
        text="<html> Service   unavailable </html>",
    )
    monkeypatch.setattr(client, "_get", Mock(return_value=response))

    with pytest.raises(
        CodeForcesApiError,
        match="HTTP 503: Codeforces is unavailable.*Server=cloudflare.*CF-RAY=ray-id",
    ):
        client.get_user_contests(student)


def test_format_exception_redacts_proxy_credentials():
    error = requests.exceptions.ProxyError(
        "Cannot connect to http://proxy-user:secret@proxy.example:3128"
    )

    message = format_exception(error)

    assert "proxy-user" not in message
    assert "secret" not in message
    assert "http://***@proxy.example:3128" in message


def test_get_method(codeforces_client):

    urls = ["api/user.rating?handle=Pavelx4y16",
            "api/user.info?handles=Pavelx4y16"]
    data = [codeforces_client._get(url) for url in urls]

    assert len(data) == 2


def test_get_user_contests(codeforces_client):
    student = Mock()
    student.nick_name = "Pavelx4y16"
    data = codeforces_client.get_user_contests(student)

    assert data


def test_get_user_contests_with_old_nick_name(codeforces_client):
    student = Mock()
    student.nick_name = "-kirito-"
    data = codeforces_client.get_user_contests(student)

    assert data
    assert student.nick_name == "k1r1t0"


def test_get_user_info(codeforces_client):
    user_info = codeforces_client.get_user_info("Pavelx4y16")

    assert user_info['rank'] == "специалист"
    assert user_info['rating'] >= 1000


@pytest.mark.skip(reason="this test takes to long time")
def test_get_users_info(codeforces_client, db_client):
    students = db_client.students
    total = len({student.nick_name for student in students})
    users_info = codeforces_client.get_users_info(students).values()

    assert len(users_info) == total

    failed = len([user_info for user_info in users_info if user_info is None])
    print(f"Failure percentage: {failed / total}")  # failures may be here because of non-existing nick_names


@pytest.mark.skip(reason="this test takes to long time")
def test_get_users_contests(codeforces_client, db_client):
    students = db_client.students
    # todo: why not just len(students) ???
    total = len({student.nick_name for student in students})
    users_contests = codeforces_client.get_users_contests(students).contests.values()

    assert len(users_contests) == total

    failed = len([user_info for user_info in users_contests if user_info is None])
    print(f"Failure percentage: {failed / total}")  # failures may be here because of non-existing nick_names


def test_update_nick_name(codeforces_client):
    # old nick_name is '-kirito-'
    updated_nick_name = codeforces_client.update_nick_name(nick_name="-kirito-")
    assert updated_nick_name == "k1r1t0"

    # if the function is run on actual (not old) nick_name
    updated_nick_name = codeforces_client.update_nick_name(nick_name="k1r1t0")
    assert updated_nick_name == "k1r1t0"
