"""Tests for path-traversal guards on user-interpolated URL path segments."""

from __future__ import annotations

from vk_ads_mcp import server as srv


async def _call(tool_name: str, **kwargs):
    tool = srv.mcp._tool_manager.get_tool(tool_name)
    return await tool.fn(**kwargs)


# --- get_dictionary -----------------------------------------------------------


async def test_get_dictionary_traversal_blocked(mock_api):
    """Path traversal in name must be rejected; no HTTP request made."""
    # mock_api has assert_all_called=False, so no route match is expected
    r = await _call("get_dictionary", name="../../evil")
    assert r.get("error") is True
    assert r.get("status") == 400
    assert "invalid name" in str(r.get("detail", "")).lower()


async def test_get_dictionary_slash_blocked(mock_api):
    r = await _call("get_dictionary", name="foo/bar")
    assert r.get("error") is True
    assert r.get("status") == 400


async def test_get_dictionary_dot_blocked(mock_api):
    r = await _call("get_dictionary", name="some.thing")
    assert r.get("error") is True
    assert r.get("status") == 400


async def test_get_dictionary_valid_name(mock_api):
    """A valid name still reaches the endpoint and returns data."""
    mock_api.get("/api/v2/interests.json").respond(200, json=[{"id": 1}])
    r = await _call("get_dictionary", name="interests")
    assert r == [{"id": 1}]


# --- get_statistics_day -------------------------------------------------------


async def test_statistics_day_entity_traversal_blocked(mock_api):
    r = await _call(
        "get_statistics_day",
        entity="../../secret",
        ids="1",
        date_from="2026-01-01",
        date_to="2026-01-31",
    )
    assert r.get("error") is True
    assert r.get("status") == 400
    assert "invalid entity" in str(r.get("detail", "")).lower()


async def test_statistics_day_valid_entity(mock_api):
    mock_api.get("/api/v2/statistics/campaigns/day.json").respond(
        200, json={"items": []}
    )
    r = await _call(
        "get_statistics_day",
        entity="campaigns",
        ids="1",
        date_from="2026-01-01",
        date_to="2026-01-31",
    )
    assert r == {"items": []}


# --- get_statistics_summary ---------------------------------------------------


async def test_statistics_summary_entity_traversal_blocked(mock_api):
    r = await _call(
        "get_statistics_summary",
        entity="../etc",
        ids="1",
    )
    assert r.get("error") is True
    assert r.get("status") == 400


async def test_statistics_summary_valid_entity(mock_api):
    mock_api.get("/api/v2/statistics/banners/summary.json").respond(
        200, json={"items": []}
    )
    r = await _call("get_statistics_summary", entity="banners", ids="42")
    assert r == {"items": []}


# --- get_statistics_breakdown -------------------------------------------------


async def test_statistics_breakdown_entity_traversal_blocked(mock_api):
    r = await _call(
        "get_statistics_breakdown",
        entity="../../evil",
        ids="1",
        date_from="2026-01-01",
        date_to="2026-01-31",
        group_by="region",
    )
    assert r.get("error") is True
    assert r.get("status") == 400
    assert "invalid entity" in str(r.get("detail", "")).lower()


async def test_statistics_breakdown_group_by_traversal_blocked(mock_api):
    r = await _call(
        "get_statistics_breakdown",
        entity="campaigns",
        ids="1",
        date_from="2026-01-01",
        date_to="2026-01-31",
        group_by="../../../etc/passwd",
    )
    assert r.get("error") is True
    assert r.get("status") == 400
    assert "invalid group_by" in str(r.get("detail", "")).lower()


async def test_statistics_breakdown_valid(mock_api):
    mock_api.get("/api/v2/statistics/campaigns/region.json").respond(
        200, json={"items": []}
    )
    r = await _call(
        "get_statistics_breakdown",
        entity="campaigns",
        ids="1",
        date_from="2026-01-01",
        date_to="2026-01-31",
        group_by="region",
    )
    assert r == {"items": []}
