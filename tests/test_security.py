import ipaddress

import pytest

from vk_ads_mcp import security
from vk_ads_mcp.security import (
    UploadSecurityError,
    assert_local_path_allowed,
    assert_url_allowed,
)


def test_url_blocks_link_local_metadata():
    with pytest.raises(UploadSecurityError):
        assert_url_allowed("http://169.254.169.254/latest/meta-data/")


def test_url_blocks_loopback():
    with pytest.raises(UploadSecurityError):
        assert_url_allowed("http://127.0.0.1:8080/")


def test_url_blocks_private_rfc1918(monkeypatch):
    monkeypatch.setattr(
        security, "_resolve_ips", lambda host: [ipaddress.ip_address("10.1.2.3")]
    )
    with pytest.raises(UploadSecurityError):
        assert_url_allowed("http://internal.example/")


def test_url_blocks_non_http_scheme():
    with pytest.raises(UploadSecurityError):
        assert_url_allowed("file:///etc/passwd")


def test_url_allows_public(monkeypatch):
    monkeypatch.setattr(
        security, "_resolve_ips", lambda host: [ipaddress.ip_address("93.184.216.34")]
    )
    assert_url_allowed("https://example.com/banner.png")  # no raise


def test_local_path_disabled_by_default(monkeypatch):
    monkeypatch.delenv("VK_ADS_ALLOW_LOCAL_UPLOAD", raising=False)
    with pytest.raises(UploadSecurityError):
        assert_local_path_allowed("~/.ssh/id_rsa")


def test_local_path_allowed_within_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("VK_ADS_ALLOW_LOCAL_UPLOAD", str(tmp_path))
    f = tmp_path / "banner.png"
    f.write_bytes(b"x")
    assert assert_local_path_allowed(str(f)) == f.resolve()


def test_local_path_traversal_blocked(tmp_path, monkeypatch):
    monkeypatch.setenv("VK_ADS_ALLOW_LOCAL_UPLOAD", str(tmp_path))
    with pytest.raises(UploadSecurityError):
        assert_local_path_allowed("/etc/passwd")
