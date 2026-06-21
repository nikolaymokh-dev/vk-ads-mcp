"""MCP server exposing VK Ads API as tools.

Transport: stdio (default for Claude Desktop / Claude Code).

MVP scope (v0.1): campaigns, ad groups, banners, statistics, dictionaries.
"""

from __future__ import annotations

import logging
import os as _os
import re as _re
from collections.abc import Callable
from typing import Any

from mcp.server.fastmcp import FastMCP

from .client import VKAdsClient, VKAdsError
from .config import Config, load_config
from .security import UploadSecurityError, assert_local_path_allowed, assert_url_allowed

log = logging.getLogger("vk-ads-mcp")

mcp = FastMCP("vk-ads-mcp")


def _writes_enabled() -> bool:
    return (_os.getenv("VK_ADS_ENABLE_WRITES") or "").strip().lower() in {
        "1", "true", "yes", "on",
    }


WRITES_ENABLED = _writes_enabled()


def write_tool(fn: Callable) -> Callable:
    """Register a mutating tool only when VK_ADS_ENABLE_WRITES is truthy.

    When disabled the function stays a plain module attribute (callable in tests,
    hidden from the MCP tool surface).
    """
    return mcp.tool()(fn) if WRITES_ENABLED else fn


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


_PATH_SEGMENT_RE = _re.compile(r"^[A-Za-z0-9_-]+$")


def _safe_segment(value: str, field: str) -> str:
    """Reject path-traversal / separators in values interpolated into URL paths."""
    if not isinstance(value, str) or not _PATH_SEGMENT_RE.match(value):
        raise VKAdsError(400, f"invalid {field}: {value!r}", "")
    return value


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


@write_tool
async def create_campaign(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a new campaign.

    `payload` follows VK Ads Campaign schema (name, objective, budget_limit,
    budget_limit_day, package_id, targetings, etc.). See target.vk.ru docs.
    """
    try:
        return await _get_client().post("/api/v2/campaigns.json", body=payload)
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def update_campaign(campaign_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Update a campaign (PATCH-style; send only changed fields)."""
    try:
        return await _get_client().post(
            f"/api/v2/campaigns/{campaign_id}.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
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


@write_tool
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


@write_tool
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
            f"/api/v2/statistics/{_safe_segment(entity, 'entity')}/day.json",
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
            f"/api/v2/statistics/{_safe_segment(entity, 'entity')}/summary.json",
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


# --- Creatives / content ------------------------------------------------------


@write_tool
async def upload_image(source_path_or_url: str) -> dict[str, Any]:
    """Upload a static image to VK Ads content storage.

    `source_path_or_url` is a local file path OR a public URL. Returns the
    content object (id, url, dimensions) to reference from a banner.
    """
    import httpx

    try:
        client = _get_client()
        token = await client._ensure_token()
        if source_path_or_url.startswith(("http://", "https://")):
            assert_url_allowed(source_path_or_url)
            async with httpx.AsyncClient(
                timeout=client._config.request_timeout, follow_redirects=False
            ) as h:
                r = await h.get(source_path_or_url)
                r.raise_for_status()
                content = r.content
                filename = source_path_or_url.rsplit("/", 1)[-1] or "image"
        else:
            p = assert_local_path_allowed(source_path_or_url)
            content = p.read_bytes()
            filename = p.name
        async with httpx.AsyncClient(
            base_url=client._config.base_url,
            timeout=client._config.request_timeout,
            follow_redirects=False,
        ) as h:
            r = await h.post(
                "/api/v2/content/static.json",
                headers={"Authorization": f"Bearer {token}"},
                files={"file": (filename, content)},
            )
            if r.status_code >= 400:
                return {"error": True, "status": r.status_code, "detail": r.text}
            return r.json()
    except UploadSecurityError as e:
        return {"error": True, "detail": str(e)}
    except VKAdsError as e:
        return _wrap_error(e)
    except Exception as e:  # file / network errors
        return {"error": True, "detail": str(e)}


@mcp.tool()
async def list_content(
    content_type: str = "static", limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    """List uploaded content.

    Args:
        content_type: one of `static`, `video`, `html5`.
        limit, offset: pagination.
    """
    try:
        return await _get_client().get(
            f"/api/v2/content/{content_type}.json", limit=limit, offset=offset
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def create_banner(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a new banner (ad).

    `payload` must include `ad_group_id`, `urls`, `textblocks`, and content
    references (e.g. `content.image_id`). See VK Ads Banner schema.
    """
    try:
        return await _get_client().post("/api/v2/banners.json", body=payload)
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def moderate_banner(banner_id: int) -> dict[str, Any]:
    """Submit a banner for moderation."""
    try:
        return await _get_client().post(
            f"/api/v2/banners/{banner_id}/moderate.json"
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def create_ad_group(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a new ad group.

    `payload` must include `campaign_id`, `name`, `targetings`, bid settings.
    """
    try:
        return await _get_client().post("/api/v2/ad_groups.json", body=payload)
    except VKAdsError as e:
        return _wrap_error(e)


# --- Remarketing / audiences --------------------------------------------------


@write_tool
async def create_remarketing_group(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a remarketing audience group.

    `payload`: name, type (`positive`/`negative`), rules, ttl, etc.
    """
    try:
        return await _get_client().post(
            "/api/v2/remarketing/groups.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def update_remarketing_group(
    group_id: int, payload: dict[str, Any]
) -> dict[str, Any]:
    """Update a remarketing group."""
    try:
        return await _get_client().post(
            f"/api/v2/remarketing/groups/{group_id}.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def delete_remarketing_group(group_id: int) -> dict[str, Any]:
    """Delete a remarketing group (marks as deleted)."""
    try:
        return await _get_client().delete(
            f"/api/v2/remarketing/groups/{group_id}.json"
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def list_remarketing_pixels(
    limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    """List remarketing pixels (tracking tags)."""
    try:
        return await _get_client().get(
            "/api/v2/remarketing/counters.json", limit=limit, offset=offset
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def create_lookalike(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a lookalike audience from a source segment.

    `payload`: name, source_id (users_list/pixel/segment), source_type, radius.
    """
    try:
        return await _get_client().post(
            "/api/v2/remarketing/lookalike.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Content: video upload ----------------------------------------------------


@write_tool
async def upload_video(source_path_or_url: str) -> dict[str, Any]:
    """Upload a video to VK Ads content storage (file path or public URL)."""
    import httpx

    try:
        client = _get_client()
        token = await client._ensure_token()
        if source_path_or_url.startswith(("http://", "https://")):
            assert_url_allowed(source_path_or_url)
            async with httpx.AsyncClient(
                timeout=client._config.request_timeout, follow_redirects=False
            ) as h:
                r = await h.get(source_path_or_url)
                r.raise_for_status()
                content = r.content
                filename = source_path_or_url.rsplit("/", 1)[-1] or "video.mp4"
        else:
            p = assert_local_path_allowed(source_path_or_url)
            content = p.read_bytes()
            filename = p.name
        async with httpx.AsyncClient(
            base_url=client._config.base_url,
            timeout=client._config.request_timeout,
            follow_redirects=False,
        ) as h:
            r = await h.post(
                "/api/v2/content/video.json",
                headers={"Authorization": f"Bearer {token}"},
                files={"file": (filename, content)},
            )
            if r.status_code >= 400:
                return {"error": True, "status": r.status_code, "detail": r.text}
            return r.json()
    except UploadSecurityError as e:
        return {"error": True, "detail": str(e)}
    except VKAdsError as e:
        return _wrap_error(e)
    except Exception as e:
        return {"error": True, "detail": str(e)}


# --- Delete operations --------------------------------------------------------


@write_tool
async def delete_campaign(campaign_id: int) -> dict[str, Any]:
    """Soft-delete a campaign (marks status=deleted)."""
    try:
        return await _get_client().post(
            f"/api/v2/campaigns/{campaign_id}.json", body={"status": "deleted"}
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def delete_ad_group(ad_group_id: int) -> dict[str, Any]:
    """Soft-delete an ad group."""
    try:
        return await _get_client().post(
            f"/api/v2/ad_groups/{ad_group_id}.json", body={"status": "deleted"}
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def delete_banner(banner_id: int) -> dict[str, Any]:
    """Soft-delete a banner."""
    try:
        return await _get_client().post(
            f"/api/v2/banners/{banner_id}.json", body={"status": "deleted"}
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Custom audiences (users lists — phone/email hashes) ---------------------


@mcp.tool()
async def list_users_lists(limit: int = 50, offset: int = 0) -> dict[str, Any]:
    """List custom-audience users lists (uploaded phone/email hash segments)."""
    try:
        return await _get_client().get(
            "/api/v2/remarketing/users_lists.json", limit=limit, offset=offset
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def create_users_list(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a users-list audience.

    `payload` typically: `{"name": "...", "type": "email"|"phone"|"idfa"|"gaid"}`.
    After creation, upload items via `upload_users_list_items`.
    """
    try:
        return await _get_client().post(
            "/api/v2/remarketing/users_lists.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def upload_users_list_items(
    users_list_id: int, items: list[str]
) -> dict[str, Any]:
    """Append hashed identifiers (emails/phones) to a users list."""
    try:
        return await _get_client().post(
            f"/api/v2/remarketing/users_lists/{users_list_id}/items.json",
            body={"items": items},
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def delete_users_list(users_list_id: int) -> dict[str, Any]:
    """Delete a users list."""
    try:
        return await _get_client().delete(
            f"/api/v2/remarketing/users_lists/{users_list_id}.json"
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Remarketing pixels (extended) -------------------------------------------


@write_tool
async def create_remarketing_pixel(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a remarketing pixel (tracking counter)."""
    try:
        return await _get_client().post(
            "/api/v2/remarketing/counters.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def delete_remarketing_pixel(pixel_id: int) -> dict[str, Any]:
    """Delete a remarketing pixel."""
    try:
        return await _get_client().delete(
            f"/api/v2/remarketing/counters/{pixel_id}.json"
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def get_lookalike(lookalike_id: int) -> dict[str, Any]:
    """Get a lookalike audience (incl. processing status)."""
    try:
        return await _get_client().get(
            f"/api/v2/remarketing/lookalike/{lookalike_id}.json"
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Product feeds (dynamic ads) ---------------------------------------------


@mcp.tool()
async def list_feeds(limit: int = 50, offset: int = 0) -> dict[str, Any]:
    """List product feeds for dynamic/shopping ads."""
    try:
        return await _get_client().get(
            "/api/v2/feeds.json", limit=limit, offset=offset
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def create_feed(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a product feed. `payload`: name, url, update_interval, business_type."""
    try:
        return await _get_client().post("/api/v2/feeds.json", body=payload)
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def update_feed(feed_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Update a product feed."""
    try:
        return await _get_client().post(
            f"/api/v2/feeds/{feed_id}.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def delete_feed(feed_id: int) -> dict[str, Any]:
    """Delete a product feed."""
    try:
        return await _get_client().delete(f"/api/v2/feeds/{feed_id}.json")
    except VKAdsError as e:
        return _wrap_error(e)


# --- Agency workflows ---------------------------------------------------------


@mcp.tool()
async def list_agency_clients(limit: int = 50, offset: int = 0) -> dict[str, Any]:
    """List clients managed under an agency account."""
    try:
        return await _get_client().get(
            "/api/v2/agency/clients.json", limit=limit, offset=offset
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def create_agency_client(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a new client under the agency."""
    try:
        return await _get_client().post("/api/v2/agency/clients.json", body=payload)
    except VKAdsError as e:
        return _wrap_error(e)


# --- Account / budget ---------------------------------------------------------


@mcp.tool()
async def get_account_info() -> dict[str, Any]:
    """Get current account info (including balance/budget fields)."""
    try:
        return await _get_client().get("/api/v2/user.json")
    except VKAdsError as e:
        return _wrap_error(e)


# --- Async reports (long-range exports) --------------------------------------


@write_tool
async def create_async_report(payload: dict[str, Any]) -> dict[str, Any]:
    """Create an async statistics report job.

    `payload`: entity, id, date_from, date_to, metrics, group_by, etc.
    Returns `{id, status}`. Poll with `get_async_report`.
    """
    try:
        return await _get_client().post("/api/v2/statistics/reports.json", body=payload)
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def get_async_report(report_id: int) -> dict[str, Any]:
    """Get async report status or download link when ready."""
    try:
        return await _get_client().get(
            f"/api/v2/statistics/reports/{report_id}.json"
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Breakdown statistics -----------------------------------------------------


@mcp.tool()
async def get_statistics_breakdown(
    entity: str,
    ids: str,
    date_from: str,
    date_to: str,
    group_by: str,
    metrics: str | None = None,
) -> dict[str, Any]:
    """Statistics sliced by a dimension.

    Args:
        entity: `campaigns` | `ad_groups` | `banners`.
        ids: comma-separated IDs.
        group_by: one of `age`, `gender`, `region`, `placement`, `os`, `device_type`.
        metrics: metric group.
    """
    try:
        return await _get_client().get(
            f"/api/v2/statistics/{_safe_segment(entity, 'entity')}/{_safe_segment(group_by, 'group_by')}.json",
            id=ids,
            date_from=date_from,
            date_to=date_to,
            metrics=metrics,
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- Generic dictionary access -----------------------------------------------


@mcp.tool()
async def get_dictionary(
    name: str, params: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Fetch an arbitrary VK Ads dictionary.

    Examples:
      - `name="interests"` → `/api/v2/interests.json`
      - `name="browsers"` → `/api/v2/browsers.json`
      - `name="currencies"` → `/api/v2/currencies.json`
      - `name="sectors"` → `/api/v2/sectors.json`
    """
    try:
        return await _get_client().get(f"/api/v2/{_safe_segment(name, 'name')}.json", **(params or {}))
    except VKAdsError as e:
        return _wrap_error(e)


# --- Ad plans (TOP-LEVEL entity in new VK Ads UI "Кампания") -----------------
# NOTE: VK Ads terminology vs API legacy myTarget:
#   UI "Кампания"           = API `ad_plan`   (this section)
#   UI "Группа объявлений"  = API `campaign`  (section above)
#   UI "Объявление"         = API `banner`
# Without an `ad_plan_id`, a campaign is orphan and WILL NOT appear in the
# new kabinet UI (ads.vk.com) even though it exists via API.


@mcp.tool()
async def list_ad_plans(
    limit: int = 50, offset: int = 0, fields: str | None = None
) -> dict[str, Any]:
    """List ad plans (top-level entity visible as "Кампания" in VK Ads UI)."""
    try:
        return await _get_client().get(
            "/api/v2/ad_plans.json", limit=limit, offset=offset, fields=fields
        )
    except VKAdsError as e:
        return _wrap_error(e)


@mcp.tool()
async def get_ad_plan(ad_plan_id: int, fields: str | None = None) -> dict[str, Any]:
    """Get a single ad plan by ID."""
    try:
        return await _get_client().get(
            f"/api/v2/ad_plans/{ad_plan_id}.json", fields=fields
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def create_ad_plan(payload: dict[str, Any]) -> dict[str, Any]:
    """Create an ad plan. Required: `name`. Optional: `event_limit`,
    `uniq_shows_limit`, `uniq_shows_period`, `date_start`, `date_end`.

    Campaigns can then be linked via `ad_plan_id` on create/update.
    """
    try:
        return await _get_client().post("/api/v2/ad_plans.json", body=payload)
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def update_ad_plan(
    ad_plan_id: int, payload: dict[str, Any]
) -> dict[str, Any]:
    """Update an ad plan."""
    try:
        return await _get_client().post(
            f"/api/v2/ad_plans/{ad_plan_id}.json", body=payload
        )
    except VKAdsError as e:
        return _wrap_error(e)


@write_tool
async def delete_ad_plan(ad_plan_id: int) -> dict[str, Any]:
    """Soft-delete an ad plan."""
    try:
        return await _get_client().post(
            f"/api/v2/ad_plans/{ad_plan_id}.json", body={"status": "deleted"}
        )
    except VKAdsError as e:
        return _wrap_error(e)


# --- OAuth token management (diagnostics) ------------------------------------


@write_tool
async def revoke_token() -> dict[str, Any]:
    """Revoke an active OAuth token for this client_id.

    Useful when hitting `token_limit_exceeded` (VK allows ≤5 active tokens
    per client_id + user). Requires VK_ADS_CLIENT_ID + VK_ADS_CLIENT_SECRET.
    Invalidates the local cache too.
    """
    import httpx

    from .client import _token_cache_path

    client = _get_client()
    cfg = client._config
    if not cfg.has_client_credentials:
        return {
            "error": True,
            "detail": "VK_ADS_CLIENT_ID + VK_ADS_CLIENT_SECRET required to revoke.",
        }
    data = {
        "client_id": cfg.client_id,
        "client_secret": cfg.client_secret,
        "grant_type": "client_credentials",
    }
    try:
        async with httpx.AsyncClient(
            base_url=cfg.base_url, timeout=cfg.request_timeout
        ) as h:
            r = await h.post("/api/v2/oauth2/token/delete.json", data=data)
        # Drop local caches regardless
        client._token = None
        client._token_expires_at = None
        cache = _token_cache_path(cfg.client_id, cfg.base_url)
        if cache.exists():
            try:
                cache.unlink()
            except OSError:
                pass
        return {"ok": r.status_code in (200, 204), "status": r.status_code}
    except Exception as e:
        return {"error": True, "detail": str(e)}


# --- Entry point --------------------------------------------------------------


def main() -> None:
    cfg = load_config()
    logging.basicConfig(level=cfg.log_level.upper(), format="%(levelname)s %(name)s: %(message)s")
    mcp.run()


if __name__ == "__main__":
    main()
