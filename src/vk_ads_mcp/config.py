"""Configuration and environment loading."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

DEFAULT_BASE_URL = "https://ads.vk.com"


def _truthy(name: str) -> bool:
    return (os.getenv(name) or "").strip().lower() in {"1", "true", "yes", "on"}


def _resolve_base_url() -> str:
    """Lock base_url to VK Ads unless override is explicitly allowed (sandbox)."""
    if _truthy("VK_ADS_ALLOW_BASE_URL_OVERRIDE"):
        return (os.getenv("VK_ADS_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    return DEFAULT_BASE_URL.rstrip("/")


@dataclass(frozen=True)
class Config:
    base_url: str
    access_token: str | None
    client_id: str | None
    client_secret: str | None
    agency_client_name: str | None
    agency_client_id: str | None
    request_timeout: float
    log_level: str

    @property
    def has_token(self) -> bool:
        return bool(self.access_token)

    @property
    def has_client_credentials(self) -> bool:
        return bool(self.client_id and self.client_secret)


def load_config() -> Config:
    return Config(
        base_url=_resolve_base_url(),
        access_token=os.getenv("VK_ADS_ACCESS_TOKEN"),
        client_id=os.getenv("VK_ADS_CLIENT_ID"),
        client_secret=os.getenv("VK_ADS_CLIENT_SECRET"),
        agency_client_name=os.getenv("VK_ADS_AGENCY_CLIENT_NAME"),
        agency_client_id=os.getenv("VK_ADS_AGENCY_CLIENT_ID"),
        request_timeout=float(os.getenv("VK_ADS_TIMEOUT", "30")),
        log_level=os.getenv("VK_ADS_LOG_LEVEL", "INFO"),
    )
