import importlib

import vk_ads_mcp.config as config_mod


def _load(monkeypatch, **env):
    for k in ("VK_ADS_BASE_URL", "VK_ADS_ALLOW_BASE_URL_OVERRIDE"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    # Re-run module-level load_dotenv() under the patched env so Config picks up changes.
    importlib.reload(config_mod)
    return config_mod.load_config()


def test_base_url_default(monkeypatch):
    assert _load(monkeypatch).base_url == "https://ads.vk.com"


def test_base_url_override_ignored_without_flag(monkeypatch):
    cfg = _load(monkeypatch, VK_ADS_BASE_URL="https://evil.example.com")
    assert cfg.base_url == "https://ads.vk.com"


def test_base_url_override_honored_with_flag(monkeypatch):
    cfg = _load(
        monkeypatch,
        VK_ADS_BASE_URL="https://target-sandbox.my.com",
        VK_ADS_ALLOW_BASE_URL_OVERRIDE="true",
    )
    assert cfg.base_url == "https://target-sandbox.my.com"


def test_base_url_empty_string_falls_back_to_default(monkeypatch):
    cfg = _load(
        monkeypatch,
        VK_ADS_BASE_URL="",
        VK_ADS_ALLOW_BASE_URL_OVERRIDE="true",
    )
    assert cfg.base_url == "https://ads.vk.com"
