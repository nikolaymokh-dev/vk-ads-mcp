"""Guards for upload tools: block SSRF to non-public addresses and arbitrary
local file reads. Used by upload_image / upload_video in server.py."""

from __future__ import annotations

import ipaddress
import os
import socket
from pathlib import Path
from urllib.parse import urlparse


class UploadSecurityError(Exception):
    """Raised when an upload source is not allowed by policy."""


_SHARED_ADDRESS_SPACE = ipaddress.ip_network("100.64.0.0/10")  # RFC 6598 (CGNAT)


def _resolve_ips(host: str) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    seen: set[ipaddress.IPv4Address | ipaddress.IPv6Address] = set()
    result: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
    for info in socket.getaddrinfo(host, None):
        ip = ipaddress.ip_address(info[4][0])
        if ip not in seen:
            seen.add(ip)
            result.append(ip)
    return result


def _is_public(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
        or (ip.version == 4 and ip in _SHARED_ADDRESS_SPACE)
    )


def assert_url_allowed(url: str) -> None:
    """Reject non-http(s) schemes and any host resolving to a non-public IP."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise UploadSecurityError(f"unsupported URL scheme: {parsed.scheme!r}")
    host = parsed.hostname
    if not host:
        raise UploadSecurityError("URL has no host")
    try:
        ips = _resolve_ips(host)
    except socket.gaierror as exc:
        raise UploadSecurityError(f"cannot resolve host {host!r}: {exc}") from exc
    if not ips:
        raise UploadSecurityError(f"host {host!r} resolved to no addresses")
    for ip in ips:
        if not _is_public(ip):
            raise UploadSecurityError(
                f"blocked non-public address {ip} for host {host!r}"
            )


def assert_local_path_allowed(path_str: str) -> Path:
    """Local upload is disabled unless VK_ADS_ALLOW_LOCAL_UPLOAD=<dir>;
    the resolved path must stay inside that directory."""
    allow_dir = (os.getenv("VK_ADS_ALLOW_LOCAL_UPLOAD") or "").strip()
    if not allow_dir:
        raise UploadSecurityError(
            "local file upload is disabled; set VK_ADS_ALLOW_LOCAL_UPLOAD=<dir> to enable"
        )
    base = Path(allow_dir).expanduser().resolve()
    target = Path(path_str).expanduser().resolve()
    if target != base and base not in target.parents:
        raise UploadSecurityError(f"path {target} is outside allowed dir {base}")
    return target
