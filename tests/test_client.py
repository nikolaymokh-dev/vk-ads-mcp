"""Tests for VKAdsClient (auth, token refresh, error mapping)."""

from __future__ import annotations

import httpx
import pytest
import respx

from vk_ads_mcp.client import VKAdsClient, VKAdsError
from vk_ads_mcp.config import Config


def _cfg(**overrides):
    base = dict(
        base_url="https://ads.vk.com",
        access_token="t0",
        client_id=None,
        client_secret=None,
        agency_client_name=None,
        agency_client_id=None,
        request_timeout=5.0,
        log_level="INFO",
    )
    base.update(overrides)
    return Config(**base)


async def test_get_sends_bearer_token():
    with respx.mock(base_url="https://ads.vk.com") as r:
        route = r.get("/api/v2/user.json").respond(200, json={"id": 42})
        async with VKAdsClient(_cfg()) as c:
            data = await c.get("/api/v2/user.json")
        assert data == {"id": 42}
        assert route.calls.last.request.headers["Authorization"] == "Bearer t0"


async def test_4xx_raises_vkadserror():
    with respx.mock(base_url="https://ads.vk.com") as r:
        r.get("/api/v2/campaigns.json").respond(403, json={"error": "forbidden"})
        async with VKAdsClient(_cfg()) as c:
            with pytest.raises(VKAdsError) as ei:
                await c.get("/api/v2/campaigns.json")
        assert ei.value.status == 403
        assert ei.value.payload == {"error": "forbidden"}


async def test_token_refresh_on_401():
    with respx.mock(base_url="https://ads.vk.com") as r:
        r.post("/api/v2/oauth2/token.json").respond(
            200, json={"access_token": "new", "expires_in": 86400}
        )
        call_count = {"n": 0}

        def handler(request):
            call_count["n"] += 1
            if call_count["n"] == 1:
                return httpx.Response(401, json={"error": "expired"})
            return httpx.Response(200, json={"id": 1})

        r.get("/api/v2/user.json").mock(side_effect=handler)

        cfg = _cfg(access_token="old", client_id="cid", client_secret="sec")
        async with VKAdsClient(cfg) as c:
            data = await c.get("/api/v2/user.json")
        assert data == {"id": 1}
        assert call_count["n"] == 2


async def test_no_creds_raises():
    cfg = _cfg(access_token=None)
    async with VKAdsClient(cfg) as c:
        with pytest.raises(VKAdsError) as ei:
            await c.get("/api/v2/user.json")
    assert ei.value.status == 401


async def test_client_credentials_fetches_token():
    with respx.mock(base_url="https://ads.vk.com") as r:
        token_route = r.post("/api/v2/oauth2/token.json").respond(
            200, json={"access_token": "fetched"}
        )
        r.get("/api/v2/user.json").respond(200, json={"ok": True})
        cfg = _cfg(access_token=None, client_id="cid", client_secret="sec")
        async with VKAdsClient(cfg) as c:
            await c.get("/api/v2/user.json")
        assert token_route.called
        body = dict(
            x.split("=", 1) for x in token_route.calls.last.request.content.decode().split("&")
        )
        assert body["grant_type"] == "client_credentials"
        assert body["client_id"] == "cid"


async def test_agency_grant_type():
    with respx.mock(base_url="https://ads.vk.com") as r:
        token_route = r.post("/api/v2/oauth2/token.json").respond(
            200, json={"access_token": "fetched"}
        )
        r.get("/api/v2/user.json").respond(200, json={})
        cfg = _cfg(
            access_token=None,
            client_id="cid",
            client_secret="sec",
            agency_client_name="client_login",
        )
        async with VKAdsClient(cfg) as c:
            await c.get("/api/v2/user.json")
        body = dict(
            x.split("=", 1) for x in token_route.calls.last.request.content.decode().split("&")
        )
        assert body["grant_type"] == "agency_client_credentials"
        assert body["agency_client_name"] == "client_login"


async def test_clean_strips_none_params():
    with respx.mock(base_url="https://ads.vk.com") as r:
        route = r.get("/api/v2/campaigns.json").respond(200, json={"items": []})
        async with VKAdsClient(_cfg()) as c:
            await c.get("/api/v2/campaigns.json", limit=10, offset=None, fields=None)
        url = str(route.calls.last.request.url)
        assert "limit=10" in url
        assert "offset" not in url
        assert "fields" not in url
