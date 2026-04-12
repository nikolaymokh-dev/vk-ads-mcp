"""Tests for MCP tool functions (thin wrappers over VKAdsClient)."""

from __future__ import annotations

import json

import pytest

from vk_ads_mcp import server as srv


async def _call(tool_name: str, **kwargs):
    """Invoke a @mcp.tool() by calling its underlying fn directly."""
    tool = srv.mcp._tool_manager.get_tool(tool_name)
    return await tool.fn(**kwargs)


async def test_auth_check_ok(mock_api):
    mock_api.get("/api/v2/user.json").respond(200, json={"id": 1, "name": "Test"})
    result = await _call("auth_check")
    assert result == {"ok": True, "user": {"id": 1, "name": "Test"}}


async def test_auth_check_error(mock_api):
    mock_api.get("/api/v2/user.json").respond(401, json={"error": "bad token"})
    result = await _call("auth_check")
    assert result["error"] is True
    assert result["status"] == 401


async def test_list_campaigns_passes_params(mock_api):
    route = mock_api.get("/api/v2/campaigns.json").respond(
        200, json={"items": [], "count": 0}
    )
    await _call("list_campaigns", limit=10, offset=5, status="active")
    url = str(route.calls.last.request.url)
    assert "limit=10" in url
    assert "offset=5" in url
    assert "_status__in=active" in url


async def test_get_campaign(mock_api):
    mock_api.get("/api/v2/campaigns/42.json").respond(200, json={"id": 42})
    r = await _call("get_campaign", campaign_id=42)
    assert r == {"id": 42}


async def test_create_campaign_posts_body(mock_api):
    route = mock_api.post("/api/v2/campaigns.json").respond(200, json={"id": 1})
    payload = {"name": "Test", "objective": "reach"}
    await _call("create_campaign", payload=payload)
    sent = json.loads(route.calls.last.request.content)
    assert sent == payload


async def test_set_campaign_status_valid(mock_api):
    route = mock_api.post("/api/v2/campaigns/5.json").respond(200, json={"id": 5})
    await _call("set_campaign_status", campaign_id=5, status="blocked")
    sent = json.loads(route.calls.last.request.content)
    assert sent == {"status": "blocked"}


async def test_set_campaign_status_invalid(mock_api):
    r = await _call("set_campaign_status", campaign_id=5, status="garbage")
    assert r["error"] is True
    assert "Invalid status" in r["detail"]


async def test_list_ad_groups_filter(mock_api):
    route = mock_api.get("/api/v2/ad_groups.json").respond(200, json={"items": []})
    await _call("list_ad_groups", campaign_id=7)
    assert "_campaign_id=7" in str(route.calls.last.request.url)


async def test_list_banners_filters(mock_api):
    route = mock_api.get("/api/v2/banners.json").respond(200, json={"items": []})
    await _call("list_banners", campaign_id=1, ad_group_id=2)
    url = str(route.calls.last.request.url)
    assert "_campaign_id=1" in url
    assert "_ad_group_id=2" in url


async def test_get_statistics_day(mock_api):
    route = mock_api.get("/api/v2/statistics/campaigns/day.json").respond(
        200, json={"items": [{"id": 1, "total": {"base": {"shows": 100}}}]}
    )
    r = await _call(
        "get_statistics_day",
        entity="campaigns",
        ids="1,2",
        date_from="2026-04-01",
        date_to="2026-04-10",
        metrics="base",
    )
    assert r["items"][0]["id"] == 1
    url = str(route.calls.last.request.url)
    assert "id=1%2C2" in url or "id=1,2" in url
    assert "date_from=2026-04-01" in url


async def test_get_statistics_summary(mock_api):
    mock_api.get("/api/v2/statistics/banners/summary.json").respond(
        200, json={"items": []}
    )
    r = await _call(
        "get_statistics_summary", entity="banners", ids="42"
    )
    assert r == {"items": []}


async def test_list_packages(mock_api):
    mock_api.get("/api/v2/packages.json").respond(200, json=[{"id": 1}])
    r = await _call("list_packages")
    assert r == [{"id": 1}]


async def test_search_regions(mock_api):
    route = mock_api.get("/api/v2/regions/search.json").respond(
        200, json={"items": [{"id": 1, "name": "Москва"}]}
    )
    r = await _call("search_regions", query="Мос", limit=5)
    assert r["items"][0]["name"] == "Москва"
    url = str(route.calls.last.request.url)
    assert "limit=5" in url


# --- New (phase 2) tools ------------------------------------------------------


async def test_list_content(mock_api):
    route = mock_api.get("/api/v2/content/video.json").respond(200, json=[])
    await _call("list_content", content_type="video", limit=10)
    assert "limit=10" in str(route.calls.last.request.url)


async def test_create_banner(mock_api):
    route = mock_api.post("/api/v2/banners.json").respond(201, json={"id": 99})
    payload = {"ad_group_id": 1, "urls": {"primary": "https://x"}}
    r = await _call("create_banner", payload=payload)
    assert r == {"id": 99}
    assert json.loads(route.calls.last.request.content) == payload


async def test_moderate_banner(mock_api):
    route = mock_api.post("/api/v2/banners/55/moderate.json").respond(
        200, json={"status": "moderation"}
    )
    r = await _call("moderate_banner", banner_id=55)
    assert r == {"status": "moderation"}
    assert route.called


async def test_create_ad_group(mock_api):
    route = mock_api.post("/api/v2/ad_groups.json").respond(200, json={"id": 11})
    payload = {"campaign_id": 1, "name": "AG"}
    await _call("create_ad_group", payload=payload)
    assert json.loads(route.calls.last.request.content) == payload


async def test_create_remarketing_group(mock_api):
    route = mock_api.post("/api/v2/remarketing/groups.json").respond(
        200, json={"id": 7}
    )
    await _call("create_remarketing_group", payload={"name": "A"})
    assert json.loads(route.calls.last.request.content) == {"name": "A"}


async def test_update_remarketing_group(mock_api):
    mock_api.post("/api/v2/remarketing/groups/3.json").respond(200, json={"id": 3})
    r = await _call("update_remarketing_group", group_id=3, payload={"name": "B"})
    assert r == {"id": 3}


async def test_delete_remarketing_group(mock_api):
    mock_api.delete("/api/v2/remarketing/groups/3.json").respond(200, json={})
    r = await _call("delete_remarketing_group", group_id=3)
    assert r == {}


async def test_list_remarketing_pixels(mock_api):
    mock_api.get("/api/v2/remarketing/counters.json").respond(200, json=[])
    r = await _call("list_remarketing_pixels")
    assert r == []


async def test_create_lookalike(mock_api):
    mock_api.post("/api/v2/remarketing/lookalike.json").respond(
        200, json={"id": 50, "status": "processing"}
    )
    r = await _call(
        "create_lookalike",
        payload={"name": "L1", "source_id": 1, "source_type": "users_list"},
    )
    assert r["status"] == "processing"


async def test_upload_image_local_file(mock_api, tmp_path):
    img = tmp_path / "pic.png"
    img.write_bytes(b"fake-png-bytes")
    route = mock_api.post("/api/v2/content/static.json").respond(
        200, json={"id": 111, "url": "https://cdn/x.png"}
    )
    r = await _call("upload_image", source_path_or_url=str(img))
    assert r["id"] == 111
    req = route.calls.last.request
    body = req.content
    assert b"fake-png-bytes" in body
    assert b'filename="pic.png"' in body


async def test_total_tool_count():
    """Guardrail: ensure we have exactly the expected number of tools."""
    tools = [t.name for t in srv.mcp._tool_manager.list_tools()]
    assert len(tools) == 27, f"Expected 27 tools, got {len(tools)}: {tools}"
