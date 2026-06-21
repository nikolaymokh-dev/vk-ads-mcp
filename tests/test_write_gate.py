"""Subprocess-based tests for VK_ADS_ENABLE_WRITES gate.

Each test spawns a fresh Python process so that the import-time gate is
evaluated against the intended environment without module-cache interference.
"""

import json
import os
import subprocess
import sys

_LIST_CODE = (
    "import json;"
    "import vk_ads_mcp.server as s;"
    "print(json.dumps(sorted(t.name for t in s.mcp._tool_manager.list_tools())))"
)


def _registered(**env_extra):
    env = {**os.environ, **env_extra}
    out = subprocess.run(
        [sys.executable, "-c", _LIST_CODE],
        capture_output=True, text=True, env=env, check=True,
    )
    return set(json.loads(out.stdout))


def test_read_tools_always_present():
    names = _registered(VK_ADS_ENABLE_WRITES="")
    assert "list_campaigns" in names
    assert "get_statistics_day" in names


def test_write_tools_hidden_by_default():
    names = _registered(VK_ADS_ENABLE_WRITES="")
    for w in ("create_campaign", "delete_campaign", "upload_image", "upload_video"):
        assert w not in names


def test_write_tools_visible_when_enabled():
    names = _registered(VK_ADS_ENABLE_WRITES="true")
    for w in ("create_campaign", "delete_campaign", "upload_image"):
        assert w in names


def test_write_tools_hidden_when_var_absent():
    env = {k: v for k, v in os.environ.items() if k != "VK_ADS_ENABLE_WRITES"}
    out = subprocess.run(
        [sys.executable, "-c", _LIST_CODE],
        capture_output=True, text=True, env=env, check=True,
    )
    names = set(json.loads(out.stdout))
    assert "create_campaign" not in names
    assert "list_campaigns" in names
