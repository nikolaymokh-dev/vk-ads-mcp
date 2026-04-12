"""Async HTTP client for VK Ads API (ads.vk.com / myTarget v2)."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from .config import Config

log = logging.getLogger(__name__)


class VKAdsError(Exception):
    """VK Ads API error wrapper."""

    def __init__(self, status: int, payload: Any, url: str):
        self.status = status
        self.payload = payload
        self.url = url
        super().__init__(f"VK Ads API {status} at {url}: {payload}")


class VKAdsClient:
    """Thin async wrapper over VK Ads REST API.

    Auth: Bearer access_token. Obtain via OAuth 2.0 Client Credentials or
    Agency Client Credentials (see README.md).
    """

    def __init__(self, config: Config):
        self._config = config
        self._http = httpx.AsyncClient(
            base_url=config.base_url,
            timeout=config.request_timeout,
            headers={"User-Agent": "vk-ads-mcp/0.1"},
        )
        self._token: str | None = config.access_token
        self._token_expires_at: float | None = None

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> "VKAdsClient":
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.aclose()

    async def _ensure_token(self) -> str:
        if self._token:
            return self._token
        if not self._config.has_client_credentials:
            raise VKAdsError(
                401,
                "No VK_ADS_ACCESS_TOKEN and no VK_ADS_CLIENT_ID/SECRET to request one.",
                "/api/v2/oauth2/token.json",
            )
        data = {
            "grant_type": "client_credentials",
            "client_id": self._config.client_id,
            "client_secret": self._config.client_secret,
        }
        if self._config.agency_client_name:
            data["grant_type"] = "agency_client_credentials"
            data["agency_client_name"] = self._config.agency_client_name
        r = await self._http.post("/api/v2/oauth2/token.json", data=data)
        if r.status_code >= 400:
            raise VKAdsError(r.status_code, _safe_json(r), "/api/v2/oauth2/token.json")
        payload = r.json()
        token = payload.get("access_token")
        if not token:
            raise VKAdsError(500, payload, "/api/v2/oauth2/token.json")
        self._token = token
        return token

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
    ) -> Any:
        token = await self._ensure_token()
        headers = {"Authorization": f"Bearer {token}"}
        r = await self._http.request(
            method, path, params=params, json=json, headers=headers
        )
        if r.status_code == 401 and self._config.has_client_credentials:
            self._token = None
            token = await self._ensure_token()
            headers["Authorization"] = f"Bearer {token}"
            r = await self._http.request(
                method, path, params=params, json=json, headers=headers
            )
        if r.status_code >= 400:
            raise VKAdsError(r.status_code, _safe_json(r), path)
        if not r.content:
            return {}
        return _safe_json(r)

    async def get(self, path: str, **params: Any) -> Any:
        return await self.request("GET", path, params=_clean(params))

    async def post(self, path: str, body: Any = None, **params: Any) -> Any:
        return await self.request("POST", path, params=_clean(params), json=body)

    async def delete(self, path: str, **params: Any) -> Any:
        return await self.request("DELETE", path, params=_clean(params))


def _clean(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None}


def _safe_json(r: httpx.Response) -> Any:
    try:
        return r.json()
    except ValueError:
        return {"raw": r.text}
