# vk-ads-mcp

MCP (Model Context Protocol) server for **VK Ads** (ads.vk.com / myTarget API v2).

Manage campaigns, ad groups, banners and fetch statistics directly from Claude Desktop, Claude Code, Cursor, or any MCP-compatible client.

> **Status:** v0.1 — MVP. ~17 tools covering campaigns, ad groups, banners, statistics, dictionaries. Full scope is tracked in [`docs/PLAN.md`](docs/PLAN.md).

---

## Features (MVP)

- `auth_check` — verify token / reachability
- **Campaigns** — `list_campaigns`, `get_campaign`, `create_campaign`, `update_campaign`, `set_campaign_status`
- **Ad groups** — `list_ad_groups`, `get_ad_group`, `update_ad_group`
- **Banners** — `list_banners`, `get_banner`, `update_banner`
- **Statistics** — `get_statistics_day`, `get_statistics_summary`
- **Dictionaries** — `list_remarketing_groups`, `list_packages`, `search_regions`

---

## Install

```bash
# Clone
git clone https://github.com/lexamarketolog/vk-ads-mcp.git
cd vk-ads-mcp

# With uv (recommended)
uv sync

# Or with pip
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e .
```

---

## Getting VK Ads API access

VK Ads uses the **myTarget API v2** under the hood. You need an **access token**. Three auth options are supported:

### Option A — Existing access token (easiest)

1. Go to <https://ads.vk.com/> → **Настройки профиля** → **Получить токен / API**.
2. Copy the token.
3. Put it into `.env`:

   ```env
   VK_ADS_ACCESS_TOKEN=eyJ0...
   ```

### Option B — OAuth 2.0 Client Credentials (server fetches tokens itself)

Use this if your app is registered at VK for App-to-API access.

1. Register an app at <https://target.vk.ru/> → **API** → **Приложения** → **Создать**.
2. Wait for moderation approval.
3. Copy `client_id` and `client_secret`:

   ```env
   VK_ADS_CLIENT_ID=12345
   VK_ADS_CLIENT_SECRET=abcdef...
   ```

The server will POST `/api/v2/oauth2/token.json` with `grant_type=client_credentials` automatically (and refresh on `401`).

### Option C — Agency access to a client account

Extend Option B with the client's username:

```env
VK_ADS_AGENCY_CLIENT_NAME=client_login
```

The server switches to `grant_type=agency_client_credentials`.

**Token lifetime:** default 24h. Pass `scope=offline` in manual token requests for a long-lived token. (Official docs: <https://target.vk.ru/help/advertisers/api_authorization/en>.)

---

## Usage

### Claude Desktop / Claude Code

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (Claude Desktop) or your MCP settings:

```json
{
  "mcpServers": {
    "vk-ads": {
      "command": "uvx",
      "args": ["--from", "/absolute/path/to/vk-ads-mcp", "vk-ads-mcp"],
      "env": {
        "VK_ADS_ACCESS_TOKEN": "eyJ0..."
      }
    }
  }
}
```

Or, if installed into the active venv:

```json
{
  "mcpServers": {
    "vk-ads": {
      "command": "vk-ads-mcp",
      "env": { "VK_ADS_ACCESS_TOKEN": "eyJ0..." }
    }
  }
}
```

### Dev / stdio test

```bash
uv run vk-ads-mcp            # runs stdio MCP server
uv run mcp dev src/vk_ads_mcp/server.py  # MCP inspector
```

---

## Environment variables

See [`.env.example`](.env.example) for the full list.

| Var | Required | Default | Purpose |
|-----|----------|---------|---------|
| `VK_ADS_ACCESS_TOKEN` | one of A/B | — | Ready-made bearer token |
| `VK_ADS_CLIENT_ID` / `_SECRET` | one of A/B | — | OAuth client creds |
| `VK_ADS_AGENCY_CLIENT_NAME` | optional | — | Agency-on-behalf-of flag |
| `VK_ADS_BASE_URL` | no | `https://ads.vk.com` | API base |
| `VK_ADS_TIMEOUT` | no | `30` | HTTP timeout (s) |
| `VK_ADS_LOG_LEVEL` | no | `INFO` | Log level |

---

## Roadmap

See [`docs/PLAN.md`](docs/PLAN.md). Upcoming: retargeting audiences (create / lookalike), creatives upload, moderation, pixels, feeds, lead forms, bid management.

## Contributing

PRs welcome. Open an issue to discuss larger changes first.

## License

MIT — see [`LICENSE`](LICENSE).

## Disclaimer

Not affiliated with VK or myTarget. Use at your own risk; respect API rate limits and platform policies.
