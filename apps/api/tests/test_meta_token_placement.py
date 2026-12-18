"""Meta Graph and Conversions API calls keep access tokens and the app secret out of URLs."""

from __future__ import annotations

import json
from urllib.parse import parse_qs

import httpx
import pytest

from app.core.config import settings
from app.core.safe_errors import exception_summary
from app.services import meta_api, meta_oauth_service

USER_TOKEN = "EAAB-user-token-secret"
APP_SECRET = "meta-app-secret-value"


@pytest.fixture
def graph(monkeypatch):
    """Route every httpx.AsyncClient in the Meta modules to a recording mock transport."""
    from pydantic import SecretStr

    monkeypatch.setattr(settings, "META_TEST_MODE", False)
    monkeypatch.setattr(settings, "META_APP_ID", "1234")
    monkeypatch.setattr(settings, "META_APP_SECRET", SecretStr(APP_SECRET))
    requests: list[httpx.Request] = []
    responses: list[httpx.Response] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if responses:
            return responses.pop(0)
        return httpx.Response(200, json={"data": [], "success": True, "id": "1", "name": "n"})

    real_client = httpx.AsyncClient

    def client_factory(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(meta_api.httpx, "AsyncClient", client_factory)
    monkeypatch.setattr(meta_oauth_service.httpx, "AsyncClient", client_factory)
    return requests, responses


def _assert_no_secret_in_url(request: httpx.Request, *secrets: str) -> None:
    url = str(request.url)
    assert "access_token" not in parse_qs(request.url.query.decode())
    for secret in secrets:
        assert secret not in url


def _assert_bearer(request: httpx.Request, token: str) -> None:
    assert request.headers["Authorization"] == f"Bearer {token}"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("call", "path"),
    [
        (lambda: meta_api.fetch_lead_details("lead-1", USER_TOKEN), "/lead-1"),
        (
            lambda: meta_api.fetch_ad_account_insights(
                "act_1", USER_TOKEN, "2026-01-01", "2026-01-02"
            ),
            "/act_1/insights",
        ),
        (lambda: meta_api.fetch_campaigns("act_1", USER_TOKEN), "/act_1/campaigns"),
        (lambda: meta_api.fetch_adsets("act_1", USER_TOKEN), "/act_1/adsets"),
        (lambda: meta_api.fetch_ads("act_1", USER_TOKEN), "/act_1/ads"),
        (lambda: meta_api.fetch_page_leadgen_forms("page-1", USER_TOKEN), "/page-1/leadgen_forms"),
        (lambda: meta_oauth_service.get_user_info(USER_TOKEN), "/me"),
        (lambda: meta_oauth_service.fetch_user_ad_accounts(USER_TOKEN), "/me/adaccounts"),
        (lambda: meta_oauth_service.fetch_user_pages(USER_TOKEN, "cursor-1"), "/me/accounts"),
    ],
)
async def test_graph_get_sends_the_token_in_the_authorization_header(graph, call, path):
    requests, _ = graph

    await call()

    [request] = requests
    assert request.method == "GET"
    assert request.url.path.endswith(path)
    _assert_no_secret_in_url(request, USER_TOKEN, APP_SECRET)
    _assert_bearer(request, USER_TOKEN)
    assert parse_qs(request.url.query.decode())["appsecret_proof"] == [
        meta_api.compute_appsecret_proof(USER_TOKEN)
    ]


@pytest.mark.asyncio
async def test_graph_paging_drops_a_token_copy_from_the_next_url(graph):
    requests, responses = graph
    responses.extend(
        [
            httpx.Response(
                200,
                json={
                    "data": [{"id": "c1"}],
                    "paging": {
                        "next": "https://graph.facebook.com/v1/act_1/campaigns"
                        f"?access_token={USER_TOKEN}&limit=100&after=cursor-2"
                    },
                },
            ),
            httpx.Response(200, json={"data": [{"id": "c2"}]}),
        ]
    )

    data, error = await meta_api.fetch_campaigns("act_1", USER_TOKEN)

    assert error is None
    assert [row["id"] for row in data] == ["c1", "c2"]
    assert len(requests) == 2
    for request in requests:
        _assert_no_secret_in_url(request, USER_TOKEN)
        _assert_bearer(request, USER_TOKEN)
    assert parse_qs(requests[1].url.query.decode())["after"] == ["cursor-2"]


@pytest.mark.asyncio
async def test_page_subscription_posts_fields_in_the_body_and_token_in_the_header(graph):
    requests, _ = graph

    assert await meta_oauth_service.subscribe_page_to_leadgen("page-token-secret", "page-1")

    [request] = requests
    assert request.method == "POST"
    assert request.url.query == b""
    _assert_no_secret_in_url(request, "page-token-secret")
    _assert_bearer(request, "page-token-secret")
    body = parse_qs(request.content.decode())
    assert body["subscribed_fields"] == ["leadgen"]
    assert "access_token" not in body


@pytest.mark.asyncio
async def test_debug_token_sends_the_app_token_in_the_header(graph):
    requests, responses = graph
    responses.append(httpx.Response(200, json={"data": {"scopes": ["ads_read"]}}))

    assert await meta_oauth_service.debug_token(USER_TOKEN) == ["ads_read"]

    [request] = requests
    _assert_bearer(request, f"1234|{APP_SECRET}")
    assert APP_SECRET not in str(request.url)
    # Meta documents input_token only as a query parameter of this GET.
    assert parse_qs(request.url.query.decode()) == {"input_token": [USER_TOKEN]}


@pytest.mark.asyncio
async def test_graph_http_error_text_carries_no_token(graph):
    requests, responses = graph
    responses.append(httpx.Response(400, json={"error": {"code": 190}}))

    with pytest.raises(httpx.HTTPStatusError) as raised:
        await meta_oauth_service.get_user_info(USER_TOKEN)

    assert USER_TOKEN not in str(raised.value)
    assert APP_SECRET not in str(raised.value)
    assert json.dumps(str(raised.value)).count("access_token") == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("call", "secrets"),
    [
        (
            lambda: meta_oauth_service.exchange_code_for_token("auth-code-secret"),
            ("auth-code-secret", APP_SECRET),
        ),
        (
            lambda: meta_oauth_service.exchange_for_long_lived_token(USER_TOKEN),
            (USER_TOKEN, APP_SECRET),
        ),
        (lambda: meta_oauth_service.debug_token(USER_TOKEN), (USER_TOKEN, APP_SECRET)),
    ],
)
async def test_query_credential_calls_raise_errors_without_the_url(graph, call, secrets):
    """These calls keep credentials in the query by Meta's design; their errors must not."""
    requests, responses = graph
    responses.append(httpx.Response(400, json={"error": {"code": 100, "message": "bad"}}))

    with pytest.raises(meta_oauth_service.MetaOAuthProviderError) as raised:
        await call()

    [request] = requests
    text = str(raised.value) + repr(raised.value)
    for secret in secrets:
        assert secret in str(request.url) or secret in request.headers.get("Authorization", "")
        assert secret not in text
    assert "graph.facebook.com" not in text
    assert "http" not in text
    assert raised.value.status_code == 400
    assert raised.value.code == "100"
    assert exception_summary(raised.value).startswith("MetaOAuthProviderError status=400 code=100")
