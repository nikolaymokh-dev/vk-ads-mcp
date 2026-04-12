"""MCP server exposing VK Ads API as tools.

Transport: stdio (default for Claude Desktop / Claude Code).

MVP scope (v0.1): campaigns, ad groups, banners, statistics, dictionaries.
"""

from __future__ import annotations

import logging
from typing import Any

from mcp.server.fastmcp import FastMCP

from .client import VKAdsClient, VKAdsError
from .config import Config, load_config

log = logging.getLogger("vk-ads-mcp")

mcp = FastMCP("vk-ads-mcp")

_config: Config | None = None
_client: VKAdsClient | None = None


def _get_client() -> VKAdsClient:
    global _config, _client
    if _client is None:
        _config = load_config()
        _client = VKAdsClient(_config)
    return _client


def _wrap_error(e: VKAdsError) -> dict[str, Any]:
    return {"error": True, "status": e.status, "url": e.url, "detail": e.payload}


# --- Auth / diagnostics -------------------------------------------------------


@mcp.tool()
async def auth_check() -> dict[str, Any]:
    """Verify credentials and API reachability.

    Returns current user info if token is valid, otherwise an error payload.
    """
    try:
        data = await _get_client().get("/api/v2/user.json")
        return {"ok": True, "user": data}
    except VKAdsError as e:
        return _wrap_error(e)


# --- Campaigns ----------------------------------------------------------------


@mcp.tool()
async def list_campaigns(
    limit: int = 50,
    offset: int = 0,
    status: str | None = None,
    fields: str | None = None,
) -> dict[str, Any]:
    """List advertising campaigns.

    Args:
        limit: max items (default 50, max 250).
        offset: pagination offset.
        status: filter by status (active, blocked, deleted, etc.).
        fields: comma-separated field list to return.
    """
    try:
        return await _get_client().get(
            "/api/v2/campaigns.json",
            limit=limit,
            offset=offset,
            _status__in=status,
            fields=fields,
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def get_campaign(campaign_id: int, fields: str | None = None) -> dict[str, Any]:
    """Get a single campaign by ID."""
    try:
        return await _get_client().get(
            f"/api/v2/campaigns/{campaign_id}.json", fields=fields
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def create_campaign(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a new campaign.

    `payload` follows VK Ads Campaign schema (name, objective, budget_limit,
    budget_limit_day, package_id, targetings, etc.). See target.vk.ru docs.
    """
    try:
        return await _get_client().post("/api/v2/campaigns.json", body=payload)
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def update_campaign(campaign_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Update a campaign (PATCH-style; send only changed fields)."""
    try:
        return await _get_client().post(
            f"/api/v2/campaigns/{campaign_id}.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def set_campaign_status(campaign_id: int, status: str) -> dict[str, Any]:
    """Set campaign status. Allowed: `active`, `blocked` (pause), `deleted`."""
    if status not in {"active", "blocked", "deleted"}:
        return {"error": True, "detail": f"Invalid status: {status}"}
    try:
        return await _get_client().post(
            f"/api/v2/campaigns/{campaign_id}.json", body={"status": status}
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Ad groups (banners grouped by targeting) --------------------------------


@mcp.tool()
async def list_ad_groups(
    campaign_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
    fields: str | None = None,
) -> dict[str, Any]:
    """List ad groups, optionally filtered by campaign_id."""
    try:
        return await _get_client().get(
            "/api/v2/ad_groups.json",
            _campaign_id=campaign_id,
            limit=limit,
            offset=offset,
            fields=fields,
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def get_ad_group(ad_group_id: int, fields: str | None = None) -> dict[str, Any]:
    """Get a single ad group by ID."""
    try:
        return await _get_client().get(
            f"/api/v2/ad_groups/{ad_group_id}.json", fields=fields
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def update_ad_group(ad_group_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Update an ad group."""
    try:
        return await _get_client().post(
            f"/api/v2/ad_groups/{ad_group_id}.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Banners (ads) ------------------------------------------------------------


@mcp.tool()
async def list_banners(
    campaign_id: int | None = None,
    ad_group_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
    fields: str | None = None,
) -> dict[str, Any]:
    """List banners (individual ads)."""
    try:
        return await _get_client().get(
            "/api/v2/banners.json",
            _campaign_id=campaign_id,
            _ad_group_id=ad_group_id,
            limit=limit,
            offset=offset,
            fields=fields,
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def get_banner(banner_id: int, fields: str | None = None) -> dict[str, Any]:
    """Get a single banner by ID."""
    try:
        return await _get_client().get(
            f"/api/v2/banners/{banner_id}.json", fields=fields
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def update_banner(banner_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Update a banner (status, urls, creatives references, etc.)."""
    try:
        return await _get_client().post(
            f"/api/v2/banners/{banner_id}.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Statistics ---------------------------------------------------------------


@mcp.tool()
async def get_statistics_day(
    entity: str,
    ids: str,
    date_from: str,
    date_to: str,
    metrics: str | None = None,
) -> dict[str, Any]:
    """Daily statistics.

    Args:
        entity: one of `campaigns`, `ad_groups`, `banners`, `users`.
        ids: comma-separated entity IDs (e.g. "123,456").
        date_from: YYYY-MM-DD.
        date_to: YYYY-MM-DD.
        metrics: optional metric group (e.g. `base`, `video`, `uniques`, `all`).
    """
    try:
        return await _get_client().get(
            f"/api/v2/statistics/{entity}/day.json",
            id=ids,
            date_from=date_from,
            date_to=date_to,
            metrics=metrics,
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def get_statistics_summary(
    entity: str,
    ids: str,
    date_from: str | None = None,
    date_to: str | None = None,
    metrics: str | None = None,
) -> dict[str, Any]:
    """Summary (aggregated) statistics for the period.

    Args mirror `get_statistics_day`.
    """
    try:
        return await _get_client().get(
            f"/api/v2/statistics/{entity}/summary.json",
            id=ids,
            date_from=date_from,
            date_to=date_to,
            metrics=metrics,
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Dictionaries -------------------------------------------------------------


@mcp.tool()
async def list_remarketing_groups(
    limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    """List remarketing audiences."""
    try:
        return await _get_client().get(
            "/api/v2/remarketing/groups.json", limit=limit, offset=offset
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def list_packages() -> dict[str, Any]:
    """List available ad packages (ad formats / placements)."""
    try:
        return await _get_client().get("/api/v2/packages.json")
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def search_regions(query: str, limit: int = 20) -> dict[str, Any]:
    """Search geo regions for targeting (cities, regions)."""
    try:
        return await _get_client().get(
            "/api/v2/regions/search.json", q=query, limit=limit
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Entry point --------------------------------------------------------------


def main() -> None:
    cfg = load_config()
    logging.basicConfig(level=cfg.log_level.upper(), format="%(levelname)s %(name)s: %(message)s")
    mcp.run()


if __name__ == "__main__":
    main()
