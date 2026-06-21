"""Pytest fixtures. Each test gets a fresh server module state + mocked HTTP."""

from __future__ import annotations

import importlib

import pytest
import respx

from vk_ads_mcp import server as server_module


@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path):
    monkeypatch.setenv("VK_ADS_ACCESS_TOKEN", "test-token")
    monkeypatch.setenv("VK_ADS_BASE_URL", "https://ads.vk.com")
    # Isolate token cache from developer's real cache + between tests
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    # Clear real creds that may leak in from developer's local .env
    monkeypatch.delenv("VK_ADS_CLIENT_ID", raising=False)
    monkeypatch.delenv("VK_ADS_CLIENT_SECRET", raising=False)
    monkeypatch.delenv("VK_ADS_AGENCY_CLIENT_NAME", raising=False)
    # Prevent developer's shell/dotenv override flag from silently redirecting base_url
    monkeypatch.delenv("VK_ADS_ALLOW_BASE_URL_OVERRIDE", raising=False)
    # Enable write tools for all in-process tests (gate is evaluated at import time;
    # subprocess-based tests in test_write_gate.py use fresh processes with explicit env).
    monkeypatch.setenv("VK_ADS_ENABLE_WRITES", "true")
    # NOTE: setenv must precede reload — the write-gate reads env at import time.
    importlib.reload(server_module)
    # Reset module-level client so each test builds one from current env.
    server_module._client = None
    server_module._config = None
    yield
    server_module._client = None
    server_module._config = None


@pytest.fixture
def mock_api():
    """respx mock bound to VK Ads base URL."""
    with respx.mock(base_url="https://ads.vk.com", assert_all_called=False) as r:
        yield r


@pytest.fixture
def srv():
    """Server module (already reloaded by the autouse _env fixture)."""
    return server_module
